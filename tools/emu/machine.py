# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Run functions of a Tracker+ CE build (.axf) under Unicorn (Cortex-M7, Thumb).

Adapted from Modular-Trackular's 1.2.0 emulator. Functions are found by symbol name, never by address.
Two ways to start:

- Machine(axf): the image's segments at their load and run addresses, as if the startup code had run.
  Nothing runs the boot path: tests set up the state a function needs and call it. The .noinit
  sections hold junk, as on the unit.
- Machine(axf, power_on=True), then reset(): the unit's own start. All RAM holds junk, only flash holds
  the image, and SDRAM can't be touched. reset() runs ResetISR (data copy, bss zeroing, stack fill,
  static constructors) and main until main's SEMC_ConfigureSDRAM has set SDRAM up and returned. A read
  or write of SDRAM before that stops the run and names the phase, the function and the symbol. The
  boot header has no DCD (XIP_BOOT_HEADER_DCD_ENABLE=0), so on the unit such an access hangs at boot.

Junk is a fixed-seed pattern (JUNK_SEED; the environment's MT_JUNK_SEED overrides it, "none" for zeros),
so code that reads memory before writing it behaves differently here than with zeros.

Licence note: since CE 9cc7aae the closed synth libraries' licence
(synth/lib/LICENSE-PROPRIETARY.txt, 1(b)) allows non-commercial use off Polyend hardware,
so full builds may run here. Treat those libraries as a black box: unmodified, with no
hooks inside them and no disassembling or tracing their code (2(c)). See
docs/mt/SOUND_TEST_PLAN.md. Mod tests run on full builds; MT_NO_SYNTH=1 builds, without the libraries, also still work.
"""
from __future__ import annotations

import bisect
import os
import random
import struct
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import cpu_limit
from unicorn import (UC_ARCH_ARM, UC_HOOK_CODE, UC_HOOK_MEM_INVALID, UC_MEM_FETCH_PROT, UC_MEM_READ_PROT,
                     UC_MEM_WRITE_PROT, UC_MODE_MCLASS, UC_MODE_THUMB, UC_PROT_ALL, UC_PROT_NONE, Uc,
                     UcError)
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
                               UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_XPSR)

cpu_limit.apply()

IT_BITS = (3 << 25) | (0x3F << 10)      # xPSR's ITSTATE: IT[1:0] at 26:25, IT[7:2] at 15:10


def after_hooked_store(uc):
    """Every UC_HOOK_MEM_WRITE hook calls this. Unicorn 2.1.4 stores a store's IT state in the CPU state
    before it calls a write hook, and nothing clears it when the IT block ends in the same translation
    block: the next block, after a branch, is translated as if still in the IT block, and its instructions
    run conditionally. In the simulator newlib's malloc (ite eq; streq r2,[r6] to __malloc_free_list;
    ...; b) then skipped an add after the branch and returned an address in DTCM. Clearing it is right:
    the rest of the block keeps the IT state it was translated with, and a block that ends inside the IT
    block stores its own. Checked against runs without a hook over every IT block of 1 to 4 stores and
    moves, both conditions, with the run stopped and resumed after each instruction (5,440 cases)."""
    x = uc.reg_read(UC_ARM_REG_XPSR)
    if x & IT_BITS:
        uc.reg_write(UC_ARM_REG_XPSR, x & ~IT_BITS)

# Our own region for stubs (unused by the chip's map).
STUB_BASE = 0x70000000
STUB_RET = STUB_BASE + 0x0FF0           # functions "return" here
SCRATCH = 0x90000000                    # outside the chip's map, for structures tests build
STACK_TOP = 0x20058000

ITCM = (0x00000000, 0x20000)
DTCM = (0x20000000, 0x58000)
OCRAM = (0x20200000, 0x8000)        # the one FlexRAM bank set up as OCRAM
FLASH = (0x60000000, 0x1000000)     # FlexSPI flash, 16 MB
SDRAM = (0x80000000, 0x4000000)     # 64 MB, usable only once main's SEMC_ConfigureSDRAM has run
RAMS = (ITCM, DTCM, OCRAM, SDRAM)
MAPS = [ITCM, DTCM, OCRAM, FLASH, SDRAM,  # (base, size): the i.MX RT1051 memories the Tracker+ uses
        (SCRATCH, 0x1000000),
        (STUB_BASE, 0x1000)]
# Power-on only: the peripherals and the system space, as plain memory that reads back what was written
# (SoundRig maps these itself otherwise)
DEVICE_MAPS = [(0x40000000, 0x10000000), (0xE0000000, 0x100000)]
# The sections ResetISR doesn't write (platforms/imx/linker/linkerScript.ld): junk on the unit at power-on.
# In the loaded mode only these get junk; in power-on mode all RAM does.
NOINIT_SECTIONS = (".noinit", ".noinit_RAM2", ".noinit_RAM3", ".noinit_RAM4")

JUNK_SEED = 0x4D54
STACK_WATERMARK = 0xAA              # ResetISR's kStackWatermark
STACK_WATERMARK_OFFSET = 200        # ResetISR leaves the stack's top 200 bytes alone (kWatermarkOffsetBytes)

PT_LOAD = 1
SHT_SYMTAB = 2
STT_FUNC = 2


def default_junk_seed():
    """JUNK_SEED, or the environment's MT_JUNK_SEED: a number, "none" for zeros (the rigs before junk), or
    "from:<folder>" for another firmware's leftovers (a folder dump_ram wrote)."""
    raw = os.environ.get("MT_JUNK_SEED", "").strip()
    value = raw.lower()
    if not value:
        return JUNK_SEED
    if value in ("none", "zero", "zeros", "off"):
        return None
    if value.startswith("from:"):
        return "from:" + raw[5:]
    return int(value, 0)


# Registers that keep their value through a reset, carried with the leftovers: SNVS (its LPGPR, which the
# lockup recorder writes, lives through anything but a battery loss). Nothing else of the peripherals is: the
# rigs don't run the platform's start-up (initHardware: eDMA, SAI, the audio PLL), so they hold no such state.
CARRIED_DEVICES = [(0x400D4000, 0x4000)]


def dump_ram(uc, folder: Path, moved=()) -> None:
    """Every RAM region as it is now, one file each (<base>.bin): a run's leftovers, which a later power-on
    can start from (MT_JUNK_SEED=from:<folder>), as the unit's RAM holds the last firmware's bytes after a
    reflash. Not what a power cut leaves: SRAM and SDRAM lose some or all of it then.
    moved: (rig address, size, unit address) of memory the rig keeps elsewhere, put back where the unit has it
    (the rig's heap: the firmware's .heap)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for base, size in RAMS:
        data = bytearray(uc.mem_read(base, size))
        for rig, n, unit in moved:
            if base <= unit and unit + n <= base + size:
                data[unit - base:unit - base + n] = uc.mem_read(rig, n)
        (folder / f"{base:08x}.bin").write_bytes(bytes(data))
    for base, size in CARRIED_DEVICES:
        try:
            (folder / f"{base:08x}.bin").write_bytes(bytes(uc.mem_read(base, size)))
        except Exception:
            pass                        # not mapped in this rig


_junk_blocks: dict[int, bytes] = {}


def junk(seed: int, addr: int, n: int) -> bytes:
    """The seed's junk for [addr, addr + n): the same bytes for the same address whoever asks. One seeded
    MiB, rotated by a different amount in each MiB of the address space, so it doesn't repeat at any
    stride a table would have."""
    block = _junk_blocks.get(seed)
    if block is None:
        block = _junk_blocks[seed] = random.Random(seed).randbytes(1 << 20)
    out = bytearray()
    end = addr + n
    while addr < end:
        off = addr & 0xFFFFF
        take = min(end - addr, (1 << 20) - off)
        start = (off + (addr >> 20) * 0x9E3779B1 + seed) & 0xFFFFF
        piece = block[start:start + take]
        out += piece + block[:take - len(piece)]
        addr += take
    return bytes(out)


class RigOrderError(RuntimeError):
    """The rig itself touched SDRAM before the firmware set it up."""


@dataclass
class Symbol:
    name: str
    addr: int
    size: int
    is_func: bool


class Elf:
    """Just enough of ELF32 little-endian: load segments and the symbol table."""

    def __init__(self, path: Path):
        self.data = data = Path(path).read_bytes()
        assert data[:4] == b"\x7fELF" and data[4] == 1 and data[5] == 1, "not an ELF32 LE file"
        (self.entry, phoff, shoff, _flags, _ehsize, phentsize, phnum, shentsize, shnum,
         shstrndx) = struct.unpack_from("<IIIIHHHHHH", data, 24)

        self.segments = []  # (vaddr, paddr, bytes, memsz)
        for i in range(phnum):
            p_type, off, vaddr, paddr, filesz, memsz, _fl, _al = struct.unpack_from(
                "<IIIIIIII", data, phoff + i * phentsize)
            if p_type == PT_LOAD:
                self.segments.append((vaddr, paddr, data[off:off + filesz], memsz))

        self.symbols: dict[str, Symbol] = {}
        sections = [struct.unpack_from("<IIIIIIIIII", data, shoff + i * shentsize)
                    for i in range(shnum)]
        # name: (address, size) of every section that has an address
        self.sections: dict[str, tuple[int, int]] = {}
        names = sections[shstrndx][4] if shstrndx < len(sections) else None
        for sh in sections:
            if names is not None and sh[3] and sh[5]:
                end = data.index(b"\0", names + sh[0])
                self.sections[data[names + sh[0]:end].decode("latin-1")] = (sh[3], sh[5])
        for sh in sections:
            if sh[1] != SHT_SYMTAB:
                continue
            _name, _type, _flags, _addr, off, size, link, _info, _align, entsize = sh
            stroff = sections[link][4]
            for j in range(size // entsize):
                st_name, value, st_size, info, _other, _shndx = struct.unpack_from(
                    "<IIIBBH", data, off + j * entsize)
                if not st_name:
                    continue
                end = data.index(b"\0", stroff + st_name)
                name = data[stroff + st_name:end].decode("latin-1")
                self.symbols.setdefault(name, Symbol(name, value, st_size, (info & 0xF) == STT_FUNC))


# strMtProject: 48 strInstrument of 372 bytes, two counts, strSong (255 + 1), then strMtValues at 4 bytes;
# maxTracksMode is strMtValues +1789 (the build's DWARF, CE's 6ff1eaa).
MT_VALUES = (48 * 372 + 2 + 256 + 3) & ~3
MAX_TRACKS_MODE = 1789


class Machine:
    def __init__(self, axf_path: Path, power_on: bool = False, junk_seed: int | None | str = "default"):
        self.elf = Elf(axf_path)
        self.uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        self.power_on = power_on
        self.junk_seed = default_junk_seed() if junk_seed == "default" else junk_seed
        self.junk_write = None          # shadow_read.py: the write that doesn't count as the firmware's
        self.sdram_open = not power_on
        self.on_sdram_open = []             # callbacks when SDRAM opens (the simulator's twin)
        self.boot_error = None
        self.reset_done = False
        self.skipped_segments = []          # power-on: segments the boot ROM doesn't load (run address = load address in RAM)
        self._names = None
        for base, size in MAPS + (DEVICE_MAPS if power_on else []):
            self.uc.mem_map(base, size)
        if power_on:
            for base, size in RAMS:
                self.fill_junk(base, size)
            if isinstance(self.junk_seed, str) and self.junk_seed.startswith("from:"):
                for base, size in CARRIED_DEVICES:
                    carried = Path(self.junk_seed[5:]) / f"{base:08x}.bin"
                    if carried.exists():
                        self.uc.mem_write(base, carried.read_bytes()[:size])
        else:
            for name in NOINIT_SECTIONS:
                if name in self.elf.sections:
                    self.fill_junk(*self.elf.sections[name])
        for vaddr, paddr, blob, _memsz in self.elf.segments:
            if not blob:
                continue
            if power_on:
                # Only flash holds the image at power-on: ResetISR copies what its table lists
                if FLASH[0] <= paddr < FLASH[0] + FLASH[1]:
                    self.uc.mem_write(paddr, blob)
                else:
                    self.skipped_segments.append((vaddr, len(blob)))
                continue
            self.uc.mem_write(paddr, blob)          # where the image holds it
            if vaddr != paddr:
                self.uc.mem_write(vaddr, blob)      # where startup copies it
        if power_on:
            self.uc.mem_protect(SDRAM[0], SDRAM[1], UC_PROT_NONE)
        self.uc.mem_write(STUB_RET, struct.pack("<H", 0x4770))   # bx lr
        self.uc.hook_add(UC_HOOK_MEM_INVALID, self._on_invalid)
        self.scratch_next = SCRATCH
        self._stub_next = STUB_BASE + 0x100
        if not power_on:
            self._boot_values()     # in power-on mode the static constructors set it

    def fill_junk(self, base: int, size: int, like: int | None = None) -> None:
        """What the unit's RAM holds before anything writes it: the seed's junk, or zeros with no seed.
        like: the unit's address this memory stands for, when the rig keeps it elsewhere (its heap).
        Writes through junk_write, which shadow_read.py leaves out of what the firmware wrote."""
        write = self.junk_write or self.uc.mem_write
        src = base if like is None else like
        if self.junk_seed is None:
            write(base, bytes(size))
            return
        if isinstance(self.junk_seed, str) and self.junk_seed.startswith("from:"):
            folder = Path(self.junk_seed[5:])
            for ram, ram_size in RAMS:
                if ram <= src and src + size <= ram + ram_size:
                    with open(folder / f"{ram:08x}.bin", "rb") as f:
                        f.seek(src - ram)
                        write(base, f.read(size))
                    return
            raise ValueError(f"{src:#x}+{size:#x} isn't in one RAM region of the leftovers")
        for off in range(0, size, 1 << 20):
            n = min(1 << 20, size - off)
            write(base + off, junk(self.junk_seed, src + off, n))

    # -- power-on --------------------------------------------------------------------------------
    def reset(self, max_insns: int = 400_000_000) -> dict:
        """The unit's start, from ResetISR to the end of main's SDRAM set-up: the data copy, bss zeroing,
        stack fill and static constructors as the firmware does them, then main until SEMC_ConfigureSDRAM
        has returned and the code is back in main. Three calls are stubbed, as they wait on hardware status
        bits that plain memory doesn't change: BOARD_InitBootClocks (PLL locks), SEMC_Init (the soft reset
        bit) and SEMC_ConfigureSDRAM (IP command done); the last one's stub opens SDRAM. What main does after it (USB, console, display and codec, the
        Platform) isn't run: the rigs put their fake Platform in its place.

        Call it after the rig's own stubs (sbrk, the audio mask) are in: the constructors use them.
        Returns the phases' wall times and where SDRAM opened. Raises RuntimeError naming the access if
        anything touches SDRAM first."""
        assert self.power_on and not self.reset_done
        uc = self.uc
        phases = []
        self.phase = "ResetISR (FlexRAM, SystemInit, the data copy, the bss zeroing, the stack fill)"

        def enter(name):
            def f(mm):
                if not phases or phases[-1][0] != name:
                    phases.append((name, time.perf_counter()))
                self.phase = name
            return f
        watches = []
        # data_init and bss_init are inlined into ResetISR: an access there is named by the section it's in
        for symbol, label in (("__libc_init_array", "static constructors"), ("main", "main before SDRAM is set up")):
            hits = [s for n, s in self.elf.symbols.items() if s.is_func and s.addr and
                    (n == symbol or n.startswith(f"_Z{len(symbol)}{symbol}"))]
            if hits:
                a = hits[0].addr & ~1
                watches.append(uc.hook_add(UC_HOOK_CODE, lambda u, x, s, d, f=enter(label): f(self),
                                           begin=a, end=a))
        main = self.sym("main")
        opened = {}

        def semc(mm):
            opened["by"] = self.describe(mm.uc.reg_read(UC_ARM_REG_LR) & ~1)
            opened["phase"] = self.phase
            self.open_sdram()
            return 0                        # kStatus_Success
        self.stub_function(self.addr("SEMC_ConfigureSDRAM"), semc)
        self.stub_function(self.addr("BOARD_InitBootClocks"), lambda mm: None)
        # SEMC_Init sets MCR's soft reset bit and waits for the hardware to clear it; here the register
        # keeps what was written
        self.stub_function(self.addr("SEMC_Init"), lambda mm: None)

        def back_in_main(u, address, size, d):
            if self.sdram_open:
                u.emu_stop()
        watches.append(uc.hook_add(UC_HOOK_CODE, back_in_main, begin=main.addr & ~1,
                                   end=(main.addr & ~1) + max(main.size, 2) - 1))
        start = time.perf_counter()
        phases.append(("ResetISR", start))
        try:
            uc.emu_start(self.addr("ResetISR") | 1, STUB_RET, count=max_insns)
        except UcError as e:
            pc = uc.reg_read(UC_ARM_REG_PC)
            raise RuntimeError(self.boot_error or f"reset stopped in {self.describe(pc)} during {self.phase}: {e}") \
                from e
        finally:
            for h in watches:
                uc.hook_del(h)
        pc = uc.reg_read(UC_ARM_REG_PC)
        if not self.sdram_open:
            raise RuntimeError(f"reset didn't reach SEMC_ConfigureSDRAM in {max_insns:,} instructions: "
                               f"stopped in {self.describe(pc)} during {self.phase}; {self.backtrace()}")
        end = time.perf_counter()
        self.reset_done = True
        times = [(name, round((phases[i + 1][1] if i + 1 < len(phases) else end) - t, 3))
                 for i, (name, t) in enumerate(phases)]
        return {"phases": times, "sdram_opened_by": opened.get("by"), "sdram_opened_in": opened.get("phase"),
                "stopped_in_main_at": self.describe(pc), "wall_s": round(end - start, 3)}

    def open_sdram(self) -> None:
        self.uc.mem_protect(SDRAM[0], SDRAM[1], UC_PROT_ALL)
        self.sdram_open = True
        for f in self.on_sdram_open:
            f()

    def _guard(self, a: int, n: int, what: str) -> None:
        """Python's reads and writes don't pass Unicorn's protection: the rig itself must not touch SDRAM
        before the firmware has set it up either."""
        if not self.sdram_open and a < SDRAM[0] + SDRAM[1] and a + n > SDRAM[0]:
            caller = sys._getframe(2)
            raise RigOrderError(f"the rig {what} SDRAM at {self.describe(a)} before SEMC_ConfigureSDRAM, "
                                f"from {Path(caller.f_code.co_filename).name}:{caller.f_lineno}")

    # -- naming addresses ------------------------------------------------------------------------
    def describe(self, addr: int) -> str:
        """symbol+offset for an address: the function or object that holds it."""
        if self._names is None:
            entries = sorted((s.addr & ~1 if s.is_func else s.addr, max(s.size, 1), n)
                             for n, s in self.elf.symbols.items() if s.addr and not n.startswith("$"))
            self._names = ([e[0] for e in entries], entries)
        starts, entries = self._names
        i = bisect.bisect_right(starts, addr) - 1
        # the nearest symbol below that holds the address; walk back over small ones that end before it
        for j in range(i, max(i - 64, -1), -1):
            a, size, name = entries[j]
            if a <= addr < a + size:
                return name if addr == a else f"{name}+{addr - a:#x}"
        return f"{addr:#010x}"

    def backtrace(self, limit: int = 10) -> str:
        """lr and the code addresses above sp: the open calls, roughly (a stale return address can show)."""
        uc = self.uc
        seen = [self.describe(uc.reg_read(UC_ARM_REG_PC)), self.describe(uc.reg_read(UC_ARM_REG_LR) & ~1)]
        sp = uc.reg_read(UC_ARM_REG_SP)
        for k in range(0, 2048, 4):
            try:
                v = struct.unpack("<I", uc.mem_read(sp + k, 4))[0]
            except UcError:
                break
            if v & 1 and (FLASH[0] <= v < FLASH[0] + FLASH[1] or 0x100 < v < ITCM[1]):
                seen.append(self.describe(v & ~1))
        names = [n.split("+")[0] for n in seen]
        return "call chain: " + " < ".join(list(dict.fromkeys(names))[:limit])

    # -- the stack -------------------------------------------------------------------------------
    def stack_bounds(self) -> tuple[int, int]:
        return self.addr("_vStackBase"), self.addr("_vStackTop")

    def repaint_stack(self) -> None:
        """The watermark again, as ResetISR lays it, so a later reading covers only what runs after this.
        Only between calls: it writes below the rig's stack pointer."""
        base, top = self.stack_bounds()
        self.write(base, bytes([STACK_WATERMARK]) * (top - STACK_WATERMARK_OFFSET - base))

    def stack_deepest(self) -> int:
        """Bytes from the top to the deepest byte ever written below it: the watermark scanned up from the
        base. A frame that skips bytes can hide them, so it's a high-water mark, not exact."""
        base, top = self.stack_bounds()
        return len(self.read(base, top - base).lstrip(bytes([STACK_WATERMARK])))

    def stack_profiler(self) -> int:
        """What Config's "max stack" shows: Profiler::maxStackBytes scans down from the top and stops at the
        first 3 watermark bytes in a row, so a 0xAA in live data can make it read low."""
        base, top = self.stack_bounds()
        data = self.read(base, top - base)
        run = 0
        for i in range(len(data) - 1, -1, -1):
            run = run + 1 if data[i] == STACK_WATERMARK else 0
            if run == 3:                    # (top - addr) - 3 with addr one below the run's lowest byte
                return len(data) - i - 2
        return len(data)

    def _boot_values(self) -> None:
        """Static initialisers the boot runs before main and the rigs don't. Since CE's 6ff1eaa,
        mtProject.values.maxTracksMode (interface.cpp's OCRAM mtProject) starts at kMaxTracksModeDefault,
        3: 16 tracks. Left at 0 it would be 4 tracks, and CE's sequencer, song paste and lists would
        leave tracks 5 to 16 out. Images before 6ff1eaa have a padding byte there, left alone."""
        if "_ZN9Sequencer18onMaxTracksChangedEh" in self.elf.symbols and "mtProject" in self.elf.symbols:
            self.uc.mem_write(self.elf.symbols["mtProject"].addr + MT_VALUES + MAX_TRACKS_MODE, bytes((3,)))

    # -- symbols --------------------------------------------------------------
    def sym(self, name: str) -> Symbol:
        """A symbol by exact (mangled) name, or by a unique substring of one."""
        if name in self.elf.symbols:
            return self.elf.symbols[name]
        hits = [s for n, s in self.elf.symbols.items() if name in n]
        if len(hits) != 1:
            raise KeyError(f"{name!r}: {len(hits)} matches "
                           f"{[h.name for h in hits[:8]]}")
        return hits[0]

    def addr(self, name: str) -> int:
        return self.sym(name).addr

    # -- memory helpers -------------------------------------------------------
    def r8(self, a: int) -> int:
        self.sdram_open or self._guard(a, 1, "read")
        return self.uc.mem_read(a, 1)[0]

    def r32(self, a: int) -> int:
        self.sdram_open or self._guard(a, 4, "read")
        return struct.unpack("<I", self.uc.mem_read(a, 4))[0]

    def w32(self, a: int, v: int) -> None:
        self.sdram_open or self._guard(a, 4, "wrote")
        self.uc.mem_write(a, struct.pack("<I", v & 0xFFFFFFFF))

    def write(self, a: int, data: bytes) -> None:
        self.sdram_open or self._guard(a, len(data), "wrote")
        self.uc.mem_write(a, bytes(data))

    def read(self, a: int, n: int) -> bytes:
        self.sdram_open or self._guard(a, n, "read")
        return bytes(self.uc.mem_read(a, n))

    def cstr(self, a: int, limit: int = 512) -> str:
        out = bytearray()
        while len(out) < limit:
            b = self.read(a + len(out), 1)
            if b == b"\0":
                break
            out += b
        return out.decode("latin-1")

    def alloc(self, size: int, align: int = 8) -> int:
        a = (self.scratch_next + align - 1) & ~(align - 1)
        self.scratch_next = a + size
        self.uc.mem_write(a, b"\0" * size)
        return a

    def put_str(self, s: str) -> int:
        a = self.alloc(len(s) + 1)
        self.write(a, s.encode("latin-1") + b"\0")
        return a

    # -- stubs ----------------------------------------------------------------
    def add_stub(self, func) -> int:
        """A Thumb address that runs `func(machine)` in Python and returns (r0 = result)."""
        a = self._stub_next
        self._stub_next += 4
        assert a < STUB_RET, "out of stub slots"
        self.uc.mem_write(a, struct.pack("<H", 0x4770))

        def hook(uc, address, size, user):
            r = func(self)
            if r is not None:
                uc.reg_write(UC_ARM_REG_R0, r & 0xFFFFFFFF)
        self.uc.hook_add(UC_HOOK_CODE, hook, begin=a, end=a)
        return a | 1

    def stub_function(self, addr: int, func) -> None:
        """Replace a firmware function: run `func(machine)` at `addr` and return."""
        def hook(uc, address, size, user):
            r = func(self)
            if r is not None:
                uc.reg_write(UC_ARM_REG_R0, r & 0xFFFFFFFF)
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))
        self.uc.hook_add(UC_HOOK_CODE, hook, begin=addr & ~1, end=addr & ~1)

    def arg(self, i: int) -> int:
        if i < 4:
            return self.uc.reg_read((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)[i])
        return self.r32(self.uc.reg_read(UC_ARM_REG_SP) + 4 * (i - 4))

    def _on_invalid(self, uc, access, address, size, value, user):
        pc = uc.reg_read(UC_ARM_REG_PC)
        if not self.sdram_open and SDRAM[0] <= address < SDRAM[0] + SDRAM[1] and \
                access in (UC_MEM_READ_PROT, UC_MEM_WRITE_PROT, UC_MEM_FETCH_PROT):
            kind = {UC_MEM_READ_PROT: "read", UC_MEM_WRITE_PROT: "write", UC_MEM_FETCH_PROT: "fetch"}[access]
            section = next((n for n, (a, s) in self.elf.sections.items() if a <= address < a + s), "no section")
            self.boot_error = (f"SDRAM {kind} before main set SDRAM up (a white screen on the unit), during "
                               f"{getattr(self, 'phase', 'the run')}: {size} bytes at {self.describe(address)} "
                               f"({section}), by {self.describe(pc)}; {self.backtrace()}")
            print(self.boot_error, file=sys.stderr)
            return False
        print(f"invalid memory access {address:#010x} (size {size}) at pc={pc:#010x}", file=sys.stderr)
        return False

    # -- calls ----------------------------------------------------------------
    def call(self, func: int, *args: int, max_insns: int = 5_000_000, stack: int | None = None) -> int:
        regs = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
        sp = STACK_TOP - 0x100 if stack is None else stack
        stack_args = list(args[4:])
        sp -= 4 * len(stack_args)
        for i, v in enumerate(stack_args):
            self.w32(sp + 4 * i, v)
        for r, v in zip(regs, args[:4]):
            self.uc.reg_write(r, v & 0xFFFFFFFF)
        self.uc.reg_write(UC_ARM_REG_SP, sp)
        self.uc.reg_write(UC_ARM_REG_LR, STUB_RET | 1)
        try:
            self.uc.emu_start(func | 1, STUB_RET, count=max_insns)
        except UcError as e:
            pc = self.uc.reg_read(UC_ARM_REG_PC)
            raise RuntimeError(f"emulation stopped at pc={pc:#010x}: {e}") from e
        pc = self.uc.reg_read(UC_ARM_REG_PC)
        if pc != STUB_RET:
            raise RuntimeError(f"function did not return (pc={pc:#010x}); raise max_insns?")
        return self.uc.reg_read(UC_ARM_REG_R0)

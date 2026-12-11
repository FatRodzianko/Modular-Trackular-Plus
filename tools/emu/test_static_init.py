# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Nothing touches SDRAM before main sets it up.

The image's boot header has no DCD (XIP_BOOT_HEADER_DCD_ENABLE=0 in platforms/imx/makefile), so
SDRAM only works once main has run BOARD_InitBootPeripherals (SEMC_Init). Before that, ResetISR
copies the data sections, zeroes the bss sections and runs the static constructors
(__libc_init_array). Any of them reading or writing SDRAM hangs the unit on a white screen.
The other rigs map SDRAM from the start, so they can't see this.

Checked here:
1. ResetISR's section tables (__data_section_table, __bss_section_table): no section copied or
   zeroed into SDRAM.
2. Every static constructor, run in the image's order: no read or write of SDRAM.

A global placed in SDRAM with __NOINIT(EXTERNAL_RAM) must have no constructor: a type with
default member values gets one. Use raw bytes set by the owner, as arpfillCe.cpp's
writtenBytes and listsBytes do.

Usage: python tools/emu/test_static_init.py build/emu/TrackerPlus_MT_full.axf
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from machine import Machine, after_hooked_store  # noqa: E402
from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE  # noqa: E402
from unicorn.arm_const import UC_ARM_REG_PC  # noqa: E402

SDRAM = (0x80000000, 0x84000000)
failures = 0


def check(cond: bool, name: str, detail: str = "") -> None:
    global failures
    print(("PASS " if cond else "FAIL ") + name + (f" ({detail})" if detail and not cond else ""))
    if not cond:
        failures += 1


def in_sdram(a: int) -> bool:
    return SDRAM[0] <= a < SDRAM[1]


def name_at(m: Machine, addr: int) -> str:
    exact = [n for n, s in m.elf.symbols.items() if s.addr & ~1 == addr and not n.startswith("$")]
    if exact:
        return exact[0]
    best = None
    for n, s in m.elf.symbols.items():
        if s.addr <= addr < s.addr + max(s.size, 1) and (best is None or s.addr > best[1]):
            best = (n, s.addr)
    return f"{best[0]}+{addr - best[1]:#x}" if best else f"{addr:#010x}"


def main() -> int:
    m = Machine(Path(sys.argv[1]))
    # A few constructors set clocks and interrupts (CCM, NVIC), which the unit has from reset:
    # plain memory here, so every constructor runs to its end
    for base, size in ((0x40000000, 0x800000), (0xE0000000, 0x100000)):
        m.uc.mem_map(base, size)

    # 1. ResetISR's tables: data entries are (load, dest, length), bss entries (dest, length)
    data_start, data_end = m.addr("__data_section_table"), m.addr("__data_section_table_end")
    bss_start, bss_end = m.addr("__bss_section_table"), m.addr("__bss_section_table_end")
    data = [(m.r32(a + 4), m.r32(a + 8)) for a in range(data_start, data_end, 12)]
    bss = [(m.r32(a), m.r32(a + 4)) for a in range(bss_start, bss_end, 8)]
    bad = [f"data {d:#010x}+{n}" for d, n in data if n and in_sdram(d)] \
        + [f"bss {d:#010x}+{n}" for d, n in bss if n and in_sdram(d)]
    check(len(data) > 0 and len(bss) > 0, "ResetISR's section tables read",
          f"{len(data)} data, {len(bss)} bss")
    check(not bad, "no data or bss section in SDRAM", ", ".join(bad))

    # 2. the static constructors, with every SDRAM access recorded
    touched: list[tuple[int, int, str]] = []

    def on_access(uc, access, address, size, value, user):
        if access == UC_HOOK_MEM_WRITE or user == "write":
            after_hooked_store(uc)
        touched.append((uc.reg_read(UC_ARM_REG_PC), address, user))

    m.uc.hook_add(UC_HOOK_MEM_WRITE, on_access, "write", begin=SDRAM[0], end=SDRAM[1] - 1)
    m.uc.hook_add(UC_HOOK_MEM_READ, on_access, "read", begin=SDRAM[0], end=SDRAM[1] - 1)

    start, end = m.addr("__init_array_start"), m.addr("__init_array_end")
    ctors = [m.r32(a) & ~1 for a in range(start, end, 4)]
    errors = []
    by_ctor: dict[str, list[str]] = {}
    for f in ctors:
        before = len(touched)
        try:
            m.call(f, max_insns=30_000_000)
        except RuntimeError as e:
            errors.append(f"{name_at(m, f)}: {e}")
        for pc, addr, kind in touched[before:]:
            by_ctor.setdefault(name_at(m, f), []).append(f"{kind} {name_at(m, addr)} at {name_at(m, pc)}")
    check(len(ctors) > 0, f"{len(ctors)} static constructors found")
    check(not errors, "every static constructor ran to its end", "; ".join(errors[:5]))
    for ctor, hits in by_ctor.items():
        print(f"  {ctor}: {len(hits)} SDRAM accesses, first: {hits[0]}")
    check(not by_ctor, "no static constructor reads or writes SDRAM", ", ".join(by_ctor))

    print(f"{failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

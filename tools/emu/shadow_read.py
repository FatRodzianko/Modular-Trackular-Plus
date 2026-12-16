# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Reads of memory nothing has written yet, in the memory that holds junk at power-on.

On the unit the .noinit sections aren't written by the start-up (machine.py's power-on mode fills them
with junk), so a read before the owner's first write gets whatever was there. This keeps a map of the
bytes written since power-on, over every symbol in the .noinit sections smaller than LIMIT, and reports
the first read of a byte not yet written, once per symbol, with the function and the call chain.

Left out: the large buffers (CE's sample, delay and scratch memory, over LIMIT), which would make every
audio block a hook call, and the closed engines' pool (sound_rig.Guard): nothing reads or hooks in there.
Writes the rig makes from Python (the fake card's reads into firmware buffers) count as writes.

Deep tier only: every read and write in these ranges calls Python. Usage: boot_rig.py ... --shadow.
"""
from __future__ import annotations

from machine import after_hooked_store
from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

LIMIT = 256 * 1024
GAP = 4096                       # symbols closer than this share one range (and one pair of hooks)
SECTIONS = (".noinit", ".noinit_RAM2", ".noinit_RAM3", ".noinit_RAM4")
# Findings looked into, with what the firmware does: printed, but not a failure. A symbol goes here only
# with that written down; anything else fails.
KNOWN = {
    "_ZN12_GLOBAL__N_16recordE":
        "The lockup recorder's crash record (diagnostic builds, lockupRecorder.cpp), kept in RAM that no start "
        "clears on purpose, so the record a lockup saved is still there after the reset. describeRecord reads it "
        "first thing and trusts it only if its magic and checksum match; then it clears the magic. Junk fails "
        "the checksum. Found 2026-12-12",
    "seq": "CE's own (mtSequencer.cpp's Sequencer::strPattern seq[2]). On a card with no Workspace, "
           "createNewProjectInWorkspace saves the new pattern before anything wrote each step's two FX values "
           "and the reserved tempo float, so on the unit the Workspace's first pattern file holds junk there. "
           "The FX types are written 0, so it plays the same. Found 2026-12-12",
    "_ZN4mods8masterfx7plugins12_GLOBAL__N_15slotsE":
        "Master FX, open. With Master FX Off in mods.cfg, nothing clears the slots table at boot "
        "(startPlugins, whose forget() does, runs only when it's On), and masterfx::started -> apply -> "
        "plugins::installed reads each slot's active flag: junk on the unit. A non-zero one makes applySlot "
        "stop and reset CE's reverb, delay or limiter (stop, remove, runCe), which plays the same at boot. "
        "To fix: clear the table at boot whatever the switch. Found 2026-12-12",
}


WIDE_LIMIT = 2 * 1024 * 1024
# wide=True adds the audio blocks' pool: .dmabuffers isn't copied by ResetISR (linkerScript.ld), so it is junk
# at power-on too, and a flash restart leaves the old image's samples there
WIDE_SECTIONS = SECTIONS + (".dmabuffers",)


class ShadowRead:
    def __init__(self, m, guard_ranges=(), wide=False, heap=None, context=None):
        """Before any code runs (machine.py's reset), so every write is seen.
        wide: also .dmabuffers and the .noinit symbols up to WIDE_LIMIT (slow: every audio block's samples
        go through Python). heap: (rig address, size), the firmware's heap where the rig keeps it, reported as
        "heap+offset". context: a function naming who runs now ("boot", "main loop", "audio interrupt")."""
        self.m = m
        self.context = context or (lambda: "")
        limit = WIDE_LIMIT if wide else LIMIT
        sections = [m.elf.sections[n] for n in (WIDE_SECTIONS if wide else SECTIONS) if n in m.elf.sections]
        closed = [(a, b) for a, b, _ in guard_ranges]
        self.closed = closed
        candidates = [(s.addr, s.addr + s.size, n) for n, s in m.elf.symbols.items()
                      if s.size and not s.is_func and any(a <= s.addr < a + n for a, n in sections)
                      and not any(s.addr < b and a < s.addr + s.size for a, b in closed)]
        symbols = sorted(c for c in candidates if c[1] - c[0] <= limit)
        self.left_out = sorted(((hi - lo, n) for lo, hi, n in candidates if hi - lo > limit), reverse=True)
        spans = []
        for lo, hi, _name in symbols:
            if spans and lo - spans[-1][1] <= GAP:
                spans[-1][1] = max(spans[-1][1], hi)
            else:
                spans.append([lo, hi])
        self.heap = None
        if heap:
            base, size = heap
            pieces = [(base, base + size)]
            for a, b in closed:          # the closed engines' pool: no hooks in there (CLAUDE.md)
                pieces = [p for lo, hi in pieces for p in ((lo, min(hi, a)), (max(lo, b), hi)) if p[0] < p[1]]
            spans += [list(p) for p in pieces]
            self.heap = (base, base + size)
        self.symbols = symbols
        self.spans = [(lo, hi) for lo, hi in spans]
        self.written = {lo: bytearray(hi - lo) for lo, hi in self.spans}
        self.found = {}                 # symbol: (first read's function, call chain)
        self.pending = {}               # symbol: the bytes its first unwritten read got, until something writes them
        self.readers = {}               # symbol: {(function, who): [first address, bytes]}
        for lo, hi in self.spans:
            m.uc.hook_add(UC_HOOK_MEM_WRITE, self._on_write, lo, lo, hi - 1)
            m.uc.hook_add(UC_HOOK_MEM_READ, self._on_read, lo, lo, hi - 1)
        python_write = m.uc.mem_write
        m.junk_write = python_write      # the rig's junk (machine.fill_junk) isn't a write by the firmware

        def write(address, data):
            self._mark(address, len(data))
            return python_write(address, data)
        m.uc.mem_write = write

    def _mark(self, address, size):
        for lo, hi in self.spans:
            if address < hi and lo < address + size:
                a, b = max(address, lo), min(address + size, hi)
                self.written[lo][a - lo:b - lo] = b"\1" * (b - a)

    def _on_write(self, uc, access, address, size, value, lo):
        after_hooked_store(uc)
        self.written[lo][address - lo:address - lo + size] = b"\1" * size
        if self.pending:
            for name, (a, b) in list(self.pending.items()):
                if address < b and a < address + size:
                    self.found[name][6] = f"{self._reader(uc)} ({self.context()})"
                    del self.pending[name]

    def _reader(self, uc):
        pc = uc.reg_read(UC_ARM_REG_PC)
        if any(a <= pc < b for a, b in self.closed):
            return "a closed engine"     # no detail from inside them (CLAUDE.md)
        return self.m.describe(pc)

    def _region(self, address):
        """The section and the memory, as the unit has them."""
        if self.heap and self.heap[0] <= address < self.heap[1]:
            return "the heap, DTCM on the unit"
        memory = ("DTCM" if 0x20000000 <= address < 0x20080000 else "OCRAM" if 0x20200000 <= address < 0x20280000
                  else "SDRAM" if 0x80000000 <= address < 0x84000000 else "ITCM" if address < 0x20000 else "?")
        for name, (a, n) in self.m.elf.sections.items():
            if name and a <= address < a + n:
                return f"{name}, {memory}"
        return memory

    def _on_read(self, uc, access, address, size, value, lo):
        w = self.written[lo]
        off = address - lo
        if all(w[off:off + size]):
            return
        if self.heap and self.heap[0] <= address < self.heap[1]:
            where = f"heap+{address - self.heap[0]:#x}"
            name = "heap"
        else:
            where = self.m.describe(address)
            name = where.split("+")[0]
        unwritten = size - sum(w[off:off + size])
        if name not in self.found:
            by = self._reader(uc)
            chain = "" if by == "a closed engine" else self.m.backtrace(6)
            self.found[name] = [where, by, chain, 0, self._unwritten(name, lo), self.context(), None,
                                self._region(address)]
            self.pending[name] = (address, address + size)
        self.found[name][3] += unwritten
        reader = self._reader(uc).split("+")[0]
        key = (reader, self.context())
        readers = self.readers.setdefault(name, {})
        if key not in readers:
            readers[key] = [where, 0]
        readers[key][1] += unwritten
        w[off:off + size] = b"\1" * size       # report each byte once

    def _unwritten(self, name, lo, most=8):
        """The symbol's bytes not written yet, as offset ranges: what the first read could have got junk from."""
        s = self.m.elf.symbols.get(name)
        if s is None:
            return ""
        w = self.written[lo]
        ranges, start = [], None
        for i in range(s.size + 1):
            gap = i < s.size and not w[s.addr - lo + i]
            if gap and start is None:
                start = i
            elif not gap and start is not None:
                ranges.append(f"+{start:#x}..+{i:#x}")
                start = None
        return ", ".join(ranges[:most]) + (f" and {len(ranges) - most} more" if len(ranges) > most else "")

    def summary(self):
        covered = sum(hi - lo for lo, hi in self.spans)
        lines = [f"shadow read: {len(self.symbols)} symbols in {len(self.spans)} ranges, {covered} bytes; "
                 f"{len(self.found)} read before anything wrote them"]
        if self.heap:
            lines[0] += "; the heap included"
        if self.left_out:
            lines.append("  left out, too large to watch: " + ", ".join(f"{n} ({size} B)" for size, n in self.left_out[:8])
                         + (f" and {len(self.left_out) - 8} more" if len(self.left_out) > 8 else ""))
        for name, (first, by, chain, count, unwritten, context, writer, region) in sorted(self.found.items()):
            lines.append(f"  {'known: ' if name in KNOWN else 'NEW: '}{name} ({region}): {count} bytes, the first at "
                         f"{first}, read by {by}{' in the ' + context if context else ''}; {chain}")
            lines.append(f"    not yet written at the first read: {unwritten or '(no symbol)'}")
            lines.append(f"    first write to those bytes after it: {writer or 'none in this run'}")
            readers = self.readers.get(name, {})
            if len(readers) > 1:
                lines.append("    every reader of unwritten bytes: " + "; ".join(
                    f"{f} in the {who}, {n} B from {at}" for (f, who), (at, n) in
                    sorted(readers.items(), key=lambda kv: -kv[1][1])))
            if name in KNOWN:
                lines.append(f"    {KNOWN[name]}")
        return "\n".join(lines)

    def new(self):
        """Findings not looked into yet: the ones that fail a run."""
        return sorted(n for n in self.found if n not in KNOWN)

# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The unit's own start, up to SDRAM: ResetISR, then main until SEMC_ConfigureSDRAM has run.

All RAM starts as junk and only flash holds the image (machine.py's power-on mode). ResetISR copies the
data sections, zeroes the bss sections, fills the stack and runs the static constructors; main then sets
up the MPU, pins and peripherals, SDRAM among them. SDRAM is locked until SEMC_ConfigureSDRAM returns: the
boot header has no DCD (XIP_BOOT_HEADER_DCD_ENABLE=0), so on the unit an earlier access hangs on a white
screen (Arp Fill 1.0's first image).

Checked:
1. The run gets to main and through SEMC_ConfigureSDRAM, called from main's peripheral set-up, with no
   SDRAM read or write before it (a failure names the phase, the function and the symbol).
2. ResetISR left every section it's meant to as the image has it: the data sections match their flash
   copy, the bss sections are zero. The rest of RAM is still junk, as on the unit.
3. mtProject.maxTracksMode is 3 (16 tracks), from the static constructors, as machine.py's loaded mode
   assumes.
4. The stack the start used, both ways (the watermark from the base, and as Config's Profiler reads it).

tools/emu/test_static_init.py checks the same constructors one by one, and lists every one that touches
SDRAM, not only the first.

Usage: python tools/emu/test_power_on.py <firmware.axf> [--seed N | --seed none]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from machine import FLASH, MAX_TRACKS_MODE, MT_VALUES, Machine, default_junk_seed  # noqa: E402
from unicorn import UC_HOOK_CODE  # noqa: E402

failures = 0


def check(cond: bool, name: str, detail: str = "") -> None:
    global failures
    print(("PASS " if cond else "FAIL ") + name + (f" ({detail})" if detail else ""), flush=True)
    if not cond:
        failures += 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("axf")
    ap.add_argument("--seed", default=None, help="junk seed, or none for zeros (default: machine.py's)")
    args = ap.parse_args()
    seed = default_junk_seed() if args.seed is None else (None if args.seed == "none" else int(args.seed, 0))
    m = Machine(Path(args.axf), power_on=True, junk_seed=seed)
    print(f"junk seed {seed}; segments not loaded from flash (the boot ROM doesn't load them): "
          f"{[(hex(a), n) for a, n in m.skipped_segments]}")

    # ResetISR's tables: data entries are (load, run, length), bss entries (run, length). Checked when the
    # static constructors start: after that the constructors and main write to both.
    data_start, data_end = m.addr("__data_section_table"), m.addr("__data_section_table_end")
    bss_end = m.addr("__bss_section_table_end")
    data = [(m.r32(a), m.r32(a + 4), m.r32(a + 8)) for a in range(data_start, data_end, 12)]
    bss = [(m.r32(a), m.r32(a + 4)) for a in range(data_end, bss_end, 8)]
    seen = {}

    def at_constructors(uc, address, size, user):
        if seen:
            return
        seen["data"] = [f"{run:#010x}+{n}" for load, run, n in data
                        if n and FLASH[0] <= load < FLASH[0] + FLASH[1] and m.read(run, n) != m.read(load, n)]
        seen["bss"] = [f"{run:#010x}+{n}" for run, n in bss if n and any(m.read(run, n))]
    a = m.addr("__libc_init_array") & ~1
    m.uc.hook_add(UC_HOOK_CODE, at_constructors, begin=a, end=a)
    try:
        result = m.reset()
    except RuntimeError as e:
        check(False, "ResetISR and main reach SDRAM's set-up with no SDRAM access before it", str(e))
        print(f"{failures} failures")
        return 1
    print("phases (wall s):", result["phases"])
    check(True, "ResetISR and main reach SDRAM's set-up with no SDRAM access before it",
          f"{result['wall_s']} s")
    by = result["sdram_opened_by"] or ""
    check(by.startswith(("SEMC_init", "_ZL9SEMC_initv", "BOARD_InitPeripherals")),
          "SEMC_ConfigureSDRAM is called from main's peripheral set-up", f"from {by}, during {result['sdram_opened_in']}")
    check(result["stopped_in_main_at"].startswith("main"), "back in main after it", result["stopped_in_main_at"])

    check("data" in seen, "the static constructors ran (__libc_init_array)")
    check(not seen.get("data"), f"the {len(data)} data sections hold their flash copy when the constructors "
          "start", ", ".join(seen.get("data", [])))
    check(not seen.get("bss"), f"the {len(bss)} bss sections are zero when the constructors start",
          ", ".join(seen.get("bss", [])))
    if seed is not None and ".noinit" in m.elf.sections:
        a, n = m.elf.sections[".noinit"]
        check(any(m.read(a, min(n, 4096))), ".noinit (DTCM) still holds junk, as on the unit")

    if "_ZN9Sequencer18onMaxTracksChangedEh" in m.elf.symbols and "mtProject" in m.elf.symbols:
        value = m.r8(m.addr("mtProject") + MT_VALUES + MAX_TRACKS_MODE)
        check(value == 3, "mtProject.maxTracksMode is 3 after the static constructors", f"{value}")

    print(f"stack used by the start: {m.stack_deepest()} B to the deepest byte, {m.stack_profiler()} B as "
          f"Config reads it, of {m.stack_bounds()[1] - m.stack_bounds()[0]}")
    print(f"{failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

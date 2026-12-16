# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Each planted bug must fail the check meant to catch it (README.md here). Run after build_plants.sh.

    python tools/emu/plants/run_plants.py --project <source project> [--controls] [plant ...]

A plant that passes its check is a failure of this script: the check doesn't catch what it is for.
--controls also runs each plant with the check's cause taken away (zeros instead of junk, the same seed
twice), which must pass: that shows it's the junk, not something else in the plant, that fails it.
One run at a time (tests stay under 75 % of the CPU, CLAUDE.md).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EMU = HERE.parent
ROOT = EMU.parent.parent
sys.path.insert(0, str(EMU))

PY = sys.executable


def axf(plant):
    return ROOT / "build" / "emu" / f"plant_{plant}.axf"


def run(cmd, env=None):
    t = time.time()
    proc = subprocess.run([PY, *map(str, cmd)], capture_output=True, text=True,
                          env={**os.environ, **(env or {})})
    out = (proc.stdout + proc.stderr).strip().splitlines()
    return proc.returncode, out, time.time() - t


# plant: (what it is, the check that must fail, the words its output must hold, the control or None)
def plants(project):
    boot = EMU / "boot_rig.py"
    return {
        "sdram_ctor": ("a static constructor writes an SDRAM global",
                       lambda: [EMU / "test_power_on.py", axf("sdram_ctor")], "before main set SDRAM up", None),
        "sdram_data": ("ResetISR's data copy writes an initialised SDRAM global",
                       lambda: [EMU / "test_power_on.py", axf("sdram_data")], "before main set SDRAM up", None),
        "sdram_bss": ("ResetISR's bss zeroing writes a zeroed SDRAM global",
                      lambda: [EMU / "test_power_on.py", axf("sdram_bss")], "before main set SDRAM up", None),
        "junk_count": ("an SDRAM table's count used as a loop bound before it is set",
                       lambda: [boot, axf("junk_count"), "--blocks", 20], "",
                       ({"MT_JUNK_SEED": "none"}, lambda: [boot, axf("junk_count"), "--blocks", 20])),
        "junk_flag": ("a DTCM .noinit word read once before it is written: only one main loop's time changes",
                      lambda: [EMU / "test_junk_diff.py", axf("junk_flag"), project], "FAIL seeds",
                      ({}, lambda: [EMU / "test_junk_diff.py", axf("junk_flag"), project, "--seeds", "0x4D54,0x4D54"])),
        "stack": ("recursion of 48 frames of 256 bytes in the main loop",
                  lambda: [boot, axf("stack"), "--blocks", 20], "ceiling", None),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("plants", nargs="*")
    ap.add_argument("--project", type=Path, help="a source project; junk_flag needs one (the held project is made from it)")
    ap.add_argument("--controls", action="store_true")
    args = ap.parse_args()
    temp = Path(tempfile.mkdtemp(prefix="mt_plants_"))
    held = None
    if args.project:
        import make_masterfx_test_project as maker
        held = maker.make(args.project, temp, "held", keep_masterfx=True)
    table = plants(held)
    failed = 0
    for name in args.plants or table:
        what, check, words, control = table[name]
        if not axf(name).exists():
            print(f"FAIL {name}: {axf(name)} isn't built (build_plants.sh)")
            failed += 1
            continue
        if name == "junk_flag" and held is None:
            print(f"skip {name}: needs --project")
            continue
        code, out, secs = run(check())
        caught = code != 0 and (not words or any(words in line for line in out))
        print(f"{'caught' if caught else 'FAIL missed'} {name} ({what}), {secs:.0f} s")
        for line in [l for l in out if "FAIL" in l or "before main set SDRAM up" in l or "ceiling" in l][:4]:
            print(f"    {line[:220]}")
        if not caught:
            print("    " + "\n    ".join(out[-12:]))
            failed += 1
        if args.controls and control:
            env, cmd = control
            code, out, secs = run(cmd(), env)
            print(f"  control {'passes' if code == 0 else 'FAILS'} ({env or 'the same seed twice'}), {secs:.0f} s")
            if code != 0:
                print("    " + "\n    ".join(out[-12:]))
                failed += 1
    print(f"{failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Does anything read RAM before writing it? The same boot, Open and Play with different power-on junk.

On the unit, RAM the start-up doesn't write (the .noinit sections, the heap, SDRAM) holds whatever was
there: noise at power-on, or the last firmware's bytes after a reflash. machine.py's power-on mode fills it
with a seeded pattern. Code that reads such memory before writing it plays, saves or times differently
with another seed. Each run is sim_boot.py (boot, Open, Play on the virtual clock), so everything it
compares is the firmware's own doing: the audio block by block, the notes, the card's files afterwards,
the clock's event log, heap and pool use.

A difference names the first block or figure that differs. It isn't always a bug: then write down what
the firmware does with the memory it read, in docs/mt/PAST_FAILURES.md or the mod's plan, before
changing anything.

Usage: python tools/emu/test_junk_diff.py <firmware.axf> <project folder> [--seeds 0x4D54,0x5354] [--play 1.0]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# what the runs must agree on: sim_boot.py's result, without wall times, the seed, or hashes over all RAM
SAME = ("result", "card_after")
SAME_FINAL = ("booted", "notes", "blocks", "peak", "audio", "failures", "invariants", "sd_unexpected",
              "heap_used", "pool_peak", "free_heap", "log_hash", "irqs_out", "late", "held", "passes", "main_insns")


def run(axf, project, seed, play, folder):
    out = Path(folder) / f"seed_{seed}.json"
    cmd = [sys.executable, str(HERE / "sim_boot.py"), str(axf), str(project), "--play", str(play),
           "--junk-seed", str(seed), "--blocks-out", str(out)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if not out.exists():
        print(proc.stdout[-3000:], proc.stderr[-3000:])
        raise SystemExit(f"FAIL the run with junk seed {seed} stopped before writing its result")
    return json.loads(out.read_text())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("axf", type=Path)
    ap.add_argument("project", type=Path)
    ap.add_argument("--seeds", default="0x4D54,0x5354")
    ap.add_argument("--play", type=float, default=1.0)
    args = ap.parse_args()
    seeds = [int(s, 0) for s in args.seeds.split(",")]
    with tempfile.TemporaryDirectory(prefix="mt_junk_") as folder:
        runs = [run(args.axf, args.project, s, args.play, folder) for s in seeds]   # one after the other: CPU
    first = runs[0]
    print(f"seed {seeds[0]}: {first['out'].get('result')}, {len(first['block_sums'])} blocks, "
          f"stack {first['out'].get('stack')}")
    failures = 0
    for seed, other in zip(seeds[1:], runs[1:]):
        a, b = first["out"], other["out"]
        diffs = [f"{k}: {a.get(k)!r} / {b.get(k)!r}" for k in SAME if a.get(k) != b.get(k)]
        fa, fb = a.get("final", {}), b.get("final", {})
        diffs += [f"final.{k}: {fa.get(k)!r} / {fb.get(k)!r}" for k in SAME_FINAL if fa.get(k) != fb.get(k)]
        sa, sb = first["block_sums"], other["block_sums"]
        block = next((i for i, (x, y) in enumerate(zip(sa, sb)) if x != y), None)
        if block is None and len(sa) != len(sb):
            block = min(len(sa), len(sb))
        if block is not None:
            diffs.insert(0, f"audio differs from block {block} of {min(len(sa), len(sb))}")
        ok = not diffs and a.get("result") == "ok"
        print(("PASS " if ok else "FAIL ") + f"seeds {seeds[0]} and {seed} give the same run"
              + ("" if ok else ": " + "; ".join(diffs[:8]) + (f"; result {a.get('result')}" if a.get("result") != "ok" else "")))
        failures += not ok
    print(f"{failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

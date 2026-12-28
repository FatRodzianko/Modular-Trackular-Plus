# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""TR T0T's ready-made beats on a full Tracker+ build, booted as the unit powers on (docs/mt/TRTOT_PLAN.md 6). Each part
boots its own unit:

list    Every beat picked with the jog wheel, on a kit with the beat's own rows: the steps, lengths and FX are
        tools/docs/trtot_beats.py's, and the pattern is the model's.
played1, played2, played3
        Fill, then Play, for the beats with Rolls, late hits and note lengths: every note, a Roll's own included, plays
        within a microstep and a half of its place, on samples, a Slice sample and MIDI, on Own tracks and on Fewest;
        UK drill's Roll gets louder; a MIDI note with Gate Length ends when it says.
saved   A project keeps the beat by its own number: a new beat through a Save and a power-on, "Disco" as TR T0T 1.0
        numbered it, a beat of 1.0 that is gone, a saved beat; and, with --older, firmware from before these beats opens a new one as Custom with
        its steps and FX.

    python tools/emu/test_trtot_beats.py <axf> <source project> [--parts list,saved,played1,played2,played3] [--older <axf of 1.1>]

The source project is only read. What this can't show: how the beats sound.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs"))
import make_trtot_test_projects as projects  # noqa: E402
import test_trtot as tt  # noqa: E402
from test_arpfill_screen import labels  # noqa: E402
from test_trtot import FILL, INSTRUMENT_SIZE, MIDI1, RECORD, SLICE_MODE, SYNTH1, Run, check, compare, image, \
    instruments_of, records  # noqa: E402
from test_trtot_humanize import Timed, save  # noqa: E402
from test_trtot_screen import BEAT, BUTTON, ROW_SIZE, S_BEAT, S_FX, S_NAMES, S_ROWS, S_SIZE, S_STEP  # noqa: E402
import trtot_beats as beats  # noqa: E402
import trtot_model as model  # noqa: E402

LEVEL = {"X": 100, "x": 70, "g": 40, "-": 0}
READY = list(beats.P)


def kit_for(name: str, where: dict[str, tuple[int, int]]) -> list[model.Row]:
    """A kit with a row for each of the beat's lanes, on the instrument and sound `where` gives, or instruments 1-8"""
    lanes = list(beats.P[name][1])
    rows = [model.Row(name=beats.NAMES.index(l), instrument=where.get(l, (r + 1, 0))[0], sound=where.get(l, (0, 40 + r))[1],
                      track=1, length=16) for r, l in enumerate(lanes)]
    return rows + [model.Row(name=0, instrument=0) for _ in range(8 - len(rows))]


def with_beat(rows: list[model.Row], name: str) -> list[model.Row]:
    """The rows as picking the beat fills them"""
    length, lanes = beats.P[name]
    for row in rows:
        lane = beats.NAMES[row.name]
        row.length = length
        text = lanes.get(lane, "-" * length)
        row.steps = [LEVEL[c] for c in text] + [0] * (128 - length)
        row.fx = [(0, 0) + beats.FX.get(name, {}).get(lane, {}).get(i + 1, (0, 0)) for i in range(128)]
    return rows


def pick(run: Run, name: str) -> None:
    """The beat from the Beat page's list, from Custom"""
    run.u.to_page(BEAT)
    run.u.select(0)
    run.u.jog(READY.index(name) + 1)


def test_list(axf: Path, source: Path, tmp: Path, args) -> None:
    folder = projects.make(source, tmp, "TT2 Samples", 0x80, "ACD", (projects.MOD_TRTOT,), slice_sample=True)
    run = Run(axf, folder)
    s, m = run.settings(), run.m
    before = run.raw()
    bad = []
    for name in READY:
        rows = kit_for(name, {})
        run.put(rows, 0, model.OWN)
        if not run.open():
            bad.append(f"{name}: doesn't open")
            continue
        pick(run, name)
        with_beat(rows, name)
        data = bytes(m.read(s, S_SIZE))
        if name not in labels(run.u.r.shoot()):
            bad.append(f"{name}: not in the list as drawn")
        for r, row in enumerate(rows):
            if data[S_BEAT] != READY.index(name) + 1 or data[S_ROWS + r * ROW_SIZE + 4] != row.length \
                    or list(data[S_STEP + r * 128:S_STEP + r * 128 + 128]) != row.steps \
                    or data[S_FX + r * 512:S_FX + r * 512 + 512] != b"".join(bytes(f) for f in row.fx):
                bad.append(f"{name}: row {r + 1} isn't the table's")
        inst = instruments_of(run)
        _, _, left, out = model.fill(rows, inst, 0, model.OWN, 0, [0x80] * 16, 2)
        now = run.raw()
        for t, hits in out.items():
            got = run.steps(now, t, 0x80)
            if left or any(got[k] != hits[k] if k in hits else got[k][0] != -1 for k in range(0x80)):
                bad.append(f"{name}: track {t + 1} isn't the model's")
        run.cancel()
        if run.raw() != before:
            bad.append(f"{name}: Cancel leaves something")
    check(not bad, f"all {len(READY)} beats: the list, the steps, the lengths, the FX and the pattern", "; ".join(bad[:6]))


def notes_of(hits: dict[int, tuple], steps: int) -> list[tuple[float, int, int]]:
    """What a track plays, in microsteps from the pattern's start: (when, instrument, note), a Roll's notes until the next hit"""
    out = []
    at = sorted(hits)
    for i, k in enumerate(at):
        w = hits[k]
        first = k * 48 + model.start_of(w[3])
        for f, v in ((w[4], w[5]), (w[6], w[7])):
            if f == beats.LATE:
                first = k * 48 + model.start_of(v)
        end = at[i + 1] * 48 if i + 1 < len(at) else steps * 48
        period = next(({1: 48, 2: 24, 3: 16}[v % 9] for f, v in ((w[4], w[5]), (w[6], w[7])) if f == beats.ROLL), 0)
        out += [(x, w[1], w[0]) for x in (range(first, end, period) if period else (first,))]
    return out


PLAYED = [  # beat, layout, the rows not on their own sample
    ("Trap 1", model.OWN, {}), ("UK drill", model.OWN, {"CH": (MIDI1 + 1, 61)}),
    ("Electro", model.FEWEST, {"CH": (SLICE_MODE + 1, 2)}), ("Trap 4", model.OWN, {"CH": (MIDI1 + 1, 61)}),
    ("Techno 1", model.OWN, {"OH": (MIDI1 + 1, 61)}), ("Dub tech", model.FEWEST, {"OH": (MIDI1 + 1, 61)})]


def test_played(axf: Path, source: Path, tmp: Path, args, which: slice) -> None:
    folder = projects.make(source, tmp, "TT2 Samples", 0x40, "ACD", (projects.MOD_TRTOT,), slice_sample=True)
    run = Run(axf, folder)
    u, m = run.u, run.m
    m.write(m.addr("mtProject") + SLICE_MODE * INSTRUMENT_SIZE + tt.PLAY_MODE, bytes([tt.PLAY_MODE_SLICE]))
    timed = Timed(run)
    velocity: list[tuple[int, int]] = []
    run.r.watch(m.addr("_Z14sendMidiNoteOnhhhb"), lambda mm: velocity.append((timed.block, mm.arg(1) & 0xFF)))
    for name, layout, where in PLAYED[which]:
        rows = kit_for(name, where)
        run.put(rows, 0, layout)
        if not check(run.open(), f"{name}: TR T0T opens"):
            continue
        before = run.raw()
        pick(run, name)
        with_beat(rows, name)
        inst = instruments_of(run)
        out = compare(run, before, rows, inst, 0, layout, 0, [0x40] * 16, 0, 2, name)
        u.press(BUTTON[FILL])
        u.loops(4)
        velocity.clear()
        on = timed.take(1450)                                  # past step 33: every beat of 32 steps whole
        want: dict[tuple, list] = {}
        for t, hits in out.items():
            for x, i, n in notes_of(hits, 0x40):
                kind = "synth" if i >= SYNTH1 else "midi" if i >= MIDI1 else "sample"
                want.setdefault((kind, t if kind == "sample" else -1, n), []).append(x)
        got: dict[tuple, list] = {}
        for b, *key in on:
            got.setdefault(tuple(key), []).append(b)
        for key in want:
            want[key].sort()
        extra = sorted(set(got) - set(want))
        pairs = [(b, x) for key in want for b, x in zip(got.get(key, []), want[key])]
        n = len(pairs)
        mx, my = sum(p[1] for p in pairs) / n, sum(p[0] for p in pairs) / n
        micro = sum((p[1] - mx) * (p[0] - my) for p in pairs) / sum((p[1] - mx) ** 2 for p in pairs)
        start = my - micro * mx
        worst = max(((b - start) / micro - x for b, x in pairs), key=abs)
        end = (timed.stopped - start) / micro
        missing = [(key, x) for key in want for i, x in enumerate(want[key]) if x < end - 4 and i >= len(got.get(key, []))]
        check(not extra and not missing and n == len(on) and n > 20 and end > 33 * 48 and abs(worst) <= 1.5,
              f"{name}: every note within 1.5 microsteps of its place, no other",
              f"{n} notes of {len(on)} over {end / 48:.0f} steps, the furthest {worst:+.2f}; extra {extra[:3]}, missing {missing[:3]}")
        if name == "UK drill":
            roll = [v for b, v in velocity if 15 * 48 - 2 <= (b - start) / micro < 16 * 48 - 2]
            check(len(roll) == 3 and roll[0] < roll[1] < roll[2], "  its Roll on step 16 is three notes, each louder", str(roll))
        gates = beats.FX.get(name, {}).get("OH", {})
        if gates:
            lengths, bad = [], []
            for i, e in enumerate(timed.log):
                if e[0] != "on":
                    continue
                step = round((e[1] - start) / micro / 48) % beats.P[name][0] + 1
                ends = next((x for x in timed.log[i + 1:] if x[0] == "off" and x[2] == e[2]), None)
                if step in gates and ends is not None and ends[1] < timed.stopped:
                    lengths.append((step, round((ends[1] - e[1]) / micro, 1), gates[step][1] * 47 // 100))
            bad = [x for x in lengths if abs(x[1] - x[2]) > 1.5]
            check(len(lengths) > 4 and not bad, "  each open hat with Gate Length ends when it says", f"{bad or lengths}")
        u.loops(20)
        # the pattern as it was, for the next beat
        m.write(m.r32(run.current), before)


def test_saved(axf: Path, source: Path, tmp: Path, args) -> None:
    folder = projects.make(source, tmp, "TT2 Samples", 0x40, "ACD", (projects.MOD_TRTOT,), slice_sample=True)
    run = Run(axf, folder)
    m, name = run.m, "Dub tech"
    run.put(kit_for(name, {}), 0, model.OWN)
    check(run.open(), "TR T0T opens")
    pick(run, name)
    settings = bytes(m.read(run.settings(), S_SIZE))
    raw = run.raw()
    run.cancel()
    saved = save(run, "Projects", folder.name)
    rec = records(saved)
    check(rec[RECORD][1][0] == beats.IDS[name], f"a Save writes {name}'s own number", f"{rec[RECORD][1][0]}")
    card = {p: bytes(d) for p, d in run.r.sd.files.items()}
    again = Run(axf, folder, card=card)
    check(bytes(again.m.read(again.settings(), S_SIZE)) == settings and settings[S_BEAT] == READY.index(name) + 1,
          "a power-on reads the beat, its steps and its FX back")

    def patched(number: int, text: bytes = b"") -> dict:
        """The card with another beat number in the record, in the project and in the Workspace"""
        r = dict(rec)
        body = bytearray(rec[RECORD][1])
        body[0] = number
        body[4:4 + len(text)] = text
        r[RECORD] = (rec[RECORD][0], bytes(body))
        return {p: image(r) if p.endswith("mods.bin") else d for p, d in card.items()}
    for number, text, want in ((9, b"", "Disco"), (35, b"my beat\0", "my beat"), (28, b"", "Custom"), (200, b"", "Custom")):
        old = Run(axf, folder, card=patched(number, text))
        now = bytes(old.m.read(old.settings(), S_SIZE))
        check(old.open(), f"number {number}: TR T0T opens")
        old.u.to_page(BEAT)
        shown = labels(old.u.r.shoot())
        check(want in shown and now[S_ROWS:] == settings[S_ROWS:], f"number {number} is {want}, with the project's own steps",
              str(shown))
    if args.older is None:
        print("    not run: --older, firmware from before these beats")
        return
    old = Run(args.older, folder, card=card)
    now = bytes(old.m.read(old.settings(), S_SIZE))
    check(old.booted and now[S_BEAT] == 0 and now[S_ROWS:] == settings[S_ROWS:], f"{args.older.name}: Custom, with the steps and the FX")
    opened, now = old.open(), old.raw()
    check(opened and now[tt.TRACKS_AT:] == raw[tt.TRACKS_AT:], "and it writes the same pattern",
          str([(t + 1, k, a, b) for t in range(16) for k, (a, b) in enumerate(zip(old.steps(now, t, 0x40), old.steps(raw, t, 0x40))) if a != b][:6]))


PARTS = {"list": test_list, "saved": test_saved,
         **{f"played{k + 1}": (lambda *a, k=k: test_played(*a, slice(2 * k, 2 * k + 2))) for k in range(3)}}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("axf", type=Path)
    a.add_argument("project", type=Path)
    a.add_argument("--parts", default=",".join(PARTS))
    a.add_argument("--older", type=Path)
    args = a.parse_args()
    import test_trtot_screen as ts
    for part in args.parts.split(","):
        print(f"-- {args.axf.name}: {part} --", flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            PARTS[part](args.axf, args.project, Path(tmp), args)
    failures = tt.failures + ts.failures
    print(f"{failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

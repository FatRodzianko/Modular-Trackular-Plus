# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""TR T0T's Humanize on a full Tracker+ build, booted as the unit powers on (docs/mt/TRTOT_PLAN.md 4.9). Each part boots
its own unit:

pattern  "TT2 Samples", every kind of row test_trtot.py has, a MIDI instrument with an Offset, and percentages from 0 to
         100: the pattern against tools/docs/trtot_model.py at every Speed and Layout, with the cursor on track 4, on a
         selection, and with a track made short by Variable Track Length. Cancel puts it back.
play0, play60, play100, swing
         Fill, then Play, at 0, 60 and 100 %, and with Global Swing 66: every note of the model's is played, no other, each
         within a microstep and a half of its place: samples, slices, MIDI with an Offset, a synth. A hit with Gate Length
         is as long moved early or late as on time.
screen   Shift + Velocity and back, the jog, the pads and their light, All by Length's rule, the percentages beside the
         names, the hints, Fill and Undo.
fullest  The fullest Steps page's bytes, every row at 100 %.
themes   The percentages show on every theme of the card.
saved    Its record: there only while a row is over 0 %, through Save, Save As, a template and a power-on; and, with
         --older, a firmware from before Humanize opens the project with its kit and beat, fills on the steps, saves
         it, and the percentages are there again in this one.

    python tools/emu/test_trtot_humanize.py <axf> <source project> [--parts pattern,play0,play60,play100,swing,screen,fullest,themes,saved]
        [--older <axf from before Humanize>] [--shots <folder>]

The source project is only read. What this can't show: how it sounds and feels.
"""
from __future__ import annotations

import argparse
import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs"))
import make_trtot_test_projects as projects  # noqa: E402
import test_trtot as tt  # noqa: E402
from test_arpfill_screen import contrast, labels, too_wide  # noqa: E402
from test_trtot import FILL, INSTRUMENT_SIZE, MIDI1, PLAY, RECORD, SLICED, SLICE_MODE, SYNTH1, Run, check, compare, \
    instruments_of, records  # noqa: E402
from test_trtot_screen import BEAT, BUTTON, DELETE, DOWN, FRAME_BYTES, FX1, FX_CHANCE, FX_ROLL, KIT, NOTE, \
    ROW_LENGTH, ROW_SIZE, S_ACCENT, S_FX, S_HUMANIZE, S_ROWS, S_SIZE, S_SPEED, \
    S_STEP, SHIFT, STEPS, UP, TrUi, pattern_steps, shot_fn  # noqa: E402
import trtot_model as model  # noqa: E402

HUMANIZE_RECORD = 241
MOD_SWING = 4                           # Mod::swing
FX_GATE, FX_BREAK = 20, 13
HINT = "Humanize: how far hits land from their step, early or late"
SHIFT_HINT = "Solo: only to listen   Mute: left out by Fill   Humanize: timing"
PERCENTS = [0, 10, 20, 60, 100, 50, 50, 35]


def set_offset(run: Run, midi: int, value: int) -> None:
    """A MIDI instrument's Offset, found through CE's own getter"""
    m, f = run.m, run.m.addr("_ZN9Sequencer23getInstrumentMidiOffsetEh")
    project, seq = m.sym("mtProject"), m.addr("sequencer")
    for a in range(project.addr + MIDI1 * INSTRUMENT_SIZE, project.addr + project.size):
        was = m.r8(a)
        got = []
        for v in (1, 0):
            m.write(a, bytes([v]))
            got.append(m.call(f, seq, MIDI1 + midi) & 0xFF)
        m.write(a, bytes([was]))
        if got == [1, 0]:
            m.write(a, bytes([value]))
            return
    raise RuntimeError("no Offset field")


def test_pattern(axf: Path, source: Path, tmp: Path, args) -> None:
    folder = projects.make(source, tmp, "TT2 Samples", 0x40, "ACD", (projects.MOD_TRTOT, projects.MOD_TRACKLEN),
                           slice_sample=True)
    run = Run(axf, folder)
    m = run.m
    check(run.booted, "the project boots to the Pattern screen")
    m.write(m.addr("mtProject") + SLICE_MODE * INSTRUMENT_SIZE + tt.PLAY_MODE, bytes([tt.PLAY_MODE_SLICE]))
    set_offset(run, 0, 30)
    original = run.raw()
    rows = tt.kit()
    for row, percent in zip(rows, PERCENTS):
        row.humanize = percent
    rows[4].fx[2] = (FX_BREAK, 8, 0, 0)                 # stays on its step
    rows[4].fx[6] = (FX_GATE, 50, 0, 0)
    whole = [0x40] * 16
    inst, moved = None, set()
    case = 0
    for speed in range(len(model.SPEEDS)):
        for layout in (model.OWN, model.FEWEST):
            case += 1
            seed, t0 = 37 * case % 255 + 1, 3 * (case % 2)
            run.put(rows, speed, layout, seed)
            m.write(run.tp, bytes([t0]))
            name = f"Speed {speed}, {('Own tracks', 'Fewest')[layout]}, seed {seed}, cursor on track {t0 + 1}"
            if not check(run.open(), f"{name}: TR T0T opens"):
                continue
            if inst is None:
                inst = instruments_of(run)
                check(inst[MIDI1].offset == model.midi_offset(30) == 14 and sum(i.offset for i in inst) == 14,
                      "MIDI 1's Offset 30 is read as 14 microsteps, no other instrument has one", str(inst[MIDI1]))
            out = compare(run, original, rows, inst, speed, layout, t0, [0] * t0 + whole[t0:], 0, 2, name, seed=seed)
            moved |= {w[1] for hits in out.values() for w in hits.values() if w[3] >= 0}
            run.cancel()
            check(run.raw() == original, f"{name}: Cancel puts the pattern back")
    check(moved >= {0, SLICED, MIDI1, SLICE_MODE, SYNTH1 + 1}, "hits of every kind of instrument have moved", str(moved))
    m.write(run.tp, bytes([0]))

    # Variable Track Length: track 2 at 12 steps
    table = next(s.addr for n, s in run.r.syms.items() if "tracklen" in n and n.endswith("5tableE"))
    m.write(table + 16 * 1 + 1, bytes([12]))
    m.write(m.addr("_ZN4mods8tracklen13activePatternE"), struct.pack("<H", 0xFFFF))
    run.put(rows, 0, model.OWN, 99)
    if check(run.open(), "track 2 at 12 steps: TR T0T opens"):
        out = compare(run, original, rows, inst, 0, model.OWN, 0, [0x40, 12] + [0x40] * 14, 0, 2, "track 2 at 12 steps", seed=99)
        check(max(out[1]) < 12, "  none past its end", str(sorted(out[1])))
        run.cancel()
    m.write(table + 16 * 1 + 1, bytes([0]))
    m.write(m.addr("_ZN4mods8tracklen13activePatternE"), struct.pack("<H", 0xFFFF))

    # a selection: rows 0x08-0x17 from track 3
    run.put(rows, 3, model.FEWEST, 5)
    m.write(run.tp, bytes([2]))
    m.write(run.tp + tt.SELECT_STATE, bytes([2]))
    m.write(run.tp + tt.SELECT_START_TRACK, bytes([2]))
    m.write(run.tp + tt.SELECT_START_STEP, struct.pack("<h", 0x08))
    m.write(run.tp + tt.SELECT_END_TRACK, bytes([4]))
    m.write(run.tp + tt.SELECT_END_STEP, struct.pack("<h", 0x17))
    m.write(run.tp + tt.SELECT_COLUMN, bytes([0]))
    if check(run.open_direct(), "a selection: TR T0T opens"):
        compare(run, original, rows, inst, 3, model.FEWEST, 2, [0] * 2 + [16] * 14, 0x08, 2, "a selection, Triplet, Fewest", seed=5)
        run.cancel()
        check(run.raw() == original, "a selection: Cancel puts the pattern back")


# ---- played ------------------------------------------------------------------------------------------------
class Timed:
    """Note-ons and note-offs with the audio block each came in"""

    def __init__(self, run: Run):
        self.run, self.block = run, 0
        self.on: list[tuple] = []
        self.log: list[tuple] = []                       # MIDI's and the synths' both: ("on" or "off", block, note), in order
        self.stopped = 0
        r, m = run.r, run.m
        real = r.interrupt

        def interrupt(*a, **k):
            self.block += 1
            return real(*a, **k)
        r.interrupt = interrupt
        size = m.sym("instrumentPlayer").size // 8
        players = m.addr("instrumentPlayer")
        r.watch(m.addr("_ZN12playerEngine6noteOnEhaahhhh"), lambda mm: self.on.append(
            (self.block, "sample", (mm.arg(0) - players) // size, tt.sb(mm.arg(2) & 0xFF))))
        r.watch(m.addr("_Z14sendMidiNoteOnhhhb"), lambda mm: (self.on.append(
            (self.block, "synth" if mm.arg(3) & 0xFF else "midi", -1, mm.arg(0) & 0xFF)),
            self.log.append(("on", self.block, mm.arg(0) & 0xFF))))
        r.watch(m.addr("_Z15sendMidiNoteOffhhhb"), lambda mm: self.log.append(("off", self.block, mm.arg(0) & 0xFF)))

    def take(self, loops: int) -> list[tuple]:
        self.on.clear()
        self.log.clear()
        self.run.u.press(PLAY)
        self.run.u.loops(loops)
        self.stopped = self.block
        on = list(self.on)
        self.run.u.press(PLAY)
        self.run.u.loops(20)
        return on


def play_kit() -> list[model.Row]:
    def row(name, instrument, sound, steps, fx=(0, 0, 0, 0)):
        r = model.Row(name=name, instrument=instrument, sound=sound, track=1, length=16)
        for k in steps:
            r.steps[k] = 100
            r.fx[k] = fx
        return r
    return [row(0, 1, 36, (0, 4, 8, 12)), row(1, SLICED + 1, 3, (2, 6, 11)), row(2, MIDI1 + 1, 61, (1, 5, 9, 13)),
            row(3, SLICE_MODE + 1, 2, (3, 10)), row(4, SYNTH1 + 2, 50, (2, 7, 12)),
            row(5, SYNTH1 + 1, 53, (1, 5, 9, 13), (FX_GATE, 40, 0, 0)), model.Row(name=6), model.Row(name=7)]


def test_play(axf: Path, source: Path, tmp: Path, args, percent: int, seed: int, amount: int = 50) -> None:
    folder = projects.make(source, tmp, "TT2 Samples", 0x40, "ACD", (projects.MOD_TRTOT, MOD_SWING), slice_sample=True)
    run = Run(axf, folder)
    m, u = run.m, run.u
    m.write(m.addr("mtProject") + SLICE_MODE * INSTRUMENT_SIZE + tt.PLAY_MODE, bytes([tt.PLAY_MODE_SLICE]))
    set_offset(run, 0, 20)
    timed = Timed(run)
    offset = {"midi": model.midi_offset(20)}
    kind = lambda w: "synth" if w[1] >= SYNTH1 else "midi" if w[1] >= MIDI1 else "sample"  # noqa: E731
    name = f"{percent} %, seed {seed}" + (f", Global Swing {amount}" if amount != 50 else "")
    m.write(m.addr("_ZN4mods5swing8settingsE"), bytes([amount - 25]))
    rows = play_kit()
    for row in rows:
        row.humanize = percent
    run.put(rows, 0, model.OWN, seed)
    check(run.open(), f"{name}: TR T0T opens")
    inst = instruments_of(run)
    u.press(BUTTON[FILL])
    u.loops(4)
    out = model.fill(rows, inst, 0, model.OWN, 0, [0x40] * 16, 2, seed=seed)[3]
    on = timed.take(1300)

    def place(step: int, late: int) -> float:
        """In microsteps of a straight step; of a swung pair the first step is (amount + 50) % as long (test_swing.py)"""
        long = (amount + 50) / 100
        return step // 2 * 96 + (late * long if step % 2 == 0 else 48 * long + late * (2 - long))
    want: dict[tuple, list] = {}
    for t, hits in out.items():
        for step, w in sorted(hits.items()):
            k = kind(w)
            want.setdefault((k, t if k == "sample" else -1, w[0]), []).append(
                (place(step, model.start_of(w[3]) + offset.get(k, 0)), step, w[3]))
    got: dict[tuple, list] = {}
    for b, *key in on:
        got.setdefault(tuple(key), []).append(b)
    check(set(got) == set(want), f"{name}: every row plays, and nothing else", f"{sorted(got)} {sorted(want)}")
    pairs = [(b, *w) for key in want for b, w in zip(got.get(key, []), want[key])]
    # the take's start and its tempo, from all of its notes; each note is then checked against them
    n = len(pairs)
    x, y = sum(p[1] for p in pairs) / n, sum(p[0] for p in pairs) / n
    micro = sum((p[1] - x) * (p[0] - y) for p in pairs) / sum((p[1] - x) ** 2 for p in pairs)
    start = y - micro * x
    off = [((b - start) / micro - at, step, late) for b, at, step, late in pairs]

    worst = max(off, key=lambda o: abs(o[0]))
    end = (timed.stopped - start) / micro
    missing = [(key, w) for key in want for i, w in enumerate(want[key]) if w[0] < end - 4 and i >= len(got.get(key, []))]
    check(n > 35 and n == len(on) and not missing and abs(worst[0]) <= 1.5, f"{name}: each note within 1.5 microsteps of its place, none missing",
          f"{n} notes, a microstep is {micro:.3f} blocks, the furthest {worst[0]:+.2f} at step {worst[1] + 1}; missing {missing[:2]}")
    if amount != 50:
        return
    gate, lengths = 40 * 47 // 100, []
    for i, e in enumerate(timed.log):
        if e[0] == "on" and e[2] == 53:
            ends = next((x for x in timed.log[i + 1:] if x[0] == "off" and x[2] == 53), None)
            if ends is not None and ends[1] < timed.stopped:
                lengths.append((ends[1] - e[1]) / micro)
    where = want[("synth", -1, 53)][:len(lengths)]
    check(len(lengths) > 5 and all(abs(v - gate) <= 1.5 for v in lengths), f"{name}: each Gate Length 40 is {gate} microsteps",
          str([round(v, 1) for v in lengths]))
    if percent:
        check(any(step % 4 == 0 for _, step, _ in where) and any(step % 4 == 1 and late >= 0 for _, step, late in where),
              "  on early hits and on late ones", str(where))


# ---- the page ----------------------------------------------------------------------------------------------
def test_screen(axf: Path, source: Path, tmp: Path, args) -> None:
    folder = projects.make(source, tmp, "TT1 PERC", 0x40, "PERC", (projects.MOD_TRTOT,))
    u = TrUi(axf, folder)
    m = u.m
    check(u.start_project("TT1 PERC"), "TT1 PERC opens on the Pattern screen")
    args.shots.mkdir(parents=True, exist_ok=True)
    shot, s = shot_fn(u, args.shots), u.settings()
    empty = pattern_steps(u)
    percents = lambda: list(m.read(s + S_HUMANIZE, 8))  # noqa: E731
    seed = lambda: m.r8(s + S_HUMANIZE + 8)  # noqa: E731

    def value(name: str, f=None) -> str:
        t = labels(f or u.r.shoot())
        return t[t.index(name) + 1] if name in t else ""

    u.open_trtot()
    u.to_page(KIT)                                       # every row on S1, House 1
    u.select(0)
    u.jog(-1)
    u.select(2)
    u.jog(1)
    u.to_page(BEAT)
    u.select(0)
    u.jog(1)
    u.to_page(STEPS)
    grid = bytes(m.read(s, S_SIZE))
    on_grid = pattern_steps(u)
    check(percents() == [0] * 8 and seed() == 0 and beside(u.r.shoot()) == [], "a new project: 0 % on every row, and none beside the names")

    # Shift held, then Shift + Velocity
    u.press(DOWN)                                        # SN
    row = u.var("rowAt")
    u.r.press(SHIFT)
    u.loops(6)
    f = shot("60_shift")
    page = labels(f)
    check([value(t, f) for t in ("Solo", "Mute", "Humanize")] == ["Off", "Off", "0 %"] and SHIFT_HINT in f.strings(),
          "Shift held: Solo, Mute, Humanize 0 %, and the hint", f"{page} {f.strings()[:6]}")
    check(not too_wide(u, f), "  and they fit")
    u.r.release(SHIFT)
    u.loops(6)
    check("Velocity" in labels(u.r.shoot()), "let go: Velocity")
    before = u.var("column")
    u.press(BUTTON[2], shift=True)
    f = shot("61_humanize")
    check(before != 2 and u.var("column") == 2 and value("Humanize", f) == "0 %" and HINT in f.strings() and percents() == [0] * 8,
          "Shift + Velocity: the frame on Humanize, and it stays after Shift; nothing set yet", f"{labels(f)}")
    u.jog(10)
    f = shot("62_humanize_10")
    check(percents() == [0, 10, 0, 0, 0, 0, 0, 0] and seed() != 0 and value("Humanize", f) == "10 %" and beside(f) == ["10 %"],
          "the jog: SN at 10 %, beside its name", f"{percents()} seed {seed()} {beside(f)}")
    check(bytes(m.read(s, S_SIZE)) == grid and u.m.r8(s) == 1, "the beat and the kit aren't touched: still House 1")
    first = seed()
    seen = []
    for act in (lambda: u.press(BUTTON[2], shift=True), lambda: u.jog(200), lambda: u.press(BUTTON[2], shift=True),
                lambda: u.jog(-1), lambda: u.pad(47), lambda: u.pad(0), lambda: u.pad(10), lambda: u.pad(24)):
        act()
        seen.append(value("Humanize"))
    check(seen == ["11 %", "100 %", "0 %", "0 %", "100 %", "0 %", "21 %", "51 %"],
          "its button one on, 100 the last, then 0; the pads 0 to 100", str(seen))
    check(24 in u.lit and len(u.lit) == 1, "the value's pad is lit", str(sorted(u.lit)))
    check(first != 0 and seed() != 0, "a seed while it's over 0 %", f"{first}, {seed()}")
    u.press(DOWN)
    check(u.var("rowAt") == row + 1 and value("Humanize") == "0 %", "Down: the next row's, still Humanize", value("Humanize"))
    u.jog(20)

    # Note, Delete and the FX keys work as on Velocity
    was = bytes(m.read(s + S_STEP + (row + 1) * 128, 16))
    u.press(NOTE)
    changed = bytes(m.read(s + S_STEP + (row + 1) * 128, 16))
    check(changed != was and value("Humanize") == "20 %", "Note still sets the step")
    u.press(DELETE)
    check(m.r8(s + S_STEP + (row + 1) * 128) == 0 and percents()[row + 1] == 20, "Delete clears the step, not the percentage")
    # back to Velocity
    step = bytes(m.read(s + S_STEP, 8 * 128))
    u.press(BUTTON[2])
    f = shot("63_velocity")
    check("Velocity" in labels(f) and "Humanize" not in labels(f) and bytes(m.read(s + S_STEP, 8 * 128)) == step
          and beside(f) == ["51 %", "20 %"], "Velocity without Shift: back, nothing else changed; the percentages stay", str(beside(f)))
    u.press(BUTTON[2])
    check(bytes(m.read(s + S_STEP, 8 * 128)) != step and percents()[row + 1] == 20, "pressed again it's Velocity's own next value")
    velocity = bytes(m.read(s + S_STEP, 8 * 128))
    u.r.press(SHIFT)
    u.loops(3)
    for _ in range(5):                                   # CE's own: with Shift a turn of more than one click counts for more
        u.jog(1)
    u.r.release(SHIFT)
    u.loops(6)
    check(percents()[row + 1] == 25 and bytes(m.read(s + S_STEP, 8 * 128)) == velocity and "Velocity" in labels(u.r.shoot()),
          "Shift + jog on Velocity sets Humanize, then it's Velocity again", str(percents()))
    for how, leave in (("another column", lambda: u.press(BUTTON[1])), ("FX1", lambda: u.press(FX1)),
                       ("another page", lambda: (u.press(BUTTON[5]), u.to_page(STEPS)))):
        u.press(BUTTON[2], shift=True)
        on = "Humanize" in labels(u.r.shoot())
        leave()
        check(on and "Velocity" in labels(u.r.shoot()), f"{how}: Velocity again")

    # solo: black on yellow
    u.press(BUTTON[0], shift=True)
    f = shot("64_solo")
    color = next(c for x, y, _, t, c in f.texts if t.strip() == "25 %" and x < 76)
    check(color == 0, "a soloed row's percentage is black", f"{color:06X}")
    u.press(BUTTON[0], shift=True)

    # All, by Length's rule
    for _ in range(9):
        u.press(UP)
    check(u.var("allRows") == 1 and "Velocity" in labels(u.r.shoot()), "All: Velocity, gray")
    u.press(BUTTON[2], shift=True)
    f = shot("65_all")
    check(value("Humanize", f) == "51 %" and HINT in f.strings(), "Shift + Velocity on All: the highest row's", str(labels(f)))
    table = []
    for to in (30, 10, 60, 0, 40):
        u.jog(to - max(percents()))
        table.append(percents())
    check([p[:4] for p in table[:3]] == [[0, 30, 25, 0], [0, 10, 10, 0], [0, 60, 25, 0]],
          "down and up: SN follows, CP gets its 25 back, the rows at 0 stay", str(table))
    check(table[3] == [0] * 8 and table[4][1] == 40, "0 % on All: every row on time", str(table[3:]))
    old = seed()
    u.pad(0)
    check(percents() == [0] * 8 and seed() == 0 and pattern_steps(u) == pattern_steps(u), "the first pad: 0 %, and no seed")
    seeds = set()
    for _ in range(6):
        u.pad(10)
        seeds.add(seed())
        u.pad(0)
    check(len(seeds) > 1 and 0 not in seeds, "0 % and up again: other timings", f"{old}, {sorted(seeds)}")
    # opened again with every row at 0 %: all of them follow All
    u.press(BUTTON[6])
    u.open_trtot()
    u.to_page(STEPS)
    check("Velocity" in labels(u.r.shoot()), "opened again: Velocity")
    u.press(UP)
    u.press(BUTTON[2], shift=True)
    u.jog(20)
    f = shot("66_all_20")
    check(percents() == [20] * 8 and beside(f) == ["20 %"] * 4, "All to 20 %: every row", str(percents()))
    u.press(DOWN)
    u.jog(-20)
    u.press(UP)
    u.jog(10)
    check(percents() == [0] + [30] * 7, "KD to 0 %, All to 30 %: KD stays on its steps", str(percents()))
    u.jog(-10)

    # Fill writes what the preview played, one Undo takes it back
    preview = pattern_steps(u)
    check(preview != on_grid and any(n[4] >= 0 for v in preview.values() for n in v), "the preview has moved hits")
    u.press(BUTTON[7])
    check(u.var("opened") == 0 and pattern_steps(u) == preview, "Fill keeps the preview's timings")
    for _ in range(4):
        f = u.r.shoot()
        if "Undo" in labels(f):
            break
        u.press(BUTTON[7])
    u.press(BUTTON[next(x // 100 for x, y, _, t, _ in f.texts if t == "Undo" and y >= 420)])
    u.loops(10)
    check(pattern_steps(u) == empty, "Undo takes it back")



def on_steps(axf: Path, source: Path, tmp: Path, args):
    """The Steps page of a new kit, for the drawing"""
    u = TrUi(axf, projects.make(source, tmp, "TT1 PERC", 0x40, "PERC", (projects.MOD_TRTOT,)))
    check(u.start_project("TT1 PERC"), "TT1 PERC opens on the Pattern screen")
    args.shots.mkdir(parents=True, exist_ok=True)
    return u, u.m, u.settings(), shot_fn(u, args.shots)


def beside(f) -> list[str]:
    """The percentages by the rows' names, from the top"""
    return [t.strip() for x, y, _, t, _ in sorted(f.texts, key=lambda t: t[1]) if x < 76 and 92 <= y < 420 and t.strip().endswith("%")]


def test_fullest(axf: Path, source: Path, tmp: Path, args) -> None:
    u, m, s, shot = on_steps(axf, source, tmp, args)
    # the fullest page, every row at 100 %, soloed, a list held, and Shift
    for r in range(8):
        m.write(s + S_ROWS + r * ROW_SIZE + ROW_LENGTH, bytes([128]))
        m.write(s + S_STEP + r * 128, bytes([100]) * 128)
        m.write(s + S_ACCENT + r * 16, bytes([0xFF]) * 16)
        m.write(s + S_FX + r * 512, bytes([FX_ROLL, 1, FX_CHANCE, 50]) * 128)
    m.write(s + S_HUMANIZE, bytes([100] * 8 + [9]))
    u.open_trtot()
    u.to_page(STEPS)
    most = 0
    for name, before_, after_ in (
            ("70_fullest", lambda: None, lambda: None),
            ("71_fullest_humanize", lambda: u.press(BUTTON[2], shift=True), lambda: None),
            ("72_fullest_solo", lambda: u.press(BUTTON[0], shift=True), lambda: None),
            ("73_fullest_solo_shift", lambda: (u.r.press(SHIFT), u.loops(6)), lambda: (u.r.release(SHIFT), u.loops(6))),
            ("74_fullest_solo_held", lambda: u.hold(FX1), lambda: u.let_go(FX1)),
            ("75_fullest_all", lambda: (u.press(BUTTON[0], shift=True), [u.press(UP) for _ in range(9)],
                                        u.press(BUTTON[2], shift=True)), lambda: None)):
        before_()
        f = shot(name)
        check(beside(f) == ["100 %"] * 4 and not too_wide(u, f), f"  {name}: 100 % by the four names", str(beside(f)))
        most = max(most, f.bytes)
        after_()
    check(most <= 7950, "the fullest page is under the plan's 7,950 bytes", f"{most} of {FRAME_BYTES}")


def test_themes(axf: Path, source: Path, tmp: Path, args) -> None:
    """Every theme of the card, and CE's three"""
    u, m, s, shot = on_steps(axf, source, tmp, args)
    files = sorted((Path(__file__).resolve().parents[2] / "sd-card/System/Themes").glob("*.json"))
    u.r.sd.dirs.add("/System/Themes")
    for f in files:
        u.r.sd.files[f"/System/Themes/{f.name}"] = f.read_bytes()
    m.call(m.addr("_ZN12ThemeManager10scanThemesEv"), max_insns=300_000_000)
    count = m.call(m.addr("_ZN12ThemeManager13getThemeCountEv")) & 0xFF
    names = m.call(m.addr("_ZN12ThemeManager13getThemeNamesEv"))
    m.write(s + S_HUMANIZE, bytes([10, 20, 30, 40] * 2 + [9]))
    u.open_trtot()
    u.to_page(STEPS)
    u.press(DOWN)
    faint = []
    for index in range(count):
        m.call(m.addr("_ZN12ThemeManager10applyThemeEh"), index, max_insns=300_000_000)
        u.press(BUTTON[0], shift=True)                   # SN soloed
        f = shot(f"80_{index:02}")
        for x, y, _, t, c in f.texts:
            if x < 76 and 92 <= y < 420 and t.strip().endswith("%"):
                back = f.pixel(38, int(y))       # between the name and the percentage
                if contrast(c, back) < 2:
                    faint.append(f"{m.cstr(m.r32(names + 4 * index))}: {t} {c:06X} on {back:06X}")
        u.press(BUTTON[0], shift=True)
    check(count == 3 + len(files) and not faint, f"the percentages show on all {count} themes, a soloed row's too", str(faint[:4]))


# ---- saved -------------------------------------------------------------------------------------------------
def save(run: Run, where: str, name: str) -> bytes:
    m = run.m
    if where == "Templates":
        m.call(m.addr("_ZN12cFileManager15saveProjectCopyEPKcS1_b"), m.addr("newFileManager"), m.put_str(where),
               m.put_str(name), 0, max_insns=200_000_000)
    else:
        m.call(m.addr("_ZN12cFileManager11saveProjectEPcS0_"), m.addr("newFileManager"), m.put_str(where),
               m.put_str(name), max_insns=200_000_000)
    run.settle()
    return bytes(run.r.sd.files.get(f"{where}/{name}/mods.bin", b""))


def test_saved(axf: Path, source: Path, tmp: Path, args) -> None:
    folder = projects.make(source, tmp, "TT1 PERC", 0x40, "PERC", (projects.MOD_TRTOT,))
    run = Run(axf, folder)
    u, m = run.u, run.m
    s = run.settings()
    check(run.open(), "TR T0T opens")
    u.to_page(KIT)
    u.select(0)
    u.jog(-1)
    u.select(2)
    u.jog(1)
    u.to_page(BEAT)
    u.select(0)
    u.jog(3)                                             # House 3
    grid = pattern_steps(u)
    u.to_page(STEPS)                                     # TR T0T's record has the page it was left on
    run.cancel()
    without = save(run, "Projects", folder.name)
    rec = records(without)
    check(RECORD in rec and HUMANIZE_RECORD not in rec, "every row at 0 %: no Humanize record", str(sorted(rec)))

    check(run.open(), "TR T0T opens again")
    u.to_page(STEPS)
    u.press(UP)
    u.press(BUTTON[2], shift=True)
    u.jog(20)
    u.press(DOWN)
    u.jog(-20)                                           # KD on its steps
    settings = bytes(m.read(s, S_SIZE + 9))
    moved = pattern_steps(u)
    run.cancel()
    want = settings[S_HUMANIZE:]
    check(want[:8] == bytes([0] + [20] * 7) and want[8] != 0 and moved != grid, "KD at 0 %, the rest at 20 %", want.hex())
    saved = save(run, "Projects", folder.name)
    got = records(saved)
    check(got.get(HUMANIZE_RECORD) == (1, want) and got[RECORD] == rec[RECORD] and len(saved) == len(without) + 13,
          "a Save adds the record, 13 bytes; TR T0T's own is the same", f"{len(saved)} against {len(without)}")
    check(records(save(run, "Projects", "TT copy")) == got, "Save As carries it")
    check(records(save(run, "Templates", "TT template")).get(HUMANIZE_RECORD) == (1, want), "a template carries it")
    card = {p: bytes(d) for p, d in run.r.sd.files.items()}
    again = Run(axf, folder, card=card)
    check(again.booted and bytes(again.m.read(again.settings(), S_SIZE + 9)) == settings, "a power-on reads it back")
    check(again.open() and pattern_steps(again.u) == moved, "and the same hits move the same way")
    # every row to 0 %: the file is as before
    again.u.to_page(STEPS)
    again.u.press(UP)
    again.u.press(BUTTON[2], shift=True)
    again.u.pad(0)
    check(pattern_steps(again.u) == grid, "0 % on All: on the steps")
    again.cancel()
    check(save(again, "Projects", folder.name) == without, "and mods.bin is byte for byte what it was without Humanize")

    if args.older is None:
        print("    not run: --older, a firmware from before Humanize")
        return
    old = Run(args.older, folder, card=card)
    check(old.booted and bytes(old.m.read(old.settings(), S_SIZE)) == settings[:S_SIZE],
          f"{args.older.name}, from before Humanize: the kit and the beat are there")
    check(old.open() and pattern_steps(old.u) == grid, "it plays every hit on its step")
    old.u.to_page(BEAT)
    old.u.select(1)
    old.u.jog(1)                                         # Speed Half
    old.cancel()
    after = records(save(old, "Projects", folder.name))
    check(after.get(HUMANIZE_RECORD) == (1, want) and after[RECORD] != got[RECORD], "it saves its own edit, and leaves the Humanize record")
    back = Run(axf, folder, card={p: bytes(d) for p, d in old.r.sd.files.items()})
    now = bytes(back.m.read(back.settings(), S_SIZE + 9))
    check(back.booted and now[S_HUMANIZE:] == want and now[S_SPEED] == 1, "in this firmware again: the percentages, and that edit", now[S_HUMANIZE:].hex())


# each boots its own unit, so run_tests.py runs them side by side
PARTS = {"pattern": test_pattern, "play0": lambda *a: test_play(*a, 0, 0), "play60": lambda *a: test_play(*a, 60, 3),
         "play100": lambda *a: test_play(*a, 100, 8), "swing": lambda *a: test_play(*a, 60, 5, 66),
         "screen": test_screen, "fullest": test_fullest, "themes": test_themes, "saved": test_saved}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("axf", type=Path)
    a.add_argument("project", type=Path)
    a.add_argument("--parts", default=",".join(PARTS))
    a.add_argument("--older", type=Path)
    a.add_argument("--shots", type=Path, default=Path(__file__).resolve().parents[2] / "build/test_out/trtot_humanize")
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

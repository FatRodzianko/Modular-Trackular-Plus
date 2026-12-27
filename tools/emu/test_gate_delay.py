# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Gate Length on a note that starts late, on full Tracker+ builds: the mods build and plain CE.

CE read Gate Length (q) only on a step's first microstep, and a note delayed by m, a Micro-move FX or its MIDI
instrument's Offset starts on a later one, so it had no end. The fix is in Sequencer::play_microStep. The
sequencer runs as the audio interrupt runs it (test_legato.py's Rig); what it sends is caught at the MIDI note
calls (MIDI and synth) and at playerEngine::noteOn and noteOff (samples), so no sound is made.

(a) A delayed note lasts as long as the same note on time: sample, synth and MIDI, q in either FX column, every
    way to delay it. (b) Its end past the step's own. (c) An empty step with a delay leaves the note before alone.
(d) What had no gate still has none, and Roll, Chance, Rnd FX value, MIDI Chord, OFF steps and the step repeater.
(e) Legato. (f) A note recorded live after a gated one isn't cut. (g) Arp Fill's triplets, as it writes them.
(h) With --before (the same source without the fix): random patterns play the same, message for message, unless
    a step has both; then every note-on is still the same. No delay in them reaches the next step: (i) covers those.
(i) A delay of a whole step (m 99 and 100) or more (m with a MIDI Offset) reaches the next step. CE kept one delayed
    step per track, so it lost that note or the next step's. Now the next step's note on time always plays, and a
    note due with it gives way; a next step with its own delay starts the late note at once. Random patterns against
    late_model(). A note still to start when the take stops, or the track is muted, is dropped: CE played it in the
    next take instead of the first note, or kept every later note on time from playing.

Usage: python tools/emu/test_gate_delay.py <mods axf> [<plain CE axf>] [--before <mods axf without the fix>]
       [--parts lengths,neighbours,late,other,arpfill,random]
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs"))
from test_legato import EMPTY, MIDI1, NOTE_OFF, PLAIN, SAMPLE, SYNTH1, Rig as LegatoRig  # noqa: E402
import arpfill_model as model  # noqa: E402
import test_legato  # noqa: E402
import test_arpfill as ta  # noqa: E402

MICRO, ROLL, CHANCE, CHORD, RND_VALUE, GLIDE, GATE, ARP = 2, 3, 4, 14, 16, 19, 20, 21    # mtSequencer.h, enFxType
MICROSTEP = PLAIN / 48                   # blocks
WHO = (("sample", SAMPLE), ("synth", SYNTH1), ("MIDI", MIDI1))
SAMPLE_CH = 99                           # the log's channel for a sample track: 99 + the track

failures = 0


def check(ok: bool, name: str, detail: str = "") -> None:
    global failures
    print(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""), flush=True)
    failures += not ok


def gate(v: int) -> int:
    """CE's Gate Length in microsteps: mapClamped(v, 0, 100, 0, 47)"""
    return v * 47 // 100


class Rig(LegatoRig):
    def __init__(self, axf: Path):
        # the Legato rig's own stubs for these come first and lose the player's address (r0)
        quiet, test_legato.QUIET_PREFIXES = test_legato.QUIET_PREFIXES, tuple(
            x for x in test_legato.QUIET_PREFIXES if x not in ("_ZN12playerEngine6noteOn", "_ZN12playerEngine7noteOff"))
        try:
            super().__init__(axf)
        finally:
            test_legato.QUIET_PREFIXES = quiet
        m = self.m
        players, size = m.addr("instrumentPlayer"), m.sym("instrumentPlayer").size // 8
        for n in list(m.elf.symbols):
            if n.startswith("_ZN12playerEngine6noteOnE"):
                m.stub_function(m.addr(n), lambda mm: (self.log.append(
                    (self.block, "on", mm.arg(2) & 0xFF, SAMPLE_CH + (mm.arg(0) - players) // size, 0)), 0)[1])
            elif n.startswith("_ZN12playerEngine7noteOffE"):
                m.stub_function(m.addr(n), lambda mm: (self.log.append(
                    (self.block, "off", None, SAMPLE_CH + (mm.arg(0) - players) // size, 0)), 0)[1])

    def notes(self, steps: float = 14) -> list[tuple]:
        """[(note, start, length)] in microsteps from the take's start; length None: on until Stop"""
        return self.lengths(list(self.take(steps)))

    def lengths(self, log) -> list[tuple]:
        out = []
        for i, (b, k, n, ch, _) in enumerate(log):
            if k == "on":
                # a sample track plays one note at a time, so its next note ends the one before
                end = next((e[0] for e in log[i + 1:] if e[3] == ch and
                            (e[1] == "off" and e[2] in (n, None) or ch >= SAMPLE_CH)), None)
                out.append((n, b / MICROSTEP,
                            None if end is None or end >= self.stop_block else (end - b) / MICROSTEP))
        return out

    def find_byte(self, start: int, size: int, getter: str, *args) -> int:
        """Where a one-byte field is, through CE's own getter"""
        m, f = self.m, self.m.addr(getter)
        for a in range(start, start + size):
            was = m.r8(a)
            got = []
            for v in (1, 0):
                m.write(a, bytes([v]))
                got.append(m.call(f, self.seq, *args) & 0xFF)
            m.write(a, bytes([was]))
            if got == [1, 0]:
                return a
        raise RuntimeError(f"no field for {getter}")


def near(got, want) -> bool:
    return got is None and want is None or None not in (got, want) and abs(got - want) <= 1.3


def one(r: Rig, *steps, take: float = 14) -> list[tuple]:
    r.clear(16)
    for st, kw in steps:
        r.put(st, **kw)
    return r.notes(take)


def show(ns) -> str:
    return "; ".join(f"{n} at {s:.0f} for " + ("ever" if ln is None else f"{ln:.1f}") for n, s, ln in ns)


def test_lengths(r: Rig, tag: str) -> None:
    for who, ins in WHO:
        bad = []
        for v, columns in ((0, ("fx",)), (10, ("fx",)), (52, ("fx", "fx2")), (100, ("fx",))):
            for column in columns:
                q = {"note": 60, "instrument": ins, column: (GATE, v)}
                other = "fx2" if column == "fx" else "fx"
                for how, kw in (("on time", {}), ("m 0", {"micromove": 0}), ("m 49", {"micromove": 49}),
                                ("m 100", {"micromove": 100}), ("Micro-move FX 49", {other: (MICRO, 49)})):
                    got = one(r, (0, {**q, **kw}), take=2.5)
                    if len(got) != 1 or not near(got[0][2], max(1, gate(v))):
                        bad.append(f"q {v} in {column}, {how}: {show(got)}")
        check(not bad, f"{tag}: (a) {who}: a delayed note is as long as its gate, as on time", f"{len(bad)} of 25 wrong: "
              + bad[0] if bad else "25 cases")
    project = r.m.sym("mtProject")
    offset = r.find_byte(project.addr, project.size, "_ZN9Sequencer23getInstrumentMidiOffsetEh", MIDI1)
    r.m.write(offset, bytes([50]))
    got = one(r, (0, dict(note=60, instrument=MIDI1, fx=(GATE, 52))))
    r.m.write(offset, b"\0")
    check(near(got[0][2], 24), f"{tag}: (a) MIDI: delayed by its instrument's Offset", show(got))


def test_neighbours(r: Rig, tag: str) -> None:
    for who, ins in WHO:
        q100 = dict(note=60, instrument=ins, fx=(GATE, 100), micromove=49)
        rings = dict(note=60, instrument=ins)
        got = one(r, (0, q100))
        check(near(got[0][2], 47), f"{tag}: (b) {who}: q 100 and m 49 ends in the next step", show(got))
        got = one(r, (0, q100), (1, dict(note=64, instrument=ins)))
        check(near(got[0][2], 24), f"{tag}: (b) {who}: the next step's note still ends it first", show(got))
        got = one(r, (0, q100), (1, dict(instrument=ins, micromove=5)))
        check(near(got[0][2], 47), f"{tag}: (c) {who}: an empty step with m leaves that end alone", show(got))
        got = one(r, (0, rings), (2, dict(instrument=ins, micromove=20, fx=(GATE, 52))),
                  (4, dict(instrument=ins, fx2=(MICRO, 30), fx=(GATE, 10))), take=8)
        check(len(got) == 1 and got[0][2] is None,
              f"{tag}: (c) {who}: an empty step's q and delay don't end the note before", show(got))
        got = one(r, (0, dict(q100, fx=(GATE, 52))), (4, dict(note=62, instrument=ins, micromove=30)), take=8)
        check(len(got) == 2 and near(got[0][2], 24) and got[1][2] is None,
              f"{tag}: (d) {who}: a delayed note with no gate after one with a gate has no end", show(got))
        got = one(r, (0, rings), (2, dict(note=NOTE_OFF, instrument=ins, micromove=49, fx=(GATE, 52))))
        check(near(got[0][2], 120), f"{tag}: (d) {who}: a delayed OFF with a gate ends the note when it plays", show(got))


def test_whole_step(r: Rig, tag: str) -> None:
    """m 99 and 100 delay by all 48 microsteps, so the note starts on the next step's first one"""
    for m in (99, 100):
        late = dict(note=60, instrument=MIDI1, micromove=m)
        got = one(r, (0, late), (1, dict(instrument=MIDI1, fx=(GATE, 10))), take=8)
        check(len(got) == 1 and got[0][2] is None, f"{tag}: (b) m {m}, no gate: it doesn't take the next step's", show(got))
        got = one(r, (0, dict(late, fx=(GATE, 52))), (1, dict(instrument=MIDI1, fx=(GATE, 10))), take=8)
        check(len(got) == 1 and near(got[0][2], 24), f"{tag}: (b) m {m} and q 52: its own gate, not the next step's", show(got))
        got = one(r, (0, dict(note=60, instrument=MIDI1)), (2, dict(instrument=MIDI1, micromove=m)),
                  (3, dict(instrument=MIDI1, fx=(GATE, 10))), take=8)
        check(len(got) == 1 and got[0][2] is None,
              f"{tag}: (c) an empty step with m {m} before one with a gate: the note before isn't cut", show(got))


def delay(m: int, offset: int) -> int:
    """CE's delay in microsteps, for a step's m (-1: none) and its MIDI instrument's Offset (0: none)"""
    o = 1 + (offset + 1) * 45 // 100 if offset else 0
    return o if m < 0 else 1 + (m + 1) * 47 // 100 + o


def late_model(steps: list[tuple], total: int) -> list[tuple]:
    """[(microstep, note)] of what plays. steps: (note, delay), looped for `total` steps"""
    out, wait = [], None                 # wait: (when, note)
    for i in range(total):
        t = i * 48
        note, d = steps[i % len(steps)]
        if d:
            if wait:
                out.append((t, wait[1]))
            wait = (t + d, note)
        elif note != EMPTY:
            out.append((t, note))
            if wait and wait[0] <= t:
                wait = None
        if wait and wait[0] < t + 48:
            out.append(wait)
            wait = None
    return [(t, n) for t, n in out if n >= 0]


def test_late(r: Rig, tag: str) -> None:
    for who, ins in WHO:
        def n(k, **kw):
            return dict(note=k, instrument=ins, **kw)
        late = n(60, micromove=100)
        for name, steps, want in (
                ("the next step's note plays", [(0, late), (1, n(64))], [(64, 48)]),
                ("by Micro-move FX, the next step's note plays", [(0, n(60, fx=(MICRO, 100))), (1, n(64))], [(64, 48)]),
                ("next step delayed too: both play", [(0, late), (1, n(64, micromove=20))], [(60, 48), (64, 58)]),
                ("next step empty with a delay: it plays", [(0, late), (1, dict(instrument=ins, micromove=5))], [(60, 48)]),
                ("next step empty with an OFF FX: it plays", [(0, late), (1, dict(instrument=ins, fx=(1, 0)))], [(60, 48)]),
                ("next step's Chance 0: it plays", [(0, late), (1, n(64, fx=(CHANCE, 0)))], [(60, 48)]),
                ("next step empty: it plays", [(0, late)], [(60, 48)]),
                ("four in a row: all play", [(i, n(60 + i, micromove=100)) for i in range(4)],
                 [(60 + i, 48 * i + 48) for i in range(4)])):
            got = one(r, *steps, take=7)
            check([x[0] for x in got] == [w[0] for w in want] and all(abs(x[1] - w[1]) < 2 for x, w in zip(got, want)),
                  f"{tag}: (i) {who}: m 100, {name}", show(got))
        got = one(r, (0, n(50)), (1, late), (2, dict(note=NOTE_OFF, instrument=ins)), take=7)
        check(len(got) == 1 and near(got[0][2], 96), f"{tag}: (i) {who}: m 100, then OFF: silent from the OFF", show(got))
        got = one(r, (0, dict(late, fx=(GATE, 10))), (1, n(64, micromove=49, fx=(GATE, 52))), take=7)
        check(len(got) == 2 and near(got[0][2], 4) and near(got[1][2], 24),
              f"{tag}: (i) {who}: m 100, next step delayed too: each keeps its own gate", show(got))
        # the next step's Rnd FX value isn't for the late note: its arp keeps its own speed
        if who == "MIDI":
            alone = one(r, (0, n(60, micromove=100, fx=(CHORD, 5), fx2=(ARP, 10))), take=1.9)
            got = one(r, (0, n(60, micromove=100, fx=(CHORD, 5), fx2=(ARP, 10))),
                      (1, dict(instrument=ins, fx=(RND_VALUE, 40), fx2=(GATE, 50))), take=1.9)
            check([x[:2] for x in got] == [x[:2] for x in alone], f"{tag}: (i) {who}: m 100: the next step's Rnd FX value "
                  "isn't the late note's", f"{show(got)} / {show(alone)}")


def test_leftover(r: Rig, tag: str) -> None:
    m = r.m
    stop, play = (lambda: m.call(m.addr("_ZN9Sequencer4stopEv"), r.seq)), "_ZN9Sequencer11playPatternEh"
    muted = [0]
    m.stub_function(m.addr("_ZN9Sequencer18isTrackEngineMutedEh"), lambda mm: muted[0])

    def start():
        r.log, r.block = [], 0
        m.call(m.addr(play), r.seq, 0)

    for who, ins in WHO:
        for how in ("Stop", "Play again"):
            stop()
            r.clear(16)
            r.put(0, note=60, instrument=ins, micromove=90)
            start()
            r.run_blocks(PLAIN / 2)
            if how == "Stop":
                stop()
            r.clear(16)
            r.put(0, note=70, instrument=ins)
            r.put(2, note=72, instrument=ins)
            start()
            r.run_blocks(PLAIN * 4)
            r.stop_block = r.block
            got = r.lengths(r.log)
            check([x[0] for x in got] == [70, 72], f"{tag}: (i) {who}: {how} with a note still to start: "
                  "the next take plays its own notes", show(got))
        for length in (0.3, 1, 2.2):
            stop()
            r.clear(16)
            r.put(0, note=60, instrument=ins, micromove=90)
            for st in (4, 6):
                r.put(st, note=70 + st, instrument=ins)
            start()
            r.run_blocks(PLAIN * 0.7)
            muted[0] = 1
            r.run_blocks(PLAIN * length)
            muted[0] = 0
            r.run_blocks(PLAIN * 6)
            r.stop_block = r.block
            got = r.lengths(r.log)
            check([x[0] for x in got] == [74, 76], f"{tag}: (i) {who}: muted for {length} steps as a note was to start: "
                  "the notes after play", show(got))
    stop()


def test_late_random(r: Rig, tag: str, seeds: range) -> None:
    project = r.m.sym("mtProject")
    at = [r.find_byte(project.addr, project.size, "_ZN9Sequencer23getInstrumentMidiOffsetEh", MIDI1 + i) for i in (0, 1)]
    bad, count, crossed = [], 0, 0
    for seed in seeds:
        rng = random.Random(seed)
        r.clear(16)
        offsets, tracks = [rng.choice([0, 0, 30, 100]) for _ in range(8)], []
        for t in range(8):
            r.m.write(at[0] + t * (at[1] - at[0]), bytes([offsets[t]]))
            steps = []
            for st in range(16):
                x = rng.random()
                note = EMPTY if x < 0.3 else NOTE_OFF if x < 0.4 else t * 16 + st     # every note's own number
                m = rng.choice([-1, -1, 0, 50, 98, 99, 100])
                ins = MIDI1 + t if note != EMPTY or rng.random() < 0.5 else 0
                r.put(st, note=note, instrument=ins, micromove=m, track=8 + t)
                steps.append((note, delay(m, offsets[t] if ins else 0)))
                crossed += steps[-1][1] >= 48
            tracks.append(late_model(steps, 34))
        got = [(b / MICROSTEP, n) for b, k, n, *_ in r.take(33) if k == "on"]
        for t in range(8):
            a = [x for x in got if x[1] // 16 == t]
            b = [x for x in tracks[t] if x[0] < 33.4 * 48]
            count += len(b)
            if [x[1] for x in a][:len(b)] != [x[1] for x in b] or any(abs(x[0] - y[0]) > 2.5 for x, y in zip(a, b)):
                i = next((i for i, (x, y) in enumerate(zip(a, b)) if x[1] != y[1] or abs(x[0] - y[0]) > 2.5), min(len(a), len(b)))
                bad.append(f"seed {seed} track {t} Offset {offsets[t]}: at {i}, plays {a[i:i + 2]}, model {b[i:i + 2]}")
    for i in range(8):
        r.m.write(at[0] + i * (at[1] - at[0]), b"\0")
    check(not bad and crossed > 0, f"{tag}: (i) random delays, notes, OFFs and Offsets play as the model",
          f"{len(bad)} tracks wrong: " + "; ".join(bad[:3]) if bad else
          f"{len(seeds)} patterns, {count} notes, {crossed} steps delayed into the next")


def test_other_fx(r: Rig, tag: str) -> None:
    q = dict(note=60, instrument=MIDI1, fx=(GATE, 52))
    got = one(r, (0, dict(q, fx2=(CHANCE, 0), micromove=49)))
    check(got == [], f"{tag}: (d) Chance 0: the delayed note doesn't play", show(got))
    got = one(r, (0, dict(note=60, instrument=MIDI1, fx=(CHORD, 5), fx2=(GATE, 52), micromove=49)))
    check(len(got) > 2 and all(near(x[2], 24) for x in got), f"{tag}: (d) MIDI Chord: every note ends at the gate", show(got))
    # Rnd FX value picks the gate: the same take on time and delayed picks the same (one seed)
    pair = [one(r, (0, dict(q, fx2=(RND_VALUE, 40), **d)), take=4) for d in ({}, dict(micromove=49))]
    check(near(pair[0][0][2], pair[1][0][2]) and not near(pair[0][0][2], 24),
          f"{tag}: (d) Rnd FX value: a delayed note takes the length picked", f"on time {show(pair[0])}, delayed {show(pair[1])}")
    # Roll sets its own length, with or without a gate, and an empty delayed step doesn't change it
    for v in (1, 2, 4):
        on_time, delayed, gated = [one(r, (0, dict(note=60, instrument=MIDI1, fx=(ROLL, v), **d)), take=2)
                                   for d in ({}, dict(micromove=49), dict(micromove=49, fx2=(GATE, 10)))]
        lengths = [[x[2] for x in y[:2]] for y in (on_time, delayed, gated)]
        check(len(on_time) > 2 and all(near(a, b) and near(a, c) for a, b, c in zip(*lengths)),
              f"{tag}: (d) Roll {v}: its notes keep its length, delayed or gated", f"{show(on_time[:2])} / {show(gated[:2])}")
    # the performance step repeater plays the note again with the same gate
    for d in ({}, dict(micromove=49)):
        r.m.call(r.m.addr("_ZN9Sequencer15setStepRepeaterEha"), r.seq, 0, 9)
        got = one(r, (0, dict(q, fx=(GATE, 10), **d)), take=5)
        r.m.call(r.m.addr("_ZN9Sequencer15setStepRepeaterEha"), r.seq, 0, 0)
        check(len(got) > 3 and all(near(x[2], 4) for x in got[1:-1]),    # CE repeats the first a microstep in
              f"{tag}: (d) the step repeater, {'delayed' if d else 'on time'}: every repeat ends at the gate", show(got[:4]))


def test_slides(r: Rig, tag: str) -> None:
    if not r.mods:
        return
    r.set_switch(True)
    for d in ({}, dict(micromove=49)):
        for g in (None, 52):
            old = dict(note=60, instrument=MIDI1, fx=(GATE, g) if g else (0, 0), **d)
            r.clear(16)
            r.put(0, **old)
            r.put(4, note=64, instrument=MIDI1, fx=(GLIDE, 1))
            log = list(r.take(8))
            on = next(b for b, k, n, _, _ in log if k == "on" and n == 64)
            slides = any(e[0] == on and e[1] == "off" and e[2] == 60 and
                         log.index(e) > next(i for i, x in enumerate(log) if x[1] == "on" and x[2] == 64) for e in log)
            check(slides == (g is None), f"{tag}: (e) Legato, old note {'delayed' if d else 'on time'}, "
                  f"{'gate over' if g else 'no gate'}: {'slides' if g is None else 'no slide'}", str(log[:5]))
    r.set_switch(False)


def test_live(r: Rig, tag: str) -> None:
    """(f) handleNoteOn while recording, on the track of a gated note that has ended"""
    m = r.m
    name = next(n for n in m.elf.symbols if n.startswith("_ZN9Sequencer12handleNoteOnE"))
    for n in ("_ZN12cFileManager24storePatternUndoRevisionEv", "_ZN12cFileManager29setActualPatternStructChangedEv"):
        m.stub_function(m.addr(n), lambda mm: 0)
    rec = r.find_byte(r.seq, m.sym("sequencer").size, "_ZN9Sequencer5isRecEv")
    for d in ({}, dict(micromove=20)):
        r.clear(16)
        r.put(0, note=60, instrument=MIDI1, fx=(GATE, 52), **d)
        m.call(m.addr("_ZN9Sequencer4stopEv"), r.seq)
        r.log, r.block = [], 0
        m.call(m.addr("_ZN9Sequencer11playPatternEh"), r.seq, 0)
        r.run_blocks(PLAIN * 2.3)
        m.write(rec, b"\1")
        m.call(m.addr(name), r.seq, 1, 72, 100, 5, max_insns=50_000_000)
        r.run_blocks(PLAIN * 3)
        m.write(rec, b"\0")
        r.stop_block = r.block
        got = [x for x in r.lengths(r.log) if x[0] == 72]
        m.call(m.addr("_ZN9Sequencer4stopEv"), r.seq)
        check(len(got) == 1 and got[0][2] is None,
              f"{tag}: (f) recording live after a gated note {'started late' if d else 'on time'}: the pad's note holds",
              show(got) or str(r.log))


def arp_steps(axf: Path, time: str, percent: int, rhythm=(100,)) -> tuple[bytes, dict]:
    """What the firmware's own Arp Fill writes on track 1, compared with the model"""
    u = ta.Ui(axf)
    u.r.clear(16)
    u.r.put(0, 0, 0, note=40)
    u.m.write(u.r.step_at(0, 0, 0) + 1, bytes([MIDI1]))
    before = u.r.image(0)
    u.s.set_track(0)
    assert u.open()
    st = u.m.addr("_ZN4mods7arpfill13settingsStoreE")
    u.m.write(st + 5, bytes([model.DIVISIONS.index(time), percent]))
    u.m.write(st + ta.RHYTHM_LENGTH, bytes([len(rhythm)]))
    u.m.write(st + ta.LEVEL, bytes(rhythm))
    u.jog(1)
    u.jog(-1)
    w = model.fill(model.Settings(time=time, gate=percent, rhythm=list(rhythm)), 16)
    buf = 0 if u.r.image(0) != before else 1
    bad = ta.matches(u, buf, 0, 0, 16, w, MIDI1, before[ta.tl.TRACK0 + 1:ta.tl.TRACK0 + 129])
    check(not bad, f"(g) Arp Fill {time}, Gate {percent}%: the steps are the model's", "; ".join(bad[:3]))
    return u.m.read(u.r.step_at(buf, 0, 0), 128), w


def test_arpfill(r: Rig, tag: str, axf_mods: Path) -> None:
    for time, percent, rhythm in (("1/12", 50, (100,)), ("1/12", 50, (100, 0)), ("3/32", 50, (100,)), ("1/6", 30, (100,))):
        raw, w = arp_steps(axf_mods, time, percent, rhythm)
        want = float(model.interval(time)) * percent / 100 * 48
        for who, ins in WHO:
            r.clear(16)
            for i in range(16):
                step = bytearray(raw[i * 8:i * 8 + 8])
                step[1] = ins if step[0] < 128 else step[1]
                r.put_raw(0, 0, i, bytes(step))
            got = r.notes(15.4)            # and half a step: up to the pattern's end
            hits = [x for x in w.values() if x.num >= 0]
            bad = [x for x in got if x[2] is not None and abs(x[2] - want) > 2 or x[2] is None and x[1] + want < 15.7 * 48]
            check(len(got) == len(hits) and not bad,
                  f"{tag}: (g) Arp Fill {time}, Gate {percent}%, rhythm {list(rhythm)}, {who}: every note is {want:.0f} microsteps",
                  f"{len(bad)} of {len(got)} wrong: {show(bad[:3])}" if bad else f"{len(got)} notes")


def random_pattern(r: Rig, seed: int, both: bool) -> None:
    """Every FX but those that change the take's length. both: a step may have a gate and a delay"""
    rng = random.Random(seed)
    r.clear(16)
    for track in range(16):
        kind = rng.choice([SAMPLE, MIDI1 + track % 4, SYNTH1 + track % 3]) if track < 8 else MIDI1 + track
        for st in range(16):
            x = rng.random()
            note = EMPTY if x < 0.35 else NOTE_OFF if x < 0.42 else rng.randrange(36, 84)
            fx = []
            for _ in range(2):
                y = rng.random()
                t = 0 if y < 0.4 else GATE if y < 0.6 else MICRO if y < 0.65 else rng.randrange(1, 46)
                if t in (13, 15, 17):    # Break, Tempo, Swing
                    t = 0
                fx.append((t, rng.randrange(101)))
            mm = rng.choice([-1, -1, 0, rng.randrange(101)])
            mm, fx = min(mm, 98), [(t, min(v, 98)) if t == MICRO else (t, v) for t, v in fx]    # test_late has the rest
            if not both and any(t == GATE for t, _ in fx):
                mm, fx = -1, [(0, 0) if t == MICRO else (t, v) for t, v in fx]
            r.put(st, note=note, instrument=kind, fx=fx[0], fx2=fx[1], micromove=mm, track=track,
                  volume=rng.choice([-1, rng.randrange(101)]))


def test_random(axf: Path, before: Path, tag: str, seeds: range) -> None:
    same, ons, held, more, count = [], [], [], 0, 0
    # CE keeps some of a track's state from one take into the next, so the patterns meant to differ get their own rigs
    for both in (False, True):
        new, old = Rig(axf), Rig(before)
        for seed in seeds:
            logs = []
            for r in (new, old):
                r.clear(16)              # without the fix, a note still to start at Stop plays in the next take
                r.take(2)
                random_pattern(r, seed, both)
                logs.append(list(r.take(33)))
            a, b = logs
            if not both:
                count += len(a)
                if a != b:
                    i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                    same.append(f"seed {seed}: at {i}, now {a[i:i + 2]}, before {b[i:i + 2]}")
            else:
                if [e for e in a if e[1] == "on"] != [e for e in b if e[1] == "on"]:
                    ons.append(seed)
                more += sum(e[1] == "off" for e in a) - sum(e[1] == "off" for e in b)
    check(not same, f"{tag}: (h) no step with both: every message as before the fix", "; ".join(same[:3]) or f"{len(seeds)} patterns, {count} messages")
    check(not ons, f"{tag}: (h) steps with both: every note-on as before the fix", f"seeds {ons}" if ons else f"{more} more note-offs")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("mods", type=Path)
    p.add_argument("ce", type=Path, nargs="?")
    p.add_argument("--before", type=Path)
    p.add_argument("--seeds", type=int, default=20)
    p.add_argument("--first-seed", type=int, default=0)
    p.add_argument("--parts", default="lengths,neighbours,late,other,arpfill,random")
    a = p.parse_args()
    parts = a.parts.split(",")
    for axf in filter(None, (a.mods, a.ce)):
        tag = "mods" if axf == a.mods else "plain CE"
        r = Rig(axf)
        if "lengths" in parts:
            test_lengths(r, tag)
        if "neighbours" in parts:
            test_neighbours(r, tag)
            test_whole_step(r, tag)
        if "late" in parts:
            test_late(r, tag)
            test_late_random(r, tag, range(a.first_seed, a.first_seed + a.seeds))
            test_leftover(Rig(axf), tag)
        if "other" in parts:
            test_other_fx(r, tag)
            test_slides(r, tag)
            test_live(Rig(axf), tag)
        if "arpfill" in parts:
            test_arpfill(r, tag, a.mods)
    if a.before and "random" in parts:
        test_random(a.mods, a.before, "mods", range(a.first_seed, a.first_seed + a.seeds))
    print(f"{failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Writes core/mods/tests/trtot_vectors.inc: random kits and beats and what the plan's model (trtot_model.py)
writes for each, for the firmware's host test (test_trtot.cpp) to match.

Each vector is a run of int16 values: speed, layout, first track, Middle C, Sample accent, Humanize's seed, the 16 tracks'
region lengths, then each of the 8 rows: name, instrument (0 none, else CE's + 1), its kind, slices, sample (0/1),
Volume (a MIDI instrument's own velocity) and Offset in microsteps, sound, track, length, Humanize, accent instrument, its kind, slices, sample, Volume and
Offset, accent sound, the steps (length of them), the accents
(length of 0/1), the FX count and each FX (step, then its 4 bytes). Then what the model gives: the 8 rows' Plays
on and tracks (-1 none), the hits left out, the tracks written (a 16-bit mask, as two bytes, low first), each
row's tracks the same way, the rows with a hit left out (a mask), how
many steps are written and each (track, step, note, instrument, V, m, then the 4 FX bytes). The list ends with
-32768.

    python tools/docs/trtot_vectors.py
"""
from __future__ import annotations

import random
from pathlib import Path

from trtot_model import (BEAT_SLICE, FEWEST, FX_ROLL, MAX_LENGTH, MIDI, MUTED, NAMES, NOTE, OWN, PERC, ROWS, SLICE, SPEEDS,
                         TRACKS, Instrument, Row, fill, midi_offset)

OUT = Path(__file__).resolve().parents[2] / "core" / "mods" / "tests" / "trtot_vectors.inc"
COUNT = 220
PLAIN = 70               # these with every row's Humanize at 0 %


def instruments(rng: random.Random) -> list[Instrument]:
    out = []
    for i in range(67):
        if i < 48:
            kind = rng.choice([NOTE, NOTE, BEAT_SLICE, SLICE])
            out.append(Instrument(kind, rng.randrange(1, 49) if kind in (BEAT_SLICE, SLICE) else 0, True,
                                  rng.choice([50, 50, 0, 1, 100, rng.randrange(0, 101)])))
        elif i < 64:
            out.append(Instrument(MIDI, 0, False, rng.choice([127, 127, 64, 100, 1, 0, rng.randrange(128)]),
                                  offset=midi_offset(rng.choice([0, 0, 1, 20, rng.randrange(101)]))))
        else:
            out.append(Instrument(rng.choice([PERC, PERC, NOTE]), 0, False))
    return out


def random_row(rng: random.Random, inst: list[Instrument]) -> Row:
    row = Row()
    row.name = rng.randrange(len(NAMES))
    row.instrument = rng.choice([0, rng.randrange(1, 68), rng.randrange(1, 68), rng.randrange(65, 68)])
    row.sound = rng.randrange(0, 128)
    if row.instrument and inst[row.instrument - 1].kind in (BEAT_SLICE, SLICE):
        row.sound = rng.randrange(0, 48)
    row.track = rng.choice([1, 1, 1, 1, 0, rng.randrange(2, 18)])
    row.length = rng.choice([16, 16, 32, 12, 64, rng.randrange(1, MAX_LENGTH + 1)])
    if row.instrument and rng.random() < 0.4:
        row.accent_instrument = rng.choice([row.instrument, rng.randrange(1, 68)])
        row.accent_sound = rng.randrange(0, 128)
        if inst[row.accent_instrument - 1].kind in (BEAT_SLICE, SLICE):
            row.accent_sound = rng.randrange(0, 48)
    density = rng.random()
    for i in range(row.length):
        if rng.random() < density:
            v = rng.choice([100, 100, 70, 40, rng.randrange(1, 101)])
            row.steps[i] = v | (MUTED if rng.random() < 0.1 else 0)
            row.accents[i] = rng.random() < 0.2
        if rng.random() < 0.08:
            row.fx[i] = (rng.randrange(1, 40), rng.randrange(0, 128), rng.choice([0, rng.randrange(1, 40)]),
                         rng.randrange(0, 128))
        elif rng.random() < 0.05:
            row.fx[i] = (0, 0, FX_ROLL, rng.choice([0, 9, 2, 21, rng.randrange(0, 54)]))
    return row


def main() -> None:
    rng = random.Random(20261218)
    values: list[int] = []
    for n in range(COUNT):
        inst = instruments(rng)
        rows = [random_row(rng, inst) for _ in range(ROWS)]
        seed = 0
        if n >= PLAIN:
            seed = rng.randrange(1, 256)
            for row in rows:
                row.humanize = rng.choice([0, 10, 20, 20, 50, 100, rng.randrange(101)])
        speed = rng.randrange(len(SPEEDS))
        layout = rng.choice([OWN, FEWEST])
        t0 = rng.choice([0, 0, 0, rng.randrange(TRACKS)])
        middle_c = rng.randrange(4)
        sample_accent = rng.choice([10, 10, 0, 50, rng.randrange(0, 51)])
        full = rng.choice([16, 16, 32, 64, rng.randrange(1, 129)])
        region = [rng.choice([full, full, full, rng.randrange(0, full + 1)]) for _ in range(TRACKS)]
        values += [speed, layout, t0, middle_c, sample_accent, seed] + region
        for row in rows:
            def info(i: int) -> list[int]:
                if i == 0:
                    return [0, 0, 0, 0, 0]
                return [inst[i - 1].kind, inst[i - 1].slices, int(inst[i - 1].sample), inst[i - 1].volume,
                        inst[i - 1].offset]
            values += [row.name, row.instrument] + info(row.instrument) + [row.sound, row.track, row.length, row.humanize]
            values += [row.accent_instrument] + info(row.accent_instrument) + [row.accent_sound]
            values += row.steps[:row.length] + [int(a) for a in row.accents[:row.length]]
            fx = [(i, f) for i, f in enumerate(row.fx[:row.length]) if f[0] or f[2]]
            values.append(len(fx))
            for i, f in fx:
                values += [i, *f]
        on: list[set] = [set() for _ in range(ROWS)]
        left: set = set()
        status, track, left_out, out = fill(rows, inst, speed, layout, t0, region, middle_c, sample_accent, seed, on, left)
        mask = sum(1 << t for t in out)
        values += status + track + [left_out, mask & 0xFF, mask >> 8]
        for tracks in on:
            bits = sum(1 << t for t in tracks)
            values += [bits & 0xFF, bits >> 8]
        values.append(sum(1 << r for r in left))
        steps = [(t, s, w) for t in sorted(out) for s, w in sorted(out[t].items())]
        values.append(len(steps))
        for t, s, w in steps:
            values += [t, s, *w]
    values.append(-32768)
    body = ",\n".join(", ".join(str(v) for v in values[i:i + 24]) for i in range(0, len(values), 24))
    OUT.write_text("// Written by tools/docs/trtot_vectors.py from tools/docs/trtot_model.py. Don't edit by hand.\n"
                   "static const int16_t kVectors[] = {\n" + body + "\n};\n", encoding="utf-8", newline="\n")
    print(COUNT, "vectors,", len(values), "values")


if __name__ == "__main__":
    main()

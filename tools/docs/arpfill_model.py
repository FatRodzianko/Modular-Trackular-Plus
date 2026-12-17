# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Arp Fill's rules (docs/mt/ARPFILL_PLAN.md, section 5) on plain numbers.

The mockups (mockups_arpfill.py) draw what this model writes, so the pictures follow the plan. It is
also the reference the firmware's host tests will be checked against when the mod is built.

Times are in steps, as Fractions, from the first step of the region being filled. Rounding is half up
(as the firmware's integer maths), and Random uses a 32-bit xorshift, so the firmware's rules
(core/mods/arpfill.cpp) give exactly what this model gives. CE's numbers it
copies: a step is 48 microsteps (mtSequencer.cpp), Micro-move m waits map(m + 1, 0, 100, 1, 48)
microsteps, the Gate Length FX (q) ends a note mapClamped(v, 0, 100, 0, 47) microsteps after it starts,
and the scales are core/source/scales.h's scaleDef.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction as F

MICRO = 48

# core/source/scales.h, scaleDef: bit n = n semitones above the root
SCALE_DEF = [
    0b111111111111, 0b010110101101, 0b101010110101, 0b011010101101, 0b101011010101, 0b010111010101,
    0b010101101011, 0b010110101011, 0b010110110011, 0b011010110101, 0b101010101101, 0b100110101101,
    0b101110110101, 0b011010111101, 0b111010110101, 0b010011101001, 0b001010011101, 0b010010101001,
    0b001010010101, 0b100111001101, 0b011011001101, 0b101011010011, 0b010110101011, 0b010101010101,
    0b101101101101, 0b010101011011, 0b000110001101, 0b010010100011, 0b001010100101, 0b010001100011,
    0b101101101101, 0b001010001101, 0b011011010101, 0b100110110011, 0b010110110001, 0b100111001101,
    0b101010101011, 0b100110101011, 0b110101010011,
]
SCALE_NAMES = [
    "Chromatic", "Minor", "Major", "Dorian", "Lyd Maj", "Lyd Min", "Locrian", "Phrygian ", "PhrygDom",
    "Mixlydian", "Melo Min", "Harm Min", "BeBopMaj", "BeBopDor", "BeBopMix", "Blues Min", "Blues Maj",
    "Penta Min", "Penta Maj", "Hung Min", "Ukrainian", "Marva", "Todi", "Wholetone", "Dim", "SLocrian",
    "Hirajoshi", "In Sen", "Yo", "Iwato", "WholeHalf", "Kumoi", "Overtone", "DoubHarm", "Indian",
    "GypsyMin", "NeapoMaj", "NeapoMin", "Enigmatic",
]
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def note_name(n: int) -> str:
    """CE's mtNotes: C0 is note 0"""
    return f"{NOTE_NAMES[n % 12]}{n // 12}"


def scale_steps(scale: int) -> list[int]:
    """The scale's notes as semitones above the root. Chromatic stacks chords as Major does."""
    mask = SCALE_DEF[2 if scale == 0 else scale]
    return [i for i in range(12) if mask >> i & 1]


def half_up(x: F) -> int:
    return int((x + F(1, 2)) // 1)


class XorShift:
    """xorshift32, as the firmware's"""

    def __init__(self, seed: int):
        self.x = seed & 0xFFFFFFFF or 1

    def next(self) -> int:
        x = self.x
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= x >> 17
        x ^= (x << 5) & 0xFFFFFFFF
        self.x = x
        return x


# ---- chords --------------------------------------------------------------------------------------------
# Type: the user's own notes ("Custom"), scale steps above the degree (stacked in the scale), or a fixed shape
# (CE's chordDef value 1-29)
TYPES = {"Triad": (0, 2, 4), "7th": (0, 2, 4, 6), "9th": (0, 2, 4, 6, 8), "6th": (0, 2, 4, 5), "Power": (0, 4)}
STORED = {"Triad": 0, "7th": 1, "9th": 2, "6th": 3, "Power": 6, "Custom": 36}    # arpfill.h's numbers; a shape: 6 + value
# core/source/mtChordDefs.h, values 1-29: chordDef (bit n = n semitones above the root)
CHORD_DEF = [0b0000000010000101, 0b0000000100000101, 0b0000000001001001, 0b0000000010001001,
             0b0000000010010001, 0b0000000100010001, 0b0000000010100001, 0b0000010000100001,
             0b0001000000100001, 0b0000000011000001, 0b0001000010000001, 0b0100000010000001,
             0b0000001010000101, 0b0000010010000101, 0b0000100010000101, 0b0000001001001001,
             0b0000010001001001, 0b0000000110001001, 0b0000001010001001, 0b0000010010001001,
             0b0000100010001001, 0b0000001010010001, 0b0000010010010001, 0b0000100010010001,
             0b0000001100010001, 0b0000010100010001, 0b0000100100010001, 0b0000010010100001,
             0b0000100010100001]
# The same shapes' names, from CE's help for the MIDI Chord FX (arpfill.cpp's kTypeNames)
SHAPE_NAMES = ["Sus2", "Sus2#5", "Dim", "Min", "Maj", "Aug", "Sus4", "Stack 4", "Open4", "Sus#4", "Open5", "OpenSus2",
               "6sus2", "Sus2b7", "Sus2maj7", "Dim7", "m7b5", "m(b6)", "Min6", "Min7", "mMaj7", "Maj6", "Dom7", "Maj7",
               "Aug add6", "Aug7", "AugMaj7", "7sus4", "Sus4maj7"]
TYPE_NAMES = ["Custom"] + list(TYPES) + SHAPE_NAMES     # the Type list
INVERSIONS = ["Root", "1st", "2nd", "3rd"]


@dataclass
class Chord:
    degree: int                 # 1-based scale degree
    type: str = "Triad"
    inversion: int = 0
    steps: int = 16             # how long the chord lasts, 1-128 steps (default: a bar)
    order: str | None = None    # None = "Same": Note Order's All
    start: int = 1              # which note of the order's cycle the chord starts on, 1-based
    own: tuple[int, ...] = ()   # Custom's notes, in semitones from the degree's note


def stored_type(name: str) -> int:
    return STORED[name] if name in STORED else 7 + SHAPE_NAMES.index(name)


def chord_tones(root: int, scale: int, chord: Chord) -> list[int]:
    steps = scale_steps(scale)
    n = len(steps)
    tones = []
    if chord.type in TYPES:
        for off in TYPES[chord.type]:
            j = chord.degree - 1 + off
            tones.append(root + steps[j % n] + 12 * (j // n))
    else:
        j = chord.degree - 1
        base = root + steps[j % n] + 12 * (j // n)
        if chord.type == "Custom":
            tones = [base + i for i in chord.own]
        else:
            shape = CHORD_DEF[SHAPE_NAMES.index(chord.type)]
            tones = [base + i for i in range(16) if shape >> i & 1]
    inv = min(chord.inversion, len(tones) - 1)
    for _ in range(inv):                    # the lowest note goes up an octave
        tones = tones[1:] + [tones[0] + 12]
    if inv:                                 # as CE's MIDI Chord inversions: it ends on the chord's root
        tones = [t - 12 for t in tones]
    return sorted(set(tones))


def roman(root: int, scale: int, chord: Chord) -> str:
    """I..VII, upper case for a major 3rd, lower for a minor one, o diminished, + augmented"""
    if chord.type == "Custom":
        return "Custom"
    numerals = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
    base = chord_tones(root, scale, Chord(chord.degree, "Triad"))  # the numeral is the scale chord's
    third, fifth = base[1] - base[0], base[2] - base[0]
    name = numerals[chord.degree - 1]
    if third == 3:
        name = name.lower() + ("o" if fifth == 6 else "")  # CE's fonts are ASCII: no degree sign
    elif fifth == 8:
        name += "+"
    return name + {"7th": "7", "9th": "9", "6th": "6", "Power": "5"}.get(chord.type, "")


# ---- the arp's note order --------------------------------------------------------------------------------
ORDERS = ["Up", "Down", "Up-Down", "Down-Up", "Converge", "Diverge", "Random"]


def sequence(tones: list[int], octaves: int, order: str) -> list[int]:
    notes = sorted({t + 12 * o for o in range(octaves) for t in tones})
    if order == "Down":
        return notes[::-1]
    if order == "Up-Down":
        return notes + notes[-2:0:-1] if len(notes) > 2 else notes
    if order == "Down-Up":
        return notes[::-1] + notes[1:-1] if len(notes) > 2 else notes[::-1]
    if order in ("Converge", "Diverge"):
        out, lo, hi = [], 0, len(notes) - 1
        while lo <= hi:
            out.append(notes[lo])
            if lo != hi:
                out.append(notes[hi])
            lo, hi = lo + 1, hi - 1
        return out if order == "Converge" else out[::-1]
    return notes        # Up; Random picks from these


# ---- time ------------------------------------------------------------------------------------------------
# A whole note is 16 steps (CE: 4 steps a beat). N/bar: the bar is CE's metronome bar.
DIVISIONS = ["1/16", "1/12", "3/32", "1/8", "1/6", "3/16", "1/4", "5/16", "1/3", "3/8", "1/2", "3/4", "1/1"]
# Config -> Mods -> Arp Fill -> Time names "Triplet, dotted": the same lengths by their note names. 5/16 has none.
ALT_NAMES = {"1/12": "1/8T", "3/32": "1/16D", "1/6": "1/4T", "3/16": "1/8D", "1/3": "1/2T", "3/8": "1/4D",
             "3/4": "1/2D"}


def time_name(time: str, alt: bool = False) -> str:
    return ALT_NAMES.get(time, time) if alt else time


def interval(time: str, bar_steps: int = 16) -> F:
    if time.endswith("/bar"):
        return F(bar_steps, int(time[:-4]))
    a, b = time.split("/")
    return F(16 * int(a), int(b))


def micromove_for(frac: F) -> int | None:
    """The m that starts a note closest to `frac` of a step late; None for on the step"""
    want = half_up(frac * MICRO)
    if want == 0:
        return None
    want = min(want, MICRO - 1)
    return next(m for m in range(101) if 1 + (m + 1) * 47 // 100 >= want)


def gate_fx_for(length: F) -> int:
    """The q value that ends a note `length` steps (under 1) after it starts"""
    want = min(half_up(length * MICRO), 47)
    return next(v for v in range(101) if v * 47 // 100 >= want)


# ---- the fill --------------------------------------------------------------------------------------------
REST, TIE = 0, 101

# CE's FX, by number (mtSequencer.h's enFxType): the largest value of each (getFxMax), and the smallest where it
# isn't 0 (getFxMin). test_arpfill.py checks both against the firmware. 13, Break pattern, isn't in CE's list.
FX_MAX = {t: v for t, v in enumerate((
    None, 0, 100, 53, 174, 100, 47, 100, 127, 127, 127, 127, 127, None, 67, 200, 255, 75, 100, 100, 100, 33, 100, 23, 28,
    47, 1, 100, 100, 100, 100, 100, 100, 28, 198, 28, 28, 127, 100, 16, 48, 255, 255, 255, 255, 100)) if v is not None}
FX_MIN = {15: 4, 17: 25, 39: 4}
FX_MICROMOVE, FX_VOLUME, FX_GATE = 2, 18, 20
# With an OFF: Off, CC/Macro a-e and f, Tempo, Swing, the sends, Panning, Micro-tune
FX_WITH_OFF = {1, 8, 9, 10, 11, 12, 37, 15, 17, 30, 32, 31, 34}


@dataclass
class Settings:
    root: int = 48                        # C4 in CE's names (C0 = 0)
    scale: int = 1
    chords: list[Chord] = field(default_factory=lambda: [Chord(1)])
    octaves: int = 1
    order: str = "Up"
    time: str = "1/16"
    gate: int = 50                        # %, 101 = Hold
    velocity: int | None = None           # None = Inst (the V column left empty at 100 %)
    rhythm: list[int] = field(default_factory=lambda: [100])
    instruments: list[int | None] = field(default_factory=list)  # per rhythm step; None: the fill's
    place: str = "Exact"
    seed: int = 1
    rests: str = "Mute note"              # Project Settings: a rest or tie uses up its note; "Move note": it doesn't
    fx: list[tuple[int, int] | None] = field(default_factory=list)  # per rhythm step: CE's FX number and value


@dataclass
class Written:
    note: str = ""          # "C4", "OFF"
    m: int | None = None
    v: int | None = None
    q: int | None = None    # Gate Length FX value
    instrument: int | None = None  # the rhythm step's own, or None: the fill's
    num: int = -1           # the note as a number: -4 for OFF
    fx: tuple[int, int] | None = None   # the rhythm step's FX, in FX 2


def in_range(n: int) -> int:
    """A note outside 0-127 moves by octaves into range"""
    while n > 127:
        n -= 12
    while n < 0:
        n += 12
    return n


def fill(s: Settings, length: int, bar_steps: int = 16) -> dict[int, Written]:
    """What Arp Fill writes into a region of `length` steps: step -> its note, m, V and q"""
    step_i = interval(s.time, bar_steps)
    used = []
    for c in s.chords:
        if c.degree == 0:
            break
        used.append(c)
    spans, t = [], F(0)
    for c in used:
        spans.append((t, t + c.steps, c))
        t += c.steps
    cycle = t
    rnd = XorShift(s.seed)

    def chord_at(time: F):
        tt = time % cycle
        for start, end, c in spans:
            if start <= tt < end:
                return start + (time - tt), c
        raise AssertionError

    # slots: start time, rhythm value, the note it plays
    slots = []
    k, last_chord_start, idx, last = 0, None, 0, None
    while k * step_i < length:
        t = k * step_i
        start, c = chord_at(t)
        if start != last_chord_start:
            last_chord_start, idx = start, 0
        order = c.order or s.order
        seq = [in_range(n) for n in sequence(chord_tones(s.root, s.scale, c), s.octaves, order)]
        first = (c.start - 1) % len(seq)
        if order == "Random" and idx > 0:
            choices = [n for n in seq if n != last] or seq
            note = choices[rnd.next() % len(choices)]
        else:                               # Random's first note is the Start note too
            note = seq[(first + idx) % len(seq)]
        ri = k % len(s.rhythm)
        r = s.rhythm[ri]
        inst = s.instruments[ri] if ri < len(s.instruments) else None
        slots.append((t, r, note, inst, s.fx[ri] if ri < len(s.fx) else None))
        if r not in (REST, TIE):
            last = note
        if s.rests == "Mute note" or r not in (REST, TIE):
            idx += 1                        # Move note: the next note that plays takes this one
        k += 1

    def place(t: F) -> tuple[int, int | None]:
        if s.place == "Snap":
            return int((t + F(1, 2)) // 1), None
        whole = int(t // 1)
        m = micromove_for(t - whole)
        return whole, m

    out: dict[int, Written] = {}
    hits = [i for i, (_, r, _, _, _) in enumerate(slots) if r not in (REST, TIE)]
    for h_i, i in enumerate(hits):
        t, r, note, inst, fx = slots[i]
        ties = 0
        while i + 1 + ties < len(slots) and slots[i + 1 + ties][1] == TIE:
            ties += 1
        step, m = place(t)
        if step >= length:                  # Snap rounds a note in the region's last half step past its end
            continue
        if s.velocity is None:
            v = None if r == 100 else r            # the firmware scales the instrument's own; shown as r %
        else:
            v = (s.velocity * r + 50) // 100
        w = Written(note_name(note), m, v, instrument=inst, num=note, fx=fx)
        if fx and fx[0] == FX_MICROMOVE:    # the step's own takes over, so the column stays empty
            w.m = None
        if fx and fx[0] == FX_VOLUME:
            w.v = None
        out[step] = w
        next_t = slots[hits[h_i + 1]][0] if h_i + 1 < len(hits) else None
        if s.gate == TIE or (fx and fx[0] == FX_GATE):
            continue
        end = t + F(s.gate, 100) * step_i * (1 + ties)
        if next_t is not None and end >= next_t:
            continue
        if end - t < 1:
            w.q = gate_fx_for(end - t)
            continue
        off_step, off_m = place(end)
        if off_step >= length or off_step in out or (next_t is not None and place(next_t)[0] == off_step):
            continue
        out[off_step] = Written("OFF", off_m, num=-4)
    for t, r, _, inst, fx in slots:         # a rest's or a tie's FX: alone on its step, or with an OFF
        if fx is None or r not in (REST, TIE):
            continue
        step, _ = place(t)
        if step >= length:
            continue
        w = out.setdefault(step, Written())
        if w.num < 0 and (w.num != -4 or fx[0] in FX_WITH_OFF):
            w.fx, w.instrument = fx, inst
    return out

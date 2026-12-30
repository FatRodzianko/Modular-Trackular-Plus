# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""TR T0T's rules as a model (docs/mt/TRTOT_PLAN.md section 7): what a kit and a beat write into the tracks.
The firmware's rules (core/mods/trtot.cpp) are host-tested against vectors from this model
(tools/docs/trtot_vectors.py).

The region: each track t has region[t] steps that may be written (0 when it can't). Times: sequencer step k
is at k x gap pattern steps, gap Normal 1, Half 2, Quarter 4, Triplet 4/3, Half trip 8/3; the part of a step
is written as Micro-move (m), as Arp Fill's Exact placement. A row plays its step k mod its length.

Humanize (4.9): a row's percentage of a pattern step is how far each of its hits may land from its place, early or
late. An early one is written in the step before, with a high m.
"""
from __future__ import annotations

from dataclasses import dataclass, field

ROWS = 8
MAX_LENGTH = 128
TRACKS = 16
MICRO = 48

NAMES = ["KD", "SN", "CP", "RS", "CH", "OH", "LT", "MT", "HT", "CY", "RD", "CB", "SH", "PC"]
SPEEDS = [(1, 1), (2, 1), (4, 1), (4, 3), (8, 3)]  # Normal, Half, Quarter, Triplet, Half trip
OWN, FEWEST = 0, 1

# Instrument kinds, as CE's instrument is set up
NOTE, PERC, MIDI, BEAT_SLICE, SLICE = range(5)

FX_ROLL = 3              # CE's FX_TYPE_ROLL; its value's period is the value mod 9, 0 none
FX_SLICE = 25            # CE's FX_TYPE_SAMPLE_SLICE
FIRST_BEAT_SLICE = 24    # CE's FIRST_BEAT_SLICE_NOTE
MUTED = 0x80

# Plays on
OFF, NO_INSTRUMENT, NO_HITS, ON_TRACK, SHARED, SAMPLE_HIGH, NO_TRACK = range(7)


@dataclass
class Instrument:
    kind: int = NOTE
    slices: int = 0
    sample: bool = True
    volume: int = 50         # a sample's Volume: 0-100, 50 = 0 dB, 0.48 dB a step; or a MIDI instrument's own velocity, 0-127
    offset: int = 0          # the microsteps a MIDI instrument's Offset starts its notes late


def step_volume(kind: Instrument, velocity: int) -> int:
    """The V of a hit below 100: a sample's is half a step (0.24 dB) under its own Volume for each velocity
    point below 100, never under 1 (-24 dB), so half the velocity at 0 dB; MIDI's is its share of the
    instrument's own velocity, never under 1 but for an own velocity of 0; synths get the velocity."""
    if kind.kind == MIDI:
        v = (kind.volume * velocity + 63) // 127
        return v if v >= 1 else (1 if kind.volume else 0)
    if not kind.sample:
        return velocity
    v = kind.volume - (100 - velocity) // 2
    return v if v >= 1 else (1 if kind.volume else 0)


SAMPLE_ACCENT = 10   # the project's Sample accent, in Volume's steps: V 60 on a sample at 0 dB


def accent_volume(kind: Instrument, sample_accent: int) -> int:
    """The V of an accent with no accent sound: a sample's is its Volume and Sample accent more, at most 100, and
    none from a silent one; synths and MIDI get 100."""
    if not kind.sample:
        return 100
    return min(100, kind.volume + sample_accent) if kind.volume else 0


@dataclass
class Row:
    name: int = 0
    instrument: int = 0          # 0 none, else CE's + 1
    sound: int = 60
    track: int = 1               # 0 Off, 1 Auto, 2-17 track 1-16
    length: int = 16
    accent_instrument: int = 0   # 0 none (an accent is the row's sound at accent_volume())
    accent_sound: int = 0
    steps: list[int] = field(default_factory=lambda: [0] * MAX_LENGTH)   # 0, 1-100, | MUTED
    accents: list[bool] = field(default_factory=lambda: [False] * MAX_LENGTH)
    fx: list[tuple[int, int, int, int]] = field(default_factory=lambda: [(0, 0, 0, 0)] * MAX_LENGTH)
    humanize: int = 0            # 0-100 % of a pattern step


def micromove_for(want: int) -> int:
    """Arp Fill's: the smallest m that CE's map(m + 1, 0, 100, 1, 48) puts `want` microsteps late."""
    if want == 0:
        return -1
    want = min(want, MICRO - 1)
    for m in range(101):
        if 1 + (m + 1) * 47 // 100 >= want:
            return m
    return 100


def hit(row: Row, k: int) -> int:
    """The row's velocity at sequencer step k, 0 for none or muted."""
    cell = row.steps[k % row.length]
    return 0 if cell & MUTED else cell


def has_hits(row: Row) -> bool:
    return any(not (c & MUTED) and c for c in row.steps[:row.length])


def is_sample(row: Row, inst: list[Instrument]) -> bool:
    a = row.instrument and inst[row.instrument - 1].sample
    b = row.accent_instrument and inst[row.accent_instrument - 1].sample
    return bool(a or b)


def place(rows: list[Row], inst: list[Instrument], layout: int, t0: int) -> tuple[list[int], list[int]]:
    """Each row's Plays on and track (-1 none; Fewest's shared rows -1 too)."""
    status, track = [0] * ROWS, [-1] * ROWS
    taken = [False] * TRACKS
    for r, row in enumerate(rows):
        if row.track == 0:
            status[r] = OFF
        elif row.instrument == 0:
            status[r] = NO_INSTRUMENT
        elif not has_hits(row):
            status[r] = NO_HITS
        elif row.track >= 2:
            t = row.track - 2
            if is_sample(row, inst) and t >= 8:
                status[r] = SAMPLE_HIGH
            else:
                status[r], track[r] = ON_TRACK, t
                taken[t] = True
        else:
            status[r] = -1       # Auto: below
    for r, row in enumerate(rows):
        if status[r] != -1:
            continue
        top = 8 if is_sample(row, inst) else TRACKS
        if layout == FEWEST:
            free = any(not taken[t] for t in range(t0, top))
            status[r] = SHARED if free else (SAMPLE_HIGH if top == 8 and any(not taken[t] for t in range(max(t0, 8), TRACKS)) else NO_TRACK)
            continue
        t = next((t for t in range(t0, top) if not taken[t]), -1)
        if t >= 0:
            status[r], track[r] = ON_TRACK, t
            taken[t] = True
        elif top == 8 and any(not taken[u] for u in range(max(t0, 8), TRACKS)):
            status[r] = SAMPLE_HIGH
        else:
            status[r] = NO_TRACK
    return status, track


def note_for(kind: Instrument, sound: int, middle_c: int) -> tuple[int, int]:
    """The step's note, and the Slice FX's value (-1 for none)."""
    if kind.kind == MIDI:
        return max(0, min(127, sound + 12 * (middle_c - 2))), -1
    if kind.kind == BEAT_SLICE:
        return FIRST_BEAT_SLICE + min(sound, max(kind.slices, 1) - 1), -1
    if kind.kind == SLICE:
        return 60, min(sound, max(kind.slices, 1) - 1)
    return sound, -1


def written(row: Row, k: int, inst: list[Instrument], middle_c: int, m: int,
            sample_accent: int = SAMPLE_ACCENT) -> tuple:
    """(note, instrument, V, m, fx1 type, fx1 value, fx2 type, fx2 value); -1 for none."""
    cell_v = hit(row, k)
    i = k % row.length
    accent = row.accents[i]
    instrument, sound = row.instrument, row.sound
    volume = -1 if cell_v == 100 else step_volume(inst[instrument - 1], cell_v)
    if accent and row.accent_instrument:
        instrument, sound = row.accent_instrument, row.accent_sound
    elif accent:
        volume = accent_volume(inst[instrument - 1], sample_accent)
    note, slice_ = note_for(inst[instrument - 1], sound, middle_c)
    f1t, f1v, f2t, f2v = row.fx[i]
    if inst[row.instrument - 1].kind == SLICE:
        f1t, f1v = 0, 0     # a Slice row's FX 1 is its slice
    if slice_ >= 0:
        f1t, f1v = FX_SLICE, slice_
    return note, instrument - 1, volume, m, f1t, f1v, f2t, f2v


# FX CE takes at the start of their step, not with a delayed note: Off, Micro-move, Roll, CC A-E, Break pattern,
# Tempo, Swing, Micro-tune, CC F; and on a synth Delay Send, Panning, Reverb Send. A hit with one stays on time.
HOLDS = {1, 2, 3, 8, 9, 10, 11, 12, 13, 15, 17, 34, 37}
HOLDS_SYNTH = {30, 31, 32}


def midi_offset(offset: int) -> int:
    """CE's Offset (0-100) in microsteps: map(offset + 1, 0, 100, 1, 46), none for 0."""
    return 1 + (offset + 1) * 45 // 100 if offset else 0


def reach(percent: int) -> int:
    """How far a hit may land from its place, in microsteps: 47 at 100 %, at least 1 over 0 %."""
    return (percent * 47 + 99) // 100


def move(seed: int, r: int, k: int, percent: int) -> int:
    """Row r's move at sequencer step k, -reach to +reach: a hash, so one hit's edit leaves the others"""
    x = (seed << 16 | r << 8 | k) & 0xFFFFFFFF
    x = (x ^ 0x9E3779B9) * 0x85EBCA6B & 0xFFFFFFFF
    x = (x ^ x >> 13) * 0xC2B2AE35 & 0xFFFFFFFF
    x = (x ^ x >> 16) & 0xFFFF
    return (x * (2 * reach(percent) + 1) >> 16) - reach(percent)


def start_of(m: int) -> int:
    """The microstep CE starts a step with this m on, as Sequencer::play_microStep maps it"""
    return 0 if m < 0 else 1 + (m + 1) * 47 // 100


def has_roll(w: tuple) -> bool:
    return any(f == FX_ROLL and v % 9 for f, v in ((w[4], w[5]), (w[6], w[7])))


def held(w: tuple, inst: list[Instrument]) -> bool:
    """A hit whose FX start with its step"""
    kind = inst[w[1]]
    synth = not kind.sample and kind.kind != MIDI
    return any(f in HOLDS or (synth and f in HOLDS_SYNTH) for f in (w[4], w[6]))


def fill(rows: list[Row], inst: list[Instrument], speed: int, layout: int, t0: int, region: list[int],
         middle_c: int, sample_accent: int = SAMPLE_ACCENT,
         seed: int = 0, row_tracks: list[set] | None = None,
         rows_left: set | None = None) -> tuple[list[int], list[int], int, dict[int, dict[int, tuple]]]:
    """Plays on, tracks, hits left out, and each written track's hits ({track: {step: written}}). Every other
    step of the region on a written track is cleared. row_tracks gets each row's tracks, rows_left the rows with a
    hit left out."""
    status, track = place(rows, inst, layout, t0)
    num, den = SPEEDS[speed]
    longest = max(region)
    out: dict[int, dict[int, tuple]] = {}
    for r in range(ROWS):
        if status[r] == ON_TRACK:
            out.setdefault(track[r], {})
    taken = [False] * TRACKS
    for r in range(ROWS):
        if status[r] == ON_TRACK:
            taken[track[r]] = True
    left_out = 0
    last = [-1] * TRACKS         # the last step written on each track
    rolling = [-1] * ROWS        # Fewest: the track of the row's last hit, if it has a Roll. Its next hit ends it there
    k = 0
    while k * num // den < longest:
        step = k * num // den
        frac = k * num % den
        at = (2 * frac * MICRO + den) // (2 * den)
        used = [False] * TRACKS  # a hit of this k has the track, wherever it was written
        for r, row in enumerate(rows):
            if status[r] not in (ON_TRACK, SHARED) or not hit(row, k):
                continue
            if status[r] == ON_TRACK:
                choice = [track[r]]
            else:
                choice = [u for u in range(t0, 8 if is_sample(row, inst) else TRACKS) if not taken[u]]
            to, late = step, at
            w = written(row, k, inst, middle_c, -1, sample_accent)
            if row.humanize and not held(w, inst):
                place_ = step * MICRO + at + move(seed, r, k, row.humanize)
                to, late = place_ // MICRO, place_ % MICRO
                if late and late + inst[w[1]].offset >= MICRO:
                    to, late = step, at          # with its Offset it would leave the step
                if to < 0 or (to > step and to == (k + 1) * num // den):
                    to, late = step, at          # before the range, or in the next hit's place
            t = -1
            u = rolling[r]
            if u >= 0 and not used[u] and region[u] > step:
                if to != step and not (last[u] < to and region[u] > max(to, step)):
                    to, late = step, at
                t = u
            elif to != step:
                t = next((u for u in choice if not used[u] and last[u] < to and region[u] > max(to, step)), -1)
                if t < 0:
                    to, late = step, at          # its place has a hit
            if t < 0:
                t = next((u for u in choice if not used[u] and region[u] > step), -1)
            if t < 0:
                if status[r] == SHARED or used[choice[0]]:
                    left_out += 1
                    if rows_left is not None:
                        rows_left.add(r)
                continue
            used[t] = True
            if row_tracks is not None:
                row_tracks[r].add(t)
            last[t] = to
            rolling[r] = t if status[r] == SHARED and has_roll(w) else -1
            out.setdefault(t, {})[to] = w[:3] + (micromove_for(late),) + w[4:]
        k += 1
    return status, track, left_out, out

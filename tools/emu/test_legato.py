# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Legato checks on full Tracker+ builds, with the synth libraries in. The second build is the same
source with MT_NO_MODS, as plain CE.

The sequencer runs in time, as the audio interrupt runs it: Sequencer::tick, with real patterns,
through CE's own sendNoteOn and sendNoteOff. What they send is caught one level down, at
sendMidiNoteOn and sendMidiNoteOff, the calls that go out over USB and DIN, or to the synth host's
virtual MIDI port for a synth part (toSynth). Nothing reaches the ports, the audio engine or the
synth libraries.

1. Off, and On without G: every message as plain CE, block for block and in order, on random
   patterns with every FX type and random values, MIDI, synth and sample instruments.
2. On, with G on random steps: in every block the same messages as plain CE, only reordered, and
   after Stop no more notes left on than plain CE.
3. The legato order: a G note's note-on before the old note's note-off, in the same block, for
   MIDI and synth notes, G in FX1 or FX2 with any value, after empty steps, on a looping pattern,
   across a song-mode pattern change, with a channel change.
4. CE's order kept: no G; same pitch and channel; the old note gated or ended by an OFF step;
   Chord or Arp in either note; MIDI and synth mixed; two synth parts; a sample before; G on a step
   without a note.
5. With other FX: Micro-move (both at the delayed micro-step), Random note (the same-pitch check
   after it), Chance 0 and 100, a CC in the other column, Volume.
6. Two tracks on one channel: as plain CE.
7. The Config items: Project Settings -> Mods and Config -> Mods have "Legato" on the mod's switch.

The rule itself is also in the host tests (core/mods/tests/test_legato.cpp).

Usage: python tools/emu/test_legato.py build/emu/TrackerPlus_MT_full.axf build/emu/TrackerPlus_ref_full.axf
"""
from __future__ import annotations

import random
import struct
import sys
from collections import Counter
from pathlib import Path

from unicorn.arm_const import UC_ARM_REG_S0

sys.path.insert(0, str(Path(__file__).resolve().parent))
from machine import Machine  # noqa: E402
from test_swing import f32  # noqa: E402

LEGATO_ID = 8
TRACK0, TRACK_STRIDE, STEP_SIZE = 28, 1025, 8
TRACKS = 16
DT = 0.0005
TEMPO = 400.0
PLAIN = 312500.0 / TEMPO * 48 / 1e6 / DT        # a plain step, in blocks
FX_OFF, FX_MICROMOVE, FX_CHANCE, FX_RANDOM_NOTE, FX_RANDOM_INSTRUMENT = 1, 2, 4, 5, 6
FX_CC_A, FX_CHORD, FX_VOLUME, FX_GLIDE, FX_GATE, FX_ARP = 8, 14, 18, 19, 20, 21
FX_BREAK = 13
FX_TYPES = 50                   # every type the pattern format holds, and some past them
NOTE_OFF, EMPTY = -4, -1
SAMPLE, MIDI1, SYNTH1 = 0, 48, 64      # instrument numbers: sample 0, M01 (channel 1), synth part 1

# CE functions that reach hardware or the file manager. None of them is in a closed library.
QUIET = [
    "_ZN9Sequencer10cancelFxesEv",
    "_Z13sendMidiStartv",
    "_Z12sendMidiStopv",
    "_Z13sendMidiClockv",
    "_Z28midiSetClockSubBlockOffsetUsm",
    "_ZN10cSongTimer5startEv",
    "_ZN10cSongTimer4stopEv",
    "_ZN11audioEngine8endAllFxEb",
    "_ZN14cPatternEditor33refreshEditStateFromOutsideModuleEv",
    "_ZN12cFileManager20loadWorkspacePatternEh",
    "_ZN12cFileManager23saveWorkspacePatternNowEh",
    "_ZN12cFileManager23loadWorkspacePatternNowEh",
    "_ZN12cFileManager10setSongPosEh",
    "_ZN9Interface29isPerformanceModeScreenActiveEv",
    # the MIDI out of a CC, Program Change, aftertouch or pitch bend FX: over USB and DIN, or to a synth
    "_Z6sendCChhhb",
    "_Z13sendPitchbendsab",
    "_Z14sendAfterTouchhhb",
    "_Z16sendPolyPressurehhhb",
    "_Z17sendProgramChangehhb",
    "_Z13sendNoteOnRawhhh",
]
# Sample notes go to the audio engine's players: their notes, FX and note-offs (any overload).
QUIET_PREFIXES = ("_ZN12playerEngine6noteOn", "_ZN12playerEngine7noteOff", "_ZN12playerEngine5seqFx",
                  "_ZN12playerEngine5endFx", "_ZN11audioEngine10seqSynthFx", "_ZN11audioEngine10endSynthFx")

failures = 0


def check(cond: bool, name: str, detail: str = "") -> None:
    global failures
    print(("PASS " if cond else "FAIL ") + name + (f" ({detail})" if detail and not cond else ""))
    if not cond:
        failures += 1


class Rig:
    def __init__(self, axf: Path):
        self.m = m = Machine(axf)
        m.call(m.addr("_GLOBAL__sub_I_sequencer"))
        self.seq = m.addr("sequencer")
        self.patterns = m.addr("seq")
        self.pattern_size = m.sym("seq").size // 2
        m.call(m.addr("_ZN9Sequencer4initEv"), self.seq)
        self.mods = "_ZN4mods8switchesE" in m.elf.symbols

        self.block = 0
        self.log: list[tuple] = []       # (block, "on"/"off", note, channel, toSynth)
        self.next_pattern = [1]

        for name in QUIET:
            if name in m.elf.symbols:
                m.stub_function(m.addr(name), lambda mm: 0)
        for name in m.elf.symbols:
            if name.startswith(QUIET_PREFIXES):
                m.stub_function(m.addr(name), lambda mm: 0)
        m.stub_function(m.addr("_Z14sendMidiNoteOnhhhb"), self._on)
        m.stub_function(m.addr("_Z15sendMidiNoteOffhhhb"), self._off)
        m.stub_function(m.addr("_ZN9Sequencer18isTrackEngineMutedEh"), lambda mm: 0)
        m.stub_function(m.addr("_ZN12cFileManager23switchNextPatternInSongEv"), lambda mm: 1)
        m.stub_function(m.addr("_ZN12cFileManager21getLoadedPatternIndexEv"), self._loaded)
        m.stub_function(m.addr("_ZN12cFileManager14getSongPatternEh"), lambda mm: 1)
        if "_ZN12cFileManager18isPatternPreloadedEh" in m.elf.symbols:
            m.stub_function(m.addr("_ZN12cFileManager18isPatternPreloadedEh"), lambda mm: 1)

        self.tick_addr = m.addr("_ZN9Sequencer4tickEf")
        # CE's random generator (util_math.cpp): every take starts from the same seed, so Random note,
        # Chance and the other random FX pick the same in both builds however many takes ran before
        self.srandom = m.addr("_ZN14utilMathRandom10randomSeedEm")
        self._set_tempo(TEMPO)
        self.clear()
        self.set_switch(False)

    # -- what's stubbed ---------------------------------------------------------------
    def _on(self, m: Machine) -> None:
        self.log.append((self.block, "on", m.arg(0) & 0xFF, m.arg(2) & 0xFF, m.arg(3) & 0xFF))

    def _off(self, m: Machine) -> None:
        self.log.append((self.block, "off", m.arg(0) & 0xFF, m.arg(2) & 0xFF, m.arg(3) & 0xFF))

    def _loaded(self, m: Machine) -> int:
        self.next_pattern.append(self.next_pattern.pop(0))
        return self.next_pattern[-1]

    def _set_tempo(self, tempo: float) -> None:
        m = self.m
        project = m.sym("mtProject")
        tempo_fn = m.addr("_ZN9Sequencer15getCurrentTempoEv")
        bits = f32(tempo)
        for offset in range(0, project.size, 4):
            before = m.r32(project.addr + offset)
            m.w32(project.addr + offset, bits)
            m.call(tempo_fn, self.seq)
            if m.uc.reg_read(UC_ARM_REG_S0) == bits:
                return
            m.w32(project.addr + offset, before)
        raise RuntimeError("no tempo field found in mtProject")

    def set_switch(self, on: bool) -> None:
        if self.mods:
            self.m.write(self.m.addr("_ZN4mods8switchesE") + LEGATO_ID, bytes([1 if on else 0]))

    # -- the pattern ------------------------------------------------------------------
    def pattern(self, index: int) -> int:
        return self.patterns + index * self.pattern_size

    def clear(self, length: int = 16) -> None:
        for index in range(2):
            self.m.call(self.m.addr("_ZN9Sequencer12clearPatternEPNS_10strPatternE"),
                        self.seq, self.pattern(index))
            for track in range(TRACKS):
                self.m.write(self.pattern(index) + TRACK0 + track * TRACK_STRIDE, bytes([length - 1]))

    def put(self, step, note=EMPTY, instrument=MIDI1, fx=(0, 0), fx2=(0, 0), track=0, index=0,
            volume=-1, micromove=-1) -> None:
        a = self.pattern(index) + TRACK0 + track * TRACK_STRIDE + 1 + step * STEP_SIZE
        self.m.write(a, struct.pack("<bBBBBBbb", note, instrument, fx[0], fx[1], fx2[0], fx2[1],
                                    volume, micromove))

    def put_raw(self, index, track, step, raw: bytes) -> None:
        self.m.write(self.pattern(index) + TRACK0 + track * TRACK_STRIDE + 1 + step * STEP_SIZE, raw)

    # -- playing ----------------------------------------------------------------------
    def run_blocks(self, count: float) -> None:
        for _ in range(int(count)):
            self.m.uc.reg_write(UC_ARM_REG_S0, f32(DT))
            self.m.call(self.tick_addr, self.seq, max_insns=20_000_000)
            self.block += 1

    def take(self, steps: int, song: bool = False) -> list[tuple]:
        """A take from the start of the pattern, `steps` plain steps long, then Stop."""
        m = self.m
        m.call(m.addr("_ZN9Sequencer4stopEv"), self.seq)
        self.log = []
        self.block = 0
        m.call(self.srandom, 12345)
        if song:
            m.call(m.addr("_ZN9Sequencer20playSongFromPositionEh"), self.seq, 0)
        else:
            m.call(m.addr("_ZN9Sequencer11playPatternEh"), self.seq, 0)
        self.run_blocks(steps * PLAIN + PLAIN / 2)
        self.stop_block = self.block
        m.call(m.addr("_ZN9Sequencer4stopEv"), self.seq)
        return self.log


# ---- helpers ----------------------------------------------------------------------------

def held_after(log: list[tuple]) -> int:
    """Notes left on after the take: a note-off ends every note-on of its pitch and channel."""
    on: Counter = Counter()
    for _, kind, note, ch, synth in log:
        if kind == "on":
            on[(note, ch, synth)] += 1
        else:
            on.pop((note, ch, synth), None)
    return sum(on.values())


def by_block(log: list[tuple]) -> dict[int, Counter]:
    out: dict[int, Counter] = {}
    for b, *msg in log:
        out.setdefault(b, Counter())[tuple(msg)] += 1
    return out


def events(log: list[tuple], until: int | None = None) -> list[tuple]:
    """(kind, note) in order, without blocks, up to the Stop's note-offs."""
    return [(k, n) for b, k, n, _, _ in log if until is None or b < until]


def legato_pairs(log: list[tuple]) -> list[tuple]:
    """For each block with both: the order of its note-ons and note-offs."""
    out = []
    for b in sorted({e[0] for e in log}):
        out.append(tuple((k, n) for bb, k, n, _, _ in log if bb == b))
    return out


def random_step(rng: random.Random, instruments: list[int], glide: float) -> bytes:
    r = rng.random()
    note = EMPTY if r < 0.25 else NOTE_OFF if r < 0.32 else rng.randrange(36, 84)
    fx = []
    for _ in range(2):
        q = rng.random()
        if q < glide:
            fx += [FX_GLIDE, rng.randrange(256)]
        elif q < 0.55:
            fx += [0, 0]
        else:
            t = rng.randrange(FX_TYPES)
            if t in (FX_BREAK, 15, 17):      # Break, Tempo, Swing change the take for both builds alike, but slow it
                t = FX_VOLUME
            fx += [t, rng.randrange(256)]
    vol = rng.choice([-1, rng.randrange(101)])
    mm = rng.choice([-1, -1, rng.randrange(-5, 6)])
    return struct.pack("<bBBBBBbb", note, rng.choice(instruments), *fx, vol, mm)


def fill_random(r: Rig, seed: int, glide: float, no_glide: bool = False) -> None:
    rng = random.Random(seed)
    r.clear(16)
    kinds = [[MIDI1, MIDI1 + 1], [SYNTH1], [SYNTH1, SYNTH1 + 1], [MIDI1, SYNTH1, SAMPLE], [MIDI1 + 2]]
    for track in range(8):
        inst = kinds[track % len(kinds)]
        if SAMPLE in inst and track >= 8:
            inst = [MIDI1]
        for step in range(16):
            raw = bytearray(random_step(rng, inst, glide))
            if no_glide:
                for i in (2, 4):
                    if raw[i] == FX_GLIDE:
                        raw[i] = FX_VOLUME
            r.put_raw(0, track, step, bytes(raw))


# ---- 1, 2: what plays ------------------------------------------------------------------

def test_random(mt: Path, ref: Path) -> None:
    a, b = Rig(mt), Rig(ref)
    seeds = range(1, 9)
    same_off = same_nog = same_set = True
    order_only = True
    more_held = []
    legato_seen = 0
    for seed in seeds:
        # Both rigs run the same takes in the same order: CE keeps some of a track's state from one
        # take into the next, so a take is compared only with the one in the same place
        fill_random(b, seed, glide=0.2)
        want = b.take(32)
        want_on = b.take(32)
        fill_random(a, seed, glide=0.2)
        a.set_switch(False)
        got = a.take(32)
        if got != want:
            same_off = False
            diff = next((i for i, (x, y) in enumerate(zip(got, want)) if x != y), min(len(got), len(want)))
            print(f"  seed {seed}, Off: first difference at message {diff}: mod {got[diff:diff + 3]}, "
                  f"plain CE {want[diff:diff + 3]} ({len(got)} vs {len(want)} messages)")
        a.set_switch(True)
        got_on = a.take(32)
        if by_block(got_on) != by_block(want_on):
            same_set = False
        if got_on != want_on:
            legato_seen += 1
        if held_after(got_on) > held_after(want_on):
            more_held.append(seed)
        if a.stop_block != b.stop_block:
            order_only = False             # the takes must be the same length to compare
        # On, with every G turned into Volume: as CE
        fill_random(b, seed, glide=0.2, no_glide=True)
        want_nog = b.take(32)
        fill_random(a, seed, glide=0.2, no_glide=True)
        if a.take(32) != want_nog:
            same_nog = False
    check(same_off, "Off: every message as plain CE, in order (8 random patterns, every FX)")
    check(same_nog, "On, no G: every message as plain CE, in order")
    check(same_set, "On, with G: each block has plain CE's messages, only reordered")
    check(order_only and legato_seen > 0, "On, with G: some blocks reordered", f"{legato_seen} of 8 seeds")
    check(not more_held, "On: after Stop no more notes left on than plain CE", f"seeds {more_held}")


# ---- 3, 4, 5: the cases ----------------------------------------------------------------

def first_block_of(log, note, kind="on"):
    return next((b for b, k, n, _, _ in log if k == kind and n == note), None)


def order_at(log, new_note, old_note, new_ch: int = 1, old_ch: int = 1) -> str:
    """'legato' if the new note's note-on comes right before the old note's note-off in one block,
    'ce' if that note-off comes right before it, else what was found. Notes are (pitch, channel):
    the new note is the last note-on of its pitch and channel, so a same-pitch old note isn't taken
    for it."""
    ons = [i for i, e in enumerate(log) if e[1] == "on" and e[2] == new_note and e[3] == new_ch]
    on_i = ons[-1] if ons else None
    off_i = next((i for i, e in enumerate(log) if e[1] == "off" and e[2] == old_note and e[3] == old_ch
                  and (on_i is None or abs(i - on_i) == 1)), None)
    if on_i is None or off_i is None:
        return f"on {on_i} off {off_i}"
    if log[on_i][0] != log[off_i][0]:
        return "different blocks"
    return "legato" if on_i < off_i else "ce"


def two_notes(r: Rig, first: dict, second: dict, step2: int = 1, length: int = 4) -> list[tuple]:
    r.clear(length)
    r.put(0, **first)
    r.put(step2, **second)
    return r.take(length)


def test_cases(mt: Path, ref: Path) -> None:
    a, b = Rig(mt), Rig(ref)
    a.set_switch(True)
    G = (FX_GLIDE, 0)

    def case(name: str, first: dict, second: dict, want: str, old: int = 60, new: int = 62, new_ch: int = 1,
             **kw) -> None:
        la = two_notes(a, first, second, **kw)
        lb = two_notes(b, first, second, **kw)
        got, ce = order_at(la, new, old, new_ch), order_at(lb, new, old, new_ch)
        if want == "legato":
            check(got == "legato" and ce == "ce" and by_block(la) == by_block(lb), name,
                  f"mod {got}, plain CE {ce}")
        else:                                   # CE's order: every message as plain CE, in order
            check(la == lb, name, f"mod {la}, plain CE {lb}")

    # 3: the legato order
    case("MIDI: G in FX1 plays legato", dict(note=60), dict(note=62, fx=G), "legato")
    case("MIDI: G in FX2 plays legato", dict(note=60), dict(note=62, fx2=(FX_GLIDE, 0)), "legato")
    for v in (0, 50, 100, 255):
        case(f"MIDI: G value {v}", dict(note=60), dict(note=62, fx=(FX_GLIDE, v)), "legato")
    case("MIDI: after empty steps", dict(note=60), dict(note=62, fx=G), "legato", step2=3, length=6)
    case("MIDI: same pitch on another channel", dict(note=60), dict(note=60, instrument=MIDI1 + 1, fx=G),
         "legato", new=60, new_ch=2)
    case("MIDI: channel change, new note's pitch", dict(note=60), dict(note=62, instrument=MIDI1 + 1, fx=G),
         "legato", new_ch=2)
    case("synth: same part plays legato", dict(note=60, instrument=SYNTH1),
         dict(note=62, instrument=SYNTH1, fx=G), "legato")
    case("MIDI: Volume on the G step", dict(note=60), dict(note=62, fx=G, fx2=(FX_VOLUME, 40)), "legato")
    case("MIDI: a CC in the other column", dict(note=60), dict(note=62, fx=G, fx2=(FX_CC_A, 64)), "legato")
    case("MIDI: Chance 100 on the G step", dict(note=60), dict(note=62, fx=G, fx2=(FX_CHANCE, 100)), "legato")
    case("MIDI: Micro-move on the G step", dict(note=60), dict(note=62, fx=G, fx2=(FX_MICROMOVE, 30)), "legato")

    # 4: CE's order kept
    case("no G: CE's order", dict(note=60), dict(note=62), "ce")
    case("same pitch and channel: CE's order", dict(note=60), dict(note=60, fx=G), "ce", new=60)
    case("old note gated: CE's order", dict(note=60, fx=(FX_GATE, 10)), dict(note=62, fx=G), "ce")
    case("Chord on the G step: CE's order", dict(note=60), dict(note=62, fx=G, fx2=(FX_CHORD, 1)), "ce")
    case("Chord on the old note: CE's order", dict(note=60, fx=(FX_CHORD, 1)), dict(note=62, fx=G), "ce")
    case("Arp on the old note: CE's order", dict(note=60, fx=(FX_ARP, 1)), dict(note=62, fx=G), "ce")
    case("MIDI after synth: CE's order", dict(note=60, instrument=SYNTH1), dict(note=62, fx=G), "ce")
    case("synth after MIDI: CE's order", dict(note=60), dict(note=62, instrument=SYNTH1, fx=G), "ce")
    case("two synth parts: CE's order", dict(note=60, instrument=SYNTH1),
         dict(note=62, instrument=SYNTH1 + 1, fx=G), "ce")

    # Old note ended by an OFF step: nothing to hold
    for r in (a, b):
        r.clear(4)
        r.put(0, note=60)
        r.put(1, note=NOTE_OFF)
        r.put(2, note=62, fx=G)
    la, lb = a.take(4), b.take(4)
    check(la == lb, "old note ended by OFF: as plain CE")

    # A sample before: the note-off goes to the sample player, as CE
    for r in (a, b):
        r.clear(4)
        r.put(0, note=60, instrument=SAMPLE)
        r.put(1, note=62, fx=G)
    check(a.take(4) == b.take(4), "a sample note before: as plain CE")

    # G on a step without a note: nothing changes
    for r in (a, b):
        r.clear(4)
        r.put(0, note=60)
        r.put(1, fx=G)
        r.put(2, note=62)
    check(a.take(4) == b.take(4), "G without a note: as plain CE")

    # Chance 0 skips the step: nothing sent, as CE
    for r in (a, b):
        r.clear(4)
        r.put(0, note=60)
        r.put(1, note=62, fx=G, fx2=(FX_CHANCE, 0))
    la, lb = a.take(4), b.take(4)
    check(la == lb, "Chance 0 on the G step: as plain CE")

    # Micro-move: both messages at the delayed micro-step, the same block as plain CE's
    for r in (a, b):
        r.clear(4)
        r.put(0, note=60)
        r.put(1, note=62, fx=G, micromove=40)
    la, lb = a.take(4), b.take(4)
    check(first_block_of(la, 62) == first_block_of(lb, 62) and by_block(la) == by_block(lb)
          and order_at(la, 62, 60) == "legato", "Micro-move: delayed together, legato",
          f"{first_block_of(la, 62)} vs {first_block_of(lb, 62)}, {order_at(la, 62, 60)}")

    # Random note: the same-pitch check uses the note after it; every message as CE's, reordered
    same, legato, kept = True, 0, 0
    for _ in range(40):
        logs = []
        for r in (a, b):
            r.clear(2)
            r.put(0, note=60)
            r.put(1, note=60, fx=G, fx2=(FX_RANDOM_NOTE, 2))
            logs.append(r.take(2))
        la, lb = logs
        if by_block(la) != by_block(lb):
            same = False
        for blk in sorted({e[0] for e in la}):
            msgs = [(k, n) for bb, k, n, _, _ in la if bb == blk]
            if len(msgs) == 2 and msgs[0][0] == "on" and msgs[1][0] == "off":
                if msgs[0][1] == msgs[1][1]:
                    same = False             # on 60, off 60 would end the new note
                legato += 1
            elif len(msgs) == 2:
                kept += 1
    check(same and legato > 0 and kept > 0,
          "Random note: never on-then-off of one pitch, each block as plain CE's, both orders seen",
          f"legato {legato}, CE's order {kept}")

    # A looping 2-step pattern: G on both steps, each pass legato
    a.clear(2)
    a.put(0, note=60, fx=G)
    a.put(1, note=62, fx=G)
    la = a.take(8)
    pairs = [p for p in legato_pairs(la) if len(p) == 2]
    check(pairs and all(p[0][0] == "on" for p in pairs) and held_after(la) == 0,
          "looping 2-step pattern: every change legato, nothing left on", f"{pairs[:4]}")

    # Song mode: the next pattern's first note with G, across the change
    for r in (a, b):
        r.next_pattern = [1]
        r.clear(2)
        r.put(0, note=60, index=0)
        r.put(0, note=62, fx=G, index=1)
        r.put(1, note=EMPTY, index=1)
    la, lb = a.take(6, song=True), b.take(6, song=True)
    check(by_block(la) == by_block(lb) and held_after(la) <= held_after(lb),
          "song mode: as plain CE's messages per block, nothing more left on")

    # 6: two tracks on one channel
    for r in (a, b):
        r.clear(4)
        r.put(0, note=60, track=0)
        r.put(0, note=64, track=1)
        r.put(1, note=62, fx=G, track=0)
        r.put(2, note=67, fx=G, track=1)
    la, lb = a.take(4), b.take(4)
    check(by_block(la) == by_block(lb) and held_after(la) <= held_after(lb),
          "two tracks on one channel: plain CE's messages, nothing more left on")


# ---- 7: Config ---------------------------------------------------------------------------

def test_config(mt: Path) -> None:
    m = Machine(mt)
    got = []
    for name, sw in (("melProjectLegato", "switches"), ("melModsLegato", "defaults")):
        if name not in m.elf.symbols:
            got.append(f"{name} missing")
            continue
        setup = m.sym(name.replace("melProject", "project").replace("melMods", "mods") + "Setup")
        target = m.r32(setup.addr)
        want = m.addr(f"_ZN4mods{len(sw)}{sw}E") + LEGATO_ID
        if target != want:
            got.append(f"{name} points at {target:#x}, not {want:#x}")
    check(not got, "Config: Legato's two items point at the mod's switch", "; ".join(got))
    for name in ("projectLegatoDesc", "modsLegatoDesc"):
        s = m.sym(name)
        text = m.cstr(s.addr, 400)
        check(len(text) > 20, f"{name}: a description", text)


def main() -> int:
    mt, ref = Path(sys.argv[1]), Path(sys.argv[2])
    test_cases(mt, ref)
    test_random(mt, ref)
    test_config(mt)
    print(f"{failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

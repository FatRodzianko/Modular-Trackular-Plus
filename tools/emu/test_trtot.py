# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""TR T0T on a full Tracker+ build, booted as the unit powers on (docs/mt/TRTOT_PLAN.md, section 13.3).

The projects are make_trtot_test_projects.py's, put in the Workspace of the fake card so the boot loads them
with their samples, as a power-on does (a File > Open in the boot rig doesn't load the samples).

1. How each of CE's instruments is read at open: S1-S3 on PERC in "TT1 PERC" and on ACD in "TT2 Samples",
   instrument 12 a Beat Slice sample with its slices, a sample put in Slice mode, MIDI.
2. The beat in the pattern against tools/docs/trtot_model.py, on "TT2 Samples": rows on a sample, a Beat Slice
   sample, a Slice sample, MIDI (every Middle C), a synth; accents with and without an accent sound, muted
   hits, both FX, a row of 12 steps; a row Off, a row with no instrument, a sample on track 10; every Speed,
   Own and Fewest, the cursor on track 4, and a selection of rows 0x08-0x17 from track 3. Every step of the
   region on a written track is the model's hit or empty; every other step is as it was. Cancel puts the
   pattern back byte for byte.
3. Fill, then Play: the notes CE's sequencer plays on each track are the model's, in order.
4. mods.bin: the fullest settings (8 rows of 128 steps, every one a hit with an accent and two FX) written by a
   Save, read back by a power-on; kept by Save As and Save as Template; and a 16,384-byte mods.bin (TR T0T's
   record at its largest and a record of a newer build filling the rest) read and written back whole.

    python tools/emu/test_trtot.py <axf> <source project>

The source project is only read. What this can't show: the sound, the unit's SD timing, and Copy to New's own
copy of mods.bin (test_copypattern.py's: it carries the file whole).
"""
from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs"))
import make_trtot_test_projects as projects  # noqa: E402
from test_trtot_screen import (BUTTON, REC, S_ACCENT, S_FX, S_NAMES, S_ROWS, S_HUMANIZE, S_SAMPLE_ACCENT, S_SIZE, S_STEP, ROW_SIZE,  # noqa: E402
                               TrUi)
import trtot_model as model  # noqa: E402

CANCEL, FILL, PLAY = 6, 7, 23
PATTERN_SIZE, TRACKS_AT, TRACK_SIZE = 16432, 28, 1025
TRACKER_PATTERN = "_ZN14cPatternEditor14trackerPatternE"
ACTUAL_TRACK = 4560                     # strTrackerPattern::actualTrack (test_tracklen.py's TP_ACTUAL_TRACK)
SELECT_STATE, SELECT_START_TRACK, SELECT_START_STEP = 16, 19, 20     # from actualTrack, as test_arpfill.py
SELECT_END_TRACK, SELECT_END_STEP, SELECT_COLUMN = 22, 24, 26
MIDDLE_C = 47                           # strMtConfig.midi.middleC (test_resample_instruments.py)
INSTRUMENT_SIZE, PLAY_MODE, SLICE_NUMBER = 372, 60, 360
VOLUME = 256                            # strInstrument::volume: 0-100, 50 = 0 dB (every sample of TT2 at 50)
PLAY_MODE_SLICE = 4
MIDI1, SYNTH1 = 48, 64                  # CE's instrument numbers, 0-based
SLICED, SLICE_MODE = 11, 12             # instrument 12 (Beat Slice in TT2), instrument 13 (put in Slice mode)
FX_ROLL, FX_CHANCE, FX_VOLUME = 11, 16, 18
KIND_NAMES = ("Note", "Perc", "Midi", "Beat Slice", "Slice")
INSTRUMENT_INFO = 5                     # trtot.h's Instrument: kind, slices, sample, Volume, Offset
RECORD = 20                             # TR T0T's mods.bin record (Mod::trtot + 1)
NEWER = 200                             # a record no mod of this build owns
MODS_BIN_MAX = 16384                    # kProjectBufferSize

failures = 0


def check(cond: bool, name: str, detail: str = "") -> bool:
    global failures
    print(("PASS " if cond else "FAIL ") + name + (f" ({detail})" if detail else ""), flush=True)
    if not cond:
        failures += 1
    return cond


def sb(b: int) -> int:
    return b - 256 if b >= 128 else b


class Run:
    """A project in the Workspace of the fake card, booted to the Pattern screen in edit mode"""

    def __init__(self, axf: Path, folder: Path, card: dict | None = None):
        self.u = u = TrUi(axf, folder)
        self.r, self.m = u.r, u.m
        self.name = folder.name
        if card is None:
            u.r.card_from(folder, folder.name)
        else:
            u.r.sd.files.update(card)
            u.r.sd.dirs |= {p.rsplit("/", 1)[0] for p in card}
        updates = [0]
        u.r.watch(self.m.addr("_ZN14cPatternEditor6updateEv"), lambda mm: updates.__setitem__(0, updates[0] + 1))
        u.r.boot()
        for _ in range(6000):
            u.loops(1)
            if updates[0] > 5:
                break
        self.settle()
        self.booted = updates[0] > 5
        u.press(REC)
        m = self.m
        seq = bytes(m.read(m.addr("sequencer"), 2416))
        words = struct.unpack(f"<{len(seq) // 4}I", seq)
        at = [i for i in range(len(words) - 1) if words[i] > 0x20000000 and abs(words[i] - words[i + 1]) == PATTERN_SIZE]
        self.current = m.addr("sequencer") + 4 * at[0]          # Sequencer::currentPattern
        self.tp = m.addr(TRACKER_PATTERN) + ACTUAL_TRACK
        self.notes: list[tuple] = []
        self.engines = m.addr("instrumentPlayer")
        self.engine_size = m.sym("instrumentPlayer").size // 8
        u.r.watch(m.addr("_ZN12playerEngine6noteOnEhaahhhh"), lambda mm: self.notes.append(
            ((mm.arg(0) - self.engines) // self.engine_size, mm.arg(1) & 0xFF, sb(mm.arg(2) & 0xFF))))
        # synths and MIDI both: sendMidiNoteOn(note, velocity, channel, toSynth) (Sequencer::sendNoteOn)
        self.midi: list[tuple] = []
        u.r.watch(m.addr("_Z14sendMidiNoteOnhhhb"), lambda mm: self.midi.append(
            (mm.arg(0) & 0xFF, mm.arg(2) & 0xFF, mm.arg(3) & 0xFF)))

    def settle(self, quiet_for: int = 200) -> None:
        sd = self.r.sd
        before, quiet = len(sd.calls), 0
        for _ in range(40000):
            self.u.loops(1)
            quiet = quiet + 1 if len(sd.calls) == before else 0
            before = len(sd.calls)
            if quiet > quiet_for:
                return

    # -- the pattern ---------------------------------------------------------------------------
    def raw(self) -> bytes:
        return bytes(self.m.read(self.m.r32(self.current), PATTERN_SIZE))

    def steps(self, raw: bytes, track: int, n: int) -> list[tuple]:
        """(note, instrument, V, m, FX 1 type, value, FX 2 type, value), as the model has a step"""
        base = TRACKS_AT + track * TRACK_SIZE + 1
        out = []
        for k in range(n):
            s = raw[base + 8 * k:base + 8 * k + 8]
            out.append((sb(s[0]), s[1], sb(s[6]), sb(s[7]), s[4], s[5], s[2], s[3]))
        return out

    # -- TR T0T --------------------------------------------------------------------------------
    def settings(self) -> int:
        return self.u.settings()

    def put(self, rows: list[model.Row], speed: int, layout: int, seed: int = 0) -> None:
        s, m = self.settings(), self.m
        m.write(s, bytes([0, speed, layout, 0]))                     # Custom beat
        for r, row in enumerate(rows):
            m.write(s + S_ROWS + r * ROW_SIZE, bytes([row.name, row.instrument, row.sound, row.track, row.length,
                                                     row.accent_instrument, row.accent_sound, 100, 0]))
            m.write(s + S_STEP + r * 128, bytes(row.steps))
            bits = bytearray(16)
            for i, a in enumerate(row.accents):
                if a:
                    bits[i // 8] |= 1 << (i % 8)
            m.write(s + S_ACCENT + r * 16, bytes(bits))
            m.write(s + S_FX + r * 512, b"".join(bytes(f) for f in row.fx))
        m.write(s + S_HUMANIZE, bytes([row.humanize for row in rows] + [seed]))

    def kinds(self) -> list[tuple[int, int, int]]:
        """(kind, slices, sample) of each instrument, as TR T0T read them at open"""
        a = self.u.sym("trtot12_GLOBAL__N_111instrumentsE")
        return [tuple(self.m.read(a + INSTRUMENT_INFO * i, 3)) for i in range(67)]

    def volumes(self) -> list[int]:
        """Each instrument's Volume as TR T0T read it at open (0 for synths and MIDI)"""
        a = self.u.sym("trtot12_GLOBAL__N_111instrumentsE")
        return [self.m.r8(a + INSTRUMENT_INFO * i + 3) for i in range(67)]

    def offsets(self) -> list[int]:
        """Each instrument's MIDI Offset in microsteps, as TR T0T read it at open (0 but for MIDI)"""
        a = self.u.sym("trtot12_GLOBAL__N_111instrumentsE")
        return [self.m.r8(a + INSTRUMENT_INFO * i + 4) for i in range(67)]

    def is_open(self) -> bool:
        return self.u.var("opened") == 1

    def open(self) -> bool:
        if self.u.open_trtot() < 0:
            return False
        self.u.loops(4)
        return self.is_open()

    def open_direct(self) -> bool:
        self.m.call(self.m.addr("_ZN4mods5trtot4openEv"), max_insns=100_000_000)
        self.u.loops(4)
        return self.is_open()

    def cancel(self) -> None:
        self.u.press(BUTTON[CANCEL])
        self.u.loops(4)

    def stored(self) -> None:
        """Settings written into memory into the project's record, as TR T0T's close does"""
        self.m.call(self.m.addr("_ZN4mods20projectSettingEditedEv"), max_insns=100_000_000)
        self.u.loops(4)


def midi_velocity(run: Run, instrument: int) -> int:
    m = run.m
    return m.call(m.addr("_ZN9Sequencer17getInstrumentVeloEh"), m.addr("sequencer"), instrument) & 0xFF


def midi_velocity_at(run: Run, instrument: int) -> int:
    """Where a MIDI instrument's velocity is in mtProject: each byte holds one bit of its own place, read back through
    CE's getter, once for each bit"""
    m, project = run.m, run.m.sym("mtProject")
    was = bytes(m.read(project.addr, project.size))
    at = 0
    for bit in range(project.size.bit_length()):
        m.write(project.addr, bytes(i >> bit & 1 for i in range(project.size)))
        at |= midi_velocity(run, instrument) << bit
    m.write(project.addr, was)
    return project.addr + at


def instruments_of(run: Run) -> list[model.Instrument]:
    """The model's view of CE's instruments, from what the firmware read at open"""
    return [model.Instrument(kind=k, slices=n, sample=bool(s), volume=v, offset=o)
            for (k, n, s), v, o in zip(run.kinds(), run.volumes(), run.offsets())]


def kit() -> list[model.Row]:
    """Every kind of row the plan names, on 16 steps unless said"""
    def row(name, instrument, sound, hits, length=16, track=1, accent=(), accent_instrument=0, accent_sound=0,
            fx=None):
        r = model.Row(name=name, instrument=instrument, sound=sound, track=track, length=length,
                      accent_instrument=accent_instrument, accent_sound=accent_sound)
        for k, v in hits.items():
            r.steps[k] = v
        for k in accent:
            r.accents[k] = True
        for k, f in (fx or {}).items():
            r.fx[k] = f
        return r
    return [
        row(0, 1, 36, {0: 100, 4: 80, 8: 60 | model.MUTED, 12: 100}, accent=(12,)),              # a sample
        row(1, SLICED + 1, 3, {4: 100, 12: 90}, fx={4: (FX_CHANCE, 50, FX_ROLL, 1)}),             # Beat Slice
        row(2, MIDI1 + 1, 60, {2: 100, 10: 70}, length=12),                                       # MIDI, 12 steps
        row(3, SLICE_MODE + 1, 2, {6: 100, 14: 100}, accent=(6,), accent_instrument=2, accent_sound=40,
            fx={14: (FX_VOLUME, 30, FX_CHANCE, 25)}),                                             # Slice; accent sound
        row(4, SYNTH1 + 2, 50, {k: 100 if k % 4 else 55 for k in range(0, 16, 2)}),               # a synth (S2)
        row(5, 4, 40, {1: 100}, track=0),                                                         # Off
        row(6, 0, 40, {3: 100}),                                                                  # no instrument
        row(7, 5, 45, {5: 100, 13: 100}, track=2 + 9),                                            # a sample on track 10
    ]


def compare(run: Run, before: bytes, rows, inst, speed, layout, t0, region, first_step, middle_c, name,
            sample_accent=model.SAMPLE_ACCENT, seed=0) -> dict:
    status, track, left_out, out = model.fill(rows, inst, speed, layout, t0, region, middle_c, sample_accent, seed)
    now = run.raw()
    bad = []
    for t in range(16):
        got = run.steps(now, t, 0x40)
        was = run.steps(before, t, 0x40)
        for k in range(0x40):
            i = k - first_step
            inside = 0 <= i < region[t]
            if t in out and inside:
                want = out[t].get(i)
                if want is None:
                    ok = got[k][0] == -1 and got[k][4] == 0 and got[k][6] == 0
                    if not ok:
                        bad.append(f"track {t + 1} step {k:#04x}: {got[k]}, want an empty step")
                elif got[k] != want:
                    bad.append(f"track {t + 1} step {k:#04x}: {got[k]}, want {want}")
            elif got[k] != was[k]:
                bad.append(f"track {t + 1} step {k:#04x}: {got[k]}, was {was[k]}")
    written = sorted(t + 1 for t in out)
    check(not bad, f"{name}: the pattern is the model's (tracks {written}, {left_out} hits left out)",
          "; ".join(bad[:4]) + (f"; {len(bad)} in all" if bad else ""))
    return out


def test_samples(axf: Path, folder: Path) -> None:
    print(f"-- {folder.name} --", flush=True)
    run = Run(axf, folder)
    m = run.m
    check(run.booted, "the project boots to the Pattern screen")
    mt = m.addr("mtProject")
    # instrument 13 put in Slice mode, as its Instrument page would: TR T0T reads it at open
    m.write(mt + SLICE_MODE * INSTRUMENT_SIZE + PLAY_MODE, bytes([PLAY_MODE_SLICE]))
    slices = m.r8(mt + SLICE_MODE * INSTRUMENT_SIZE + SLICE_NUMBER)
    # instrument 1's Volume at +12 dB, as its Instrument page would set it; instrument 5 left at the project's
    m.write(mt + VOLUME, bytes([75]))
    volume5 = m.r8(mt + 4 * INSTRUMENT_SIZE + VOLUME)
    # MIDI 1's own velocity at 64, as its Instrument page would set it: a hit at 100 has no V, so it plays 64
    m.write(midi_velocity_at(run, MIDI1), bytes([64]))
    original = run.raw()
    rows = kit()
    run.put(rows, 0, model.OWN)
    check(run.open(), "TR T0T opens")
    k = run.kinds()
    check(k[SLICED][0] == model.BEAT_SLICE and k[SLICED][1] == m.r8(mt + SLICED * INSTRUMENT_SIZE + SLICE_NUMBER)
          and k[SLICED][1] > 1 and k[SLICED][2],
          "instrument 12 is read as a Beat Slice sample with its slices", f"{k[SLICED]}")
    check(k[SLICE_MODE][:2] == (model.SLICE, slices) and slices > 1, "instrument 13 is read as a Slice sample",
          f"{k[SLICE_MODE]}, {slices} slices")
    check(k[0] == (model.NOTE, 0, 1), "instrument 1 is a sample", str(k[0]))
    vol = run.volumes()
    check(vol[0] == 75 and vol[4] == volume5 and not any(vol[SYNTH1:]),
          "each sample's Volume is read (instrument 1 at +12 dB); synths none", f"{vol[0]}, {vol[4]}, {volume5}")
    check(vol[MIDI1] == 64 and vol[MIDI1 + 1] == midi_velocity(run, MIDI1 + 1),
          "each MIDI instrument's own velocity is read (MIDI 1 at 64)", f"{vol[MIDI1]}, {vol[MIDI1 + 1]}")
    empty = next(i for i in range(MIDI1) if not m.r8(mt + i * INSTRUMENT_SIZE))
    check(m.r8(mt + empty * INSTRUMENT_SIZE + VOLUME) == 0 and vol[empty] == 50,
          "an empty slot counts as 0 dB, as a sample loaded into it starts", f"slot {empty + 1}: {vol[empty]}")
    check(all(x[:1] == (model.MIDI,) and not x[2] for x in k[MIDI1:MIDI1 + 16]), "MIDI 1-16 are MIDI",
          str(k[MIDI1]))
    check(all(x == (model.NOTE, 0, 0) for x in k[SYNTH1:SYNTH1 + 3]), "S1-S3 on ACD play notes",
          str(k[SYNTH1:SYNTH1 + 3]))
    inst = instruments_of(run)
    whole = [0x40] * 16
    compare(run, original, rows, inst, 0, model.OWN, 0, whole, 0, 2, "Normal, Own tracks, Middle C 2")
    # the kick's velocity 80 on instrument 1 at +12 dB: 75 - (100 - 80) / 2 = 65, 4.8 dB under the sample's level;
    # its 100 writes no V, its accent (no accent sound) V 85, Sample accent's 10 over it; MIDI's 70 on an own
    # velocity of 64 is V 35, which plays 44: V 70 would play 88, louder than its 100's 64
    now = run.raw()
    got = {(k, s[2]) for t in range(16) for k, s in enumerate(run.steps(now, t, 0x40)) if s[1] == 0 and s[0] >= 0}
    want = {(k + r, v) for r in range(0, 0x40, 16) for k, v in ((0, -1), (4, 65), (12, 85))}
    check(got == want, "a sample's V follows its Volume: at +12 dB velocity 80 writes 65 and an accent 85, each time the beat repeats",
          str(sorted(got)))
    midi = {s[2] for t in range(16) for s in run.steps(now, t, 0x40) if s[1] == MIDI1 and s[0] >= 0}
    check(midi == {-1, 35}, "a MIDI hit's V follows the instrument's own velocity: at 64, velocity 70 writes 35", str(midi))
    run.cancel()
    check(not run.is_open() and run.raw() == original, "Cancel puts the pattern back byte for byte")

    # Sample accent, as Config's Enter sets it: the value, then the item's action, which takes it and tells CE
    # the project has changed. 50 is no louder than the sample; 100 reaches V 100
    menu = m.addr("_ZN4mods5trtot16sampleAccentMenuE")
    check(m.r8(menu) == model.SAMPLE_ACCENT, "Config shows 60 for a project that hasn't set it", str(m.r8(menu)))
    for value in (0, 50, 25, model.SAMPLE_ACCENT):
        m.write(menu, bytes([value]))
        m.call(m.addr("_ZN4mods5trtot19sampleAccentChangedEv"))
        run.stored()
        check(m.r8(run.settings() + S_SAMPLE_ACCENT) == value, f"Sample accent {50 + value}: the project's")
        if check(run.open(), f"Sample accent {50 + value}: TR T0T opens"):
            compare(run, original, rows, inst, 0, model.OWN, 0, whole, 0, 2, f"Sample accent {50 + value}", value)
            run.cancel()

    for speed in range(1, len(model.SPEEDS)):
        for layout in (model.OWN, model.FEWEST):
            for middle_c in (0, 3):
                run.put(rows, speed, layout)
                m.write(m.addr("mtConfig") + MIDDLE_C, bytes([middle_c]))
                m.write(run.tp, bytes([3]))                       # the cursor on track 4
                name = f"Speed {speed}, {('Own tracks', 'Fewest')[layout]}, Middle C {middle_c}, cursor on track 4"
                if not check(run.open(), f"{name}: TR T0T opens"):
                    continue
                compare(run, original, rows, inst, speed, layout, 3, [0] * 3 + [0x40] * 13, 0, middle_c, name)
                run.cancel()
                check(run.raw() == original, f"{name}: Cancel puts the pattern back")
    m.write(m.addr("mtConfig") + MIDDLE_C, bytes([2]))
    m.write(run.tp, bytes([0]))

    # a selection: rows 0x08-0x17 from track 3 to track 5 (the kit, not the selection, says which tracks)
    run.put(rows, 3, model.FEWEST)
    m.write(run.tp, bytes([2]))
    m.write(run.tp + SELECT_STATE, bytes([2]))
    m.write(run.tp + SELECT_START_TRACK, bytes([2]))
    m.write(run.tp + SELECT_START_STEP, struct.pack("<h", 0x17))     # backwards: TR T0T sorts them
    m.write(run.tp + SELECT_END_TRACK, bytes([4]))
    m.write(run.tp + SELECT_END_STEP, struct.pack("<h", 0x08))
    m.write(run.tp + SELECT_COLUMN, bytes([0]))
    if check(run.open_direct(), "a selection: TR T0T opens"):
        compare(run, original, rows, inst, 3, model.FEWEST, 2, [0] * 2 + [16] * 14, 0x08, 2,
                "a selection of rows 0x08-0x17 from track 3, Triplet, Fewest")
        run.cancel()
        check(run.raw() == original, "a selection: Cancel puts the pattern back")
    m.write(run.tp + SELECT_STATE, bytes([0]))
    m.write(run.tp, bytes([0]))

    # Fill, then Play: what CE's sequencer plays
    run.put(rows, 0, model.OWN)
    check(run.open(), "TR T0T opens for Fill")
    run.u.press(BUTTON[FILL])
    run.u.loops(4)
    check(not run.is_open(), "Fill closes TR T0T")
    _, _, _, out = model.fill(rows, inst, 0, model.OWN, 0, whole, 2)
    run.notes.clear()
    run.midi.clear()
    run.u.press(PLAY)
    run.u.loops(900)                                              # about two bars of 16 steps
    run.u.press(PLAY)
    bad, by_kind = [], {}
    for t, hits in out.items():
        want = [(w[1], w[0]) for _, w in sorted(hits.items())]
        kind = "synth" if want[0][0] >= SYNTH1 else "midi" if want[0][0] >= MIDI1 else "sample"
        by_kind.setdefault(kind, []).append(t)
        if kind == "sample":
            got = [(i, n) for tr, i, n in run.notes if tr == t]
        else:                                   # one synth row and one MIDI row in this kit
            got = [(want[0][0], n) for n, _, to_synth in run.midi if to_synth == (kind == "synth")]
        if len(got) < 3 or got != (want * 8)[:len(got)]:
            bad.append(f"track {t + 1} ({kind}): played {got[:6]}, want {want[:6]}")
    check(not bad and sorted(by_kind) == ["midi", "sample", "synth"],
          "each track plays the model's notes on their instruments, in order: samples, Beat Slice and Slice "
          "samples, a synth, MIDI", "; ".join(bad[:3]) + f" {by_kind}")


def records(data: bytes) -> dict[int, tuple[int, bytes]]:
    out, at = {}, 12
    while at + 4 <= len(data):
        i, v, n = struct.unpack_from("<BBH", data, at)
        out[i] = (v, data[at + 4:at + 4 + n])
        at += 4 + n
    return out


def image(recs: dict[int, tuple[int, bytes]]) -> bytes:
    import zlib
    payload = b"".join(struct.pack("<BBH", i, v, len(d)) + d for i, (v, d) in sorted(recs.items()))
    return b"MTP1" + struct.pack("<HHI", 1, len(payload), zlib.crc32(payload)) + payload


def test_mods_bin(axf: Path, folder: Path) -> None:
    print(f"-- {folder.name}: mods.bin --", flush=True)
    run = Run(axf, folder)
    m = run.m
    check(run.booted, "the project boots to the Pattern screen")
    k = run.kinds()
    check(run.open() and all(x == (model.PERC, 0, 0) for x in run.kinds()[SYNTH1:SYNTH1 + 3]),
          "S1-S3 on PERC are read as PERC", str(run.kinds()[SYNTH1:SYNTH1 + 3]))
    run.cancel()
    s = run.settings()
    for r in range(8):
        m.write(s + S_ROWS + r * ROW_SIZE + 4, bytes([128]))
        m.write(s + S_STEP + r * 128, bytes(range(1, 101)) + bytes(range(1, 29)))
        m.write(s + S_ACCENT + r * 16, bytes([0x5A ^ r]) * 16)
        m.write(s + S_FX + r * 512, bytes([FX_ROLL, 1 + r, FX_CHANCE, 50]) * 128)
    m.write(s + S_NAMES, b"Fullest\0")
    m.write(s + S_SAMPLE_ACCENT, bytes([37]))
    run.stored()
    fullest = bytes(m.read(s, S_SIZE))
    # a Save, as the File screen's: the project's own path and name
    m.call(m.addr("_ZN12cFileManager11saveProjectEPcS0_"), m.addr("newFileManager"), m.put_str("Projects"),
           m.put_str(run.name), max_insns=200_000_000)
    run.settle()
    files = run.r.sd.files
    saved = bytes(files.get(f"Projects/{run.name}/mods.bin", b""))
    rec = records(saved).get(RECORD)
    check(rec is not None and len(rec[1]) > 5000, "a Save writes TR T0T's record at its fullest",
          f"{len(rec[1]) if rec else None} bytes, mods.bin {len(saved)}")
    # Save As: a new project
    m.call(m.addr("_ZN12cFileManager11saveProjectEPcS0_"), m.addr("newFileManager"), m.put_str("Projects"),
           m.put_str("TT copy"), max_insns=200_000_000)
    run.settle()
    copy = bytes(files.get("Projects/TT copy/mods.bin", b""))
    check(rec is not None and records(copy).get(RECORD) == rec, "Save As carries the record", f"{len(copy)} bytes")
    # Save as Template, notes left out: only Color Song's and Track Length's records are trimmed
    m.call(m.addr("_ZN12cFileManager15saveProjectCopyEPKcS1_b"), m.addr("newFileManager"), m.put_str("Templates"),
           m.put_str("TT template"), 0, max_insns=200_000_000)
    run.settle()
    template = bytes(files.get("Templates/TT template/mods.bin", b""))
    check(rec is not None and records(template).get(RECORD) == rec, "Save as Template carries the record",
          f"{len(template)} bytes, {sorted(records(template))}")

    # a power-on with that Workspace: the settings read back
    recs = records(bytes(files["Workspace/mods.bin"])) if "Workspace/mods.bin" in files else records(saved)
    card = {p: bytes(d) for p, d in files.items()}
    again = Run(axf, folder, card=card)
    check(again.booted and bytes(again.m.read(again.settings(), S_SIZE)) == fullest,
          "a power-on reads the fullest settings back", f"booted {again.booted}")

    # a 16,384-byte mods.bin: the rest of the buffer taken by a newer build's record
    used = len(image(recs))
    recs[NEWER] = (1, bytes(range(256)) * ((MODS_BIN_MAX - used - 4) // 256) +
                   bytes((MODS_BIN_MAX - used - 4) % 256))
    big = image(recs)
    check(len(big) == MODS_BIN_MAX, "the test's mods.bin is 16,384 bytes", str(len(big)))
    card["Workspace/mods.bin"] = big
    third = Run(axf, folder, card=card)
    check(third.booted and bytes(third.m.read(third.settings(), S_SIZE)) == fullest,
          "with a 16,384-byte mods.bin a power-on reads the settings", f"booted {third.booted}")
    m3 = third.m
    m3.write(third.settings() + 1, bytes([2]))                  # an edit (Speed Quarter), then a Save
    third.stored()
    m3.call(m3.addr("_ZN12cFileManager11saveProjectEPcS0_"), m3.addr("newFileManager"), m3.put_str("Projects"),
            m3.put_str(run.name), max_insns=200_000_000)
    third.settle()
    back = bytes(third.r.sd.files.get(f"Projects/{run.name}/mods.bin", b""))
    got = records(back)
    check(len(back) == MODS_BIN_MAX and got.get(NEWER) == recs[NEWER] and rec is not None and
          got.get(RECORD, (0, b""))[1] not in (b"", rec[1]),
          "a Save writes it back whole: the newer record kept, TR T0T's with the edit",
          f"{len(back)} bytes, records {sorted(got)}")


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    axf, source = Path(sys.argv[1]), Path(sys.argv[2])
    with tempfile.TemporaryDirectory() as tmp:
        made = {f.name: f for f in projects.make_all(source, Path(tmp))}
        test_samples(axf, made["TT2 Samples"])
        test_mods_bin(axf, made["TT1 PERC"])
    print(f"{failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The TR T0T device test's projects (docs/mt/TRTOT_PLAN.md 13.1), and the rigs' (test_trtot_screen.py).

    python tools/emu/make_trtot_test_projects.py "<project>" "<out folder>"

From a project (read only) whose instruments 1-8 are one-shot samples, writes into "<out folder>"/Projects:

- "TT1 PERC": the three synth parts on PERC (1 voice each, PERC's limit) with its Init patch, every pattern
  0x40 steps and empty. Opens on pattern 0x01.
- "TT2 Samples": the source's instruments, with instrument 12 made a Beat Slice sample of 4 slices if it
  isn't one already (a tone each, 220 to 550 Hz, as Slice Loop's test). Patterns as TT1. ACD on the parts.
- "TT3 Steps": TT1 with every pattern 0x80 steps, so a row of 128 steps fills a whole pattern. Pattern 0x02 is
  0x40 steps and plays PERC's drums one at a time, 4 steps apart (PERC_NOTES: each pair's two notes, then the
  three toms TR T0T uses), to hear what each note is and which of a pair is the harder hit (the plan's D5).
- "TT4 Buttons": TT1 with Humanize, Copy to New, Variable Track Length, Visualizer and Arp Fill on too: six
  mod buttons, so the Pattern screen's buttons have a 4th page with TR T0T on it.

- "TT5 Listen" and "TT6 Slices": TT1 and TT2 under new names, for the run after 2026-12-20's (13.1). The rigs
  don't use them.
- "TT7 Pads": the pads as CE's (the plan's 4.10) on every kind of instrument in one project: the parts on
  PERC, instruments 1-8 the source's, 12 a Beat Slice sample as TT2's, and 13 the same sample in Slice mode.
- "TT8 Accents": TT2 under a new name, for the accent's level on a sample and the screen changes (4.11, 4.12).
- "TT9 Length": TT7 with Arp Fill on too, for the whole beat's Length, Show and Duplicate (4.13), the card's themes,
  and the pads heard in both mods after Arp Fill 1.3 came in.
- "FP1 Fills": TT9 under a new name, for the short check of both mods on the shared module (section 18).
- "TT10 Humanize": Humanize by ear (4.9). The kit is set: the source's samples 1, 2, 7 and 6 (a kick, a snare, a clap and a
  rimshot in the user's project) and PERC, the hats on S1 and S2 so the closed one doesn't cut the open one. The beat is
  House 3, every row at 0 %.

- "TT11 Beats": TT10's kit with a low tom for the rimshot's row, on Trap 1, to hear the beats and their Rolls (6.1).
- "TT12 Old beat": TT10's kit on Half-time as TR T0T 1.0 and 1.1 saved it, a beat that's gone since 1.2.

- "AT1 Levels": quieter hits and notes on samples and MIDI, for Arp Fill 1.4 and TR T0T 1.3, both On. MIDI 1's own velocity
  is 100. Pattern 0x01 has a note on instrument 2, a sample, on track 1, and one on MIDI 1 on track 2: with Arp Fill's
  Velocity on Inst, 60 % is V 30 and V 47. TR T0T is for track 3 on: it opens on its Kit page with House 2 and Layout
  on Fewest: TT10's kit with the closed hat on MIDI 1, whose hits, all at 70, are V 55.

TR T0T On in each project's mods.bin, with no TR T0T record but in TT10 to TT12 and AT1, so its settings are the defaults. The other
mods' switches are Off unless named. Pads, Scale and Root at CE's defaults; each part's macros its engine's
Init patch's. Side files (*.bin) and Workspace patches (*.patch) of the source are removed.
"""
from __future__ import annotations

import shutil
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs"))
import make_arpfill_test_projects as af  # noqa: E402
import make_masterfx_test_project as mfx  # noqa: E402
import make_slicethru_test_projects as sl  # noqa: E402
from make_masterfx_test_project import ce  # noqa: E402

MOD_COUNT = 20                          # Mod::kCount
MOD_HUMANIZE, MOD_VISUALIZER, MOD_COPYPATTERN, MOD_TRACKLEN, MOD_ARPFILL, MOD_TRTOT = 1, 5, 9, 12, 18, 19
PERC_NOTES = tuple(range(60, 72)) + (48, 57, 72)  # C5 to B5, then C4, A4 and C6 (trtot.cpp's kPercSound)
SLICE_SAMPLE = 11                       # instrument 12's slot (0-based)
PLAY_MODE_SLICE = 4                     # strInstrument::playMode, CE's playModeSlice
SLOT_MACROS, MACROS = af.SLOT_MACROS, af.MACROS


def switches(*mods: int) -> bytes:
    on = bytearray(MOD_COUNT)
    for mod in mods:
        on[mod] = 1
    return bytes(on)


def pattern(steps: int) -> bytes:
    data = bytearray(mfx.pattern((0, 0, 0)))
    for track in range(ce.TRACKS):
        data[ce.PATTERN_HEADER + track * (1 + ce.STEPS * ce.STEP_V6)] = steps - 1
    return bytes(data)


def perc_pattern() -> bytes:
    data = bytearray(pattern(0x40))
    first = ce.PATTERN_HEADER + 1                   # track 1
    for i, note in enumerate(PERC_NOTES):
        at = first + 4 * i * ce.STEP_V6
        data[at:at + 2] = bytes((note, mfx.SYNTH_INSTRUMENTS))
    return bytes(data)


def make(source: Path, out: Path, name: str, steps: int, engine: str, mods, slice_sample: bool = False,
         slice_mode: bool = False) -> Path:
    folder = out / "Projects" / name
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(source, folder)
    for f in list(folder.glob("*.bin")) + list(folder.glob("*.patch")):
        f.unlink()
    voices = (1, 1, 1)
    mt = bytearray(mfx.project_file((folder / "project.mt").read_bytes(), name, voices=voices, engine=engine))
    mt[af.SCALE], mt[af.OFFSET], mt[af.ROOT] = af.CHROMATIC, af.NOTE_OFFSET, af.C3
    mt[af.ACTUAL_PATTERN] = 1
    for part in range(3):
        at = ce.SLOT_RECORDS + part * ce.SLOT_RECORD_SIZE + SLOT_MACROS
        mt[at:at + MACROS] = bytes(mfx.INIT_MACROS[engine])
    (folder / "project.mt").write_bytes(bytes(mt))
    (folder / "patterns").mkdir(exist_ok=True)
    data = pattern(steps)
    for f in list((folder / "patterns").glob("pattern_*.mtp")) + [folder / "patterns" / "pattern_01.mtp"]:
        f.write_bytes(data)
    if name == "TT3 Steps":
        (folder / "patterns" / "pattern_02.mtp").write_bytes(perc_pattern())
    (folder / "mods.bin").write_bytes(af.mods_file([(0, 1, switches(*mods))]))
    if slice_sample:
        instruments = folder / "instruments"
        own = [f for f in instruments.glob("*.pti") if int(f.name.split()[0]) - 1 == SLICE_SAMPLE]
        if not own or own[0].read_bytes()[sl.PTI_HEADER + sl.PLAY_MODE] != sl.PLAY_MODE_BEAT_SLICE:
            template = next((f for f in sorted(instruments.glob("*.pti"))
                             if f.read_bytes()[sl.PTI_HEADER + sl.PLAY_MODE] == sl.PLAY_MODE_BEAT_SLICE), None)
            if template is None:
                raise SystemExit(f"{source}: no Beat Slice instrument to copy for instrument 12")
            for f in own:
                f.unlink()
            file = "12 TT break.pti"
            (instruments / file).write_bytes(sl.pti(template.read_bytes(), "TT break", 2 * sl.RATE, False))
    if slice_mode:  # instrument 13: instrument 12's sample and slices, in Slice mode
        instruments = folder / "instruments"
        for f in instruments.glob("*.pti"):
            if int(f.name.split()[0]) == 13:
                f.unlink()
        twelve = next(f for f in instruments.glob("*.pti") if int(f.name.split()[0]) - 1 == SLICE_SAMPLE)
        data = bytearray(sl.pti(twelve.read_bytes(), "TT slices", 2 * sl.RATE, False))
        data[sl.PTI_HEADER + sl.PLAY_MODE] = PLAY_MODE_SLICE
        (instruments / "13 TT slices.pti").write_bytes(bytes(data))
    return folder


def kit_record(number: int, length: int, beat: dict, fx: dict | None = None, tom: bool = False, layout: int = 0,
               page: int = 1, midi_hat: bool = False) -> bytes:
    """TR T0T's record (trtot.cpp's encode): TT10's kit, and a beat as loadBeat() copies it"""
    rows = (("KD", 1, 60, 0), ("SN", 2, 60, 0), ("CP", 7, 60, 0), ("RS", 6, 60, 0),      # name, instrument, sound, accent
            ("CH", 65, 64, 65), ("OH", 66, 66, 67), ("RD", 67, 69, 0), ("SH", 67, 70, 0))
    names = ("KD", "SN", "CP", "RS", "CH", "OH", "LT", "MT", "HT", "CY", "RD", "CB", "SH", "PC")
    if tom:                                         # the source's sample 6 as LT
        rows = tuple(("LT",) + row[1:] if row[0] == "RS" else row for row in rows)
    if midi_hat:                                    # MIDI 1's General MIDI closed hat, with no accent sound
        rows = tuple(("CH", af.MIDI1 + 1, 42, 0) if row[0] == "CH" else row for row in rows)
    head = bytes((number, 0, layout, page)) + bytes(2 * 33)    # Speed and Sample accent as new
    for name, instrument, sound, accent in rows:
        head += bytes((names.index(name), instrument, sound, 1, length - 1, instrument if accent else 0, accent))
    head += bytes((100,)) * 8
    level = {"X": 100, "x": 70, "g": 40}
    steps = b"".join(bytes(level.get(c, 0) for c in beat.get(row[0], "-" * length)) for row in rows)
    which, values = b"", b""
    for row in rows:
        at = {i - 1: v for i, v in (fx or {}).get(row[0], {}).items()}
        which += sum(1 << i for i in at).to_bytes(length // 8, "little")
        values += b"".join(bytes((0, 0) + at[i]) for i in sorted(at))
    return head + steps + bytes(8 * (length // 8)) + which + values                       # no accents


def make_humanize_run(source: Path, out: Path) -> list[Path]:
    folder = make(source, out, "TT10 Humanize", 0x40, "PERC", (MOD_TRTOT,))
    from trtot_beats import IDS, P as READY
    with_record(folder, kit_record(IDS["House 3"], *READY["House 3"]))
    return [folder]


def with_record(folder: Path, record: bytes) -> None:
    (folder / "mods.bin").write_bytes(af.mods_file([(0, 1, switches(MOD_TRTOT)), (MOD_TRTOT + 1, 1, record)]))


HALF_TIME = (30, 16, {"KD": "X" + "-" * 15, "SN": "-" * 8 + "X" + "-" * 7, "CH": "x---" * 4})     # 1.0's number and steps


def make_beats_run(source: Path, out: Path) -> list[Path]:
    from trtot_beats import FX, IDS, P as READY
    beats = make(source, out, "TT11 Beats", 0x40, "PERC", (MOD_TRTOT,))
    with_record(beats, kit_record(IDS["Trap 1"], *READY["Trap 1"], fx=FX["Trap 1"], tom=True))
    old = make(source, out, "TT12 Old beat", 0x40, "PERC", (MOD_TRTOT,))
    with_record(old, kit_record(*HALF_TIME))
    return [beats, old]


def make_levels_run(source: Path, out: Path) -> list[Path]:
    from trtot_beats import IDS, P as READY
    folder = make(source, out, "AT1 Levels", 0x40, "PERC", (MOD_ARPFILL, MOD_TRTOT))
    mt = bytearray((folder / "project.mt").read_bytes())
    mt[af.MIDI1_VELOCITY] = 100
    (folder / "project.mt").write_bytes(bytes(mt))
    (folder / "patterns" / "pattern_01.mtp").write_bytes(af.pattern(0x40, (af.SAMPLE, af.MIDI1)))
    record = kit_record(IDS["House 2"], *READY["House 2"], layout=1, page=2, midi_hat=True)
    (folder / "mods.bin").write_bytes(af.mods_file([(0, 1, switches(MOD_ARPFILL, MOD_TRTOT)), (MOD_TRTOT + 1, 1, record)]))
    return [folder]


def make_all(source: Path, out: Path) -> list[Path]:
    return [make(source, out, "TT1 PERC", 0x40, "PERC", (MOD_TRTOT,)),
            make(source, out, "TT2 Samples", 0x40, "ACD", (MOD_TRTOT,), slice_sample=True),
            make(source, out, "TT3 Steps", 0x80, "PERC", (MOD_TRTOT,)),
            make(source, out, "TT4 Buttons", 0x40, "PERC",
                 (MOD_HUMANIZE, MOD_COPYPATTERN, MOD_TRACKLEN, MOD_VISUALIZER, MOD_ARPFILL, MOD_TRTOT))]


def make_second_run(source: Path, out: Path) -> list[Path]:
    return [make(source, out, "TT5 Listen", 0x40, "PERC", (MOD_TRTOT,)),
            make(source, out, "TT6 Slices", 0x40, "ACD", (MOD_TRTOT,), slice_sample=True)]


def make_third_run(source: Path, out: Path) -> list[Path]:
    return [make(source, out, "TT7 Pads", 0x40, "PERC", (MOD_TRTOT,), slice_sample=True, slice_mode=True)]


def make_fourth_run(source: Path, out: Path) -> list[Path]:
    return [make(source, out, "TT8 Accents", 0x40, "ACD", (MOD_TRTOT,), slice_sample=True)]


def make_fifth_run(source: Path, out: Path) -> list[Path]:
    return [make(source, out, "TT9 Length", 0x40, "PERC", (MOD_TRTOT, MOD_ARPFILL), slice_sample=True, slice_mode=True)]


def make_shared_run(source: Path, out: Path) -> list[Path]:
    return [make(source, out, "FP1 Fills", 0x40, "PERC", (MOD_TRTOT, MOD_ARPFILL), slice_sample=True, slice_mode=True)]


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    for folder in make_all(source, out) + make_second_run(source, out) + make_third_run(source, out) \
            + make_fourth_run(source, out) + make_fifth_run(source, out) + make_shared_run(source, out) \
            + make_humanize_run(source, out) + make_beats_run(source, out) \
            + make_levels_run(source, out):
        print(f"wrote {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

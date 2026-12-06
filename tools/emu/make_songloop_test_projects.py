# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The Song Loop 1.1 device test's project (docs/mt/CE_PORT_PLAN.md 3.9, the 1.1 step).

    python tools/emu/make_songloop_test_projects.py "<project>" "<out folder>" ["<name>"]

From a project (read only), writes "<out folder>"/Projects/"SL1 late move" (or "<name>"; 1.2's run
used "SL2 song loop 1.2"): 120 BPM, Song Loop On (every
other mod Off), Synth 1 and Synth 2 on ACD's Init patch with one voice each, and a song of patterns 1 to
0x0C (positions 1-12).

- Patterns 1-6, 16 steps (0x00-0x0F): track 1 plays Synth 1 at 0x00 and 0x08, one pitch per pattern
  (C4 D4 E4 F4 G4 A4), so you hear where the song is. Track 2 plays a high C6 on Synth 2 at 0x0D, the
  cue: a press right after it lands in the last two steps, after the Tracker has picked the next
  pattern (at 120 BPM it does that on steps 0x0E and 0x0F). Track 16 has a volume alone (no note,
  no sound, no MIDI) on 0x00, so its block shows in the Song grid where Left from the pattern
  column puts the cursor: something for the grid's Delete and Undo (1.2).
- Patterns 7-0x0C, 4 steps (0x00-0x03): track 1 plays Synth 1 at 0x00 (C5 D5 E5 F5 G5 A5). A pattern
  lasts half a second and the last two of its four steps are the late window, so presses made at any
  moment land in it about half the time.

Every note has a note off two steps later. Every other pattern file the source has gets an empty
16-step pattern. Side files (*.bin) and Workspace patches (*.patch) of the source are removed.
"""
from __future__ import annotations

import shutil
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_masterfx_test_project as mfx  # noqa: E402
from make_masterfx_test_project import ce  # noqa: E402

NAME = "SL1 late move"
SONGLOOP = 13                           # Mod::songloop: its switch in record 0
MOD_COUNT = 18                          # Mod::kCount
SYNTH1, SYNTH2 = 64, 65                 # SYNTH_INSTRUMENTS_START_IDX + part
VOLUME = 60
NOTE_OFF = mfx.NOTE_OFF_DEFAULT
SONG = 0x10                             # strMtProjectRemote::song after the header: playlist[255]
SONG_MAX = 255
VALUES = 0x110                          # strMtValues (sim_songstop.py)
PATTERN_BITMASK = VALUES + 521          # allPatternsBitmask: tracks 1-8 with content, per pattern
PATTERN_BITMASK_MIDI = VALUES + 1331
LONG_PITCHES = (60, 62, 64, 65, 67, 69)
SHORT_PITCHES = (72, 74, 76, 77, 79, 81)
CUE, CUE_STEP = 84, 0x0D
MARK_TRACK, MARK_VOLUME = 15, 50        # track 16: a volume alone, shown in the grid, silent


def step_at(track: int, step: int) -> int:
    return ce.PATTERN_HEADER + track * (1 + ce.STEPS * ce.STEP_V6) + 1 + step * ce.STEP_V6


def empty(last: int) -> bytearray:
    data = bytearray(mfx.pattern((0, 0, 0)))
    for track in range(ce.TRACKS):
        data[step_at(track, 0) - 1] = last
    return data


def note(data: bytearray, track: int, step: int, pitch: int, instrument: int, last: int) -> None:
    at = step_at(track, step)
    data[at:at + 2] = bytes((pitch, instrument))
    data[at + mfx.STEP_VOLUME_AT] = VOLUME
    if step + 2 <= last:
        data[step_at(track, step + 2)] = NOTE_OFF


def long_pattern(pitch: int) -> bytes:
    data = empty(0x0F)
    for step in (0x00, 0x08):
        note(data, 0, step, pitch, SYNTH1, 0x0F)
    note(data, 1, CUE_STEP, CUE, SYNTH2, 0x0F)
    data[step_at(MARK_TRACK, 0x00) + mfx.STEP_VOLUME_AT] = MARK_VOLUME
    return bytes(data)


def short_pattern(pitch: int) -> bytes:
    data = empty(0x03)
    note(data, 0, 0x00, pitch, SYNTH1, 0x03)
    return bytes(data)


def mods_file() -> bytes:
    switches = bytearray(MOD_COUNT)
    switches[SONGLOOP] = 1
    payload = struct.pack("<BBH", 0, 1, len(switches)) + bytes(switches)
    return mfx.MODS_MAGIC + struct.pack("<HHI", 1, len(payload), zlib.crc32(payload)) + payload


def make(source: Path, out: Path, name: str = NAME) -> Path:
    folder = out / "Projects" / name
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(source, folder)
    for f in list(folder.glob("*.bin")) + list(folder.glob("*.patch")):
        f.unlink()
    patterns = [long_pattern(p) for p in LONG_PITCHES] + [short_pattern(p) for p in SHORT_PITCHES]
    count = len(patterns)
    mt = bytearray(mfx.project_file((folder / "project.mt").read_bytes(), name, voices=(1, 1, 1),
                                    tempo=120.0, engine="ACD"))
    mt[SONG:SONG + SONG_MAX] = bytes(range(1, count + 1)).ljust(SONG_MAX, b"\0")
    masks = [0b11] * len(LONG_PITCHES) + [0b01] * len(SHORT_PITCHES)
    mt[PATTERN_BITMASK:PATTERN_BITMASK + SONG_MAX] = bytes(masks).ljust(SONG_MAX, b"\0")
    midi = [1 << (MARK_TRACK - 8)] * len(LONG_PITCHES) + [0] * len(SHORT_PITCHES)
    mt[PATTERN_BITMASK_MIDI:PATTERN_BITMASK_MIDI + SONG_MAX] = bytes(midi).ljust(SONG_MAX, b"\0")
    (folder / "project.mt").write_bytes(bytes(mt))
    (folder / "mods.bin").write_bytes(mods_file())
    pats = folder / "patterns"
    pats.mkdir(exist_ok=True)
    for f in pats.glob("pattern_*.mtp"):
        f.write_bytes(bytes(empty(0x0F)))
    for number, data in enumerate(patterns, 1):
        (pats / f"pattern_{number:02d}.mtp").write_bytes(data)
    return folder


def main() -> int:
    if len(sys.argv) not in (3, 4):
        print(__doc__)
        return 2
    name = sys.argv[3] if len(sys.argv) == 4 else NAME
    print(f"wrote {make(Path(sys.argv[1]), Path(sys.argv[2]), name)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

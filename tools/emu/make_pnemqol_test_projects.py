# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The PNEM QoL device test's projects (docs/mt/PNEM_QOL_PORT_PLAN.md 8.3).

    python tools/emu/make_pnemqol_test_projects.py "<project>" "<out folder>"

From a project (read only), writes into "<out folder>"/Projects:

- "QOL1 synth mute": Synth 1 DIRT, Synth 2 ACD, Synth 3 ACD (the headers DIRT, ACD 2, ACD 3), Init
  patches, 4 + 2 + 2 voices held from step 0x00 on tracks 1-8 (make_masterfx_test_project's held
  pattern), every part's reverb and delay sends at 60 and its gain at -21 dB (no clipping to hide a click), and Synth FX on with Overdrive in Synth 3's FX1:
  mute, solo and unmute while it plays, listening for clicks and leaks; the recorder logs the CPU.
- "QOL2 16 tracks": Max tracks 16, the default track names (Track 1-8, Midi 9-16), C Major (Notes scale
  Major, Root note C), Transpose In scale. Every track has a note at step 0x00 (sample tracks the synth
  S1, MIDI tracks M01-M08); tracks 1-3 hold C4, E4, G4 at 0x04 (a C major chord); track 1 has D#4 (out
  of the scale) at 0x08; track 1's 0x0C is S1's C4 with FX1 and FX2 set, for Delete.
- "QOL3 8 tracks": the same with Max tracks 8 (project.mt version 18, which stores it) and Transpose
  Chromatic.

PNEM QoL's own switches are the unit's (Mods/mods.cfg), so the steps turn them on in Config; mods.bin
holds Synth FX's switch and slots (QOL1) or the Transpose record (QOL2, QOL3). Side files (*.bin) of the
source are removed, and the Workspace patches (*.patch), so each part opens on its engine's Init patch.
Each part's six macro values are that Init patch's (make_masterfx_test_project.set_engine): with the
source's, every power-on after the first open played another sound (Synth 1 at 63,0,63,63,0,63).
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

VALUES = 0x110                          # strMtValues in project.mt (sim_songstop.py)
SCALE, ROOT = VALUES + 5, VALUES + 7    # padBoardScale, padBoardRootNote
TRACK_NAMES, TRACK_NAME_SIZE = VALUES + 792, 21         # char TrackNames[8][21]
MIDI_NAMES, MIDI_NAME_SIZE = VALUES + 1331 - 64, 8      # midiTrackNames[8][8], right before the MIDI bitmask
MAJOR = 2                               # scaleNames: Chromatic, Minor, Major, ...
MAX_TRACKS = {8: 1, 16: 3}              # MaxTracksMode
PNEMQOL_RECORD = 18                     # Mod::pnemqol + 1, version 1: Settings{transpose}
SYNTH1, MIDI1 = 64, 48
FX_A, FX_B = (19, 50), (20, 10)         # Glide 50, Gate 10: any two FX, to see Delete clear them
VOLUME = 60
SLOT_GAIN = 0                           # SynthPartSettings::gainDb
QUIET_DB = -21.0                        # CE's default -9: 8 Init voices otherwise reach full scale
MOD_COUNT = 18                          # Mod::kCount: record 0, a switch per mod


def mods_file(records) -> bytes:
    payload = b"".join(struct.pack("<BBH", i, v, len(d)) + d for i, v, d in records)
    return mfx.MODS_MAGIC + struct.pack("<HHI", 1, len(payload), zlib.crc32(payload)) + payload


def step_at(track: int, step: int) -> int:
    return ce.PATTERN_HEADER + track * (1 + ce.STEPS * ce.STEP_V6) + 1 + step * ce.STEP_V6


def put(data: bytearray, track: int, step: int, note: int, instrument: int, fx=(0, 0), fx2=(0, 0)) -> None:
    at = step_at(track, step)
    data[at:at + 6] = bytes((note, instrument, fx[0], fx[1], fx2[0], fx2[1]))
    data[at + mfx.STEP_VOLUME_AT] = VOLUME


def tracks_pattern() -> bytes:
    data = bytearray(mfx.pattern((0, 0, 0)))
    for t in range(ce.TRACKS):
        put(data, t, 0x00, 48 + t, SYNTH1 if t < 8 else MIDI1 + t - 8)
    for t, note in enumerate((60, 64, 67)):
        put(data, t, 0x04, note, SYNTH1)
    put(data, 0, 0x08, 63, SYNTH1)
    put(data, 0, 0x0C, 60, SYNTH1, FX_A, FX_B)
    return bytes(data)


def fresh(source: Path, out: Path, name: str) -> Path:
    folder = out / "Projects" / name
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(source, folder)
    for f in list(folder.glob("*.bin")) + list(folder.glob("*.patch")):
        f.unlink()
    return folder


def write_patterns(folder: Path, pattern: bytes) -> None:
    (folder / "patterns").mkdir(exist_ok=True)
    for f in list((folder / "patterns").glob("pattern_*.mtp")) + [folder / "patterns" / "pattern_01.mtp"]:
        f.write_bytes(pattern)


def synth_mute(source: Path, out: Path) -> Path:
    name = "QOL1 synth mute"
    folder = fresh(source, out, name)
    mt = bytearray(mfx.project_file((folder / "project.mt").read_bytes(), name, voices=(4, 2, 2), engine="ACD"))
    mfx.set_engine(mt, 0, "DIRT")      # its Init macros too: a power-on keeps what project.mt stores
    for slot in range(3):
        struct.pack_into("<f", mt, ce.SLOT_RECORDS + slot * ce.SLOT_RECORD_SIZE + SLOT_GAIN, QUIET_DB)
    (folder / "project.mt").write_bytes(bytes(mt))
    write_patterns(folder, mfx.pattern((4, 2, 2)))
    slots = mfx.slots_record((mfx.NONE, mfx.NONE, (("Overdrive", (), False), None)))
    switches = bytearray(MOD_COUNT)
    switches[mfx.MOD_SYNTHFX] = 1
    (folder / "mods.bin").write_bytes(mods_file([(0, 1, bytes(switches)),
                                                 (mfx.SYNTHFX_RECORD, mfx.SLOTS_VERSION, slots)]))
    return folder


def tracks_project(source: Path, out: Path, name: str, max_tracks: int, in_scale: bool) -> Path:
    folder = fresh(source, out, name)
    mt = bytearray(mfx.project_file((folder / "project.mt").read_bytes(), name, voices=(1, 1, 1), engine="ACD"))
    mt[ce.HEADER_VERSION] = 18          # CE's version with maxTracksMode (6ff1eaa)
    mt[ce.PROJECT_MAX_TRACKS] = MAX_TRACKS[max_tracks]
    mt[SCALE], mt[ROOT] = MAJOR, 0
    for t in range(8):
        at = TRACK_NAMES + t * TRACK_NAME_SIZE
        mt[at:at + TRACK_NAME_SIZE] = f"Track {t + 1}".encode().ljust(TRACK_NAME_SIZE, b"\0")
        at = MIDI_NAMES + t * MIDI_NAME_SIZE
        mt[at:at + MIDI_NAME_SIZE] = f"Midi {t + 9}".encode().ljust(MIDI_NAME_SIZE, b"\0")
    (folder / "project.mt").write_bytes(bytes(mt))
    write_patterns(folder, tracks_pattern())
    (folder / "mods.bin").write_bytes(mods_file([(0, 1, bytes(MOD_COUNT)),
                                                 (PNEMQOL_RECORD, 1, bytes([1 if in_scale else 0]))]))
    return folder


def make_all(source: Path, out: Path) -> list[Path]:
    """The three projects, in out/Projects. tools/run_tests.py checks them with test_power_on_sound.py."""
    return [synth_mute(source, out),
            tracks_project(source, out, "QOL2 16 tracks", 16, True),
            tracks_project(source, out, "QOL3 8 tracks", 8, False)]


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    for folder in make_all(Path(sys.argv[1]), Path(sys.argv[2])):
        print(f"wrote {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

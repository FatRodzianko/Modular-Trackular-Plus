# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The device test projects for the synths' levels and clicks and Synth FX's trims (docs/mt/CE_PORT_PLAN.md
3.15, "Level and clicks"), made from a project that is only read.

    python tools/emu/make_synth_level_test_projects.py <mods.axf> "<project>" "<out folder>"

Written to "<out folder>"/Projects, 120 BPM, a row 125 ms, the parts on Init with the project's sends at 0:

- LV1 levels: Synth 1 ACD, Synth 2 WAVE, Synth 3 PHASE, one voice each.
  Pattern 0x01, 48 rows, tracks 1-3: the same four notes on ACD, then WAVE, then PHASE. As loud as each other.
  Pattern 0x02, 64 rows, track 3, PHASE: one note over and over, loud then soft, then notes that jump with no
  gap. Before, a click at each.
  Pattern 0x03, 64 rows, track 2: the same on WAVE.
- LV2 levels: Synth 1 ACD, Synth 2 DCO6, Synth 3 WTFM. Pattern 0x01 as LV1's; pattern 0x02 is DCO6's clicks.
- LV3 drive: ACD on all three; Synth 2 has Overdrive and Synth 3 Distortion, at their defaults. Pattern 0x01 as
  LV1's: Off, Overdrive, Distortion.
- LV4 8 voices DCO6 heavy and LV5 8 WAVE worst FX: the DCO6 set's E5 and the plugin set's P2
  (DEVICE_TEST_LADDER.md) under these names, for the CPU: the recorder logs it at each Stop.
- LV6 PHASE start: ACD, ACD, PHASE with both Env Amts at 50 %, one voice. Pattern 0x01 is LV1's 0x02: before
  PHASE's DCW opened its top over 40 ms, a click at each loud note.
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

MOD_COUNT, MOD_SYNTHS = 20, 7           # mods.h: Mod::kCount, Mod::synths
TEMPO = 120.0
PHRASE = (48, 55, 63, 72)               # C3 G3 D#4 C5, 3 rows each and a row of rest
ROWS_A_NOTE = 4
LOUD, SOFT = 100, 25
OFF = mfx.NOTE_OFF_DEFAULT
PHASE_START = {14: 0.5, 38: 0.5}        # PP_ENVAMT1, PP_ENVAMT2 (phEngine.h)
VALUES = 0x110                          # strMtValues in project.mt
LAST_INSTRUMENT, ACTUAL_PATTERN = VALUES + 1, VALUES + 4    # what pads play; the pattern the project opens on
PATTERN_BITMASK = VALUES + 521          # allPatternsBitmask: tracks 1-8 with content, per pattern
DRIVE = (mfx.NONE, (("Overdrive", (), False), None), (("Distortion", (), False), None))     # no knobs: defaults


def step_at(track: int, row: int) -> int:
    return ce.PATTERN_HEADER + track * (1 + ce.STEPS * ce.STEP_V6) + 1 + row * ce.STEP_V6


def pattern(rows: int, steps=()) -> bytes:
    """steps: (track, row, note, volume), a track playing its own synth part"""
    data = bytearray(mfx.pattern((0, 0, 0)))
    for track in range(ce.TRACKS):
        data[step_at(track, 0) - 1] = rows - 1
    for track, row, note, volume in steps:
        at = step_at(track, row)
        if note == OFF:
            data[at] = OFF
            continue
        data[at:at + 2] = bytes((note, mfx.SYNTH_INSTRUMENTS + track))
        data[at + mfx.STEP_VOLUME_AT] = volume
    return bytes(data)


def in_turn() -> bytes:
    """The phrase on each part in turn"""
    steps = []
    for track in range(3):
        for i, note in enumerate(PHRASE):
            row = (track * len(PHRASE) + i) * ROWS_A_NOTE
            steps += [(track, row, note, LOUD), (track, row + ROWS_A_NOTE - 1, OFF, 0)]
    return pattern(3 * len(PHRASE) * ROWS_A_NOTE, steps)


def clicks(track: int) -> bytes:
    """32 rows of one note every 2 rows, loud and soft; then 32 rows that jump, every 2 rows. No note offs between"""
    steps = [(track, 2 * i, 48, SOFT if i % 2 else LOUD) for i in range(15)] + [(track, 30, OFF, 0)]
    steps += [(track, 32 + 2 * i, (48, 55, 43, 60, 51)[i % 5], LOUD) for i in range(15)] + [(track, 62, OFF, 0)]
    return pattern(64, steps)


def mods_file() -> bytes:
    """Every mod Off but Synths"""
    switches = bytearray(MOD_COUNT)
    switches[MOD_SYNTHS] = 1
    payload = struct.pack("<BBH", 0, 1, MOD_COUNT) + bytes(switches)
    return mfx.MODS_MAGIC + struct.pack("<HHI", 1, len(payload), zlib.crc32(payload)) + payload


SOUND = (
    ("LV1 levels", ("ACD", "WAVE", "PHASE"), None, (in_turn(), clicks(2), clicks(1))),
    ("LV2 levels", ("ACD", "DCO6", "WTFM"), None, (in_turn(), clicks(1))),
    ("LV3 drive", ("ACD", "ACD", "ACD"), DRIVE, (in_turn(),)),
)


def make(source: Path, out: Path, name: str, engines, slots, patterns, first: int = 1) -> Path:
    """first: the pattern number the project opens on (the emulator's check opens each)"""
    folder = out / "Projects" / name
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(source, folder)
    for f in list(folder.glob("*.bin")) + list(folder.glob("*.patch")):
        f.unlink()
    mt = bytearray(mfx.project_file((folder / "project.mt").read_bytes(), name, voices=(1, 1, 1), tempo=TEMPO))
    for part, engine in enumerate(engines):
        mfx.set_engine(mt, part, engine)
        record = ce.SLOT_RECORDS + part * ce.SLOT_RECORD_SIZE
        struct.pack_into("<f", mt, record + mfx.SLOT_REVERB_SEND, 0.0)
        struct.pack_into("<f", mt, record + mfx.SLOT_DELAY_SEND, 0.0)
    mt[LAST_INSTRUMENT], mt[ACTUAL_PATTERN] = mfx.SYNTH_INSTRUMENTS, first
    masks = [0b111] * len(patterns)
    mt[PATTERN_BITMASK:PATTERN_BITMASK + 255] = bytes(masks).ljust(255, b"\0")
    (folder / "project.mt").write_bytes(bytes(mt))
    base = mods_file()
    (folder / "mods.bin").write_bytes(
        mfx.synthfx_mods_file(base, mfx.slots_record(slots), None, mfx.SLOTS_VERSION) if slots else base)
    for f in (folder / "patterns").glob("pattern_*.mtp"):
        f.write_bytes(pattern(16))
    for number, one in enumerate(patterns, 1):
        (folder / "patterns" / f"pattern_{number:02d}.mtp").write_bytes(one)
    return folder


def make_start(axf: Path, source: Path, out: Path) -> Path:
    """PHASE with its DCW envelope up to 100 %, the patch saved by the firmware and read back"""
    from measure_dco6 import Rig
    from test_synths import PHASE
    r = Rig(axf)
    r.set_instrument(0, PHASE)
    for pid, value in PHASE_START.items():
        r.set_param(0, pid, value)
    r.call(r.first("_ZN5Synth20savePatchToWorkspaceEi"), r.synth, 0, max_insns=200_000_000)
    data = bytes(r.sd.files.get("Workspace/0.patch", b""))
    r = Rig(axf)
    r.set_instrument(0, PHASE)
    r.sd.files["Workspace/0.patch"] = bytearray(data)
    loaded = r.call(r.first("_ZN5Synth22loadPatchFromWorkspaceEi"), r.synth, 0, max_insns=200_000_000) & 0xFF
    if loaded != 1 or r.failures or any(abs(r.get_param(0, k) - v) > 1e-3 for k, v in PHASE_START.items()):
        raise RuntimeError(f"PHASE's patch doesn't load back: {loaded}, {r.failures[:1]}")
    folder = make(source, out, "LV6 PHASE start", ("ACD", "ACD", "PHASE"), None, (clicks(2),))
    (folder / "2.patch").write_bytes(data)
    return folder


def make_load(axf: Path, source: Path, out: Path) -> list:
    """The two CPU projects, 8 voices held"""
    from make_dco6_test_projects import check_patch, patch_bytes
    from measure_dco6 import HEAVY
    projects = out / "Projects"
    names = ("LV4 8 voices DCO6 heavy", "LV5 8 WAVE worst FX")
    for name in names:
        shutil.rmtree(projects / name, ignore_errors=True)
    data = patch_bytes(axf, HEAVY)
    check_patch(axf, data, HEAVY)
    dco6 = mfx.make(source, projects, names[0], (4, 2, 2), engine="DCO6")
    for part in range(3):
        (dco6 / f"{part}.patch").write_bytes(data)
    (dco6 / "mods.bin").write_bytes(mods_file())
    entry = next(e for e in mfx.PLUGIN_LADDER if e[0] == "P2 8 WAVE worst FX")
    wave = mfx.make_plugin_project(source, projects, entry, names[1])
    (wave / "mods.bin").write_bytes(mfx.synthfx_mods_file(mods_file(), mfx.slots_record(entry[4]), (0, 0),
                                                          mfx.SLOTS_VERSION))
    for folder in (dco6, wave):         # the source's 1.2.0 mod files; mods.bin has everything these need
        for f in folder.glob("*.bin"):
            if f.name != "mods.bin":
                f.unlink()
    return [dco6, wave]


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    axf, source, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    folders = [make(source, out, *entry) for entry in SOUND] + make_load(axf, source, out) + [make_start(axf, source, out)]
    for folder in folders:
        print(f"wrote {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

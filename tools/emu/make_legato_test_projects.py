# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The Legato device test's projects (docs/mt/CE_PORT_PLAN.md 3.7, hardware checks).

    python tools/emu/make_legato_test_projects.py <mods.axf> "<project>" "<out folder>"

From a project (read only), writes into "<out folder>", every synth part on WAVE with 1 voice,
Glide Mode Legato and Glide Time 0.15 (a patch the firmware saves itself, in the sound rig, and that
is loaded back and checked), 100 BPM, 64 steps (0x00-0x3F):

- "LG1 Legato On": track 1 plays MIDI instrument M01 (channel 1), track 2 synth S1, one octave
  apart, the same phrase:
    0x00-0x0F  notes at 0x00, 0x04, 0x08, 0x0C; G on 0x04 and 0x08 (legato), 0x0C without (retriggers)
    0x10-0x1F  the same notes, no G anywhere (every note retriggers)
    0x20-0x2F  0x20, then the same pitch with G at 0x24 (CE's order: retriggers), then 0x28 with G
               after a Gate of 10 on 0x24 (the old note has ended: retriggers)
    0x30-0x3F  0x30, 0x34 with G, an OFF at 0x3C (silence to the loop)
  Legato On.
- "LG2 Legato Off": the same with Legato Off: every note retriggers, as CE.
- "LG3 worst On": all 16 tracks busy on every step with G: tracks 1-13 MIDI M01-M13, tracks 14-16
  the synth parts S1-S3, 200 BPM: the Profiler's case. "LG4 worst Off" is the same with Legato Off.

mods.bin holds only the switches (Legato as said, every other mod Off), and side files (*.bin) of
the source are removed, so no importer has anything to do.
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

LEGATO = 8                              # Mod::legato: its switch in record 0
MOD_COUNT = 17                          # Mod::kCount
MIDI1, SYNTH1 = 48, 64
FX_GLIDE, FX_GATE = 19, 20
WAVE = 64
GLIDE_MODE, GLIDE_TIME, LEGATO_MODE, GLIDE_S = 35, 36, 2.0, 0.15
VOLUME = 80                             # of 100, per step


def mods_file(on: bool) -> bytes:
    switches = bytearray(MOD_COUNT)
    switches[LEGATO] = 1 if on else 0
    records = [(0, 1, bytes(switches))]
    payload = b"".join(struct.pack("<BBH", i, v, len(d)) + d for i, v, d in records)
    return mfx.MODS_MAGIC + struct.pack("<HHI", 1, len(payload), zlib.crc32(payload)) + payload


def step_at(track: int, step: int) -> int:
    return ce.PATTERN_HEADER + track * (1 + ce.STEPS * ce.STEP_V6) + 1 + step * ce.STEP_V6


def put(data: bytearray, track: int, step: int, note: int, instrument: int, fx=(0, 0), fx2=(0, 0)) -> None:
    at = step_at(track, step)
    data[at:at + 6] = bytes((note, instrument, fx[0], fx[1], fx2[0], fx2[1]))
    data[at + mfx.STEP_VOLUME_AT] = VOLUME


def off(data: bytearray, track: int, step: int) -> None:
    data[step_at(track, step)] = mfx.NOTE_OFF_DEFAULT


G = (FX_GLIDE, 50)
# (step, note, fx, fx2) for track 1 (MIDI, C4 = 60); track 2 plays the same an octave lower
PHRASE = (
    (0x00, 60, (0, 0), (0, 0)), (0x04, 63, G, (0, 0)), (0x08, 67, G, (0, 0)), (0x0C, 60, (0, 0), (0, 0)),
    (0x10, 60, (0, 0), (0, 0)), (0x14, 63, (0, 0), (0, 0)), (0x18, 67, (0, 0), (0, 0)), (0x1C, 60, (0, 0), (0, 0)),
    (0x20, 60, (0, 0), (0, 0)), (0x24, 60, G, (FX_GATE, 10)), (0x28, 65, G, (0, 0)),
    (0x30, 60, (0, 0), (0, 0)), (0x34, 63, G, (0, 0)),
)


def phrase_pattern() -> bytes:
    data = bytearray(mfx.pattern((0, 0, 0)))
    for step, note, fx, fx2 in PHRASE:
        put(data, 0, step, note, MIDI1, fx, fx2)
        put(data, 1, step, note - 12, SYNTH1, fx, fx2)
    off(data, 0, 0x3C)
    off(data, 1, 0x3C)
    return bytes(data)


def worst_pattern() -> bytes:
    data = bytearray(mfx.pattern((0, 0, 0)))
    for track in range(ce.TRACKS):
        instrument = MIDI1 + track if track < 13 else SYNTH1 + track - 13
        for step in range(mfx.LAST_STEP + 1):
            put(data, track, step, 48 + (track * 5 + step * 7) % 24, instrument, G)
    return bytes(data)


def wave_patch(axf: Path) -> bytes:
    """WAVE with Glide Mode Legato and Glide Time 0.15, saved by the firmware (Synth::savePatchToWorkspace),
    then loaded back on a fresh rig and checked"""
    from test_synths import Rig
    r = Rig(axf)
    r.set_instrument(0, WAVE)
    r.set_voices(0, 1)
    r.set_param(0, GLIDE_MODE, LEGATO_MODE)
    r.set_param(0, GLIDE_TIME, GLIDE_S)
    r.call(r.first("_ZN5Synth20savePatchToWorkspaceEi"), r.synth, 0, max_insns=200_000_000)
    if r.failures or "Workspace/0.patch" not in r.sd.files:
        raise RuntimeError(f"the patch wasn't saved: {r.failures[:1]}")
    data = bytes(r.sd.files["Workspace/0.patch"])
    r = Rig(axf)
    r.set_instrument(0, WAVE)
    r.sd.files["Workspace/0.patch"] = bytearray(data)
    loaded = r.call(r.first("_ZN5Synth22loadPatchFromWorkspaceEi"), r.synth, 0, max_insns=200_000_000) & 0xFF
    got = (r.get_param(0, GLIDE_MODE), r.get_param(0, GLIDE_TIME))
    if loaded != 1 or abs(got[0] - LEGATO_MODE) > 1e-3 or abs(got[1] - GLIDE_S) > 1e-3:
        raise RuntimeError(f"the patch doesn't load back: loaded {loaded}, Glide Mode and Time {got}")
    return data


def project(source: Path, out: Path, name: str, pattern: bytes, on: bool, tempo: float, patch: bytes) -> Path:
    folder = out / name
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(source, folder)
    mt = (folder / "project.mt").read_bytes()
    (folder / "project.mt").write_bytes(mfx.project_file(mt, name, voices=(1, 1, 1), tempo=tempo, engine="WAVE"))
    for f in folder.glob("*.bin"):
        f.unlink()
    (folder / "mods.bin").write_bytes(mods_file(on))
    for slot in range(3):
        (folder / f"{slot}.patch").write_bytes(patch)
    (folder / "patterns").mkdir(exist_ok=True)
    for f in list((folder / "patterns").glob("pattern_*.mtp")) + [folder / "patterns" / "pattern_01.mtp"]:
        f.write_bytes(pattern)
    return folder


def main() -> int:
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    axf, source, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    patch = wave_patch(axf)
    print(f"WAVE patch: {len(patch)} B, Glide Mode Legato, Glide Time {GLIDE_S}, loads back")
    for name, pattern, on, tempo in (("LG1 Legato On", phrase_pattern(), True, 100.0),
                                     ("LG2 Legato Off", phrase_pattern(), False, 100.0),
                                     ("LG3 worst On", worst_pattern(), True, 200.0),
                                     ("LG4 worst Off", worst_pattern(), False, 200.0)):
        print(f"wrote {project(source, out, name, pattern, on, tempo, patch)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

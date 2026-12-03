# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The Visualizer device test's projects (docs/mt/VISUALIZER_PORT_PLAN.md, hardware checks).

    python tools/emu/make_visualizer_test_projects.py "<project>" "<out folder>"

From a project (read only), writes into "<out folder>" these projects. Each has 16 tracks, 120 BPM, and
every pattern 16 steps long (0x00-0x0F) unless said:

- "VZ1 Simple": pattern 01: track 1 plays the source's instrument 01 at 0x00, 0x04, 0x08, 0x0C, track 2
  its instrument 02 at 0x02, 0x06, 0x0A, 0x0E, both C4. No FX. Visualizer On.
- "VZ2 Other Name": VZ1 under another name, so another seed: another smoke.
- "VZ3 Busy": pattern 01 busy: tracks 1-3 play high notes (C6-G6) on every other step, with FX1 and
  FX2 Chance at 70-95 (so nearly every note still plays). Pattern 02 is VZ1's pattern. Visualizer On.
- "VZ4 Pads": VZ1's pattern, Visualizer On: for the pad and hide checks.
- "VZ5 8 voices On": the three synth parts hold 4, 2 and 2 voices (tracks 1-8, the source's own
  engines and patches), and tracks 9-16 play MIDI instruments M01-M08 on every step with FX1 and FX2
  Chance 100, so the smoke reads a step on 8 tracks every step: the Profiler's case. Visualizer On.
  "VZ6 8 voices Off" is the same with the Visualizer Off.
- "VZ7 Song": the song plays pattern 01 (VZ1's pattern) then pattern 02 (VZ3's busy one), then starts
  over. Visualizer On: for the song check.

Every other pattern file the source has is pattern 01's copy. mods.bin holds only the switches (the Visualizer as said, every other mod Off), and side files (*.bin) of
the source are removed, so no importer has anything to do.
"""
from __future__ import annotations

import shutil
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_masterfx_test_project as mfx  # noqa: E402
from make_masterfx_test_project import ce  # noqa: E402

VISUALIZER = 5                          # Mod::visualizer: its switch in record 0
MOD_COUNT = 17                          # Mod::kCount
MIDI1 = 48
FX_CHANCE = 4
VOLUME = 70                             # of 100, per step
LAST = 0x0F
MAX_TRACKS_16 = 3                       # maxTracksMode: 16 tracks
SONG = 16                               # strMtProjectRemote::song after the 14-byte header (padded to 4)
SONG_MAX = 255                          # playlist[255] (a 0 ends the song), then playlistPos


def mods_file(on: bool) -> bytes:
    switches = bytearray(MOD_COUNT)
    switches[VISUALIZER] = 1 if on else 0
    records = [(0, 1, bytes(switches))]
    payload = b"".join(struct.pack("<BBH", i, v, len(d)) + d for i, v, d in records)
    return mfx.MODS_MAGIC + struct.pack("<HHI", 1, len(payload), zlib.crc32(payload)) + payload


def step_at(track: int, step: int) -> int:
    return ce.PATTERN_HEADER + track * (1 + ce.STEPS * ce.STEP_V6) + 1 + step * ce.STEP_V6


def empty_pattern() -> bytearray:
    data = bytearray(mfx.pattern((0, 0, 0)))
    for track in range(ce.TRACKS):
        data[step_at(track, 0) - 1] = LAST
    return data


def put(data: bytearray, track: int, step: int, note: int, instrument: int, fx=(0, 0), fx2=(0, 0),
        volume: int = VOLUME) -> None:
    at = step_at(track, step)
    data[at:at + 6] = bytes((note, instrument, fx[0], fx[1], fx2[0], fx2[1]))
    data[at + mfx.STEP_VOLUME_AT] = volume


def simple_pattern() -> bytes:
    data = empty_pattern()
    for step in (0x00, 0x04, 0x08, 0x0C):
        put(data, 0, step, 60, 0)
    for step in (0x02, 0x06, 0x0A, 0x0E):
        put(data, 1, step, 60, 1)
    return bytes(data)


def busy_pattern() -> bytes:
    data = empty_pattern()
    notes = (84, 88, 91, 86, 89, 93, 84, 91)
    for track in range(3):
        for i, step in enumerate(range(track % 2, 16, 2)):
            put(data, track, step, notes[(i + track) % len(notes)], track,
                (FX_CHANCE, 95 - 5 * ((i + track) % 4)), (FX_CHANCE, 90 - 5 * (i % 5)))
    return bytes(data)


def voices_pattern() -> bytes:
    """mfx's 8 held synth voices on tracks 1-8, and every step busy on the MIDI tracks 9-16."""
    data = bytearray(mfx.pattern((4, 2, 2)))
    for track in range(ce.TRACKS):
        data[step_at(track, 0) - 1] = LAST
    for track in range(8, 16):
        for step in range(LAST + 1):
            put(data, track, step, 48 + (track * 5 + step * 7) % 36, MIDI1 + track - 8,
                (FX_CHANCE, 100), (FX_CHANCE, 100))
    return bytes(data)


def project(source: Path, out: Path, name: str, patterns: dict[int, bytes], on: bool, voices=(1, 1, 1),
            song: tuple[int, ...] = (1,)) -> Path:
    folder = out / name
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(source, folder)
    mt = bytearray(mfx.project_file((folder / "project.mt").read_bytes(), name, voices=voices, tempo=120.0))
    mt[ce.PROJECT_MAX_TRACKS] = MAX_TRACKS_16
    mt[SONG:SONG + SONG_MAX + 1] = bytes(song).ljust(SONG_MAX, b"\0") + b"\0"
    (folder / "project.mt").write_bytes(bytes(mt))
    for f in folder.glob("*.bin"):
        f.unlink()
    (folder / "mods.bin").write_bytes(mods_file(on))
    pats = folder / "patterns"
    pats.mkdir(exist_ok=True)
    # every pattern the source has gets pattern 01's data (so CE's patternsMetadata still matches the
    # files), then the numbered ones their own
    for f in pats.glob("pattern_*.mtp"):
        f.write_bytes(patterns[1])
    for number, data in patterns.items():
        (pats / f"pattern_{number:02d}.mtp").write_bytes(data)
    return folder


def make(source: Path, out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    simple, busy, held = simple_pattern(), busy_pattern(), voices_pattern()
    return [project(source, out, "VZ1 Simple", {1: simple}, True),
            project(source, out, "VZ2 Other Name", {1: simple}, True),
            project(source, out, "VZ3 Busy", {1: busy, 2: simple}, True),
            project(source, out, "VZ4 Pads", {1: simple}, True),
            project(source, out, "VZ5 8 voices On", {1: held}, True, voices=(4, 2, 2)),
            project(source, out, "VZ6 8 voices Off", {1: held}, False, voices=(4, 2, 2)),
            project(source, out, "VZ7 Song", {1: simple, 2: busy}, True, song=(1, 2))]


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    for folder in make(Path(sys.argv[1]), Path(sys.argv[2])):
        print(f"wrote {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The late-note fixes' device test project (tools/emu/test_gate_delay.py tests the same in the emulator).

    python tools/emu/make_late_note_test_projects.py "<project>" "<out folder>"

From a project (read only), writes "<out folder>"/Projects/"LN1 late notes": 60 BPM, every mod Off, the synth
parts on ACD's Init patch with one voice each, instrument 1 a steady 330 Hz tone of 12 s. It opens on
pattern 0x01 with instrument 1 as the one pads play.

- Pattern 0x01, 16 rows: eight notes with Gate Length 50, every second one delayed by m 50: four on Synth 1
  (track 1), then four on instrument 1 (track 2). All eight last as long. Before, the delayed ones rang on.
- Pattern 0x02, 16 rows, track 1, Synth 1: C4 E4 G4 C5 on rows 0x00-0x03, all at m 100, and an OFF. Then a low
  C3 at m 100 on row 0x08 and a G4 on time on row 0x09, and an OFF. Four rising notes, then the G4 alone.
  Before: C5 alone, then the low C3.
- Pattern 0x03, 32 rows, track 1, Synth 1: C6 on time on row 0x00, C4 at m 90 on rows 0x01-0x0F, G4 on time on
  rows 0x10-0x1F, all with Gate Length 50. For Stop, then Play, during the C4s (the C6 comes first) and for a
  mute during the C4s that ends during the G4s (they're heard at once).
- Pattern 0x04, 32 rows, track 1, instrument 1: a C4 with Gate Length 10 on row 0x00, the rest empty: for a
  pad recorded after a gated note, which holds as long as the pad (ACD's Init patch fades in 1.3 s by itself).
"""
from __future__ import annotations

import math
import shutil
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_masterfx_test_project as mfx  # noqa: E402
import make_slicethru_test_projects as sl  # noqa: E402
from make_masterfx_test_project import ce  # noqa: E402

NAME = "LN1 late notes"
TEMPO = 60.0
MOD_COUNT = 20                          # Mod::kCount
SAMPLE1, SYNTH1 = 0, 64
FX_GATE = 20
VOLUME = 70                             # of 100, per step
SAMPLE_FILE = "1 LN tone.pti"
PLAY_MODE_SINGLE_SHOT = 0
AMP_RELEASE = 76 + 16                  # strInstrument::envelope[envAmp].release, ms
RELEASE_MS = 10                         # CE's default, 1000, would hide where a gate ends
TONE_HZ, TONE_FRAMES = 330.0, 12 * sl.RATE
VALUES = 0x110                          # strMtValues
LAST_INSTRUMENT, ACTUAL_PATTERN = VALUES + 1, VALUES + 4    # what pads play; the pattern the project opens on
PATTERN_BITMASK = VALUES + 521           # allPatternsBitmask: tracks 1-8 with content, per pattern (Song Loop's maker)


def pattern(rows: int, *steps) -> bytes:
    """steps: (track, row, note, instrument, gate or None, m or -1)"""
    data = bytearray(mfx.pattern((0, 0, 0)))
    for track in range(ce.TRACKS):
        data[sl.step_at(track, 0) - 1] = rows - 1
    for track, row, note, instrument, gate, m in steps:
        at = sl.step_at(track, row)
        if note == mfx.NOTE_OFF_DEFAULT:
            data[at] = note
            continue
        fx = (FX_GATE, gate) if gate is not None else (0, 0)
        data[at:at + 8] = bytes((note, instrument, *fx, 0, 0, VOLUME, m & 0xFF))
    return bytes(data)


def patterns() -> list:
    s, off = SYNTH1, mfx.NOTE_OFF_DEFAULT
    gates = [(i // 4, 2 * i, 60, s if i < 4 else SAMPLE1, 50, 50 if i % 2 else -1) for i in range(8)]
    late = [(0, i, n, s, None, 100) for i, n in enumerate((60, 64, 67, 72))]
    late += [(0, 6, off, 0, None, -1), (0, 8, 48, s, None, 100), (0, 9, 67, s, None, -1), (0, 12, off, 0, None, -1)]
    waits = [(0, 0, 84, s, 50, -1)] + [(0, i, 60, s, 50, 90) for i in range(1, 16)]
    waits += [(0, i, 67, s, 50, -1) for i in range(16, 32)]
    return [pattern(16, *gates), pattern(16, *late), pattern(32, *waits), pattern(32, (0, 0, 60, SAMPLE1, 10, -1))]


def tone(template: bytes) -> bytes:
    """Instrument 1: a steady tone, played once, from the start to the end of the file"""
    head = bytearray(sl.pti(template, "LN tone", TONE_FRAMES, False)[:sl.PTI_DATA])
    head[sl.PTI_HEADER + sl.PLAY_MODE] = PLAY_MODE_SINGLE_SHOT
    head[sl.PTI_HEADER + sl.PLAY_THRU] = 0
    struct.pack_into("<HBB", head, sl.PTI_HEADER + AMP_RELEASE, RELEASE_MS, 0, 1)      # release, ADSR, on
    wave = [int(9000 * math.sin(2 * math.pi * TONE_HZ * i / sl.RATE)) for i in range(TONE_FRAMES)]
    return bytes(head) + struct.pack(f"<{TONE_FRAMES}h", *wave)


def mods_file() -> bytes:
    payload = struct.pack("<BBH", 0, 1, MOD_COUNT) + bytes(MOD_COUNT)
    return mfx.MODS_MAGIC + struct.pack("<HHI", 1, len(payload), zlib.crc32(payload)) + payload


def make(source: Path, out: Path, name: str = NAME, only: int = 0) -> Path:
    """only: this pattern (1-4) as pattern 1, for the emulator"""
    folder = out / "Projects" / name
    if folder.exists():
        shutil.rmtree(folder)
    shutil.copytree(source, folder)
    for f in list(folder.glob("*.bin")) + list(folder.glob("*.patch")):
        f.unlink()
    data = patterns()
    if only:
        data = [data[only - 1]]
    mt = bytearray(mfx.project_file((folder / "project.mt").read_bytes(), name, voices=(1, 1, 1), tempo=TEMPO,
                                    engine="ACD"))
    mt[LAST_INSTRUMENT], mt[ACTUAL_PATTERN] = SAMPLE1, 1
    masks = [0b11] + [0b01] * (len(data) - 1)
    mt[PATTERN_BITMASK:PATTERN_BITMASK + 255] = bytes(masks).ljust(255, b"\0")
    (folder / "project.mt").write_bytes(bytes(mt))
    (folder / "mods.bin").write_bytes(mods_file())
    instruments = folder / "instruments"
    template = next(f for f in sorted(instruments.glob("*.pti"))
                    if f.read_bytes()[sl.PTI_HEADER + sl.PLAY_MODE] == sl.PLAY_MODE_BEAT_SLICE).read_bytes()
    next(instruments.glob("1 *.pti")).unlink()
    (instruments / SAMPLE_FILE).write_bytes(tone(template))
    for f in (folder / "patterns").glob("pattern_*.mtp"):
        f.write_bytes(pattern(16))
    for number, one in enumerate(data, 1):
        (folder / "patterns" / f"pattern_{number:02d}.mtp").write_bytes(one)
    return folder


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    print(f"wrote {make(Path(sys.argv[1]), Path(sys.argv[2]))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

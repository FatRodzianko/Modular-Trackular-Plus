# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""TR T0T's pads as CE's: what a pad sets on each column, the pads lit, and the sound a pad plays while held.

CE's rules (fPatternEdit.cpp, interfacePopups.cpp, mtSequencer_patternEdit.cpp), on a default project's pads
(C3 bottom left, C5 the second row's first pad, C6 top left):

- Sound, on a note sound (a sample, a synth, PERC, MIDI): the pad's note, as the pattern's note column
  (getNoteFromPad), and the pads with that note lit (countPadsWithNote). On MIDI the note is the pattern's,
  so with Config's Middle C moved the drum machine gets the sound TR T0T keeps, and the label still shows the
  pattern's note. Shift + jog moves an octave, as the note column.
- Sound on a Beat Slice sample: pad n is slice n + 1, as CE's Beat Slice notes; all its slices lit, the slice
  brighter (the front layer). On a Slice sample: pad n is slice n + 1, as the Slice FX's value; its pad lit.
- Instrument: pad 0 the first of CE's Instrument popup (S1 on the Tracker+), the pick lit.
- Velocity: as CE's Volume column: the first pad none, the last 100; its pad lit.
- On Instrument and Sound, a pad plays the row's sound while it's held and ends it when let go, as CE's pads.
- A pad let go while the name keyboard or a question is up is dark when the page comes back: the keyboard gets its
  release (functPads), so modular-1.5 left it lit.

    python tools/emu/test_trtot_pads.py <axf> <source project> [perc|samples|light]

"perc" runs TT1 PERC (PERC, MIDI, the Steps page), "samples" TT2 Samples (one-shot, Beat Slice and Slice
samples), "light" the Library page's Save and Delete on TT1 PERC; none of them runs all. The source project is only
read.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_trtot_test_projects as projects  # noqa: E402
import test_trtot  # noqa: E402
from test_arpfill_screen import labels  # noqa: E402
from test_trtot import INSTRUMENT_SIZE, MIDDLE_C, PLAY_MODE, PLAY_MODE_SLICE, SLICE_MODE, SLICE_NUMBER, Run, check  # noqa: E402
from test_trtot_listen import LONG, Heard  # noqa: E402
from test_trtot_screen import (BUTTON, DELETE, FX1, KIT, LEFT, LIBRARY, NOTE, RIGHT, ROW_SIZE, S_ROWS, SHIFT,  # noqa: E402
                               STEPS)

KIT_INSTR, KIT_SOUND = 2, 3                 # the Kit page's columns
STEPS_LENGTH, STEPS_VELOCITY, STEPS_FX1 = 1, 2, 3
SYNTH1 = 65                                 # S1: CE's instrument 64, + 1
M10 = 58                                    # MIDI instrument 10: CE's 57, + 1
SLICED = 11                                 # TT2's Beat Slice sample, instrument 12


class Layers:
    """The pads' two layers as CE's padsBacklight keeps them: back, and front (a held pad, a Beat Slice's slice)"""

    def __init__(self, run: Run):
        self.back: set[int] = set()
        self.front: set[int] = set()
        for n, sy in run.r.syms.items():
            if not sy.is_func:
                continue
            if n.startswith("_ZN16cMtPadsBacklight12setBackLayer"):
                run.r.watch(sy.addr, lambda mm: self.set(self.back, mm))
            elif n.startswith("_ZN16cMtPadsBacklight13setFrontLayer"):
                run.r.watch(sy.addr, lambda mm: self.set(self.front, mm))
            elif n.startswith("_ZN16cMtPadsBacklight15clearGlobalPads"):
                run.r.watch(sy.addr, self.clear)

    @staticmethod
    def set(layer: set[int], mm) -> None:
        pad = mm.arg(3) & 0xFF
        if mm.arg(1) & 0xFF:
            layer.add(pad)
        else:
            layer.discard(pad)

    def clear(self, mm) -> None:
        if mm.arg(1) & 0xFF:
            self.front.clear()
        if mm.arg(2) & 0xFF:
            self.back.clear()


def row_byte(run: Run, r: int, field: int) -> int:
    """Row r's field (trtot.h's Row): 1 instrument, 2 sound, 6 accent sound"""
    return run.m.r8(run.settings() + S_ROWS + r * ROW_SIZE + field)


def value(run: Run, title: str) -> str:
    texts = labels(run.r.shoot())
    return texts[texts.index(title) + 1] if title in texts and texts.index(title) + 1 < len(texts) else ""


def push(run: Run, pad: int) -> None:
    run.m.call(run.m.addr("_Z9onPadPushh"), pad, max_insns=300_000_000)
    run.u.loops(2)


def release(run: Run, pad: int) -> None:
    run.m.call(run.m.addr("_Z12onPadReleaseh"), pad, max_insns=300_000_000)
    run.u.loops(3)


def shift_jog(run: Run, delta: int) -> None:
    run.r.press(SHIFT)
    run.u.loops(1)
    run.u.jog(delta)
    run.r.release(SHIFT)
    run.u.loops(2)


def pads_of(notes: list[int], note: int) -> set[int]:
    return {p for p, n in enumerate(notes) if n == note}


def test_perc(axf: Path, folder: Path) -> None:
    print(f"-- {folder.name} --", flush=True)
    run = Run(axf, folder)
    u, h, lit = run.u, Heard(run), Layers(run)
    check(run.booted and run.open(), "TR T0T opens on TT1 PERC")
    notes = u.note_pads()
    check(notes[12] == 60 and notes[0] == 72 and notes[36] == 36,
          "a default project's pads: C5 the second row's first, C6 top left, C3 bottom left", str(notes))
    u.to_page(KIT)
    u.select(KIT_INSTR)

    # Instrument: as CE's Instrument popup, pad 0 is S1, pad 3 sample 01
    u.pad(0)
    check(row_byte(run, 0, 1) == SYNTH1 and value(run, "Instrument") == "S1" and lit.back == {0},
          "Instrument, pad 0: S1, its pad lit", f"{row_byte(run, 0, 1)}, {value(run, 'Instrument')}, {lit.back}")
    u.pad(3)
    check(row_byte(run, 0, 1) == 1 and value(run, "Instrument") == "01" and lit.back == {3},
          "pad 3: sample 01, its pad lit", f"{row_byte(run, 0, 1)}, {value(run, 'Instrument')}, {lit.back}")
    u.pad(0)

    # Sound on PERC: the pad's note
    u.select(KIT_SOUND)
    check(value(run, "Sound") == "Kick C5" and lit.back == pads_of(notes, 60) == {12},
          "Sound: Kick C5, and C5's pad lit", f"{value(run, 'Sound')}, {lit.back}")
    for pad, text in ((14, "Snare D5"), (0, "Tom C6"), (12, "Kick C5")):
        u.pad(pad)
        check(row_byte(run, 0, 2) == notes[pad] and value(run, "Sound") == text and lit.back == pads_of(notes, notes[pad]),
              f"pad {pad}: {text}, its pad lit", f"{row_byte(run, 0, 2)}, {value(run, 'Sound')}, {lit.back}")

    # held: the sound plays until the pad is let go, the pad lit brighter meanwhile
    on, _, offs = h.after(lambda: push(run, 14), LONG)
    check(on == [62] and 62 not in offs and 14 in lit.front, "pad 14 held: D5 plays, no note-off, the pad bright",
          f"{on}, {offs}, front {lit.front}")
    _, _, offs = h.after(lambda: release(run, 14), 20)
    check(offs == [62] and 14 not in lit.front, "let go: its note-off", f"{offs}, front {lit.front}")

    # the jog: Shift an octave, as CE's note column
    shift_jog(run, 1)
    check(row_byte(run, 0, 2) == 74 and value(run, "Sound") == "D6", "Shift + jog: an octave up, D6",
          f"{row_byte(run, 0, 2)}, {value(run, 'Sound')}")
    shift_jog(run, -1)
    u.jog(1)
    check(row_byte(run, 0, 2) == 63, "the jog alone: a semitone, D#5", str(row_byte(run, 0, 2)))

    # the accent sound takes the pads the same way
    u.press(NOTE)
    u.pad(15)
    check(row_byte(run, 0, 6) == notes[15] and value(run, "Acc. Sound") == "Snare D#5" and lit.back == {15},
          "Note, then pad 15: the accent sound Snare D#5", f"{row_byte(run, 0, 6)}, {value(run, 'Acc. Sound')}, {lit.back}")
    u.press(NOTE)

    # MIDI: the note as the pattern shows it, General MIDI's name in the list
    u.select(KIT_INSTR)
    u.jog(60)                                   # S1 (the list's row 1) to M10 (row 61: --, S1-S3, 01-48, M01-M10)
    u.select(KIT_SOUND)
    check(row_byte(run, 0, 1) == M10 and value(run, "Sound") == "C3" and lit.back == pads_of(notes, 36),
          "M10: KD's sound C3 (General MIDI's kick), its pad lit", f"{row_byte(run, 0, 1)}, {value(run, 'Sound')}, {lit.back}")
    u.pad(42)
    check(row_byte(run, 0, 2) == 42 and value(run, "Sound") == "F#3" and lit.back == {42},
          "pad 42: F#3", f"{row_byte(run, 0, 2)}, {value(run, 'Sound')}, {lit.back}")
    u.hold(BUTTON[KIT_SOUND])
    f = run.r.shoot()
    check("F#3 Closed hat" in f.strings() and lit.back == {42}, "Sound held: F#3 Closed hat in the list, its pad lit",
          f"{[t for t in f.strings() if 'hat' in t]}, {lit.back}")
    u.let_go(BUTTON[KIT_SOUND])
    run.m.write(run.m.addr("mtConfig") + MIDDLE_C, bytes([3]))  # Middle C a step up: CE sends a note 12 down
    u.pad(42)
    check(row_byte(run, 0, 2) == 30 and value(run, "Sound") == "F#3" and lit.back == {42},
          "Middle C moved, pad 42: the pattern's F#3, the drum machine's 30 kept", f"{row_byte(run, 0, 2)}, "
          f"{value(run, 'Sound')}, {lit.back}")
    run.m.write(run.m.addr("mtConfig") + MIDDLE_C, bytes([2]))

    # Left and Right in a held list: 12 rows, as CE's Instrument and Fx popups
    u.select(KIT_INSTR)
    u.pad(0)
    u.hold(BUTTON[KIT_INSTR])
    seen = [row_byte(run, 0, 1)]
    for key in (RIGHT, RIGHT, LEFT, LEFT, LEFT):
        u.press(key)
        seen.append(row_byte(run, 0, 1))
    u.let_go(BUTTON[KIT_INSTR])
    check(seen == [SYNTH1, 10, 22, 10, SYNTH1, 0], "Instrument held: Right and Left go 12 rows, to the list's ends", str(seen))
    u.pad(0)

    # Length, as CE's Length: 4 steps a pad, up to the longest row
    u.to_page(STEPS)
    u.select(STEPS_LENGTH)
    check(row_byte(run, 0, 4) == 16 and lit.back == {3}, "Length: 16 steps, the 4th pad lit", f"{row_byte(run, 0, 4)}, {lit.back}")
    seen = []
    for pad in (0, 2, 7, 15, 31, 0, 32, 47, 3):
        u.pad(pad)
        seen.append((row_byte(run, 0, 4), sorted(lit.back)))
    check(seen == [(4, [0]), (12, [2]), (32, [7]), (64, [15]), (128, [31]), (4, [0]), (4, [0]), (4, [0]), (16, [3])],
          "Length's pads: 4 steps a pad, 128 on the 32nd, nothing past it", str(seen))

    # Velocity, as CE's Volume column
    u.select(STEPS_VELOCITY)
    seen = []
    for pad in (0, 10, 46, 47):
        u.pad(pad)
        seen.append((value(run, "Velocity"), sorted(lit.back)))
    check(seen == [("--", []), ("21", [10]), ("98", [46]), ("100", [47])],
          "Velocity's pads: none, 21, 98, 100, each lit", str(seen))

    # an FX: its list's pick lit while held, then its value
    u.select(STEPS_FX1)
    u.hold(FX1)
    u.jog(3)
    held = set(lit.back)
    u.let_go(FX1)
    check(len(held) == 1, "Fx 1's list held: the FX's pad lit", str(held))
    u.pad(2)
    check(lit.back == {2}, "pad 2 on Fx 1: its value, its pad lit", f"{value(run, 'Fx 1')}, {lit.back}")


def test_samples(axf: Path, folder: Path) -> None:
    print(f"-- {folder.name} --", flush=True)
    run = Run(axf, folder)
    u, h, lit = run.u, Heard(run), Layers(run)
    mt = run.m.addr("mtProject")
    run.m.write(mt + SLICE_MODE * INSTRUMENT_SIZE + PLAY_MODE, bytes([PLAY_MODE_SLICE]))
    check(run.booted and run.open(), "TR T0T opens on TT2 Samples")
    notes = u.note_pads()
    slices = run.m.r8(mt + SLICED * INSTRUMENT_SIZE + SLICE_NUMBER)
    u.to_page(KIT)
    u.select(KIT_INSTR)
    u.pad(3)
    u.select(KIT_SOUND)
    check(row_byte(run, 0, 1) == 1 and value(run, "Sound") == "C5" and lit.back == {12},
          "sample 01: Sound C5, its pad lit", f"{row_byte(run, 0, 1)}, {value(run, 'Sound')}, {lit.back}")
    for pad, text in ((0, "C6"), (47, "B3")):
        u.pad(pad)
        check(row_byte(run, 0, 2) == notes[pad] and value(run, "Sound") == text and lit.back == {pad},
              f"pad {pad}: {text}", f"{row_byte(run, 0, 2)}, {value(run, 'Sound')}, {lit.back}")

    # Beat Slice: pad n slice n + 1, the slices lit, the slice brighter
    u.select(KIT_INSTR)
    u.pad(3 + SLICED)
    u.select(KIT_SOUND)
    check(row_byte(run, 0, 1) == SLICED + 1 and value(run, "Sound") == "Slice 1" and lit.back == set(range(slices))
          and lit.front == {0}, f"instrument 12, Beat Slice: Slice 1, its {slices} slices lit, slice 1 brighter",
          f"{row_byte(run, 0, 1)}, {value(run, 'Sound')}, back {lit.back}, front {lit.front}")
    _, played, _ = h.after(lambda: push(run, 2), 20)
    check([n[1:] for n in played] == [(SLICED, 26)], "pad 3 held: slice 3 plays (CE's note 24 + 2)", str(played))
    check(value(run, "Sound") == "Slice 3" and lit.front == {2}, "Slice 3, its pad brighter",
          f"{value(run, 'Sound')}, front {lit.front}")
    release(run, 2)
    check(lit.front == {2}, "let go: the slice's pad stays brighter", str(lit.front))

    # Slice: pad n slice n + 1, as the Slice FX
    u.select(KIT_INSTR)
    u.pad(3 + SLICE_MODE)
    u.select(KIT_SOUND)
    u.pad(1)
    check(row_byte(run, 0, 1) == SLICE_MODE + 1 and value(run, "Sound") == "Slice 2" and lit.back == {1}
          and not lit.front, "instrument 13, Slice: pad 2 is Slice 2, its pad lit",
          f"{row_byte(run, 0, 1)}, {value(run, 'Sound')}, back {lit.back}, front {lit.front}")


def test_light(axf: Path, folder: Path) -> None:
    """A pad held into the Library page's name keyboard or a question, and let go there"""
    print(f"-- {folder.name}: a pad's light over a dialog --", flush=True)
    run = Run(axf, folder)
    u, h, lit = run.u, Heard(run), Layers(run)
    pad = 20                                    # past the page's lists: it sets nothing
    dialog = lambda: u.var("dialog")            # noqa: E731  0 none, 1 the keyboard, 2 overwrite, 3 delete
    dark = lambda: pad not in lit.front | lit.back and u.var("dialog") == 0  # noqa: E731
    check(run.booted and run.open(), "TR T0T opens on TT1 PERC")
    u.to_page(LIBRARY)
    for kind, name in ((0, "Kits"), (1, "Beats")):
        u.select(0)
        u.jog(1 if kind else -1)
        push(run, pad)
        check(pad in lit.front, f"{name}: a pad held is lit")
        u.press(BUTTON[3])
        up = dialog()
        release(run, pad)
        u.press(BUTTON[6])
        u.loops(4)
        check(up == 1 and dark(), "  let go over the name keyboard, then Cancel: dark", f"dialog {up}, {lit.front}, {lit.back}")
        push(run, pad)
        held = pad in lit.front
        release(run, pad)
        check(held and dark(), "  pressed again it lights, and goes dark when let go", str(lit.front))

        push(run, pad)
        u.press(BUTTON[3])
        release(run, pad)
        u.type_name("tt light")
        u.press(BUTTON[7])
        u.loops(40)
        check(dark() and any("tt light" in f for f in u.library()), "  let go over the keyboard, then Save: dark",
              f"{lit.front}, {u.library()}")

        push(run, pad)                          # the same name again: the overwrite question, No, Cancel; then Yes
        u.press(BUTTON[3])
        release(run, pad)
        u.type_name("tt light")
        u.press(BUTTON[7])
        u.loops(10)
        asked = dialog()
        u.press(BUTTON[6])
        u.loops(4)
        back = dialog()
        u.press(BUTTON[6])
        u.loops(4)
        check((asked, back) == (2, 1) and dark(), "  the overwrite question, No, then Cancel: dark", f"{asked}, {back}, {lit.front}")
        u.press(BUTTON[3])
        u.type_name("tt light")
        push(run, pad)                          # on the keyboard itself: a letter, not TR T0T's
        release(run, pad)
        u.type_name("tt light")
        u.press(BUTTON[7])
        u.loops(10)
        asked = dialog()
        push(run, pad)
        u.press(BUTTON[7])
        u.loops(40)
        still = pad in lit.front
        release(run, pad)
        check(asked == 2 and still and dark(), "  held on the question, Yes, then let go: lit until then", f"{asked}, {still}, {lit.front}")

        u.select(1)
        push(run, pad)
        u.press(DELETE)
        asked = dialog()
        release(run, pad)
        u.press(BUTTON[6])
        u.loops(4)
        check(asked == 3 and dark(), "  let go over Delete's question, then Cancel: dark", f"{asked}, {lit.front}")

    # still down when the page comes back: dark, as Arp Fill's, and the release changes nothing
    push(run, pad)
    u.press(BUTTON[3])
    u.press(BUTTON[6])
    u.loops(4)
    check(dark(), "still held after Cancel: dark until it's pressed again", str(lit.front))
    release(run, pad)
    check(dark(), "  and let go: dark", str(lit.front))

    # a pad's sound from the Kit page, held on to the Library's Save: one note-off, and the pad dark
    u.to_page(KIT)
    u.select(KIT_INSTR)
    u.pad(0)
    u.select(KIT_SOUND)
    u.loops(LONG)

    def carry() -> None:
        push(run, 14)
        u.to_page(LIBRARY)
        u.press(BUTTON[3])
        release(run, 14)
        u.press(BUTTON[6])
    on, _, offs = h.after(carry, LONG)
    check(on == [62] and offs == [62] and 14 not in lit.front, "a sound held from the Kit page to Save ends once, its pad dark",
          f"{on}, {offs}, {lit.front}")


def main() -> int:
    if len(sys.argv) not in (3, 4) or (len(sys.argv) == 4 and sys.argv[3] not in ("perc", "samples", "light")):
        print(__doc__)
        return 2
    axf, source = Path(sys.argv[1]), Path(sys.argv[2])
    which = sys.argv[3] if len(sys.argv) == 4 else ""
    with tempfile.TemporaryDirectory() as tmp:
        made = {f.name: f for f in projects.make_all(source, Path(tmp))}
        if which in ("", "perc"):
            test_perc(axf, made["TT1 PERC"])
        if which in ("", "samples"):
            test_samples(axf, made["TT2 Samples"])
        if which in ("", "light"):
            test_light(axf, made["TT1 PERC"])
    print(f"{test_trtot.failures} failures")
    return 1 if test_trtot.failures else 0


if __name__ == "__main__":
    sys.exit(main())

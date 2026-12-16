# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Arp Fill's pages as the unit draws them (screen_rig.py): the device test's project opened in the boot
rig, the Pattern screen left and come back to, Arp Fill opened with the buttons a user presses, and every
page drawn from the frame CE's display code sends. Each page is saved as a picture to compare with the
mockups (docs/mods/img/arpfill-*.svg), and checked for what the user page's steps say is there.

Arp Fill 1.0 failed on the unit in two ways no other rig could show (docs/mt/PAST_FAILURES.md): the
labels' second lines (the values) weren't drawn, as cLabel draws one only with a value of 1 or more,
and Arp Fill's own control (page dots, chord boxes, step boxes) was gone after the Pattern screen had
been left once, as CE deletes its controls then and Arp Fill kept the old handle.

    python tools/emu/test_arpfill_screen.py <axf> <source project> [<out folder>]

The source project is read only (make_arpfill_test_projects.py copies it). Pictures go to
<out folder>/<axf name>/, build/test_out/arpfill_screens by default.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_arpfill_test_projects as projects  # noqa: E402
from screen_rig import ScreenRig  # noqa: E402

REC, SHIFT, PATTERN, SONG = 28, 29, 22, 17       # interfaceButtonRec, Shift, Pattern, Song
DELETE = 27                                      # interfaceButtonDelete
LIB = "Mods/Arp Fill"                            # the Library's folder on the card
LONG_NAME = "arp-fill-save-very long WWWW.+@x"   # 32 characters; 15 ran over their column on the unit (diag11)
OTHER_NAME = "zz a name that is not selected.."  # 32 too
LIST_CHARACTERS = 20                             # what the Library's lists show of a name that isn't selected
                                                 # (showPage's lineTextLenMax); CE's list scrolls the selected one
VALUE_WIDTH = 94                                 # a value's most pixels under its column (kColumnWidth - 6)
BUTTON = list(range(8))                          # interfaceButton0-7, under the screen
LABELS = (0, 420, 800, 480)                      # the bottom row of labels
DOTS = (500, 455, 600, 471)                      # Arp Fill's page dots, under More (kColumnWidth * 5 ...)
LISTS = (0, 60, 800, 420)                        # the page between the title and the labels
CHORD_ROW = (0, 60, 800, 192)                    # the chord boxes above the lists (kListY, kRowH)
SCREEN = (0, 0, 800, 480)
BORDER_BLUE = 0x2F9BFF                            # the Pattern page's border (kBorderBlue)
BORDER_EDGES = ((0, 29, 800, 32), (0, 477, 800, 480), (0, 32, 3, 477), (797, 32, 800, 477))  # under the title bar
BORDER_PIXELS = sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in BORDER_EDGES)
TIE_GRAY = 0x575757                               # a tie's bar (kGrey57); rests' dots and numbers too
TIE_BOX = (57, 66, 100, 206)                      # step 2's box (cellX(1), cellY(1), kCellW - 6, kCellH)
TIE_GAP = (51, 66, 57, 206)                       # the gap between steps 1 and 2
TIE_PIXELS = 35 * 10                              # kCellW - 14 by 10

failures = 0


def check(cond: bool, name: str, detail: str = "") -> None:
    global failures
    print(("PASS " if cond else "FAIL ") + name + (f" ({detail})" if detail else ""))
    if not cond:
        failures += 1


class Ui:
    def __init__(self, axf: Path, project: Path):
        self.r = r = ScreenRig(str(axf))
        r.card_from(project, project.name, workspace=False)
        self.m = m = r.m

        class BySuffix(dict):
            """the listing's filter: its lambda's one capture, the suffix, is the function object's first word"""
            def get(self, folder, default=None):
                if folder.startswith(LIB):
                    suffix = m.cstr(m.r32(m.arg(3))).lower()
                    return lambda name: name.lower().endswith(suffix) and len(name) > len(suffix)
                return dict.get(self, folder, default)
        r.sd.list_filters = BySuffix(r.sd.list_filters)

    def loops(self, n: int = 4) -> None:
        for _ in range(n):
            self.r.loop()
            self.r.interrupt()

    def press(self, button: int, shift: bool = False) -> None:
        if shift:
            self.r.press(SHIFT)
            self.loops(1)
        self.r.press(button)
        self.loops(2)
        self.r.release(button)
        if shift:
            self.r.release(SHIFT)
        self.loops(3)

    def jog(self, value: int) -> None:
        self.m.call(self.m.addr("_Z11onPotChangehs"), 0, value & 0xFFFF, max_insns=300_000_000)
        self.loops(3)

    def start(self, name: str) -> bool:
        r = self.r
        r.boot()
        updates = [0]
        r.watch(self.m.addr("_ZN14cPatternEditor6updateEv"), lambda mm: updates.__setitem__(0, updates[0] + 1))
        for _ in range(3000):
            self.loops(1)
            if updates[0] > 5:
                break
        r.open_project(name)
        before, quiet = len(r.sd.calls), 0
        for _ in range(20000):
            self.loops(1)
            quiet = quiet + 1 if len(r.sd.calls) == before else 0
            before = len(r.sd.calls)
            if quiet > 200:
                break
        self.loops(20)
        return updates[0] > 5


def labels(frame) -> list[str]:
    return [t for x, y, _, t, _ in frame.texts if LABELS[1] <= y < LABELS[3]]


def right_title(frame) -> list[str]:
    """The title bar's right label: the texts in its right half"""
    return [t for x, y, _, t, _ in frame.texts if y < 28 and x >= 500]


def run(axf: Path, source: Path, out: Path) -> None:
    print(f"-- {axf.name} --")
    with tempfile.TemporaryDirectory() as tmp:
        folder = projects.make(source, Path(tmp), "AF1 Arp", 0x40,
                               [(0, 1, projects.switches(projects.MOD_ARPFILL))])
        u = Ui(axf, folder)
        if "_ZN4mods7arpfill4openEv" not in u.r.syms:
            print(f"skip {axf.name}: no Arp Fill")
            return
        check(u.start("AF1 Arp"), "the project opens on the Pattern screen")
    shots = out / axf.stem

    def shot(name: str):
        f = u.r.shoot()
        f.save(shots / f"{name}.png")
        return f

    # Leave the Pattern screen and come back, as a user does before Arp Fill: CE deletes the screen's
    # controls on the way out and makes them again on the way in
    u.press(SONG)
    u.press(PATTERN)
    u.press(REC)
    u.press(BUTTON[7])
    u.press(BUTTON[7])
    page3 = shot("0_pattern_page3")
    check("Arp Fill" in labels(page3), "the Pattern screen's page 3 has Arp Fill", str(labels(page3)))
    at = next((i for i in range(8) if any(abs(x - (100 * i + 50)) < 50 for x, y, _, t, _ in page3.texts
                                          if t == "Arp Fill" and y >= LABELS[1])), 2)
    u.press(BUTTON[at])

    notes = shot("1_notes")
    texts = labels(notes)
    check(any("Arp Fill: Notes" in t for t in notes.strings()), "the title reads Arp Fill: Notes", str(notes.strings()[:12]))
    check(notes.count_color(BORDER_BLUE, SCREEN) == 0 and "Arp Fill" not in right_title(notes),
          "no border and CE's own right label on the Notes page", str(right_title(notes)))
    for title, value in (("Root", "C4"), ("Scale", "Chromatic"), ("Chords", None), ("Octaves", "1"), ("Order", "Up")):
        check(title in texts and (value is None or value in texts),
              f"the label {title} shows its value under it ({value})", str(texts))
    check(notes.count_color(0x777777, DOTS) > 0 and notes.count_color(0x222222, DOTS) > 0,
          "the page dots under More are drawn (Arp Fill's own control)")

    u.press(BUTTON[5])
    timing = shot("2_timing")
    check(any("Arp Fill: Timing" in t for t in timing.strings()), "More: Arp Fill: Timing")
    check("1/16" in labels(timing) and "50%" in labels(timing), "Time 1/16 and Gate 50% under their labels",
          str(labels(timing)))

    u.press(BUTTON[5])
    chords = shot("3_chords")
    check(any("Arp Fill: Chords" in t for t in chords.strings()), "More: Arp Fill: Chords")
    boxes = chords.count_color(0x0A0A0A, CHORD_ROW)   # CE's lists have this grey too: only above them
    check(boxes > 5000, "the chord boxes are drawn (Arp Fill's own control)", f"{boxes} pixels")

    u.press(BUTTON[5])
    arp = shot("4_chord_arp")
    check(any("Arp Fill: Chord Arp" in t for t in arp.strings()), "More: Arp Fill: Chord Arp")
    check(arp.count_color(0x0A0A0A, CHORD_ROW) > 5000, "the chord boxes are drawn on Chord Arp too")

    u.press(BUTTON[5])
    rhythm = shot("5_rhythm")
    check(any("Arp Fill: Rhythm" in t for t in rhythm.strings()), "More: Arp Fill: Rhythm")
    cells = rhythm.count_color(0x080808, LISTS) + rhythm.count_color(0xFFFFFF, LISTS)
    check(cells > 2000, "the step boxes are drawn (Arp Fill's own control)", f"{cells} pixels")

    # A tie is a gray bar at the foot of its own box, 35 x 10, and nothing in the gap before it
    u.press(BUTTON[1])                       # Length: Straight is 1 step long
    u.jog(15)                                # 16
    u.press(BUTTON[2])                       # Step
    u.jog(1)                                 # step 2
    u.press(BUTTON[3])                       # Level
    u.jog(20)                                # up to its end: Tie
    tie = shot("5b_rhythm_tie")
    check("Tie" in labels(tie), "Level reads Tie on step 2", str(labels(tie)))
    in_box = tie.count_color(TIE_GRAY, TIE_BOX)
    in_gap = tie.count_color(TIE_GRAY, TIE_GAP)
    check(in_box == TIE_PIXELS and in_gap == 0, "the tie is a bar at the foot of step 2's box, inside it",
          f"{in_box} of {TIE_PIXELS} pixels in the box, {in_gap} in the gap before it")

    u.press(BUTTON[5])
    library = shot("6_library")
    check(any("Arp Fill: Library" in t for t in library.strings()), "More: Arp Fill: Library")

    u.press(BUTTON[5])
    pattern = shot("7_pattern")
    check("Root" in labels(pattern) and "C4" in labels(pattern), "the Pattern page's labels show their values",
          str(labels(pattern)))
    check("Arp Fill" in right_title(pattern), "the Pattern page's title bar reads Arp Fill at the right",
          str(right_title(pattern)))
    blue = pattern.count_color(BORDER_BLUE, SCREEN)
    edges = sum(pattern.count_color(BORDER_BLUE, r) for r in BORDER_EDGES)
    check(edges == BORDER_PIXELS and blue == edges, "the Pattern page has the blue border, whole, under the title bar",
          f"{edges} of {BORDER_PIXELS} edge pixels, {blue} in all")

    u.press(BUTTON[5])
    back = shot("8_notes_again")
    check(any("Arp Fill: Notes" in t for t in back.strings()), "More from the last page: back to Notes")
    check(back.count_color(BORDER_BLUE, SCREEN) == 0 and "Arp Fill" not in right_title(back),
          "back on Notes: the border and the title are gone", str(right_title(back)))
    u.press(BUTTON[5])
    u.press(BUTTON[5])
    u.press(BUTTON[5])
    u.press(BUTTON[5])
    u.press(BUTTON[5])
    u.press(BUTTON[5])                       # round to the Pattern page again
    u.press(BUTTON[6])                       # Cancel, from the Pattern page
    after = shot("9_after_cancel")
    check(after.count_color(BORDER_BLUE, SCREEN) == 0 and "Arp Fill" not in right_title(after),
          "Cancel from the Pattern page takes the border and the title away", str(right_title(after)))
    buttons_and_names(u, shot)
    print(f"  pictures in {shots}")


def frame_on(frame) -> set[int]:
    """The columns (0-4) with a red frame's left side at their left edge, over the lists"""
    found = set()
    for c in range(5):
        for x in range(100 * c, 100 * c + 4):     # a frame's right side ends before the next column's x
            column = [frame.pixel(x, y) for y in range(200, 400, 10)]
            if all((p >> 16) > 0x60 and (p >> 8 & 255) < 0x60 and (p & 255) < 0x60 for p in column):
                found.add(c)
    return found


def too_wide(u: Ui, frame) -> list[str]:
    """The bottom labels' texts wider than a column, by the firmware's own font widths"""
    fonts = u.r.fonts()
    out = []
    for x, y, handle, t, _ in frame.texts:
        if LABELS[1] <= y < LABELS[3]:
            wide = sum(fonts[handle]["widths"][ord(ch)] for ch in t)
            if wide > VALUE_WIDTH:
                out.append(f"{t} {wide}")
    return out


def buttons_and_names(u: Ui, shot) -> None:
    """What the user asked for after diag11: a button pressed again, the frame, the Delete key, long names"""
    for _ in range(6):                       # Arp Fill's button, on the Pattern screen's page 3
        page = u.r.shoot()
        at = [x // 100 for x, y, _, t, _ in page.texts if t == "Arp Fill" and y >= LABELS[1]]
        if at:
            break
        u.press(BUTTON[7])
    u.press(BUTTON[at[0] if at else 2])
    u.press(BUTTON[5])                       # it opens on Pattern, the last page: More, to Notes
    u.press(BUTTON[1])
    first = shot("10_scale_selected")
    u.press(BUTTON[1])
    second = shot("11_scale_pressed_again")
    check("Chromatic" in labels(first) and frame_on(first) == {1}, "the first press on Scale selects it",
          f"{labels(first)}, frame on {frame_on(first)}")
    check("Chromatic" not in labels(second) and frame_on(second) == {1}, "the second goes to the next scale",
          str(labels(second)))
    u.jog(100)
    last = labels(u.r.shoot())
    u.press(BUTTON[1])
    wrapped = labels(u.r.shoot())
    check("Chromatic" not in last and "Chromatic" in wrapped, "from the last scale it goes to the first",
          f"{last}, {wrapped}")

    for _ in range(3):
        u.press(BUTTON[5])                   # Chord Arp
    u.press(BUTTON[0])
    start = labels(u.r.shoot())
    u.press(BUTTON[3])
    added = shot("12_chord_arp_added")
    u.press(DELETE)
    deleted = shot("13_chord_arp_delete_key")
    check("2/2" in labels(added) and frame_on(added) == {0}, "Add adds a chord, the frame stays on Chord",
          f"{start}, {labels(added)}, frame on {frame_on(added)}")
    check("1/1" in labels(deleted) and frame_on(deleted) == {0}, "the Delete key removes it",
          f"{labels(deleted)}, frame on {frame_on(deleted)}")

    u.press(BUTTON[5])
    u.press(BUTTON[5])                       # Library
    u.press(BUTTON[1])                       # Save, beside Chords
    m = u.m
    u.r.sd.files[f"{LIB}/Chords/{OTHER_NAME}.afc"] = bytes(55)     # on the card, listed after the next save
    text = m.alloc(64, 4)
    m.write(text, LONG_NAME.encode() + b"\0")
    kb = next(sy.addr for n, sy in u.r.syms.items() if n.endswith("15keyboardManagerE"))
    m.call(m.addr("_ZN17mtKeyboardManager8fillNameEPKc"), kb, text)
    u.press(BUTTON[7])
    u.loops(30)
    saved = shot("14_library_long_name")
    check(f"{LIB}/Chords/{LONG_NAME}.afc" in u.r.sd.files, "the long name is saved",
          str([p for p in u.r.sd.files if p.startswith(LIB)]))
    check(LONG_NAME in saved.strings(), "the list has the whole name of the selected one, which scrolls",
          str(saved.strings()))
    check(OTHER_NAME[:LIST_CHARACTERS] in saved.strings() and OTHER_NAME not in saved.strings(),
          f"and the first {LIST_CHARACTERS} characters of the others", str(saved.strings()))
    beside = {saved.pixel(x, y) for x in range(204, 396) for y in range(62, 120)}   # the Rhythms list, empty
    check(len(beside) == 1, "neither runs into the Rhythms list", f"{len(beside)} colors there")
    check(any(t and LONG_NAME.startswith(t) for t in labels(saved)) and not too_wide(u, saved),
          "the label shows its start, cut to the column", f"{labels(saved)}, too wide: {too_wide(u, saved)}")
    check(frame_on(saved) == {0}, "the frame is on the Chords list, not on Save", str(frame_on(saved)))
    u.press(BUTTON[5])
    on_pattern = shot("15_pattern_long_name")
    u.press(BUTTON[5])
    on_notes = shot("16_notes_long_name")
    for frame, name in ((on_pattern, "Pattern"), (on_notes, "Notes")):
        check(any(t and LONG_NAME.startswith(t) for t in labels(frame)) and not too_wide(u, frame),
              f"the {name} page's Chords is cut too", f"{labels(frame)}, too wide: {too_wide(u, frame)}")
    for _ in range(5):
        u.press(BUTTON[5])                   # Library
    u.press(DELETE)
    asked = shot("17_library_delete_key")
    check("Do you want to delete file:" in asked.strings() and LONG_NAME in asked.strings(),
          "the Delete key on Library asks first, with the whole name", str(asked.strings()[-12:]))
    u.press(BUTTON[7])                       # Yes
    u.loops(30)
    gone = shot("18_library_deleted")
    check([p for p in u.r.sd.files if p.startswith(LIB)] == [f"{LIB}/Chords/{OTHER_NAME}.afc"] and frame_on(gone) == {0},
          "Yes deletes it, and the frame stays on the Chords list",
          f"{[p for p in u.r.sd.files if p.startswith(LIB)]}, frame on {frame_on(gone)}")
    u.press(BUTTON[6])


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).resolve().parents[2] / "build" / "test_out" / "arpfill_screens"
    run(Path(sys.argv[1]), Path(sys.argv[2]), out)
    print(f"{failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

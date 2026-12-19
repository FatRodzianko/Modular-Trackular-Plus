# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""TR T0T's pages as the unit draws them (screen_rig.py), checked against what the plan and the user page say
(docs/mt/TRTOT_PLAN.md 4, docs/mods/trtot.md), and saved as pictures to compare with the mockups
(docs/mods/img/trtot-*.svg).

The test projects come from make_trtot_test_projects.py. Each is opened in the boot rig, the Pattern screen
is left and come back to (CE deletes its controls on the way out: Arp Fill 1.0's control was gone after
that on the unit), and TR T0T is opened with the buttons a user presses:

- "TT4 Buttons" (six mod buttons on): the Pattern screen's buttons have a 4th page with TR T0T on button 0,
  More's four dots, and More goes round the four pages.
- "TT1 PERC": TR T0T alone, on page 3 with three dots. Then every page and state of the plan's section 4:
  the Beat page with a beat and each Speed and Layout, the Kit page set to S1 (PERC) on Row All with each
  row's default sound and accent, the accent view, the Instrument and Sound lists held, the Steps page with
  Note round hit, accent and none, Shift + Note, Delete, FX1 held, the Library page; then the fullest Steps
  page (every cell a hit with an accent and two FX, the Fx list held), and the pattern after Fill.

Every frame must fit CE's display limits with no control left out (displayList::overflows).

    python tools/emu/test_trtot_screen.py <axf> <source project> [<out folder>]

The source project is read only. Pictures go to <out folder>/<axf name>/, build/test_out/trtot_screens by
default.
"""
from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_trtot_test_projects as projects  # noqa: E402
from test_arpfill_screen import Ui, labels, too_wide  # noqa: E402

REC, SHIFT, PATTERN, SONG = 28, 29, 22, 17
NOTE, INSTRUMENT, FX1, FX2 = 18, 19, 20, 21
UP, DELETE, LEFT, DOWN, RIGHT = 26, 27, 30, 31, 32
BUTTON = list(range(8))
LABELS_Y = 420
FRAME_BYTES = 8172                      # kFrameControlBytes
YELLOW = 0xFEF749                       # an accent's bar
SCREEN = (0, 0, 800, 480)
DOTS = (500, 455, 600, 471)
BEAT, STEPS, KIT, LIBRARY = range(4)
TITLES = ("Beat", "Steps", "Kit", "Library")
GRID = (76, 92, 800, 420)               # the Steps page's lanes
# Settings (trtot.h), byte offsets
S_BEAT, S_SPEED, S_LAYOUT = 0, 1, 2
S_ROWS = 4 + 2 * 33
ROW_SIZE, ROW_LENGTH = 8, 4
S_STEP = S_ROWS + 8 * ROW_SIZE
S_ACCENT = S_STEP + 8 * 128
S_FX = S_ACCENT + 8 * 16
S_SIZE = S_FX + 8 * 128 * 4
FX_ROLL, FX_CHANCE = 11, 16
LIB = "Mods/TR T0T"                     # the Library's folder on the card
KIT_FILE, BEAT_FILE = 62, None          # kKitFileSize; a beat's size depends on its rows             # two of CE's FX types with a letter in the cells (any two do)

failures = 0


def check(cond: bool, name: str, detail: str = "") -> None:
    global failures
    print(("PASS " if cond else "FAIL ") + name + (f" ({detail})" if detail else ""))
    if not cond:
        failures += 1


class TrUi(Ui):
    def __init__(self, axf: Path, project: Path):
        super().__init__(axf, project)
        m = self.m

        class BySuffix(dict):
            """the listing's filter, as Arp Fill's test has it: the lambda's one capture is the suffix"""
            def get(self, folder, default=None):
                if folder.startswith(LIB):
                    suffix = m.cstr(m.r32(m.arg(3))).lower()
                    return lambda name: name.lower().endswith(suffix) and len(name) > len(suffix)
                return dict.get(self, folder, default)
        self.r.sd.list_filters = BySuffix(self.r.sd.list_filters)

    def library(self) -> list[str]:
        return sorted(p[len(LIB) + 1:] for p in self.r.sd.files if p.startswith(LIB + "/"))

    def type_name(self, name: str) -> None:
        """Into CE's name keyboard, as Arp Fill's test does"""
        m = self.m
        text = m.alloc(64, 4)
        m.write(text, name.encode() + b"\0")
        kb = self.sym("15keyboardManagerE")
        m.call(m.addr("_ZN17mtKeyboardManager8fillNameEPKc"), kb, text)

    def sym(self, suffix: str) -> int:
        return next(sy.addr for n, sy in self.r.syms.items() if n.endswith(suffix))

    def var(self, name: str) -> int:
        return self.m.r8(self.sym(f"trtot12_GLOBAL__N_1{len(name)}{name}E"))

    def page(self) -> int:
        return self.var("page")

    def to_page(self, page: int) -> None:
        for _ in range(5):
            if self.page() == page:
                return
            self.press(BUTTON[5])

    def select(self, column: int) -> None:
        """The frame to a column: its button, unless it's there already, where a press is one value on"""
        if self.var("column") != column:
            self.press(BUTTON[column])

    def settings(self) -> int:
        return self.sym("trtot12_GLOBAL__N_115projectSettingsE")

    def frame_bytes(self) -> int:
        return 4 * len(self.r.frames[-1])

    def start_project(self, name: str) -> bool:
        ok = self.start(name)
        self.press(SONG)                 # leave the Pattern screen and come back, as a user does first
        self.press(PATTERN)
        self.press(REC)
        return ok

    def open_trtot(self) -> int:
        """TR T0T's button, found on the Pattern screen's pages with More: returns the page it was on"""
        for page in range(5):
            f = self.r.shoot()
            at = [x // 100 for x, y, _, t, _ in f.texts if t == "TR T0T" and y >= LABELS_Y]
            if at:
                self.press(BUTTON[at[0]])
                return page
            self.press(BUTTON[7])
        return -1


def pattern_steps(u: TrUi, steps: int = 0x40) -> dict:
    """Each track's notes: {track: [(step, note, instrument, volume, micromove, fx)]}"""
    m = u.m
    seq = bytes(m.read(m.addr("sequencer"), 2416))
    words = struct.unpack(f"<{len(seq) // 4}I", seq)
    at = [i for i in range(len(words) - 1) if words[i] > 0x20000000 and abs(words[i] - words[i + 1]) == 16432]
    pat = bytes(m.read(m.r32(m.addr("sequencer") + 4 * at[0]), 16432))
    out = {}
    for t in range(16):
        base = 28 + t * 1025 + 1
        notes = []
        for k in range(steps):
            s = pat[base + 8 * k:base + 8 * k + 8]
            if s[0] < 128:
                notes.append((k, s[0], s[1], s[6] if s[6] < 128 else -1, s[7] if s[7] < 128 else -1,
                              (s[2], s[3], s[4], s[5])))
        if notes:
            out[t + 1] = notes
    return out


def shot_fn(u: TrUi, shots: Path):
    def shot(name: str):
        before = u.overflows()
        f = u.r.shoot()
        f.save(shots / f"{name}.png")
        f.bytes = u.frame_bytes()
        check(u.overflows() == before and f.bytes < FRAME_BYTES, f"{name}: fits a frame, nothing left out",
              f"{f.bytes} bytes of {FRAME_BYTES}, {u.overflows() - before} controls left out")
        return f
    return shot


def page_check(u: TrUi, f, number: int, columns) -> None:
    texts = labels(f)
    check(u.page() == number and f" TR T0T: {TITLES[number]}" in f.strings(), f"the title reads TR T0T: {TITLES[number]}",
          str(f.strings()[:6]))
    missing = [t for c in columns for t in c if t not in texts]
    check(not missing and {"More", "Cancel", "Fill"} <= set(texts), f"{TITLES[number]}: {columns}",
          f"missing {missing} in {texts}")
    check(f.count_color(0x777777, DOTS) > 0, f"{TITLES[number]}: the page dots under More are drawn")
    check(not too_wide(u, f), f"{TITLES[number]}: every label fits its column", str(too_wide(u, f)))


def buttons_page4(axf: Path, source: Path, shots: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        folder = next(f for f in projects.make_all(source, Path(tmp)) if f.name == "TT4 Buttons")
        u = TrUi(axf, folder)
        check(u.start_project("TT4 Buttons"), "TT4 Buttons opens on the Pattern screen")
    shot = shot_fn(u, shots)
    seen = []
    for page in range(5):
        f = shot(f"0_buttons_{page}")
        seen.append(labels(f))
        if page < 4:
            u.press(BUTTON[7])
    check(all(t in seen[2] for t in ("Humanize", "Copy to", "Trk Len", "Visual", "Arp Fill")) and "TR T0T" not in seen[2],
          "page 3 holds the first five mod buttons", str(seen[2]))
    check(seen[3] == ["More", "TR T0T"] or set(seen[3]) == {"More", "TR T0T"}, "page 4 has TR T0T and More", str(seen[3]))
    f = u.r.shoot()
    check(seen[4] == seen[0], "More goes from page 4 back to page 1", f"{seen[4]} against {seen[0]}")
    u.press(BUTTON[7])
    u.press(BUTTON[7])
    u.press(BUTTON[7])
    f = shot("0_buttons_page4")
    at = [x for x, y, _, t, _ in f.texts if t == "TR T0T" and y >= LABELS_Y]
    check(at and at[0] < 100, "TR T0T is on button 1, under the screen's left edge", str(at))
    check(f.count_color(0x777777, (700, 455, 800, 471)) > 0, "More's dots are drawn")
    u.press(BUTTON[0])
    check(u.var("opened") == 1, "TR T0T opens from page 4")


def main_flow(axf: Path, source: Path, shots: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        folder = next(f for f in projects.make_all(source, Path(tmp)) if f.name == "TT1 PERC")
        u = TrUi(axf, folder)
        check(u.start_project("TT1 PERC"), "TT1 PERC opens on the Pattern screen")
    shot = shot_fn(u, shots)
    check(u.open_trtot() == 2, "TR T0T alone is on page 3 of the buttons")
    check(u.var("opened") == 1, "and opens")

    f = shot("1_beat")
    page_check(u, f, BEAT, (("Beat", "Custom"), ("Speed", "Normal"), ("Layout", "Own")))
    check({"Custom", "16 steps", "House 1", "Fewest", "Half trip"} <= set(f.strings()),
          "the lists and the preview's head: a new project's beat is Custom, 16 steps", str(f.strings()[:40]))

    # The Kit page: Row All, Instrument S1 (PERC): every row with its default sound and accent
    u.to_page(KIT)
    f = shot("2_kit")
    page_check(u, f, KIT, (("Row", "1"), ("Name", "KD"), ("Instrument", "--"), ("Sound", "--"), ("Track", "Auto")))
    check(f.strings().count("No instrument") == 8 and "Note: edit the accent sound" in f.strings(),
          "a new kit: no instruments, and the hint", str(f.strings()))
    u.select(0)
    u.jog(-1)
    u.select(2)
    u.jog(1)
    f = shot("3_kit_s1")
    check("All" in labels(f) and "S1" in labels(f), "Row All, Instrument S1", str(labels(f)))
    want = {"KD Kick": ("Kick C5", "Kick C#5"), "SN Snare": ("Snare D5", "Snare D#5"), "CH Closed hat": ("C.hat E5", "C.hat F5"),
            "OH Open hat": ("O.hat F#5", "O.hat G5")}
    strings = f.strings()
    for name, (sound, accent) in want.items():
        at = strings.index(name) if name in strings else -1
        row = strings[at:at + 6]
        check(at >= 0 and "S1 PERC" in row and sound in row and accent in row, f"{name}: S1 PERC, {sound}, accent {accent}",
              str(row))
    check(strings.count("No hits") == 8, "with no beat yet, every row says No hits", str(strings))

    # A ready-made beat
    u.to_page(BEAT)
    u.select(0)
    u.jog(1)
    f = shot("4_beat_house1")
    check("House 1" in labels(f) and "House 1" in f.strings(), "Beat: House 1, and its preview", str(labels(f)))
    u.select(1)
    u.jog(1)
    f = shot("5_beat_half")
    check("Half" in labels(f) and "16 steps, filled over 32" in f.strings(), "Speed Half: 16 steps, filled over 32",
          str(f.strings()))
    u.jog(-1)
    u.select(2)
    u.jog(1)
    f = shot("6_beat_fewest")
    check("Fewest" in labels(f), "Layout Fewest", str(labels(f)))
    u.to_page(KIT)
    f = shot("7_kit_fewest")
    check(any(t.startswith("Shared") for t in f.strings()), "Fewest: some rows share a track", str(f.strings()))
    u.to_page(BEAT)
    u.select(2)
    u.jog(-1)
    u.to_page(KIT)
    f = shot("8_kit_house1")
    check(any(t == "Track 1" for t in f.strings()), "Own tracks: KD plays on track 1", str(f.strings()))

    # The accent view and the held lists
    u.press(NOTE)
    f = shot("9_kit_accent")
    check({"Acc. Instr.", "Acc. Sound"} <= set(labels(f)) and "Note: back to the normal sound" in f.strings(),
          "Note: the accent sound's labels and hint", str(labels(f)))
    u.press(NOTE)
    f = u.r.shoot()
    check({"Instrument", "Sound"} <= set(labels(f)), "Note again: back to the normal sound", str(labels(f)))
    u.select(0)
    u.jog(1)                                   # Row 1
    u.hold(INSTRUMENT)
    f = shot("10_kit_instruments")
    check("--" in f.strings() and any("S1" in t for t in f.strings()), "Instrument held: the list, -- first",
          str(f.strings()[:30]))
    u.let_go(INSTRUMENT)
    u.hold(BUTTON[3])
    f = shot("11_kit_sounds")
    check("C5 Kick" in f.strings(), "Sound held: the notes with their PERC part", str(f.strings()[:40]))
    u.let_go(BUTTON[3])

    # The Steps page
    u.to_page(STEPS)
    f = shot("12_steps")
    page_check(u, f, STEPS, (("Row", "KD"), ("Length", "16"), ("Velocity", "100"), ("FX 1", "----"), ("FX 2", "----")))
    check("Note: hit, accent, off   Shift+Note: mute" in f.strings() and "Rows 1-4 of 8" in f.strings(),
          "the hint and the rows shown", str(f.strings()[:30]))
    bars = f.count_color(0xFFFFFF, GRID)
    check(bars > 1000, "House 1's hits are drawn as bars", f"{bars} white pixels")
    u.press(NOTE)
    f = shot("13_steps_accent")
    check("Acc 100" in labels(f) and f.count_color(YELLOW, GRID) > 0, "Note on a hit: an accent, its bar yellow",
          f"{labels(f)}, {f.count_color(YELLOW, GRID)} yellow pixels")
    u.press(NOTE)
    f = u.r.shoot()
    check("--" in labels(f), "Note again: no hit", str(labels(f)))
    u.press(NOTE)
    u.press(NOTE, shift=True)
    f = shot("14_steps_muted")
    check("Muted" in labels(f), "Shift + Note: muted", str(labels(f)))
    u.press(DELETE)
    f = u.r.shoot()
    check("--" in labels(f), "Delete clears the step", str(labels(f)))
    u.press(NOTE)
    for _ in range(4):
        u.press(DOWN)
    f = shot("15_steps_rows_2_5")
    check("Rows 2-5 of 8" in f.strings() and labels(f)[-2:] == ["Row", "CH"], "Down past row 4 scrolls the lanes by one",
          str(f.strings()[:30]))
    u.press(RIGHT, shift=True)
    check(u.var("stepAt") == 15, "Shift + Right stops at the longest row's last step (16)", str(u.var("stepAt")))
    u.press(LEFT, shift=True)
    check(u.var("stepAt") == 0, "Shift + Left: back to step 1", str(u.var("stepAt")))
    u.hold(FX1)
    f = shot("16_steps_fx_list")
    check("Fx" in [t.strip() for t in f.strings()] and "R - Roll" in f.strings(), "FX1 held: CE's Fx list",
          str(f.strings()[-30:]))
    u.let_go(FX1)

    u.to_page(LIBRARY)
    f = shot("17_library")
    page_check(u, f, LIBRARY, (("Show", "Kits"), ("Name",), ("Load",), ("Save",), ("Delete",)))

    library(u, shot)

    # The fullest Steps page: every step of every row a hit with an accent and two FX, 128 steps
    s = u.settings()
    for r in range(8):
        u.m.write(s + S_ROWS + r * ROW_SIZE + ROW_LENGTH, bytes([128]))
        u.m.write(s + S_STEP + r * 128, bytes([100]) * 128)
        u.m.write(s + S_ACCENT + r * 16, bytes([0xFF]) * 16)
        u.m.write(s + S_FX + r * 512, bytes([FX_ROLL, 1, FX_CHANCE, 50]) * 128)
    u.to_page(STEPS)
    u.press(UP)
    u.press(DOWN)
    f = shot("18_steps_fullest")
    print(f"    Steps at its fullest: {f.bytes} bytes")
    u.press(RIGHT, shift=True)
    check(u.var("stepAt") == 16 and "17-32" in f.strings(), "128 steps: Shift + Right goes to step 17", str(u.var("stepAt")))
    for _ in range(8):
        u.press(RIGHT, shift=True)
    check(u.var("stepAt") == 127, "and stops at step 128", str(u.var("stepAt")))
    f = shot("18b_steps_fullest_113")
    for _ in range(8):
        u.press(LEFT, shift=True)
    check(f.count_color(YELLOW, GRID) > 0, "every cell's accent is drawn", str(f.count_color(YELLOW, GRID)))
    for key in (FX1, FX2):
        u.hold(key)
        f = shot(f"19_steps_fullest_held_{key}")
        print(f"    Steps at its fullest, a list held: {f.bytes} bytes")
        u.let_go(key)
    u.to_page(BEAT)
    f = shot("20_beat_fullest")
    print(f"    Beat at its fullest: {f.bytes} bytes")
    u.to_page(KIT)
    f = shot("21_kit_fullest")
    print(f"    Kit at its fullest: {f.bytes} bytes")
    u.hold(BUTTON[3])
    f = shot("22_kit_fullest_held")
    print(f"    Kit, a list held: {f.bytes} bytes")
    u.let_go(BUTTON[3])

    # Fill: every row on its own track, House-1-like 128-step rows over the 0x40 steps
    u.press(BUTTON[7])
    check(u.var("opened") == 0, "Fill closes TR T0T")
    notes = pattern_steps(u)
    check(sorted(notes) == list(range(1, 9)) and all(len(v) == 0x40 for v in notes.values()),
          "every step of tracks 1-8 written", str({t: len(v) for t, v in notes.items()}))
    check(all(n[2] == 64 for v in notes.values() for n in v), "all on S1")
    # a step as CE keeps it: KD's accent sound C#5 (61) on S1, V 100 written as none, m none at Normal, FX 1 of
    # the beat in CE's fx[1] and FX 2 in fx[0] (CE shows fx[1] in the FX 1 column)
    want = (0, 61, 64, -1, -1, (FX_CHANCE, 50, FX_ROLL, 1))
    check(notes.get(1, [None])[0] == want, "KD's first step: C#5 on S1, no V, no m, FX 1 and FX 2 in CE's places",
          f"{notes.get(1, [None])[0]} against {want}")
    shot("23_pattern_after_fill")
    filled = pattern_steps(u)
    for _ in range(4):                           # CE's Undo and Redo, on the first page of buttons
        f = u.r.shoot()
        if "Undo" in labels(f):
            break
        u.press(BUTTON[7])
    at = {t: x // 100 for x, y, _, t, _ in f.texts if t in ("Undo", "Redo") and y >= LABELS_Y}
    u.press(BUTTON[at.get("Undo", 2)])
    u.loops(10)
    check(pattern_steps(u) == {}, "Undo takes the whole fill back", str({t: len(v) for t, v in pattern_steps(u).items()}))
    u.press(BUTTON[at.get("Redo", 1)])
    u.loops(10)
    check(pattern_steps(u) == filled, "Redo puts it back")


def library(u: TrUi, shot) -> None:
    """Save the kit and the beat, clear the kit, load both back, delete one: the files on the card, and no
    .tmp or .bak left by a save"""
    u.to_page(LIBRARY)
    u.select(0)
    u.jog(-1)                                  # Kits
    u.press(BUTTON[3])                         # Save
    f = shot("30_library_save_kit")
    check("TR T0T: Save Kit" in [t.strip() for t in f.strings()], "Save: the name keyboard, titled TR T0T: Save Kit",
          str(f.strings()[:12]))
    u.type_name("tt kit one")
    u.press(BUTTON[7])
    u.loops(40)
    files = u.library()
    check(files == ["Kits/tt kit one.ttk"], "the kit is saved, nothing else left", str(files))
    check(len(u.r.sd.files.get(f"{LIB}/Kits/tt kit one.ttk", b"")) == KIT_FILE, f"a kit file is {KIT_FILE} bytes",
          str(len(u.r.sd.files.get(f"{LIB}/Kits/tt kit one.ttk", b""))))
    f = shot("31_library_kit_saved")
    check("tt kit one" in f.strings(), "the list shows it", str(f.strings()[:20]))

    u.select(0)
    u.jog(1)                                   # Beats
    u.press(BUTTON[3])
    check("TR T0T: Save Beat" in [t.strip() for t in u.r.shoot().strings()], "Save on Beats: TR T0T: Save Beat")
    u.type_name("tt beat")
    u.press(BUTTON[7])
    u.loops(40)
    files = u.library()
    check(files == ["Beats/tt beat.ttb", "Kits/tt kit one.ttk"], "the beat is saved too, nothing else left", str(files))

    # the kit cleared, then loaded back
    u.to_page(KIT)
    u.select(0)
    u.jog(-8)                                  # All
    u.select(2)
    u.jog(-1)                                  # --
    f = shot("32_kit_cleared")
    check(f.strings().count("No instrument") == 8, "Instrument -- on Row All clears every row", str(f.strings()[-60:]))
    u.to_page(LIBRARY)
    u.select(0)
    u.jog(-1)                                  # Kits
    u.select(1)
    u.press(BUTTON[2])                         # Load
    u.loops(40)
    u.to_page(KIT)
    f = shot("33_kit_loaded")
    check(f.strings().count("S1 PERC") == 8, "Load puts the saved kit back", str(f.strings()[-60:]))

    # the saved beat in the Beat list, after the ready-made ones
    u.to_page(BEAT)
    u.select(0)
    u.jog(100)
    f = shot("34_beat_saved")
    check("tt beat" in labels(f), "the Beat list ends with the saved beat", str(labels(f)))

    # Delete asks, and Yes deletes
    u.to_page(LIBRARY)
    u.select(0)
    u.jog(-1)
    u.select(1)
    u.press(DELETE)
    f = shot("35_library_delete")
    check("Do you want to delete file:" in f.strings() and "tt kit one" in f.strings(), "Delete asks, with the name",
          str(f.strings()[-12:]))
    u.press(BUTTON[7])
    u.loops(40)
    check(u.library() == ["Beats/tt beat.ttb"], "Yes deletes the kit", str(u.library()))


def run(axf: Path, source: Path, out: Path) -> None:
    print(f"-- {axf.name} --")
    shots = out / axf.stem
    shots.mkdir(parents=True, exist_ok=True)
    buttons_page4(axf, source, shots)
    main_flow(axf, source, shots)


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).resolve().parents[2] / "build" / "test_out" / "trtot_screens"
    run(Path(sys.argv[1]), Path(sys.argv[2]), out)
    print(f"{failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

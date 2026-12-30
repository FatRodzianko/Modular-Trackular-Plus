# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""TR T0T's pages as the unit draws them (screen_rig.py), checked against what the plan and the user page say
(docs/mt/TRTOT_PLAN.md 4, docs/mods/trtot.md), and saved as pictures to compare with the mockups
(docs/mods/img/trtot-*.svg).

The test projects come from make_trtot_test_projects.py. Each is opened in the boot rig, the Pattern screen
is left and come back to (CE deletes its controls on the way out: Arp Fill 1.0's control was gone after
that on the unit), and TR T0T is opened with the buttons a user presses:

- "TT4 Buttons" (six mod buttons on): the Pattern screen's buttons have a 4th page with TR T0T on button 0,
  More's four dots, and More goes round the four pages. Arp Fill, which counts its own pages with the same dots,
  gives the four back.
- "TT1 PERC": TR T0T alone, on page 3 with three dots. Then every page and state of the plan's section 4:
  the Beat page with a beat and each Speed and Layout, the Kit page set to S1 (PERC) on Row All with each
  row's default sound and accent, the accent view, the Instrument and Sound lists held, the Steps page with
  Note round hit, accent and none, Shift + Note, Delete, FX1 held, the Library page; then the fullest Steps
  page (every cell a hit with an accent and two FX, the Fx list held), and the pattern after Fill.

Every frame must fit CE's display limits with no control left out (displayList::overflows).

    python tools/emu/test_trtot_screen.py <axf> <source project> [<out folder>] [--parts page4,main,themes,card]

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
from test_arpfill_screen import Ui, contrast, labels, too_wide  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs"))
import cethemes as ui  # noqa: E402  (CE's themes from its source)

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
S_SAMPLE_ACCENT = 4
S_NAMES = 5
S_ROWS = S_NAMES + 2 * 33
NUMBERING = 210                         # offsetof(strMtConfig, general.numberingMode)
ROW_SIZE, ROW_LENGTH = 9, 4
S_STEP = S_ROWS + 8 * ROW_SIZE
S_ACCENT = S_STEP + 8 * 128
S_FX = S_ACCENT + 8 * 16
S_SIZE = S_FX + 8 * 128 * 4            # without Humanize's 8 percentages and seed, which come last
S_HUMANIZE = S_SIZE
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


PLAYS_X = 520                            # kTableX[6]
KIT_SOUNDS = {"KD": (60, 61), "SN": (62, 63), "CP": (70, 71), "CH": (64, 65), "OH": (66, 67)}  # PERC's, and the accents


def plays_on(f) -> list[str]:
    """The Kit page's Plays on column, row 1 first"""
    return [t for x, y, _, t, _ in sorted(f.texts, key=lambda t: t[1]) if x == PLAYS_X and y < LABELS_Y][-8:]


def hit_tracks(u: TrUi) -> dict[str, set]:
    """The tracks the pattern has each row's notes on, by the default kit's PERC sounds"""
    notes = {n: name for name, both in KIT_SOUNDS.items() for n in both}
    out: dict[str, set] = {name: set() for name in KIT_SOUNDS}
    for t, hits in pattern_steps(u).items():
        for hit in hits:
            out[notes[hit[1]]].add(t)
    return out


def names_of(tracks: dict[str, set]) -> list[str]:
    """What Plays on must say for the default kit's rows: KD SN CP RS CH OH RD SH"""
    def one(t: set) -> str:
        if not t:
            return "No hits"
        parts, at = [], sorted(t)
        while at:
            run = next(n for n in range(len(at), 0, -1) if at[n - 1] - at[0] == n - 1)
            run = run if run > 2 else 1
            parts.append(f"{at[0]}-{at[run - 1]}" if run > 1 else str(at[0]))
            at = at[run:]
        return ("Tracks " if len(t) > 1 else "Track ") + ", ".join(parts)
    return [one(tracks.get(name, set())) for name in ("KD", "SN", "CP", "RS", "CH", "OH", "RD", "SH")]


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
    before = u.r.shoot()
    at = [x for x, y, _, t, _ in before.texts if t == "Arp Fill" and y >= LABELS_Y]
    u.press(BUTTON[int(at[0]) // 100])
    u.loops(6)
    inside = [t.strip() for t in u.r.shoot().strings()]
    u.press(BUTTON[6])
    u.loops(6)
    f = shot("0_buttons_after_arpfill")
    dots = [[g.pixel(x, 463) for x in range(700, 800)] for g in (before, f)]
    check(any(t.startswith("Arp Fill") for t in inside) and labels(f) == seen[2] and dots[0] == dots[1] and len(set(dots[0])) >= 3,
          "Arp Fill opened and cancelled on page 3: the buttons and More's four dots are back", f"{inside[:3]}, {labels(f)}")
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
    check(f.strings().count("No instrument") == 8 and "Shift+Note: Preview Sound   Note: Switch to: Accent" in f.strings(),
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
    said, tracks = plays_on(f), hit_tracks(u)
    check(said == names_of(tracks) and tracks["KD"] == {1} and tracks["CP"] == {2} and tracks["OH"] == {1},
          "Fewest, House 1: Plays on names the tracks the pattern has each row's hits on", f"{said}, the pattern {tracks}")
    u.to_page(BEAT)                                              # House 2: its hats go wherever a track is free
    u.select(0)
    u.jog(1)
    u.to_page(KIT)
    f = shot("7b_kit_fewest_house2")
    said, tracks = plays_on(f), hit_tracks(u)
    check(said == names_of(tracks) and len(tracks["CH"]) > 1,
          "Fewest, House 2: a row on more than one track names them all", f"{said}, the pattern {tracks}")
    u.to_page(BEAT)
    u.select(0)
    u.jog(-1)
    u.select(2)
    u.jog(-1)
    u.to_page(KIT)
    f = shot("8_kit_house1")
    check(any(t == "Track 1" for t in f.strings()), "Own tracks: KD plays on track 1", str(f.strings()))

    # The accent view and the held lists
    u.press(NOTE)
    f = shot("9_kit_accent")
    check({"Acc. Instr.", "Acc. Sound"} <= set(labels(f)) and "Shift+Note: Preview Sound   Note: Switch to: Normal" in f.strings(),
          "Note: the accent sound's labels and hint", str(labels(f)))
    u.press(NOTE)
    f = u.r.shoot()
    check("All" in f.strings() and "every row" in f.strings(), "the table starts with All, every row")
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
    u.select(0)
    u.hold(BUTTON[0])
    f = shot("11b_kit_rows")
    check("Row" in [t.strip() for t in f.strings()] and "1 KD Kick" in f.strings() and f.strings().count("All") == 2,
          "Row held: All, then the rows", str(f.strings()[-16:]))
    u.jog(-1)
    u.let_go(BUTTON[0])
    f = shot("11c_kit_all")
    check(u.var("kitAt") == 0 and "All" in labels(f), "the jog in the list picks All", str(labels(f)))
    u.press(BUTTON[0])
    check(u.var("kitAt") == 1, "a tap on Row goes one row on", str(u.var("kitAt")))

    # The Steps page
    u.to_page(STEPS)
    f = shot("12_steps")
    page_check(u, f, STEPS, (("Row", "KD"), ("Length", "16"), ("Velocity", "100"), ("Fx 1", "----"), ("Fx 2", "----")))
    check("Note, or Velocity past 100: accent   Shift+Note: mute" in f.strings() and "Rows 1-4 of 8" in f.strings(),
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
    # the Velocity column reaches the accent too: the one after 100
    value = lambda: labels(u.r.shoot())[labels(u.r.shoot()).index("Velocity") + 1]
    u.select(2)
    seen = []
    for delta in (1, 1, -1, -1, 1, 1):
        u.jog(delta)
        seen.append(value())
    check(seen == ["Acc 100", "Acc 100", "100", "99", "100", "Acc 100"], "the jog: past 100 is the accent", str(seen))
    seen = []
    for _ in range(3):
        u.press(BUTTON[2])
        seen.append(value())
    check(seen == ["--", "100", "Acc 100"], "Velocity's button goes round through the accent", str(seen))
    seen = []
    for pad in (0, 10, 46, 47):
        u.pad(pad)
        seen.append(value())
    check(seen == ["--", "21", "98", "100"], "the pads, as CE's Volume column: none, 21 from none, 98, 100", str(seen))
    u.jog(-1)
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
    solo_and_mute(u, shot)
    numbers(u, shot)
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
    u.press(BUTTON[0], shift=True)               # a soloed row, the rest silent: the colours change per row
    f = shot("19b_steps_fullest_solo")
    print(f"    Steps at its fullest, a row soloed: {f.bytes} bytes")
    u.hold(FX1)
    f = shot("19c_steps_fullest_solo_held")
    print(f"    Steps at its fullest, a row soloed, a list held: {f.bytes} bytes")
    u.let_go(FX1)
    u.press(BUTTON[0], shift=True)
    for _ in range(8):
        u.press(UP)
    f = shot("19d_steps_fullest_all")
    print(f"    Steps at its fullest, on All: {f.bytes} bytes")
    u.to_page(BEAT)
    u.press(RIGHT, shift=True)                   # Show's 17-32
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


def solo_and_mute(u: TrUi, shot) -> None:
    """Shift on the Steps page: Row is Solo, Length is Mute, and each is drawn"""
    u.r.press(SHIFT)
    u.loops(6)
    f = shot("15b_steps_shift")
    names = labels(f)
    check("Solo" in names and "Mute" in names and names.count("Off") == 2 and "Row" not in names and "Length" not in names,
          "Shift held: Solo and Mute, both Off", str(names))
    u.r.release(SHIFT)
    u.loops(6)
    check({"Row", "Length"} <= set(labels(u.r.shoot())), "let go: Row and Length again")
    column, row = u.var("column"), u.var("rowAt")
    u.press(BUTTON[0], shift=True)
    f = shot("15c_steps_solo")
    check(u.var("soloRows") == 1 << row and "Solo" in f.strings() and any(t.startswith("Solo: CH") for t in f.strings()),
          "Shift + Row: CH soloed, said at the top and by its name", f"{u.var('soloRows')} {f.strings()[:24]}")
    check(u.var("column") == column, "the frame stays where it was")
    u.press(BUTTON[0], shift=True)
    u.press(BUTTON[1], shift=True)
    f = shot("15d_steps_mute")
    check(u.var("soloRows") == 0 and "Mute" in f.strings(), "Solo off, Shift + Length: CH muted", str(f.strings()[:24]))
    check(f.count_color(YELLOW, (4, 92, 72, 420)) == 0, "Mute under its name isn't yellow: it's the theme's red")
    u.press(BUTTON[1], shift=True)
    check("Mute" not in u.r.shoot().strings(), "and unmuted")


def numbers(u: TrUi, shot) -> None:
    """Lengths and steps are decimal, from 1, in each of Config's Numbering modes: like Fill's own values"""
    mode = u.m.addr("mtConfig") + NUMBERING
    was = u.m.r8(mode)
    length, strip, steps, head = "16", "1-16", ["1", "10", "11", "16"], "16 steps"
    for number, name in ((2, "Hexadecimal"), (0, "Decimal, steps from 0"), (1, "Decimal, steps from 1")):
        u.m.write(mode, bytes((number,)))
        u.to_page(BEAT)
        f = shot(f"15e_numbers_{number}_beat")
        beat = head in f.strings()
        u.to_page(STEPS)
        f = shot(f"15e_numbers_{number}_steps")
        row = [t for x, y, _, t, _ in sorted(f.texts, key=lambda t: t[0]) if abs(y - 83) <= 8 and 76 <= x < 795 and t
               and "-" not in t and not t.startswith("Rows")]
        got = [row[0], row[9], row[10], row[15]] if len(row) == 16 else row
        texts = labels(f)
        check(beat and got == steps and strip in f.strings() and f.strings().count(f"Len {length}") == 4
              and texts[texts.index("Length") + 1] == length and any(t.startswith("Rows ") and t.endswith(" of 8") for t in f.strings()),
              f"{name}: Length {length}, {strip}, {head}", f"{got}, {texts}, {f.strings()[:14]}")
        check(not too_wide(u, f), "  and it fits")
    u.m.write(mode, bytes((was,)))


def length_flow(axf: Path, source: Path, shots: Path) -> None:
    """The whole beat's Length, Show and Duplicate (the plan's 4.13), as a user goes through them"""
    from trtot_beats import P as READY
    with tempfile.TemporaryDirectory() as tmp:
        folder = next(f for f in projects.make_all(source, Path(tmp)) if f.name == "TT1 PERC")
        u = TrUi(axf, folder)
        check(u.start_project("TT1 PERC"), "TT1 PERC opens for Length")
    shot, s = shot_fn(u, shots), u.settings()
    untouched = pattern_steps(u)
    lengths = lambda: [u.m.r8(s + S_ROWS + r * ROW_SIZE + ROW_LENGTH) for r in range(8)]  # noqa: E731
    grid = lambda: bytes(u.m.read(s + S_STEP, 8 * 128))  # noqa: E731

    def value(name: str) -> str:
        t = labels(u.r.shoot())
        return t[t.index(name) + 1] if name in t else ""

    def tracks(beat_steps: dict, n: int) -> dict:
        """The steps with a note on each track, from the beat's own text: each row with hits on its own, from track 1"""
        hit = [r for r in beat_steps if set(beat_steps[r][:n]) != {"-"}]
        return {t + 1: [k for k in range(0x40) if beat_steps[r][k % n] != "-"] for t, r in enumerate(hit)}

    u.open_trtot()
    u.to_page(KIT)                               # every row on S1
    u.select(0)
    u.jog(-1)
    u.select(2)
    u.jog(1)
    u.to_page(BEAT)
    u.select(0)
    u.jog(3)                                     # House 3, 32 steps
    f = shot("50_house3")
    page_check(u, f, BEAT, (("Beat", "House 3"), ("Speed", "Normal"), ("Layout", "Own"), ("Length", "32"), ("Show", "1-16")))
    check({"32 steps", "1-16", "17-32", "Shift+Length: duplicate"} <= set(f.strings()), "House 3: 32 steps, two boxes, the hint",
          str(f.strings()))
    hats = lambda f: f.count_color(0xFFFFFF, (376, 260, 403, 300))  # noqa: E731  CH, the preview's second step
    first = hats(f)                              # House 3's second step has no closed hat, its 18th has
    house = grid()

    # Show: the jog, its button, the pads, Up and Down, and Shift + Left and Right
    seen = []
    u.select(4)
    for act in (lambda: u.jog(1), lambda: u.jog(1), lambda: u.press(BUTTON[4]), lambda: u.press(BUTTON[4]), lambda: u.pad(0),
                lambda: u.pad(1), lambda: u.pad(2), lambda: u.press(DOWN), lambda: u.press(UP),
                lambda: u.press(LEFT, shift=True), lambda: u.press(RIGHT, shift=True)):
        act()
        seen.append(value("Show"))
    a, b = "1-16", "17-32"
    check(seen == [b, b, a, b, a, b, b, a, b, a, b], "Show's jog, button, pads, Up and Down, Shift + Left and Right", str(seen))
    f = shot("51_house3_17_32")
    check(first == 0 and hats(f) > 50 and grid() == house and value("Beat") == "House 3",
          "steps 17-32 are drawn, and it's still House 3")
    at = [t for x, y, _, t, _ in f.texts if t.strip() and x >= 300 and y < 420]
    check(at.count("17-32") == 1, "the shown box says 17-32", str(at))

    # Length down to 16, by the jog; the pattern repeats the first 16 steps
    u.select(3)
    u.jog(-1)
    check(value("Length") == "31" and value("Beat") == "Custom", "one down: 31, and Beat says Custom")
    u.jog(-15)
    f = shot("52_house3_at_16")
    check(lengths() == [16] * 8 and {"16 steps", "Custom"} <= set(f.strings()) and value("Show") == "1-16",
          "down to 16: every row, and Show has only 1-16", f"{lengths()} {f.strings()}")
    names = ["KD", "SN", "CP", "RS", "CH", "OH", "RD", "SH"]
    steps = {r: READY["House 3"][1].get(r, "-" * 32) for r in names}
    want = tracks(steps, 16)
    got = {t: [n[0] for n in v] for t, v in pattern_steps(u).items()}
    check(got == want, "the pattern: House 3's first 16 steps over and over", f"{got}, want {want}")
    u.jog(16)
    check(lengths() == [32] * 8 and grid() == house, "back up to 32: steps 17-32 are there again")
    seen = []
    for act in (lambda: u.press(DOWN), lambda: u.press(UP), lambda: u.pad(3), lambda: u.pad(31), lambda: u.press(BUTTON[3]),
                lambda: u.jog(-5), lambda: u.pad(47), lambda: u.pad(7)):
        act()
        seen.append(value("Length"))
    check(seen == ["31", "32", "16", "128", "1", "1", "1", "32"], "Length's Up and Down, pads, button and ends", str(seen))

    # Duplicate on the Beat page: House 1's 16 to 32
    u.select(0)
    u.jog(-100)
    u.jog(1)
    check(value("Length") == "16" and value("Show") == "1-16", "House 1 brings its 16")
    u.select(3)
    before = {t: [n[:3] for n in v] for t, v in pattern_steps(u).items()}
    u.r.press(SHIFT)
    u.loops(6)
    f = shot("53_shift_duplicate")
    check(value("Duplicate") == "Beat" and "Length" not in labels(f), "Shift held: Duplicate, Beat", str(labels(f)))
    u.jog(3)
    u.pad(9)
    check(lengths() == [16] * 8, "with Shift held the jog and the pads leave Length", str(lengths()))
    u.r.release(SHIFT)
    u.loops(6)
    u.press(BUTTON[3], shift=True)
    f = shot("54_duplicated")
    g = grid()
    check(lengths() == [32] * 8 and all(g[r * 128 + 16:r * 128 + 32] == g[r * 128:r * 128 + 16] for r in range(8)),
          "Duplicate: 32 steps, 17-32 a copy of 1-16", str(lengths()))
    check(value("Length") == "32" and value("Show") == "17-32" and value("Beat") == "Custom", "it shows the copy",
          str(labels(f)))
    check({t: [n[:3] for n in v] for t, v in pattern_steps(u).items()} == before, "and the pattern plays the same")
    u.press(BUTTON[3], shift=True)
    check(value("Length") == "64" and value("Show") == "33-48", "again: 64")
    u.press(BUTTON[3], shift=True)
    check(value("Length") == "128" and value("Show") == "65-80", "again: 128")
    f = shot("55_128_steps")
    check({"1-16", "113-128"} <= set(f.strings()), "eight boxes", str(f.strings()))
    boxes = sorted((x, t) for x, y, _, t, _ in f.texts if x >= 300 and abs(y - 96) <= 8 and "-" in t)
    check(len(boxes) == 8 and all(p[0] + 7.3 * len(p[1]) <= q[0] for p, q in zip(boxes, boxes[1:])), "none over the next", str(boxes))
    g = grid()
    u.r.press(SHIFT)
    u.loops(6)
    f = shot("56_too_long")
    color = next((c for x, y, _, t, c in f.texts if t == "Duplicate"), None)
    u.r.release(SHIFT)
    u.loops(6)
    check(color == rgb(ui.read_theme("themeDefault"), "inactiveLabelsColors", 0), "at 128 Duplicate is gray", str(color))
    u.press(BUTTON[3], shift=True)
    check(lengths() == [128] * 8 and grid() == g, "and does nothing")

    # The Steps page: All above row 1; rows of 32, 16 and 12
    u.pad(7)                                     # Length 32
    u.to_page(STEPS)
    u.select(1)
    check(u.var("allRows") == 0 and value("Row") == "KD", "the Steps page opens on a row")
    for row, down in ((2, 2), (3, 1)):
        for _ in range(down):
            u.press(DOWN)
        u.pad(row and {2: 3, 3: 2}[row])
    check(lengths() == [32, 32, 16, 12, 32, 32, 32, 32], "CP at 16 and RS at 12", str(lengths()))
    for _ in range(3):
        u.press(UP)
    check(u.var("allRows") == 0, "Up to row 1")
    u.press(UP)
    f = shot("57_all")
    page_check(u, f, STEPS, (("Row", "All"), ("Length", "32"), ("Velocity", "--"), ("Fx 1", "----"), ("Fx 2", "----")))
    check("Length: the whole beat   Shift+Length: duplicate" in f.strings() and "All" in f.strings(), "the hint, and All's box",
          str(f.strings()[:12]))
    red = rgb(ui.read_theme("themeDefault"), "frameColors", 0)
    check(f.count_color(red, (2, 60, 76, 92)) > 100 and f.count_color(red, GRID) == 0, "the red frame is on All, on no step")
    u.press(UP)
    check(u.var("allRows") == 1, "Up again stays on All")
    kept, table = grid(), []
    for to in (31, 16, 14, 32, 64):
        u.jog(to - max(lengths()))
        table.append((value("Length"), lengths()[:4]))
    check(table == [("31", [31, 31, 16, 12]), ("16", [16, 16, 16, 12]), ("14", [14, 14, 14, 12]), ("32", [32, 32, 16, 12]),
                    ("64", [64, 64, 16, 12])], "Length on All: the longest rows follow, CP and RS keep theirs", str(table))
    u.jog(-32)
    fx = bytes(u.m.read(s + S_FX, 8 * 512))
    accents = bytes(u.m.read(s + S_ACCENT, 8 * 16))
    for column in (2, 3, 4):                     # nothing for a step here
        u.select(column)
        u.jog(3)
        u.pad(20)
        u.press(BUTTON[column])
        u.hold(BUTTON[column])
        check(u.var("heldOpen") == 0, f"button {column + 1} held on All opens no list")
        u.let_go(BUTTON[column])
    for key in (FX1, FX2):
        u.hold(key)
        check(u.var("heldOpen") == 0, "an FX key held on All opens no list")
        u.let_go(key)
    u.press(NOTE)
    u.press(NOTE, shift=True)
    u.press(DELETE)
    u.press(BUTTON[0], shift=True)
    check(grid() == kept and bytes(u.m.read(s + S_FX, 8 * 512)) == fx and bytes(u.m.read(s + S_ACCENT, 8 * 16)) == accents
          and u.var("soloRows") == 0 and lengths()[:4] == [32, 32, 16, 12],
          "Velocity, the FX, Note, Delete and Shift + Row do nothing on All")
    u.press(RIGHT)
    check(u.var("stepAt") // 16 == 1, "Right on All: the next 16 steps", str(u.var("stepAt")))
    u.press(LEFT)
    u.select(1)
    before = {t: [n[:3] for n in v] for t, v in pattern_steps(u).items()}
    u.press(BUTTON[1], shift=True)
    f = shot("58_all_duplicated")
    check(lengths()[:4] == [64, 64, 16, 12] and u.var("stepAt") == 32 and "33-48" in f.strings(),
          "Duplicate on All: 64, CP and RS as they were, at step 33", f"{lengths()} {u.var('stepAt')}")
    check({t: [n[:3] for n in v] for t, v in pattern_steps(u).items()} == before, "the pattern plays the same")
    u.press(DOWN)
    check(u.var("allRows") == 0 and value("Row") == "KD", "Down: back on row 1")
    u.press(BUTTON[1], shift=True)
    check(u.m.r8(s + S_ROWS + ROW_LENGTH + 4) == 1 and lengths()[0] == 64, "on a row Shift + Length is Mute")
    u.press(BUTTON[1], shift=True)
    u.select(0)
    seen = []
    for act in (lambda: u.pad(0), lambda: u.pad(8), lambda: u.press(BUTTON[0]), lambda: u.press(BUTTON[0]), lambda: u.jog(-1)):
        act()
        seen.append(value("Row"))
    check(seen == ["All", "SH", "All", "KD", "All"], "Row's pads, button and jog have All first", str(seen))
    f = shot("59_all_from_row_8")
    check("Rows 1-4 of 8" in f.strings(), "All shows the first rows")

    # Fill keeps it; opened again, a row on All's Length follows and the shorter ones don't. Cancel puts the steps back
    u.to_page(BEAT)
    u.select(3)
    u.pad(3)                                     # 16: CP is as long as the beat now
    u.press(BUTTON[7])
    filled = pattern_steps(u)
    check(u.var("opened") == 0 and filled != untouched, "Fill")
    u.open_trtot()
    check(lengths()[:4] == [16, 16, 16, 12] and value("Length") == "16", "opened again: 16, RS 12", str(lengths()))
    u.select(3)
    u.pad(7)
    check(lengths()[:4] == [32, 32, 32, 12], "CP, cut to the beat's length before, follows it now", str(lengths()))
    u.press(BUTTON[6])
    check(pattern_steps(u) == filled, "Cancel puts the steps back")


def rgb(t: dict, role: str, i: int | None = None) -> int:
    c = t[role] if i is None else t[role][i]
    return int(c[1:], 16) if c.startswith("#") else 0


def themes(axf: Path, source: Path, shots: Path) -> None:
    """Every color TR T0T draws with is the theme's: CE's three built-in ones, read from Themes.cpp"""
    with tempfile.TemporaryDirectory() as tmp:
        folder = next(f for f in projects.make_all(source, Path(tmp)) if f.name == "TT1 PERC")
        u = TrUi(axf, folder)
        check(u.start_project("TT1 PERC"), "TT1 PERC opens for the themes")
    shot = shot_fn(u, shots)
    apply = u.m.addr("_ZN12ThemeManager10applyThemeEh")
    for index, name in ((1, "themeWhiteout"), (2, "themeAnniversary"), (0, "themeDefault")):
        t = ui.read_theme(name)
        u.m.call(apply, index, max_insns=300_000_000)
        u.press(SONG)                        # CE's lists take their colors when their screen is made
        u.loops(6)
        u.press(PATTERN)
        u.loops(6)
        u.open_trtot()
        u.to_page(BEAT)
        u.select(0)
        u.jog(-100)
        u.jog(1)                             # House 1
        f = shot(f"40_{name}_beat")
        panel, other, beat = rgb(t, "activeBarColors", 4), rgb(t, "patternTrackerColors", 11), rgb(t, "patternTrackerColors", 12)
        check(f.pixel(310, 390) == panel == f.pixel(780, 80), f"{name}, Beat: the preview's panel is a bar's",
              f"{f.pixel(310, 390):06X}, want {panel:06X}")
        dots = {f.pixel(x, 463) for x in range(520, 581)}
        check({rgb(t, "moreButtonColors", 2), rgb(t, "moreButtonColors", 3)} <= dots, "  the dots are More's",
              str([hex(c) for c in dots]))
        u.to_page(STEPS)
        f = shot(f"40_{name}_steps")
        cells = [f.pixel(76 + i * 45 + 2, 96) for i in (1, 5, 9, 13)]
        check(cells == [beat, other, beat, other] and beat != other, "  Steps: the cells are the pattern's rows, in turn by 4",
              str([hex(c) for c in cells]))
        colors = {text: color for _, _, _, text, color in f.texts}
        check(colors.get("Note, or Velocity past 100: accent   Shift+Note: mute") == rgb(t, "topBarLabelColors", 0)
              and colors.get("Rows 1-4 of 8") == rgb(t, "activeLabelsColors", 0), "  the hint is the title's color",
              str(colors.get("Rows 1-4 of 8")))
        check(f.count_color(rgb(t, "activeBarColors", 0), GRID) > 1000, "  the hits are a bar's level")
        u.press(BUTTON[0], shift=True)
        f = shot(f"40_{name}_solo")
        yellow = rgb(t, "yellow")
        line = next(((x, text, color) for x, y, _, text, color in f.texts if text.startswith("Solo: ") and y < 56), None)
        check(line is not None and line[2] == 0 and f.count_color(yellow, (400, 30, 800, 54)) > 1000,
              "  the Solo line is black on yellow", str(line))
        u.press(BUTTON[0], shift=True)
        u.to_page(KIT)
        f = shot(f"40_{name}_kit")
        kit = u.var("kitAt")
        at = 58 + 34 + kit * 36 + 4
        check(f.pixel(700, at) == int(ui.Roles(t).line[1:], 16) and f.pixel(700, at + 72) == panel,
              "  Kit: the row's line, on the panel", f"{f.pixel(700, at):06X}, {f.pixel(700, at + 72):06X}")
        frame = [x for x in range(0, 500) if f.pixel(x, 440) == rgb(t, "frameColors", 0)]
        want = 100 * u.var("column") + 1
        check(bool(frame) and abs(frame[0] - want) <= 1, "  the red frame starts where CE's does", f"{frame[:4]}, want {want}")
        u.press(BUTTON[6])


def every_theme(axf: Path, source: Path, shots: Path) -> None:
    """Hits, accents, the hits past a row's length and the Kit page's row show on CE's three themes and on every theme
    of its card, as drawn. On Monokai, Retro and Cyberpunk2077 the Kit page's row was its text's own color, and most
    of the card's themes hid the hits past a row's length (2026-12-23)."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = next(f for f in projects.make_all(source, Path(tmp)) if f.name == "TT1 PERC")
        u = TrUi(axf, folder)
        check(u.start_project("TT1 PERC"), "TT1 PERC opens for the card's themes")
    shot, m = shot_fn(u, shots), u.m
    files = sorted((Path(__file__).resolve().parents[2] / "sd-card/System/Themes").glob("*.json"))
    u.r.sd.dirs.add("/System/Themes")
    for f in files:
        u.r.sd.files[f"/System/Themes/{f.name}"] = f.read_bytes()
    m.call(m.addr("_ZN12ThemeManager10scanThemesEv"), max_insns=300_000_000)
    count = m.call(m.addr("_ZN12ThemeManager13getThemeCountEv")) & 0xFF
    names = m.call(m.addr("_ZN12ThemeManager13getThemeNamesEv"))
    check(len(files) > 0 and count == 3 + len(files), "CE finds every theme on its card", f"{count}, {len(files)} files")
    u.open_trtot()
    u.to_page(STEPS)
    u.select(1)
    u.pad(1)                                 # the row's 8 steps: 9 to 16 repeat them
    for step in (1, 2):                      # a hit on step 1, an accent on step 2
        while u.r.shoot() and "--" not in (v := labels(u.r.shoot()))[v.index("Velocity") + 1]:
            u.press(DELETE)
        for _ in range(step):
            u.press(NOTE)
        u.press(RIGHT)
    for index in range(count):
        name = m.cstr(m.r32(names + 4 * index))
        done = m.call(m.addr("_ZN12ThemeManager10applyThemeEh"), index, max_insns=300_000_000) & 0xFF
        u.to_page(STEPS)
        f = shot(f"41_{index:02}_{name}_steps")
        foot = 92 + 74 - 8                   # inside a bar, at its foot
        at = [f.pixel(76 + i * 45 + 20, foot) for i in (0, 1, 8, 9)]
        cells = [f.pixel(76 + i * 45 + 1, 96) for i in (0, 1, 8, 9)]
        apart = sum(abs((at[0] >> k & 0xFF) - (at[1] >> k & 0xFF)) for k in (0, 8, 16))
        check(done == 1 and min(contrast(a, c) for a, c in zip(at[:2], cells)) > 2 and apart > 130,
              f"{name}: a hit and an accent show, and not as the same", f"{at[0]:06X}, {at[1]:06X} on {cells[0]:06X}")
        check(min(contrast(a, c) for a, c in zip(at[2:], cells[2:])) > 1.25 and at[2] != at[0],
              "  past the row's length they show, not as hits", f"{at[2]:06X} on {cells[2]:06X}")
        u.to_page(KIT)
        f = shot(f"41_{index:02}_{name}_kit")
        y = 58 + 34 + u.var("kitAt") * 36
        line, panel = f.pixel(700, y + 4), f.pixel(700, y + 76)
        own = [(text, c) for x, ty, _, text, c in f.texts if y <= ty < y + 33 and text.strip() and x < 795]
        faint = {text: f"{c:06X}" for text, c in own if contrast(c, line) <= 2}
        check(len(own) >= 5 and not faint and line != panel, "  Kit: the row stands out, and all its texts show",
              f"{faint} on {line:06X}; {len(own)} texts, panel {panel:06X}")
    u.press(BUTTON[6])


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
    check(f.strings().count("S1 PERC") == 9, "Load puts the saved kit back: 8 rows, and All shows the one they share", str(f.strings()[-60:]))

    # the saved beat in the Beat list, after the ready-made ones
    u.to_page(BEAT)
    u.select(0)
    u.jog(100)
    f = shot("34_beat_saved")
    check("tt beat" in labels(f), "the Beat list ends with the saved beat", str(labels(f)))

    # a file gone from the card, then a card with no room: CE's words for it
    kept = bytes(u.r.sd.files["Mods/TR T0T/Kits/tt kit one.ttk"])
    u.to_page(LIBRARY)
    u.select(0)
    u.jog(-1)
    u.select(1)
    del u.r.sd.files["Mods/TR T0T/Kits/tt kit one.ttk"]
    u.press(BUTTON[2])
    u.loops(20)
    f = shot("34b_library_load_failed")
    check("Load failed" in f.strings(), "a file that's gone: Load failed", str(f.strings()[-12:]))
    u.r.sd.files["Mods/TR T0T/Kits/tt kit one.ttk"] = kept
    u.loops(1200)                              # the message goes, then the page reads the card again
    u.m.call(u.m.addr("_ZN4mods5trtot11cardChangedEv"))
    u.loops(20)
    u.r.sd.full = True
    u.press(BUTTON[3])
    u.type_name("tt no room")
    u.press(BUTTON[7])
    u.loops(20)
    f = shot("34c_library_save_failed")
    u.r.sd.full = False
    check("Save failed" in f.strings() and u.library() == ["Beats/tt beat.ttb", "Kits/tt kit one.ttk"],
          "a full card: Save failed, and no file is left of it", f"{f.strings()[-12:]}, {u.library()}")
    u.loops(1200)

    # Delete asks as CE does, Cancel keeps it and Delete deletes
    u.to_page(LIBRARY)
    u.select(0)
    u.jog(-1)
    u.select(1)
    u.press(DELETE)
    f = shot("35_library_delete")
    check("Do you want to delete file:" in f.strings() and '"tt kit one"?' in f.strings()
          and sorted(labels(f)) == ["Cancel", "Delete"], "Delete asks, with the name in quotes, Cancel and Delete",
          f"{f.strings()[-12:]}, {labels(f)}")
    lit = ui.read_theme("themeDefault")["highlightedButtonLabelsColors"][1]
    check(f.pixel(615, 430) == int(lit[1:], 16) == f.pixel(715, 430), "the two buttons lit as CE's", hex(f.pixel(615, 430)))
    u.press(BUTTON[6])
    u.loops(4)
    check(u.library() == ["Beats/tt beat.ttb", "Kits/tt kit one.ttk"] and "More" in labels(u.r.shoot()), "Cancel keeps it")
    u.press(DELETE)
    u.press(BUTTON[7])
    u.loops(40)
    check(u.library() == ["Beats/tt beat.ttb"], "Delete deletes the kit", str(u.library()))


# each boots its own unit, so run_tests.py runs them side by side
PARTS = {"page4": buttons_page4, "main": main_flow, "themes": themes, "card": every_theme, "length": length_flow}


def run(axf: Path, source: Path, out: Path, parts: list[str]) -> None:
    print(f"-- {axf.name} --")
    shots = out / axf.stem
    shots.mkdir(parents=True, exist_ok=True)
    for part in parts:
        PARTS[part](axf, source, shots)


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    args = sys.argv[1:]
    parts = list(PARTS)
    if "--parts" in args:
        at = args.index("--parts")
        parts = args[at + 1].split(",")
        del args[at:at + 2]
    out = Path(args[2]) if len(args) > 2 else Path(__file__).resolve().parents[2] / "build" / "test_out" / "trtot_screens"
    run(Path(args[0]), Path(args[1]), out, parts)
    print(f"{failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

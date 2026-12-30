# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The TR T0T mod's mockups (docs/mods/trtot.md; the plan is docs/mt/TRTOT_PLAN.md). The layout is the
firmware's, checked against the frames test_trtot_screen.py saves.

TR T0T's pages are CE's Fill popup, as Arp Fill's are (core/interface/patternEditor/gPatternEdit.cpp:
showFillPopup, initDisplayControls; core/mods/arpfillCe.cpp): the title label at y 28, the columns' lists at
y 58, h 364, the bottom labels, More / Cancel / Fill on buttons 5-7. The Steps and Kit pages and the Beat
page's preview are one control of the mod's own. The held lists are CE's step popup (InterfacePopups), as on
Arp Fill's Rhythm page. After Fill, CE's Pattern screen (patternscreen.py).

The PERC voices' names are the engine's section names as the Tracker+ host shows them
(synth/source/synths/PsynLoader.cpp shifts them up an octave): drawn as values, since they come from the card.

    python tools/docs/mockups_trtot.py
"""
from __future__ import annotations

from cethemes import ORIGINAL, Roles
from mockups_arpfill import (CHANCE, FX_LONG, FX_ROW, FX_SHORT, LIST_H, LIST_Y, MACRO_A, ROLL, SAMPLES, clist,
                             column_x, config_screen, cover, frame_column, fx_text, label)
from mockups_synths import write
import trtot_model as model
from trtot_beats import FX as READY_FX, P as READY
from patternscreen import CURSOR_ROW, OFFSET, POS_Y, STEP_H, TRACK_W, Pattern, Step, pattern_screen
from svgscreen import (BLACK, COL, GREEN, GREY_08, GREY_0A, GREY_12, GREY_22, GREY_33, GREY_57, GREY_77, GREY_90,
                       RED, WHITE, Screen, text_width)

NAME = "TR T0T"
HUMANIZE_HINT = "Humanize: how far hits land from their step, early or late"
PAGES = ["Beat", "Steps", "Kit", "Library"]
R = Roles(ORIGINAL)                    # the default theme's color for each part
MORE = ORIGINAL["moreButtonColors"]

# ---- the example kit and beat --------------------------------------------------------------------------
# The default kit (the names the ready-made beats use most) on Synth 1 with PERC. A row: its two-letter name,
# the full name, the instrument as the Kit page shows it, as the pattern shows it, the sound, the note written,
# and the accent sound. PERC's notes go in pairs (CE's isSynthPercSectionBegin, fIinstrEdit.cpp): kick C5-C#5,
# snare D5-D#5, closed hat E5-F5, open hat F#5-G5, cymbal G#5-A5, perc A#5-B5. Which of a pair is the harder
# hit isn't known (the plan's D5): here the second is the accent.
PERC_KIT = [
    ("KD", "Kick", "S1 PERC", "S1", "Kick C5", "C5", "Kick C#5"),
    ("SN", "Snare", "S1 PERC", "S1", "Snare D5", "D5", "Snare D#5"),
    ("CP", "Clap", "S1 PERC", "S1", "Perc A#5", "A#5", "Perc B5"),
    ("RS", "Rimshot", "S1 PERC", "S1", "Perc B5", "B5", "--"),
    ("CH", "Closed hat", "S1 PERC", "S1", "C.hat E5", "E5", "C.hat F5"),
    ("OH", "Open hat", "S1 PERC", "S1", "O.hat F#5", "F#5", "O.hat G5"),
    ("RD", "Ride", "S1 PERC", "S1", "Cymbal A5", "A5", "--"),
    ("SH", "Shaker", "S1 PERC", "S1", "Perc A#5", "A#5", "--"),
]
NAMES = ["KD Kick", "SN Snare", "CP Clap", "RS Rimshot", "CH Closed hat", "OH Open hat", "LT Low tom",
         "MT Mid tom", "HT High tom", "CY Crash", "RD Ride", "CB Cowbell", "SH Shaker", "PC Perc"]

# The Custom beat of the Steps pages: A accent (100, and the row's accent sound), X 100, x 70, g 40 (velocity),
# - nothing. Lengths differ per row; past a row's length its steps repeat (grey on the Steps page).
VEL = {"A": 100, "X": 100, "x": 70, "g": 40}
BEAT = {
    "KD": "A---X---X---X---A---X---X--xX---",
    "SN": "----X-------A-------X-------A-gx",
    "CP": "------------X--x",
    "RS": "--x---x-x--x",
    "CH": "X-x-X-x-X-x-X-xg",
    "OH": "--X---X---X---X-",
    "RD": "x---x---x---x---x---x---x---x---",
    "SH": "------------------------x-X-----",
}
MUTED = {("RD", 28)}                             # Shift + Note on RD's step 29: kept, not filled
STEP_FX = {("RS", 6): [(CHANCE, 50)], ("SH", 26): [(ROLL, 4)]}
STEP_FX2: dict = {}                              # as STEP_FX, in Fx 2: a ready-made beat's
ROW_ORDER = [r[0] for r in PERC_KIT]


def ready(name: str) -> None:
    """The Steps pages' beat is this ready-made one from here on"""
    length, lanes = READY[name]
    BEAT.update({row: lanes.get(row, "-" * length) for row in ROW_ORDER})
    MUTED.clear()
    STEP_FX.clear()
    STEP_FX2.update({(row, i - 1): [fx] for row, steps in READY_FX.get(name, {}).items() for i, fx in steps.items()})


def accent(row: str, n: int) -> bool:
    return BEAT[row][n % len(BEAT[row])] == "A"


def hits(row: str) -> list[int]:
    return [VEL.get(c, 0) for c in BEAT[row]]


# ---- the popup frame, as Arp Fill's ---------------------------------------------------------------------
def popup(title: str, page: str, hint: str = "") -> Screen:
    s = Screen(title)
    s.title_bar("Pattern 1", "")
    s.song_timer(pattern=1, step=1)
    s.rect(0, 32, 800, 389, BLACK)
    s.rect(0, 28, 799, 27, GREY_08)
    s.text(4, 28 + 13, f" {NAME}: {page}", 4, WHITE)
    if hint:
        s.text(792, 41, hint, 1, R.hint, "end")
    s.bottom_bar()
    return s


def warning(s: Screen, text: str) -> None:
    """The Solo line and the Kit page's warning: black on yellow, at the title's right"""
    w = text_width(text, 1)
    s.rect(792 - w - 8, 32, w + 14, 19, R.yellow)
    s.text(792, 41, text, 1, BLACK, "end", kind="val")


def common_buttons(s: Screen, page: str) -> None:
    s.button(5, "More", "", 1)
    n = len(PAGES)
    for d in range(n):
        cx = COL * 5 + COL / 2 - 6.5 * (n - 1) + 13 * d
        s.parts.append(f'<circle cx="{cx:g}" cy="463" r="3" fill="{MORE[2] if d == PAGES.index(page) else MORE[3]}"/>')
    label(s, 6, "Cancel")
    label(s, 7, "Fill")


def mark_page(s: Screen) -> None:
    s.mark(2, 30, 796, 23)
    s.mark(2, LIST_Y, 796, LIST_H)
    s.mark(2, 427, 796, 50)


def held_list(s: Screen, name: str, rows: list[str], at: int, lines: int = 14) -> None:
    """CE's step popup at the right (showInstrumentsPopup's place), as Arp Fill's held lists"""
    high = 27 * lines + 12
    start = max(0, min(at - lines // 2, len(rows) - lines))
    s.rect(601, 0, 199, 480, GREY_0A)
    s.rect(601, 0, 199, 28, WHITE)
    s.text(620, 14, name, 4, BLACK)
    boxes = s.new_list(601, 30, 198, high, [""] * len(rows), selected=at, lines=lines, start=start)
    for n, (_, by, _, bh) in enumerate(boxes):
        s.text(613, by + bh / 2, rows[start + n], 1, WHITE, kind="val")
    s.mark(604, 3, 192, high + 30)
    s.mark(2, 427, 596, 50)


# ---- page 4 of the Pattern screen's buttons ----------------------------------------------------------------
def button_screen() -> Screen:
    p = Pattern(length=64)
    s = pattern_screen(f"{NAME}: the button", p, cursor_step=CURSOR_ROW, cursor_track=0, column=0)
    s.bottom_bar(255)
    s.button(0, NAME)
    s.line(COL / 2 - 40, 474, COL / 2 + 40, 474, RED, 0.5)
    s.button(7, "More", "", 1)
    for d in range(4):
        cx = COL * 7 + COL / 2 - 19.5 + 13 * d
        s.parts.append(f'<circle cx="{cx:g}" cy="463" r="3" fill="{GREY_77 if d == 3 else GREY_22}"/>')
    s.mark(3, 428, COL - 6, 48)
    s.mark(COL * 7 + 20, 455, 60, 16)
    return s


# ---- the Beat page -----------------------------------------------------------------------------------------
BEATS = ["Custom"] + list(READY)       # tools/docs/trtot_beats.py, in its order
SPEEDS = ["Normal", "Half", "Quarter", "Triplet", "Half trip"]
LAYOUTS = ["Own tracks", "Fewest"]
HOUSE = READY["House 1"][1]
DUPLICATE = "Shift+Length: duplicate"   # the hint on Beat, and on the Steps page's All


def beat_length(beat: dict[str, str]) -> int:
    return max(len(v) for v in beat.values())


def box_text(page: int) -> str:
    return f"{page * 16 + 1}-{page * 16 + 16}"


def preview(s: Screen, beat: dict[str, str], name: str, speed: str, page: int = 0, mark: bool = True) -> None:
    """The mod's control on the Beat page: the 16 steps Show says, as the Steps page shows them"""
    x0, y0, w = column_x(3), LIST_Y, COL * 5 - 3
    s.cover(x0, y0, w, LIST_H, R.panel)
    length = beat_length(beat)
    stretch = {"Normal": 1, "Half": 2, "Quarter": 4}.get(speed)
    s.text(x0 + 12, y0 + 14, name, 4, R.text, kind="val")
    fills = f"{length} steps" if stretch == 1 else f"{length} steps, filled over {length * stretch}"
    s.text(x0 + w - 12, y0 + 14, fills, 1, R.small, "end", kind="val")
    cell = (w - 60) / 16
    for p in range((length + 15) // 16):
        s.rect(x0 + 48 + p * 90, y0 + 30, 86, 16, R.repeat if p == page else R.beat)
        s.text(x0 + 54 + p * 90, y0 + 38, box_text(p), 5, R.text if p == page else R.number, kind="val")
    for r, row in enumerate(ROW_ORDER):
        y = y0 + 54 + r * 38
        steps = beat.get(row, "-" * length)
        s.text(x0 + 12, y + 14, row, 3, R.text if row in beat else R.off, kind="val")
        for i in range(16):
            x = x0 + 48 + i * cell
            s.rect(x, y, cell - 3, 30, R.beat if (i // 4) % 2 == 0 else R.cell)
            n = page * 16 + i
            v = VEL.get(steps[n % len(steps)], 0)
            if v:
                h = 26 * v // 100
                s.rect(x + 2, y + 28 - h, cell - 7, h, R.repeat if n >= len(steps) else R.hit)
    if mark:
        s.mark(x0 + 2, y0 + 2, w - 4, LIST_H - 4)


def beat_page(title: str, framed: int, speed: str = "Normal", layout: str = "Own tracks", name: str = "House 1",
              beat: dict[str, str] | None = None, page: int = 0, shift: bool = False, news: bool = False) -> Screen:
    """page: the 16 steps shown. shift: the key held, so Length reads Duplicate. news: only Length, Show and the boxes marked"""
    beat = beat or READY[name][1]
    s = popup(title, "Beat", DUPLICATE)
    clist(s, 0, BEATS, BEATS.index(name), kind="val")
    clist(s, 1, SPEEDS, SPEEDS.index(speed))
    clist(s, 2, LAYOUTS, LAYOUTS.index(layout), width=1)
    preview(s, beat, name, speed, page, not news)
    label(s, 0, "Beat", name)
    label(s, 1, "Speed", speed, kind2="lbl")
    label(s, 2, "Layout", "Own" if layout == "Own tracks" else "Fewest", kind2="lbl")
    if shift:
        label(s, 3, "Duplicate", "Beat", kind2="lbl")
    else:
        label(s, 3, "Length", str(beat_length(beat)))
    label(s, 4, "Show", box_text(page))
    common_buttons(s, "Beat")
    if framed < 3:
        frame_column(s, framed)
    else:
        s.frame(column_x(framed), 423, COL - 3, 55)
    if news:
        s.mark(COL * 3 + 4, 430, COL * 2 - 8, 44, pad=0)
        s.mark(column_x(3) + 44, LIST_Y + 27, (beat_length(beat) + 15) // 16 * 90 + 4, 22, pad=0)
        s.mark(560, 31, 238, 22, pad=0)
    else:
        mark_page(s)
    return s


# ---- the Steps page ----------------------------------------------------------------------------------------
LANE_X, CELL_W = 76, 45
STRIP_Y, NUM_Y, LANE_Y, LANE_H = 58, 82, 92, 82


def steps_page(title: str, first_row: int, page: int, cursor: tuple[str, int], framed: int,
               held: bool = False, shift: bool = False, solo: str = "", mute: str = "", on_all: bool = False,
               percent: dict[str, int] | None = None) -> Screen:
    """shift: the key held, so Row, Length and Velocity read Solo, Mute and Humanize. solo, mute: that row, or none.
    on_all: the cursor on All, `cursor` not on a shown row. percent: each row's Humanize, with the column on it"""
    s = popup(title, "Steps", HUMANIZE_HINT if percent else f"Length: the whole beat   {DUPLICATE}" if on_all else "" if held or solo
              else "Solo: only to listen   Mute: left out by Fill   Humanize: timing" if shift
              else "Note, or Velocity past 100: accent   Shift+Note: mute")
    if solo:
        warning(s, f"Solo: {solo}" + ("   Shift+Row: off" if cursor[0] == solo else ""))
    s.cover(1, LIST_Y, 797, LIST_H, R.panel)
    longest = max(len(v) for v in BEAT.values())
    pages = (longest + 15) // 16
    s.rect(4, STRIP_Y + 4, 68, 26, R.beat if on_all else R.cell)      # All, above row 1
    s.text(10, STRIP_Y + 17, "All", 3, R.text if on_all else R.small)
    s.text(69, STRIP_Y + 17, str(longest), 5, R.small, "end", kind="val")
    if on_all:
        s.frame(3, STRIP_Y + 3, 70, 28)
    # the strip: a box a page of 16 steps, the shown one lit; which rows are shown at the right
    for p in range(pages):
        x = LANE_X + p * 90
        s.rect(x, STRIP_Y + 4, 86, 16, R.repeat if p == page else R.beat)
        s.text(x + 6, STRIP_Y + 12, f"{p * 16 + 1}-{p * 16 + 16}", 5, R.text if p == page else R.number, kind="val")
    s.text(792, STRIP_Y + 12, f"Rows {first_row + 1}-{first_row + 4} of {len(ROW_ORDER)}", 5, R.small, "end",
           kind="val")
    cut = 12 if held else 16                     # the held list covers the last four steps
    for i in range(cut):
        s.text(LANE_X + i * CELL_W + (CELL_W - 3) / 2, NUM_Y + 1, str(page * 16 + i + 1), 5,
               R.small if i % 4 == 0 else R.number, "middle", kind="val")
    for k in range(4):
        r = first_row + k
        row = ROW_ORDER[r]
        name, full, inst = PERC_KIT[r][0], PERC_KIT[r][1], PERC_KIT[r][3]
        y = LANE_Y + k * LANE_H
        on_cursor = row == cursor[0]
        alone = row == solo
        silent = not alone if solo else row == mute
        s.rect(4, y, 68, LANE_H - 6, R.yellow if alone else R.beat if on_cursor else R.cell)
        s.text(10, y + 16, name, 4, BLACK if alone else R.off if silent else R.text if on_cursor else R.small,
               kind="val")
        if alone:
            s.text(10, y + 38, "Solo", 5, BLACK)
        elif row == mute:
            s.text(10, y + 38, "Mute", 5, RED)
        else:
            s.text(10, y + 38, inst, 5, R.small, kind="val")
        if percent and percent[row]:             # nothing at 0 %
            s.text(69, y + 16, f"{percent[row]} %", 5, BLACK if alone else R.small, "end", kind="val")
            s.mark(31, y + 7, 40, 18, pad=0)
        s.text(10, y + 56, f"Len {len(BEAT[row])}", 5, BLACK if alone else R.small, kind="val")
        vel = hits(row)
        length = len(vel)
        for i in range(cut):
            n = page * 16 + i
            x = LANE_X + i * CELL_W
            ch = LANE_H - 6
            s.rect(x, y, CELL_W - 3, ch, R.beat if (n // 4) % 2 == 0 else R.cell)
            past = n >= length or silent
            v = vel[n % length]
            muted = (row, n % length) in MUTED
            fxs = STEP_FX.get((row, n % length), [])
            if v:
                h = (ch - 22) * v // 100
                if muted:
                    s.outline(x + 4.5, y + ch - h - 3.5, CELL_W - 12, h, R.small)
                elif accent(row, n):             # an accent: its bar yellow
                    s.rect(x + 4, y + ch - h - 4, CELL_W - 11, h, R.repeat if past else R.accent)
                else:
                    s.rect(x + 4, y + ch - h - 4, CELL_W - 11, h, R.repeat if past else R.hit)
            fxs = fxs + STEP_FX2.get((row, n % length), [])
            for j, (t, _) in enumerate(fxs):
                letter = FX_LONG[FX_SHORT.index(FX_ROW[t])][0]
                s.text(x + 5 + 12 * j, y + 9, letter, 5, R.off if past else R.small, kind="val")
            if on_cursor and n == cursor[1]:
                s.frame(x - 2, y - 2, CELL_W + 1, ch + 4)
    # which row is shown, of all: a scroll bar at the right edge
    s.rect(794, LANE_Y, 3, 4 * LANE_H - 6, R.track)
    s.rect(794.5, LANE_Y + (4 * LANE_H - 6) * first_row / len(ROW_ORDER), 2, (4 * LANE_H - 6) / 2, R.thumb)

    if on_all:
        label(s, 0, "Row", "All")
        label(s, 1, *(("Duplicate", "Beat") if shift else ("Length", str(longest))))
        for i, (name, none) in enumerate((("Velocity", "--"), ("Fx 1", "----"), ("Fx 2", "----"))):
            if percent and i == 0:
                label(s, 2, "Humanize", f"{max(percent.values())} %")
                continue
            s.button(2 + i, name, none, 1, color=GREY_33, color2=GREY_57, font2=2, kind2="val")
        common_buttons(s, "Steps")
        s.frame(column_x(framed), 423, COL - 3, 55)
        if percent:
            s.mark(COL * 2 + 4, 430, COL - 8, 44, pad=0)
            s.mark(300, 31, 498, 22, pad=0)
            return s
        s.mark(3, STRIP_Y + 3, 70, 28)
        s.mark(400, 31, 398, 22, pad=0)
        s.mark(4, 430, COL * 2 - 8, 44, pad=0)
        return s

    row, n = cursor
    v = hits(row)[n]
    fxs = STEP_FX.get((row, n), [])
    fx1 = fx_text(*fxs[0]) if fxs else "----"
    if shift:
        label(s, 0, "Solo", "On" if row == solo else "Off")
        label(s, 1, "Mute", "On" if row == mute else "Off")
    else:
        label(s, 0, "Row", row)
        label(s, 1, "Length", str(len(BEAT[row])))
    if shift or percent:
        label(s, 2, "Humanize", f"{percent[row] if percent else 0} %")
    else:
        label(s, 2, "Velocity", "Muted" if (row, n) in MUTED else (f"Acc {v}" if accent(row, n) else str(v) if v else "--"))
    label(s, 3, "Fx 1", fx1)
    second = STEP_FX2.get((row, n), [])
    label(s, 4, "Fx 2", fx_text(*second[0]) if second else "----")
    common_buttons(s, "Steps")
    s.frame(column_x(framed), 423, COL - 3, 55)
    if held:
        rows = [r[:21] for r in FX_LONG]
        held_list(s, "Fx", rows, FX_SHORT.index(FX_ROW[fxs[0][0]]) if fxs else 0, lines=15)
        return s
    if percent:
        s.mark(COL * 2 + 4, 430, COL - 8, 44, pad=0)
        s.mark(300, 31, 498, 22, pad=0)
        return s
    if shift or solo:                            # what Shift changes: its three buttons and the rows' names
        s.mark(*((250, 30, 548, 23) if shift else (400, 30, 398, 23)))
        if shift:
            s.mark(2, 427, COL * 3 - 4, 50)
        s.mark(3, LANE_Y + LANE_H * (ROW_ORDER.index(solo or mute or row) - first_row) - 1, 70, LANE_H - 4)
        return s
    mark_page(s)
    return s


# ---- the Kit page ------------------------------------------------------------------------------------------
TABLE_X = [14, 44, 176, 262, 362, 462, 520]
HEAD = ["Row", "Name", "Instrument", "Sound", "Accent", "Track", "Plays on"]


def kit_page(title: str, kit: list[tuple], tracks: list[str], plays: list[tuple[str, bool]], selected: int,
             framed: int, held: str = "", warn: str = "", accent_view: bool = False, marked: bool = True) -> Screen:
    hint = "Shift+Note: Preview Sound   Note: Switch to: " + ("Normal" if accent_view else "Accent")
    s = popup(title, "Kit, Accent" if accent_view else "Kit", "" if held or warn else hint)
    if warn:
        warning(s, warn)
    s.cover(1, LIST_Y, 797, LIST_H, R.panel)
    for c, h in enumerate(HEAD):
        if held and c == 6:
            continue
        lit = accent_view and c == 4
        s.text(TABLE_X[c], LIST_Y + 16, h, 5, R.text if lit else R.small)
    s.line(4, LIST_Y + 30.5, 794, LIST_Y + 30.5, R.repeat)
    for line in range(9):                        # All, then the rows; on All every line is lit
        if selected < 0 or line == selected + 1:
            s.rect(4, LIST_Y + 34 + line * 36, 790, 33, R.line)
    s.text(TABLE_X[0], LIST_Y + 50, "All", 3, R.text)
    s.text(TABLE_X[1] + 6, LIST_Y + 50, "every row", 1, R.small)
    if len({k[2] for k in kit}) == 1:
        s.text(TABLE_X[2], LIST_Y + 50, kit[0][2], 1, R.small, kind="val")
    for r, (short, full, inst, _, sound, _, acc) in enumerate(kit):
        y = LIST_Y + 34 + (r + 1) * 36 + 2
        cells = [str(r + 1), f"{short} {full}", inst, sound, acc, tracks[r]]
        for c, text in enumerate(cells):
            s.text(TABLE_X[c], y + 14, text, 1 if c else 3, R.small if text == "--" else R.text, kind="val")
        text, bad = plays[r]
        if not held:
            s.text(TABLE_X[6], y + 14, text, 1, R.yellow if bad else R.small, kind="val")
    label(s, 0, "Row", "All" if selected < 0 else str(selected + 1))
    label(s, 1, "Name", "--" if selected < 0 else kit[selected][0])
    if selected < 0:
        label(s, 2, "Instrument", kit[0][3])
        label(s, 3, "Sound", "--")
    elif accent_view:
        label(s, 2, "Acc. Instr.", kit[selected][3])
        label(s, 3, "Acc. Sound", kit[selected][6])
    else:
        label(s, 2, "Instrument", kit[selected][3])
        label(s, 3, "Sound", kit[selected][4])
    label(s, 4, "Track", tracks[selected])
    common_buttons(s, "Kit")
    s.frame(column_x(framed), 423, COL - 3, 55)
    if held == "row":
        held_list(s, "Row", ["All"] + [f"{i + 1} {k[0]} {k[1]}" for i, k in enumerate(kit)], selected + 1, lines=9)
        return s
    if held == "instrument":
        rows = ["--"] + [f"Synth {n} (PERC)" if n == 1 else f"Synth {n} (ACD)" for n in (1, 2, 3)] \
            + [f"{n}. {t}" for n, t in [(12, "Breaks")] + SAMPLES] + [f"{48 + n}. MIDI Channel {n}" for n in range(1, 17)]
        held_list(s, "Instruments", rows, 1)
        return s
    if held == "sound" and kit[selected][2] == "M10":  # General MIDI's names, from F#3 Closed hat on
        rows = [f"{note_name(n)} {GM_NAMES.get(n, '')}".strip() for n in range(128)]
        held_list(s, "Sound", rows, GM[kit[selected][0]][0])
        return s
    if held == "sound":
        notes = ["C5", "C#5", "D5", "D#5", "E5", "F5", "F#5", "G5", "G#5", "A5", "A#5", "B5", "C6"]
        part = ["Kick", "Snare", "Closed hat", "Open hat", "Cymbal", "Perc"]
        rows = [f"{n} {part[i // 2]}" for i, n in enumerate(notes[:12])] + ["C6 Tom"]
        held_list(s, "Sound", rows, notes.index(kit[selected][5]))
        return s
    if marked:
        mark_page(s)
    return s


# The default kit on MIDI instrument 10, each row on General MIDI's drum note for its name (trtot.cpp's kGmSound):
# the note as the pattern shows it (CE's mtNotes, 60 = C5); the Sound list adds the drum's name. No accent sounds.
GM = {"KD": (36, "Kick"), "SN": (38, "Snare"), "CP": (39, "Clap"), "RS": (37, "Rimshot"), "CH": (42, "Closed hat"),
      "OH": (46, "Open hat"), "RD": (51, "Ride"), "SH": (70, "Maracas")}
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


# General MIDI's drum map from 35 (trtotCe.cpp's kGmNames)
GM_NAMES = dict(enumerate([
    "Kick 2", "Kick", "Rimshot", "Snare", "Clap", "Snare 2", "Low floor tom", "Closed hat", "High floor tom",
    "Pedal hat", "Low tom", "Open hat", "Low mid tom", "High mid tom", "Crash", "High tom", "Ride", "China",
    "Ride bell", "Tambourine", "Splash", "Cowbell", "Crash 2", "Vibraslap", "Ride 2", "High bongo", "Low bongo",
    "Mute high conga", "Open high conga", "Low conga", "High timbale", "Low timbale", "High agogo", "Low agogo",
    "Cabasa", "Maracas", "Short whistle", "Long whistle", "Short guiro", "Long guiro", "Claves",
    "High wood block", "Low wood block", "Mute cuica", "Open cuica", "Mute triangle", "Open triangle"], 35))


def note_name(n: int) -> str:
    return f"{NOTE_NAMES[n % 12]}{n // 12}"


MIDI_KIT = [(short, full, "M10", "M10", note_name(GM[short][0]), note_name(GM[short][0]), "--")
            for short, full, *_ in PERC_KIT]

BREAKS_KIT = [(short, full, "12 Breaks", "12", f"Slice {i + 1}", "", "--") for i, (short, full, *_) in enumerate(PERC_KIT)]


# ---- the Library page --------------------------------------------------------------------------------------
def library_page() -> Screen:
    s = popup(f"{NAME}: Library", "Library")
    saved = ["Bedroom kit", "MIDI 909", "Studio kit"]
    clist(s, 0, ["Kits", "Beats"], 0)
    clist(s, 1, saved, 0, kind="val", width=4)
    for i in (5, 6, 7):
        cover(s, i)
    label(s, 0, "Show", "Kits", kind2="lbl")
    label(s, 1, "Name")
    label(s, 2, "Load")
    label(s, 3, "Save")
    label(s, 4, "Delete")
    common_buttons(s, "Library")
    frame_column(s, 1, width=4)
    mark_page(s)
    return s


# ---- after Fill --------------------------------------------------------------------------------------------
AFTER = {"KD": "X---X---X---X---", "SN": "----X-------X---", "CH": "-x---x---x---x--", "OH": "--X---X---X---X-"}
NOTE = {r[0]: r[5] for r in PERC_KIT}


def after_screen(title: str, layout: str, speed: int = 1, mic_vol: bool = False) -> Screen:
    """What Fill writes from AFTER with the PERC kit on S1, the cursor on track 1"""
    p = Pattern(length=64)
    order = ["KD", "SN", "CH", "OH"]
    for k, row in enumerate(order):
        for i, c in enumerate(AFTER[row] * (64 // len(AFTER[row]))):
            v = VEL.get(c, 0)
            if not v or i * speed >= 64:
                continue
            at = i * speed
            st = Step(NOTE[row], "S1", v=None if v == 100 else v)
            if layout == "own":
                p.tracks[k][at] = st
            else:
                t = next(t for t in range(4) if at not in p.tracks[t])
                p.tracks[t][at] = st
    s = pattern_screen(title, p, cursor_step=CURSOR_ROW, cursor_track=0, column=0, mic_vol=mic_vol)
    used = 4 if layout == "own" else 2
    s.mark(OFFSET + 1, POS_Y + 27, TRACK_W * used - 2, STEP_H * 15 - 28)
    from patternscreen import page1
    page1(s, p)
    return s


def plays_on(beat: dict[str, str], layout: int) -> list[str]:
    """The Kit page's Plays on for this beat on the default PERC kit from track 1 (trtotCe.cpp's playsOn, trackNames)"""
    rows = []
    for short, *_ in PERC_KIT:
        hits_ = beat.get(short, "-" * beat_length(beat))
        r = model.Row(name=model.NAMES.index(short), instrument=65, length=len(hits_))
        r.steps = [0 if c == "-" else 100 for c in hits_] + [0] * (model.MAX_LENGTH - len(hits_))
        rows.append(r)
    on: list[set] = [set() for _ in rows]
    model.fill(rows, [model.Instrument(model.PERC, 0, False)] * 67, 0, layout, 0, [64] * 16, 2, row_tracks=on)

    def names(tracks: set) -> str:
        parts, at = [], sorted(tracks)
        while at:
            run = next(n for n in range(len(at), 0, -1) if at[n - 1] - at[0] == n - 1)
            run = run if run > 2 else 1              # two side by side stay "1, 2"
            parts.append(f"{at[0] + 1}-{at[run - 1] + 1}" if run > 1 else str(at[0] + 1))
            at = at[run:]
        return ("Tracks " if len(tracks) > 1 else "Track ") + ", ".join(parts) if tracks else "No hits"
    return [names(t) for t in on]


def humanized_screen(percent: dict[str, int], seed: int) -> Screen:
    """What Fill writes from AFTER with these percentages, by the firmware's rules (trtot_model.py)"""
    order = list(AFTER)
    rows = []
    for row in order:
        r = model.Row(name=model.NAMES.index(row), instrument=65, length=16, humanize=percent[row])
        r.steps = [VEL.get(c, 0) for c in AFTER[row]] + [0] * (model.MAX_LENGTH - 16)
        rows.append(r)
    rows += [model.Row() for _ in range(8 - len(rows))]
    tracks = model.fill(rows, [model.Instrument(model.PERC, 0, False)] * 67, 0, model.OWN, 0, [64] * 16, 2, seed=seed)[3]
    p = Pattern(length=64)
    for t, hits_ in tracks.items():
        for at, w in hits_.items():
            p.tracks[t][at] = Step(NOTE[order[t]], "S1", m=None if w[3] < 0 else w[3], v=None if w[2] < 0 else w[2])
    s = pattern_screen(f"{NAME}: after Fill, Humanize", p, cursor_step=CURSOR_ROW, cursor_track=0, column=0, mic_vol=True)
    for t, hits_ in tracks.items():
        for at, w in hits_.items():
            if at < 15 and w[3] >= 0:            # the hits that moved
                s.mark(OFFSET + 82 + t * TRACK_W, POS_Y + at * STEP_H + 3, 56, STEP_H - 6, pad=0)
    from patternscreen import page1
    page1(s, p)
    return s


def main() -> None:
    write("trtot-button.svg", button_screen(),
          "Page 4 of the Pattern screen's buttons, there only when page 3 is full: TR T0T on its first button")
    write("trtot-beat.svg", beat_page(f"{NAME}: Beat", 0),
          "TR T0T's Beat page: Beat House 1 selected, Speed Normal, Layout Own tracks, and the beat's preview")
    write("trtot-speed.svg", beat_page(f"{NAME}: Beat, Speed Half", 1, speed="Half"),
          "TR T0T's Beat page with Speed on Half: the same beat, filled over twice the steps")
    write("trtot-layout.svg", beat_page(f"{NAME}: Beat, Layout", 2, layout="Fewest"),
          "TR T0T's Beat page with Layout on Fewest tracks")
    write("trtot-show.svg", beat_page(f"{NAME}: Beat, steps 17-32", 4, name="House 3", page=1, news=True),
          "TR T0T's Beat page on House 3, 32 steps, with Show on 17-32: the preview's second 16 steps")
    write("trtot-length.svg", beat_page(f"{NAME}: Beat, Length 16", 3, name="Custom", news=True,
                                        beat={r: v[:16] for r, v in READY["House 3"][1].items()}),
          "TR T0T's Beat page: House 3 with Length turned down from 32 to 16, so Beat says Custom")
    write("trtot-duplicate.svg", beat_page(f"{NAME}: Beat, Shift held", 3, shift=True, news=True),
          "TR T0T's Beat page on House 1 with Shift held: the Length button reads Duplicate, Beat")
    write("trtot-duplicated.svg", beat_page(f"{NAME}: Beat, duplicated", 3, name="Custom", page=1, news=True,
                                            beat={r: v * 2 for r, v in HOUSE.items()}),
          "After Duplicate: Length 32, and the preview shows steps 17-32, a copy of 1-16")
    write("trtot-all.svg", steps_page(f"{NAME}: Steps, All", 0, 0, ("CH", 0), 1, on_all=True),
          "TR T0T's Steps page with the cursor on All, above row 1: Length 32 is the whole beat's; CP is 16 steps long "
          "and RS 12")
    write("trtot-steps.svg", steps_page(f"{NAME}: Steps", 0, 0, ("SN", 12), 2),
          "TR T0T's Steps page: rows 1-4 (KD, SN, CP, RS), steps 1-16; the cursor on SN step 13, an accent, Velocity "
          "selected; RS is 12 steps long, so its steps 13-16 show its repeat in grey")
    write("trtot-steps2.svg", steps_page(f"{NAME}: Steps, rows 5-8, steps 17-32", 4, 1, ("SH", 26), 3),
          "TR T0T's Steps page scrolled to rows 5-8 and steps 17-32: CH and OH are 16 steps long, so all of theirs is "
          "grey here; RD's step 29 is muted; the cursor on SH step 27 with a Roll, Fx 1 selected")
    write("trtot-fxlist.svg", steps_page(f"{NAME}: Steps, the Fx list", 4, 1, ("SH", 26), 3, held=True),
          "TR T0T's Steps page with FX1 held: CE's Fx list, on Roll")
    write("trtot-mute.svg", steps_page(f"{NAME}: Steps, Shift held, CP muted", 0, 0, ("CP", 12), 2, shift=True,
                                       mute="CP"),
          "TR T0T's Steps page with Shift held: the first three buttons read Solo, Off, Mute, On, and Humanize, 0 %; the cursor's row, "
          "CP, is muted, its name and bars grey and Mute under its name")
    write("trtot-solo.svg", steps_page(f"{NAME}: Steps, SN soloed", 0, 0, ("SN", 12), 2, solo="SN"),
          "TR T0T's Steps page with SN soloed: its name box yellow with Solo in it, the other rows' bars grey, and "
          "Solo: SN at the top")
    percent = {"KD": 0, "SN": 20, "CP": 10, "RS": 20, "CH": 20, "OH": 20, "RD": 20, "SH": 20}
    write("trtot-humanize.svg", steps_page(f"{NAME}: Steps, Humanize", 0, 0, ("SN", 12), 2, percent=percent),
          "TR T0T's Steps page after Shift + Velocity: the third button reads Humanize, 20 % for the cursor's row, SN; "
          "CP's 10 % and RS's 20 % beside their names, and nothing beside KD, at 0 %")
    write("trtot-humanize-all.svg", steps_page(f"{NAME}: Steps, Humanize on All", 0, 0, ("CH", 0), 2, on_all=True, percent=percent),
          "TR T0T's Steps page on All with Humanize: 20 %, the highest row's; CP has 10 % of its own and KD none")
    write("trtot-humanize-after.svg", humanized_screen({"KD": 0, "SN": 20, "CH": 20, "OH": 20}, 41),
          "After Fill with KD at 0 % and SN, CH and OH at 20 %, in the Micro-move and Volume view: the hits that moved "
          "are marked; an early one is in the step before")
    own_tracks = ["Auto"] * 8
    ready("Trap 1")
    write("trtot-rolls.svg", steps_page(f"{NAME}: Steps, Trap 1", 4, 1, ("CH", 28), 4),
          "TR T0T's Steps page on Trap 1, rows 5-8, steps 17-32: CH's steps 29 and 31 have an R at the top; the cursor is "
          "on step 29, and Fx 2 is selected and shows R  2")
    write("trtot-kitrows.svg", kit_page(f"{NAME}: Kit, the Row list", PERC_KIT, own_tracks,
                                        [(f"Track {i + 1}", False) for i in range(8)], -1, 0, held="row"),
          "TR T0T's Kit page with the Row button held: the list has All, then the eight rows; All is picked, so "
          "every line of the table is lit")
    write("trtot-kitaccent.svg", kit_page(f"{NAME}: Kit, the accent sounds", PERC_KIT, own_tracks,
                                          [(f"Track {i + 1}", False) for i in range(8)], 4, 3, accent_view=True),
          "TR T0T's Kit page after Note: the Instrument and Sound buttons set row 5's accent sound, closed hat F5")
    write("trtot-kit.svg", kit_page(f"{NAME}: Kit", PERC_KIT, own_tracks,
                                    [(f"Track {i + 1}", False) for i in range(8)], 4, 3),
          "TR T0T's Kit page: eight rows on Synth 1 with the PERC engine, each on its own track from track 1; "
          "row 5, CH, selected, Sound closed hat E5, accent F5")
    # Plays on with each Layout, for House 2, as the firmware's rules place its hits (trtot_model.py)
    for file, layout in (("own", "Own tracks"), ("fewest", "Fewest")):
        plays = plays_on(READY["House 2"][1], LAYOUTS.index(layout))
        page = kit_page(f"{NAME}: Kit, Layout {layout}", PERC_KIT, own_tracks, [(p, False) for p in plays], 0, 4, marked=False)
        page.mark(TABLE_X[6] - 8, LIST_Y + 2, 200, LIST_H - 4)
        write(f"trtot-kitplays-{file}.svg", page,
              f"TR T0T's Kit page with Layout on {layout}, on the beat House 2: Plays on reads "
              + ", ".join(f"{p} for {k[0]}" for p, k in zip(plays, PERC_KIT)))
    write("trtot-sound.svg", kit_page(f"{NAME}: Kit, the Sound list", PERC_KIT, own_tracks,
                                      [(f"Track {i + 1}", False) for i in range(8)], 4, 3, held="sound"),
          "TR T0T's Kit page with the Sound button held: the notes of Synth 1, each with its PERC voice")
    write("trtot-instruments.svg", kit_page(f"{NAME}: Kit, the instrument list", PERC_KIT, own_tracks,
                                            [(f"Track {i + 1}", False) for i in range(8)], 0, 2, held="instrument"),
          "TR T0T's Kit page with the Instrument button held: CE's instrument list")
    warn_plays = [("Track 7", False), ("Track 8", False)] + [("Not filled: 9-16", True)] * 6
    write("trtot-kitwarn.svg", kit_page(f"{NAME}: Kit, a sample kit from track 7", BREAKS_KIT, own_tracks,
                                        warn_plays, 2, 4, warn="Samples don't play on tracks 9-16"),
          "TR T0T's Kit page with a Beat Slice sample on every row and the cursor on track 7: rows 3-8 would land "
          "on tracks 9-16, where samples don't play, so they aren't filled")
    write("trtot-kitmidi.svg", kit_page(f"{NAME}: Kit, a MIDI kit", MIDI_KIT, own_tracks,
                                        [(f"Track {i + 1}", False) for i in range(8)], 4, 3),
          "TR T0T's Kit page with every row on MIDI instrument 10: each sound is the note the pattern will show, "
          "as the pattern will show it; row 5, CH, selected, Sound F#3")
    write("trtot-soundmidi.svg", kit_page(f"{NAME}: Kit, a MIDI kit's Sound list", MIDI_KIT, own_tracks,
                                          [(f"Track {i + 1}", False) for i in range(8)], 4, 3, held="sound"),
          "TR T0T's Kit page on MIDI instrument 10 with the Sound button held: each note with General MIDI's "
          "name for the drum it plays; row 5's F#3 Closed hat picked")
    write("trtot-library.svg", library_page(), "TR T0T's Library page: the kits saved on the card")
    write("trtot-after-own.svg", after_screen(f"{NAME}: after Fill, Own tracks", "own", mic_vol=True),
          "After Fill with Layout Own tracks, in the Volume view: KD, SN, CH and OH on tracks 1-4")
    write("trtot-after-fewest.svg", after_screen(f"{NAME}: after Fill, Fewest tracks", "fewest"),
          "After Fill with Layout Fewest tracks: KD, CH and OH share track 1; SN, on the kick's steps, goes to track 2")
    write("trtot-after-half.svg", after_screen(f"{NAME}: after Fill, Speed Half", "own", speed=2),
          "After Fill with Speed Half: the same beat, each step two steps apart")
    write("trtot-config.svg", config_screen(f"{NAME}: Config, Mods", 6, NAME, [NAME], ["On"], 0),
          "Config, Mods, TR T0T: the switch for new projects")


if __name__ == "__main__":
    main()

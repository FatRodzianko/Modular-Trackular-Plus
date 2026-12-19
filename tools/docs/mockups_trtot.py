# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The TR T0T mod's mockups (docs/mods/trtot.md; the plan is docs/mt/TRTOT_PLAN.md). PLAN STAGE: nothing is
built yet, so every TR T0T string is new (check_mockups.py reports them as not found until the firmware has
them), and the layout is the plan's, to be checked against the firmware's own frames (screen_rig.py) at build.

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

from mockups_arpfill import (CHANCE, FX_LONG, FX_ROW, FX_SHORT, LIST_H, LIST_Y, MACRO_A, ROLL, SAMPLES, clist,
                             column_x, config_screen, cover, frame_column, fx_text, label)
from mockups_synths import write
from trtot_beats import P as READY
from patternscreen import CURSOR_ROW, OFFSET, POS_Y, STEP_H, TRACK_W, Pattern, Step, pattern_screen
from svgscreen import (BLACK, COL, GREEN, GREY_08, GREY_0A, GREY_12, GREY_22, GREY_33, GREY_57, GREY_77, GREY_90,
                       RED, WHITE, YELLOW, Screen)

NAME = "TR T0T"
PAGES = ["Beat", "Steps", "Kit", "Library"]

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
ROW_ORDER = [r[0] for r in PERC_KIT]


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
        s.text(792, 41, hint, 1, GREY_77, "end")
    s.bottom_bar()
    return s


def common_buttons(s: Screen, page: str) -> None:
    s.button(5, "More", "", 1)
    n = len(PAGES)
    for d in range(n):
        cx = COL * 5 + COL / 2 - 6.5 * (n - 1) + 13 * d
        s.parts.append(f'<circle cx="{cx:g}" cy="463" r="3" fill="{GREY_77 if d == PAGES.index(page) else GREY_22}"/>')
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


def preview(s: Screen, beat: dict[str, str], name: str, speed: str) -> None:
    """The mod's control on the Beat page: the picked beat's rows, as the Steps page will show them"""
    x0, y0, w = column_x(3), LIST_Y, COL * 5 - 3
    s.cover(x0, y0, w, LIST_H, GREY_0A)
    length = max(len(v) for v in beat.values())
    stretch = {"Normal": 1, "Half": 2, "Quarter": 4}.get(speed)
    s.text(x0 + 12, y0 + 16, name, 4, WHITE, kind="val")
    fills = f"{length} steps" if stretch == 1 else f"{length} steps, filled over {length * stretch}"
    s.text(x0 + w - 12, y0 + 16, fills, 1, GREY_90, "end", kind="val")
    cell = (w - 60) / 16
    for r, row in enumerate(ROW_ORDER):
        y = y0 + 40 + r * 40
        s.text(x0 + 12, y + 15, row, 3, WHITE if row in beat else GREY_57, kind="val")
        for i in range(16):
            x = x0 + 48 + i * cell
            s.rect(x, y, cell - 3, 30, GREY_12 if (i // 4) % 2 == 0 else GREY_08)
            v = VEL.get(beat.get(row, "-" * 16)[i], 0)
            if v:
                h = 26 * v // 100
                s.rect(x + 2, y + 28 - h, cell - 7, h, WHITE)
    s.mark(x0 + 2, y0 + 2, w - 4, LIST_H - 4)


def beat_page(title: str, framed: int, speed: str = "Normal", layout: str = "Own tracks") -> Screen:
    s = popup(title, "Beat")
    clist(s, 0, BEATS, 1, kind="val")
    clist(s, 1, SPEEDS, SPEEDS.index(speed))
    clist(s, 2, LAYOUTS, LAYOUTS.index(layout), width=1)
    preview(s, HOUSE, "House 1", speed)
    label(s, 0, "Beat", "House 1")
    label(s, 1, "Speed", speed, kind2="lbl")
    label(s, 2, "Layout", "Own" if layout == "Own tracks" else "Fewest", kind2="lbl")
    for i in (3, 4):
        s.button(i, "")
    common_buttons(s, "Beat")
    frame_column(s, framed)
    mark_page(s)
    return s


# ---- the Steps page ----------------------------------------------------------------------------------------
LANE_X, CELL_W = 76, 45
STRIP_Y, NUM_Y, LANE_Y, LANE_H = 58, 82, 92, 82


def steps_page(title: str, first_row: int, page: int, cursor: tuple[str, int], framed: int,
               held: bool = False) -> Screen:
    s = popup(title, "Steps", "" if held else "Note: hit, accent, off   Shift+Note: mute")
    s.cover(1, LIST_Y, 797, LIST_H, GREY_0A)
    longest = max(len(v) for v in BEAT.values())
    pages = (longest + 15) // 16
    # the strip: a box a page of 16 steps, the shown one lit; which rows are shown at the right
    for p in range(pages):
        x = LANE_X + p * 90
        s.rect(x, STRIP_Y + 4, 86, 16, GREY_33 if p == page else GREY_12)
        s.text(x + 6, STRIP_Y + 12, f"{p * 16 + 1}-{p * 16 + 16}", 5, WHITE if p == page else GREY_57, kind="val")
    s.text(792, STRIP_Y + 12, f"Rows {first_row + 1}-{first_row + 4} of {len(ROW_ORDER)}", 5, GREY_90, "end",
           kind="val")
    cut = 12 if held else 16                     # the held list covers the last four steps
    for i in range(cut):
        s.text(LANE_X + i * CELL_W + (CELL_W - 3) / 2, NUM_Y + 1, str(page * 16 + i + 1), 5,
               GREY_77 if i % 4 == 0 else GREY_57, "middle", kind="val")
    for k in range(4):
        r = first_row + k
        row = ROW_ORDER[r]
        name, full, inst = PERC_KIT[r][0], PERC_KIT[r][1], PERC_KIT[r][3]
        y = LANE_Y + k * LANE_H
        on_cursor = row == cursor[0]
        s.rect(4, y, 68, LANE_H - 6, GREY_12 if on_cursor else GREY_08)
        s.text(10, y + 16, name, 4, WHITE if on_cursor else GREY_90, kind="val")
        s.text(10, y + 38, inst, 5, GREY_77, kind="val")
        s.text(10, y + 56, f"Len {len(BEAT[row])}", 5, GREY_77, kind="val")
        vel = hits(row)
        length = len(vel)
        for i in range(cut):
            n = page * 16 + i
            x = LANE_X + i * CELL_W
            ch = LANE_H - 6
            s.rect(x, y, CELL_W - 3, ch, GREY_12 if (n // 4) % 2 == 0 else GREY_08)
            past = n >= length
            v = vel[n % length]
            muted = (row, n % length) in MUTED
            fxs = STEP_FX.get((row, n % length), [])
            if v:
                h = (ch - 22) * v // 100
                if muted:
                    s.outline(x + 4.5, y + ch - h - 3.5, CELL_W - 12, h, GREY_77)
                elif accent(row, n):             # an accent: its bar yellow (grey 57 past the row's length)
                    s.rect(x + 4, y + ch - h - 4, CELL_W - 11, h, GREY_57 if past else YELLOW)
                else:
                    s.rect(x + 4, y + ch - h - 4, CELL_W - 11, h, GREY_33 if past else WHITE)
            for j, (t, _) in enumerate(fxs):
                letter = FX_LONG[FX_SHORT.index(FX_ROW[t])][0]
                s.text(x + 5 + 12 * j, y + 9, letter, 5, GREY_57 if past else GREY_90, kind="val")
            if on_cursor and n == cursor[1]:
                s.frame(x - 2, y - 2, CELL_W + 1, ch + 4)
    # which row is shown, of all: a scroll bar at the right edge
    s.rect(794, LANE_Y, 3, 4 * LANE_H - 6, BLACK)
    s.rect(794.5, LANE_Y + (4 * LANE_H - 6) * first_row / len(ROW_ORDER), 2, (4 * LANE_H - 6) / 2, GREY_57)

    row, n = cursor
    v = hits(row)[n]
    fxs = STEP_FX.get((row, n), [])
    fx1 = fx_text(*fxs[0]) if fxs else "----"
    label(s, 0, "Row", row)
    label(s, 1, "Length", str(len(BEAT[row])))
    label(s, 2, "Velocity", "Muted" if (row, n) in MUTED else (f"Acc {v}" if accent(row, n) else str(v) if v else "--"))
    label(s, 3, "FX 1", fx1)
    label(s, 4, "FX 2", "----")
    common_buttons(s, "Steps")
    s.frame(column_x(framed), 423, COL - 1, 55)
    if held:
        rows = [r[:21] for r in FX_LONG]
        held_list(s, "Fx", rows, FX_SHORT.index(FX_ROW[fxs[0][0]]) if fxs else 0, lines=15)
        return s
    mark_page(s)
    return s


# ---- the Kit page ------------------------------------------------------------------------------------------
TABLE_X = [14, 44, 176, 262, 362, 462, 520]
HEAD = ["Row", "Name", "Instrument", "Sound", "Accent", "Track", "Plays on"]


def kit_page(title: str, kit: list[tuple], tracks: list[str], plays: list[tuple[str, bool]], selected: int,
             framed: int, held: str = "", warn: str = "", accent_view: bool = False) -> Screen:
    hint = "Note: back to the normal sound" if accent_view else "Note: edit the accent sound"
    s = popup(title, "Kit, accent" if accent_view else "Kit", warn or ("" if held else hint))
    if warn:                                     # the warning in the title's place, in yellow
        s.parts.pop()
        s.text(792, 41, warn, 1, YELLOW, "end")
    s.cover(1, LIST_Y, 797, LIST_H, GREY_0A)
    for c, h in enumerate(HEAD):
        if held and c == 6:
            continue
        lit = accent_view and c == 4
        s.text(TABLE_X[c], LIST_Y + 16, h, 5, WHITE if lit else GREY_77)
    s.line(4, LIST_Y + 30.5, 794, LIST_Y + 30.5, GREY_33)
    for r, (short, full, inst, _, sound, _, acc) in enumerate(kit):
        y = LIST_Y + 38 + r * 40
        if r == selected:
            s.rect(4, y - 4, 790, 36, GREY_22)
        cells = [str(r + 1), f"{short} {full}", inst, sound, acc, tracks[r]]
        for c, text in enumerate(cells):
            s.text(TABLE_X[c], y + 14, text, 1 if c else 3, GREY_77 if text == "--" else WHITE, kind="val")
        text, bad = plays[r]
        if not held:
            s.text(TABLE_X[6], y + 14, text, 1, YELLOW if bad else GREY_90, kind="val")
    label(s, 0, "Row", str(selected + 1))
    label(s, 1, "Name", kit[selected][0])
    if accent_view:
        label(s, 2, "Acc. Instr.", kit[selected][3])
        label(s, 3, "Acc. Sound", kit[selected][6])
    else:
        label(s, 2, "Instrument", kit[selected][3])
        label(s, 3, "Sound", kit[selected][4])
    label(s, 4, "Track", tracks[selected])
    common_buttons(s, "Kit")
    s.frame(column_x(framed), 423, COL - 1, 55)
    if held == "instrument":
        rows = ["--"] + [f"Synth {n} (PERC)" if n == 1 else f"Synth {n} (ACD)" for n in (1, 2, 3)] \
            + [f"{n}. {t}" for n, t in [(12, "Breaks")] + SAMPLES] + [f"{48 + n}. MIDI Channel {n}" for n in range(1, 17)]
        held_list(s, "Instruments", rows, 1)
        return s
    if held == "sound":
        notes = ["C5", "C#5", "D5", "D#5", "E5", "F5", "F#5", "G5", "G#5", "A5", "A#5", "B5", "C6"]
        part = ["Kick", "Snare", "Closed hat", "Open hat", "Cymbal", "Perc"]
        rows = [f"{n} {part[i // 2]}" for i, n in enumerate(notes[:12])] + ["C6 Tom"]
        held_list(s, "Sound", rows, notes.index(kit[selected][5]))
        return s
    mark_page(s)
    return s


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


def main() -> None:
    write("trtot-button.svg", button_screen(),
          "Page 4 of the Pattern screen's buttons, there only when page 3 is full: TR T0T on its first button")
    write("trtot-beat.svg", beat_page(f"{NAME}: Beat", 0),
          "TR T0T's Beat page: Beat House 1 selected, Speed Normal, Layout Own tracks, and the beat's preview")
    write("trtot-speed.svg", beat_page(f"{NAME}: Beat, Speed Half", 1, speed="Half"),
          "TR T0T's Beat page with Speed on Half: the same beat, filled over twice the steps")
    write("trtot-layout.svg", beat_page(f"{NAME}: Beat, Layout", 2, layout="Fewest"),
          "TR T0T's Beat page with Layout on Fewest tracks")
    write("trtot-steps.svg", steps_page(f"{NAME}: Steps", 0, 0, ("SN", 12), 2),
          "TR T0T's Steps page: rows 1-4 (KD, SN, CP, RS), steps 1-16; the cursor on SN step 13, an accent, Velocity "
          "selected; RS is 12 steps long, so its steps 13-16 show its repeat in grey")
    write("trtot-steps2.svg", steps_page(f"{NAME}: Steps, rows 5-8, steps 17-32", 4, 1, ("SH", 26), 3),
          "TR T0T's Steps page scrolled to rows 5-8 and steps 17-32: CH and OH are 16 steps long, so all of theirs is "
          "grey here; RD's step 29 is muted; the cursor on SH step 27 with a Roll, FX 1 selected")
    write("trtot-fxlist.svg", steps_page(f"{NAME}: Steps, the Fx list", 4, 1, ("SH", 26), 3, held=True),
          "TR T0T's Steps page with FX1 held: CE's Fx list, on Roll")
    own_tracks = ["Auto"] * 8
    write("trtot-kitaccent.svg", kit_page(f"{NAME}: Kit, the accent sounds", PERC_KIT, own_tracks,
                                          [(f"Track {i + 1}", False) for i in range(8)], 4, 3, accent_view=True),
          "TR T0T's Kit page after Note: the Instrument and Sound buttons set row 5's accent sound, closed hat F5")
    write("trtot-kit.svg", kit_page(f"{NAME}: Kit", PERC_KIT, own_tracks,
                                    [(f"Track {i + 1}", False) for i in range(8)], 4, 3),
          "TR T0T's Kit page: eight rows on Synth 1 with the PERC engine, each on its own track from track 1; "
          "row 5, CH, selected, Sound closed hat E5, accent F5")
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

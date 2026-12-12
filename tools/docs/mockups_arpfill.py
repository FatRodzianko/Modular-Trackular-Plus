# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The Arp Fill mod's mockups (docs/mods/arpfill.md), drawn for the plan (docs/mt/ARPFILL_PLAN.md) before
the mod is built.

Arp Fill's pages are CE's Fill popup (core/interface/patternEditor/gPatternEdit.cpp: showFillPopup, the
popup lists and bars of initDisplayControls, framesPopupPlaces): the title label at y 28, the columns' lists
and bars at y 58, h 364, and the bottom labels. The Chords and Rhythm pages add one control of the mod's
own above shorter lists. The Pattern page is CE's Pattern screen (patternscreen.py) with Arp Fill's
bottom bar.

The notes, Micro-move, Volume and Gate Length values are what arpfill_model.py writes for each example's
settings, so they follow the plan's rules. Arp Fill's own words are labels ("lbl") as the firmware will have
them; until the mod is built, check_mockups.py lists them as not in the source.

    python tools/docs/mockups_arpfill.py
"""
from __future__ import annotations

from arpfill_model import (DIVISIONS, INVERSIONS, ORDERS, REST, SCALE_NAMES, TIE, Chord, Settings, chord_tones,
                           fill, note_name, roman, sequence, time_name)
from mockups_synths import write
from patternscreen import (CURSOR_ROW, OFFSET, POS_Y, SEL_OFFSET, STEP_H, TRACK_W, Pattern, Step, pattern_screen)
from svgscreen import (BLACK, COL, GREEN, GREY_08, GREY_0A, GREY_22, GREY_33, GREY_57, GREY_77, RED, WHITE, Screen,
                       text_width)

LIST_Y, LIST_H = 58, 364            # the Fill popup's lists and bars (initDisplayControls)
PAGES = ["Notes", "Timing", "Chords", "Chord Arp", "Rhythm", "Library", "Pattern"]

# The Chords list: Custom (the project's own, once edited), the ready-made progressions (scale degrees),
# then the progressions saved on the card, by the names they were saved with
PROGRESSIONS = ["Custom", "1", "1-5-6-4", "1-6-4-5", "6-4-1-5", "1-4-5-4", "1-4-6-5", "2-5-1", "1-6-2-5",
                "1-6-3-7", "1-4-5-1", "1-7-6-7", "Canon", "Blues 12"]
RHYTHMS = ["Custom", "Straight", "Accent 4", "Offbeat", "Gallop", "Skip", "Dotted", "Tresillo", "Clave 3-2",
           "Clave 2-3", "Pulse 3", "Euclid 5", "Euclid 7"]
SAVED_CHORDS = ["Chorus A", "Verse"]           # examples of a user's saved ones (user content: drawn as values)
SAVED_RHYTHMS = ["Funk 1"]


def times(alt: bool = False) -> list[str]:
    return [time_name(t, alt) for t in DIVISIONS] + [f"{n}/bar" for n in range(1, 17)]


TYPES = ["Triad", "7th", "9th", "6th", "Sus2", "Sus4", "Power", " 27", " 28", " 36", " 37", " 47", " 48"]
OCTAVES = ["1", "2", "3", "4"]
PLACES = ["Exact", "Snap"]
CHORD_ORDERS = ["Same"] + ORDERS

# The example on most pages: "Verse", saved on the card. A minor, four chords of 16, 8, 8 and 32 steps (64 in
# all); chord 4 plays Down, starting on its 2nd note.
EXAMPLE = Settings(root=45, scale=1, octaves=1, order="Up-Down", time="1/16", gate=50, velocity=80,
                   chords=[Chord(1, steps=16), Chord(6, inversion=1, steps=8), Chord(3, steps=8),
                           Chord(7, inversion=2, steps=32, order="Down", start=2)])
EXAMPLE_NAME = "Verse"


def column_x(i: int) -> int:
    return COL * i + 1


def popup(title: str, page: str, s: Screen | None = None) -> Screen:
    """showFillPopup's frame: the pattern's title bar stays, the popup title and its background under it"""
    s = s or Screen(title)
    s.title_bar("Pattern 1", "")
    s.song_timer(pattern=1, step=1)
    s.rect(0, 32, 800, 389, BLACK)                                 # patternPopupLabel
    s.rect(0, 28, 799, 27, GREY_08)                                # patternPopupTitleLabel
    s.text(4, 28 + 13, f" Arp Fill: {page}", 4, WHITE)
    s.bottom_bar()
    return s


def clist(s: Screen, i: int, rows: list[str], at: int, kind: str = "lbl", y: int = LIST_Y, h: int = LIST_H,
          width: int = 1, own: int = 10**6) -> None:
    """A list in column i. Rows from index `own` on are the user's (names on the card): drawn as values."""
    lines = min(len(rows), (h - 8) // 27)
    start = max(0, min(at - lines // 2, len(rows) - lines))
    boxes = s.new_list(column_x(i), y, COL * width - 3, h, [""] * len(rows), selected=at, lines=lines,
                       start=start)
    for r, (bx, by, bw, bh) in enumerate(boxes):
        n = start + r
        text = rows[n]
        # check_mockups strips a label, so CE's "Phrygian " (trailing space) can't be looked up: drawn as a value
        k = "val" if text != text.rstrip() or n >= own else kind
        s.text(column_x(i) + 13, by + bh / 2, text, 1, WHITE, kind=k)


def bar(s: Screen, i: int, value: int) -> None:
    s.bar(column_x(i), LIST_Y, COL - 3, LIST_H, value)


def cover(s: Screen, i: int, y: int = LIST_Y, h: int = LIST_H) -> None:
    s.cover(column_x(i), y, COL - 3, h)


def label(s: Screen, i: int, text: str, text2: str = "", kind2: str = "val") -> None:
    if text2:
        s.button(i, text, text2, 1, color=GREY_77, color2=WHITE, font2=2, kind2=kind2)
    else:
        s.button(i, text)


def common_buttons(s: Screen, page: str) -> None:
    """More (with a dot for each page), Cancel and Fill"""
    s.button(5, "More", "", 1)
    current = PAGES.index(page)
    n = len(PAGES)
    for d in range(n):
        cx = COL * 5 + COL / 2 - 6.5 * (n - 1) + 13 * d
        s.parts.append(f'<circle cx="{cx:g}" cy="463" r="3" fill="{GREY_77 if d == current else GREY_22}"/>')
    label(s, 6, "Cancel")
    label(s, 7, "Fill")


def frame_column(s: Screen, i: int, y: int = LIST_Y, h: int = LIST_H, width: int = 1) -> None:
    s.frame(column_x(i), y, COL * width - 3, h)


def mark_page(s: Screen) -> None:
    """The whole page is the mod's: the title, the columns and the bottom bar"""
    s.mark(2, 30, 796, 23)
    s.mark(2, LIST_Y, 796, LIST_H)
    s.mark(2, 427, 796, 50)


# ---- page 3 of the Pattern screen ----------------------------------------------------------------------
def page3_all(s: Screen) -> int:
    """Page 3 with Humanize, Copy to New, Track Length, Visualizer and Arp Fill on: Arp Fill takes the last
    free button. Returns its column."""
    s.bottom_bar(255)
    s.button(0, "Pattern", "Name", 1)
    s.button(1, "Track", "Name", 1)
    s.button(2, "Humanize")
    s.button(3, "Copy to", "New", 1, kind2="lbl")
    s.button(4, "Trk Len", "--", 1, color2=GREY_77, kind2="val")
    s.button(5, "Visual", "Off", 1, color2=GREY_77, kind2="lbl")
    s.button(6, "Arp Fill")
    for i, color in ((0, GREEN), (1, GREEN), (2, RED), (3, RED), (4, GREEN), (5, GREEN), (6, RED)):
        cx = COL * i + COL / 2
        s.line(cx - 40, 474, cx + 40, 474, color, 0.5)
    s.button(7, "More", "", 1)
    for d in range(3):
        cx = COL * 7 + COL / 2 - 13 + 13 * d
        s.parts.append(f'<circle cx="{cx:g}" cy="463" r="3" fill="{GREY_77 if d == 2 else GREY_22}"/>')
    return 6


def drums() -> Pattern:
    p = Pattern(length=64)
    p.names = ["Arp", "Kick", "Snare", "Hats"]
    lead, kick, snare, hats = p.tracks
    for st in range(0, 64, 4):
        kick[st] = Step("C4", 1)
    for st in range(4, 64, 8):
        snare[st] = Step("D4", 2)
    for st in range(2, 64, 4):
        hats[st] = Step("F#4", 3)
    return p


def button_screen() -> Screen:
    s = pattern_screen("Arp Fill: the button", drums(), cursor_step=CURSOR_ROW, cursor_track=0, column=0,
                       names_kind="demo")
    col = page3_all(s)
    s.mark(COL * col + 3, 428, COL - 6, 48)
    return s


# ---- the Notes page --------------------------------------------------------------------------------------
def notes_page() -> Screen:
    s = popup("Arp Fill: Notes", "Notes")
    rows = PROGRESSIONS + SAVED_CHORDS
    bar(s, 0, EXAMPLE.root * 100 // 127)
    clist(s, 1, SCALE_NAMES, EXAMPLE.scale)
    clist(s, 2, rows, rows.index(EXAMPLE_NAME), own=len(PROGRESSIONS))
    clist(s, 3, OCTAVES, EXAMPLE.octaves - 1, kind="val")
    clist(s, 4, ORDERS, ORDERS.index(EXAMPLE.order))
    cover(s, 5)
    cover(s, 6)
    cover(s, 7)
    label(s, 0, "Root", note_name(EXAMPLE.root))
    label(s, 1, "Scale", SCALE_NAMES[EXAMPLE.scale], kind2="lbl")
    label(s, 2, "Chords", EXAMPLE_NAME)
    label(s, 3, "Octaves", str(EXAMPLE.octaves))
    label(s, 4, "Order", EXAMPLE.order, kind2="lbl")
    common_buttons(s, "Notes")
    frame_column(s, 2)
    mark_page(s)
    return s


# ---- the Timing page -------------------------------------------------------------------------------------
def timing_page(time: str, title: str, alt: bool = False) -> Screen:
    s = popup(title, "Timing")
    rows = times(alt)
    shown = time_name(time, alt)
    clist(s, 0, rows, rows.index(shown))
    bar(s, 1, EXAMPLE.gate)
    bar(s, 2, EXAMPLE.velocity)
    rrows = RHYTHMS + SAVED_RHYTHMS
    clist(s, 3, rrows, rrows.index("Straight"), own=len(RHYTHMS))
    clist(s, 4, PLACES, PLACES.index(EXAMPLE.place))
    cover(s, 5)
    cover(s, 6)
    cover(s, 7)
    label(s, 0, "Time", shown, kind2="lbl")
    label(s, 1, "Gate", f"{EXAMPLE.gate}%")
    label(s, 2, "Velocity", str(EXAMPLE.velocity))
    label(s, 3, "Rhythm", "Straight", kind2="lbl")
    label(s, 4, "Place", EXAMPLE.place, kind2="lbl")
    common_buttons(s, "Timing")
    frame_column(s, 0)
    mark_page(s)
    return s


# ---- the Chords and Chord Arp pages ----------------------------------------------------------------------
BOX_Y, BOX_H = 58, 136
LOWER_Y, LOWER_H = BOX_Y + BOX_H + 4, LIST_H - BOX_H - 4


def chord_row(s: Screen, chords: list[Chord], selected: int) -> None:
    """The mod's chord row: a box a chord in the columns' places, up to 8; the selected one outlined"""
    for i in range(8):
        x = column_x(i)
        s.cover(x, BOX_Y, COL - 3, BOX_H, GREY_0A)
        if i >= len(chords):
            continue
        c = chords[i]
        mid = x + (COL - 3) / 2
        s.text(x + 8, BOX_Y + 14, str(i + 1), 5, GREY_57, kind="val")
        s.text(x + COL - 12, BOX_Y + 14, str(c.steps), 5, GREY_57, "end", kind="val")
        tones = chord_tones(EXAMPLE.root, EXAMPLE.scale, c)
        s.text(mid, BOX_Y + 40, roman(EXAMPLE.root, EXAMPLE.scale, c), 4, WHITE, "middle", kind="val")
        for n, t in enumerate(tones):
            s.text(mid, BOX_Y + 64 + 15 * n, note_name(t), 5, WHITE, "middle", kind="val")
        if c.order or c.start != 1:
            seq = sequence(tones, EXAMPLE.octaves, c.order or EXAMPLE.order)
            first = note_name(seq[(c.start - 1) % len(seq)])
            s.text(mid, BOX_Y + 126, f"{c.order or 'Same'} {first}", 5, GREY_77, "middle", kind="val")
    s.outline(column_x(selected) + 2, BOX_Y + 2, COL - 7, BOX_H - 4, WHITE)


def chords_page() -> Screen:
    s = popup("Arp Fill: Chords", "Chords")
    chords = EXAMPLE.chords
    selected = 1
    chord_row(s, chords, selected)
    c = chords[selected]
    clist(s, 0, [str(i + 1) for i in range(len(chords))], selected, kind="val", y=LOWER_Y, h=LOWER_H)
    degrees = [f"{d} {roman(EXAMPLE.root, EXAMPLE.scale, Chord(d))}" for d in range(1, 8)]
    clist(s, 1, degrees, c.degree - 1, kind="val", y=LOWER_Y, h=LOWER_H)
    clist(s, 2, TYPES, TYPES.index(c.type), y=LOWER_Y, h=LOWER_H)
    clist(s, 3, INVERSIONS, c.inversion, y=LOWER_Y, h=LOWER_H)
    clist(s, 4, [str(n) for n in range(1, 129)], c.steps - 1, kind="val", y=LOWER_Y, h=LOWER_H)
    for i in (5, 6, 7):
        cover(s, i, LOWER_Y, LOWER_H)
    label(s, 0, "Chord", f"{selected + 1}/{len(chords)}")
    label(s, 1, "Degree", roman(EXAMPLE.root, EXAMPLE.scale, Chord(c.degree)))
    label(s, 2, "Type", c.type, kind2="lbl")
    label(s, 3, "Inversion", INVERSIONS[c.inversion], kind2="lbl")
    label(s, 4, "Steps", str(c.steps))
    common_buttons(s, "Chords")
    frame_column(s, 4, LOWER_Y, LOWER_H)
    mark_page(s)
    return s


def chord_arp_page() -> Screen:
    s = popup("Arp Fill: Chord Arp", "Chord Arp")
    chords = EXAMPLE.chords
    selected = 3
    chord_row(s, chords, selected)
    c = chords[selected]
    order = c.order or EXAMPLE.order
    seq = sequence(chord_tones(EXAMPLE.root, EXAMPLE.scale, c), EXAMPLE.octaves, order)
    clist(s, 0, [str(i + 1) for i in range(len(chords))], selected, kind="val", y=LOWER_Y, h=LOWER_H)
    clist(s, 1, CHORD_ORDERS, CHORD_ORDERS.index(c.order or "Same"), y=LOWER_Y, h=LOWER_H)
    clist(s, 2, [f"{n + 1} {note_name(t)}" for n, t in enumerate(seq)], c.start - 1, kind="val", y=LOWER_Y,
          h=LOWER_H)
    for i in (3, 4, 5, 6, 7):
        cover(s, i, LOWER_Y, LOWER_H)
    label(s, 0, "Chord", f"{selected + 1}/{len(chords)}")
    label(s, 1, "Order", c.order or "Same", kind2="lbl")
    label(s, 2, "Start", note_name(seq[c.start - 1]))
    label(s, 3, "Add")
    label(s, 4, "Delete")
    common_buttons(s, "Chord Arp")
    frame_column(s, 2, LOWER_Y, LOWER_H)
    mark_page(s)
    return s


# ---- the Library page ------------------------------------------------------------------------------------
def library_page() -> Screen:
    s = popup("Arp Fill: Library", "Library")
    clist(s, 0, SAVED_CHORDS, SAVED_CHORDS.index(EXAMPLE_NAME), kind="val", width=2)
    clist(s, 2, SAVED_RHYTHMS, 0, kind="val", width=2)
    for i in (4, 5, 6, 7):
        cover(s, i)
    label(s, 0, "Chords", EXAMPLE_NAME)
    label(s, 1, "Save")
    label(s, 2, "Rhythms", SAVED_RHYTHMS[0])
    label(s, 3, "Save")
    label(s, 4, "Delete")
    common_buttons(s, "Library")
    frame_column(s, 0, width=2)
    mark_page(s)
    return s


# ---- Config: Project Settings -> Arp Fill, and Config -> Mods -> Arp Fill ---------------------------------
BASE = ["Project Settings", "General", "MIDI", "USB", "Metronome", "Firmware", "Mods", "Info"]


def config_screen(title: str, base: int, group: str, items: list[str], values: list[str], selected: int) -> Screen:
    """cConfigEditor with a group open: the base groups, the group's items and values framed (as Global Swing's)"""
    s = Screen(title)
    s.title_bar("Config")
    s.new_list(1, 29, COL * 2 - 3, 394, BASE, selected=base)
    s.new_list(COL * 2 + 1, 29, COL * 4 - 3, 394, items, values=values, selected=selected)
    s.cover(COL * 6 + 1, 29, COL * 2 - 2, 394)
    s.frame(COL * 2 + 1, 31, COL * 4 - 3, 391)
    s.bottom_bar(0b11000100)
    s.button(0, BASE[base], x=COL)
    s.arrow(COL / 2 - 30, 444, up=True)
    s.arrow(COL * 1.5 + 30, 444, up=False)
    s.button(3, group, x=COL * 4)
    s.arrow(COL * 2.5, 444, up=True)
    s.arrow(COL * 5.5, 444, up=False)
    s.button(6, "Back", color=GREY_77)
    s.button(7, "Enter", color=GREY_77)
    s.mark(COL * 2 + 4, 33, COL * 4 - 9, len(items) * 27)
    s.mark(COL * 3 + 3, 428, COL * 2 - 6, 48)
    return s


# ---- the Rhythm page -------------------------------------------------------------------------------------
CUSTOM_RHYTHM = [100, REST, 60, 60, 100, TIE, REST, 80, 100, REST, 60, TIE, TIE, REST, 100, 40]
# Instr per rhythm step: the pattern's instrument text, or None for Default (the fill's instrument).
# Steps 5 and 9 play MIDI 2 (CE's list says "MIDI %d"; the pattern shows M02).
CUSTOM_INSTR = {4: ("MIDI 2", "M02"), 8: ("MIDI 2", "M02")}


def rhythm_page() -> Screen:
    s = popup("Arp Fill: Rhythm", "Rhythm")
    cursor = 4
    # the mod's step row: 16 cells a row, two rows for up to 32 steps
    cell_w, top, cell_h = 49, LIST_Y, 140
    s.cover(1, top, 797, LIST_H, GREY_0A)
    for row in range(2):
        y = top + 8 + row * (cell_h + 36)
        for i in range(16):
            n = row * 16 + i
            x = 8 + i * cell_w
            inside = n < len(CUSTOM_RHYTHM)
            s.rect(x, y, cell_w - 6, cell_h, GREY_08 if inside else BLACK)
            if inside:
                v = CUSTOM_RHYTHM[n]
                if v == TIE:
                    s.rect(x + 4, y + cell_h - 14, cell_w - 14, 10, GREY_57)  # a bar at the foot of its box
                elif v == REST:
                    s.parts.append(f'<circle cx="{x + (cell_w - 6) / 2:g}" cy="{y + cell_h - 10:g}" r="3" fill="{GREY_57}"/>')
                else:
                    hgt = (cell_h - 8) * v // 100
                    s.rect(x + 4, y + cell_h - hgt - 4, cell_w - 14, hgt, WHITE)
            s.text(x + (cell_w - 6) / 2, y + cell_h + 11, str(n + 1), 5, GREY_57 if inside else GREY_33, "middle",
                   kind="val")
            if inside and n in CUSTOM_INSTR:
                s.text(x + (cell_w - 6) / 2, y + cell_h + 26, CUSTOM_INSTR[n][1], 5, WHITE, "middle", kind="val")
            if n == cursor:
                s.frame(x - 2, y - 2, cell_w - 2, cell_h + 4)
    label(s, 0, "Rhythm", "Custom", kind2="lbl")
    label(s, 1, "Length", str(len(CUSTOM_RHYTHM)))
    label(s, 2, "Step", str(cursor + 1))
    label(s, 3, "Level", "100%")
    label(s, 4, "Instr", CUSTOM_INSTR[cursor][0] if cursor in CUSTOM_INSTR else "Default")
    common_buttons(s, "Rhythm")
    s.frame(column_x(4), 423, COL - 1, 55)
    mark_page(s)
    return s


# ---- the Pattern page, and after Fill --------------------------------------------------------------------
def with_arp(p: Pattern, written: dict, track: int, instr: str, fx: bool) -> Pattern:
    for step, w in written.items():
        st = Step(w.note, "--" if w.note == "OFF" else instr, m=w.m, v=w.v)
        if fx and w.q is not None:
            st.fx1 = f"q{w.q:3d}"   # Gate Length in FX 1, FX 2 empty
        p.tracks[track][step] = st
    return p


def pattern_page() -> Screen:
    p = with_arp(drums(), fill(EXAMPLE, 64), 0, "S1", True)
    s = pattern_screen("Arp Fill: Pattern page", p, cursor_step=CURSOR_ROW - 1, cursor_track=0, column=0,
                       right_label="Arp Fill", names_kind="demo", state="play")
    s.rect(1, 425, 797, 54, GREY_0A)
    s.bottom_bar()
    label(s, 0, "Root", note_name(EXAMPLE.root))
    label(s, 1, "Chords", EXAMPLE_NAME)
    label(s, 2, "Time", EXAMPLE.time, kind2="lbl")
    label(s, 3, "Gate", f"{EXAMPLE.gate}%")
    label(s, 4, "Order", EXAMPLE.order, kind2="lbl")
    common_buttons(s, "Pattern")
    s.frame(column_x(3), 423, COL - 1, 55)
    # Arp Fill's blue line round the page, under the title bar (arpfillCe.cpp, border())
    s.parts.append('<rect x="1.5" y="30.5" width="797" height="448" fill="none" stroke="#2F9BFF" stroke-width="3"/>')
    s.mark(OFFSET + 1, POS_Y + 27, TRACK_W - 2, STEP_H * 15 - 28)
    s.mark(2, 427, 796, 50)
    s.mark(560, 3, 236, 22)
    return s


PER_BAR = Settings(root=48, scale=2, chords=[Chord(1)], octaves=1, order="Up", time="5/bar", gate=50, velocity=80)


def per_bar_after() -> Screen:
    p = drums()
    p.length = 16
    with_arp(p, fill(PER_BAR, 16), 0, "S1", False)
    s = pattern_screen("Arp Fill: 5/bar after Fill", p, cursor_step=CURSOR_ROW - 1, cursor_track=0, column=2,
                       mic_vol=True, right_label="Micro-move", names_kind="demo")
    from patternscreen import page1
    page1(s, p)
    x = OFFSET + 1
    s.mark(x, POS_Y + 27, TRACK_W - 2, STEP_H * 15 - 28)
    return s


def main() -> None:
    write("arpfill-button.svg", button_screen(),
          "Page 3 of the Pattern screen's bottom bar with Humanize, Copy to New, Trk Len, Visual and Arp Fill")
    write("arpfill-notes.svg", notes_page(),
          "Arp Fill's Notes page: Root A3, Scale Minor, Chords Verse (saved on the card), Octaves 1, Order Up-Down")
    write("arpfill-timing.svg", timing_page("1/16", "Arp Fill: Timing"),
          "Arp Fill's Timing page: Time 1/16, Gate 50%, Velocity 80, Rhythm Straight, Place Exact")
    write("arpfill-perbar.svg", timing_page("5/bar", "Arp Fill: Timing, 5/bar"),
          "Arp Fill's Timing page with Time 5/bar, from the list's notes-per-bar part")
    write("arpfill-tnames.svg", timing_page("3/16", "Arp Fill: Timing, triplet and dotted names", alt=True),
          "Arp Fill's Timing page with Time names set to Triplet, dotted: 3/16 shows as 1/8D")
    write("arpfill-chords.svg", chords_page(),
          "Arp Fill's Chords page: four chords of 16, 8, 8 and 32 steps, chord 2 selected: VI, Triad, 1st, 8 steps")
    write("arpfill-chordarp.svg", chord_arp_page(),
          "Arp Fill's Chord Arp page: chord 4 selected, Order Down, Start on its 2nd note")
    write("arpfill-rhythm.svg", rhythm_page(),
          "Arp Fill's Rhythm page: a 16-step Custom rhythm with hits, rests and ties, step 5 selected")
    write("arpfill-library.svg", library_page(),
          "Arp Fill's Library page: the progressions and rhythms saved on the card")
    write("arpfill-pattern.svg", pattern_page(),
          "Arp Fill's Pattern page while the pattern plays: the arp written in track 1, the settings below")
    write("arpfill-after.svg", per_bar_after(),
          "After Fill with Time 5/bar: five notes in 16 steps, placed with Micro-move, ended with OFF")
    write("arpfill-bar.svg", config_screen("Arp Fill: Project Settings", 0, "Arp Fill",
                                           ["Bar length", "Rests and ties"], ["Metronome", "Mute note"], 0),
          "Config, Project Settings, Arp Fill: Bar length Metronome, Rests and ties Mute note")
    write("arpfill-names.svg", config_screen("Arp Fill: Config, Mods", 6, "Arp Fill", ["Arp Fill", "Time names"],
                                             ["On", "Fractions"], 1),
          "Config, Mods, Arp Fill: the switch for new projects, and Time names Fractions")


if __name__ == "__main__":
    main()

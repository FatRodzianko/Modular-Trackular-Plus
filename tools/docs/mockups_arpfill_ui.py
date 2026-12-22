# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The screens proposed, and approved, for the fixes in docs/mt/ARPFILL_UI_AUDIT.md, in docs/mt/arpfill-ui/. The
fixes are built since; the user page's mockups (docs/mods/img) are mockups_arpfill.py's.

Every color is read from core/source/Themes.cpp by the theme role it takes, so a mockup can't show a color
the theme doesn't have. The screens are in Config's Hexadecimal numbering, where the changed numbers show.

    python tools/docs/mockups_arpfill_ui.py
"""
from __future__ import annotations

import re
from pathlib import Path

import patternscreen
from arpfill_model import REST, SCALE_NAMES, TIE, TYPE_NAMES, Chord, chord_tones, fill, inversion_name, note_name, \
    roman, sequence, voiced, voicing_rows
from mockups_arpfill import (ADDED_NOTE, BOX_H, BOX_Y, CUSTOM_FX, CUSTOM_INSTR, CUSTOM_RHYTHM, EXAMPLE, EXAMPLE_NAME,
                             FX_ROW, LIST_H, LIST_Y, LOWER_H, LOWER_Y, PAGES, PROGRESSIONS, SAVED_CHORDS, column_x,
                             drums, fx_text, numbers, times, with_arp)
from svgscreen import COL, Screen, text_width

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "mt" / "arpfill-ui"


# ---- CE's themes, from the source ---------------------------------------------------------------------------
def read_theme(name: str) -> dict:
    src = (ROOT / "core/source/Themes.cpp").read_text(encoding="utf-8", errors="replace")
    src = re.sub(r"//[^\n]*", "", src)
    consts = {n: v for n, v in re.findall(r"constexpr uint32_t (\w+) = (\w+);", src)}

    def value(word: str) -> str:
        while word in consts:
            word = consts[word]
        return f"#{int(word, 16):06X}" if word.lower().startswith("0x") else word

    body = re.search(r"constexpr Theme " + name + r"\s*=\s*\{(.*?)\n\};", src, re.S).group(1)
    theme: dict = {}
    for role, many, one in re.findall(r"\.(\w+)\s*=\s*(?:\{([^}]*)\}|(\w+))", body):
        theme[role] = [value(w) for w in re.findall(r"\w+", many)] if many else value(one)
    return theme


def mixed(a: str, b: str, percent: int) -> str:
    """percent of the way from a to b, as arpfillCe.cpp's mixed()"""
    parts = [(int(a[i:i + 2], 16), int(b[i:i + 2], 16)) for i in (1, 3, 5)]
    return "#" + "".join(f"{p + int((q - p) * percent / 100):02X}" for p, q in parts)


ORIGINAL, MONOCHROME = read_theme("themeDefault"), read_theme("themeWhiteout")


class Themed(Screen):
    """svgscreen's Screen with each control in its theme role's colors"""
    theme = ORIGINAL

    def __init__(self, title: str):
        super().__init__(title)
        t = self.theme
        self.rect(0, 0, 800, 480, t["backgroundColor"])
        self.fades = t["bottomScreenShadow"] != "0"
        self.shade = t["barShadow"] != "0"

    def text(self, x, y, s, font=1, color="#FFFFFF", anchor="start", kind="lbl", middle=True):
        if x in (3, 799 - 23) and font == 1 and kind == "val":      # the pattern's row numbers, as patternscreen draws
            s = f"{int(s) - 1:02X}"
        super().text(x, y, s, font, color, anchor, kind, middle)

    def title_bar(self, title, right="", right_kind="val", title_kind="lbl"):
        fg, bg, line, _ = self.theme["topBarLabelColors"]
        self.rect(0, 0, 800, 28, bg)
        self.line(0, 28.5, 800, 28.5, line)
        self.text(9, 13, "Pattern 01", 4, fg, kind="val")
        if right:
            self.text(790, 13, right, 4, fg, "end", right_kind)

    def song_timer(self, minutes=0, seconds=0, pattern=1, step=0, state="stop"):
        fg = self.theme["songTimerLabelColors"][0]
        lead = f"{minutes:3d}m:{seconds:02d}s "
        gx = 280 + text_width(lead, 4)
        self.text(280, 13, lead, 4, fg, kind="val")
        if state == "stop":
            self.rect(gx + 6, 7, 4, 12, fg)                          # the font's glyph for stopped, two bars
            self.rect(gx + 13, 7, 4, 12, fg)
        else:
            self.poly([(gx + 4, 6), (gx + 17, 13), (gx + 4, 20)], fg)
        self.text(gx + text_width("  ", 4) + 6, 13, f"P{pattern:02X}.{max(step - 1, 0):02X}", 4, fg, kind="val")

    def bottom_bar(self, separators=255):
        line, bg, _ = self.theme["bottomButtonsBgColors"]
        self.rect(1, 425, 797, 54, bg)
        for i in range(1, 8):
            if separators & (1 << i):
                self.line(COL * i + 0.5, 438.5, COL * i + 0.5, 479, line)

    def block(self, x, y, w, h, color):
        """A panel with the fade at its foot, where the theme has one"""
        self.rect(x, y, w, h, color)
        if self.fades:
            self.parts.append(f'<rect x="{x:g}" y="{y + h - 10:g}" width="{w:g}" height="12" fill="url(#shadow)"/>')

    def cover(self, x, y, w, h, color=None):
        self.block(x, y, w, h, color or self.theme["activeBarColors"][4])

    def bar(self, x, y, w, h, value, centre=False):
        fg, _, _, box, bg = self.theme["activeBarColors"]
        self.block(x, y, w, h, bg)
        self.rect(x + 10, y + 11, w - 20, h - 25, box)
        if self.shade:
            self.parts.append(f'<rect x="{x + 10:g}" y="{y + 11:g}" width="8" height="{h - 25:g}" fill="url(#barShade)"/>')
        up = (h - 25) * value // 100
        self.rect(x + 11, y + 10 + h - 25 - up, w - 22, up, fg)

    def frame(self, x, y, w, h):
        self.outline(x, y, w, h, self.theme["frameColors"][0], 1.5)

    def rows(self, x, y, w, h, rows, at, lines, start=None, own=10**6, kind="lbl", role="activeListColors"):
        """A CE list: its background, the selected row's box, the rows and a scroll bar when it's longer"""
        normal, _, thumb, bg, fg, _, track = self.theme[role]
        lines = min(lines, len(rows))
        if start is None:
            start = max(0, min(at - lines // 2, len(rows) - lines))
        self.block(x, y, w, h, bg)
        scroll = len(rows) > lines
        end = x + w - (9 if scroll else 3)
        self.outline(x + 3, y + 4 + (at - start) * 27, end - x - 3, 27, normal, 1)
        clip = f"clip{len(self.parts)}"
        self.parts.append(f'<clipPath id="{clip}"><rect x="{x + 13}" y="{y + 4}" width="{end - 7 - x - 13}" '
                          f'height="{27 * lines}"/></clipPath><g clip-path="url(#{clip})">')
        for r in range(lines):
            s = rows[start + r]
            self.text(x + 13, y + 4 + 27 * r + 13.5, s, 1, fg,
                      kind="val" if start + r >= own or s != s.rstrip() else kind)
        self.parts.append("</g>")
        if scroll:
            sy, sh = y + 8, h - 14
            th = sh * lines // len(rows)
            self.rect(x + w - 6, sy, 3, sh, track)
            self.rect(x + w - 5.5, sy + 2 + (sh - th) * start / len(rows), 2, th, thumb)

    def label(self, i, top, below="", kind2="val", colors="activeLabelsColors"):
        c = self.theme[colors]
        cx = COL * i + COL / 2
        if not below:
            self.text(cx, 451, top, 3, c[0], "middle")
        else:
            self.text(cx, 441, top, 3, c[0], "middle")
            self.text(cx, 461, below, 2, c[3], "middle", kind2)

    def two_lines(self, i, top, below):
        c = self.theme["activeButtonLabelsColors"]
        self.text(COL * i + COL / 2, 441, top, 3, c[0], "middle")
        self.text(COL * i + COL / 2, 461, below, 3, c[3], "middle")

    def common(self, page):
        c = self.theme["moreButtonColors"]
        self.text(COL * 5.5, 441, "More", 3, c[0], "middle")
        for d in range(len(PAGES)):                                 # CE's own dots (label.cpp)
            self.parts.append(f'<circle cx="{COL * 5.5 - 39 + 13 * d:g}" cy="463" r="3" '
                              f'fill="{c[2] if d == PAGES.index(page) else c[3]}"/>')
        self.label(6, "Cancel")
        self.label(7, "Fill")

    def svg(self, desc=""):
        t = self.theme
        out = super().svg(desc)
        # the fades run from the panel's own color to black, as CE's do
        shadow = (f'<linearGradient id="shadow" x1="0" y1="0" x2="0" y2="1"><stop offset="0" '
                  f'stop-color="{t["activeBarColors"][4]}"/><stop offset="1" stop-color="#000000"/></linearGradient>')
        out = re.sub(r'<linearGradient id="shadow".*?</linearGradient>', shadow, out)
        if not self.fades:
            out = re.sub(r'<rect [^>]*fill="url\(#shadow\)"/>\n?', "", out)
        return out


def popup(page: str) -> Themed:
    s = Themed(f"Arp Fill: {page}")
    t = s.theme
    s.title_bar("")
    s.song_timer()
    s.rect(0, 32, 800, 389, t["patternFillBgLabelColors"][1])
    s.rect(0, 29, 799, 26, t["topBarLabelColors"][1])
    s.text(4, 41, f" Arp Fill: {page}", 4, t["topBarLabelColors"][0], kind="lbl")
    s.bottom_bar()
    return s


def hexed(n: int) -> str:
    return f"{n:02X}"


# ---- the pages ---------------------------------------------------------------------------------------------
def key_page() -> Themed:
    s = popup("Key & Timing")
    rows = times()
    s.bar(column_x(0), LIST_Y, COL - 3, LIST_H, EXAMPLE.root * 100 // 127)
    s.rows(column_x(1), LIST_Y, COL - 3, LIST_H, SCALE_NAMES, EXAMPLE.scale, 13)
    s.rows(column_x(2), LIST_Y, COL - 3, LIST_H, rows, rows.index(EXAMPLE.time), 13)
    s.bar(column_x(3), LIST_Y, COL - 3, LIST_H, EXAMPLE.gate)
    s.bar(column_x(4), LIST_Y, COL - 3, LIST_H, EXAMPLE.velocity)
    for i in (5, 6, 7):
        s.cover(column_x(i), LIST_Y, COL - 3, LIST_H)
    s.label(0, "Root", note_name(EXAMPLE.root))
    s.label(1, "Scale", SCALE_NAMES[EXAMPLE.scale], "lbl")
    s.label(2, "Time", EXAMPLE.time, "lbl")
    s.label(3, "Gate", f"{EXAMPLE.gate} %")
    s.label(4, "Velocity", str(EXAMPLE.velocity))
    s.common("Key & Timing")
    s.frame(column_x(3), LIST_Y, COL - 3, LIST_H)
    s.mark(COL * 3 + 12, 452, 76, 18)
    return s


def chord_row(s: Themed, chords: list[Chord], selected: int) -> None:
    t = s.theme
    text, small, order = t["activeListColors"][5], t["patternTrackerColors"][16], t["activeLabelsColors"][0]
    tones_of = voiced(EXAMPLE.root, EXAMPLE.scale, chords)
    for i in range(8):
        x = column_x(i)
        s.cover(x, BOX_Y, COL - 3, BOX_H)
        if i >= len(chords):
            continue
        c, tones, mid = chords[i], tones_of[i], x + (COL - 3) / 2
        s.text(x + 8, BOX_Y + 14, str(i + 1), 5, small, kind="val")
        s.text(x + COL - 12, BOX_Y + 14, hexed(c.steps), 5, small, "end", "val")
        name = "Custom" if c.type == "Custom" else roman(EXAMPLE.root, EXAMPLE.scale, c)
        s.text(mid, BOX_Y + 40, name, 4, text, "middle", "val")
        for n, tone in enumerate(tones):
            s.text(mid, BOX_Y + 64 + 15 * n, note_name(tone), 5, text, "middle", "val")
        if c.order or c.start != 1:
            seq = sequence(tones, EXAMPLE.octaves, c.order or EXAMPLE.order)
            s.text(mid, BOX_Y + 126, f"{c.order or 'Same'} {note_name(seq[(c.start - 1) % len(seq)])}", 5, order,
                   "middle", "val")
    s.outline(column_x(selected) + 3, BOX_Y + 3, COL - 9, BOX_H - 6, t["activeListColors"][0], 2)


def lower(s: Themed, i: int, rows: list[str], at: int, own: int = 10**6, kind: str = "val") -> None:
    s.rows(column_x(i), LOWER_Y, COL - 3, LOWER_H, rows, at, 7, own=own, kind=kind)


def chords_page() -> Themed:
    s = popup("Chords")
    chords, selected = EXAMPLE.chords, 1
    chord_row(s, chords, selected)
    rows = PROGRESSIONS + SAVED_CHORDS
    lower(s, 0, rows, rows.index(EXAMPLE_NAME), own=len(PROGRESSIONS), kind="lbl")
    lower(s, 1, numbers(len(chords)), selected)
    lower(s, 2, [hexed(n + 1) for n in range(128)], chords[selected].steps - 1)
    for i in range(3, 8):
        s.cover(column_x(i), LOWER_Y, COL - 3, LOWER_H)
    s.label(0, "Progression", EXAMPLE_NAME)
    s.label(1, "Chord", f"{selected + 1}/{len(chords)}")
    s.label(2, "Steps", hexed(chords[selected].steps))
    s.two_lines(3, "Add", "Chord")
    s.two_lines(4, "Delete", "Chord")
    s.common("Chords")
    s.frame(column_x(0), LOWER_Y, COL - 3, LOWER_H)
    for i in range(len(chords)):
        s.mark(column_x(i) + 68, BOX_Y + 6, 21, 15, pad=1)
    s.mark(column_x(2) + 3, LOWER_Y + 4, 90, 189, pad=0)
    s.mark(COL * 2 + 30, 452, 40, 18)
    return s


def edit_page() -> Themed:
    s = popup("Edit Chord")
    chords, selected = list(EXAMPLE.chords), 1
    c = chords[selected]
    tones = sorted(chord_tones(EXAMPLE.root, EXAMPLE.scale, c) + [ADDED_NOTE])
    base = chord_tones(EXAMPLE.root, EXAMPLE.scale, Chord(c.degree))[0]
    c = chords[selected] = Chord(c.degree, "Custom", steps=c.steps, own=tuple(t - base for t in tones))
    chord_row(s, chords, selected)
    voicings = voicing_rows(c, len(tones))
    lower(s, 0, ["All"] + numbers(len(chords)), selected + 1)
    lower(s, 1, [f"{d} {roman(EXAMPLE.root, EXAMPLE.scale, Chord(d))}" for d in range(1, 8)], c.degree - 1)
    lower(s, 2, TYPE_NAMES, TYPE_NAMES.index(c.type), kind="lbl")
    lower(s, 3, voicings, voicings.index(inversion_name(c.inversion)), kind="lbl")
    lower(s, 4, [note_name(t) for t in tones], tones.index(ADDED_NOTE))
    for i in (5, 6, 7):
        s.cover(column_x(i), LOWER_Y, COL - 3, LOWER_H)
    hint = s.theme["activeLabelsColors"][0]
    s.text(COL * 5 + 14, LOWER_Y + 20, "Pads: add or remove a note", 1, hint)
    s.text(COL * 5 + 14, LOWER_Y + 47, "Delete: remove this note", 1, hint)
    s.label(0, "Chord", f"{selected + 1}/{len(chords)}")
    s.label(1, "Degree", roman(EXAMPLE.root, EXAMPLE.scale, Chord(c.degree)))
    s.label(2, "Type", c.type, "lbl")
    s.label(3, "Voicing", inversion_name(c.inversion), "lbl")
    s.label(4, "Notes", note_name(ADDED_NOTE))
    s.common("Edit Chord")
    s.frame(column_x(4), LOWER_Y, COL - 3, LOWER_H)
    s.mark(COL * 5 + 9, LOWER_Y + 8, 236, 52)
    return s


def rhythm_page(fx: bool = False, held: bool = False) -> Themed:
    s = popup("Rhythm, step Fx" if fx else "Rhythm")
    t = s.theme
    cursor = 2 if fx else 4
    fg, _, _, box, panel = t["activeBarColors"]
    past, text = t["patternFillBgLabelColors"][1], t["activeListColors"][5]
    number, number_off, mark = t["patternTrackerColors"][16], t["inactiveLabelsColors"][0], mixed(box, fg, 45)
    s.block(1, LIST_Y, 797, LIST_H, panel)
    w, h = 43, 124
    for n in range(32):
        if held and n % 16 >= 12:
            continue
        x, y = 8 + n % 16 * 49, LIST_Y + 8 + n // 16 * (h + 52)
        mid = x + w / 2
        inside = n < len(CUSTOM_RHYTHM)
        s.rect(x, y, w, h, box if inside else past)
        if inside:
            if s.shade:                                             # a CE bar's left edge (controlStyleGradient)
                s.parts.append(f'<rect x="{x}" y="{y}" width="8" height="{h}" fill="url(#barShade)"/>')
            v = CUSTOM_RHYTHM[n]
            if v == TIE:
                s.rect(x + 4, y + h - 14, w - 8, 10, mark)
            elif v == REST:
                s.rect(mid - 3, y + h - 13, 6, 6, mark)
            else:
                up = (h - 8) * v // 100
                s.rect(x + 4, y + h - 4 - up, w - 8, up, fg)
        s.text(mid, y + h + 11, hexed(n), 5, number if inside else number_off, "middle", "val")
        if inside and n in CUSTOM_INSTR:
            s.text(mid, y + h + 26, CUSTOM_INSTR[n][1], 5, text, "middle", "val")
        if inside and n in CUSTOM_FX:
            s.text(mid, y + h + 41, fx_text(*CUSTOM_FX[n]), 5, text, "middle", "val")
        if n == cursor:
            s.frame(x - 2, y - 2, w + 4, h + 4)
    if not held:
        hint = "Instrument: Level and Instrument" if fx else "Fx 1 or Fx 2: step Fx"
        s.text(792, 41, hint, 1, t["topBarLabelColors"][0], "end")
    s.label(0, "Rhythm", "Custom", "lbl")
    s.label(1, "Length", hexed(len(CUSTOM_RHYTHM)))
    s.label(2, "Step", hexed(cursor))
    if fx:
        kind, value = CUSTOM_FX[cursor]
        s.label(3, "Fx", FX_ROW[kind], "lbl")
        s.label(4, "Fx Value", str(value))
    else:
        s.label(3, "Level", "100 %")
        s.label(4, "Instrument", CUSTOM_INSTR[cursor][0])
    s.common("Rhythm")
    s.frame(column_x(4), 423, COL - 3, 55)
    if held:                                                        # CE's Instrument popup, on a MIDI track
        s.rect(601, 0, 199, 480, t["stepPopupBgLabelColor"][1])
        s.rect(601, 0, 199, 28, t["stepPopupTitleLabelColor"][1])
        s.text(620, 14, "Instruments", 4, t["stepPopupTitleLabelColor"][0])
        rows = ["Default"] + [f"Synth {n} (ACD)" for n in (1, 2, 3)] + [f"{50 + n}. MIDI Channel {n}" for n in range(1, 17)]
        s.rows(601, 30, 198, 390, rows, 5, 14, 0, kind="val", role="stepPopupListColor")
        s.mark(604, 34, 184, 378, pad=0)
        return s
    if fx:
        s.mark(4, 32, 280, 20, pad=0)
        s.mark(COL * 3 + 4, 429, 192, 45, pad=0)
    else:
        s.mark(610, 32, 187, 20, pad=0)
        s.mark(COL * 3 + 22, 452, 56, 18)
    s.mark(COL + 25, 452, 150, 18)
    for row in range(2):
        s.mark(5, LIST_Y + 8 + row * 176 + h + 4, 786, 14, pad=0)
    return s


def pattern_page() -> Themed:
    t = Themed.theme
    p = patternscreen
    c = t["patternTrackerColors"]
    p.Screen = Themed
    p.C_NAMES, p.C_BG, p.C_NOTE, p.C_INSTR, p.C_FX1, p.C_FX2 = c[:6]
    p.C_NOTE_OFF, p.C_INSTR_OFF, p.C_FX1_OFF, p.C_FX2_OFF, p.RED, p.C_DIVIDER, p.C_INACTIVE = c[6:13]
    p.C_SELTEXT, p.C_LINES, p.C_STEPNUM, p.C_TRACK = c[14], c[15], c[16], c[19]
    p.NORMAL, p.EMPTY = tuple(c[2:6]), tuple(c[6:10])
    p.DIMMED = (None, None, p.dim(c[8], c[1]), p.dim(c[9], c[1]))
    s = p.pattern_screen("Arp Fill: Pattern page", with_arp(drums(), fill(EXAMPLE, 64), 0, "S1", True),
                         cursor_step=p.CURSOR_ROW - 1, cursor_track=0, column=0, right_label="Arp Fill",
                         names_kind="demo", state="play")
    s.bottom_bar()
    s.label(0, "Root", note_name(EXAMPLE.root))
    s.label(1, "Progression", EXAMPLE_NAME)
    s.label(2, "Time", EXAMPLE.time, "lbl")
    s.label(3, "Gate", f"{EXAMPLE.gate} %")
    s.label(4, "Order", EXAMPLE.order, "lbl")
    s.common("Pattern")
    s.frame(column_x(3), 423, COL - 3, 55)
    s.parts.append(f'<rect x="1.5" y="30.5" width="797" height="448" fill="none" stroke="{t["cyan"]}" stroke-width="3"/>')
    return s


def library_page(dialog: str) -> Themed:
    s = popup("Library")
    t = s.theme
    s.rows(column_x(0), LIST_Y, COL - 3, LIST_H, ["Chords", "Rhythms"], 0, 13)
    s.rows(column_x(1), LIST_Y, COL * 4 - 3, LIST_H, SAVED_CHORDS, 1, 13, own=0)
    for i in (5, 6, 7):
        s.cover(column_x(i), LIST_Y, COL - 3, LIST_H)
    s.frame(column_x(1), LIST_Y, COL * 4 - 3, LIST_H)
    fg, bg, _ = t["popupTextColors"]
    s.rect(200, 200, 400, 80, bg)
    if dialog == "delete":
        s.text(400, 226, "Do you want to delete file:", 1, fg, "middle")
        s.text(400, 253, f'"{EXAMPLE_NAME}"?', 1, fg, "middle", "val")
        c = t["highlightedButtonLabelsColors"]
        for i, name in ((6, "Cancel"), (7, "Delete")):
            s.rect(COL * i + 3, 424, COL - 6, 55, c[1])
            s.text(COL * i + 50, 451, name, 3, c[0], "middle")
        s.mark(210, 243, 380, 20, pad=0)
        s.mark(COL * 6 + 5, 427, 190, 49, pad=0)
        return s
    s.text(400, 240, "Save failed", 1, fg, "middle")
    s.label(0, "Show", "Chords", "lbl")
    for i, name in ((1, "Name"), (2, "Load"), (3, "Save"), (4, "Delete")):
        s.label(i, name)
    s.common("Library")
    s.mark(340, 229, 120, 22, pad=0)
    return s


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    def write(name: str, s: Themed, desc: str) -> None:
        (OUT / name).write_text(s.svg(desc), encoding="utf-8", newline="\n")
        print("wrote", name)

    write("key.svg", key_page(), "Key & Timing: Gate reads 50 %, with CE's space")
    write("chords.svg", chords_page(), "Chords in Hexadecimal: Steps, its list and the boxes read 08, 10 and 20")
    write("editnotes.svg", edit_page(), "Edit Chord on Notes: the two hints stay, in the theme's label color")
    write("rhythm.svg", rhythm_page(), "Rhythm in Hexadecimal: steps 00 to 1F, Length 10, Step 04, Level 100 %, Fx in the hint")
    write("stepfx.svg", rhythm_page(fx=True), "Rhythm's step Fx view: Fx and Fx Value")
    write("midilist.svg", rhythm_page(held=True), "The held instrument list on a MIDI track: Default, the synths and MIDI")
    write("pattern.svg", pattern_page(), "The Pattern page with its border in the theme's cyan")
    write("delete.svg", library_page("delete"), "The delete question with CE's quotes and its Cancel and Delete buttons")
    write("savefailed.svg", library_page("failed"), "The message Save failed")
    Themed.theme = MONOCHROME
    write("mono-chords.svg", chords_page(), "Chords on the Monochrome theme")
    write("mono-editnotes.svg", edit_page(), "Edit Chord on the Monochrome theme")
    write("mono-rhythm.svg", rhythm_page(), "Rhythm on the Monochrome theme")
    write("mono-pattern.svg", pattern_page(), "The Pattern page on the Monochrome theme")


if __name__ == "__main__":
    main()

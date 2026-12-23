# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The screens drawn for TR T0T's fixes (docs/mt/TRTOT_PLAN.md 4.11 and 4.12), in docs/mt/trtot-ui/: approved on
2026-12-22 and built as drawn. The setting and the delete question are the user page's too (docs/mods/img); the rest
of that page's mockups are mockups_trtot.py's.

Every color is read from core/source/Themes.cpp by the theme role it takes, the roles Arp Fill 1.3 uses
(mockups_arpfill_ui.py, whose themed controls these are).

    python tools/docs/mockups_trtot_ui.py
"""
from __future__ import annotations

import re
from pathlib import Path

from cethemes import ANNIVERSARY, MONOCHROME, ORIGINAL, Roles
from mockups_arpfill import BASE, FX_LONG, FX_ROW, FX_SHORT, LIST_H, LIST_Y, column_x, fx_text
from mockups_trtot import (BEAT, BEATS, BREAKS_KIT, HEAD, HOUSE, LAYOUTS, MUTED, NAME, PAGES, PERC_KIT, ROW_ORDER, SPEEDS,
                           STEP_FX, TABLE_X, VEL, accent, hits)
from svgscreen import BLACK, COL, Screen, text_width

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "mt" / "trtot-ui"


class Themed(Screen):
    """svgscreen's Screen with each control in its theme role's colors"""
    theme = ORIGINAL

    def __init__(self, title: str):
        super().__init__(title)
        t = self.theme
        self.rect(0, 0, 800, 480, t["backgroundColor"])
        self.fades = t["bottomScreenShadow"] != "0"
        self.shade = t["barShadow"] != "0"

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
            self.parts.append(f'<circle cx="{COL * 5.5 - 6.5 * (len(PAGES) - 1) + 13 * d:g}" cy="463" r="3" '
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


def popup(page: str, hint: str = "", warn: bool = False) -> tuple[Themed, Roles]:
    s = Themed(f"{NAME}: {page}")
    t, r = s.theme, Roles(s.theme)
    s.title_bar("")
    s.song_timer()
    s.rect(0, 32, 800, 389, r.gap)
    s.rect(0, 29, 799, 26, t["topBarLabelColors"][1])
    s.text(4, 41, f" {NAME}: {page}", 4, r.hint)
    if warn:                                              # black on yellow, as a soloed row's name: readable on any theme
        w = text_width(hint, 1)
        s.rect(792 - w - 8, 32, w + 14, 19, r.yellow)
        s.text(792, 41, hint, 1, BLACK, "end")
    elif hint:
        s.text(792, 41, hint, 1, r.hint, "end")
    s.bottom_bar()
    return s, r


# ---- the Beat page -----------------------------------------------------------------------------------------
def beat_page() -> Themed:
    s, r = popup("Beat")
    s.rows(column_x(0), LIST_Y, COL - 3, LIST_H, BEATS, 1, 13, 0)
    s.rows(column_x(1), LIST_Y, COL - 3, LIST_H, SPEEDS, 1, 13)
    s.rows(column_x(2), LIST_Y, COL - 3, LIST_H, LAYOUTS, 0, 13)
    x0, w = column_x(3), COL * 5 - 3
    s.cover(x0, LIST_Y, w, LIST_H, r.panel)
    s.text(x0 + 12, LIST_Y + 16, "House 1", 4, r.text, kind="val")
    s.text(x0 + w - 12, LIST_Y + 16, f"16 steps, filled over 32", 1, r.small, "end", "val")
    cell = (w - 60) / 16
    for k, row in enumerate(ROW_ORDER):
        y = LIST_Y + 40 + k * 40
        s.text(x0 + 12, y + 15, row, 3, r.text if row in HOUSE else r.off, kind="val")
        for i in range(16):
            x = x0 + 48 + i * cell
            s.rect(x, y, cell - 3, 30, r.beat if (i // 4) % 2 == 0 else r.cell)
            v = VEL.get(HOUSE.get(row, "-" * 16)[i], 0)
            if v:
                h = 26 * v // 100
                s.rect(x + 2, y + 28 - h, cell - 7, h, r.hit)
    s.label(0, "Beat", "House 1")
    s.label(1, "Speed", "Half", "lbl")
    s.label(2, "Layout", "Own", "lbl")
    s.common("Beat")
    s.frame(column_x(1), LIST_Y, COL - 3, LIST_H)
    s.mark(x0 + 240, LIST_Y + 6, 246, 20, pad=0)
    return s


# ---- the Steps page ----------------------------------------------------------------------------------------
LANE_X, CELL_W = 76, 45
STRIP_Y, NUM_Y, LANE_Y, LANE_H = 58, 82, 92, 82


def steps_page(first_row: int, page: int, cursor: tuple[str, int], framed: int, mark: bool = True, solo: str = "") -> Themed:
    s, r = popup("Steps", f"Solo: {solo}   Shift+Row: off" if solo else
                 "Note, or Velocity past 100: accent   Shift+Note: mute", bool(solo))
    s.cover(1, LIST_Y, 797, LIST_H, r.panel)
    pages = (max(len(v) for v in BEAT.values()) + 15) // 16
    for p in range(pages):
        x = LANE_X + p * 90
        s.rect(x, STRIP_Y + 4, 86, 16, r.repeat if p == page else r.beat)
        s.text(x + 6, STRIP_Y + 12, f"{p * 16 + 1}-{p * 16 + 16}", 5, r.text if p == page else r.number, kind="val")
    s.text(792, STRIP_Y + 12, f"Rows {first_row + 1}-{first_row + 4} of {len(ROW_ORDER)}", 5, r.small, "end", "val")
    for i in range(16):
        s.text(LANE_X + i * CELL_W + (CELL_W - 3) / 2, NUM_Y + 1, str(page * 16 + i + 1), 5,
               r.small if i % 4 == 0 else r.number, "middle", "val")
    ch = LANE_H - 6
    for k in range(4):
        row = ROW_ORDER[first_row + k]
        y = LANE_Y + k * LANE_H
        here = row == cursor[0]
        alone, silent = row == solo, bool(solo) and row != solo
        s.rect(4, y, 68, ch, r.yellow if alone else r.beat if here else r.cell)
        s.text(10, y + 16, row, 4, BLACK if alone else r.off if silent else r.text if here else r.small, kind="val")
        s.text(10, y + 38, "Solo" if alone else PERC_KIT[first_row + k][3], 5, BLACK if alone else r.small, kind="val")
        s.text(10, y + 56, f"Len {len(BEAT[row])}", 5, BLACK if alone else r.small, kind="val")
        vel = hits(row)
        length = len(vel)
        for i in range(16):
            n = page * 16 + i
            x = LANE_X + i * CELL_W
            s.rect(x, y, CELL_W - 3, ch, r.beat if (n // 4) % 2 == 0 else r.cell)
            past, v = n >= length or silent, vel[n % length]
            if v:
                h = (ch - 22) * v // 100
                if (row, n % length) in MUTED:
                    s.outline(x + 4.5, y + ch - h - 3.5, CELL_W - 12, h, r.small)
                else:
                    color = (r.repeat if past else r.yellow if accent(row, n) else r.hit)
                    s.rect(x + 4, y + ch - h - 4, CELL_W - 11, h, color)
            for j, (t, _) in enumerate(STEP_FX.get((row, n % length), [])):
                s.text(x + 5 + 12 * j, y + 9, FX_LONG[FX_SHORT.index(FX_ROW[t])][0], 5, r.off if past else r.small, kind="val")
            if here and n == cursor[1]:
                s.frame(x - 2, y - 2, CELL_W + 1, ch + 4)
    s.rect(794, LANE_Y, 3, 4 * LANE_H - 6, r.track)
    s.rect(794.5, LANE_Y + (4 * LANE_H - 6) * first_row / len(ROW_ORDER), 2, (4 * LANE_H - 6) / 2, r.thumb)
    row, n = cursor
    v, fxs = hits(row)[n], STEP_FX.get((row, n), [])
    s.label(0, "Row", row)
    s.label(1, "Length", str(len(BEAT[row])))
    s.label(2, "Velocity", f"Acc {v}" if accent(row, n) else str(v) if v else "--")
    s.label(3, "Fx 1", fx_text(*fxs[0]) if fxs else "----")
    s.label(4, "Fx 2", "----")
    s.common("Steps")
    s.frame(column_x(framed), 423, COL - 3, 55)
    if mark:
        s.mark(LANE_X, STRIP_Y + 3, 718, 29, pad=0)
        for k in range(4):
            s.mark(7, LANE_Y + k * LANE_H + 48, 62, 16, pad=0)
        s.mark(COL + 30, 452, 40, 18)
    return s


# ---- the Kit page ------------------------------------------------------------------------------------------
def kit_page(accent_view: bool = False, warn: bool = False) -> Themed:
    kit = BREAKS_KIT if warn else PERC_KIT
    at = 2 if warn else 4
    hint = "Shift+Note: Preview Sound   Note: Switch to: " + ("Normal" if accent_view else "Accent")
    s, r = popup("Kit, Accent" if accent_view else "Kit", "Samples don't play on tracks 9-16" if warn else hint, warn)
    s.cover(1, LIST_Y, 797, LIST_H, r.panel)
    for c, h in enumerate(HEAD):
        s.text(TABLE_X[c], LIST_Y + 16, h, 5, r.text if accent_view and c == 4 else r.small)
    s.line(4, LIST_Y + 30.5, 794, LIST_Y + 30.5, r.repeat)
    s.rect(4, LIST_Y + 34 + (at + 1) * 36, 790, 33, r.line)
    s.text(TABLE_X[0], LIST_Y + 50, "All", 3, r.text)
    s.text(TABLE_X[1] + 6, LIST_Y + 50, "every row", 1, r.small)
    s.text(TABLE_X[2], LIST_Y + 50, kit[0][2], 1, r.small, kind="val")
    for k, (short, full, inst, _, sound, _, acc) in enumerate(kit):
        y = LIST_Y + 34 + (k + 1) * 36 + 16
        for c, text in enumerate([str(k + 1), f"{short} {full}", inst, sound, acc, "Auto"]):
            s.text(TABLE_X[c], y, text, 1 if c else 3, r.small if text == "--" else r.text, kind="val")
        bad = warn and k > 1
        s.text(TABLE_X[6], y, "Not filled: 9-16" if bad else f"Track {k + (7 if warn else 1)}", 1,
               r.yellow if bad else r.small, kind="val")
    s.label(0, "Row", str(at + 1))
    s.label(1, "Name", kit[at][0])
    s.label(2, "Acc. Instr." if accent_view else "Instrument", kit[at][3])
    s.label(3, "Acc. Sound" if accent_view else "Sound", kit[at][6 if accent_view else 4])
    s.label(4, "Track", "Auto")
    s.common("Kit")
    s.frame(column_x(3), 423, COL - 3, 55)
    if accent_view:
        s.mark(8, 32, 196, 20, pad=0)
    if warn and s.theme is ORIGINAL:
        s.mark(500, 31, 298, 21, pad=0)
    return s


# ---- the Library's question and message -----------------------------------------------------------------------
def library_page(failed: bool) -> Themed:
    s, r = popup("Library")
    t = s.theme
    saved = ["Bedroom kit", "MIDI 909", "Studio kit"]
    s.rows(column_x(0), LIST_Y, COL - 3, LIST_H, ["Kits", "Beats"], 0, 13)
    s.rows(column_x(1), LIST_Y, COL * 4 - 3, LIST_H, saved, 1, 13, own=0)
    for i in (5, 6, 7):
        s.cover(column_x(i), LIST_Y, COL - 3, LIST_H)
    s.frame(column_x(1), LIST_Y, COL * 4 - 3, LIST_H)
    fg, bg, _ = t["popupTextColors"]
    s.rect(200, 200, 400, 80, bg)
    if not failed:
        s.text(400, 226, "Do you want to delete file:", 1, fg, "middle")
        s.text(400, 253, f'"{saved[1]}"?', 1, fg, "middle", "val")
        c = t["highlightedButtonLabelsColors"]
        for i, name in ((6, "Cancel"), (7, "Delete")):
            s.rect(COL * i + 3, 424, COL - 6, 55, c[1])
            s.text(COL * i + 50, 451, name, 3, c[0], "middle")
        s.mark(210, 243, 380, 20, pad=0)
        s.mark(COL * 6 + 5, 427, 190, 49, pad=0)
        return s
    s.text(400, 240, "Save failed", 1, fg, "middle")
    s.label(0, "Show", "Kits", "lbl")
    for i, name in ((1, "Name"), (2, "Load"), (3, "Save"), (4, "Delete")):
        s.label(i, name)
    s.common("Library")
    s.mark(340, 229, 120, 22, pad=0)
    return s


# ---- the setting: Config, Project Settings, TR T0T --------------------------------------------------------------
SETTING = "Sample accent"
DESC = ("How loud an accent is on a sample, when the row has no accent sound. The number is its V on a sample at "
        "0 dB. A sample set louder or quieter moves it by as much. ")


def accent_text(v: int) -> str:
    """V and CE's dB for it (ampLogValues, as the sample's Volume shows it)"""
    table = AMPS or read_amps()
    import math
    return f"{v} ({20 * math.log10(table[v]):.2f} dB)"


AMPS: list[float] = []


def read_amps() -> list[float]:
    for path in (ROOT / "core").rglob("*.*"):
        if path.suffix in (".cpp", ".h"):
            m = re.search(r"\bampLogValues\[[^\]]*\]\s*=\s*\{(.*?)\};", path.read_text(encoding="utf-8", errors="replace"), re.S)
            if m:
                AMPS.extend(float(x) for x in re.findall(r"\d+\.?\d*(?:e-?\d+)?", re.sub(r"//[^\n]*", "", m.group(1))))
                return AMPS
    raise SystemExit("ampLogValues not found")


def setting_page(opened: bool) -> Themed:
    s = Themed(f"{NAME}: Project Settings, {SETTING}")
    t = s.theme
    fg, bg, line, _ = t["topBarLabelColors"]
    s.rect(0, 0, 800, 28, bg)
    s.line(0, 28.5, 800, 28.5, line)
    s.text(9, 13, "Config", 4, fg)
    s.rows(1, 29, COL * 2 - 3, 394, BASE, 0, 14)
    text = t["activeLabelsColors"][0]
    if not opened:
        s.cover(COL * 2 + 1, 29, COL * 4 - 3, 394)
        s.outline(COL * 2 + 4, 33, COL * 4 - 9, 27, t["activeListColors"][0], 1)
        s.text(COL * 2 + 14, 46.5, SETTING, 1, t["activeListColors"][4])
        s.text(COL * 6 - 12, 46.5, accent_text(60), 1, t["activeListColors"][4], "end", "val")
        s.frame(COL * 2 + 1, 31, COL * 4 - 3, 391)
        s.mark(COL * 2 + 6, 34, COL * 4 - 13, 25, pad=0)
    else:
        s.cover(COL * 2 + 1, 29, COL * 2 - 3, 394)
        c = t["configItemEditorTextLabelColors"][0]
        s.text(COL * 2 + 15, 54, SETTING, 3, c)
        words, lines = DESC.split(), [""]
        for w in words:
            if len(lines[-1]) + len(w) + 1 > (COL * 2 - 15) / 7.2:
                lines.append("")
            lines[-1] = (lines[-1] + " " + w).strip()
        for i, text_line in enumerate(lines):
            s.text(COL * 2 + 10, 76 + 17 * i, text_line, 5, c, kind="val")
        s.rows(COL * 4 + 1, 29, COL * 2 - 3, 394, [accent_text(v) for v in range(50, 101)], 10, 14, kind="val")
        s.frame(COL * 4 + 1, 31, COL * 2 - 3, 391)
        s.mark(COL * 2 + 5, 34, COL * 4 - 12, 385, pad=0)
    s.cover(COL * 6 + 1, 29, COL * 2 - 2, 394)
    l, b, _ = t["bottomButtonsBgColors"]
    s.rect(1, 425, 797, 54, b)
    for i in (2, 6, 7):
        s.line(COL * i + 0.5, 438.5, COL * i + 0.5, 479, l)
    s.text(COL, 451, BASE[0], 3, text, "middle")
    s.text(COL * (3 if opened else 4), 451, NAME, 3, text, "middle")
    for i, name in ((6, "Back"), (7, "Enter")):
        s.text(COL * i + 50, 451, name, 3, text, "middle")
    if not opened:
        s.mark(COL * 3 + 50, 440, 100, 22, pad=0)
    return s


# ---- Length by pad: the 48 pads, not a screen ---------------------------------------------------------------------
def length_pads() -> Screen:
    s = Screen(f"{NAME}: Length by pad")
    s.text(28, 34, "Steps page, Length: what each pad sets", 4, kind="demo")
    s.text(28, 62, "Lit: the row's length, 16.", 1, "#909090", kind="demo")
    for pad in range(48):
        x, y = 28 + pad % 12 * 62, 92 + pad // 12 * 84
        n = 4 * pad + 4                          # CE's Length: mapClamped(pad, 0, 47, 3, 191) + 1
        ok, lit = n <= 128, n == 16
        s.parts.append(f'<rect x="{x}" y="{y}" width="54" height="74" rx="6" fill="{"#FFFFFF" if lit else "#2A2A2A" if ok else "#101010"}"/>')
        s.text(x + 27, y + 28, str(n) if ok else "-", 4, BLACK if lit else "#FFFFFF" if ok else "#575757", "middle", "demo")
    s.text(28, 446, "The same pads as CE's own Length button. The jog wheel sets the lengths in between.", 1, "#909090", kind="demo")
    return s


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    def write(name: str, s: Screen, desc: str) -> None:
        (OUT / name).write_text(s.svg(desc), encoding="utf-8", newline="\n")
        print("wrote", name)

    write("setting.svg", setting_page(False), "Config, Project Settings, TR T0T: Sample accent, 60 (4.80 dB)")
    write("setting-open.svg", setting_page(True), "The setting open: its description, and the list from 50 to 100")
    write("kitaccent.svg", kit_page(accent_view=True), "The Kit page's accent view: the title reads Kit, Accent")
    write("steps.svg", steps_page(0, 0, ("SN", 12), 2), "The Steps page: steps 1 to 16, lengths 32 and 12")
    write("steps2.svg", steps_page(4, 1, ("SH", 26), 3), "Rows 5-8, steps 17 to 32")
    write("solo.svg", steps_page(0, 0, ("SN", 12), 2, solo="SN"), "SN soloed: the line at the top right is black on yellow")
    write("kitwarn.svg", kit_page(warn=True), "The Kit page's warning, black on yellow")
    write("beat.svg", beat_page(), "The Beat page: 16 steps, filled over 32")
    write("delete.svg", library_page(False), "The delete question with CE's quotes and its Cancel and Delete buttons")
    write("savefailed.svg", library_page(True), "The message Save failed")
    write("lengthpads.svg", length_pads(), "The length each pad sets, as CE's Length button")
    # the user page's: the same screens in the default theme
    for name, screen, desc in (
            ("setting", setting_page(False), "Config, Project Settings, TR T0T: Sample accent, 60 (4.80 dB)"),
            ("setting-open", setting_page(True), "Sample accent open: its description, and the list from 50 to 100"),
            ("delete", library_page(False), "The Library page's delete question, with Cancel and Delete on the last two "
                                            "buttons")):
        (ROOT / "docs/mods/img" / f"trtot-{name}.svg").write_text(screen.svg(desc), encoding="utf-8", newline="\n")
        print("wrote", f"trtot-{name}.svg")
    for theme, tag in ((MONOCHROME, "mono"), (ANNIVERSARY, "anniv")):
        Themed.theme = theme
        write(f"{tag}-steps.svg", steps_page(0, 0, ("SN", 12), 2, mark=False), f"The Steps page, {tag}")
        write(f"{tag}-steps2.svg", steps_page(4, 1, ("SH", 26), 3, mark=False), f"The Steps page's rows 5-8, {tag}")
        write(f"{tag}-kit.svg", kit_page(), f"The Kit page, {tag}")
        write(f"{tag}-kitwarn.svg", kit_page(warn=True), f"The Kit page with its warning, {tag}")
        write(f"{tag}-solo.svg", steps_page(0, 0, ("SN", 12), 2, mark=False, solo="SN"), f"SN soloed, {tag}")
        write(f"{tag}-beat.svg", beat_page(), f"The Beat page, {tag}")


if __name__ == "__main__":
    main()

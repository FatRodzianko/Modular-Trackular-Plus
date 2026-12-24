# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Proposal, not built: the whole beat's Length and the Beat page's further steps (docs/mt/TRTOT_PLAN.md 4.13), in
docs/mt/trtot-ui/. Marked: what's new.

    python tools/docs/mockups_trtot_length.py
"""
from __future__ import annotations

from contextlib import contextmanager

import mockups_trtot_ui as ui
from cethemes import MONOCHROME, ORIGINAL
from mockups_trtot import BEAT, BEATS, LAYOUTS, MUTED, PERC_KIT, ROW_ORDER, SPEEDS, STEP_FX, VEL
from mockups_arpfill import LIST_H, LIST_Y, column_x
from svgscreen import COL
from trtot_beats import P as READY

HOUSE3 = {r: READY["House 3"][1].get(r, "-" * 32) for r in ROW_ORDER}
SHORT = {r: v[:16] for r, v in HOUSE3.items()}
HOUSE1 = {r: READY["House 1"][1].get(r, "-" * 16) for r in ROW_ORDER}
HINT = "Shift+Length: duplicate"


def longest(beat): return max(len(v) for v in beat.values())


def length_text(beat): return str(longest(beat))


def with_length(beat, to):
    """The beat at another Length: the rows as long as the beat follow it, shorter ones keep theirs, to at most it"""
    was = longest(beat)
    return {r: v.ljust(to, "-")[:to] if len(v) == was else v[:to] for r, v in beat.items()}


def duplicated(beat):
    """As CE's Duplicate with Track Length on: the rows as long as the beat get a copy after them, shorter ones keep looping"""
    return {r: v * 2 if len(v) == longest(beat) else v for r, v in beat.items()}


def beat_page(beat, name, page, framed, marks, shift=False):
    s, r = ui.popup("Beat", HINT)
    at = BEATS.index(name)
    s.rows(column_x(0), LIST_Y, COL - 3, LIST_H, BEATS, at, 13)
    s.rows(column_x(1), LIST_Y, COL - 3, LIST_H, SPEEDS, 0, 13)
    s.rows(column_x(2), LIST_Y, COL - 3, LIST_H, LAYOUTS, 0, 13)
    x0, w = column_x(3), COL * 5 - 3
    s.cover(x0, LIST_Y, w, LIST_H, r.panel)
    s.text(x0 + 12, LIST_Y + 14, name, 4, r.text, kind="val")
    s.text(x0 + w - 12, LIST_Y + 14, f"{longest(beat)} steps", 1, r.small, "end", "val")
    cell, pages = (w - 60) / 16, (longest(beat) + 15) // 16
    step = min(90, (w - 60) // pages)
    for p in range(pages):
        x = x0 + 48 + p * step
        s.rect(x, LIST_Y + 30, step - 4, 16, r.repeat if p == page else r.beat)
        s.text(x + 6, LIST_Y + 38, f"{p * 16 + 1}-{p * 16 + 16}", 5, r.text if p == page else r.number, kind="val")
    for k, row in enumerate(ROW_ORDER):
        y, steps = LIST_Y + 54 + k * 38, beat[row]
        s.text(x0 + 12, y + 14, row, 3, r.text if steps.strip("-") else r.off, kind="val")
        for i in range(16):
            n, x = page * 16 + i, x0 + 48 + i * cell
            s.rect(x, y, cell - 3, 30, r.beat if (i // 4) % 2 == 0 else r.cell)
            v = VEL.get(steps[n % len(steps)], 0)
            if v:
                h = 26 * v // 100
                s.rect(x + 2, y + 28 - h, cell - 7, h, r.repeat if n >= len(steps) else r.hit)
    s.label(0, "Beat", name)
    s.label(1, "Speed", "Normal", "lbl")
    s.label(2, "Layout", "Own", "lbl")
    s.label(3, *(("Duplicate", "Beat") if shift else ("Length", length_text(beat))))
    s.label(4, "Show", f"{page * 16 + 1}-{page * 16 + 16}")
    s.common("Beat")
    s.frame(column_x(framed), 423, COL - 3, 55)
    if marks:
        s.mark(COL * 3 + 4, 430, COL * 2 - 8, 44, pad=0)
        s.mark(x0 + 44, LIST_Y + 27, pages * step + 4, 22, pad=0)
    return s


@contextmanager
def example(beat):
    kept = dict(BEAT), dict(STEP_FX), set(MUTED)
    BEAT.clear(); BEAT.update(beat); STEP_FX.clear(); MUTED.clear()
    try:
        yield
    finally:
        BEAT.clear(); BEAT.update(kept[0]); STEP_FX.update(kept[1]); MUTED.update(kept[2])


def steps_page(beat, on_all, marks, page=0, shift=False):
    """The Steps page with the All box at the strip's left; the cursor on All, or on SN as today"""
    if not on_all:
        s = ui.steps_page(0, 0, ("SN", 12), 2, mark=False)
        r = ui.Roles(s.theme)
    else:
        real_label, real_popup = ui.Themed.label, ui.popup
        ui.popup = lambda page, hint="", warn=False: real_popup(page, "Length: the whole beat   " + HINT, warn)
        def label(self, i, top, below="", kind2="val", colors="activeLabelsColors"):
            if i == 1 and shift:
                top, below = "Duplicate", "Beat"
            else:
                below = {0: "All", 1: length_text(beat), 2: "--", 3: "----", 4: "----"}.get(i, below)
            real_label(self, i, top, below, kind2, "inactiveLabelsColors" if i in (2, 3, 4) else colors)
        ui.Themed.label = label
        try:
            with example(beat):
                s = ui.steps_page(0, page, ("CH", 0), 1, mark=False)   # CH's lane isn't shown: no cell has the cursor
        finally:
            ui.Themed.label, ui.popup = real_label, real_popup
        r = ui.Roles(s.theme)
    s.rect(4, 62, 68, 26, r.beat if on_all else r.cell)
    s.text(10, 75, "All", 3, r.text if on_all else r.small, kind="val")
    s.text(69, 75, length_text(beat), 5, r.small, "end", "val")
    if on_all:
        s.frame(3, 61, 70, 28)
    if marks:
        s.mark(1, 59, 74, 32, pad=0)
        if on_all:
            s.mark(4, 430, COL * 2 - 8, 44, pad=0)
            for k in range(4):
                s.mark(7, ui.LANE_Y + k * ui.LANE_H + 48, 62, 16, pad=0)
    return s


def main() -> None:
    def write(name, s, desc):
        (ui.OUT / name).write_text(s.svg(desc), encoding="utf-8", newline="\n")
        print("wrote", name)
    for theme, tag in ((ORIGINAL, ""), (MONOCHROME, "mono-")):
        ui.Themed.theme = theme
        m = not tag
        write(f"{tag}length-beat.svg", beat_page(HOUSE3, "House 3", 0, 3, m), "The Beat page: House 3, Length 32, Show 1-16")
        write(f"{tag}length-steps.svg", steps_page(dict(BEAT), True, m), "The Steps page on All: Length 32, the longest rows'")
        if tag:
            continue
        write("length-beat2.svg", beat_page(HOUSE3, "House 3", 1, 4, m), "The Beat page showing steps 17-32")
        write("length-beat16.svg", beat_page(SHORT, "Custom", 0, 3, m), "House 3 shortened to 16 steps")
        write("length-beatrows.svg", beat_page(BEAT, "Custom", 1, 4, m), "Rows of different lengths: Length 32, repeats in gray")
        write("length-steps16.svg", steps_page(with_length(BEAT, 16), True, m), "Length down to 16: RS keeps its 12")
        write("length-steps64.svg", steps_page(with_length(BEAT, 64), True, m), "Length up to 64: KD and SN follow, CP and RS repeat")
        write("length-dup-beat.svg", beat_page(HOUSE1, "House 1", 0, 3, m, True), "Shift held on the Beat page: Length reads Duplicate Beat")
        write("length-dup-beat2.svg", beat_page(duplicated(HOUSE1), "Custom", 1, 3, m), "After it: 32 steps, 17-32 a copy of 1-16")
        write("length-dup-steps.svg", steps_page(dict(BEAT), True, m, 0, True), "Shift held on All: Length reads Duplicate Beat")
        write("length-dup-steps2.svg", steps_page(duplicated(BEAT), True, m, 2), "After it, steps 33-48: KD and SN copied, CP and RS still repeat")
        write("length-steps1.svg", steps_page(dict(BEAT), False, m), "The Steps page on a row, as today, with the All box")


if __name__ == "__main__":
    main()

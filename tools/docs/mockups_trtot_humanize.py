# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Proposal, not built: Humanize for TR T0T's rows (docs/mt/TRTOT_PLAN.md 4.9), in docs/mt/trtot-ui/hum-*.svg.
Marked: what's new.

The After Fill pictures are worked out by the rules in 4.9 (`humanized` below), not placed by hand.

    python tools/docs/mockups_trtot_humanize.py
"""
from __future__ import annotations

from contextlib import contextmanager

import mockups_trtot_ui as ui
from cethemes import MONOCHROME, ORIGINAL
from mockups_trtot import AFTER, BEAT, NOTE, ROW_ORDER, VEL
from patternscreen import CURSOR_ROW, OFFSET, POS_Y, STEP_H, TRACK_W, Pattern, Step, page1, pattern_screen
from svgscreen import BLACK, COL
from trtot_model import MICRO, micromove_for

PERCENT = {"KD": 0, "SN": 10, "CP": 10, "RS": 20, "CH": 20, "OH": 20, "RD": 20, "SH": 20}
HINT = "Humanize: how far hits land from their step, early or late"
SHIFT_HINT = "Solo: only to listen   Mute: left out by Fill   Humanize: timing"


# ---- the Steps page ----------------------------------------------------------------------------------------
@contextmanager
def drawn(labels: dict, hint: str, gray=()):
    """ui.steps_page with these labels and this hint in place of its own"""
    real_label, real_popup = ui.Themed.label, ui.popup

    def label(self, i, top, below="", kind2="val", colors="activeLabelsColors"):
        top, below = labels.get(i, (top, below))
        real_label(self, i, top, below, kind2, "inactiveLabelsColors" if i in gray else colors)

    ui.Themed.label = label
    ui.popup = lambda page, own="", warn=False: real_popup(page, own if warn or not hint else hint, warn)
    try:
        yield
    finally:
        ui.Themed.label, ui.popup = real_label, real_popup


def steps(percent: dict, labels: dict, hint: str = "", on_all: bool = False, solo: str = "", marks: bool = True,
          mark_label: bool = True):
    with drawn(labels, hint, gray=(3, 4) if on_all else ()):
        # on All the cursor's cell isn't drawn: CH's lane isn't shown
        s = ui.steps_page(0, 0, ("CH", 0) if on_all else ("SN", 12), 2, mark=False, solo=solo)
    r = ui.Roles(s.theme)
    beat = max(len(v) for v in BEAT.values())
    s.rect(4, 62, 68, 26, r.beat if on_all else r.cell)
    s.text(10, 75, "All", 3, r.text if on_all else r.small, kind="val")
    s.text(69, 75, str(beat), 5, r.small, "end", "val")
    if on_all:
        s.frame(3, 61, 70, 28)
    for k, row in enumerate(ROW_ORDER[:4]):
        if percent[row]:                          # nothing at 0 %, as a row without a mute says nothing
            y = ui.LANE_Y + k * ui.LANE_H
            s.text(69, y + 16, f"{percent[row]} %", 5, BLACK if row == solo else r.small, "end", "val")
            if marks:
                s.mark(31, y + 7, 40, 18, pad=0)
    if marks:
        if mark_label:
            s.mark(COL * 2 + 4, 430, COL - 8, 44, pad=0)
        if hint:
            w = len(HINT if hint == HINT else "Humanize: timing") * 8.4
            s.mark(792 - w - 3, 32, w + 5, 19, pad=0)
    return s


# ---- after Fill --------------------------------------------------------------------------------------------
def draw(seed: int, row: int, k: int) -> int:
    x = ((seed << 16 | row << 8 | k) ^ 0x9E3779B9) * 0x85EBCA6B & 0xFFFFFFFF
    x = (x ^ x >> 13) * 0xC2B2AE35 & 0xFFFFFFFF
    return (x ^ x >> 16) & 0xFFFF


def humanized(rows: list[str], percent: list[int], fewest: bool, seed: int, length: int = 64):
    """4.9's rules at Speed Normal: {track: {step: (row, velocity, m or None, the step it belongs to)}}"""
    tracks: dict[int, dict[int, tuple]] = {}
    last = [-1] * 16                                   # the last step written on each track
    for k in range(length):
        used = [False] * 16                            # a hit of this step has the track, wherever it was written
        for r, name in enumerate(rows):
            v = VEL.get(AFTER[name][k % 16], 0)
            if not v:
                continue
            reach = (percent[r] * 47 + 99) // 100
            to, late = divmod(k * MICRO + (draw(seed, r, k) * (2 * reach + 1) >> 16) - reach, MICRO)
            choice = range(16) if fewest else (r,)
            t = next((u for u in choice if not used[u] and last[u] < to), None) if to >= 0 else None
            if t is None:
                to, late = k, 0
                t = next(u for u in choice if not used[u] and last[u] < k)
            used[t], last[t] = True, to
            m = micromove_for(late)
            tracks.setdefault(t, {})[to] = (name, v, None if m < 0 else m, k)
    return tracks


def after(fewest: bool, seed: int):
    rows = ["KD", "SN", "CH", "OH"]
    tracks = humanized(rows, [0, 20, 20, 20], fewest, seed)
    p = Pattern(length=64)
    for t, written in tracks.items():
        for at, (name, v, m, _) in written.items():
            p.tracks[t][at] = Step(NOTE[name], "S1", m=m, v=None if v == 100 else v)
    s = pattern_screen("TR T0T: after Fill, Humanize" + (", Fewest" if fewest else ""), p, cursor_step=CURSOR_ROW,
                       cursor_track=0, column=0, mic_vol=True)
    for t, written in tracks.items():
        for at, (_, _, m, k) in written.items():
            if at < 15 and m is not None:              # the hits that moved
                s.mark(OFFSET + 82 + t * TRACK_W, POS_Y + at * STEP_H + 3, 56, STEP_H - 6, pad=0)
    page1(s, p)
    return s, tracks


def main() -> None:
    def write(name, s, desc):
        (ui.OUT / name).write_text(s.svg(desc), encoding="utf-8", newline="\n")
        print("wrote", name)

    start, turned = dict(PERCENT), {**PERCENT, "SN": 20}
    shift = {0: ("Solo", "Off"), 1: ("Mute", "Off"), 2: ("Humanize", "10 %")}
    ui.Themed.theme = ORIGINAL
    write("hum-shift.svg", steps(start, shift, SHIFT_HINT),
          "Shift held on row SN: Velocity's button reads Humanize, 10 %")
    write("hum-steps.svg", steps(turned, {2: ("Humanize", "20 %")}, HINT),
          "After Shift + Velocity, Shift let go: the jog wheel has turned SN's Humanize to 20 %")
    write("hum-velocity.svg", steps(turned, {}, mark_label=False),
          "Velocity pressed: the page as today, with each row's percentage beside its name")
    write("hum-all.svg", steps(turned, {0: ("Row", "All"), 1: ("Length", "32"), 2: ("Humanize", "20 %"),
                                        3: ("Fx 1", "----"), 4: ("Fx 2", "----")}, HINT, on_all=True),
          "The same on All: 20 %, the highest row's")
    write("hum-solo.svg", steps(turned, {}, solo="SN", mark_label=False), "SN soloed: its percentage in black on yellow")
    for name, fewest in (("hum-after-own", False), ("hum-after-fewest", True)):
        s, tracks = after(fewest, 41)
        write(name + ".svg", s, "After Fill with KD at 0 % and SN, CH and OH at 20 %"
              + (", Layout Fewest" if fewest else ", Layout Own tracks") + ": the hits that moved are marked")
        for t in sorted(tracks):
            print("  track", t + 1, [(at + 1, n, "m", m, "of step", k + 1) for at, (n, _, m, k) in sorted(tracks[t].items()) if at < 15])
    ui.Themed.theme = MONOCHROME
    write("mono-hum-steps.svg", steps(turned, {2: ("Humanize", "20 %")}, HINT, marks=False),
          "The Steps page on Humanize, Monochrome")


if __name__ == "__main__":
    main()

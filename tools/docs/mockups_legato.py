# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The Legato mod's mockups (docs/mods/legato.md): Config -> Project Settings -> Mods with the Legato line,
Off and On, and the Pattern screen with Glide FX on MIDI and synth notes.

The Config screen is cConfigEditor's (core/interface/configEditor/gConfigEdit.cpp, configMenu.cpp): the base
groups in columns 1-2, the open group's items and values in columns 3-5 with the red frame, the selected
item's description in columns 6-7 (descriptionTextBox), the bottom labels. The Mods group's items are the
built mods' switches in configMenu.cpp's order, then Defaults; the mod adds Legato (MT_HAS_LEGATO).

The Pattern screen is tools/docs/patternscreen.py's: an FX cell is the FX's letter, then its value
right-aligned in 3 characters (makeFxValLabelWithAlgin), so a Glide of 50 is "G 50". Steps are numbered
from 1 on the screen, as CE's default numbering.

    python tools/docs/mockups_legato.py
"""
from __future__ import annotations

import textwrap

from mockups_synths import write
from patternscreen import COLUMN_X, CURSOR_ROW, OFFSET, POS_Y, SEL_WIDTH, STEP_H, TRACK_W, Pattern, Step, \
    page1, pattern_screen
from svgscreen import COL, GREY_77, Screen

BASE = ["Project Settings", "General", "MIDI", "USB", "Metronome", "Firmware", "Mods", "Info"]
MODS = ["Color Song", "Copy to New", "Global Swing", "Humanize", "Legato", "Master FX", "Resample", "Slice Loop",
        "Song Loop", "Synth FX", "Synths", "Track Length", "Defaults"]
LEGATO = MODS.index("Legato")
# configMenu.cpp, projectLegatoDesc
DESC = ("Legato for this project: a Glide FX on a MIDI or synth note sends its note-on before the track's "
        "previous note-off, so a mono synth slides or keeps its envelopes going. ")


def mods_screen(title: str, legato: str) -> Screen:
    values = ["Off", "Off", "Off", "Off", legato, "On", "Off", "Off", "Off", "On", "On", "Off", ""]
    s = Screen(title)
    s.title_bar("Config")
    s.new_list(1, 29, COL * 2 - 3, 394, BASE, selected=0)
    boxes = s.new_list(COL * 2 + 1, 29, COL * 4 - 3, 394, MODS, values=values, selected=LEGATO)
    s.frame(COL * 2 + 1, 31, COL * 4 - 3, 391)
    s.cover(COL * 6 + 1, 29, COL * 2 - 2, 394)
    lines = textwrap.wrap(DESC, 22)
    for i, line in enumerate(lines):
        s.text(COL * 6 + 12, 50 + 22 * i, line, 5, "#AAAAAA", kind="val")
    s.bottom_bar(0b11000100)
    s.button(0, "Project Settings", x=COL)
    s.arrow(COL / 2 - 30, 444, up=True)
    s.arrow(COL * 1.5 + 30, 444, up=False)
    s.button(3, "Mods", x=COL * 4)
    s.arrow(COL * 2.5, 444, up=True)
    s.arrow(COL * 5.5, 444, up=False)
    s.button(6, "Back", color=GREY_77)
    s.button(7, "Enter", color=GREY_77)
    x, y, w, h = boxes[LEGATO]
    s.mark(x, y, w, h)
    s.mark(COL * 6 + 2, 30, COL * 2 - 4, 22 * len(lines) + 20)
    return s


def example() -> Pattern:
    """Track 1 plays M01 (a mono synth on MIDI channel 1), Track 2 synth part S1. Glide on steps 3, 4, 7
    and 11 of Track 1 and steps 4 and 12 of Track 2 (as the screen numbers them). Step 1's row is under the
    track names, so the example starts on step 2."""
    p = Pattern(names=["Track 1", "Track 2", "Track 3", "Track 4"])
    lead, bass = p.tracks[0], p.tracks[1]
    for st, n, g in ((1, "C4", ""), (2, "D#4", "G 50"), (3, "G4", "G 50"), (4, "C4", ""), (5, "A#3", ""),
                     (6, "C4", "G 50"), (9, "F4", ""), (10, "G4", "G 50")):
        lead[st] = Step(n, "M01", fx1=g)
    for st, n, g in ((1, "C2", ""), (3, "D#2", "G  0"), (5, "G1", ""), (9, "C2", ""), (11, "A#1", "G  0")):
        bass[st] = Step(n, "S1", fx1=g)
    return p


def main() -> None:
    write("legato-off.svg", mods_screen("Legato: Off", "Off"),
          "Config, Project Settings, Mods: the Legato line Off, selected, with its description")
    write("legato-on.svg", mods_screen("Legato: On", "On"),
          "Config, Project Settings, Mods: the Legato line On, selected, with its description")

    p = example()
    s = pattern_screen("Legato: Glide FX on MIDI and synth notes", p, cursor_step=CURSOR_ROW, cursor_track=0,
                       column=2)
    page1(s, p)
    first = 0       # cursor_step == CURSOR_ROW: step 1 is the top row
    for t in (0, 1):
        for st, step in p.tracks[t].items():
            if step.fx1.startswith("G"):
                x = OFFSET + COLUMN_X[2] + t * TRACK_W - 6
                y = POS_Y + (st - first) * STEP_H
                s.mark(x, y + 1, SEL_WIDTH[2] + 2, STEP_H - 2)
    write("legato-pattern.svg", s, "The Pattern screen: Track 1 with MIDI instrument M01 and Track 2 with synth S1, "
          "a Glide FX on some notes")


if __name__ == "__main__":
    main()

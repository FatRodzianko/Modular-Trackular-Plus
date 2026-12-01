# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The Slice Loop mod's mockups (docs/mods/slicethru.md): page 2 of the Sample Playback screen for a
Slice or Beat Slice instrument (the More button's second page), where CE has Play Thru and the mod adds
Loop on the 5th button, which CE leaves blank there.

The screen is cSamplePlayback (core/interface/samplePlayback/gSamplePlay.cpp, initDisplayControls and
showDefaultScreen's sliceScreenMode2 branch): the waveform (spectrumControl, 600 wide, y 116 to 334),
the slice points over it, the Play Mode list in columns 7 and 8 (playModeListControl at (601, 29),
197 x 394, 9 lines), and the bottom labels: Slice/Auto and Slice/Evenly in activeButtonLabelsColors,
No of Slices, Play Thru, the More button (labelDataMore, moreButtonColors, two dots) and Play Mode with
its two arrows. The red frame is framesPlaces[selectedPlace]. The waveform is drawn roughly: only its
place and size are the firmware's.

    python tools/docs/mockups_slicethru.py
"""
from __future__ import annotations

import math

from mockups_synths import write
from svgscreen import COL, GREY_22, GREY_77, GREY_90, RED, WHITE, Screen

PLAY_MODES = ["1-Shot", "Forward Loop", "Backward Loop", "Pingpong Loop", "Slice", "Beat Slice",
              "Wavetable", "Granular"]                       # playModeFunctLabels (samplePlayback.h)
BEAT_SLICE = 5
SLICES = 8
WAVE_X, WAVE_W, WAVE_Y, WAVE_H = 0, 600, 116, 218


def waveform(s: Screen) -> None:
    mid = WAVE_Y + WAVE_H / 2
    top, bottom = [], []
    for x in range(0, WAVE_W + 1, 3):
        beat = (x % (WAVE_W // SLICES)) / (WAVE_W / SLICES)
        amp = (0.15 + 0.8 * math.exp(-4.0 * beat)) * (0.75 + 0.25 * math.sin(x * 0.37) ** 2)
        h = amp * WAVE_H / 2 * 0.9
        top.append((WAVE_X + x, mid - h))
        bottom.append((WAVE_X + x, mid + h))
    s.poly(top + bottom[::-1], GREY_90)


def slice_points(s: Screen, selected: int) -> None:
    for i in range(SLICES):
        x = WAVE_X + i * WAVE_W / SLICES + 0.5
        color = RED if i == selected else WHITE
        s.line(x, WAVE_Y - 10, x, WAVE_Y + WAVE_H + 10, color, 2 if i == selected else 1)
        s.text(x + 4, WAVE_Y - 4, str(i + 1), 5, color, kind="val")


def page2(title: str, play_thru: bool, loop: bool | None, selected_place: int, playhead: float | None) -> Screen:
    """loop None: CE's screen, no Loop button. playhead: the play position, 0-1 of the sample"""
    s = Screen(title)
    s.title_bar("Sample Playback", "3. breakbeat", right_kind="demo")
    waveform(s)
    slice_points(s, 2)
    if playhead is not None:
        x = WAVE_X + playhead * WAVE_W
        s.line(x, WAVE_Y, x, WAVE_Y + WAVE_H, WHITE, 2)            # progressCursor
    s.new_list(COL * 6 + 1, 29, COL * 2 - 3, 394, PLAY_MODES, selected=BEAT_SLICE, lines=9)

    s.bottom_bar(0b01111110)
    s.button(0, "Slice", "Auto", 1)
    s.button(1, "Slice", "Evenly", 1)
    s.button(2, "No of Slices", str(SLICES), 1, color2=WHITE, font2=2, kind2="val")
    s.button(3, "Play Thru", "On" if play_thru else "Off", 1, color2=WHITE, font2=2)
    if loop is not None:
        s.button(4, "Loop", "On" if loop else "Off", 1, color2=WHITE, font2=2)
    s.rect(COL * 5 + 3, 425, COL - 6, 54, GREY_22)                  # More: moreButtonColors
    s.text(COL * 5 + COL / 2, 424 + 27 - 6, "More", 3, GREY_77, "middle")
    for d in range(2):                                              # dotIndicator, page 2 current
        s.rect(COL * 5 + COL / 2 - 9 + d * 12, 466, 6, 6, WHITE if d == 1 else GREY_77)
    s.text(COL * 7, 424 + 27, "Play Mode", 3, GREY_77, "middle")
    s.arrow(COL * 6 + COL / 2 - 10 + 7, 445, True)
    s.arrow(COL * 7 + COL / 2 + 10 + 7, 445, False)
    s.frame(COL * selected_place + 1, 424, COL - 2, 55)
    if loop is not None:
        s.mark(COL * 4 + 3, 427, COL - 6, 50)
    return s


def main() -> None:
    write("slicethru-off.svg",
          page2("Slice Loop: Loop Off", play_thru=False, loop=False, selected_place=4, playhead=None),
          "Sample Playback, page 2 of a Beat Slice instrument: Play Thru Off, Loop Off. Marked: Loop, "
          "which the mod adds on the 5th button")
    write("slicethru-on.svg",
          page2("Slice Loop: Loop On", play_thru=True, loop=True, selected_place=4, playhead=0.06),
          "Sample Playback, page 2: Play Thru On, Loop On, a note from slice 3 on its second pass "
          "(the play position back near the sample's start). Marked: Loop")
    write("slicethru-ce.svg",
          page2("Slice Loop: mod Off", play_thru=True, loop=None, selected_place=3, playhead=None),
          "Sample Playback, page 2 with the mod Off: CE's screen, the 5th button blank")


if __name__ == "__main__":
    main()

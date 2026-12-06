# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The Song Loop mod's mockups (docs/mods/songloop.md): a block of song positions selected in the
Song screen's pattern column, the block kept with the cursor in the grid and with Rec off, the loop
armed, the loop playing, and the block moved away from the position playing.

From core/mods/songloop.cpp: the softkeys (labels(): "Play"/"Selection", "Continue"/"Song",
"Stop"), Add .. Pattern greyed while a block exists (locked, recolorSoftkeys; Undo isn't, 1.2), the
frame over the whole block (cursorFrame), the grey frame over the block with the cursor outside the
column (greyFrame, 1.2), and the repeat signs in place of the play icon, in the status bar
(statusIcon: |: :| with the position playing in the block, |: outside it) and in the list
(drawListIcon).

    python tools/docs/mockups_songloop.py
"""
from __future__ import annotations

from mockups_colorsong import PATTERNS, PLAYLIST
from mockups_synths import write
from songscreen import LIST_X, ROW_H, list_row_y, song_screen
from svgscreen import COL, text_width

MASKS = {p: sum(1 << t for t in tracks) for p, tracks in PATTERNS.items()}
FIRST, LAST = 3, 5                      # the block: positions 4 to 6
BLOCK = (list_row_y(FIRST), list_row_y(LAST) + ROW_H)
MOVED = (7, 8)                          # the block moved to positions 8 and 9
SELECT = ("Play", "Selection", "Play", "Song")
LOOPING = ("Continue", "Song", "Stop", "")


def marks(s, block=BLOCK, timer: bool = False, icon_row: int | None = None, seconds: int = 38) -> None:
    s.mark(LIST_X + 3, block[0], 204, block[1] - block[0])          # the block's frame
    s.mark(3, 428, COL - 6, 48)                                       # the left softkey
    if timer:
        x = 280 + text_width(f"  0m:{seconds:02d}s ", 4)
        s.mark(x + 2, 4, 20, 18)
    if icon_row is not None:
        s.mark(LIST_X + 7, list_row_y(icon_row) + 2, 24, 23)


def main() -> None:
    # 1. stopped, Rec on, the block selected with Shift + Down
    s = song_screen("Song Loop: a block selected", PLAYLIST, MASKS, cursor=FIRST, list_frame=BLOCK,
                    edit_mode=True, focus="list", locked=True, labels01=SELECT)
    marks(s)
    write("songloop-select.svg", s, "Song positions 4 to 6 selected in the pattern column; the left softkey reads "
          "Play Selection, Add to Pattern are greyed out")

    # 2. the cursor in the grid: the block stays, with a grey frame (1.2)
    s = song_screen("Song Loop: the block kept, the cursor in the grid", PLAYLIST, MASKS, selected=(4, 3),
                    cursor=LAST, grey_frame=BLOCK, edit_mode=True, focus="grid", locked=True, labels01=SELECT)
    marks(s)
    write("songloop-grid.svg", s, "The cursor in the grid on position 5: the block 4 to 6 keeps a grey frame in "
          "the pattern column, and the left softkey still reads Play Selection")

    # 3. Rec off: the block stays (1.2)
    s = song_screen("Song Loop: the block kept, Rec off", PLAYLIST, MASKS, cursor=LAST, list_frame=BLOCK,
                    edit_mode=False, focus="list", locked=True, labels01=SELECT)
    marks(s)
    write("songloop-recoff.svg", s, "Rec off: the block 4 to 6 stays, its frame green, and the left softkey "
          "still reads Play Selection")

    # 4. playing before the block: armed
    s = song_screen("Song Loop: armed", PLAYLIST, MASKS, cursor=FIRST, list_frame=BLOCK, edit_mode=True,
                    focus="list", locked=True, labels01=LOOPING,
                    timer=dict(minutes=0, seconds=12, pattern=PLAYLIST[1], step=9, icon="armed"),
                    playing=(1, 9 / 16), list_icon=(1, "armed"))
    marks(s, timer=True, icon_row=1, seconds=12)
    write("songloop-armed.svg", s, "Playing at position 2, before the block: the status bar and the list show |: "
          "where the play icon was")

    # 5. playing in the block: looping
    s = song_screen("Song Loop: looping", PLAYLIST, MASKS, cursor=FIRST, list_frame=BLOCK, edit_mode=True,
                    focus="list", locked=True, labels01=LOOPING,
                    timer=dict(minutes=0, seconds=38, pattern=PLAYLIST[4], step=7, icon="loop"),
                    playing=(4, 7 / 16), list_icon=(4, "loop"))
    marks(s, timer=True)           # the list icon is inside the block's mark
    write("songloop-looping.svg", s, "Playing inside the block: the status bar and the list show |: :|, the left "
          "softkey reads Continue Song")

    # 6. the block moved away from the position playing: |: again (1.2)
    moved = (list_row_y(MOVED[0]), list_row_y(MOVED[1]) + ROW_H)
    s = song_screen("Song Loop: the block moved", PLAYLIST, MASKS, cursor=MOVED[1], list_frame=moved,
                    edit_mode=True, focus="list", locked=True, labels01=LOOPING,
                    timer=dict(minutes=0, seconds=41, pattern=PLAYLIST[4], step=11, icon="armed"),
                    playing=(4, 11 / 16), list_icon=(4, "armed"))
    marks(s, block=moved, timer=True, icon_row=4, seconds=41)
    write("songloop-moved.svg", s, "The block moved down to positions 8 and 9 while position 5 plays: the status "
          "bar and the list show |: again until the song gets to the block")


if __name__ == "__main__":
    main()

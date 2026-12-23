# TR T0T

> **Draft (2026-12-18).** TR T0T is built but not yet tried on the unit. The pictures match what the
> emulator draws; labels and layout can still change after the test on the unit.

**TR T0T** is a drum machine inside the Tracker. Build a kit from your instruments, start from a
ready-made beat or your own, edit each drum's steps on a grid, then press **Fill** to write the beat into
your tracks. It sits next to CE's **Fill** and [Arp Fill](arpfill.md) and works like them: **Undo** takes the
whole fill back.

While TR T0T is open, the tracks already hold the beat, so press **Play** and change things as you
listen. **Cancel** puts the steps back as they were.

- Turn it on in **Project Settings → Mods → TR T0T** (for new projects: **Config → Mods**).
- Off: the button isn't there. Notes that TR T0T wrote stay; they are ordinary notes.

The pictures are drawn at the screen's 800 × 480. The dashed blue outline marks what the mod adds. The
font is close to the unit's, not the same.

![Config, Mods, TR T0T: On](img/trtot-config.svg)

*Config → Mods → TR T0T: the switch for new projects. Marked: the TR T0T line and group.*

## Open TR T0T

1. Turn edit mode on with **Rec**.
2. Put the cursor on the first track TR T0T may use. To fill only some steps, select them: hold **Shift**
   and move the cursor. With no selection, TR T0T fills the whole pattern.
3. Press **More** until the page with **TR T0T** shows. It's on page 3 with the other mods' buttons. If
   page 3 is full (Humanize, Copy to New, Trk Len, Visual and Arp Fill all on), More has a 4th page, and
   TR T0T is there.
4. Press **TR T0T**.

![Page 4 of the bottom bar with TR T0T on its first button, and four dots under More](img/trtot-button.svg)

*Page 4 of the bottom bar, there only when page 3 is full. Marked: the TR T0T button and the fourth dot.*

TR T0T has four pages: **Beat**, **Steps**, **Kit** and **Library**. On every page:

- **More** goes to the next page; **Shift + More** goes back a page.
- Press the button under a column to select it (the red frame), then turn the jog wheel. Pressing it again
  goes one value on.
- Hold a column's button to open its list; turn the jog wheel, then let go.
- The **pads** pick a row in the selected column's list: the first pad is the top row.
- **Cancel** closes TR T0T and puts the steps back. **Fill** closes it and keeps the beat.

Your kit and beat are saved with the project. Kits and beats you save in the
[Library](#library-save-for-every-project) can be used in every project.

## Beat: where to start

![TR T0T's Beat page: Beat House 1, Speed Normal, Layout Own tracks, and the beat's preview](img/trtot-beat.svg)

*The Beat page. Beat is selected, on **House 1**. At the right, a preview of its rows. Marked: the page.*

- **Beat**: **Custom** is your own. Then the ready-made beats (see [the list](#the-ready-made-beats)),
  then the ones you saved in the Library. Picking one copies it in, ready to change; once you change it,
  Beat shows **Custom**.
- **Speed**: how the beat is stretched over the pattern. The Steps page looks the same at every speed.
  - **Normal**: one step of the beat is one step of the pattern.
  - **Half**: half time. Each step of the beat is two steps apart, so a 16-step beat fills 32.
  - **Quarter**: four steps apart.
  - **Triplet**: three steps of the beat in the time of four, placed with Micro-move.
  - **Half trip**: half-time triplets.
- **Layout**: **Own tracks** puts each drum on its own track. **Fewest** puts the drums on as few tracks
  as it can: a hit goes on the first track that's free on that step.

![The Beat page with Speed on Half: the preview says 16 steps, filled over 32](img/trtot-speed.svg)

*Speed on **Half**. The preview says how many steps the beat fills.*

![The Beat page with Layout on Fewest](img/trtot-layout.svg)

*Layout on **Fewest**.*

A track plays one sound at a time. With **Fewest**, a hat right after the kick on the same track cuts the
kick's tail if they're samples. Use **Own tracks** when that matters.

## Steps: the drum machine

![TR T0T's Steps page: rows KD, SN, CP and RS, steps 1-16, the cursor on SN step 13, an accent](img/trtot-steps.svg)

*The Steps page, showing rows 1-4 and steps 1-16. Each bar is a hit; its height is its velocity. A yellow
bar is an accent: KD step 1 and SN step 13. The cursor (red frame) is on SN step 13, and Velocity is
selected: **Acc 100**. RS is 12 steps long, so steps 13-16 show its first steps again, in grey. Marked: the
page.*

The page shows four of the kit's rows and 16 steps at a time.

- **Left** and **Right** move along the steps. Past step 16 the next 16 show; the boxes at the top show
  which. Up to 128 steps.
- **Shift + Left** and **Shift + Right** jump 16 steps at a time.
- **Up** and **Down** move to the row above or below; the rows scroll.
- **Note** goes round: a hit, then an accent, then nothing. An accent plays the row's accent sound (see
  [Kit](#kit-which-sound-each-row-plays)), or the row's sound at full volume if it has none.
- **Shift + Note** mutes a hit: it stays on the grid, drawn as an outline, but Fill doesn't write it.
  Press again to unmute.
- **Delete** clears the step.

The columns work on the row and step under the cursor:

- **Row**: which row. The same as Up and Down.
- **Length**: how many steps this row has, 1 to 128. A row shorter than the longest keeps repeating; past
  its length its steps show in grey, as they'll play there.
- **Velocity**: the hit's velocity, 1 to 100, or **--** for no hit. It shows **Acc** before the number on
  an accent. On **--** the first turn of the jog wheel adds a hit.
- **FX 1** and **FX 2**: the step's two FX. Hold **FX1** or **FX2** (or the column's button) to pick an FX
  from CE's list; when you let go, the jog wheel sets its value. A cell shows its FX's letters at the top.
  A Roll goes on until the next note on its track, or Stop, as CE's Roll always does.

![The Steps page showing rows 5-8 and steps 17-32: CH and OH all grey, a muted hit on RD, the cursor on SH with a Roll](img/trtot-steps2.svg)

*Rows 5-8, steps 17-32. CH and OH are 16 steps long, so all of these are their repeat, in grey. RD's step 29
is muted (an outline). The cursor is on SH step 27, which has a Roll; FX 1 is selected and shows it.*

![The Steps page with FX1 held: CE's Fx list on Roll](img/trtot-fxlist.svg)

*FX1 held: CE's Fx list. Let go and turn the jog wheel to set the Roll's value.*

## Kit: which sound each row plays

![TR T0T's Kit page: eight rows on Synth 1 with PERC, each on its own track, with their accent sounds](img/trtot-kit.svg)

*The Kit page with all eight rows on Synth 1, set to the PERC engine. Row 5, CH, is lit, and Sound is
selected: closed hat E5. Accent shows each row's accent sound (-- for none), and Plays on each row's track.
Marked: the page.*

Each row of the kit is one drum. **Up** and **Down** move between rows.

- **Row**: the row to edit, 1 to 8, or **All**. On All, picking an instrument sets every row to it, each
  with the default sound for its name: the quick way to set up a whole kit.
- **Name**: what the row is: KD Kick, SN Snare, CP Clap, RS Rimshot, CH Closed hat, OH Open hat, LT Low
  tom, MT Mid tom, HT High tom, CY Crash, RD Ride, CB Cowbell, SH Shaker, PC Perc. Ready-made beats find
  their rows by these names.
- **Instrument**: any instrument, from CE's list. Hold the button for the list.
- **Sound**: what the row plays on that instrument. Hold the button for the list.
  - **A synth with PERC**: a note; the list names the PERC voice each note plays.
  - **A MIDI instrument**: a note, named from the General MIDI drum map (36 Kick, 42 Closed hat...). TR T0T
    allows for **Config → MIDI → Middle C**, so the note your drum machine receives is the one shown.
  - **A sample in Beat Slice mode**: a slice. Row 1 starts on slice 1, row 2 on slice 2, and so on.
  - **A sample in Slice mode**: a slice, written as the Slice FX in FX 1.
  - **Any other sample**: a note; C5 is the sample's own pitch.
- **Track**: **Auto** lets Layout pick. A number puts the row on that track. **Off** leaves the row out
  of the fill: to drop the toms, set their rows to Off.

### Accent sounds

Each row can have a second sound for its accents. Press **Note** on the Kit page: the Instrument and Sound
buttons now set the cursor row's accent sound, and their labels read **Acc. Instr.** and **Acc. Sound**.
Press **Note** again to go back.

![The Kit page after Note: Acc. Instr. S1 and Acc. Sound C.hat F5 for row 5](img/trtot-kitaccent.svg)

*After **Note**: the Accent heading is lit, and the buttons set row 5's accent sound, the closed hat's other
note, F5.*

- On PERC, each drum has two notes next to each other (kick C5 and C#5, snare D5 and D#5, and so on). A row
  set with **All** gets the other note of its pair as its accent.
- On a sample, the accent can be another sample, another note or another slice.
- With **--**, an accent plays the row's own sound at full volume (V 100). That's the default on samples and
  MIDI.
- Accent sounds are saved with the kit.

![The Kit page with the Sound button held: the notes of Synth 1, each with its PERC voice](img/trtot-sound.svg)

*Sound held on a PERC row: the notes, each with the drum it plays. Each drum has two notes.*

![The Kit page with the Instrument button held: CE's instrument list](img/trtot-instruments.svg)

*Instrument held: CE's instrument list.*

### Tracks 9-16

Tracks 9-16 play only synth and MIDI instruments. A row on a sample doesn't go there: with Auto it takes
the next track from 1 to 8, and if there's none left, it isn't filled. **Plays on** says so in yellow, and
so does the title.

![The Kit page with a Beat Slice sample on every row and the cursor on track 7: rows 3-8 not filled](img/trtot-kitwarn.svg)

*A Beat Slice sample on every row, with the cursor on track 7. Rows 1 and 2 go on tracks 7 and 8; rows 3-8
would land on tracks 9-16, so they aren't filled. Put the cursor on an earlier track, or set those rows to
a synth or MIDI instrument.*

## Library: save for every project

![TR T0T's Library page: the kits saved on the card](img/trtot-library.svg)

*The Library page, showing saved kits.*

- **Show**: **Kits** or **Beats**.
- **Name**: the saved one to load or delete.
- **Load**, **Save** and **Delete** work as on Arp Fill's Library page. Save asks before replacing a name.

A kit remembers instrument numbers (Synth 1, sample 12, MIDI 10) and each row's sounds and accent sounds,
not the samples in those slots. In another project, a loaded kit plays whatever is in those slots there.

## After Fill

![After Fill with Own tracks, in the Volume view: KD, SN, CH and OH on tracks 1-4](img/trtot-after-own.svg)

*Layout **Own tracks**, in the Volume view: the kick, snare, closed hat and open hat on tracks 1-4. The hats
at velocity 70 show V 70; hits at 100 leave V empty, so the instrument's own level plays.*

![After Fill with Fewest: KD, CH and OH share track 1; SN goes to track 2](img/trtot-after-fewest.svg)

*Layout **Fewest**: the kick, closed hat and open hat never fall on the same step, so they share track 1.
The snare lands on the kick's steps, so it goes on track 2.*

![After Fill with Speed Half: the same beat, each step two steps apart](img/trtot-after-half.svg)

*Speed **Half**: the same beat, each step two pattern steps apart.*

What Fill does:

- On every track it writes, it replaces the steps in the fill's range: old notes and FX there are gone.
  Tracks it doesn't use aren't touched. **Undo** brings them back.
- It stops at a track's own length if [Variable Track Length](tracklength.md) made the track shorter.
- It writes no OFF steps: drums play out.

## The ready-made beats

Each one comes from a published drum-programming page; the plan lists them. All play at Speed Normal. In each
row below, a mark is a hit, louder (X), normal (x) or a ghost (g), and a dash is no hit. Rows the kit doesn't
have aren't loaded: add a row with that Name on the Kit page first.

### House / techno

**House 1** (16 steps)

```
KD  X---X---X---X---
CP  ----X-------X---
OH  --x---x---x---x-
```

**House 2** (16 steps)

```
KD  X---X---X---X---
CP  ----X-------X---
CH  x-x-x-xxx-x-x-x-
OH  --x---x---x---x-
SN  ---------------x
```

**House 3** (32 steps)

```
KD  X---X---X---X--- X---X---X---X---
CP  ----X-------X--- ----X-------X---
OH  --x---x---x---x- --x---x---x---x-
CH  x-g-x--gxg--x--g xg--x--gxg--x--g
```

**Jackin** (32 steps)

```
KD  X---X---X---X--- X---X---X---X---
SN  x---x---x------- x---x---x-------
CP  -X--X---X---X--- --X-X---X-X-----
OH  --x---x---x---x- --x---x---x---x-
SH  ----------x---X- ----------x---X-
```

**Minimal** (32 steps)

```
KD  X---X---X---X--- X---X---X---X---
CP  ----X-------X--- ----X-------X---
SN  ----x-------x--- ----x-------x---
CH  --x---x---x---x- --x---x---x---x-
SH  -----x--------xx -----x--------xx
```

**Tech hse** (16 steps)

```
KD  X---X---X---X---
CP  ----X-------X---
SN  -------g--------
CH  --x---x---x---x-
RD  x---x---x---x---
```

**Detroit** (16 steps)

```
KD  X---X---X---X---
SN  ----X------XX--X
RS  --xx--x--x-x--xx
CH  X--xXx--Xx--X--x
OH  --x---x---x---x-
```

**Techno** (32 steps)

```
KD  X---X---X---X--- X---X---X---X---
SN  --x---x----x-x-x --x---x----x-x-x
CH  xxXxxxXxxxXxxxXx xxXxxxXxxxXxxxXx
RD  x---x---x---x--- x---x---x---x---
LT  --------------x- --------------x-
SH  x-x------------- x-x-------------
```

**Disco** (32 steps)

```
KD  X---X---X---X--- X---X---X---X---
SN  ----X-------X--- ----X------gX---
CH  X-xgX-xgX-xgX-xg X-xgX-xgX-xgX-xg
OH  --------------x- ----------------
SH  ----x-------x--- ----x-------x---
```

### Hip hop / trap

**Boom bap** (16 steps)

```
KD  X-x---X---X-----
SN  ----X-------X---
CH  x-x-x-xxx-x-x-x-
```

**Hip hop** (32 steps)

```
KD  X--x------X----- X--x------X-----
SN  ----X-------X--- ----X-------X--x
CH  x-x-x-x-x-x-x-x- x-x-x-x-x-x-x-x-
```

**W. Coast** (32 steps)

```
KD  X-----X-X------- X-X---X-X-------
CP  ----X-------X--- ----X-------X---
OH  x---x-x-x---x--- x-x-x---x---x---
CH  --x-------x---x- ------x---x---x-
SH  ----x-------x--- ----x-------x---
```

**Trap 1** (32 steps)

```
KD  X-------------X- --X-------------
CP  --------X------- --------X-------
CH  x-x-x-x-x-x-x-x- x-x-x-x-x-x-x-x-
```

**Trap 2** (32 steps)

```
KD  X-----------X--- ----X-----------
CP  --------X------- --------X-------
SN  ---------------- ------------X-X-
CH  x-x-x-x-x-x-x-x- x-x-x-x-x-x-x-x-
```

**UK drill** (32 steps)

```
KD  X--------------- ----X-X-X-------
SN  --------X------- --X---------X---
CH  x--x--x-x--xx-x- x--x--x-x--x--x-
SH  x--x--xxx--x--x- xx-x--x-x--x--x-
OH  --x-----x------- --x-------------
```

**Miami** (32 steps)

```
KD  X-----X--------- X-----X---X--X--
SN  ----X-------X--- ----X-------X---
CP  ----X-------X--- ----X-------X---
CH  x-xxx-xxx-xxx-xx x-xxx-xxx-xx--xx
OH  -x-------------- ------------x---
SH  x-x---x-x-x---x- x-x---x-x-xx--x-
```

### Breaks / DnB / garage

**Amen** (64 steps)

```
KD  X-X-------xX---- X-X-------xX---- X-X-------X----- --XX------X-----
SN  ----X--x-x--X--x ----X--x-x--X--x ----X--x-x----X- -x--X--x-x----X-
RD  X-X-X-X-X-X-X-X- X-X-X-X-X-X-X-X- X-X-X-X-X-X-X-X- X-X-X-X-X---X-X-
CY  ---------------- ---------------- ---------------- ----------X-----
```

**DnB** (16 steps)

```
KD  X---------X-----
SN  ----X-------X---
CH  x-x-x-xxxxx-x-x-
```

**Raw DnB** (16 steps)

```
KD  X---------X-----
SN  ----X-------X---
CH  x-x-x-x-x-xgxgx-
RD  x-x-x-x-x-x-x-x-
```

**Neuro** (16 steps)

```
KD  X------X--------
SN  ----X-------X---
```

**DnB half** (16 steps)

```
KD  X---------X-----
SN  --------X-------
```

**UKG** (32 steps)

```
KD  X---------X----- X-X-------X-----
RS  ----X--g----X--- ----X--ggg--X---
CH  --x---x---x---x- --x---x---x---x-
SH  --x---x---x---x- --x---x---x---x-
CY  X--------------- ----------------
```

**2-step** (16 steps)

```
KD  X---------X-----
RS  ----X-------X---
OH  --x---x---x---x-
```

**2-step 2** (32 steps)

```
KD  X----------X--X- --------X--X--X-
SN  ----X-------X--- ----X-------X---
CH  --x---x---x---x- --x---x---x---x-
SH  -g----xg-g------ -gx---x--gxg----
```

**Electro** (32 steps)

```
KD  X-----X---X----- X-----X---X-----
SN  ----X-------X--- ----X-------X--X
CH  XxXxXxXxXxXxXxXx XxXxXxXxXxXxXxXx
RS  ---------------- -----------x-x--
```

**UK broken** (32 steps)

```
KD  X---------X----- X---------X-----
RS  ----X--x----X--- ----X--x--------
SN  ---------------- ---------------x
```

### Rock / pop / Latin

**Rock 1** (16 steps)

```
KD  X-------X-------
SN  ----X-------X---
CH  x-x-x-x-x-x-x-x-
```

**Rock 2** (16 steps)

```
KD  X-------Xx------
SN  ----X-------X---
CH  x-x-x-x-x-x-x-x-
```

**Funk** (16 steps)

```
KD  X-X-------X-----
SN  ----X--g-g--X---
CH  x-x-x-xxxxx-x---
OH  --------------x-
```

**Half-time** (16 steps)

```
KD  X---------------
SN  --------X-------
CH  x---x---x---x---
```

**Bossa** (32 steps)

```
KD  X-----x-X-----x- X-----x-X-----x-
RS  X-----X-----X--- ----X-----X-----
CH  x-x-x-x-x-x-x-x- x-x-x-x-x-x-x-x-
```

**Reggaeton** (16 steps)

```
KD  X---X---X---X---
SN  ---X--X--x-X--X-
CP  ---X------------
CH  x---x---x---x---
SH  ggxxggxxggxxggxx
```

**Son 3-2** (16 steps)

```
RS  X--X--X---X-X---
```

**Rumba** (16 steps)

```
RS  X--X---X--X-X---
```

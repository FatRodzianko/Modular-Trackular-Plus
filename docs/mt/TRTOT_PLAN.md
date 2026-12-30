# TR T0T: plan

Status (2026-12-23): **built, and passed in the emulator and on the unit** with Arp Fill 1.3, the whole beat's Length,
Show and Duplicate (4.13) and the theme colors (4.14) included (13.2-13.4, 17). Merged into `modular` as `trtot-1.0`; the popup code shared with
Arp Fill followed in `modular-1.5` (section 18). Humanize (4.9) is built and passed on the unit on 2026-12-27. The beats' FX and 27 more beats (6.1, 2026-12-28) are built and passed on the unit on 2026-12-28; the list's order and four hats changed after it. 1.3, a MIDI hit's `V` (7.3) and the Kit page's tracks on Fewest (4.5), passed on the unit on 2026-12-30 (13.5) and is released with Arp Fill 1.4 as `arpfill-1.4`. The user answered decisions D1-D9 and asked for accents
(section 15). The mockups are
`docs/mods/img/trtot-*.svg`, from `tools/docs/mockups_trtot.py`. The user page is
[docs/mods/trtot.md](../mods/trtot.md). TR T0T ("Tracker T0T", the user's name; the brief called it Drum Fill)
is Arp Fill's idea for drums: a drum machine inside CE's Fill popup that writes its beat into the pattern.

Read before this: [ARPFILL_PLAN.md](ARPFILL_PLAN.md) and [ARPFILL_STEPFX_PLAN.md](ARPFILL_STEPFX_PLAN.md).
This plan says where TR T0T is the same as Arp Fill and spells out only what's new.

## 1. What is asked

The user's request (2026-12-18), in short:

- Fill drum steps from common drum patterns, as Arp Fill fills an arpeggio.
- A kit: the user picks the instrument for each drum ("kick, snare, closed hat..."): a sample, the PERC
  synth, a sliced or beat-sliced sample, a `.pti` instrument, or a MIDI instrument. Where one instrument holds
  several drums (PERC, slices, MIDI), each kit row maps to one of them, with default mappings.
- Pick the kind of beat (four on the floor and others).
- Each drum on its own track, or on as few tracks as possible. Pick each drum's track if possible; otherwise
  fill from the cursor's track on. Warn when a sample would land on tracks 9-16, which play only synth and
  MIDI instruments.
- Pick which drums are filled (take the toms out, or keep only the kick).
- A drum machine page: per drum, its own steps; several drums shown at once; per step velocity, both step FX
  (there is no gate length to use one up) and mute. A drum with fewer steps than the longest repeats, shown as
  ghost steps as Variable Track Length shows them, without needing track lengths. Pages of 16 steps, up to
  128 or at least 64. The user's reference picture (a desktop drum sequencer: one row per drum, two bars of 16
  steps, bar height for velocity) is the model for this page.

Added by the user later the same day:

- It doesn't have to show 8 drums at once: 4 at a time, scrolled up and down, is fine.
- Timing options such as half time: the sequencer looks the same, but Fill stretches it over the pattern.

Answers given on 2026-12-18 (`AskUserQuestion`):

1. **Name:** TR T0T.
2. **Button:** on page 3 of the Pattern screen's buttons when there's a free slot; when page 3 is full, More
   gets a 4th page with the rest of the mods' buttons.
3. **Old steps:** Fill replaces the region on the tracks it writes, as Arp Fill does. Undo brings it back.
4. **Ready-made beats:** all four style groups (house/techno, hip hop/trap, breaks/DnB/garage,
   rock/pop/Latin), "as many as possible", each from a published page (section 6).

Then, after the first plan (2026-12-18): rows stay up to 128 steps (CE's longest pattern), the answers to
D1-D9 (section 15), and **accents**: an accent hit on a step, playing a second sound of the row's own (PERC's
second note of a pair, another sample, another note or slice), or the normal sound at full level (4.4, 4.5).

## 2. What exists already

### 2.1 Arp Fill: what TR T0T shares and what is new

| Part | Arp Fill 1.1 | TR T0T |
|---|---|---|
| Opening | Page 3 button, edit mode, cursor or selection | The same; page 4 when page 3 is full (4.1) |
| Screen | CE's Fill popup, `fillState` 2, 5 columns, More / Cancel / Fill on 5-7, Shift + More back | The same, `fillState` 3 |
| Live preview | The region rewritten from a pattern copy on each change; Cancel restores; Fill stores one Undo revision | The same, on every track TR T0T writes |
| Pattern-switch and save guards (8.2, 8.2.1) | `beforePatternLoad`, `patternToSave`, `openedOn`, every `fillState` test | The same rules. Arp Fill's lines stay as they are; TR T0T adds its own test for 3 beside each (8) |
| Held lists | CE's step popup while a column's button (or the Instrument or FX key) is held | The same, on the Kit and Steps pages |
| Library | `Mods/Arp Fill/...`, atomic save, card guard, 64 names | The same code, `Mods/TR T0T/Kits` and `Mods/TR T0T/Beats` |
| Own control | `cArpFillRow`: chord boxes, rhythm cells | One new control, `cTrTotView`: the step grid, the kit table, the beat preview |
| Writing a step | `writeStep`: instrument, `m`, `V`, FX, then the note | The same order (the interrupt sees the old step or the new one) |
| Rules | Notes from chords, a rhythm of up to 32 steps | Hits from up to 8 rows of up to 128 steps each, a speed and a layout (section 7) |
| Record | 305 B in `mods.bin` | Up to 5,510 B (9.2) |

**What can be shared in code.** The popup frame (title, columns, the red frame, More and its dots, Cancel,
Fill), the held lists, the pattern copy and its guards, the name keyboard, the confirm questions and the
library's file handling are the same in both.

**Decided (D1, the user, 2026-12-18): TR T0T gets its own copy first; Arp Fill's files aren't touched.** TR
T0T's pages may still change after its first unit runs, and the shared part is easier to draw once both mods
are settled. What Arp Fill does share now is CE's code where both hook in (`fPatternEdit.cpp`, the file
manager's save and pattern-load paths, `Sequencer::handleNoteOn`): TR T0T's test goes beside each of Arp
Fill's, and Arp Fill's lines stay as they are. Cost until section 18: a second pattern copy, 16.4 KB of SDRAM,
and fixes to the shared parts made twice.

**Since then, its own change (section 18):** with TR T0T passed on the unit, the common parts are in
`core/mods/modsFillPopup.cpp`, both mods on it, with one pattern copy.

### 2.2 CE's instruments, as a step plays them

Read from the source (2026-12-18); file and line in the session's notes.

| Instrument | How a step's note picks the sound | Tracks |
|---|---|---|
| Sample, one-shot or looping (`.pti` or loaded sample), 1-48 | Pitch: C5 (note 60) is the sample's own pitch (`play_memory.cpp`, `kMiddleNoteIdx`) | 1-8 only |
| Sample in **Beat Slice** mode (`playModeBeatSlice`, 5) | Slice = note - 24, so C2 is slice 1 (`FIRST_BEAT_SLICE_NOTE`); notes past the last slice play the last one; pitch fixed (`play_memory_beat_slice.cpp`) | 1-8 |
| Sample in **Slice** mode (`playModeSlice`, 4) | The note is pitch only; the slice is the instrument's selected slice, or the one the Slice FX (`S`, value 0-47) forces (`mtAudioSequencer.cpp`) | 1-8 |
| Synth S1-S3 (instruments 64-66) with the **PERC** engine | The note picks the voice. The engine's own section names, as the Tracker+ shows them: Kick (C5), Snare (D5), Hihat (E5-G5), Cymbal (A5), Percussion (B5), Tom (C1-B4, C6 and up) (`PsynLoader.cpp` moves them up an octave). CE's own host code lights the pads in pairs of notes (`cInstrumentEditor::isSynthPercSectionBegin`, `fIinstrEdit.cpp`): kick C5-C#5, snare D5-D#5, closed hat E5-F5, open hat F#5-G5, cymbal G#5-A5, perc A#5-B5, and bass from C1 and from C6. So each drum has two notes, which is what TR T0T's accent uses (4.5). PERC is a closed engine: nothing more is known (licence 2(c)), so which note of a pair is the harder hit is for the unit (D5) | 1-16 |
| Synth with another engine | The note's pitch | 1-16 |
| MIDI M01-M16 (48-63) | The note, sent as note + 12 × (2 - Middle C) (`mtMidi.cpp`, Config → MIDI → Middle C) | 1-16 |

- Up to 48 slices (`MAX_SLICE_NUMBER`); slices have no names in `strInstrument`, only start points.
- CE has no drum map or kit anywhere. The PERC names and the Beat Slice note rule are all there is to build on.
- Tracks 9-16 take only MIDI and synth instruments: `changeInstrumentInSpecificOrder(..., true)` turns a
  sample into MIDI there, and the sequencer plays a sample only on tracks 1-8 (`mtSequencer.cpp`,
  `isSampleTrack`).
- A track plays one note at a time. On a sample, the next note cuts the one before (one voice a track); on a
  synth, the next note sends the old one's note-off. This matters for Fewest tracks (7.3).

### 2.3 Variable Track Length's ghost steps

Track Length draws a short track's steps past its length in grey, as the loop it plays there, and nothing
where those steps are empty (`docs/mods/tracklength.md`). TR T0T's Steps page draws a short row the same way:
past its length, its own steps repeated, grey. It reads nothing from Track Length; a row's length is TR T0T's
own. When Fill writes into a track that Track Length has made short, the fill stops at that track's length
(7.1), as Arp Fill's does.

### 2.4 Slice Loop

Slice Loop (`slicethru`) changes how a Slice instrument plays through its slices; it doesn't change which
slice a note or the `S` FX picks. TR T0T writes what a user would type, so the two work together.

## 3. User flow

1. **Open.** Rec (edit mode), cursor on a track (the first track TR T0T may write) or a selection of steps,
   More to page 3 (or 4), **TR T0T**. It keeps a copy of the pattern, writes the beat with the current
   settings at once, and opens on the page used last.
2. **Set.** Four pages, More for the next, Shift + More back: **Beat**, **Steps**, **Kit**, **Library**.
3. **Preview.** Every change rewrites the tracks at once from the copy; Play to hear it.
4. **Fill** keeps it (one Undo revision); **Cancel** puts the pattern back. As Arp Fill, sections 3 and 8.2.

The region is the cursor's whole pattern with no selection, or the selection's steps (rows). Tracks come from
the kit (7.2), counted from the cursor's track (or the selection's first track). A selection's tracks don't
limit which tracks are written: the kit decides that, and the Kit page says which (Plays on).

## 4. Screens

All mockups: `docs/mods/img/trtot-*.svg` (`tools/docs/mockups_trtot.py`). Every TR T0T string is new; CE's
strings in them (Cancel, Fill, More, Instruments, Fx, Pattern, Length...) are CE's.

| Mockup | State |
|---|---|
| `trtot-button.svg` | Page 4 of the buttons, with TR T0T; four dots under More |
| `trtot-beat.svg` | Beat page: Beat list on House 1, its preview |
| `trtot-speed.svg` | Beat page, Speed on Half: "16 steps, filled over 32" |
| `trtot-layout.svg` | Beat page, Layout on Fewest |
| `trtot-steps.svg` | Steps page: rows 1-4 (KD SN CP RS), steps 1-16; accents (yellow bars) on KD 1 and SN 13; cursor on SN step 13, Velocity framed ("Acc 100"); RS (12 steps) shows ghost steps 13-16 |
| `trtot-steps2.svg` | Steps page scrolled: rows 5-8, steps 17-32; CH and OH (16 steps) all ghost; a muted step on RD; FX 1 framed on SH's Roll |
| `trtot-fxlist.svg` | Steps page with FX1 held: CE's Fx list |
| `trtot-mute.svg` | Steps page, Shift held: Solo and Mute on the first two buttons; CP muted |
| `trtot-solo.svg` | Steps page, SN soloed |
| `trtot-kitrows.svg` | Kit page with Row held: All, then the rows |
| `trtot-kit.svg` | Kit page: the default kit's 8 rows on S1 (PERC), each on its own track, with their accent sounds |
| `trtot-kitaccent.svg` | Kit page after Note: Instrument and Sound edit the accent sound ("Acc. Instr.", "Acc. Sound") |
| `trtot-sound.svg` | Kit page with Sound held: the synth's notes with the PERC part each plays |
| `trtot-instruments.svg` | Kit page with Instrument held: CE's instrument list |
| `trtot-kitwarn.svg` | Kit page: a Beat Slice sample on every row, cursor on track 7: rows 3-8 not filled, the warning |
| `trtot-library.svg` | Library page, Kits |
| `trtot-after-own.svg`, `trtot-after-fewest.svg`, `trtot-after-half.svg` | The pattern after Fill: Own tracks (Volume view), Fewest, Speed Half |
| `trtot-config.svg` | Config → Mods → TR T0T, the switch for new projects |

### 4.1 The button and the 4th page

- `modPatternButtons` gets `{ Mod::trtot, "TR T0T", functTrTot }` after Arp Fill. It takes page 3's next free
  slot (2-6), as every mod button does.
- With six mod buttons on (Humanize, Copy to New, Trk Len, Visual, Arp Fill, TR T0T), page 3 is full. Then,
  and only then, More cycles four pages: 1, 2, 3, 4, 1. Page 4 has the buttons that didn't fit, from button
  0, and More on 7 with four dots (`trtot-button.svg`). With five or fewer mod buttons, nothing changes from
  today. This is a hook in `functNextActionButtonPage` and the page-3 label code, in the registry
  (`modsPatternButtons.h`), so a later mod gets the same.

### 4.2 Every page

As Arp Fill's (`ARPFILL_PLAN.md` 4.2): title " TR T0T: <page>", columns 0-4, More (four dots), Cancel, Fill;
a column's button selects it (the red frame), a second press goes one value on; the jog changes it; pads
pick a list row (pad 1 the top), and on the columns CE's pattern has (instrument, note, volume, FX) set the
value and light it as CE does (4.10). Buttons that act (Load, Save, Delete) never take the frame. Holding a
column's button that has a long list opens it as CE's step popup while held (180 ms, CE's
`kStepPopupShowDelay`), as on Arp Fill's Rhythm page.

### 4.3 Beat page (`trtot-beat.svg`, `trtot-speed.svg`, `trtot-layout.svg`)

| Column | Values | Default |
|---|---|---|
| Beat | Custom, the ready-made beats (section 6), then the saved ones (Library) | Custom, empty, on a new project |
| Speed | Normal, Half, Quarter, Triplet, Half trip | Normal |
| Layout | Own tracks, Fewest | Own tracks |

Columns 3-7 hold the preview: the picked beat's rows as the Steps page will show them (16 steps; a beat
longer than that shows its first 16), and how many steps it fills at this Speed. Picking a beat copies it
into the project's own (Custom once edited), as Arp Fill's progressions do. The preview is beyond the request
(section 16).

### 4.4 Steps page (`trtot-steps.svg`, `trtot-steps2.svg`, `trtot-fxlist.svg`)

The drum machine. One control of the mod's draws, from the top:

- **The strip** (y 58-78): a box for each page of 16 steps up to the longest row (1-16, 17-32... up to 8
  boxes for 128), the shown page lit; at the right "Rows 1-4 of 8".
- **Step numbers** (y 82): the shown page's 16, every 4th brighter.
- **Four lanes** (y 92-420, 82 px each): at the left the row's name (KD), its instrument as the pattern shows
  it (S1, 12, M10) and its length ("Len 12"); then 16 cells, 42 × 76 px, every group of 4 shaded as in the
  reference picture. A hit is a white bar from the bottom, its height its velocity. Past the row's length the
  cell shows the row's own step that plays there, grey (ghost). A muted hit is an outline. A step with an FX
  shows its FX letters at the top of the cell (C, R...); its values are on the labels. An accent has a
  yellow bar (CE's instrument yellow) instead of a white one. (Planned as a yellow cap on the white bar; the
  rig's count with a list held came within 250 bytes of the frame's limit, so the fallback in 10.1 was
  taken, 2026-12-18.)
- A thin scroll bar at the right edge shows which 4 of the kit's rows are shown.
- The cursor is CE's red frame round one cell.

**Keys** on this page:

| Key | Does |
|---|---|
| Left, Right | The cursor along the steps; past the page's edge the next page shows. A row's steps past its length can be visited (they're ghosts: Note there sets the row's own step that plays there) |
| **Shift + Left/Right** | A whole page (16 steps) at a time, so step 113 of 128 is 7 presses away |
| Up, Down | The cursor to the row above or below; the lanes scroll to keep it shown |
| **Note** | Goes round: no hit, hit, accent, no hit. A new hit takes the row's last velocity (100 at first); an accent keeps it |
| **Shift + Row, Shift + Length** | Solo and Mute for the cursor's row (4.8); the labels say so while Shift is held |
| **Shift + Note** | Mute or unmute the hit: it stays, with its velocity and FX, but Fill doesn't write it |
| **Delete** | Clears the step: hit, mute and FX |
| **FX1**, **FX2** held | CE's Fx list for that FX of the cursor's step; letting go puts the frame on that column, so the jog sets its value (as in the pattern) |
| Jog | The framed column's value |

**Columns:**

| Column | Values | Notes |
|---|---|---|
| Row | the kit's rows by name | The same as Up and Down |
| Length | 1-128 | The row's own length. The fill repeats it (7.1) |
| Velocity | --, 1-100, shown "Acc 80" on an accent, Muted | The cursor's step. On "--" the jog's first turn adds a hit at 100; turning below 1 takes it off. One past 100 is the accent (Acc 100), and turning back takes it off; the button does the same (2026-12-20). The pads as CE's Volume column (4.10) |
| FX 1 | CE's FX and value, "----" for none | The jog sets the value; held (or FX1 held) the list. On a Slice row, FX 1 is the slice (7.4): it shows "S" greyed and can't change |
| FX 2 | the same | |

Arrows move the cursor here, not the columns (Arp Fill's Left/Right move columns). A drum machine's cursor
needs both directions; columns are picked with their buttons. The reminder at the top right says what Note
and Shift + Note do, as Arp Fill's Rhythm page reminds of FX1.

**Pads** pick a list row in the framed column, as on Arp Fill; Velocity and the FX columns as CE's (4.10).
Playing hits on the pads (as a TR's step
buttons) doesn't fit: the pads are 12 × 4 and a page is 16 steps (section 16).

### 4.5 Kit page (`trtot-kit.svg`, `trtot-kitaccent.svg`, `trtot-sound.svg`, `trtot-instruments.svg`, `trtot-kitwarn.svg`)

A table of the kit's 8 rows, the mod's control: Row, Name, Instrument, Sound, Accent, Track, Plays on. The
cursor's row is lit. The five columns' buttons edit the cursor's row; Up and Down move it.

| Column | Values | Default |
|---|---|---|
| Row | All, 1-8 | 1. On **All**, Instrument sets every row at once, each with its default Sound and accent (the default mapping) |
| Name | KD Kick, SN Snare, CP Clap, RS Rimshot, CH Closed hat, OH Open hat, LT Low tom, MT Mid tom, HT High tom, CY Crash, RD Ride, CB Cowbell, SH Shaker, PC Perc | KD SN CP RS CH OH RD SH, the names the ready-made beats use most (section 6) |
| Instrument | --, then CE's Instrument popup's list (synths, samples, MIDI), held to open | -- (row not filled until set) |
| Sound | depends on the instrument (below), held to open | the Name's default for that instrument |
| Track | Off, Auto, 1-16 | Auto |

**Accent sound.** Pressing **Note** on the Kit page switches the Instrument and Sound buttons to the row's
accent sound: their labels read **Acc. Instr.** and **Acc. Sound**, the Accent heading lights, and the hint at
the top right says "Note: Switch to: Normal" (`trtot-kitaccent.svg`). Note again goes back. The accent
can be any instrument and sound, so on a sample row it can be another sample, another note or another slice.
With **--** (no accent sound), an accent hit plays the normal sound, louder (4.12, 7.3). The Steps page's FX1
and FX2 keys switch Arp Fill's Rhythm page the same way; here Note does it, as the Kit page has no FX.

**Sound**, by instrument:

| Instrument | Sound list | Written | Default for each Name, with its accent |
|---|---|---|---|
| Synth with PERC | the notes, each with the part CE's pad code gives it ("E5 Closed hat", "F5 Closed hat") and the engine's Tom from C6 | the note | KD C5 (accent C#5), SN D5 (D#5), CP A#5 (B5), RS B5, CH E5 (F5), OH F#5 (G5), CY G#5 (A5), RD A5, SH A#5, PC A#5 (B5), CB B5, LT C4, MT A4, HT C6. Which of a pair is the harder hit, and what the low notes sound like, are for the unit (D5) |
| Other synth | notes | the note | C5, no accent |
| MIDI | notes 0-127 as sent, shown as the pattern's note, the list with the General MIDI drum name ("C3 Kick", "F#3 Closed hat"; 4.10) | sent note - 12 × (2 - Middle C) | GM: KD 36, SN 38, CP 39, RS 37, CH 42, OH 46, LT 45, MT 47, HT 50, CY 49, RD 51, CB 56, SH 70, PC 75; no accent sound, so an accent is the same note at velocity 100 |
| Sample in Beat Slice mode | Slice 1 to its slices | C2 + slice - 1 | row n: slice n; no accent |
| Sample in Slice mode | Slice 1 to its slices | C5, and the Slice FX in FX 1 (7.4) | row n: slice n; no accent |
| Other sample | notes | the note | C5 (the sample's own pitch); no accent |

The MIDI names are General MIDI's drum map (a published standard), as list text, not a mapping the firmware
enforces. A row's Sound is kept when its Instrument changes only if it still makes sense (a slice past the new
sample's slices goes to its last). The table shortens long sounds to fit ("C.hat E5", "O.hat F#5").

**Track:** Off leaves the row out of the fill (the toms in the request). Auto takes a track as Layout says
(7.2). A number puts the row on that track, whatever the Layout. An accent sound on a sample instrument plays
only on tracks 1-8 too: a row whose accent is a sample is placed as a sample row.

**Plays on** says what Fill will do with the row now: "Track 4", "Tracks 1, 2" or "Tracks 1-3" (Fewest: the
tracks the row's hits are on, from `fill`'s `RowTracks`; until 1.3 it read "Shared from 1", which said nothing), "Off", or, in
yellow, "Not filled: 9-16" and "Not filled: no track". With any yellow row, the title's right shows, on yellow,
"Samples don't play on tracks 9-16" (or "Some rows have no track"). Such rows are left out of the fill; their
steps stay in the beat (`trtot-kitwarn.svg`). This is the warning asked for. Fill itself doesn't stop to
ask: the Kit page already says it, and the preview has it.

### 4.6 Library page (`trtot-library.svg`)

Arp Fill's page with Show: Kits, Beats. A kit is the 8 rows' Name, Instrument, Sound, accent sound and Track.
A beat is the rows' names, lengths, steps (with accents and mutes) and FX, and Speed. Kits name instrument slots
(S1, sample 12, M10), not the samples in them: a saved kit used in another project plays whatever is in those
slots there (D4, the user's OK).

**Later: kits with their samples** (the user asked what it would take). Each instrument is a `.pti` file in the
project (`instruments/NN name.pti`), sample included. A kit could copy those files into its folder on the card,
and loading it would bring them into instrument slots the user picks. That loading is CE's file manager's work
(the Sample Loader's import path, which hasn't been read for this plan): files of up to megabytes copied over
many main-loop passes, room needed in sample memory, a question before a slot is replaced, and nothing played
from those slots until it's done. A version of its own, planned after reading that path.

### 4.7 Not drawn

Save's name keyboard and the Delete and overwrite questions are CE's screens with TR T0T's title, as Arp
Fill's. The pattern while TR T0T is open is the pattern screen behind the popup; there is no Pattern page as
Arp Fill has (decision D9).

### 4.8 Solo, Mute and hearing a sound (2026-12-20, after the device run in 13.2)

- **Solo** (Shift + Row on the Steps page): `soloRows`, a bit a row, off at open. Only in the preview: `fill`
  gets the silent rows as a mask, places them as always, and writes a note-off (`kNoteOff`, CE's
  `STEP_NOTE_OFF_DEFAULT`) where each of their hits would go, so a Roll that's going ends at the track's next
  hit instead of never. Solo wins over Mute while listening.
- **Mute** (Shift + Length): `Row::muted`, bit 7 of the row's Track byte in the project's record. The record's
  size and version stay, and the firmware that was on the unit on 2026-12-20 reads such a byte as Auto. Not in
  a kit or beat file. Fill writes nothing for a muted row, but its track is still placed and cleared, so the
  other rows don't move when it's muted.
- **Shift** is polled in `update()` (only on the Steps page with no list open). The drawing: a silent row's
  bars in the colors of a row past its length; Mute in the theme's red under the name; the soloed row's name on yellow; "Solo: SN" on every page.
- **The Kit page's All line and the Row list**: nothing said that All exists. Nine lines of 36 px instead of
  eight of 40.
- **Hearing a sound** (`hearKit`): while stopped, when the cursor comes to a row or its sound changes, once it
  has rested 80 ms, and on Shift + Note. `Sequencer::previewNote` plays it as `handleNoteOn` plays a live note,
  on the row's track, at the instrument's own velocity, and marks the track's note open, so CE's `play()` and
  `stop()` end it as they do a pad's. The note-off comes after 800 ms, with the next sound, on leaving the page and on
  closing. Main loop only; a mute in the Performance or Mixer screen (`isTrackEngineMuted`) sends it to the
  next track that isn't muted.

### 4.10 The pads and the other controls as CE's (2026-12-21)

On the unit (2026-12-21) the Kit page's Sound took pad n as the list's row n: C0 to B3 on a note sound, where
CE's pads give C3 to B6 on a new project (C5 the second row's first pad), and no pad was lit. The user asked
for the pads to follow CE's note entry for each kind of instrument, and for all of TR T0T's controls to be
checked against CE's own. CE's rules, from its code, and what TR T0T now does:

| Control | CE | TR T0T |
| --- | --- | --- |
| Sound, a note (sample, synth, PERC, MIDI) | `getNoteFromPad(pad)`: the project's pad layout (Scale, Root note); the note's pads lit in the back layer (`countPadsWithNote`, `lightUpPadBoard`) | the same. MIDI: the pad gives the pattern's note, the kept sound is the note the drum machine gets (`soundOfNote`, Middle C) |
| Sound, a Beat Slice sample | note = pad + 24: pad 0 slice 1; the slices lit, the step's slice in the front layer | the same |
| Sound, a Slice sample | the Slice FX value: one pad a value from pad 0 | the same; its pad lit |
| Instrument | the Instrument popup: pad = its list's row (S1 first on the Tracker+), the row lit (`lightUpPads`) | the same: pad 0 S1; "--" is the jog's (it was pad 0) |
| Velocity | the Volume column: `mapClamped(pad, 0, 47, 0, 100)`, lit at `round(v * 47 / 100)` | the same; the last pad was the accent, now 100 (the accent is Note's and the jog's) |
| FX value, FX type | the FX columns: one pad a value up to 48 values; the type's list row while FX1/FX2 is held | the same (the value's mapping was already CE's), now lit |
| Shift + jog on a note | an octave (`changeSelectionNote`) | the same on a note sound; a slice still one at a time |
| A pad held | plays until let go; the pad lit in the front layer while held | on Instrument and Sound, the row's sound until let go (`hearHeld`); the held pad stays lit through TR T0T's redraws |
| Labels | "Fill Fx 1", "Fx Value", "Fx Type" | "Fx 1", "Fx 2" (were "FX 1", "FX 2") |
| MIDI notes | note names (`mtNotes`) | the label and the table show the pattern's note (F#3); the Sound list adds General MIDI's name (F#3 Closed hat). Were "42 Closed hat" |

Kept as they are: lists picked by pad position (CE's Fill); the Beat page's lists unlit (CE's Fill lights
none); held lists drawn as CE's step popups; clamping at a list's ends; Shift and Delete, which CE's Fill turns
off and TR T0T uses (Solo, Mute, clear a step). The Kit hint reads "Shift+Note: Preview Sound   Note: Switch
to: Accent" (or Normal), and while playing "Note: Switch to: ...", in the user's words.

Where CE is inconsistent, TR T0T follows the control it looks like: Instrument as CE's Instrument popup (a
list held), not the pattern's instrument column (pad = instrument 01 first); the FX value as the pattern's FX
column, not CE's Fill (which spreads every FX over 48 pads).

Test: `test_trtot_pads.py`, on TT1 PERC (PERC, MIDI with Middle C moved, Velocity, an FX) and TT2 Samples
(a sample, Beat Slice, Slice), with the lights read from `padsBacklight`'s calls and the held pad's note-on and
note-off.

### 4.11 Checked against Arp Fill's UI audit (2026-12-22; built as drawn)

Arp Fill's audit (`ARPFILL_UI_AUDIT.md`, branch `claude/arpfill-ui-audit`) compared Arp Fill's screen with CE's. Its
items, checked here against `trtotCe.cpp` and in the emulator (Original, Monochrome and Anniversary themes):

**Not as CE:**

| Audit | TR T0T before | Built |
| --- | --- | --- |
| D1, D3, D8 | The mod's control draws in fixed colors copied from CE's Original theme (`kGrey08` to `kYellow`), page dots and panels included, and its panels are flat. On Monochrome the grid and the table stay near-black beside gray lists, and the hints can hardly be read | The theme's colors, by the roles in the audit's section 9, read when drawn; CE's label dots; CE's fade (112 B) |
| D7 | Step numbers, the page strip, Length, "Len 16" and "16 steps" are always decimal from 1 | Nothing: they stay decimal from 1. Hex by Config's Numbering mode was drawn and built on 2026-12-22, then taken out the same day on the user's word: CE uses that setting only for pattern numbers, rows, the pattern's Length and the song position. Fill's own values, Step jump and the instrument speeds are decimal in every mode |
| P7 | Left and Right do nothing in a held list | 12 rows up and down, as CE's Instrument and Fx popups |
| M1 | Delete: the bare name, No and Yes | `"name"?`, Cancel and Delete, in CE's button colors |
| M2 | "Couldn't save", "Couldn't load" | "Save failed", "Load failed" |
| D9 | On Steps and Kit the frame sits at `100 * c`, CE's at `100 * c + 1` | `columnX(c)` |
| not in the audit | Length by pad: pad n is n steps, so 49 to 128 can't be reached, and no pad is lit | CE's Length pads (`mapClamped(pad, 0, 47, 3, 191) + 1`): pad n is 4 × n steps, so 16 is the 4th pad and 128 the 32nd; the value's pad lit, the pads past 128 do nothing. Lengths between the fours need the jog wheel |

**Already as CE** (4.10): P1 to P5, P8 and D5. **Doesn't apply:** D2 (no page of TR T0T draws a border) and D6 (no
percentages). P6 differs on purpose: each row has its own track, so the list stays whole, and a sample on
tracks 9-16 is warned about and not filled. **Optional, as in the audit:** D10 (the label's frame and the red step
cursor at once), M3 (the Fx list's description), M4 (titles without a colon).

**Also needed by the theme's colors:** the Solo line and the Kit page's warning are yellow text on the title bar, which
can't be read on Monochrome's light one. They are black on yellow instead, as a soloed row's name box is.

**The grid's colors:** the cells take `patternTrackerColors[11]` and `[12]`, in turn every 4 steps. `activeBarColors[3]`
and `[4]`, Arp Fill's cells and panel, are one color on Monochrome and Anniversary, so the fours wouldn't show.

**Drawn** (`docs/mt/trtot-ui/`, from `tools/docs/mockups_trtot_ui.py`; blue dashes mark what changes):

| Drawing | Shows |
| --- | --- |
| `steps.svg`, `steps2.svg`, `beat.svg` | D1, D3, D8 on Original (drawn first with hex numbers, since redrawn in decimal) |
| `lengthpads.svg` | The length each pad sets (not a screen) |
| `delete.svg`, `savefailed.svg` | M1, M2 |
| `solo.svg`, `kitwarn.svg` | The Solo line and the warning, black on yellow |
| `mono-*.svg`, `anniv-*.svg` | D1, D3, D8: the pages on Monochrome and Anniversary |
| `kitaccent.svg`, `setting.svg`, `setting-open.svg` | 4.12 |

Not drawn: P7, which looks the same, and D9, one pixel. The user approved the drawings on 2026-12-22 ("Build as
drawn"). The mockups and the screen test read the theme's colors from `Themes.cpp` (`tools/docs/cethemes.py`).

### 4.12 The accent's level and its setting (2026-12-22; built as drawn)

After the 2026-12-21 image's device run: the title reads "Kit, Accent" with a capital A, and an accent on a sample is far
too loud, as V 100 is +24 dB. Asked for: about V 60 on a sample at 0 dB, or its equivalent, with a project or mod
setting to change it.

- **Setting:** Config, Project Settings, TR T0T, "Sample accent", 50 to 100, default 60. It is saved with the project.
  Each value shows its dB, from CE's `ampLogValues`: "60 (4.80 dB)".
- **What it writes:** V = the sample's Volume + (setting - 50), at most 100. A sample at Volume 40 gets V 50 from 60.
  A sample at Volume 0 stays at 0.
- **Not changed:** a row with an accent sound plays that sound; synths and MIDI keep V 100.
- **When it's heard:** the next time TR T0T opens or its beat is written; notes already filled stay.
- **The menu's value** is a byte in ordinary RAM (`sampleAccentMenu`), copied to and from the settings: `cMenuItem`'s
  constructor writes its value before `main`, when SDRAM isn't up, and the settings are in SDRAM. `test_step0.py`
  checks its address.

### 4.13 The whole beat's Length, and every step in the preview (2026-12-23; approved as drawn, built)

Asked for before release: set the length of the whole beat, on the Beat and the Steps pages, and see the steps past
16 on the Beat page. Mockups: `trtot-ui/length-*.svg` (`tools/docs/mockups_trtot_length.py`).

**Beat page** (`length-beat`, `length-beat2`, `length-beat16`, `length-beatrows`): two columns under the preview,
which keeps its width.

- **Length** (column 3): 1-128, the whole beat's. The jog, the button and the pads work as on the Steps page's Length
  (4 steps a pad). Up raises it, Down lowers it.
- **Show** (column 4): which 16 steps the preview shows, up to the longest row. The word is the Library page's. The
  jog, the button, Up and Down, and the pads (the first pad 1-16, the second 17-32) change it. Shift + Left and Right
  do too, as on the Steps page. Picking a beat goes back to 1-16. It edits nothing.
- The preview gets the Steps page's strip of boxes (1-16, 17-32...). Its rows go from 40 to 38 px apart for it.
- A row shorter than the longest shows its repeats in gray, as on the Steps page. Today they aren't drawn, and steps
  17-32 of a 16-step row would look silent.

**Steps page** (`length-steps1`, `length-steps`, `length-steps16`, `length-steps64`):

- **All** above row 1, as on the Kit page: Up from row 1, Row's first value, or Row's first pad. Its box is in the
  empty corner at the strip's left, so the four rows keep their height. The page still opens on a row.
- On All, **Length** is the whole beat's. Left and Right go 16 steps at a time. Velocity, Fx 1, Fx 2, Note, Shift + Note,
  Delete, FX1 and FX2 do nothing, and the three columns are gray. Shift + Row does nothing; Shift + Length is Duplicate (below).

**Both pages:**

- Length always shows a number: the longest row's, which is how long the beat is. (The first draft showed "Mixed" when
  the rows differed, and the first turn made them all the same: the user's question of 2026-12-23 took it out.)
- It works as CE's pattern Length does with Track Length on. The rows as long as the beat follow it. A shorter row
  keeps its own length and repeats. A row can't be longer than the beat: 32 with rows of 12 and 16, turned to 14,
  gives 12 and 14; turned back up, the 16 comes back. The rows' own lengths are kept in RAM while TR T0T is open
  (8 bytes): a new `mods.bin` field isn't needed. After that a row cut to the beat's length follows it.
- A row's own Length works as today: past the beat's it makes the beat longer, and the other rows keep theirs.
- Shorter: the steps past the end stay in memory and come back if Length goes up again, until the project is opened
  again or another beat is picked. A saved project or beat holds only the steps within the length (as today, 9.2).
- Longer: the new steps are empty, or what was there before, as a row's Length does today.
- **Duplicate** (the user's, 2026-12-23; `length-dup-*`): CE's Duplicate Pattern (`Sequencer::duplicatePattern`) for the
  beat. The Length doubles and the second half is a copy of the first: hits, velocities, accents, mutes and FX. It's
  Shift + Length wherever Length is the whole beat's: the Beat page, and All on the Steps page. While Shift is held the
  button reads "Duplicate", "Beat" (CE's reads "Duplicate", "Pattern"); a hint at the top right says so. On a row,
  Shift + Length stays Mute.
  - The rows as long as the beat get the copy. Shorter rows keep their length and repeat, as short tracks do when CE's
    Duplicate runs with Track Length on. The pattern Fill writes is the same until a step is changed.
  - Past 64 steps it's gray and does nothing: 128 is the longest. CE refuses there too, with a message.
  - The page goes to where the copy starts (Show on Beat, the steps on All), as the mockups show after it.
  - It replaces steps kept past the end. Length turned back takes the copy off; Cancel undoes it in the pattern.
- It's an edit, so Beat shows Custom, as after any change on the Steps page. A beat picked afterwards brings its own
  length. Speed stays apart: 16 steps at Half still fill 32.
- It's the beat's length, not CE's pattern Length, which doesn't change.

**Decision D10** (the user's, 2026-12-23): Length adds empty steps; a copy comes from Duplicate.

**Cost**, measured on the MT build of 2026-12-23: the Steps page's fullest frame +80 B, the Beat page's +0.8 KB (10.1);
flash 1.5 KB and 24 B of DTCM, the color fixes and Arp Fill 1.3 included (10.2). No change to `mods.bin`, the kit and
beat files, the interrupt's code or the System folder.

**Build order**, after approval:

1. Finish the Arp Fill 1.3 merge and the theme colors (17), each its own commit, so this lands on a tested base.
2. `trtot.cpp`: `setBeatLength` and `duplicateBeat`, with host tests: every length, rows that follow and rows that
   keep theirs, down and up again, the encoded record.
3. `trtotCe.cpp`, Steps: the All state, its box, Row, Length, the keys that do nothing on it, the pads.
4. `trtotCe.cpp`, Beat: Length, Show, the strip, the gray repeats, Shift + Left and Right.
5. Tests: `test_trtot_screen.py` (both pages in all 16 themes, 128 steps, the byte counts), `test_trtot_keys.py`
   (every key and pad on All and on the two columns, stopped and playing), `test_trtot.py` (the pattern written after
   House 3 at 16 against the model, a save and a power-on), Length turned while playing.
6. User page and its mockups: Beat, Steps, and every other picture of those pages.
7. MT and recorder images, the memory and static-init checks, the release tier, then one device list with its projects,
   Arp Fill 1.3's and the theme colors' checks in the same list.

### 4.14 Colors on the card's themes (2026-12-23; after the TT8 run)

Only CE's three built-in themes had been checked. On the 13 in the card's `System/Themes`, some things couldn't be told
apart. The user saw this list after the change was made, and kept it. The rules, in `trtotCe.cpp` and mirrored in
`tools/docs/cethemes.py`:

- An accent is the theme's yellow, or the text's color where the hits are nearly that yellow (the three channels'
  differences add up to 130 or less), as on Crimson.
- A repeat past a row's length is a label's background, or the text of an inactive label if that's brighter. The first
  was the cells' own color on most of them (Retro, Crimson).
- The Kit page's row is a tenth of the way from the panel to the text. CE's lit button is the text's own color on
  Monokai, Retro and Cyberpunk2077, so the row's texts vanished.

`test_trtot_screen.py --parts card` measures all three on each of the 16 themes.

### 4.9 Humanize (planned 2026-12-25; approved as drawn and built 2026-12-26; passed on the unit 2026-12-27)

Asked for on 2026-12-20: Shift + Velocity on the Steps page sets a percentage for each row, 0 to 100 %, for how far a
hit may land from its step, early as likely as late. Checked against `modular` 84fe543 (`modular-1.5`) and built on
5705d12 (`modular-1.6`). Mockups:
`trtot-ui/hum-*.svg` (`tools/docs/mockups_trtot_humanize.py`; blue dashes mark what's new).

| Drawing | Shows |
| --- | --- |
| `hum-shift.svg` | Shift held on a row: Solo, Mute, **Humanize 10 %** |
| `hum-steps.svg`, `mono-hum-steps.svg` | After Shift + Velocity, Shift let go: the jog wheel sets Humanize, here 20 % |
| `hum-velocity.svg` | Velocity pressed: the page as today, with each row's percentage beside its name |
| `hum-all.svg` | The same on All |
| `hum-solo.svg` | A soloed row's percentage, black on yellow |
| `hum-after-own.svg`, `hum-after-fewest.svg` | The pattern after Fill in the Micro-move/Volume view, worked out by the rules below |

The Beat, Kit and Library pages and Config don't change.

#### The control

- **Shift held:** the third button reads **Humanize** and the row's percentage, beside Solo and Mute.
- **Shift + Velocity:** the red frame goes to that column, and it stays Humanize after Shift is let go. The jog wheel sets
  the percentage, and Up and Down move to the next row, so all the rows can be set in one go. Pressed again, one value on
  (from 100 to 0), as every column's button.
- **Back to Velocity:** press Velocity without Shift (that press changes nothing else), pick another column, or leave the
  page.
- **Shift + jog with the frame on Velocity** also sets Humanize, as the label reads Humanize then. Today it changes the
  velocity.
- **Pads:** as Velocity's (`mapClamped(pad, 0, 47, 0, 100)`): the first pad 0, the last 100, the value's pad lit.
- **The number** is "10 %", with CE's space (Fill's Density).
- **Each row's percentage** shows beside its name, and nothing at 0 %. Without it a row's setting could be seen only one
  row at a time with Shift held. This is beyond the request.
- **Note, Shift + Note, Delete, FX1 and FX2** work as today while the column is Humanize.
- **Beat keeps its name:** Humanize isn't part of the beat, as Mute isn't.

**On All** (decision H1): the Length rule of 4.13, so the page has one rule.

- It shows the highest row's percentage. The rows at that percentage follow it. A lower row keeps its own, and no row goes
  over it. Turned down and up again, a lowered row gets its own back while TR T0T is open.
- With every row at 0 %, as on a new project, all of them follow: All to 20 % sets every row to 20 %. A kick then set to
  0 % stays on time when All goes on to 30 %.
- Velocity itself stays gray on All, as today.

#### What moves, and how far

- **100 % is a whole pattern step** (47 of its 48 microsteps), as Micro-move counts, so 10 % is the Humanize mod's
  default of 10. At 120 BPM, 10 % is up to 13 ms either way, 20 % up to 26 ms.
- **Reach:** `(percent * 47 + 99) / 100` microsteps, so 1 % is one microstep. The move is any whole number of microsteps
  from -reach to +reach, 0 included, each as likely.
- **The dice:** a hash of the seed, the row and the beat's step in the range. No running generator, so editing one hit
  doesn't move the others, and turning the percentage up moves each hit further the same way.
- **Early** is the step before with a high `m`; **late** is the hit's own step with a low one. The `m` column is used, no
  FX slot. Velocity isn't touched.

**A hit stays on time when:**

- it's early and on the range's first step, or it would leave the range;
- the step it would go to already has a hit on its track;
- that step is one the beat plays on. Only at Triplet and Half trip can a late hit pass into the next step, and there it
  would take the next hit's place;
- one of its FX works from the start of the step, not with the note: Micro-move, Off, Roll, CC A-F, Tempo, Swing, Break pattern, Micro-tune, and on a synth Panning, Delay Send and
  Reverb Send. Written a step early, a Break pattern would end the pattern a step early. Chance, Volume, Slice, Gate
  Length and the rest go with the hit (Gate Length since `modular-1.6`; before it CE lost it on a delayed note);
- its MIDI instrument's Offset, added to `m`, would pass the end of the step: CE could then lose the track's next note.

**So a row with a hit on every step is only on time or late**, except where the hit before went early and left its step
free. Over 1.0's 34 ready-made beats at 20 %, on Own tracks, 39 % of the hits come out early, 14 % on time and 47 % late.
That's the rule from the first outline.

#### With the rest of TR T0T

- **Own tracks and Track numbers:** the tracks don't change. No hit is lost that isn't today.
- **Fewest:** a moved hit takes the first track free on the step it goes to, so a fill can need more tracks: over the
  59 ready-made beats and 32 seeds each, 6 at most (23 of 1,888 fills), instead of 5. With no such track, it stays on time.
  New rule: **it also keeps its own step on that track from the hits beside it.** Otherwise a kick moved a few
  milliseconds early leaves its step empty, the hat of the same step goes there, and cuts the kick at once. The model
  counted 277 such cuts over 1.0's ready-made beats without the rule, and none with it.
- **Speed:** the percentage is of a pattern step at every Speed, so the looseness in milliseconds stays the same. At Half and
  Quarter the step before is always free, so every hit but the first can go early.
- **Repeats of a short row:** each repeat gets its own moves, as does each time the beat goes round in a longer pattern.
  They're gray on the grid as today; the grid shows the beat, not the moves.
- **Solo and Mute:** a silent row's note-offs go where its hits would. Muting a row moves nothing else.
- **Fill** writes what the preview played.
- **Kits and beats in the Library** don't hold it, as they don't hold Mute. Loading one leaves the percentages.

**Variable Track Length:** a track's own length cuts the range (7.1), so its first step stays on time, and no hit goes past
its end. A row's length in TR T0T has nothing to do with it.

**The Humanize mod** is separate, and TR T0T's works with it Off. TR T0T's moves hits both ways, only in time, and
again on each change. The mod changes `m` and `V` of selected notes once; an empty `m` only gets later. Run after Fill, it
changes the `m` values TR T0T wrote, within its Timing range: an early hit stays in the step before.

**Global Swing:** an early hit is counted from its own step, which swings as today. `m` is a share of the step it's in, so
on a swung step the milliseconds are a little more or less.

**Playing from a step in the middle:** an early hit of that step is in the step before, so it isn't heard the first time.

#### Seed

One byte. It is picked when a row first goes over 0 %, and kept while any row is over 0 %. All rows to 0 % and up again
gives other timings, with no control of its own (decision H2). The random number is CE's `utilMathRandom`, called in the
main loop.

#### Saved

- **A record of its own** in `mods.bin`, id 241 (0-20 are the switches and the mods, 240 the importers'), version 1: the 8
  percentages and the seed, 9 B, 13 with its header. TR T0T's record (9.2) stays version 1 and doesn't change. With every
  mod's largest record, 15,604 of the 16,384 B buffer.
- **Only while a row is over 0 %.** With every row at 0 % the record is taken out, so the file is byte for byte today's.
- **Older projects** have no such record: every row at 0 %, and they play as before.
- **A project that uses Humanize, in an older MT+ firmware** (`trtot-1.0`, `modular-1.5`): TR T0T shows its kit and beat as
  usual, and plays and fills every hit on its step. `modsStore` skips a record it doesn't know and writes it back on a
  save, so the percentages are there again in the newer firmware. A pattern already filled keeps its moved notes, which
  are ordinary notes with Micro-move.
- **A damaged or newer Humanize record** reads as 0 % on every row. The kit and beat aren't touched.
- The first plan put these bytes inside TR T0T's record as a version 2. The older firmware refuses a version it doesn't know,
  and that record also holds the kit and beat, so both would have shown empty. Dropped after the user asked why
  (2026-12-26).
- **In memory** the 9 bytes go at the end of `Settings`, so the tests' offsets stay.

#### The shared module, and Arp Fill

Humanize needs no change in `modsFillPopup.cpp` or `.h` (section 18). It uses them as TR T0T does today: `describeColumn` gives
the third column its Humanize label, number and Shift hint, `showColumns` puts the red frame there, and an early hit is
written inside the range, so the module's one pattern copy already covers it for Cancel, saves and pattern loads. The
percentages, the seed, the moves and the pads are TR T0T's own, in `trtot.*` and `trtotCe.cpp`. Nothing changes for Arp Fill.
`test_fillpopup.py` and Arp Fill's tests run unchanged all the same.

#### A fix that goes in with it: a pad's light on the Library page

The user left it out of `modular-1.5`, to go in with Humanize (section 18, "One difference kept").

- **What happens:** on the Library page, hold a pad, press Save, let go while the name keyboard is up, press Cancel. The pad
  stays lit until another pad is pressed or TR T0T closes. Only the light.
- **Why:** while the keyboard is up, CE's `functPads` gives it every pad, so the release never reaches `trtot::pad`. `heldPad`
  keeps the pad, and `lightPads` lights it again when the page comes back.
- **The fix:** TR T0T fills in the module's `Popup::beforeDialog`, now `nullptr`, as Arp Fill does. Its `dropPads` sets
  `heldPad` to 255, and ends the pad's sound if it is still a held one (`hearHeld`): after `heldPad` is cleared, the release
  couldn't. About 10 lines in `trtotCe.cpp`, none in the module.
- **One small side effect:** a pad still down when the keyboard or a question closes is dark until it's pressed again, as
  in Arp Fill. Today it's lit.
- **Its test**, in `test_trtot_pads.py`, which has the pads' two layers: the steps above, for Kits and Beats, and with
  Save in place of Cancel; the same with Delete's question and the overwrite question; and a pad held from the Kit page,
  whose sound still ends. It has to fail on `modular-1.5` first.

#### Cost (measured on the build)

- **Display:** the fullest Steps page, a row soloed, the Fx list held and every row at 100 %, is 7,844 of 8,172 B (7,692
  before), under the plan's 7,950, so the percentages stay while a list is held. No new control, no `controlStyle` bit.
- **Memory:** 2,608 B of flash and 96 B of SDRAM. DTCM (4,984 B free, floor 4,096), ITCM, OCRAM and heap: 0.
- **CPU:** main loop only, a few multiplications a hit when the beat is rewritten. Nothing in the audio interrupt.

#### Build order, after the OK

1. `trtot_model.py` and `trtot_vectors.py`: the rules above, with percentages, seeds, FX and MIDI Offsets in the vectors.
2. `trtot.h`, `trtot.cpp`: `Settings`, `fill`, the All rule, the Humanize record (241). Host tests against the vectors.
3. `trtotCe.cpp`: the column, All, the pads, the percentages beside the names, the hints, the seed. `readInstruments` takes
   each MIDI instrument's Offset. The pad light's fix is a commit of its own, its test first.
4. The rigs (below), then `mem_budget.py` and `test_static_init.py`.
5. The user page: a Humanize section with its own pictures, the rule about FX, the difference from the Humanize mod, and the
   early hits in the step before (someone reading the pattern will wonder). Every Steps mockup that shows a percentage.
   `check_mockups.py`.
6. The release tier, then the device image and one short run.
7. Merge as `trtot-1.1`, by CLAUDE.md's checklist.

#### Tests

- **Host:** at 0 % the fill is today's, step for step, for every vector. No hit further than its reach. None before the range's
  first step or past its end. The same hits written as at 0 % on Own tracks, and none fewer on Fewest. No two hits of one step on
  one track. Early and late within a few percent of each other where nothing holds them. The same seed gives the same
  fill. All's rule, down and up. Saving: TR T0T's
  record the same bytes with and without percentages; no record 241 at 0 %; 241 there and back, a damaged one and a
  newer version, with the kit and beat untouched.
- **Emulator, `test_trtot.py`:** the pattern against the model at each Speed and Layout, on PERC, a sample, a Slice sample and
  MIDI with an Offset. Played: each note-on within a microstep of its place, and none missing. Each FX that holds
  its hit, and Chance, Volume and Slice moving. Fill the same as the preview. Undo. Percentages through Save, Save As, a
  template and a power-on. Track Length's short track. Global Swing.
- **`test_trtot_screen.py`:** the six Steps mockups against the drawn frames in the 16 themes, and the byte count at the fullest,
  with every row at 100 %.
- **`test_trtot_keys.py`, `test_trtot_pads.py`:** every key and pad while the column is Humanize, on a row and on All, stopped
  and playing. The pad light's fix, as above.
- **`test_trtot_listen.py`:** Solo and Mute with moved hits, and a Roll cut by Solo.
- **An older image:** `modular-1.5` opens a project saved with Humanize with its kit and beat, fills on the grid, and saves;
  opened again in the new image, the percentages are still there.

**On the unit**, a few minutes, one new project, "TT10 Humanize", made for it: PERC and samples, House 3. Is 10 % a
sensible amount, does Shift + Velocity feel right, does the percentage read well, does it play right while the
percentage is turned. The emulator can't show how it sounds or feels.

#### Checked

The emulator tests are in `test_trtot_humanize.py`, one file with parts, not spread over TR T0T's others as listed above;
`test_trtot_keys.py` has the two new places.

- **Fill:** the model's vectors in the host test (220, 70 of them at 0 %); on the full build, at every Speed and Layout, with a
  MIDI Offset, a selection and a track made short by Track Length, the pattern is the model's step for step.
- **Played:** at 0, 60 and 100 % and with Global Swing 66, each note within 1.5 microsteps of its place, none missing. Hits
  with Gate Length 40 are 18 microsteps long, early or late.
- **The page:** the drawings, the pads, All, Undo, 16 themes, and every key on the column, stopped and playing.
- **Saved:** as above, and `modular-1.6`'s image opens, plays, edits and saves such a project, with the percentages there again
  after. That run is by hand (`--older <axf>`): the release tier has no older image.
- **Shift + a fast turn of the jog** counts for more than its clicks. That's CE's own (`encoderBoost`, `modulesBase.cpp`).

**Not checked:** how it sounds and feels, and anything on the unit.

#### Decisions

- **H1. Humanize on All:** the highest row's, by Length's rule (taken). The other way: All sets every row to
  the same percentage, which is simpler but loses the rows' differences at the first turn.
- **H2. Other timings:** every row to 0 % and up again (taken). The other way: a control for it, which needs a place
  on the page.

#### Release tier and the unit's run (2026-12-27)

Release tier on the clean images of `38d3d7d`'s source: 109 jobs run, 11 from the cache, 0 failed, the keys walk playing
included. `modular` was still at `modular-1.6`.

The unit gets the recorder image the tier ran, as `TrackerPlus_hum_diag.ptf`, and one project, **"TT10 Humanize"**
(`make_trtot_test_projects.py`): the kit set on samples and PERC, House 3, every row at 0 %. Its steps: All to 20 %, KD to
0 %, CH to 100 % and back, Fill while playing, Save, another project and back, and a pad let go over the Library's
keyboard. They were walked first in the emulator, on that image and project: 0 failures, 43 of 72 hits moved, KD on its
steps. All comes before a single row: after CH alone has been set, All to 0 % and up again brings back CH only, as each
row keeps its own percentage while TR T0T is open. The user page says so now.

Only the unit can show how it sounds and feels, the card's own save, the CPU with the preview playing, and the pads' real
lights.

**The run (2026-12-27, recorder image):** every step passed. From `/mfx_log.txt`: 14 plays, 12 of them TT10, the longest
105 s; slowest audio block 34 %, none over time; longest main-loop gap 21 ms; max stack 8,345; free heap 58,220 at the
lowest (PERC on all three parts); no unforced FIFO error. The mods On were Project Templates and TR T0T. Not run on the
unit: Humanize with another mod on, on a MIDI instrument or a sliced sample, on Fewest, or at a Speed other than Normal;
and the build without the recorder.

## 5. Settings

Saved per project (9.3): Beat, Speed, Layout, the page last used, the kit (8 rows), and the beat (8 rows of
up to 128 steps). No Project Settings or Config items beyond the mod's switch.

## 6. The ready-made beats

59 beats: 32 of the 34 gathered on 2026-12-18 from published pages (the user asked for as many as the sources give, in all four
groups), and on 2026-12-28 LANDR's 15, Studio Brootle's 7 techno ones and Drum Helper's 5 rock ones (the user's request; 6.1). Each is checked against the page
named. The data is `tools/docs/trtot_beats.py`; the firmware's flash tables, the user page's grids and the model come
from it. Every beat is Speed Normal: the half-time feel of trap, drill and DnB half is already in the grid.

How the steps were read: from a page's text (step numbers, "the nth 8th note") or its step grid, read cell
by cell. X is a main hit (100), x a normal one (70), g a ghost (40). Where a page gives one velocity for
everything, kick, snare and clap are X and hats x: our choice. Swing under a quarter of a step isn't kept.

| Beat | Group | Steps | Rows | FX | Number | From |
|---|---|---|---|---|---|---|
| House 1 | 1 | 16 | KD CP OH | - | 1 | MusicRadar, 6 four-to-the-floor grooves (step 1); Ableton Learning Music, Rock and house |
| House 2 | 1 | 16 | KD CP CH OH SN | - | 2 | Native Instruments, 7 drum patterns every producer should know (House) |
| House 3 | 1 | 32 | KD CP OH CH | - | 3 | MusicRadar, Beat Building: classic house |
| 90s house | 1 | 16 | KD CP OH RD LT MT HT | - | 36 | LANDR, 17 drum patterns, video 1 |
| Jackin | 1 | 32 | KD SN CP OH SH | - | 4 | Attack Magazine, Beat Dissected, Jackin' House (the kick's ghost hits left out) |
| Deep hse | 1 | 64 | KD SN CH RD | - | 39 | LANDR, 17 drum patterns, video 4 (its groove swing left out) |
| Disco | 1 | 32 | KD SN CH OH SH | - | 9 | Attack Magazine, Beat Dissected, Loose Disco; Wikipedia, Disco |
| Tech hse | 1 | 16 | KD CP SN CH RD | - | 6 | Attack Magazine, Beat Dissected, Chugging Tech House |
| Tech hse2 | 1 | 16 | KD SN CH RD | late | 37 | LANDR, 17 drum patterns, video 2 (its groove swing left out) |
| Minimal | 1 | 32 | KD CP SN CH SH | - | 5 | Attack Magazine, Beat Dissected, Minimal House (Perc 3-5 as SH; Perc 1-2 left out) |
| Minimal 2 | 1 | 16 | KD CH RD HT MT | - | 38 | LANDR, 17 drum patterns, video 3 |
| Detroit | 1 | 16 | KD SN RS CH OH | - | 7 | Attack Magazine, Beat Dissected, Motor City Detroit Techno |
| Thumping | 1 | 32 | KD SN CH RD LT SH | - | 8 | Attack Magazine, Beat Dissected, Thumping Techno |
| Techno 1 | 1 | 32 | KD CP OH | Gate Length | 51 | Studio Brootle, techno drum patterns, pattern 1 (its hat lengths as Gate Length; the kick's rumble left out) |
| Techno 2 | 1 | 16 | KD SN CP RS CH OH RD MT | - | 52 | Studio Brootle, techno drum patterns, pattern 2 (the kick's and tom's rumbles left out) |
| Techno 3 | 1 | 16 | KD SN CP RS CH RD LT MT | - | 53 | Studio Brootle, techno drum patterns, pattern 4 (the rumbles and the crash on step 13 left out) |
| Techno 4 | 1 | 16 | KD SN CP OH LT MT | - | 54 | Studio Brootle, techno drum patterns, pattern 6 |
| Techno 5 | 1 | 16 | KD SN CP CH OH RD MT | - | 55 | Studio Brootle, techno drum patterns, pattern 7 (its swing and the kick's rumble left out) |
| Techno 6 | 1 | 16 | KD SN CP SH | - | 56 | Studio Brootle, techno drum patterns, pattern 8 (the kick's rumble left out) |
| Dub tech | 1 | 32 | KD CP OH LT | late, Gate Length | 57 | Studio Brootle, dub techno drum pattern (its hat lengths as Gate Length; the 808 sub as LT) |
| Rumble | 1 | 16 | KD OH | late | 40 | LANDR, 17 drum patterns, video 5 |
| Glitchy | 1 | 64 | KD SN CP OH LT | late | 41 | LANDR, 17 drum patterns, video 6 |
| Trance | 1 | 16 | KD SN CH OH RD MT | - | 42 | LANDR, 17 drum patterns, video 14 (its groove swing left out) |
| Eurodance | 1 | 16 | KD CP RS CH OH | - | 43 | LANDR, 17 drum patterns, video 15 |
| Synthwave | 1 | 32 | KD SN CH LT RS | - | 50 | LANDR, 17 drum patterns, video 16 |
| Boom bap | 2 | 16 | KD SN CH | - | 10 | Native Instruments, What is boom bap? |
| Boom bap2 | 2 | 64 | KD SN CH OH | - | 47 | LANDR, 17 drum patterns, video 10 (played by hand: put on the grid) |
| Hip hop | 2 | 32 | KD SN CH | - | 11 | Native Instruments, 7 drum patterns every producer should know (Hip-hop) |
| W. Coast | 2 | 32 | KD CP OH CH SH | - | 12 | Attack Magazine, Beat Dissected, West Coast Hip-Hop (triangles, vibraslap left out) |
| Drunk | 2 | 64 | KD SN CH OH | late | 46 | LANDR, 17 drum patterns, video 9 (played by hand: the hits put on the grid, the early snares kept) |
| Funk hats | 2 | 64 | KD SN CH | - | 48 | LANDR, 17 drum patterns, video 11 (played by hand: put on the grid) |
| Trap 1 | 2 | 32 | KD CP CH | Roll | 13 | Native Instruments, How to make a trap beat |
| Trap 2 | 2 | 32 | KD CP SN CH | Roll | 14 | Native Instruments, 7 drum patterns every producer should know (Trap) |
| Trap 3 | 2 | 128 | KD SN CH | Roll | 44 | LANDR, 17 drum patterns, video 7 |
| Trap 4 | 2 | 64 | KD SN OH CH | late | 45 | LANDR, 17 drum patterns, video 8 |
| UK drill | 2 | 32 | KD SN CH SH OH | Roll | 15 | Attack Magazine, Beat Dissected, UK Drill, bars 1-2 (velocities and the crash left out) |
| Miami | 2 | 32 | KD SN CP CH OH SH | - | 16 | Attack Magazine, Beat Dissected, Miami Bass |
| Electro | 3 | 32 | KD SN CH RS | Roll | 25 | MusicRadar, Beat Building: old school electro |
| UK broken | 3 | 32 | KD RS SN | - | 26 | MusicRadar, Beat Building: broken UK techno (the last snare's step is ours) |
| UKG | 3 | 32 | KD RS CH SH CY | - | 22 | Attack Magazine, Beat Dissected, UK Garage (loose rims put on the nearest step) |
| 2-step | 3 | 16 | KD RS OH | - | 23 | Attack Magazine, Beat Dissected, Create Syncopated 2-Step Grooves Like A Pirate; Wikipedia, 2-step garage |
| 2-step 2 | 3 | 32 | KD SN CH SH | - | 24 | Attack Magazine, Beat Dissected, Rolling 2-Step Garage (tambourine 16ths, 808 layer left out) |
| Dubstep | 3 | 128 | KD SN CH CY | late | 49 | LANDR, 17 drum patterns, video 17 |
| DnB half | 3 | 16 | KD SN | - | 21 | MusicRadar, 6 jungle and DnB grooves (step 4) |
| DnB | 3 | 16 | KD SN CH | - | 18 | Native Instruments, 7 drum patterns every producer should know (Drum 'n' Bass); MusicRadar, 6 jungle and DnB grooves (step 2) |
| Raw DnB | 3 | 16 | KD SN CH RD | - | 19 | Attack Magazine, Beat Dissected, Raw Drum & Bass |
| Neuro | 3 | 16 | KD SN | - | 20 | MusicRadar, 6 jungle and DnB grooves (step 5; no hats given) |
| Amen | 3 | 64 | KD SN RD CY | - | 17 | Elephant Drums, The famous Amen Break drum groove; Ethan Hein, Building the Amen break; velocities: MusicRadar, Amen-style break |
| Rock 1 | 4 | 16 | KD SN CH | - | 27 | Ableton Learning Music, Rock and house; Wikipedia, Backbeat |
| Rock 2 | 4 | 16 | KD SN CH | - | 58 | Drum Helper, 20 rock drum beats and patterns, beat 7 |
| Rock 3 | 4 | 16 | KD SN CH | - | 59 | Drum Helper, 20 rock drum beats and patterns, beat 8 |
| Rock 4 | 4 | 16 | KD SN CH | - | 60 | Drum Helper, 20 rock drum beats and patterns, beat 11 |
| Rock 5 | 4 | 16 | KD SN CH | - | 61 | Drum Helper, 20 rock drum beats and patterns, beat 13 |
| Rock 6 | 4 | 16 | KD SN CH | - | 62 | Drum Helper, 20 rock drum beats and patterns, beat 15 |
| Funk | 4 | 16 | KD SN CH OH | - | 29 | Native Instruments, 7 drum patterns every producer should know (Funk) |
| Reggaeton | 4 | 16 | KD SN CP CH SH | - | 32 | MusicRadar, Beat Building: reggaeton; Native Instruments, reggaeton |
| Bossa | 4 | 32 | KD RS CH | - | 31 | Brit + Co, bossa nova groove on the drum set; MusicRadar, bossa nova beats; Wikipedia, Clave (rhythm) |
| Son 3-2 | 4 | 16 | RS | - | 33 | Wikipedia, Clave (rhythm) |
| Rumba | 4 | 16 | RS | - | 34 | Wikipedia, Clave (rhythm) |

Groups: 1 house / techno, 2 hip hop / trap, 3 electro / garage / DnB, 4 rock / funk / Latin. The list has like beside like (the user, 2026-12-28):
the added beats sit with their own kind, not after the ones that were there first.

Pages ([Attack Magazine's Beat Dissected](https://www.attackmagazine.com/technique/beat-dissected/) pages are
each under that address):
[MusicRadar, four-to-the-floor](https://www.musicradar.com/how-to/how-to-program-6-different-four-to-the-floor-grooves),
[MusicRadar, classic house](https://www.musicradar.com/news/beat-building-how-to-make-classic-house),
[MusicRadar, jungle and DnB](https://www.musicradar.com/how-to/how-to-program-6-different-jungle-and-drum-n-bass-grooves),
[MusicRadar, Amen-style break](https://www.musicradar.com/tuition/tech/how-to-program-an-amen-style-break-637374),
[MusicRadar, electro](https://www.musicradar.com/news/beat-building-how-to-make-an-electro-beat),
[MusicRadar, broken UK techno](https://www.musicradar.com/news/beat-building-how-to-make-broken-UK-techno),
[MusicRadar, reggaeton](https://www.musicradar.com/news/beat-building-how-to-produce-a-reggaeton-beat),
[MusicRadar, bossa nova](https://www.musicradar.com/how-to/how-to-program-and-transfer-authentic-bossa-nova-beats),
[Native Instruments, 7 drum patterns](https://www.native-instruments.com/blogs/blog/drum-patterns),
[NI, boom bap](https://www.native-instruments.com/blogs/blog/what-is-boom-bap),
[NI, trap](https://www.native-instruments.com/blogs/blog/how-to-make-a-trap-beat),
[NI, reggaeton](https://www.native-instruments.com/blogs/blog/reggaeton),
[Ableton Learning Music, Rock and house](https://learningmusic.ableton.com/make-beats/rock-and-house.html),
[Elephant Drums, Amen break](https://www.elephantdrums.co.uk/blog/guides-and-resources/amen-break-drum-groove/),
[Ethan Hein, Building the Amen break](https://ethanhein.substack.com/p/building-the-amen-break),
[Brit + Co, bossa nova](https://guides.brit.co/guides/play-a-bossa-nova-groove-on-the-drum-set),
Wikipedia: [Clave (rhythm)](https://en.wikipedia.org/wiki/Clave_(rhythm)), [Backbeat](https://en.wikipedia.org/wiki/Backbeat),
[Disco](https://en.wikipedia.org/wiki/Disco),
[2-step garage](https://en.wikipedia.org/wiki/2-step_garage),
[LANDR, 17 drum patterns](https://blog.landr.com/drum-programming/),
[Studio Brootle, techno drum patterns](https://www.studiobrootle.com/techno-drum-patterns-and-drum-programming-tips/),
[Studio Brootle, dub techno](https://www.studiobrootle.com/dub-techno-drum-pattern/),
[Drum Helper, rock drum beats](https://drumhelper.com/learning-drums/rock-drum-beats-and-patterns/).

Left out: genres for which no page read gave hit positions: big room, samba, cumbia, Afrobeats, a plain pop beat, US drill,
grime, jungle and Jersey club. Pages that showed patterns only in MIDI downloads (Splice, Reason, eMastered) gave
nothing, and NI's page of named songs' beats was not used. None of the new ones has been heard yet (section 17).

Stored in flash as a row's name and a character a step: 8 KB of text for all of them. The FX are a table of their own,
5 bytes each, 73 of them. A beat's rows are matched to the kit by Name: a beat's OH goes to the kit's row named OH. A beat
row with no kit row of that name isn't loaded, and the page says so ("No CY row in the kit"). The default kit is the 8
names the beats use most (KD 57 beats, SN 44, CH 43, OH 24, CP 21, RD 12, RS 12, SH 11): 45 of the 59 load whole into it. The
others have LT, MT, HT or CY, a Name change on the Kit page.

### 6.1 Beats with FX, 27 more, two gone (1.2, 2026-12-28)

The user asked whether the beats use FX, trap's hat rolls for example. They didn't: what a 16th grid can't hold had been dropped. Now a
beat can carry step FX, and the beats have what their sources show:

- **Where:** in Fx 2, as a row on a sample in Slice mode has its slice in Fx 1. The table is by beat, lane and step (`FX` in
  `trtot_beats.py`, `kBeatFx` in the firmware), and `loadBeat` puts it in the kit's rows of that name.
- **Three FX:** Roll (a source's 32nds and triplets in one step), Micro-move (a hit that starts later in its step) and Gate Length
  (Studio Brootle's hats, whose lengths are the pattern's point).
- **A Roll needs an end.** CE's goes on until the track's next note. So every Roll in the table has a hit on the next step
  (`check()` asserts it); where the source had the last 32nd of a run on the next step's place, that hit was added.
- **On Fewest** the next hit of a row went to the first free track, so a Roll on another one never ended. **New rule:** the row's hit
  after a Roll goes on the Roll's track when it's free on that step, which it is unless a row before it in the kit has a hit there. It applies to the user's own Rolls
  too. The model and the firmware both have it, and the vectors have Rolls.
- **At other speeds** the FX count pattern steps, as everywhere in CE, so these beats are best at Normal. The user page says so.
- **Corrected:** UK drill's open hat was on the wrong steps (now 3, 6 and 19) and its hats lacked the quiet hits on 14 and 16 and the
  rising Roll on 16. Trap 1, Trap 2 and Electro got the Rolls their pages show.
- **"Techno" is "Thumping" now:** it's Attack Magazine's thumping techno and only that (the user). The seven others are Studio Brootle's
  patterns 1, 2, 4, 6, 7 and 8, the ones the user named, as Techno 1 to 6, and the dub techno one. Their kick rumbles and Techno 3's crash are left out: a
  rumble is a sound, and a kit has 8 rows.
- **LANDR's:** read from the page's videos frame by frame. The Amen was here already, and one entry has no pattern.
- **Beat numbers are fixed.** A project keeps the beat's number, which was its place in the list, so putting beats in between would have renamed old projects'
  beats. Each beat has its own number for good (`IDS`): 1 to 34 as in 1.0, 35 a saved beat, 36 on the new ones. Older firmware shows a number it doesn't know as Custom.
- **Duplicates.** Every pair was compared on hits, loudness and FX, also started later, at half speed, and with similar sounds counted as one. No two are
  the same as they are. Half-time was Rock 1 at Speed Half, hit for hit, and Rock 2 was Rock 1 with one more kick, so the user had both
  removed. Their numbers, 30 and 28, stay unused: a project on one shows Custom and keeps its steps.
- **Rock 2 to 6** are Drum Helper's beats 7, 8, 11, 13 and 15 (the user's pick), read from the sheet music and checked with the page's text. None was
  covered by another beat: the nearest are Hip hop to Rock 3 (three hits in 32 steps) and, among themselves, Rock 4, which is Rock 2 with one more snare.
  The sheets give no loudness, so it's from the page's recordings (2026-12-28, after the user asked): each drum measured on its own
  band, 90 ms from each hit, over every bar. In all five, the kicks are within about 1 dB of each other and so are the snares,
  no ghost hits, so they stay X; the user is fine with that. In beats 7, 8, 11 and 13 the hats between the beats are 6 to 10 dB louder than
  the ones on them, so Rock 2 to 5 have CH `g-x-`; in beat 15 (Rock 6) they're even, x.

Tests: `test_trtot.cpp` (`testBeats`, `testBeatFx`, 220 vectors), `test_trtot_beats.py` (every beat through the page; six with FX as
they play; the numbers through a save, a removed one's included). The device run's projects are "TT11 Beats" and "TT12 Old beat".

#### Release tier and the unit's run (2026-12-28)

Release tier on the clean images of `eb56522`'s source: 120 jobs run, 5 from the cache, 0 failed. `modular` was still at `c874581`.

The unit gets the recorder image the tier ran, as `TrackerPlus_beats_diag.ptf`. The System folder is the one `trtot-1.1` uses. The steps, walked
in the emulator press for press on that image and those projects:

- **"TT11 Beats"**: CH's Rolls on 29 and 31 on the Steps page; Trap 1 playing, on Own tracks and Fewest; UK drill, Drunk, Techno 1, Dub tech
  and Rock 2 to 6 by ear; Fill while playing; Save.
- **"TT12 Old beat"**: a project on Half-time's number shows Custom, with its steps. Then TT11 again: Rock 6.

After the save, TR T0T opens on the Beat page, not on Steps as in a project that was never filled.

Not checked before the unit: how any new beat sounds, by ear; the card's own save; the CPU with these beats playing. Not in the run either: the
new beats on MIDI or slices, at a Speed other than Normal, and the build without the recorder.

**The run (2026-12-28, recorder image of `eb56522`):** every step passed. From `/mfx_log.txt`: 19 plays, the longest 85 s; slowest audio
block 42 %, none over time; longest main-loop gap 8 ms; max stack 8,073; free heap 58,136 at the lowest; no unforced FIFO error. The
user found the list's order strange (Trap 1 and 2 far from Trap 3 and 4) and asked about Rock 2 to 6's loudness: the list now has like beside like,
and those hats have the recordings' loudness. Only the beat table changed.

**After it (2026-12-28):** clean images of `546d25e`'s source. Host tests, `mem_budget.py`, `test_static_init.py`, `check_mockups.py` (160 images),
`test_trtot_beats.py` and the walk of the unit's steps: 0 failures. Release tier: 114 jobs run, 11 from the cache, 0 failed. Against `trtot-1.1`: flash
6,264 B more, SDRAM 96 B more; DTCM, ITCM, OCRAM and heap the same. The new order and the four hats haven't been on the unit.

## 7. How the settings become steps

A Python model, `tools/docs/trtot_model.py`, is this section; host tests compare with vectors it writes,
as Arp Fill's do.

### 7.1 Time

- The region: steps r0..r1 of the pattern (the selection's rows, or the whole pattern), cut per track at its
  own length (Track Length).
- Speed gives the gap between sequencer steps, in pattern steps: Normal 1, Half 2, Quarter 4, Triplet 4/3,
  Half trip 8/3. Sequencer step k starts at t_k = k × gap from the region's first step, for every t_k inside
  the region.
- A row plays its step k mod its length: a row of 12 in a 32-step beat plays 1-12, 1-12, 1-8 (the ghost
  steps), and keeps going round over the region, however long.
- Triplet and Half trip: the step is floor(t_k) and the fraction goes into `m` (Micro-move), by Arp Fill's
  `micromoveFor` (Exact placement), so a hit is within one microstep of its time. Normal, Half and Quarter
  write no `m`.
- No speed faster than Normal: a track plays one note a step, and a step is the finest grid.

### 7.2 Tracks

Track numbers count from the cursor's track (or the selection's first), "T0".

- **Own tracks:** each row in kit order with Track Auto takes the next track from T0 that no row has by number.
  A row with no hits in the beat takes no track (`trtot-after-own.svg`: House-style rows KD SN CH OH on tracks
  1-4 while CP and RS are empty); its Plays on says "No hits".
  A row on a sample instrument takes only tracks 1-8; if none is left, it is not filled (4.5).
- **Fewest:** the Auto rows share. For each sequencer step, the rows with a hit there, in kit order, each take
  the first track from T0 that has no hit at that step yet (samples only 1-8). So a beat with no two hits on
  one step needs one track; a kick and snare together need two (`trtot-after-fewest.svg`). A hit with no track
  left (all 16 taken at that step) isn't written; the Kit page counts them ("2 hits left out"). The row's hit after one with a
  Roll goes on the Roll's track if that's free on the step, to end it (6.1).
- A row with a Track number always goes to that track. In Fewest, the Auto rows don't use it.
- Off rows, rows with Instrument --, and muted hits are never written.
- A row whose normal or accent sound is a sample is placed as a sample row (tracks 1-8 only), as both play on
  its track.
- On a shared track the hits take turns on one voice: a hat right after the kick cuts the kick's tail on a
  sample. The user page says so; Own tracks avoids it.

### 7.3 What a hit writes, and what is cleared

- Every step of the region on each track TR T0T writes is first cleared whole: note, instrument, `m`, `V`,
  both FX (the user's answer 3). Tracks it doesn't write aren't touched.
- A hit: the row's note (4.5), its instrument, `V` from the velocity (100 writes no `V`, so the instrument's own
  level plays: D6, the user's OK), `m` for Triplet speeds, and the step's FX 1 and FX 2 as set. Synths
  get `V` = the velocity. MIDI gets its share of the instrument's own velocity, V = own x velocity / 127, rounded, never under 1
  but for an own velocity of 0: until 1.3 it got the velocity, so with an own velocity of 64 a 70 played 88 and a 100
  played 64. A sample's `V` is in the steps of its Volume (`strInstrument::volume`, 0-100, 50 =
  0 dB, 0.48 dB a step; an empty `V` plays at it, a written one replaces it), so it is the sample's Volume
  less (100 - velocity) / 2, never under 1 (-24 dB): half the velocity at 0 dB, and always under the level a
  100 plays at (`stepVolume`). Found on the unit 2026-12-21: with `V` = the velocity, a sample's 70 (+9.6 dB)
  played louder than its 100 (0 dB). The Volume is read at open, with the instrument's kind. An empty slot
  counts as 50 (2026-12-22): CE keeps 0 there, and a sample loaded into it after the fill would be silent.
- An accent: the row's accent sound (its instrument and note, and its Slice FX on a Slice instrument) with the
  hit's velocity, as a hit. A row with no accent sound (--) writes its normal sound: on MIDI and synths
  with `V 100`, on a sample with its Volume plus the project's Sample accent (4.12, `accentVolume`).
- No OFF steps: drums play out. A step's own FX can still cut one (Gate Length `q`, CE's Off FX).
- A step's Micro-move FX overrides TR T0T's `m`; its Volume FX overrides `V`. As in CE.

### 7.4 Slice rows

On a sample in Slice mode the slice is the Slice FX, `S` = slice - 1, in FX 1. That row's steps then have
FX 2 only; FX 1 shows the slice and can't be changed on the Steps page. Beat Slice rows need no FX: the note
picks the slice.

### 7.5 Write order

Each step: instrument, `m`, `V`, FX, then the note, as Arp Fill (`ARPFILL_PLAN.md` 7), so the interrupt
plays the old step or the new, never a new note with an old instrument.

## 8. Threads and timing

Everything runs in the main loop, as Arp Fill: the screen's callbacks and `mods::update`. Nothing new runs
in the audio interrupt; no hook in `Sequencer::tick`, `play_microStep` or `engine.update`. A rewrite is at
most 16 tracks × 128 steps, once per main-loop pass. No `double`, no heap. Card access only for the
Library, through `mods::FileIo` and the card guard.

`fillState`: TR T0T is 3. Beside every guard Arp Fill added for 2 (`ARPFILL_PLAN.md` 8.2.1), TR T0T adds the
same test for 3. The pattern-load hooks are one call for both since section 18 (`mods::fillBeforePatternLoad`). `opened` must agree with `fillState == 3`. The
Note key, which Arp Fill ignores, is TR T0T's on the Steps and Kit pages (4.4, 4.5); a held Note must not reach
CE's popup (the diag13 fault, `PAST_FAILURES.md`).

## 9. What is kept, and where

### 9.1 RAM

| What | Where | Size |
|---|---|---|
| The pattern copy | SDRAM, one for both Fills (section 18) | 16,432 B |
| Settings, kit and beat | SDRAM (`MT_SDRAM`, raw bytes, defaults set in `init()`) | 5,540 B |
| The library's names (64 kits, 64 beats) | SDRAM | 4,736 B |
| List rows (Sound's 128 notes, names, beats) | SDRAM | about 3 KB |
| Open state (page, cursor, region, tracks) | DTCM | about 64 B |
| Config menu item | DTCM | about 28 B |
| Ready-made beats, names, GM names | flash | about 5 KB |

Nothing in DTCM but the open state: it has 5,264 B left above a 4,096 B floor (Arp Fill 1.1's figure), and
the settings would push `.data` past the 2 KB step (`CE_FIRMWARE_MAP.md`). No ITCM, OCRAM or heap.

### 9.2 `mods.bin`

`Mod::trtot = 19`, record 20, version 1. Little-endian:

| Bytes | What |
|---|---|
| 1 | Beat: 0 Custom, 35 saved, else the ready-made beat's own number (6.1) |
| 1 | Speed |
| 1 | Bit 0: Layout. Bits 1-7: Sample accent (4.12), 0 the default (60), else 1 + its value less 50. A record from before it has 0 there, so it reads as 60, and no record grew |
| 1 | Last page |
| 33 | The saved beat's name, when Beat is 35 |
| 33 | The saved kit's name (shown on the Library page) |
| 8 × 7 | Rows: name, instrument (0 none, else CE's + 1), sound, track (0 Off, 1 Auto, 2-17), length - 1, accent instrument (0 none), accent sound |
| 8 × 1 | Each row's last velocity |
| sum of lengths | The steps, row by row, each to its length: 0 none, 1-100 a hit, bit 7 muted |
| a bit per step | Accents, row by row, each row's bits rounded up to whole bytes |
| a bit per step | Which steps have an FX, row by row, rounded up as the accents |
| 4 each | For each step with its bit set, in order: FX 1 type and value, FX 2 type and value |

At its largest (8 rows of 128, both FX on every step): 4 + 66 + 56 + 8 + 1,024 + 128 + 128 + 4,096 =
5,510 B. A new project's empty beat (8 rows of 16) is 294 B, and a beat with a few FX only a little more:
4 B for each step with an FX. Accents cost 2 B a row and a bit a step.

**No cap on FX.** Every step of every row can have both FX (the user, 2026-12-18, D3). So the Steps page has
no limit to hit or explain.

A row is never longer than 128 steps, CE's longest pattern (the user, 2026-12-18), and Fill never writes past
the region's end: a row longer than the region is cut there.

**The buffer.** Every mod's largest record must fit the 10,496-byte project buffer together. Today's sum is
10,077 B (with Arp Fill 1.2's 307), so 5,514 more (with the record's header) doesn't fit. `kProjectBufferSize`
goes to 16,384 B (the user, 2026-12-18): 15,591 at most, 793 to spare. Cost: SDRAM +11,776 B (the buffer and
`copyBuffer`, which Save as Template uses), out of the mods' 1 MiB, so sample memory doesn't change. The file on
the card is only as long as its records. A side effect (decision D2): an MT+ firmware from before TR T0T reads at most 10,496 B, and
a `mods.bin` longer than that fails its check, so that firmware would open such a project with every mod's
settings at their defaults. That happens only when the records together pass 10,496 B: a song with colors
on almost every block (Color Song, up to 5,124 B), track lengths set on many patterns (Track Length, up to
4,335 B) and a big TR T0T grid, all in one project. Firmware from TR T0T on reads them all. The user's OK:
2026-12-18, after the plain-words explanation.

**FX steps** have no cap (above). A full grid's record is 5.5 KB; reading or saving it is a few milliseconds
more, in the main loop at project open and save only.

### 9.3 The library

As Arp Fill's (`ARPFILL_PLAN.md` 8.4), with its fixes: `.tmp` then rename, `.bak` for a replace, the name
asked of the card (capitals), Save waits for the card guard, nothing in USB storage mode.

- `Mods/TR T0T/Kits/<name>.ttk`: magic `TTK1`, version, spare, the 8 rows with their accent sounds (7 bytes
  each): 62 B.
- `Mods/TR T0T/Beats/<name>.ttb`: magic `TTB1`, version, spare, Speed, the rows' names, lengths and last
  velocities, the steps, the accents, the FX bits, the FX: at most 5,407 B.

## 10. Display and memory budget

### 10.1 Display

One control of the mod's, `cTrTotView`, created with the Pattern screen's controls (and again after the
screen is left and re-entered: Arp Fill's diag2 fault). Fill's lists and labels are reused. Upper bounds,
to be counted on `screen_rig.py` at build as Arp Fill's were:

| Page | The control draws | Bound | With labels, title, lists |
|---|---|---|---|
| Steps | strip, 16 numbers, 4 names × 3 lines, 64 cells, 64 bars, FX letters (one text a cell) | about 4.3 KB | about 5.9 KB; with the Fx list held about 7.2 KB of 8,172 |
| Kit | 9 lines × 7 texts, the lit row, the warning | about 3.9 KB | about 5.3 KB; with a list held about 6.6 KB |
| Beat | 8 preview rows × 16 cells, names, the header | about 2.6 KB | with three of Fill's lists about 5.6 KB |
| Library | nothing but the dots | 0.1 KB | as Arp Fill's Library, about 2 KB |

An accent's cap shares its bar's color command, so a page of 64 accents adds about 0.5 KB (64 rectangles of
two words); if the held-list bound gets too close in the rig, an accent bar is drawn yellow whole instead (no
extra rectangle). FX values are not drawn in the cells: a value a cell would cost up to 4.6 KB on a full page. If the Steps page
with a held list goes past 8,172 in the rig, the step numbers go first, then the FX letters. The arena: the
control's list is at most about 4.5 KB of the 56 KB; Arp Fill's control draws nothing while closed. No
coprocessor commands without an MCU expansion; no `controlStyle` bits.

**Measured** on `screen_rig.py` (`test_trtot_screen.py`, 2026-12-18), whole frames with CE's labels and title,
at the fullest (8 rows of 128 steps, every step a hit with an accent and two FX): Steps 6,640 B, with the Fx list
held 7,484 B (688 under the limit); Beat 5,552 B; Kit 4,740 B, with a list held 4,740 B; Library 1,600 B. No
control left out. Two changes got there: a cell's FX letters are one text ("d x"), not one each (-930 B on the
full page), and an accent's bar is drawn yellow whole instead of a cap on a white bar (-390 B with a list held).

**Measured again** on the MT build of 2026-12-22 (4.8, 4.10 to 4.12 in): Steps 6,788 B, with the Fx list held 7,584 B,
with a row soloed as well 7,612 B (560 under the limit); Beat 5,660 B. No control left out.

**And with 4.13** (the MT build of 2026-12-23): Steps 6,868 B, with the Fx list held 7,664 B, with a row soloed as well
7,692 B (480 under the limit), on All 6,820 B, on steps 113-128 6,992 B; Beat 6,496 B, on steps 17-32. No control left out.

### 10.2 Totals (planned)

Flash +35 to 45 KB (Arp Fill 1.1 was +37 KB; TR T0T copies its popup code, D1). SDRAM about +41 KB: the
pattern copy 16.4, settings 5.5, names 4.7, rows 3, the bigger project buffers 11.8; the shared module later
gives back 16.4. Of the 1 MiB, mods use about 68.5 KB today, about 110 KB with TR T0T. All of it is set when
the firmware is built, so it's the same with TR T0T on, off or never opened. DTCM about +100 B. ITCM, OCRAM, heap 0.
Card: 62 B a kit, up to 5.4 KB a beat. Measured with `tools/mem_budget.py` at build.

**Measured** (the MT build of 2026-12-18, TR T0T's own symbols by `nm`, and `mem_budget.py`):

- Flash 30.6 KB of its own, plus its hooks in CE's files.
- SDRAM 42.6 KB of its own, more than planned:
  - the pattern copy 16.4 KB
  - the settings 5.4 KB, with a scratch copy of 5.5 KB
  - the file buffer 5.4 KB
  - the Library's name lists 4.7 KB
  - the Sound list's texts 2.5 KB
  - the rest
  
  With the bigger project buffers (11.8 KB) that's 54.4 KB. SDRAM free in the image: 524,532 B, floor 262,144.
- DTCM 174 B (menu items and one-byte state); 5,096 B free, floor 4,096.
- ITCM, OCRAM and heap: 0.

With Arp Fill 1.2 merged in (2026-12-19): MT has flash 14,996,496 B free, SDRAM 516,468, DTCM 5,096, ITCM 31,968. The
recorder build has SDRAM 513,844 free, DTCM 4,944, ITCM 31,936.

With 4.8 and 4.10 to 4.12 (2026-12-22): MT has flash 14,988,428 B free, SDRAM 516,148, DTCM 5,000, ITCM 31,968. The
recorder build has flash 14,979,972, SDRAM 513,492, DTCM 4,864 (floor 4,096), ITCM 31,936.

With Arp Fill 1.3, the theme colors and 4.13 (2026-12-23): MT has flash 14,983,520 B free, SDRAM 516,116, DTCM 4,976,
ITCM 31,968. The recorder build: flash 14,975,052, SDRAM 513,460, DTCM 4,840 (floor 4,096), ITCM 31,936.

## 11. Off = CE

Off: no button (and no 4th page because of it); nothing runs. `MT_HAS_TRTOT` 0 and `MT_NO_MODS`: none of it
built. What it wrote are ordinary steps.

## 12. Other mods

| Mod | Contact | Handling |
|---|---|---|
| Arp Fill | Same popup, same guards, page 3's last slot | One module for what both do, one pattern copy (section 18); `fillState` 2 and 3 never both; the 4th page when both and the other three mod buttons are on |
| Variable Track Length | A track's own length | Fill stops at it (7.1); TR T0T's row lengths are its own |
| Humanize | `m`, `V` | Run after TR T0T to loosen it. TR T0T's own Humanize (4.9, planned) doesn't need it |
| Global Swing | Delays odd steps | The beat swings with the project |
| Legato | `G` | Written only if a step's FX is Glide |
| Slice Loop | Slice instruments | Unchanged; `S` picks the slice as typed by hand |
| Color Song, Copy to New, Templates | `mods.bin` | Carried whole; the bigger buffer is shared (9.2) |
| Song Loop, PNEM QoL, Visualizer, Synths, Synth FX, Master FX, Resample | Pattern switches, the 8-track view, pads, sound | As Arp Fill: the pattern-switch guard; the view drawn is whichever is set; nothing else |

The merge checklist (CLAUDE.md) ran again on 2026-12-23, on `modular` 3343ca8: the merge commit has it.

## 13. Tests

`PAST_FAILURES.md` read first; each Arp Fill failure there has a TR T0T test below.

1. **Host tests** (`core/mods/tests/test_trtot.cpp`) against `trtot_model.py`'s vectors: every Speed with `m`,
   row lengths 1-128 against regions of every length, Own and Fewest with every collision, Track numbers,
   samples kept off 9-16 (and rows whose accent is a sample), Off rows, muted hits, accents with and without
   an accent sound, the Slice FX for both sounds, the GM note shift for every Middle C, the record at every
   size and damaged, the library files, a grid with both FX on every step.
2. **Arp Fill unchanged** (D1): every Arp Fill test and the release tier pass with TR T0T built in, and Arp
   Fill's source files show no diff.
3. **Emulator** (`tools/emu/test_trtot.py`, full build, CE's `.psyn` on the fake card): open, Fill, Cancel,
   Undo, Redo; the pattern against the model on sample, PERC, MIDI, Beat Slice and Slice rows; played: notes
   on the right instrument and track, `m` on triplets within a microstep; the preview while playing with
   `--preempt`; pattern switches and saves while open (Arp Fill's (h), (s)); Track Length; `mods.bin` through
   Save, Save As, Templates and Copy to New; a 16 KB `mods.bin` (every mod's record at its largest); the Library on a card that ignores capitals.
4. **Screens** (`test_trtot_screen.py` on `screen_rig.py`): every page and state of section 4 drawn and
   compared with the mockups, after leaving and re-entering the Pattern screen; bytes at the fullest (8 rows of
   128, every step with two FX, a list held) under 8,172 with `displayList::overflows` still.
5. **Keys** (`test_trtot_keys.py`): all buttons and pads on every page, tapped, held, with Shift, stopped and
   playing, Note and Shift + Note on Steps; `opened` and `fillState` agree after each; Arp Fill opens after
   TR T0T closes and the reverse.
6. **Boot**: `test_static_init.py` (nothing in SDRAM before `main`), `test_power_on_sound.py` on the device
   projects, release tier.
7. **The 4th page**: with 5 and with 6 mod buttons on, More's cycle and labels; with TR T0T Off, page 3 as today.

What the emulator can't show: how PERC's notes sound (which hat is open), the grid's readability on the panel,
the feel of Note and Shift + Note, SD timing for a large beat save, and real interrupt timing.

### 13.1 Device steps (after the release tier; the recorder build)

One short run. Image `build/device/trtot/TrackerPlus_TRT0T_diag.ptf`, projects from `make_trtot_test_projects.py` in
`build/device/trtot/Projects`. TR T0T changes nothing in the card's System folder. The order is lightest first:

- **"TT3 Steps"** (PERC, 1 voice a part): pattern 0x02 plays PERC's notes one at a time, C5 to B5 then C4, A4 and C6,
  for D5. On pattern 0x01: House 1 on S1 while playing, Speed, Layout, Fill, Undo, Redo; the Steps page's Note,
  Shift + Note, Length, FX1; a kit saved and loaded while playing; a project save and a power-off.
- **"TT2 Samples"**: instrument 12's slices on every row, row 1 on sample 01, then the cursor on track 7 with its
  warning: only tracks 7 and 8 written.
- **"TT4 Buttons"**: the 4th page, and a short Arp Fill check, as it shares CE's hooks with TR T0T.

"TT1 PERC" is the rigs' only: TT3 covers it. Each step's presses were walked in the emulator on this image first,
which found two wrong ones: Row and Beat are already selected on a first visit, so their button would go one value on.

For what 4.8 adds, a second short run with two new projects ("TT2 Samples" and "TT3 Steps" on the card were changed by
the first run):

- **"TT5 Listen"** (PERC): the Row list and All, the sounds on the Kit page with the accent's, House 1 playing with
  Solo, Mute and a Roll cut by Solo, the accent past 100, Fill with a muted row.
- **"TT6 Slices"**: a sample and four slices on the Kit page, Play while one sounds; then (2026-12-21) a sample's
  `V`: House 1 on instrument 12 at 0.00 dB writes `V 35` for the open hat's 70 and none for the 100s, and at
  +12.00 dB a new Fill writes `V 60` (walked on the recorder image: TR T0T reopens on the Kit page after Cancel,
  with the frame on Beat when More brings the Beat page, and on the Beat page after Fill).

For 4.10 (2026-12-21), a third project, as the pads can only be seen on the unit:

- **"TT7 Pads"** (PERC, samples 1-8, instrument 12 Beat Slice with 12 slices, 13 a 4-slice sample in Slice mode):
  on the Kit page, Instrument's pads (pad 1 S1, pad 4 sample 01), Sound's on PERC (Kick C5's pad lit, D5's pad
  plays the snare while held), Shift + jog an octave, the Beat Slice's slices lit with the row's brighter, the
  Slice sample's, a MIDI row's F#3 and its list; the Steps page's Velocity pads and the hint and labels. Its first
  steps were walked in the emulator on the image (TT7's instruments read as Beat Slice 12 and Slice 4).

For 4.11 and 4.12 (2026-12-22), a fourth:

- **"TT8 Accents"** (samples 1-8 at 0.00 dB): row 1 on sample 01, a hit on step 1 and an accent on step 5;
  the title "Kit, Accent"; Length's pads 4 (16) and 8 (32); Fill writes `V 60` at 0x04 and none at 0x00; Sample accent
  at 80 (14.40 dB) in Config, and a new Fill writes `V 80`; the Library's delete question; the pages on Monochrome.
  All of it walked in the emulator with CE's own Config screen (15 times Down from the top of Project Settings to
  TR T0T, 20 from 60 to 80).

For 4.13, 4.14 and Arp Fill 1.3 beside it (2026-12-23), a fifth:

- **"TT9 Length"** (PERC on the parts, samples 1-8, instrument 12 a Beat Slice; TR T0T and Arp Fill on): House 3's Show, its
  Length down to 16 and back while it plays, House 1 duplicated; on Steps, All with CP at 12, Duplicate and Fill; a pad
  held in each mod; Crimson and Monokai.

### 13.2 The device run (2026-12-20)

The recorder image with Arp Fill 1.2 merged in, all of 13.1. Everything passed but the points below. From
`/mfx_log.txt`: 40-odd plays, the audio interrupt at most 35 % (TT3, 167 s of play, 17 % on average), no block
over time, the synths never over their limit, at least 58,172 bytes of heap free, at most 8,009 bytes of stack,
the main loop's longest gap 19 ms. One start had a SAI FIFO error that the audio start fix cleared.

What the user asked for after it:

- The accent wasn't found: the jog stopped at 100 and nothing on the screen named the Note key. Now one past
  100 is the accent, and the hint says so (4.4).
- Nothing showed that Up from row 1 goes to All: the All line and the Row list (4.8).
- A way to hear a sound on the Kit page (4.8).
- Solo and Mute for a row (4.8).
- Humanize, later (4.9).

With TR T0T the sixth mod button it was on page 4 (4.1), as planned.

### 13.3 The TT8 run (2026-12-23)

The recorder image of 2026-12-22 (4.11 and 4.12, on `modular` 85892f7, so with Arp Fill 1.2): every TT8 step passed.
From `/mfx_log.txt`: 10 plays, the audio interrupt at most 31 % (107 s of play, 14 % on average), no block over time,
the synths never over their limit, at least 66,668 bytes of heap free, at most 8,153 bytes of stack, the main loop's
longest gap 17 ms, no FIFO error.

### 13.4 The TT9 run (2026-12-23)

The recorder image of 2026-12-23 (4.13 and 4.14, with Arp Fill 1.3): every TT9 step passed. From `/mfx_log.txt`: 16
plays, the audio interrupt at most 42 % (206 s of play, 15 % on average), no block over time, the synths never over
their limit, at least 58,224 bytes of heap free, at most 8,081 bytes of stack, no FIFO error but the recorder's own
forced test, which passed. The main loop's longest gap was 31 ms with Master FX off, and 101 ms in the last play, the
only one with Master FX on (Plate and BBD), which isn't in the steps: the log doesn't say what took it.

### 13.5 The AT1 run (2026-12-30)

TR T0T 1.3 and Arp Fill 1.4 together, recorder build, project "AT1 Levels" (`make_levels_run` in
`tools/emu/make_trtot_test_projects.py`; the MIDI 1 instrument's own velocity is 100). Every step passed:

- Arp Fill, Accent 4 with Velocity on Inst: `V` empty, then 30, 30, 30 on a sample at its default Volume, with the first of
  every four the loudest by ear; empty, then 47, 47, 47 on MIDI 1.
- The Kit page, House 2 on Fewest from track 3: Plays on read Track 3, Track 3, Track 4, No hits, Tracks 3-5, Track 4, No
  hits, No hits. Fill wrote V 55 for a MIDI hat and V 35 for the quiet snare.

31 plays, the longest 10 s: average 14 %, slowest audio block 27 %, none over time, longest main-loop gap 39 ms, lowest free
heap 57,540 B, max stack 8,293. Not heard: the notes a MIDI instrument plays, as no MIDI gear was asked for.

## 14. Build order

1. Rules and model: `trtot.h/.cpp` (plain numbers), `trtot_model.py`, host tests.
2. TR T0T's own copy of the popup parts (D1); Arp Fill's files untouched.
3. Registry: `Mod::trtot = 19`, `MT_HAS_TRTOT`, the record, the bigger project buffer, the 4th page.
4. Pages on Fill's popup; open, Fill, Cancel, preview, guards, `fillState` 3.
5. `cTrTotView`: Steps, Kit, Beat preview; display counts.
6. Library; the ready-made beats.
7. Rigs, release tier, `mem_budget.py`, user page and mockups from the firmware's strings, README row.
8. Device image after the user's OK, on an up-to-date `modular`.
9. Its own change after TR T0T passed on the unit: the shared module for both Fills (section 18).

## 15. Decisions

Answered 2026-12-18: name (TR T0T), the 4th page, replacing the region, the four style groups (section 1).

Answered by the user the same day, after the first plan:

- **D1. Arp Fill left alone for now.** TR T0T gets its own copy of the popup parts; the shared module is a
  later change once TR T0T has passed on the unit (2.1). The user asked whether this order is better; it is,
  as TR T0T's pages may still change. Done 2026-12-23 (section 18).
- **D2. The bigger `mods.bin` buffer**, 16,384 B, after the explanation of what fills it and what it costs
  (9.2): the 1 MiB the mods already have, not sample memory.
- **D3. No cap on FX**: the user found the 256 cap arbitrary, so the record keeps a bit per step and 4 B per
  step with an FX (9.2). Rows stay up to 128 steps,
  CE's longest pattern, and Fill never writes past the region (9.2). The user chose 128 over 64 for the row
  length. Shift + Left/Right pages through it 16 at a time (4.4).
- **D4. Kits by instrument slot** for now. Kits that carry their samples are a later version (4.6).
- **D5. PERC's defaults** are checked by ear on the unit, accents included.
- **D6. Velocity 100 writes no `V`.** The user: needed for synths and MIDI, less natural for samples, fine.
  2026-12-21, the user's choice: a sample's other velocities follow its Volume (the hit rule in section 7), so they stay
  under its 100.
- **D7. Arrows move the Steps page's cursor**: yes.
- **D8. The Beat page's preview** stays.
- **D9. No Pattern page**: yes.
- **Accents** (asked by the user): Note goes round no hit, hit, accent; each row has an accent sound on the Kit
  page (4.4, 4.5, 7.3).

Open: none, apart from the OK for this plan and its mockups.

## 16. Beyond the request (all optional)

- The Beat page's preview.
- "Plays on" in the Kit page, which is how the warning shows.
- Triplet and Half trip speeds (asked: half time "and others if there are any").
- Row All on the Kit page, to set every row's instrument at once (the request's "default mappings").
- Shift + Left/Right a page at a time on the Steps page.
- The Accent column and an accent's default sound per instrument (the accents themselves were asked for).
- The reminder text at the top right of the Steps and Kit pages.

Considered and left out: pads as step buttons (12 × 4 pads against 16 steps); double speed (one note a step
per track); a swing setting (Global Swing and CE's Swing FX); ratchets as their own setting (CE's Roll FX does
it per step); a Pattern page.

## 17. Not checked

What has run (2026-12-18, the MT build of this branch on a9db0fd; the figures are in 10.1 and 10.2):

- Host tests: test_trtot (87, against `trtot_model.py`'s vectors), the registry with 17 mods, test_arpfill, all
  the rest.
- Builds: MT, MT without Arp Fill (`-DMT_HAS_ARPFILL=0`), plain CE (`MT_NO_MODS`, no mods symbol), the lockup
  recorder build. `mem_budget.py` ok on MT and the recorder build; `test_static_init.py` PASS.
- `test_trtot.py`: the fill against the model on a sample, a Beat Slice and a Slice sample, MIDI (Middle C 0, 2,
  3), a synth, PERC read as PERC; every Speed, Own and Fewest, the cursor's track, a selection; Cancel byte for
  byte; what CE's sequencer plays after Fill; `mods.bin` at its fullest through Save, Save As, Save as Template
  and a power-on, and at 16,384 bytes.
- `test_trtot_screen.py`: every page as CE's display code draws it, after the Pattern screen was left once; the
  4th page; Library save, load, delete; the fullest Steps page under the frame's limit; Fill, Undo, Redo.
- `test_trtot_keys.py`: every button and three pads in ten places, tapped, held and with Shift, stopped and
  playing (2,140 presses); MIDI notes, pattern switches, saves, a file error, the card pulled, USB storage and
  the power button while open; CE's Fill or Arp Fill taking fillState; performance mode.
- The release tier on the final MT and recorder images: 92 jobs, 0 failed, Arp Fill's own among them.
- `test_power_on_sound.py` on TT1-TT4: the stored macros are the Init patch's; nothing to play (empty patterns).

With Arp Fill 1.2 merged in (2026-12-19, on `modular` 85892f7):

- Builds from fresh trees: MT and the recorder build. `mem_budget.py` ok on both; `test_static_init.py` PASS on the
  recorder image; `check_mockups.py` 0 failures; every host test. MT without Arp Fill and plain CE were not built again:
  the merge changes firmware code only in Arp Fill's own files.
- The release tier on those two images: 92 jobs, 0 failed (81 run, 11 unchanged since their last pass).
- 13.1's button presses on the recorder image, all four parts, each with the result its step gives. Not among them: the
  project save and power-off, and loading a kit while playing.

With 4.8 built (2026-12-20: Solo, Mute, the Row list's All, hearing a sound, the accent past 100, the red Mute and
the Kit page's Note hint):

- Host tests: test_trtot 91 checks and the registry 496, 0 failures.
- Builds from fresh trees: MT and the recorder build. `mem_budget.py` ok on both (DTCM free: MT 5,080, recorder
  4,936, floor 4,096); `test_static_init.py` PASS; `check_mockups.py` 144 images, 0 failures. MT without Arp Fill
  and plain CE were not built again: `mtSequencer`'s preview is under `MT_HAS_TRTOT`.
- `test_trtot_screen.py` on the recorder image: every page, the Row list, Solo and Mute labels, the red Mute and both
  hints as drawn; the fullest page 7,500 of 8,172 bytes.
- `test_trtot_listen.py` (new): the preview on PERC, a sample and a Beat Slice; Solo, Mute, a Roll cut by Solo,
  Fill with a muted row, the mute kept through a save.
- 13.1's TT5 and TT6 steps walked on the recorder image, each with the result its step gives.
- The release tier on those two images: 94 jobs, 0 failed (83 run, 11 unchanged since their last pass), TR T0T's
  keys in twelve places and the new listen job among them.

With 4.11 and 4.12 built (2026-12-22: the theme's colors, Length's pads, Left and Right in lists, the delete question
and failure messages, "Kit, Accent", Sample accent and its setting, an empty sample slot counted as 0.00 dB):

- Builds from fresh trees: MT and the recorder build. `mem_budget.py` ok on both; `test_static_init.py` PASS on both;
  `check_mockups.py` 149 images, 0 failures. Host tests: test_trtot 112 checks and the registry 496, 0 failures.
- The release tier on those two images: 98 jobs, 0 failed (91 run, 7 unchanged since their last pass). The screen test
  covers the three built-in themes, decimal numbers in all three Numbering modes, and a full card.
- 13.1's TT8 steps walked on the recorder image, each with the result its step gives.

With Arp Fill 1.3 merged in (`modular` 3343ca8), 4.13 and 4.14 built (2026-12-23):

- The merge: `previewNote` in `mtSequencer` was each mod's own and is one now, under either mod; `functPads` gives a pad
  to the mod whose popup is open. `test_trtot_keys.py` looks for Arp Fill's border in its new color.
- On an image of the merge and the colors alone, before 4.13: `test_step0.py`, TR T0T's pattern, pads and listen tests, the
  screen test with all 16 themes, and Arp Fill's pads test: 0 failures.
- Host tests: test_trtot 128 checks, the registry 496, test_arpfill 157, 0 failures. `mem_budget.py` ok and
  `test_static_init.py` PASS on the MT build; `check_mockups.py` 156 images, 0 failures.
- `test_trtot_screen.py --parts length`: 64 checks, 0 failures. It turns Length on both pages, Show, Duplicate, the keys that
  do nothing on All, and compares the pattern written with the beat's own text.
- The release tier on those two images: 106 jobs (102 run, 4 unchanged since their last pass), 1 failed: `trtot listen`.
  The fault was the test's: it pressed Up nine times to reach row KD, and Up now goes on to All (4.13), where Solo and
  Mute do nothing. It steps back down to KD and checks that now; run again on both images: 26 checks, 0 failures. The
  firmware wasn't changed after the tier.
- 13.1's TT9 steps walked on the recorder image, each with the result its step gives. Flashing it and setting the theme
  back weren't.

Not checked:

- Which PERC notes sound which drum beyond the engine's section names and CE's pad pairs, and which note of
  each pair is the harder hit (D5).
- How CE's Sample Loader imports a `.pti`, for kits that carry their samples (4.6): not read.
- Whether the ready-made beats sound like their genre on PERC and on samples, by ear.
- The 4th page with another mod's button on it (only TR T0T is there).
- Copy to New with a TR T0T record: it copies `mods.bin` whole (`test_copypattern.py`), not run with one.

## 18. The shared module (D1's second half)

`core/mods/modsFillPopup.cpp` and `.h`, `mods::fillpopup`. No change to a screen, to what Fill writes, or to a
saved format.

**What's in it:** the pattern copy and its guards; the frame (columns, lists, bars, the red frame, More and its
dots, Cancel, Fill, the title, CE's own state put away and back); opening and closing a held button's list; the
name keyboard and the questions; the library's files (names, a Save's `.tmp` and `.bak`, what a cut Save leaves).

**What each mod keeps:** its pages, columns, edits and control, its settings, what it writes, its hooks in CE's jog,
arrow, key and pad handlers, and its Save and Delete job, which can outlive the popup. Each has two constants in
flash, `Popup` and `Library`, with pointers to its own state and the few functions the module calls. The state
stays in each mod's file, as the emulator tests read it there by name.

**One pattern copy.** Only one Fill can be open, and CE's `fillState` says which. The case the two copies covered:
something takes `fillState` from an open mod, and the other opens before the first one's next `update()` has closed
it. `begin()` closes the first as Cancel, while the copy is still its own, and then takes the new one.
`tools/emu/test_fillpopup.py` opens each over the other that way, and checks what saves and pattern loads get. On an
image without that line it fails.

**CE's files:** the three pattern-load hooks (`changeActualPattern`, `setActualPattern`,
`startRequestedPatternLoad`) are one call, `mods::fillBeforePatternLoad`, in place of one for each mod.

**One difference kept:** Arp Fill lets its held pads go before the keyboard or a question
(`Popup::beforeDialog`); TR T0T doesn't. So on TR T0T's Library page a pad held while Save is pressed, and let go on the
keyboard, stays lit after Cancel until another pad is pressed or the popup closes. Seen in the emulator on this change
and on `trtot-1.0` alike (2026-12-24). Only the light: a pad's sound held from the Kit page ends as it should. Fixed since, with
Humanize (4.9).

**Memory** (`mem_budget.py`, MT build, against `trtot-1.0`): SDRAM 16,704 B given back (free 516,116 to 532,820),
DTCM free 4,976 to 4,984 (floor 4,096), flash 5.6 KB given back, ITCM and OCRAM the same.

**Compared with `trtot-1.0`** (2026-12-23): the screen tests of both mods, run unchanged on both images with every
frame, pattern and card write recorded. All 362 frames (display lists and fonts), the pattern at each, and the 137
pictures are the same. Of about 29,000 card writes, only two kinds differ, by two bytes each, and neither is the mods':
in `Workspace/project.mt`, bytes after a name's end, where CE's save leaves what its stack held (return addresses, which
move with every build); in `Workspace/patterns/patternsMetadata`, bytes CE doesn't set, the same on both images when
RAM starts zeroed.

**Builds:** MT, the recorder build, MT without Arp Fill, MT without TR T0T, and plain CE (no mods symbol). Recorder
build: DTCM free 4,848, SDRAM free 530,164. `test_static_init.py` passes on the four with mods.

**Release tier** (2026-12-24): 107 of 107 passed on the MT, plain CE and recorder images, both mods' tests unchanged and
`fill popup` included. Not covered: a real card, real timing and real sound; the device steps are for those.

### 18.1 Device steps (after the release tier; the recorder build)

One project, **"FP1 Fills"** (`make_trtot_test_projects.py`): both mods on, PERC on the parts. In each mod: open, play, a
held list, a save and a delete on the card, Cancel; in TR T0T also leaving for the Song screen, Fill and Undo. Every
press was walked in the emulator first, on `trtot-1.0` and on this change, with the same 26 screens. From Kit, More
reaches the Beat page with the frame on Layout, so Beat's button comes first.

### 18.2 The FP1 run (2026-12-25)

The recorder image of 2026-12-23, this section's firmware source: every step passed. From `/mfx_log.txt`: 5 plays, slowest
audio block 26 %, none over time, longest main-loop gap 12 ms, max stack 7,977, free heap 58,164 at the lowest, no unforced
FIFO error. Not run on the unit: one popup taking over from the other (only the emulator can bring it about), a
card slow enough to matter, and the build without the recorder.

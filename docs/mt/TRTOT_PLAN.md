# TR T0T: plan

Status (2026-12-19): **built, and passed in the emulator; not yet run on the unit** (13.1, 17). Arp Fill 1.2 is
merged into the branch. The user answered decisions D1-D9 and asked for accents (section 15). The mockups are
`docs/mods/img/trtot-*.svg`, from `tools/docs/mockups_trtot.py`. The draft user page is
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
Fill's, and Arp Fill's lines stay as they are. Cost meanwhile: a second pattern copy, 16.4 KB of SDRAM, and
fixes to the shared parts made twice.

**Later, its own change:** once TR T0T has passed on the unit, the common parts move to
`core/mods/modsFillPopup.cpp`, both mods on it, one pattern copy. Every Arp Fill and TR T0T test must pass
unchanged on it, and its device run includes a short check of each.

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
pick a list row (pad 1 the top). Buttons that act (Load, Save, Delete) never take the frame. Holding a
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
| **Shift + Note** | Mute or unmute the hit: it stays, with its velocity and FX, but Fill doesn't write it |
| **Delete** | Clears the step: hit, mute and FX |
| **FX1**, **FX2** held | CE's Fx list for that FX of the cursor's step; letting go puts the frame on that column, so the jog sets its value (as in the pattern) |
| Jog | The framed column's value |

**Columns:**

| Column | Values | Notes |
|---|---|---|
| Row | the kit's rows by name | The same as Up and Down |
| Length | 1-128 | The row's own length. The fill repeats it (7.1) |
| Velocity | --, 1-100, shown "Acc 80" on an accent, Muted | The cursor's step. On "--" the jog's first turn adds a hit at 100; turning below 1 takes it off |
| FX 1 | CE's FX and value, "----" for none | The jog sets the value; held (or FX1 held) the list. On a Slice row, FX 1 is the slice (7.4): it shows "S" greyed and can't change |
| FX 2 | the same | |

Arrows move the cursor here, not the columns (Arp Fill's Left/Right move columns). A drum machine's cursor
needs both directions; columns are picked with their buttons. The reminder at the top right says what Note
and Shift + Note do, as Arp Fill's Rhythm page reminds of FX1.

**Pads** pick a list row in the framed column, as on Arp Fill. Playing hits on the pads (as a TR's step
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
the top right says "Note: back to the normal sound" (`trtot-kitaccent.svg`). Note again goes back. The accent
can be any instrument and sound, so on a sample row it can be another sample, another note or another slice.
With **--** (no accent sound), an accent hit plays the normal sound at full level (7.3). The Steps page's FX1
and FX2 keys switch Arp Fill's Rhythm page the same way; here Note does it, as the Kit page has no FX.

**Sound**, by instrument:

| Instrument | Sound list | Written | Default for each Name, with its accent |
|---|---|---|---|
| Synth with PERC | the notes, each with the part CE's pad code gives it ("E5 Closed hat", "F5 Closed hat") and the engine's Tom from C6 | the note | KD C5 (accent C#5), SN D5 (D#5), CP A#5 (B5), RS B5, CH E5 (F5), OH F#5 (G5), CY G#5 (A5), RD A5, SH A#5, PC A#5 (B5), CB B5, LT C4, MT A4, HT C6. Which of a pair is the harder hit, and what the low notes sound like, are for the unit (D5) |
| Other synth | notes | the note | C5, no accent |
| MIDI | notes 0-127 as sent, with the General MIDI drum name ("36 Kick", "42 Closed hat") | sent note - 12 × (2 - Middle C) | GM: KD 36, SN 38, CP 39, RS 37, CH 42, OH 46, LT 45, MT 47, HT 50, CY 49, RD 51, CB 56, SH 70, PC 75; no accent sound, so an accent is the same note at velocity 100 |
| Sample in Beat Slice mode | Slice 1 to its slices | C2 + slice - 1 | row n: slice n; no accent |
| Sample in Slice mode | Slice 1 to its slices | C5, and the Slice FX in FX 1 (7.4) | row n: slice n; no accent |
| Other sample | notes | the note | C5 (the sample's own pitch); no accent |

The MIDI names are General MIDI's drum map (a published standard), as list text, not a mapping the firmware
enforces. A row's Sound is kept when its Instrument changes only if it still makes sense (a slice past the new
sample's slices goes to its last). The table shortens long sounds to fit ("C.hat E5", "O.hat F#5").

**Track:** Off leaves the row out of the fill (the toms in the request). Auto takes a track as Layout says
(7.2). A number puts the row on that track, whatever the Layout. An accent sound on a sample instrument plays
only on tracks 1-8 too: a row whose accent is a sample is placed as a sample row.

**Plays on** says what Fill will do with the row now: "Track 4", "Shared from 1" (Fewest), "Off", or, in
yellow, "Not filled: 9-16" and "Not filled: no track". With any yellow row, the title's right shows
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

## 5. Settings

Saved per project (9.3): Beat, Speed, Layout, the page last used, the kit (8 rows), and the beat (8 rows of
up to 128 steps). No Project Settings or Config items beyond the mod's switch.

## 6. The ready-made beats

34 beats, gathered on 2026-12-18 from published pages, each checked against the page named (the user asked
for as many as the sources give, in all four groups). The data is `tools/docs/trtot_beats.py`; the firmware's
flash table and the model come from it. Every beat is Speed Normal: the half-time feel of trap, drill and
DnB half is already in the grid.

How the steps were read: from a page's text (step numbers, "the nth 8th note") or its step grid, read cell
by cell. X is a main hit (100), x a normal one (70), g a ghost (40). Where a page gives one velocity for
everything, kick, snare and clap are X and hats x: our choice. Swung or off-grid hits sit on the nearest
16th. 32nd-note hat rolls can't be held on a 16th grid and are left out (the user can add CE's Roll FX).

| Beat | Group | Steps | Rows | From |
|---|---|---|---|---|
| House 1 | 1 | 16 | KD CP OH | MusicRadar, 6 four-to-the-floor grooves (step 1); Ableton Learning Music, Rock and house |
| House 2 | 1 | 16 | KD CP CH OH SN | Native Instruments, 7 drum patterns every producer should know (House) |
| House 3 | 1 | 32 | KD CP OH CH | MusicRadar, Beat Building: classic house |
| Jackin | 1 | 32 | KD SN CP OH SH | Attack Magazine, Beat Dissected, Jackin' House (the kick's ghost hits left out) |
| Minimal | 1 | 32 | KD CP SN CH SH | Attack Magazine, Beat Dissected, Minimal House (Perc 3-5 as SH; Perc 1-2 left out) |
| Tech hse | 1 | 16 | KD CP SN CH RD | Attack Magazine, Beat Dissected, Chugging Tech House |
| Detroit | 1 | 16 | KD SN RS CH OH | Attack Magazine, Beat Dissected, Motor City Detroit Techno |
| Techno | 1 | 32 | KD SN CH RD LT SH | Attack Magazine, Beat Dissected, Thumping Techno |
| Disco | 1 | 32 | KD SN CH OH SH | Attack Magazine, Beat Dissected, Loose Disco; Wikipedia, Disco |
| Boom bap | 2 | 16 | KD SN CH | Native Instruments, What is boom bap? |
| Hip hop | 2 | 32 | KD SN CH | Native Instruments, 7 drum patterns every producer should know (Hip-hop) |
| W. Coast | 2 | 32 | KD CP OH CH SH | Attack Magazine, Beat Dissected, West Coast Hip-Hop (triangles, vibraslap left out) |
| Trap 1 | 2 | 32 | KD CP CH | Native Instruments, How to make a trap beat (32nd rolls left out) |
| Trap 2 | 2 | 32 | KD CP SN CH | Native Instruments, 7 drum patterns every producer should know (Trap; 32nd rolls left out) |
| UK drill | 2 | 32 | KD SN CH SH OH | Attack Magazine, Beat Dissected, UK Drill, bars 1-2 (rolls, velocities left out; lower confidence) |
| Miami | 2 | 32 | KD SN CP CH OH SH | Attack Magazine, Beat Dissected, Miami Bass |
| Amen | 3 | 64 | KD SN RD CY | Elephant Drums, The famous Amen Break drum groove; Ethan Hein, Building the Amen break; velocities: MusicRadar, Amen-style break |
| DnB | 3 | 16 | KD SN CH | Native Instruments, 7 drum patterns every producer should know (Drum 'n' Bass); MusicRadar, 6 jungle and DnB grooves (step 2) |
| Raw DnB | 3 | 16 | KD SN CH RD | Attack Magazine, Beat Dissected, Raw Drum & Bass |
| Neuro | 3 | 16 | KD SN | MusicRadar, 6 jungle and DnB grooves (step 5; no hats given) |
| DnB half | 3 | 16 | KD SN | MusicRadar, 6 jungle and DnB grooves (step 4) |
| UKG | 3 | 32 | KD RS CH SH CY | Attack Magazine, Beat Dissected, UK Garage (loose rims put on the nearest step) |
| 2-step | 3 | 16 | KD RS OH | Attack Magazine, Beat Dissected, Create Syncopated 2-Step Grooves Like A Pirate; Wikipedia, 2-step garage |
| 2-step 2 | 3 | 32 | KD SN CH SH | Attack Magazine, Beat Dissected, Rolling 2-Step Garage (tambourine 16ths, 808 layer left out) |
| Electro | 3 | 32 | KD SN CH RS | MusicRadar, Beat Building: old school electro |
| UK broken | 3 | 32 | KD RS SN | MusicRadar, Beat Building: broken UK techno (the last snare's step is ours) |
| Rock 1 | 4 | 16 | KD SN CH | Ableton Learning Music, Rock and house; Wikipedia, Backbeat |
| Rock 2 | 4 | 16 | KD SN CH | Native Instruments, 7 drum patterns every producer should know (Rock) |
| Funk | 4 | 16 | KD SN CH OH | Native Instruments, 7 drum patterns every producer should know (Funk) |
| Half-time | 4 | 16 | KD SN CH | Wikipedia, Half-time (music) |
| Bossa | 4 | 32 | KD RS CH | Brit + Co, bossa nova groove on the drum set; MusicRadar, bossa nova beats; Wikipedia, Clave (rhythm) |
| Reggaeton | 4 | 16 | KD SN CP CH SH | MusicRadar, Beat Building: reggaeton; Native Instruments, reggaeton |
| Son 3-2 | 4 | 16 | RS | Wikipedia, Clave (rhythm) |
| Rumba | 4 | 16 | RS | Wikipedia, Clave (rhythm) |

Groups: 1 house / techno, 2 hip hop / trap, 3 breaks / DnB / garage, 4 rock / pop / Latin.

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
[Half-time (music)](https://en.wikipedia.org/wiki/Half-time_(music)), [Disco](https://en.wikipedia.org/wiki/Disco),
[2-step garage](https://en.wikipedia.org/wiki/2-step_garage).

Left out: genres for which no page read gave hit positions: trance, deep house, big room, samba, cumbia,
Afrobeats, a plain pop beat, US drill, grime, jungle, dubstep and Jersey club. Pages that showed patterns
only in video or MIDI downloads (LANDR, Splice, Reason, eMastered) gave nothing, and NI's page of named
songs' beats was not used. UK drill is the least sure: its grid is an image and its rolls were dropped.
None has been heard yet (section 17).

Stored in flash as rows of name, length and two bits a step: about 30 to 80 bytes a beat, 2 KB for all 34.
A beat's rows are matched to the kit by Name: a beat's OH goes to the kit's row named OH. A beat row with no
kit row of that name isn't loaded, and the page says so ("No CY row in the kit"). The default kit is the 8
names the beats use most (KD 32 beats, SN 25, CH 25, CP 11, OH 11, SH 10, RS 8, RD 4): every beat but Amen and
UKG (CY) and Techno (LT) loads whole into it. Toms and crash are a Name change on the Kit page.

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
  left (all 16 taken at that step) isn't written; the Kit page counts them ("2 hits left out").
- A row with a Track number always goes to that track. In Fewest, the Auto rows don't use it.
- Off rows, rows with Instrument --, and muted hits are never written.
- A row whose normal or accent sound is a sample is placed as a sample row (tracks 1-8 only), as both play on
  its track.
- On a shared track the hits take turns on one voice: a hat right after the kick cuts the kick's tail on a
  sample. The user page says so; Own tracks avoids it.

### 7.3 What a hit writes, and what is cleared

- Every step of the region on each track TR T0T writes is first cleared whole: note, instrument, `m`, `V`,
  both FX (the user's answer 3). Tracks it doesn't write aren't touched.
- A hit: the row's note (4.5), its instrument, `V` = the velocity (100 writes no `V`, so the instrument's own
  level plays: D6, the user's OK), `m` for Triplet speeds, and the step's FX 1 and FX 2 as set.
- An accent: the row's accent sound (its instrument and note, and its Slice FX on a Slice instrument) with the
  hit's velocity, as a hit. A row with no accent sound (--) writes its normal sound with `V 100` always, so
  an accent of a sample plays at the step's full volume, and on MIDI and synths at velocity 100.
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
same test for 3; Arp Fill's own lines aren't changed (D1). `opened` must agree with `fillState == 3`. The
Note key, which Arp Fill ignores, is TR T0T's on the Steps and Kit pages (4.4, 4.5); a held Note must not reach
CE's popup (the diag13 fault, `PAST_FAILURES.md`).

## 9. What is kept, and where

### 9.1 RAM

| What | Where | Size |
|---|---|---|
| The pattern copy | SDRAM, its own until the shared module (D1) | 16,432 B |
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
| 1 | Beat (0 Custom, 1-n ready-made, 255 saved) |
| 1 | Speed |
| 1 | Layout |
| 1 | Last page |
| 33 | The saved beat's name, when Beat is 255 |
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

## 11. Off = CE

Off: no button (and no 4th page because of it); nothing runs. `MT_HAS_TRTOT` 0 and `MT_NO_MODS`: none of it
built. What it wrote are ordinary steps.

## 12. Other mods

| Mod | Contact | Handling |
|---|---|---|
| Arp Fill | Same popup, same guards, page 3's last slot | Its own copy now, the shared module later (D1); `fillState` 2 and 3 never both; the 4th page when both and the other three mod buttons are on |
| Variable Track Length | A track's own length | Fill stops at it (7.1); TR T0T's row lengths are its own |
| Humanize | `m`, `V` | Run after TR T0T to loosen it |
| Global Swing | Delays odd steps | The beat swings with the project |
| Legato | `G` | Written only if a step's FX is Glide |
| Slice Loop | Slice instruments | Unchanged; `S` picks the slice as typed by hand |
| Color Song, Copy to New, Templates | `mods.bin` | Carried whole; the bigger buffer is shared (9.2) |
| Song Loop, PNEM QoL, Visualizer, Synths, Synth FX, Master FX, Resample | Pattern switches, the 8-track view, pads, sound | As Arp Fill: the pattern-switch guard; the view drawn is whichever is set; nothing else |

The merge checklist (CLAUDE.md) runs again before TR T0T merges.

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

## 14. Build order

1. Rules and model: `trtot.h/.cpp` (plain numbers), `trtot_model.py`, host tests.
2. TR T0T's own copy of the popup parts (D1); Arp Fill's files untouched.
3. Registry: `Mod::trtot = 19`, `MT_HAS_TRTOT`, the record, the bigger project buffer, the 4th page.
4. Pages on Fill's popup; open, Fill, Cancel, preview, guards, `fillState` 3.
5. `cTrTotView`: Steps, Kit, Beat preview; display counts.
6. Library; the ready-made beats.
7. Rigs, release tier, `mem_budget.py`, user page and mockups from the firmware's strings, README row.
8. Device image after the user's OK, on an up-to-date `modular`.
9. Later, its own change after TR T0T has passed on the unit: the shared module for both Fills (2.1).

## 15. Decisions

Answered 2026-12-18: name (TR T0T), the 4th page, replacing the region, the four style groups (section 1).

Answered by the user the same day, after the first plan:

- **D1. Arp Fill left alone for now.** TR T0T gets its own copy of the popup parts; the shared module is a
  later change once TR T0T has passed on the unit (2.1). The user asked whether this order is better; it is,
  as TR T0T's pages may still change.
- **D2. The bigger `mods.bin` buffer**, 16,384 B, after the explanation of what fills it and what it costs
  (9.2): the 1 MiB the mods already have, not sample memory.
- **D3. No cap on FX**: the user found the 256 cap arbitrary, so the record keeps a bit per step and 4 B per
  step with an FX (9.2). Rows stay up to 128 steps,
  CE's longest pattern, and Fill never writes past the region (9.2). The user chose 128 over 64 for the row
  length. Shift + Left/Right pages through it 16 at a time (4.4).
- **D4. Kits by instrument slot** for now. Kits that carry their samples are a later version (4.6).
- **D5. PERC's defaults** are checked by ear on the unit, accents included.
- **D6. Velocity 100 writes no `V`.** The user: needed for synths and MIDI, less natural for samples, fine.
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

Not checked:

- Anything on the unit: none of it has run there yet (13.1).
- Which PERC notes sound which drum beyond the engine's section names and CE's pad pairs, and which note of
  each pair is the harder hit (D5).
- How CE's Sample Loader imports a `.pti`, for kits that carry their samples (4.6): not read.
- Whether the ready-made beats sound like their genre on PERC and on samples, by ear.
- The 4th page with another mod's button on it (only TR T0T is there).
- Copy to New with a TR T0T record: it copies `mods.bin` whole (`test_copypattern.py`), not run with one.

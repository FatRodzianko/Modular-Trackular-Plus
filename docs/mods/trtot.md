# TR T0T

**TR T0T** is a drum machine inside the Tracker. Build a kit from your instruments, start from a
ready-made beat or your own, edit each drum's steps on a grid, then press **Fill** to write the beat into
your tracks. It sits next to CE's **Fill** and [Arp Fill](arpfill.md) and works like them: **Undo** takes the
whole fill back.

While TR T0T is open, the tracks already hold the beat, so press **Play** and change things as you
listen. **Cancel** puts the steps back as they were.

- Turn it on in **Project Settings → Mods → TR T0T** (for new projects: **Config → Mods**).
- Off: the button isn't there. Notes that TR T0T wrote stay; they are ordinary notes.

The pictures are drawn at the screen's 800 × 480, in the default theme; TR T0T takes its colors from
whichever theme you use. Steps and lengths are always decimal and count from 1, like the numbers in CE's Fill,
whatever **Config → General → Numbering mode** is set to. The dashed blue outline marks what the mod adds. The font is close to the unit's, not the same.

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

It doesn't open while the title says **Pattern PERF**. That shows after you leave Performance mode with
the pattern playing, until the pattern ends.

![Page 4 of the bottom bar with TR T0T on its first button, and four dots under More](img/trtot-button.svg)

*Page 4 of the bottom bar, there only when page 3 is full. Marked: the TR T0T button and the fourth dot.*

TR T0T has four pages: **Beat**, **Steps**, **Kit** and **Library**. On every page:

- **More** goes to the next page; **Shift + More** goes back a page.
- Press the button under a column to select it (the red frame), then turn the jog wheel. Pressing it again
  goes one value on.
- Hold a column's button to open its list; turn the jog wheel, then let go. While the list is open, **Left**
  and **Right** jump 12 rows, as in CE's lists.
- The **pads** work as they do on CE's Pattern screen. On a list they pick a row, the first pad (top left)
  the top row. On **Instrument**, **Sound**, **Length**, **Velocity** and the **Fx** columns they set the value as CE's
  pattern does, and the pads that show the current value are lit. See each column below.
- **Cancel** closes TR T0T and puts the steps back. **Fill** closes it and keeps the beat.

Your kit and beat are saved with the project. Kits and beats you save in the
[Library](#library-save-for-every-project) can be used in every project.

## Beat: where to start

![TR T0T's Beat page: Beat House 1, Speed Normal, Layout Own tracks, and the beat's preview](img/trtot-beat.svg)

*The Beat page. Beat is selected, on **House 1**. At the right, a preview of its rows, 16 steps at a time. Marked: the
page.*

- **Beat**: **Custom** is your own. Then the ready-made beats (see [the list](#the-ready-made-beats)),
  then the ones you saved in the Library. Picking one copies it in, ready to change; once you change it,
  Beat shows **Custom**. Some come with Rolls and other FX of their own.
- **Speed**: how the beat is stretched over the pattern. The Steps page looks the same at every speed.
  - **Normal**: one step of the beat is one step of the pattern.
  - **Half**: half time. Each step of the beat is two steps apart, so a 16-step beat fills 32.
  - **Quarter**: four steps apart.
  - **Triplet**: three steps of the beat in the time of four, placed with Micro-move.
  - **Half trip**: half-time triplets.
- **Layout**: **Own tracks** puts each drum on its own track. **Fewest** puts the drums on as few tracks
  as it can: a hit goes on the first track that's free on that step. The hit after a Roll goes on the Roll's track, to
  end it.

![The Beat page with Speed on Half: the preview says 16 steps, filled over 32](img/trtot-speed.svg)

*Speed on **Half**. The preview says how many steps the beat fills.*

![The Beat page with Layout on Fewest](img/trtot-layout.svg)

*Layout on **Fewest**.*

- **Length**: how many steps the whole beat has, 1 to 128. Turn the jog wheel or press **Up** and **Down**; the pads set
  it 4 steps a pad, as on the Steps page. See [below](#length-the-whole-beat).
- **Show**: which 16 steps the preview shows. The boxes above the preview say which, too. Turn the jog wheel, press
  **Up** and **Down** or a pad (the first pad is 1-16, the second 17-32), or hold **Shift** and press **Left** or
  **Right**. It only changes what you see. A row shorter than the beat shows its repeats in gray.

![The Beat page on House 3 with Show on 17-32: the second box is lit and the preview shows the second 16 steps](img/trtot-show.svg)

*House 3 has 32 steps. **Show** is on 17-32. Marked: Length and Show, the boxes above the preview, and the reminder at
the top right.*

### Length: the whole beat

**Length** on the Beat page is the length of the whole beat. The same Length is on the Steps page when the cursor is on
[**All**](#all-the-whole-beat).

![The Beat page after House 3's Length went from 32 to 16: Beat says Custom, 16 steps, one box above the preview](img/trtot-length.svg)

*House 3 turned down from 32 to 16 steps. It's an edit, so Beat says **Custom**. Marked: as above.*

- It always shows the longest row's length. The rows that are that long follow it. A shorter row keeps its own length
  and keeps repeating, as a short track does with [Variable Track Length](tracklength.md); it's cut only when the beat
  gets shorter than the row.
- **Shorter**: the steps past the end are kept, and come back if you turn Length up again. They go when you pick another
  beat, open the project again or use Duplicate. Rows that were cut get their own length back too, until you close
  TR T0T.
- **Longer**: the new steps are empty. For a copy of the beat, use **Duplicate**.
- Picking a beat brings its own length. The pattern's Length doesn't change.

**Shift + Length** is **Duplicate**, as CE's Duplicate Pattern: the beat gets twice as long, and the second half is a copy
of the first, with its velocities, accents, mutes and FX, for you to change. It sounds the same until you do. Rows
shorter than the beat keep their length and keep repeating. The page goes to where the copy starts. To take the copy
off, turn Length back down.

![The Beat page on House 1 with Shift held: the Length button reads Duplicate, Beat](img/trtot-duplicate.svg)

*Shift held on House 1, 16 steps: Length's button reads **Duplicate**, Beat.*

![The Beat page after Duplicate: 32 steps, showing 17-32, the same hits as before](img/trtot-duplicated.svg)

*After it: 32 steps, and the preview shows 17-32, the copy.*

A beat of more than 64 steps can't be duplicated, because 128 is the longest: the button is gray.

A track plays one sound at a time. With **Fewest**, a hat right after the kick on the same track cuts the
kick's tail if they're samples. Use **Own tracks** when that matters.

## Steps: the drum machine

![TR T0T's Steps page: rows KD, SN, CP and RS, steps 1-16, the cursor on SN step 13, an accent](img/trtot-steps.svg)

*The Steps page, showing rows 1-4 and steps 1-16. Each bar is a hit; its height is its velocity. A yellow
bar is an accent: KD step 1 and SN step 13. The cursor (red frame) is on SN step 13, and Velocity is
selected: **Acc 100**. RS is 12 steps long, so steps 13-16 show its first steps again, in gray. Marked: the
page.*

The page shows four of the kit's rows and 16 steps at a time.

- **Left** and **Right** move along the steps. Past step 16 the next 16 show; the boxes at the top show
  which. Up to 128 steps.
- **Shift + Left** and **Shift + Right** jump 16 steps at a time.
- **Up** and **Down** move to the row above or below; the rows scroll. Above row 1 is [**All**](#all-the-whole-beat).
- **Note** goes round: a hit, then an accent, then nothing. The line at the top right says so. An accent plays the row's accent sound (see
  [Accent sounds](#accent-sounds)), or the row's own sound, louder, if it has none.
- **Shift + Note** mutes a hit: it stays on the grid, drawn as an outline, but Fill doesn't write it.
  Press again to unmute.
- **Delete** clears the step.

The columns work on the row and step under the cursor:

- **Row**: which row, or **All**. The same as Up and Down. The first pad is All, the second row 1.
- **Length**: how many steps this row has, 1 to 128. Longer than the beat, it makes the beat longer, and the other rows
  keep theirs. A row shorter than the longest keeps repeating; past
  its length its steps show in gray, as they'll play there. The pads work as on CE's Length button, 4 steps a
  pad: the first pad (top left) is 4 steps, the 4th 16, the 8th 32, the 16th 64 and the 32nd 128. The pads after
  that do nothing. The jog wheel sets the lengths in between.
- **Velocity**: the hit's velocity, 1 to 100, or **--** for no hit. One more past 100 is an accent:
  **Acc 100**. Turn back to take the accent off. On **--** the first turn of the jog wheel adds a hit. The
  pads work as on CE's Volume column: the first pad (top left) is **--**, the last (bottom right) 100, and
  the velocity's pad is lit.
- **Fx 1** and **Fx 2**: the step's two FX. Hold **FX1** or **FX2** (or the column's button) to pick an FX
  from CE's list; when you let go, the jog wheel sets its value. A cell shows its FX's letters at the top.
  The pads set the value as on CE's Fx columns, and its pad is lit; while the list is open they pick the FX.
  A Roll goes on until the next note on its track, or Stop, as CE's Roll always does.

![The Steps page showing rows 5-8 and steps 17-32: CH and OH all gray, a muted hit on RD, the cursor on SH with a Roll](img/trtot-steps2.svg)

*Rows 5-8, steps 17-32. CH and OH are 16 steps long, so all of these are their repeat, in gray. RD's step 29
is muted (an outline). The cursor is on SH step 27, which has a Roll; Fx 1 is selected and shows it.*

![The Steps page with FX1 held: CE's Fx list on Roll](img/trtot-fxlist.svg)

*FX1 held: CE's Fx list. Let go and turn the jog wheel to set the Roll's value.*

### All: the whole beat

Press **Up** on row 1, or turn **Row** to **All**. The box at the top left has the red frame then.

![The Steps page on All: Row says All, Length 32; CP's length is 16 and RS's 12](img/trtot-all.svg)

*The cursor on **All**. The beat is 32 steps long; CP has 16 steps of its own and RS 12. Marked: All's box with the
beat's length, the line at the top right, and Row and Length.*

- **Length** is the whole beat's, the same as on the Beat page ([above](#length-the-whole-beat)). Turned down to 16 here,
  KD and SN go to 16, CP stays at 16 and RS at 12.
- **Shift + Length** is **Duplicate**.
- **Left** and **Right** go 16 steps at a time.
- Velocity, Fx 1, Fx 2, **Note**, **Delete** and Solo do nothing on All: they're for one row.
- **Shift + Velocity** is **Humanize** for every row ([below](#humanize-looser-timing)).

### Solo and Mute

Hold **Shift** on the Steps page with the cursor on a row: the first two buttons turn into **Solo** and **Mute**, for the row the
cursor is on. The third is [**Humanize**](#humanize-looser-timing).

![The Steps page with Shift held: the buttons read Solo, Off, Mute, On and Humanize, 0 %; row CP is muted](img/trtot-mute.svg)

*Shift held, with the cursor on CP, which is muted: its name and hits are gray, with **Mute** in red under the name.
Marked: the three buttons, the line that explains them and the muted row's name.*

- **Shift + Solo** plays this row alone. Solo more rows to hear them together. Press it again to turn it off.
  Solo is only for listening: **Fill** still writes every row, and Solo is off the next time you open TR T0T.
- **Shift + Mute** leaves this row out, also from **Fill**. Its steps, sound and track stay, and the mute is
  saved with the project. It isn't saved in a kit or a beat in the Library, and loading one leaves your
  mutes as they are. With Own tracks, Fill empties a muted row's track over the steps it fills.
- If a row is both soloed and muted, you hear it while it's soloed, and Fill leaves it out.

![The Steps page with SN soloed: its name on yellow, the other rows' hits gray, Solo: SN at the top](img/trtot-solo.svg)

*SN soloed. The other rows' hits are gray: they don't play. The yellow line at the top stays on every page
while a row is soloed. Marked: that line and the soloed row's name.*

### Humanize: looser timing

Humanize moves a row's hits a little off their steps, some early and some late, as a drummer would. Each row has its own
amount: keep the kick at 0 % and loosen only the hats, for example.

1. On the Steps page, go to a row with **Up** or **Down**.
2. Press **Shift + Velocity**. The button now reads **Humanize**, and stays so after you let go of Shift.
3. Turn the jog wheel to set the percentage, 0 to 100 %. The pads work too: the first is 0, the last 100.
4. **Up** and **Down** go to the next row, still on Humanize.
5. Press **Velocity** to go back to the velocity. Another column's button or another page does the same.

![The Steps page on Humanize: 20 % for SN, 10 % beside CP, 20 % beside RS](img/trtot-humanize.svg)

*After **Shift + Velocity**, with SN at 20 %. Each row's percentage is beside its name; KD has none, so it's at 0 %.
Marked: the button, the percentages and the line at the top right.*

**What the percentage means:** how far a hit may land from its step, as a share of a step of the pattern. A hit lands
anywhere up to that, early as likely as late. At 120 BPM, 10 % is up to 13 milliseconds either way and 20 % up to 26.
Velocity doesn't change.

**All rows at once:** go up to **All** first, then **Shift + Velocity**. It shows the highest row's percentage. The rows
at that percentage follow it as you turn. A row you set lower keeps its own, and no row goes over it.
Turned down and up again, each row gets its own back, and a row you left at 0 % stays there, until you close TR T0T.

![The Steps page on All with Humanize 20 %; CP keeps 10 %](img/trtot-humanize-all.svg)

*On **All**: 20 %, the highest row's. Turned up to 30 here, SN and RS go to 30, CP stays at 10 and KD at 0. Marked: the
button, All's box, the percentages and the line at the top right.*

**What Fill writes:** a late hit gets a **Micro-move** (the pattern's `m` column) on its own step. An early hit is on
the step before, with a high `m`, so it plays just before its own step. No FX slot is used.

![The pattern after Fill with KD at 0 % and SN, CH and OH at 20 %](img/trtot-humanize-after.svg)

*After **Fill**, with KD at 0 % and the other rows at 20 %. The snare of step 13 is on step 12 with `m` 89: a little early.
Marked: the hits that moved.*

**Some hits stay on their step:**

- The first step of the fill can't go early, and nothing goes past the end.
- A hit doesn't go early when the row has a hit on the step before, unless that one went early too. So a row with a hit
  on every step is mostly late.
- A hit with an FX that works from the start of its step: Micro-move, Off, Roll, the CC FX, Tempo, Swing, Break pattern
  and Micro-tune, and on a synth also Panning, Delay Send and Reverb Send. Hits with other FX, Chance or Gate Length for
  example, move and take their FX with them.
- On a MIDI instrument with an **Offset**, a hit stays if the two together would pass the end of its step.

**Good to know:**

- The timings stay the same while you edit, and Fill writes what you heard. For other timings, turn every row to 0 %
  (on All, the first pad) and up again.
- Each repeat of the beat gets its own timings.
- With Layout on **Fewest**, a fill can need a track or two more, so that a hit moved early isn't cut by the hat after it.
- The percentages are saved with the project, not in a kit or a beat in the Library; loading one leaves them as they are.
  MT+ firmware from before TR T0T 1.1 opens the project with its kit and beat, and plays the hits on their steps.
- The hit after a Roll ends it. If Humanize moves that hit late, the Roll can get one more note.
- This isn't the [Humanize](humanize.md) mod, and works with it off. That one changes notes already in the pattern, once.

## Kit: which sound each row plays

![TR T0T's Kit page: eight rows on Synth 1 with PERC, each on its own track, with their accent sounds](img/trtot-kit.svg)

*The Kit page with all eight rows on Synth 1, set to the PERC engine. Row 5, CH, is lit, and Sound is
selected: closed hat E5. Accent shows each row's accent sound (-- for none), and Plays on each row's track.
Marked: the page.*

Each row of the kit is one drum. **Up** and **Down** move between rows; above row 1 is **All**.

**Hear a row's sound:** while the Tracker is stopped, a row plays its sound once when you move to it or change
its instrument or sound. **Shift + Note** plays it again (the line at the top right reads **Shift+Note:
Preview Sound**). A pad on Instrument or Sound plays the sound while you hold it, as CE's pads do. With the
accent sound showing (see [below](#accent-sounds)), you hear that one. It doesn't play on All, or while the
pattern plays.

### Set a row's instrument

A new project's rows have no instrument (**--**), and Fill writes nothing for a row without one.

1. Press **Up** or **Down** to go to the row you want, for example row 1, **KD**.
2. Hold the button under **Instrument**, turn the jog wheel to an instrument, and let go. The row gets the
   [default sound](#default-sounds) for its name on that instrument.
3. To change the sound, hold the button under **Sound**, turn the jog wheel, and let go.
4. Do the same for the other rows. Each row can have a different instrument.

To use one instrument for the whole kit, such as a PERC synth, a sliced sample or a drum machine on MIDI: press
**Up** until the cursor is on **All**, then pick it under **Instrument**. Every row gets it, and rows that
had no instrument, or another kind, get their [default sound](#default-sounds).

### The Kit page's buttons

- **Row**: the row to edit, 1 to 8, or **All**. Hold the button for the list. On All, picking an instrument sets every row to it:
  the quick way to set up a whole kit.

  ![The Kit page with the Row button held: a list with All at the top, then the eight rows](img/trtot-kitrows.svg)

  *Row held, on **All**: every row is lit, so a change goes to all of them.*

- **Name**: what the row is: KD Kick, SN Snare, CP Clap, RS Rimshot, CH Closed hat, OH Open hat, LT Low
  tom, MT Mid tom, HT High tom, CY Crash, RD Ride, CB Cowbell, SH Shaker, PC Perc. Ready-made beats find
  their rows by these names.
- **Instrument**: any instrument, from CE's list. Hold the button for the list. The pads follow CE's
  Instrument list: the first pad is Synth 1, then Synth 2 and 3, then instrument 01 on the fourth pad. The
  instrument's pad is lit. **--** (no instrument) is the jog wheel's, one turn back from Synth 1.
- **Sound**: what the row plays on that instrument. Hold the button for the list. The pads pick it as CE's
  Pattern screen picks a note for that kind of instrument, and the sound's pads are lit:
  - **A synth with PERC**: a note; the list names the PERC voice each note plays. On a new project's pads
    the kick, C5, is the first pad of the second row.
  - **A MIDI instrument**: a note, shown as the pattern will show it (F#3). The list adds the drum it plays
    in the General MIDI drum map: **F#3 Closed hat**. TR T0T allows for **Config → MIDI → Middle C**: the
    drum named is the one your drum machine plays.
  - **A sample in Beat Slice mode**: a slice. Row 1 starts on slice 1, row 2 on slice 2, and so on. The
    first pad (top left) is slice 1, as CE's pads play a Beat Slice sample; the sample's slices are lit, the
    row's slice brighter.
  - **A sample in Slice mode**: a slice, written as the Slice FX in Fx 1. The first pad is slice 1, as for
    CE's Slice FX.
  - **Any other sample**: a note; C5 is the sample's own pitch.

  On a note, **Shift** + the jog wheel moves an octave, as on CE's note column.

  ![The Kit page with every row on MIDI instrument 10: Sound F#3 for row 5](img/trtot-kitmidi.svg)

  *Every row on MIDI instrument 10. Each sound shows as the note the pattern will show. Row 5, CH, is
  selected: F#3. Marked: the page.*

  ![The Kit page on MIDI instrument 10 with Sound held: the notes with their General MIDI drums](img/trtot-soundmidi.svg)

  *Sound held on a MIDI row: each note with its General MIDI drum. Row 5's F#3 Closed hat is picked.
  Marked: the list.*
- **Track**: **Auto** lets Layout pick. A number puts the row on that track. **Off** leaves the row out
  of the fill: to drop the toms, set their rows to Off.

### Which track each row plays on

The **Plays on** column at the right of the Kit page says where Fill will put each row. The first track is the
cursor's, or the selection's first. For a row whose Track is **Auto**, it depends on **Layout** on the Beat page:

| Plays on | What it means |
|---|---|
| **Track 3** | All of the row's hits go on track 3 |
| **Tracks 1, 2** or **Tracks 1-3** | With **Fewest**: the row's hits are spread over these tracks |
| **No hits** | The beat has nothing on this row, or nothing in the steps you selected |
| **No instrument** | Set the row's **Instrument** |
| **Off** | The row's Track is **Off** |
| **Muted** | The row is muted on the Steps page |
| **Not filled: ...**, in yellow | Fill can't place the row: see [Tracks 9-16](#tracks-9-16), or there are no tracks left |

**Own tracks**: each row that has hits gets the next track.

![The Kit page with Layout on Own tracks: Plays on reads Track 1 for KD, Track 2 for SN, Track 3 for CP, Track 4 for CH, Track 5 for OH, and No hits for the other rows](img/trtot-kitplays-own.svg)

*The ready-made beat House 2, with the cursor on track 1. Marked: Plays on.*

**Fewest**: rows share tracks. Each hit goes on the first track that's free on its step, so one row's hits can be on
several tracks.

![The Kit page with Layout on Fewest: Plays on reads Track 1 for KD and SN, Track 2 for CP and OH, Tracks 1-3 for CH, and No hits for the other rows](img/trtot-kitplays-fewest.svg)

*The same beat with Layout on **Fewest**: three tracks instead of five. The closed hat plays along with the other drums,
so its hits are on all three. Marked: Plays on.*

### Default sounds

A row's sound is set to the default when you:

- pick an instrument for a row that had none;
- change to a different kind of instrument, for example from a sample to a MIDI instrument;
- change the row's **Name**.

Changing to another instrument of the same kind keeps the row's sound, on **All** too. The row changes as you turn, so
turning past a different kind on the way can also set the default.

| Kind of instrument | Default sound |
|---|---|
| Synth with PERC, or MIDI | by the row's name: the table below |
| Sample in Beat Slice or Slice mode | by the row's number: row 1 plays slice 1, row 2 slice 2, up to row 8 and slice 8. If the sample has fewer slices, the rows left over play its last one |
| Any other sample | C5, the sample's own pitch |
| Any other synth | C5 |

On PERC and MIDI the name picks the sound, whichever row it's on:

| Name | PERC: sound | PERC: accent sound | MIDI: note | MIDI: drum | MIDI: note number sent |
|---|---|---|---|---|---|
| KD Kick | C5 Kick | C#5 | C3 | Kick | 36 |
| SN Snare | D5 Snare | D#5 | D3 | Snare | 38 |
| CP Clap | A#5 Perc | B5 | D#3 | Clap | 39 |
| RS Rimshot | B5 Perc | -- | C#3 | Rimshot | 37 |
| CH Closed hat | E5 Closed hat | F5 | F#3 | Closed hat | 42 |
| OH Open hat | F#5 Open hat | G5 | A#3 | Open hat | 46 |
| LT Low tom | C4 | -- | A3 | Low tom | 45 |
| MT Mid tom | A4 | -- | B3 | Low mid tom | 47 |
| HT High tom | C6 Tom | -- | D4 | High tom | 50 |
| CY Crash | G#5 Cymbal | A5 | C#4 | Crash | 49 |
| RD Ride | A5 Cymbal | -- | D#4 | Ride | 51 |
| CB Cowbell | B5 Perc | -- | G#4 | Cowbell | 56 |
| SH Shaker | A#5 Perc | -- | A#5 | Maracas | 70 |
| PC Perc | A#5 Perc | B5 | D#6 | Claves | 75 |

- The MIDI notes follow the General MIDI drum map. They're shown for **Config → MIDI → Middle C** at its default,
  **C-5**. With another setting the note names move by octaves, and the number sent stays the same. If your drum machine
  uses other notes, set each row's **Sound**.
- PERC has no clap, rimshot, cowbell or shaker of its own, so those rows share its Perc sound.
- MIDI, samples and other synths have no accent sound at first (**--**).

A new project's kit has these rows, all on **Auto** tracks: 1 KD, 2 SN, 3 CP, 4 RS, 5 CH, 6 OH, 7 RD, 8 SH.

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
- With **--**, an accent plays the row's own sound, louder. That's the default on samples and MIDI. A synth or
  a MIDI instrument gets V 100. A sample gets as much over its own **Volume** as you set in
  [Sample accent](#sample-accent-how-loud).
- Accent sounds are saved with the kit.

![The Kit page with the Sound button held: the notes of Synth 1, each with its PERC voice](img/trtot-sound.svg)

*Sound held on a PERC row: the notes, each with the drum it plays. Each drum has two notes.*

![The Kit page with the Instrument button held: CE's instrument list](img/trtot-instruments.svg)

*Instrument held: CE's instrument list.*

### Sample accent: how loud

**Config → Project Settings → TR T0T → Sample accent** sets how loud an accent is on a sample whose row has no
accent sound.

![Config, Project Settings, TR T0T: Sample accent, 60 (4.80 dB)](img/trtot-setting.svg)

*Config → Project Settings → TR T0T. Marked: the group and its setting.*

![Sample accent open: what it does, and the list on 60 (4.80 dB)](img/trtot-setting-open.svg)

*Sample accent, open. Marked: its description and list.*

- The range is **50 (0.00 dB)** to **100 (24.00 dB)**; the default is **60 (4.80 dB)**. The number is the V an
  accent gets on a sample whose Volume is at the default, 0.00 dB. The dB are how far the accent is over a hit at
  100.
- A sample set louder or quieter moves the accent's V by as much. At the default 60, a sample at +12.00 dB
  (V 75) gets accents at V 85. V stops at 100.
- At 50, an accent is as loud as a hit at 100.
- It's saved with the project. Synths, MIDI and rows with an accent sound don't use it.
- A change is heard the next time you open TR T0T. Notes already filled stay as they are.

### Tracks 9-16

Tracks 9-16 play only synth and MIDI instruments. A row on a sample doesn't go there: with Auto it takes
the next track from 1 to 8, and if there's none left, it isn't filled. **Plays on** says so in yellow, and
so does the line at the top right, on yellow.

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
  Delete asks first; **Cancel** and **Delete** are the last two buttons. If the card can't be read or written,
  the page says **Load failed** or **Save failed**.

![The delete question: Do you want to delete file: "MIDI 909"?](img/trtot-delete.svg)

*Delete asks first. Marked: the name and the two buttons.*

A kit remembers instrument numbers (Synth 1, sample 12, MIDI 10) and each row's sounds and accent sounds,
not the samples in those slots. In another project, a loaded kit plays whatever is in those slots there.

## After Fill

![After Fill with Own tracks, in the Volume view: KD, SN, CH and OH on tracks 1-4](img/trtot-after-own.svg)

*Layout **Own tracks**, in the Volume view: the kick, snare, closed hat and open hat on tracks 1-4. The hats
at velocity 70 show V 70; hits at 100 leave V empty, so the instrument's own level plays.*

How a velocity is written as V:

- **100**: no V, so the instrument plays at its own level.
- **A synth**: V is the velocity. Velocity 70 writes V 70.
- **MIDI**: V is the velocity's share of the instrument's own velocity, so a lower velocity is always quieter than 100.
  At the default 127, velocity 70 writes V 70. With the instrument's velocity at 64, it writes V 35.
- **A sample**: V follows the sample's **Volume** on its Instrument page, so a lower velocity is always quieter
  than 100. Each point of velocity below 100 is 0.24 dB under the sample's Volume. At the default 0.00 dB that
  is half the velocity: 70 writes V 35 (-7.2 dB), 50 writes V 25. A sample set to +12.00 dB writes V 60 for 70,
  still 7.2 dB under its own level. The quietest V is 1 (-24 dB).
- **An accent with no accent sound**: V 100 on a synth or MIDI; on a sample, over its Volume by
  [Sample accent](#sample-accent-how-loud).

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

There are 59. Each one comes from a published drum-programming page; the plan lists them. All play at Speed Normal.
[How to read the beats](#how-to-read-the-beats) says what the letters in them mean. Rows the kit doesn't have aren't
loaded: add a row with that Name on the Kit page first, then pick the beat again.

**Beats with FX:** some beats come with step FX in **Fx 2**, listed under their grid. You can change or clear them like any
step's FX.

![The Steps page on Trap 1: CH's steps 29 and 31 have an R at the top, and Fx 2 reads R 2](img/trtot-rolls.svg)

*Trap 1, rows 5-8, steps 17-32. An **R** at the top of a step is a Roll. The cursor is on CH step 29, and Fx 2 shows it:
**R 2**, two notes in the step. Marked: the page.*

- **Roll** (R): the hit repeats until the next hit on its track. **V** before the number: each one louder.
- **Micro-move** (m): the hit is late, for a triplet feel or a loose snare.
- **Gate Length** (q): how long the hit rings, as a percentage of a step. You hear it on a sound that stops when its note
  does.

These FX count in steps of the pattern. At a Speed other than Normal, a Roll still repeats as fast, and goes on until the next
hit, so it has more notes; a late hit is as late as at Normal. On Triplet and Half trip, a beat's Micro-move takes the place
of the one that puts the hit on the triplet. So these beats are best at Normal.

**On older firmware:** a project on one of the beats new in TR T0T 1.2 shows Beat **Custom** on 1.0 and 1.1. Its steps and FX
are all there.

**Two beats of 1.0 and 1.1 are gone:** **Half-time** was Rock 1 at Speed **Half**, and the old **Rock 2** was Rock 1 with one more
kick. A project on one of them shows **Custom** and keeps its steps. **Rock 2** is another beat now.

### How to read the beats

Each line is one drum, by its [Name on the Kit page](#kit-which-sound-each-row-plays), and each character is one step:

| Mark | What it is | Velocity |
|---|---|---|
| `X` | A loud hit | 100 |
| `x` | A normal hit | 70 |
| `g` | A ghost note: a very quiet hit, often between the main ones | 40 |
| `-` | No hit | |

A space splits a beat of more than 16 steps into groups of 16. None of the hits is an accent; you can add accents yourself
on the [Steps page](#steps-the-drum-machine).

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

**90s house** (16 steps)

```
KD  X---x---X---x---
CP  ----X-------X---
OH  --x---x---x---x-
RD  x-x-x-x-x-xx-x-g
LT  ---X--x-------X-
MT  ---------x---X-X
HT  ----------X-----
```

**Jackin** (32 steps)

```
KD  X---X---X---X--- X---X---X---X---
SN  x---x---x------- x---x---x-------
CP  -X--X---X---X--- --X-X---X-X-----
OH  --x---x---x---x- --x---x---x---x-
SH  ----------x---X- ----------x---X-
```

**Deep hse** (64 steps)

```
KD  X---X---X---X--- X---X---X---X--- X---X---X---X--- X---X---X---X---
SN  ----X-------Xx-- ---xX-xx----X--X ----X-------Xx-- ---xX-xx----X-XX
CH  ---x-gx--gxxggx- --gx-gx--gxx-gx- --gx-gx--gxxggx- --gx-gx--gxx-gx-
RD  --x---x---x---x- --x---x---x---x- --x---x---x---x- --x---x---x---x-
```

**Disco** (32 steps)

```
KD  X---X---X---X--- X---X---X---X---
SN  ----X-------X--- ----X------gX---
CH  X-xgX-xgX-xgX-xg X-xgX-xgX-xgX-xg
OH  --------------x- ----------------
SH  ----x-------x--- ----x-------x---
```

**Tech hse** (16 steps)

```
KD  X---X---X---X---
CP  ----X-------X---
SN  -------g--------
CH  --x---x---x---x-
RD  x---x---x---x---
```

**Tech hse2** (16 steps)

```
KD  X---X---X---X---
SN  ----X-------X--X
CH  --x--gx---x---x-
RD  ---------xxx--x-
```

CH is a bit under half a step late on step 6 (**m 40**).

**Minimal** (32 steps)

```
KD  X---X---X---X--- X---X---X---X---
CP  ----X-------X--- ----X-------X---
SN  ----x-------x--- ----x-------x---
CH  --x---x---x---x- --x---x---x---x-
SH  -----x--------xx -----x--------xx
```

**Minimal 2** (16 steps)

```
KD  X---X---X---X-X-
CH  --x-------------
RD  -----------x--x-
HT  --------------x-
MT  ---------------x
```

**Detroit** (16 steps)

```
KD  X---X---X---X---
SN  ----X------XX--X
RS  --xx--x--x-x--xx
CH  X--xXx--Xx--X--x
OH  --x---x---x---x-
```

**Thumping** (32 steps)

```
KD  X---X---X---X--- X---X---X---X---
SN  --x---x----x-x-x --x---x----x-x-x
CH  xxXxxxXxxxXxxxXx xxXxxxXxxxXxxxXx
RD  x---x---x---x--- x---x---x---x---
LT  --------------x- --------------x-
SH  x-x------------- x-x-------------
```

**Techno 1** (32 steps)

```
KD  X---X---X---X--- X---X---X---X---
CP  ------------X--- ------------X---
OH  x-xx--xx--x----- --xx--xx--x--xxx
```

OH has Gate Length: 1, 8, 24 and 30 at 30, 3 and 19 at 40, 4 and 20 at 60, 7 and 23 at 65, 31 at 75, 32 at 50.

**Techno 2** (16 steps)

```
KD  X---X---X---X---
SN  ----X-------X---
CP  ------------X---
RS  --x------------x
CH  gxgggxXggxXggxXg
OH  --x---x---x---x-
RD  g-x-g-x-g-x-g-x-
MT  -----X----------
```

**Techno 3** (16 steps)

```
KD  X---X---X---X---
SN  ---X------X-----
CP  ---X--X-----X---
RS  -x----x--------x
CH  xxgxxgxxgxxgxxgx
RD  x-x-x-x-x-x-x-x-
LT  ------X-------X-
MT  ------------X---
```

**Techno 4** (16 steps)

```
KD  X---X---X---X---
SN  ------------X---
CP  ------------X---
OH  --x---x---x---x-
LT  XxXXxX----------
MT  -------X-XX-----
```

**Techno 5** (16 steps)

```
KD  X---X---X---X---
SN  ----X-------X---
CP  X---X---X---X---
CH  xx--x---xx--x---
OH  --x---x---x---x-
RD  X-x-X-x-X-x-X-x-
MT  --------------XX
```

**Techno 6** (16 steps)

```
KD  X---X---X---X---
SN  ------------X---
CP  --X---------X---
SH  xxXxxXxxXxxXxxXX
```

**Dub tech** (32 steps)

```
KD  X---X---X---X--- X---X---X---X---
CP  ----X-------X--- ----X-------X---
OH  --x---x---x---x- --x---x-------xx
LT  ---X----X-----XX ---X----X-X----X
```

OH has Gate Length: 11 at 50, 15, 31 and 32 at 40, 19 at 55. LT is two thirds of a step late on steps 9 and 25 (**m 63**).

**Rumble** (16 steps)

```
KD  Xgg-Xgg-Xgg-Xgg-
OH  --x---x---x---x-
```

KD is a third of a step late on steps 2, 6, 10 and 14 (**m 31**).

**Glitchy** (64 steps)

```
KD  XggXXggXXggXXggX XggXXggXXggXXggX XggXXggXXggXXggX XggXXggXXggXXggX
SN  ----X-------X--- ----X-------X--- ----X-------X--- ----X-------X---
CP  ---------------- ----------X-xX-X ---------------- ----------X-xX-X
OH  --x---x---x---x- --x---x---x---x- --x---x---x---x- --x---x---x---x-
LT  -------------XXX -------------XXX -------------XXX -------------XXX
```

KD is a third of a step late on steps 2, 6, 10, 14, 18, 22, 26, 30, 34, 38, 42, 46, 50, 54, 58 and 62 (**m 31**).

**Trance** (16 steps)

```
KD  X---X---X---X---
SN  ----X-------X---
CH  Xxxx-xxxXxxx-xxx
OH  ----x-------x---
RD  --x---x---x---x-
MT  ----X----X-X--X-
```

**Eurodance** (16 steps)

```
KD  X---X---X---X---
CP  ----X-------X---
RS  xgxgxgxgxgxgxgxg
CH  xx-xxx-xxx-xxx-x
OH  --x---x---x---x-
```

**Synthwave** (32 steps)

```
KD  X---X---X---X--- X---X---X---X---
SN  ----X-------X--- ----X-----X-X-X-
CH  x-x-x-x-x-x-x-x- x-x-x-x-x-------
LT  ---------------- ----------X-X-X-
RS  ---------------- ----------x---x-
```

### Hip hop / trap

**Boom bap** (16 steps)

```
KD  X-x---X---X-----
SN  ----X-------X---
CH  x-x-x-xxx-x-x-x-
```

**Boom bap2** (64 steps)

```
KD  X--X------------ XX-X------X---X- X--X------------ Xx-x------X---X-
SN  ----X-------X--- ----X-------X--- ----X-------X--- ----X-------X---
CH  x-g-x-g-x-g-x--- x-g-x-g-x-x-x--- x-g-x-g-x-g-x--- x-g-x-g-x-x-x---
OH  --------------x- --------------x- --------------x- --------------x-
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

**Drunk** (64 steps)

```
KD  X-----X---X----- X-X---X--------- X-----X--------- X-X---X---------
SN  ---X-------X---- ---X-------X---- ---X--------X--- ----X-------X---
CH  x-x-x-x-x-g-x--- x-x-x-g-x-g-x--- x-g-x-g-x-g-x--- x-x-x-g-x-g-x---
OH  --------------x- --------------x- --------------x- --------------x-
```

SN is about three quarters of a step late on steps 4, 12, 20, 28 and 36 (**m 72**).

**Funk hats** (64 steps)

```
KD  X--X---X-xX--X-x X--X---X-xX--X-x X-X----X-xX--X-x X--X---X-xX--X-x
SN  ----X-------X--- ----X-------X--- ----X-------X--- ----X-------X---
CH  xgxgxgxgxgxgxgxg xxxgxgxgxgxgxgxg xgxgxgxgxgxgxgxg xgxgxgxgxgxgxgxg
```

**Trap 1** (32 steps)

```
KD  X-------------X- --X-------------
CP  --------X------- --------X-------
CH  x-x-x-x-x-x-x-x- x-x-x-x-x-x-xxxx
```

CH rolls on steps 29 and 31 (2 notes: **R 2**).

**Trap 2** (32 steps)

```
KD  X-----------X--- ----X-----------
CP  --------X------- --------X-------
SN  ---------------- ------------X-X-
CH  x-x-x-xxx-x-x-x- x-x-x-xxx-x-x-x-
```

CH rolls on steps 7 and 23 (2 notes: **R 2**).

**Trap 3** (128 steps)

```
KD  X-----X-----X--- --X-X-------X--- X-----X---x-X--- --x-X-------X---
SN  --------X------- --------X------- --------X------- --------X-------
CH  x-g-x-g-x-g-x-g- x-x-g-g-x-ggxggg x-g-x-g-x-g-x-g- x-g-x-g-x-ggg-gg

KD  X-----X-----X--- ----X-------X--- X-----X-----X--- ----X-------x---
SN  --------X------- --X-----X------- --------X------- --X-----X-------
CH  x-x-x-g-x-g-x-g- x-x-g-g-x-ggxgxg x-g-x-g-x-g-x-g- x-g-x-g-x-ggg-gg
```

CH rolls on steps 59, 60, 63, 64, 123, 124, 127 and 128 (2 notes: **R 2**).

**Trap 4** (64 steps)

```
KD  X-----X-----X--- ----X-------X--- X-----X-----X--- X-----X-----X---
SN  --------X------- --------X------- --------X------- --------X-------
OH  ----x-------x--- ----x-------x--- ----x-------x--- ----x-------x---
CH  xxx---x-x-x--xx- x-x---x-xxx--xx- x-x---x-x-x--xx- xxx---x-xxx--xx-
```

CH is a third of a step late on steps 14, 26, 30, 58 and 62 (**m 31**). CH is two thirds of a step late on steps 15, 27, 31, 59 and 63 (**m 65**).

**UK drill** (32 steps)

```
KD  X--------------- ----X-X-X-------
SN  --------X------- --X---------X---
CH  x--x--x-x--xxgxg x--x--x-x--x--x-
SH  x--x--xxx--x--x- xx-x--x-x--x--x-
OH  --x--x---------- --x-------------
```

CH rolls on step 16 (3 notes, getting louder: **RV 3**).

**Miami** (32 steps)

```
KD  X-----X--------- X-----X---X--X--
SN  ----X-------X--- ----X-------X---
CP  ----X-------X--- ----X-------X---
CH  x-xxx-xxx-xxx-xx x-xxx-xxx-xx--xx
OH  -x-------------- ------------x---
SH  x-x---x-x-x---x- x-x---x-x-xx--x-
```

### Electro / garage / DnB

**Electro** (32 steps)

```
KD  X-----X---X----- X-----X---X-----
SN  ----X-------X--- ----X-------X--X
CH  XxXxXxXxXxXxXxXx XxXxXxXxXxXxXxXx
RS  ---------------- -----------x-x--
```

CH rolls on step 16 (2 notes: **R 2**).

**UK broken** (32 steps)

```
KD  X---------X----- X---------X-----
RS  ----X--x----X--- ----X--x--------
SN  ---------------- ---------------x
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

**Dubstep** (128 steps)

```
KD  X-----X-----X--- --x-X-------X--- X-----X-----X--- --x-X-------X---
SN  --------X------- --------X------- --------X------- --------X-------
CH  ----x---x---x--- x---x---x-gxxxxg x---x---x---x--- x---x---x-gxx-gg
CY  X--------------- ---------------- ---------------- ----------------

KD  X-----X-----X--- --x-X-------X--- X-----X-----X--- --x-X-----x-X-X-
SN  --------X------- --------X------- --------X------- --------X-------
CH  x---x---x---x--- x---x---x-xxxgxx x---x---x---x--- x---x---x---x---
CY  ---------------- ---------------- ---------------- ----------------
```

CH is half a step late on steps 59 and 63 (**m 48**). CH is a quarter of a step late on steps 60 and 64 (**m 23**).

**DnB half** (16 steps)

```
KD  X---------X-----
SN  --------X-------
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

**Amen** (64 steps)

```
KD  X-X-------xX---- X-X-------xX---- X-X-------X----- --XX------X-----
SN  ----X--x-x--X--x ----X--x-x--X--x ----X--x-x----X- -x--X--x-x----X-
RD  X-X-X-X-X-X-X-X- X-X-X-X-X-X-X-X- X-X-X-X-X-X-X-X- X-X-X-X-X---X-X-
CY  ---------------- ---------------- ---------------- ----------X-----
```

### Rock / funk / Latin

**Rock 1** (16 steps)

```
KD  X-------X-------
SN  ----X-------X---
CH  x-x-x-x-x-x-x-x-
```

**Rock 2** (16 steps)

```
KD  X-X-----X-X-----
SN  ----X-------X---
CH  g-x-g-x-g-x-g-x-
```

**Rock 3** (16 steps)

```
KD  X---------X-----
SN  ----X-------X---
CH  g-x-g-x-g-x-g-x-
```

**Rock 4** (16 steps)

```
KD  X-X-----X-X-----
SN  ----X--X----X---
CH  g-x-g-x-g-x-g-x-
```

**Rock 5** (16 steps)

```
KD  X-X-----X-XX----
SN  ----X--X-X--X--X
CH  g-x-g-x-g-x-g-x-
```

**Rock 6** (16 steps)

```
KD  XX-----X--XX----
SN  ----X----X--X---
CH  x-x-x-x-x-x-x-x-
```

**Funk** (16 steps)

```
KD  X-X-------X-----
SN  ----X--g-g--X---
CH  x-x-x-xxxxx-x---
OH  --------------x-
```

**Reggaeton** (16 steps)

```
KD  X---X---X---X---
SN  ---X--X--x-X--X-
CP  ---X------------
CH  x---x---x---x---
SH  ggxxggxxggxxggxx
```

**Bossa** (32 steps)

```
KD  X-----x-X-----x- X-----x-X-----x-
RS  X-----X-----X--- ----X-----X-----
CH  x-x-x-x-x-x-x-x- x-x-x-x-x-x-x-x-
```

**Son 3-2** (16 steps)

```
RS  X--X--X---X-X---
```

**Rumba** (16 steps)

```
RS  X--X---X--X-X---
```

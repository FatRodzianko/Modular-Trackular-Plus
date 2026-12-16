# Arp Fill

**Arp Fill** writes an arpeggio into a track's steps: the notes of a chord, or of a chord
progression, one after another, in a key and scale, with the timing, rhythm, gate and velocity you
set. It sits next to CE's **Fill** and works like it: open it, set its columns with the buttons
under the screen and the jog wheel, then press **Fill**. **Undo** takes the whole fill back.

While Arp Fill is open, the track already holds the arp, so press **Play** and change the settings
as you listen. **Cancel** puts the steps back as they were.

- Turn it on in **Project Settings → Mods → Arp Fill** (for new projects: **Config → Mods**).
- Off: the button isn't there. Notes that Arp Fill wrote stay; they are ordinary notes.

The pictures are drawn at the screen's 800 × 480 from the firmware's layout. The dashed blue outline
marks what the mod adds. The font is close to the unit's, not the same.

## Open Arp Fill

1. Turn edit mode on with **Rec**. Arp Fill only works in edit mode, as Fill does.
2. Put the cursor on the track. To fill only some steps, or several tracks, select them: hold
   **Shift** and move the cursor. With no selection, Arp Fill takes the cursor's whole track.
3. Press **More** until the third page of buttons shows. The dots under More show the page.
4. Press **Arp Fill**.

It doesn't open while the title says **Pattern PERF**. That shows after you leave Performance mode with
the pattern playing, until the pattern ends.

![The Pattern screen with page 3 of the bottom bar: Pattern Name, Track Name, Humanize, Copy to New, Trk Len, Visual and Arp Fill, with Arp Fill marked](img/arpfill-button.svg)

*Page 3 of the bottom bar. Marked: the Arp Fill button. Its place depends on which mods are on: here
Humanize, Copy to New, Track Length and Visualizer are on too, and Arp Fill takes the last free
button.*

Arp Fill opens on the page you used last. It has seven pages: Notes, Timing, Chords, Chord Arp,
Rhythm, Library and Pattern. **More** goes to the next one. On every page:

- **More** goes to the next page; hold **Shift** and press **More** to go back a page. Both go
  round: More on Pattern goes to Notes, and Shift + More on Notes goes to Pattern.
- Press the button under a column to select it (the red frame), then turn the jog wheel to change
  it. Pressing the same button again also goes one step on, and from the last choice back to the
  first, as in Fill. Left and Right move between columns.
- **Add**, **Save** and **Delete** are buttons: they act when you press them, and the red frame stays
  on the column you were on.
- A name too long for its column is cut off under it. In the lists, a long name scrolls while it's
  selected; the Library shows the first 20 characters of the others.
- **Cancel** closes Arp Fill and puts the steps back as they were.
- **Fill** closes Arp Fill and keeps the arp.
- **Play** starts and stops the pattern as usual. **Note**, **Instrument**, **FX1**, **FX2** and
  **Rec** do nothing while Arp Fill is open. **Pattern** does nothing either, unless PNEM QoL's
  8-track view is on: then it switches that view on and off, as it does in the pattern.
- The buttons for CE's other screens (**Instrument Parameters**, **Sample Loader**, **Song** and so
  on) work: they close Arp Fill as Cancel does, then open their screen.

Your settings stay as you left them, and are saved with the project. Progressions and rhythms you
save in the [Library](#library-save-for-every-project) can be used in every project.

## Notes: the key, the chords and the order

![Arp Fill's Notes page: Root A3, Scale Minor, Chords Verse selected, Octaves 1, Order Up-Down](img/arpfill-notes.svg)

*The Notes page. Marked: the page. The Chords column is selected, on **Verse**, a progression saved
in the Library. The examples on this page are made up.*

- **Root**: the key's root note and the octave the arp starts in, such as **A3**. With Root selected,
  a pad sets it.
- **Scale**: the key's scale. It's CE's scale list, the same as Project Settings' Scale.
- **Chords**: the chord progression. The list starts with **Custom**, then common progressions,
  then the ones you saved in the Library, by their names. The common ones are written as the scale
  degrees they use: **1-5-6-4** is the chords on the 1st, 5th, 6th and 4th notes of the scale, one
  bar each. **1** is one chord, on the root. **Canon** is the 8-chord progression 1-5-6-3-4-1-4-5,
  and **Blues 12** the 12-bar blues. Each chord is built from the scale, so the same progression
  sounds major in Major and minor in Minor.
  Picking one copies it into the project, ready to change on the
  [Chords](#chords-your-own-progression) page. Once you change it, Chords shows **Custom**.
- **Octaves**: how many octaves the arp climbs, 1 to 4.
- **Order**: the order the chord's notes play in. **Up**, **Down**, **Up-Down** and **Down-Up**
  (the top and bottom notes play once at each turn), **Converge** (lowest, highest, then inward),
  **Diverge** (Converge played backward: from the middle outward) and **Random**. Every chord plays in this order unless you give it its
  own on the [Chord Arp](#chord-arp-each-chords-order-add-and-delete) page.

## Timing: the speed, the length of each note and the rhythm

![Arp Fill's Timing page: Time 1/16 selected, Gate 50%, Velocity 80, Rhythm Straight, Place Exact](img/arpfill-timing.svg)

*The Timing page. Marked: the page. Time is selected, on 1/16.*

- **Time**: how often a note plays. The first part of the list is note lengths: **1/16** is every
  step, **1/8** every 2 steps, **3/16** every 3, **3/8** every 6, and so on up to **1/1**, one note
  a bar. **1/12**, **1/6** and **1/3** are triplets; **3/32** is a dotted 1/16.
  The second part is notes per bar: **5/bar** plays 5 evenly spaced notes in each bar, from
  **1/bar** to **16/bar**.

![Arp Fill's Timing page with Time on 5/bar, from the list's notes-per-bar part](img/arpfill-perbar.svg)

*The Time list on 5/bar. A bar is the metronome's bar (16 steps at its 4/4), unless Bar length is
set (see [Config settings](#config-settings)).*

If you prefer note names for triplets and dotted notes, set **Time names** to **Triplet, dotted**
(see [Config settings](#config-settings)). The same list then reads **1/8T** for 1/12, **1/4T** for
1/6, **1/2T** for 1/3, and **1/16D**, **1/8D**, **1/4D** and **1/2D** for 3/32, 3/16, 3/8 and 3/4.
5/16 has no note name and stays 5/16.

![Arp Fill's Timing page with Time names set to Triplet, dotted: Time 1/8D selected](img/arpfill-tnames.svg)

*The Time list with Time names set to Triplet, dotted. 1/8D (a dotted 1/8, every 3 steps) is
selected.*

- **Gate**: how long each note sounds, as a share of the time to the next note: **5%** to **100%**,
  or **Hold**, which keeps each note until the next one plays, through rests.
- **Velocity**: the notes' velocity (MIDI and synth instruments) or volume (sample instruments), 1
  to 100, written in the `V` column. **Inst** leaves `V` empty, so the instrument's own velocity or
  volume plays.
- **Rhythm**: which notes play, rest or hold on. **Straight** plays every note. **Custom** is your
  own (see [Rhythm](#rhythm-your-own-rhythm)); then come the ready-made rhythms, and the ones you
  saved in the Library.
- **Place**: where a note that falls between two steps goes. **Exact** puts it on the step before
  and delays it with Micro-move (`m`), so 5/bar or 1/12 play evenly. **Snap** moves it to the nearest
  step and writes no `m`.

## Chords: your own progression

![Arp Fill's Chords page: four chords of 16, 8, 8 and 32 steps; chord 2 selected: VI, Triad, 1st inversion, 8 steps](img/arpfill-chords.svg)

*The Chords page. Each box is one chord: its number (top left), how many steps it lasts (top right),
its name in the scale, and its notes. Chord 4's box also shows its own order and the note it starts
on (see Chord Arp). Here chord 2 is selected: degree 6 of A minor, VI, a Triad in its 1st inversion,
8 steps. Marked: the page.*

A progression has 1 to 8 chords. The Chords page sets what each chord is:

- **Chord**: which chord to edit. The selected chord's box is outlined.
- **Degree**: the scale note the chord is built on, 1 to 7, shown with its name in the scale (**vi**
  is minor, **VI** major, **iio** diminished). If you change to a scale with fewer notes, a chord on a
  higher degree keeps it and counts on from the next octave: the 6th of a 5-note scale is its root, an
  octave up.
- **Type**: **Triad**, **7th**, **9th**, **6th**, **Sus2**, **Sus4** and **Power** are built from
  the scale. The rest of the list are CE's MIDI Chord shapes, by their FX value (` 47` is a major
  triad): those keep their shape whatever the scale.
- **Inversion**: **Root**, **1st**, **2nd** or **3rd** (a 3rd inversion needs 4 notes). An inversion
  puts a higher chord note at the bottom, as CE's MIDI Chord FX does: the chord then ends on its root.
- **Steps**: how long the chord lasts, 1 to 128 steps. A new chord lasts one bar.

The chords play one after another. If they add up to fewer steps than you fill, the progression
starts again; if they add up to more, it stops where the fill ends. In the picture the chords last
16, 8, 8 and 32 steps, so they fill 64 steps exactly.

## Chord Arp: each chord's order, Add and Delete

![Arp Fill's Chord Arp page: chord 4 of 4 selected, Order Down, Start G4](img/arpfill-chordarp.svg)

*The Chord Arp page. Chord 4 is selected: G B D, set to play **Down**, starting on its 2nd note,
**G4**. Its box shows "Down G4". Marked: the page.*

- **Chord**: which chord to change, as on the Chords page.
- **Order**: the order this chord's notes play in. **Same** follows the Notes page's Order; the
  others are the same orders as there.
- **Start**: the note the chord starts on, from the chord's notes in its order. In the picture, Down
  plays B4, G4, D4; Start on **2 G4** plays G4, D4, B4, G4, ... With Random, the first note is the
  Start note and the rest are random. Changing Order puts Start back on the first note.
- **Add**: puts a copy of the selected chord after it, and selects the copy. Up to 8 chords.
- **Delete**: removes the selected chord. A progression keeps at least 1 chord. The Tracker's
  **Delete** button does the same.

Each chord starts its order again when it begins, from its Start note.

## Rhythm: your own rhythm

![Arp Fill's Rhythm page: a 16-step Custom rhythm of hits, rests and ties; step 5 selected, Level 100%, Instr MIDI 2](img/arpfill-rhythm.svg)

*The Rhythm page. Each box is one note of the arp. A bar is a note that plays, as loud as its
height; a dot at the bottom is a rest; a gray bar at the bottom is a tie. Steps 5 and 9 play instrument M02 (MIDI 2), shown
under their numbers; the others use the fill's instrument. Step 5 is selected, with Instr chosen.
Marked: the page.*

The Rhythm page edits the project's rhythm. If you picked a ready-made or saved rhythm, your change
starts from it, and Rhythm then shows **Custom**.

- **Rhythm**: which rhythm the arp uses, the same list as on the Timing page.
- **Length**: how many notes the rhythm has before it repeats, 1 to 32.
- **Step**: which of them to edit.
- **Level**: **Rest** (no note), **10%** to **100%** of Velocity, or **Tie** (the note before holds on
  through this one).
- **Instr**: the instrument of this step's note. **Default** uses the fill's instrument (see
  [What Fill writes](#what-fill-writes)); pick any instrument to change it for this step only. A step
  with its own instrument shows the instrument's number under it. On tracks 9 to 16, a sample
  instrument can't play, so those steps use the fill's instrument there.

A rest or a tie still uses up its note of the arp: the order keeps its place, and the rhythm only
chooses which notes sound. To have every note of the order play instead, set **Rests and ties** to
**Move note** (see [Config settings](#config-settings)).

## Library: save for every project

![Arp Fill's Library page: the progressions Chorus A and Verse, the rhythm Funk 1](img/arpfill-library.svg)

*The Library page, with two saved progressions and one saved rhythm. The names are made up. Marked:
the page.*

The Library keeps progressions and rhythms on the SD card, so every project can use them. Saved
ones appear at the end of the Chords list (Notes page) and the Rhythm list (Timing page).

- **Chords**: the progressions saved on the card.
- **Save** (next to Chords): saves the project's progression. Type a name with the keyboard, as for
  a pattern name. A name can have up to 32 characters, as a project's can. To replace a saved one,
  select it first and keep its name: Arp Fill asks before it replaces it. Capitals don't make a name
  different: **verse** replaces **Verse**, after asking.
- **Rhythms** and its **Save**: the same, for the rhythm.
- **Delete**: deletes the selected name in the list with the red frame from the card, after asking.
  To delete a rhythm, select Rhythms first. The Tracker's **Delete** button does the same. Projects
  that used it keep their own copy.

Up to 64 of each are listed. They're kept in the card's `Mods/Arp Fill` folder. The Library can't be
used while the card is connected to a computer as USB storage.

## Pattern: see and hear it

![Arp Fill's Pattern page while the pattern plays: the arp in track 1, with Root, Chords, Time, Gate and Order on the bottom bar](img/arpfill-pattern.svg)

*The Pattern page, playing. The arp is in track 1: the Verse progression in A minor, 1/16, Up-Down,
Gate 50% written as Gate Length (`q 52`) in FX 1. Marked with dashes: the arp's steps, the bottom
bar and the title. The solid blue line round the page, under the title bar, is Arp Fill's own.*

The Pattern page shows the pattern with the arp in it, and five of the settings: **Root**,
**Chords**, **Time**, **Gate** and **Order**. Change them here while the pattern plays. The blue line
round the page and **Arp Fill** at the top right show that Arp Fill is still open: **Fill** keeps
the arp, **Cancel** puts the track back.

## What Fill writes

![After Fill with Time 5/bar, in the Micro-move view: notes on steps 1, 4, 7, 10 and 13 with m values, OFF steps between](img/arpfill-after.svg)

*After Fill, with Root C4, Major, Chords 1, Time 5/bar, Gate 50%, Velocity 80, in CE's Micro-move
and Volume view (press **Note** on the note column). Marked: the filled track. Five notes in 16
steps: each one sits on the step before its place, with an `m` that delays it, and an OFF, also
delayed, ends it at 50%.*

For each step it fills, Arp Fill writes:

| Column | What it writes |
|---|---|
| Note | the arp's note, or OFF where a note's gate ends on a later step |
| Instrument | the rhythm step's Instr if it has one; else the instrument of the first note it replaces on that track; on an empty track, the instrument you used last, as Fill does |
| `m` (Micro-move) | the delay of a note or OFF that falls between steps, with Place Exact |
| `V` (Volume) | Velocity times the rhythm's Level; with Inst, empty at 100% and the Level itself below it |
| FX | both FX are replaced: a Gate Length FX (`q`) in FX 1 where a note ends before the next step, otherwise nothing; FX 2 is left empty |

Steps it fills but has no note or OFF for are left empty. They keep their other FX, apart from Gate
Length, Micro-move and Volume FX, which it removes since they would change its notes.

- It fills each track only up to that track's own length, with
  [Variable Track Length](tracklength.md) on.
- With several tracks selected, each gets the same arp, on its own instrument.
- On a MIDI or synth instrument `V` is velocity; on a sample instrument it is volume. On a Slice
  instrument the notes choose slices.

## Config settings

![Config, Project Settings, Arp Fill: Bar length Metronome, Rests and ties Mute note](img/arpfill-bar.svg)

*Config → Project Settings → Arp Fill. Marked: the group and its settings.*

- **Bar length**: the bar that **N/bar** and a new chord's Steps use. **Metronome** (the default)
  is the metronome's bar: 16 steps at 4/4, 12 at 3/4. Or set 1 to 64 steps, for this project only.
- **Rests and ties**: what a rest or a tie does to the order. **Mute note** (the default): it uses
  up its note, and the order goes on past it. **Move note**: the next note that plays takes it, so
  every note of the order plays. With C E G going up and the rhythm play, rest, play, play: Mute
  note plays C, G, C; Move note plays C, E, G. For this project only; it changes the next fill, not
  notes already written.

![Config, Mods, Arp Fill: Arp Fill On, Time names Fractions](img/arpfill-names.svg)

*Config → Mods → Arp Fill. Marked: the group and its settings.*

- **Arp Fill**: On turns Arp Fill on for new projects.
- **Time names**: **Fractions** (1/12, 3/16) or **Triplet, dotted** (1/8T, 1/8D), for the whole
  unit. It changes only how the Time list reads.

## Settings

All of them are on Arp Fill's pages and saved with the project, as are its progression and rhythm.

| Page | Setting | Range | Default |
|---|---|---|---|
| Notes | Root | C0 to G10 | the project's root note, octave 4 |
| Notes | Scale | CE's scales | the project's scale |
| Notes | Chords | Custom, 13 ready-made, saved ones | 1 |
| Notes | Octaves | 1 to 4 | 1 |
| Notes | Order | Up, Down, Up-Down, Down-Up, Converge, Diverge, Random | Up |
| Timing | Time | 1/16 to 1/1, 1/bar to 16/bar | 1/16 |
| Timing | Gate | 5% to 100%, Hold | 50% |
| Timing | Velocity | Inst, 1 to 100 | Inst |
| Timing | Rhythm | Custom, 12 ready-made, saved ones | Straight |
| Timing | Place | Exact, Snap | Exact |
| Chords | 1 to 8 chords; each chord's Degree, Type, Inversion, Steps | 1 to 7; as above; 1 to 128 | one chord: degree 1, Triad, Root, one bar |
| Chord Arp | each chord's Order, Start | Same and the seven orders; its notes | Same, the first note |
| Rhythm | Length, each step's Level and Instr | 1 to 32; Rest, 10% to 100%, Tie; Default or any instrument | Straight |
| Project Settings | Bar length | Metronome, 1 to 64 steps | Metronome |
| Project Settings | Rests and ties | Mute note, Move note | Mute note |
| Config → Mods | Time names (whole unit) | Fractions, Triplet, dotted | Fractions |

## The ready-made progressions and rhythms

| Chords | The chords, in scale degrees (bars each) |
|---|---|
| 1 | 1 |
| 1-5-6-4 | 1, 5, 6, 4 |
| 1-6-4-5 | 1, 6, 4, 5 |
| 6-4-1-5 | 6, 4, 1, 5 |
| 1-4-5-4 | 1, 4, 5, 4 |
| 1-4-6-5 | 1, 4, 6, 5 |
| 2-5-1 | 2 (7th), 5 (7th), 1 (7th, 2 bars) |
| 1-6-2-5 | 1, 6, 2, 5 |
| 1-6-3-7 | 1, 6, 3, 7 |
| 1-4-5-1 | 1, 4, 5, 1 |
| 1-7-6-7 | 1, 7, 6, 7 |
| Canon | 1, 5, 6, 3, 4, 1, 4, 5 (half a bar each) |
| Blues 12 | 1 (7th, 4 bars), 4 (7th, 2), 1 (7th, 2), 5 (7th, 1), 4 (7th, 1), 1 (7th, 1), 5 (7th, 1) |

| Rhythm | Its notes (x plays, - rests, _ ties, a number is its Level) |
|---|---|
| Straight | x |
| Accent 4 | 100 60 60 60 |
| Offbeat | - x |
| Gallop | x x - x |
| Skip | x - x x |
| Dotted | x _ x |
| Tresillo | x - - x - - x - |
| Clave 3-2 | x - - x - - x - - - x - x - - - |
| Clave 2-3 | - - x - x - - - x - - x - - x - |
| Pulse 3 | x - - |
| Euclid 5 | x - x x - x x - |
| Euclid 7 | x - - x - x - x - - x - x - x - |

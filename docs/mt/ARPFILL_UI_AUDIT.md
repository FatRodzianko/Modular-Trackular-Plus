# Arp Fill's screen against CE's: an audit

Status (2026-12-23): the fixes are built, as section 9's mockups show them, for Arp Fill 1.3. They passed the full release
tests and every step on the unit (sections 6 and 10); 1.3 isn't merged into `modular` yet. Sections 1 to 6 describe Arp Fill 1.2 as released
(`arpfill-1.2`, `modular` at 85892f7), and their line numbers are 1.2's. The question asked: does everything Arp Fill shares with CE's own screens follow CE's rules,
so that it looks and works as if it came with CE?

## How it was checked

- **CE's code, side by side with Arp Fill's.** Each control was compared with the closest one CE has: CE's Fill
  popup (`fPatternEdit.cpp`, `gPatternEdit.cpp`), the pattern's own Note, Instrument, Volume and Fx columns
  (`functPads`, `lightUpPadBoard`, `mtSequencer_patternEdit.cpp`), CE's Instrument and Fx popups
  (`interfacePopups.cpp`), CE's themes (`Themes.cpp`, `ThemeManager.cpp`) and its controls (`label.cpp`,
  `list.cpp`, `bar.cpp`, `frame.cpp`).
- **The Drum Fill session's fix as the yardstick.** TR T0T (the Drum Fill session, its plan's section 4.10) was
  reworked on 2026-12-21, after its pads didn't follow CE on the unit. Arp Fill was checked against the same rules.
- **Renders on the emulator.** Chords, Rhythm and Pattern were drawn on CE's three themes, with the names the unit
  shows: Original, Monochrome (Whiteout in the code) and Anniversary (`build/test_out/af_audit/`). CE's lists take
  their colors when their screen is built, so the Pattern screen has to be left and opened again after a theme
  change. The first version of this audit didn't do that, and wrongly said the emulator can't show themes.

File references: AF is `core/mods/arpfillCe.cpp`, fPE `core/interface/patternEditor/fPatternEdit.cpp`, gPE
`gPatternEdit.cpp`, iP `core/interface/core/interfacePopups.cpp`, mSP `core/source/mtSequencer_patternEdit.cpp`.

## 1. Pads: the same kind of problem as Drum Fill's

Most visible first.

| # | What | CE | Arp Fill | Suggested fix |
|---|---|---|---|---|
| P1 | **Instrument by pad** (Rhythm page, and its held list) | In the Instrument popup a pad is its list row: the first pad is **S1** (iP:1218-1223) | The list starts with **Default**, and a pad is its row with no offset (AF:981-986, 1695-1698), so the first pad gives Default and S1 is on the second pad. The user page says so (`arpfill.md`) | First pad is the first instrument, as CE and TR T0T do (`to = pad + 1`); Default on the jog only |
| P2 | **A held pad goes dark** | A pad is lit while held and goes dark on release (fPE:5138-5145). CE's Fill never clears pad lights while it redraws | The hook passes only the press (fPE:5182-5188). The redraw it causes clears every pad (`lightPads` → `clearGlobalPads(1, 1, 0)`, AF:2208), so the pad you're holding goes dark at once | Pass the release too, remember the held pad and light it again after clearing, as TR T0T does |
| P3 | **Values aren't lit** | The pattern lights the pad a value sits on: Volume at `round(v × 47 / 100)` (fPE:4811-4820), the Fx value (4856-4878), the Fx type while FX1 or FX2 is held (4843-4852), the Instrument popup's row (iP:962-970) | Only Root and Notes are lit (AF:2206-2227). Velocity, Gate, Instrument, Fx (held) and Value stay dark | Light them with CE's formulas, as TR T0T now does |
| P4 | **Pads are silent** | The Instrument popup plays the instrument while its pad is held (iP:1233-1247). A pad in the pattern's columns plays the step while stopped (`playSelection`, mSP:724-727). CE's Fill is silent | Silent everywhere: there's no note-on in Arp Fill. TR T0T plays the held pad on Instrument and Sound | While stopped, play the held pad on Instrument, as CE's popup does. For Root and Notes, decide (section 5) |
| P5 | **Shift + jog on Root** | On a note, Shift + jog moves an octave (fPE:3541-3544, mSP:649-650) | Shift is ignored: one semitone (AF:2980-2992) | An octave with Shift on Root, as TR T0T does |
| P6 | **MIDI tracks** | On a MIDI track CE's popup lists only synths and MIDI (fPE:5450-5453), and a pad gives a MIDI instrument (fPE:5290-5293) | Always the whole list. A sample instrument picked for a MIDI track is swapped for the fill's instrument when it's written (AF:668-672), so the screen and the pattern disagree | Use CE's synth-and-MIDI list when every filled track is MIDI, or show the swap |
| P7 | **Left and Right in a held list** | In CE's Instrument and Fx popups, Right is 12 rows down and Left 12 up (iP:837-840, 1179-1197) | Ignored while a list is held (AF:3011-3014) | 12 rows, as CE |
| P8 | **Level by pad** | Volume-like values spread over all 48 pads (mSP:996) | Level is a list of 12 rows (Rest, 10-100, Tie) on the first 12 pads (AF:1691-1694), while Velocity spreads over 48 | Spread over 48, or keep it as a list and say so on the user page |

Already as CE: Root from `getNoteFromPad` with its pads lit as CE lights a note; Velocity by pad (CE's rounding,
AF:1673); the Fx value by pad (one pad a value up to 48, mSP:834-836); the Fx type by pad (CE's list order);
lists picked by pad position and left unlit, as in CE's Fill; pads on the name keyboard go to CE's
`keyboardManager`; the pads are CE's again after Arp Fill closes.

## 2. Colors and drawing

| # | What | CE | Arp Fill | Suggested fix |
|---|---|---|---|---|
| D1 | **Fixed colors, not the theme** | Every color in CE's Fill comes from the theme (`display.getTheme()`), so Whiteout, Anniversary and a theme file on the card change them | Arp Fill's own drawing uses fixed colors copied from the **Default** theme (AF:1796-1805): the chord boxes, the Rhythm page's panel and step cells, the covers on empty columns, the page dots, the hints and the Pattern page's border. Only the Rhythm step cursor reads the theme (AF:2088). On Original it matches. **Seen in the renders:** on Monochrome its panels stay near-black beside CE's gray lists and the Rhythm hint can hardly be read; on Anniversary the difference is small | Take each color from the theme role CE uses for the same thing: the empty bar for panels and covers, the bar's colors for the step cells, the list's selection color for the picked chord, More's dot colors for the dots |
| D2 | **A blue border on the Pattern page** (AF:1957-1966) | CE has no blue frame; its frames are red (and green in one place) | 3 px of 0x2F9BFF round the screen. The plan notes this was your choice | Keep it, in the theme's cyan, read when it's drawn (section 5) |
| D3 | **Its own page dots** | More's dots are drawn by CE's label (`dotIndicator`, `moreButtonColors`, label.cpp:363-394) | Arp Fill draws seven dots itself in fixed grays (AF:1940-1952). They sit where CE's would | Use CE's label dots with a count of 7 |
| D4 | **Hint text** | CE's Fill shows no free text. CE's hints are in Config's description box | Edit Chord shows "Pads: add or remove a note" / "Delete: remove this note"; Rhythm shows "FX1 or FX2: step FX" on the title bar (AF:1902, 1914-1922) | Keep them, in theme colors, with "Fx" (section 5) |
| D5 | **"FX" spelled CE's way** | CE writes "Fx": " Fill Fx 1", "Fx Type", "Fx Value" (gPE:64, 714, 846, 1065). TR T0T changed to "Fx 1" / "Fx 2" | "FX" column, "Value", " Arp Fill: Rhythm, step FX", the hint (AF:78, 1315, 1319) | "Fx", and "Fx Value" |
| D6 | **"50%" vs "50 %"** | CE's Fill: "%d %%" → "50 %" (gPE:1087) | Gate and Level: "50%" (AF:1123, 1296) | "50 %" |
| D7 | **Hex numbering** | Lengths follow Config's numbering (`numberingMode`, "%02X" in hex, gPE:420); rows count from 0 in hex | Rhythm's Length, Step and the step numbers are always decimal from 1 (AF:1276, 1280, 2103). So is Steps on Chords, and in the chord boxes | **Withdrawn: they stay decimal** (section 5). First proposed: follow Config's Numbering mode, as the pattern's rows and Length do |
| D8 | **Flat panels** | On Default CE's lists and bars have a fade at the bottom and the bar a gradient strip (`controlStyleBottomShadow`, bar.cpp:105-139) | Arp Fill's own panels and step cells are flat | The same fade where the theme asks for it; count the bytes (CLAUDE.md's display limit) |
| D9 | **Frames** | CE's frames are line strips (frame.cpp:163-171); the Fill's frame sits at `100 × c + 1` | The chord box outline is a 2 px white rectangle (AF:1834-1840); on Pattern and Rhythm the frame sits at `100 × c` (AF:2290) | Theme's selection color; `columnX(c)` |
| D10 | **Two red marks on Rhythm** | CE doesn't show a label frame and a red cursor together | The red frame on the button's label and the red step outline at once | Low; maybe the step outline only |

New visual elements: the chord boxes and the step cells have no exact match in CE. The step cells copy a CE bar
closely on Default. Neither is wrong for CE; they'd look native once they use the theme's colors and shading (D1, D8).

Already as CE: the lists, bars, labels, title and frame are CE's own Fill controls, so scrolling, cut-off names and
selection come from CE; the bottom labels use CE's fonts, styles and colors; two-line buttons ("Add / Chord") are
styled like CE's "Render / & Load"; all text uses CE's fonts; held lists are drawn as CE's Instrument popup, with
its titles; the pattern view hides and shows as CE's Fill does; leaving the screen closes Arp Fill as CE's Fill
closes.

## 3. Dialogs and messages

| # | What | CE | Arp Fill | Suggested fix |
|---|---|---|---|---|
| M1 | **Delete question** (Library) | "Do you want to delete file:" then `"name"?`, buttons **Cancel** and **Delete** (gProjEdit.cpp:600-618) | The same first line, the bare name, buttons **No** and **Yes** (AF:2533-2540, 2451-2466) | Quote the name and use Cancel / Delete |
| M2 | **Messages** | "Create folder failed", "Cannot ...", no contractions | "Couldn't save", "Couldn't load", "Loaded" (AF:2582, 3231, 3236) | "Save failed", "Load failed" |
| M3 | **Held Fx list** | CE's Fx popup has a Description toggle on buttons 6 and 7 (iP:671-672, 1113-1176) | No description; those buttons do nothing while the list is open | Optional |
| M4 | **Titles** | " Fill Notes", "Edit Pattern 1 Name" (no colons) | " Arp Fill: Key & Timing", "Arp Fill: Save Chords" | Optional: " Arp Fill Chords" |

Already as CE: the name keyboard is CE's (`showKeyboardNameEdit`, Enter / Cancel / Save, Insert, Delete as
backspace, the arrows, the pads); the overwrite question is CE's own text and No / Yes, as CE's export asks;
messages use CE's popup.

## 4. Keys

Already as CE: Up and Down (Down to the next row on a list, Up raises a bar); a column's button pressed again goes
one value on and round; holding a column's button opens its list after CE's 180 ms; Rec, Copy, Paste and Insert do
nothing, as in CE's Fill; Play works; leaving for another screen closes it.

Differences, all small:

- **Note, Instrument and FX keys.** In CE's Fill they switch what the Fill writes (fPE:2920-2926). In Arp Fill, Note
  does nothing and Instrument and FX work only on the Rhythm page. Arp Fill always writes all columns, so there's
  nothing for them to switch: fine as it is.
- **Shift.** CE's Fill ignores it; Arp Fill uses it only for Shift + More (back a page). Fine.
- **Stale comments** (no effect on the unit): fPE:5181 says a pad sets Arp Fill's Root (it sets every column);
  AF:2203-2205 says CE's pad light stays (it's cleared).

## 5. Decisions

The user's answers, 2026-12-22:

1. **The border on the Pattern page (D2): it stays, in the theme's cyan.** It's needed to show that this isn't the real
   pattern view; the name in the corner isn't enough. Its color is looked up in the theme when it's drawn
   (`display.getTheme().cyan`, `accents.cyan` in a theme file), never fixed. How readable that is, is up to the theme:
   the border has to match the theme as designed. Red is CE's selection and green is Performance mode's frame, so
   neither fits.
2. **The hints (D4): keep them.** Theme colors, and "Fx".
3. **Sound from Root and Notes pads (P4): yes, while the pattern is stopped**, as CE does when a pad sets a note in the
   Note column (`setSelectionNote` ends in `playSelection` when stopped). While it plays, the arp itself is heard.
4. **Beat Slice: not a decision, no change.** Slice instruments were never part of what was asked for; the check came
   over from TR T0T's table, where they matter. Nothing stops an arp on a Beat Slice instrument, but it isn't musical:
   a note only picks a slice, and each slice plays at its own pitch (`playBeatSlice`). C4 E4 G4 is slices 25, 29 and
   32, and C minor's D#4 is slice 28, another piece of the sample. With 25 slices or fewer, every note from C4 up
   plays the last one.
5. **Step numbers and lengths (D7): decimal, as in 1.2.** The answer was first yes to hex, on this audit's claim that
   it's CE's rule. The audit had looked only at the pattern's rows and Length. The user pointed to Timestretch Beat's
   Steps, which is always decimal, and a search of CE found the same nearly everywhere a setting counts steps:
   - Numbering mode is used for pattern numbers (Pattern screen, its name, Performance), rows (Pattern, Song), the
     pattern's Length and the song position in the top bar (songTimer.cpp:136).
   - Always decimal: **CE's Fill, Step and Events** (`refreshFillDensity`, gPE:1090-1105), which is the popup Arp Fill
     is in; Step jump, beside Length (`showStep`, gPE:438); Timestretch Beat's Steps (mtSampleEditorEngine.cpp:89);
     an instrument's speeds, "16 steps" (gInstrEdit.cpp:94); and our Trk Len.

   Length and Steps are such settings. A rhythm's step isn't a row either: the rhythm repeats, so its step 5 falls on
   many rows.

The other wording fixes, checked the same way on 2026-12-22: "50 %" is CE's Fill's (gPE:1087), while CE's Sustain and
its Chance title have no space; "Fx" is the Pattern screen's, while Performance and the sound pages say "FX"; Cancel and
Delete are both of CE's file screens' answers. "Save failed" has CE's file manager's form ("Rename failed", "Move
failed"), while its Sample and Instrument Editors say "Error saving ...". Each follows the closest screen, except the
last, where CE has two forms and neither is closer.

## 6. On the unit

**All passed** (the user's report, 2026-12-23). The audit's own three checks were for 1.2; these are for the fixes. Run with the
recorder image (`TrackerPlus_af13_diag.ptf`, built from 4d7e5fe) and the project "AF6 Screens"
(`make_arpfill_test_projects.py`). Every step was first run in the emulator on that image and project, in this order,
and passed; the unit adds the real screen, the real pad lights and the sound.

1. Open AF6 Screens, Rec on, More twice, Arp Fill.
2. Root: hold a pad. It sounds and stays lit until it's let go; then the value's pad is lit.
3. Shift + one click of the jog: an octave.
4. While the pattern plays, a pad on Root changes the arp and plays no note of its own.
5. Edit Chord, Notes: the chord's pads are lit; a pad adds its note, plays it, and takes it out again.
6. Rhythm: Clave 3-2 with a tie on step 2. The rests' dots and the tie's bar show.
7. Rhythm, Instrument: the first pad is Synth 1 and plays. Held: the list, Right 12 rows down, Left back.
8. Library: save, Delete, the question, Delete.
9. Pattern page: the cyan border, while it plays. Fill, Undo, Redo.
10. Chords and Rhythm on Anniversary, then on Monochrome: ties, rests, chord names and fades.
11. `/mfx_log.txt` back from the card.

Its log: 15 plays of AF6 Screens, 88 s the longest, ACD on one voice. Average 9 to 13 %, slowest block 25 %, no block over
time, the synth never over its limit, pool peak 15 of 80, free heap at least 72,676 B, max stack 7,977 B. The longest
main-loop gap was 27 ms. The log covers the time the pattern played; the looks, the lights and the pads' notes are the
user's report.

## 7. Shared with TR T0T

TR T0T sits in the same popup and has just been made to follow CE's pads (its 4.10). The two should follow the same
rules, so a user doesn't meet two behaviors in one place:

- **Differ now:** P1 to P5 (TR T0T is CE's way, Arp Fill isn't), and D5 ("Fx" in TR T0T, "FX" in Arp Fill).
- **The same in both:** D1. TR T0T's `trtotCe.cpp` (its working tree, 2026-12-21) also draws with fixed grays copied
  from Default (`kGrey08` to `kGrey90`, `kWhite`, `kBlack`, `kYellow`), though it reads the theme for its labels, frame
  and red. A theme fix is best made once, for both: for example a small set of theme-role colors in
  `core/mods/` that both mods draw with.

## 8. Not checked in the audit

- Nothing was run on the unit; section 6 lists the checks.
- The 13 theme files on CE's card (`sd-card/System/Themes`): only the three built-in themes were drawn.
- The display bytes the fixes would add (D1, D3, D8): to be measured with `test_arpfill_screen.py` if they're built.
- TR T0T beyond its colors and its 4.10 table: its own screen wasn't audited.

## 9. Mockups of the fixes

Approved and built, 2026-12-22. `tools/docs/mockups_arpfill_ui.py` draws
them, with every color read from `Themes.cpp`. CE's own pattern numbers and rows are in Config's Hexadecimal
numbering; Arp Fill's are decimal in every mode. Dashed blue marks what changes; it isn't part of the screen. On the Monochrome mockups the
colors change too, everywhere Arp Fill draws.

| Mockup | What changes |
|---|---|
| ![Pattern page](arpfill-ui/pattern.svg) | D2: the border in the theme's cyan. "50 %" (D6) |
| ![Pattern page, Monochrome](arpfill-ui/mono-pattern.svg) | The same on Monochrome, whose cyan is darker |
| ![Rhythm](arpfill-ui/rhythm.svg) | D6: "100 %". D4, D5: the hint says "Fx" and takes the title's color, white here instead of gray. D8: a CE bar's shading. Ties and rests are a little lighter |
| ![Rhythm, Monochrome](arpfill-ui/mono-rhythm.svg) | D1: the panel, cells and numbers follow the theme. Steps past the length take the color of the gaps between CE's columns |
| ![Step Fx view](arpfill-ui/stepfx.svg) | D5: "step Fx", "Fx" and "Fx Value" |
| ![Instrument list on a MIDI track](arpfill-ui/midilist.svg) | P6: on a MIDI track the held list has only Default, the synths and MIDI |
| ![Chords](arpfill-ui/chords.svg) | D8, D9: the boxes get CE's fade, and the picked one the list's selection color |
| ![Chords, Monochrome](arpfill-ui/mono-chords.svg) | D1, D3: the boxes, empty columns and page dots follow the theme |
| ![Edit Chord, Notes](arpfill-ui/editnotes.svg) | D4: the hints stay, in the color of the labels under the lists, a little darker than now |
| ![Edit Chord, Monochrome](arpfill-ui/mono-editnotes.svg) | The same on Monochrome, where that color is white |
| ![Key & Timing](arpfill-ui/key.svg) | D6: "50 %" |
| ![Delete question](arpfill-ui/delete.svg) | M1: the name in quotes with a question mark, and CE's Cancel and Delete |
| ![Save failed](arpfill-ui/savefailed.svg) | M2: "Save failed", and "Load failed" the same way |

The theme role each part takes:

| Part | Role in `Theme` |
|---|---|
| Chord boxes, empty columns, Rhythm's panel | `activeBarColors[4]` |
| Step cells and their levels | `activeBarColors[3]` and `[0]` |
| Cells past the length | `patternFillBgLabelColors[1]` |
| Ties and rests | 45 % of the way from `activeBarColors[3]` to `[0]` (section 10) |
| Step numbers, chord numbers and Steps in the boxes | `patternTrackerColors[16]`, the pattern's row numbers; past the length `inactiveLabelsColors[0]` |
| Chord names, notes, and a step's instrument and Fx | `activeListColors[5]` (section 10) |
| The picked chord's outline | `activeListColors[0]` |
| Edit Chord's hints, a chord's own order | `activeLabelsColors[0]` |
| The hint on the title bar | `topBarLabelColors[0]` |
| Page dots | `moreButtonColors`, by CE's label |
| The Pattern page's border | `cyan` |

Not drawn, because the screen doesn't change: the pad fixes (P1 to P5) and Left and Right in a held list (P7). Left
out, as they're optional or low: Level by pad over all 48 (P8), one red mark on Rhythm (D10), the Fx list's
description (M3) and titles without a colon (M4).

## 10. What was built

All of sections 1 to 3 except P8, D10, M3 and M4 (above). Two details the tables don't say:

- **P4.** The pad's note plays on the first filled track, or the next free one, through `Sequencer::previewNote`, a
  new function in `mtSequencer.cpp`, in mods builds only. It works as CE's `handleNoteOn` does, but on the instrument
  the arp writes, not the one used last. It plays nothing while the pattern plays or records. Letting the pad go,
  Play, a question, the name keyboard and closing Arp Fill all end it.
- **P5.** With Shift held CE speeds the jog up by itself (`encoderBoost`): 2 clicks at once count as 4. Root then
  moves 4 octaves, as a note on the Pattern screen does.

**Two roles changed after the first build** (2026-12-22; the TR T0T session found the first by reading):

- **Ties and rests** took `bottomButtonsBgColors[0]`, which on Anniversary is black, as the step cells are: they didn't
  show at all. On five of the card's themes they hardly did. No single role does it in every theme: the color has to
  show on the cell and also beside a level, as a tie is as big as a level of 10 %. So it's mixed from those two, 45 %
  of the way: 777777 on Original as before, 7C7C7D on Monochrome (it was 717171), 5A5A5A on Anniversary.
- **Chord names, notes and a step's instrument and Fx** took the text of a list's other rows, which the card's themes
  dim (on Crimson hardly readable). They take the picked row's now, the same color on CE's three themes.

**Size**, against 1.2: flash +2,836 bytes, SDRAM +32, DTCM +8, ITCM and OCRAM 0. Nothing new runs in the audio
interrupt. The fullest frame is Edit Chord with the Notes column selected, 7,812 of 8,172 bytes (7,572 in 1.2). A
fade takes 112 bytes, so there's one for each run of panels, not one for each panel, and the step cells' shading is
4 strips instead of CE's gradient.

**Emulator:** `test_arpfill.py`, `test_arpfill_screen.py` (now in parts that can run side by side: `--parts`) and
`test_arpfill_keys.py` pass, with new checks for the pads' lights and notes, decimal numbers in every Numbering mode, a MIDI track's list,
the delete question, the three built-in themes, and ties, rests and texts on every theme of CE's card.

**The release run** (`run_tests.py --tier release`, 2026-12-22, images of 4d7e5fe's code: mods, CE only and recorder): 87 jobs
run and 4 reused from an earlier run on the same files (dco6 level a, synthfx plugins, synthfx pack, masterfx pack), 0 failed.

**Not checked:**

- On the unit, themes other than CE's three. In the emulator, only Chords and Rhythm were drawn and looked at on the
  card's 13, and a fade is a flat box there, for CE's own too.
- On the unit, a MIDI track's instrument list: only the emulator ran it.
- 1.3's own image: the unit ran the recorder build of the same code.
- "Save failed" and "Load failed" as drawn: `test_arpfill.py` checks their words and when they come, not the picture.

**For the merge with TR T0T.** It has a `previewNote` of its own (859a283) with two more arguments, the Fx type and
value. The two have to become one: TR T0T's, with Arp Fill passing no Fx.

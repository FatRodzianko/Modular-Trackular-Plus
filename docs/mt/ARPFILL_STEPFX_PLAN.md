# Arp Fill 1.1: an FX for each rhythm step

Status (2026-12-17): built, and every step passed on the unit (diag16). Merged into `modular` as Arp Fill 1.1,
after 2b20a30 (Arp Fill 1.0). What ran is in section 11.
The main plan is [ARPFILL_PLAN.md](ARPFILL_PLAN.md).

Asked for: an FX on each step of the rhythm. The approved pictures are the user page's, in `docs/mods/img/`
(`tools/docs/mockups_arpfill.py`).

## 1. What it does

Each of the rhythm's steps (up to 32) can have one FX and its value. The rhythm repeats over the arp, so
the FX repeats with it: Chance 50 on step 3 of an 8-step rhythm is on every eighth note of the arp.

- **One FX a step, written in FX 2.** FX 1 stays Arp Fill's own, for Gate Length (`q`).
- **The list is CE's**, in CE's order with CE's names, values and limits, so a pad picks the same FX
  as it does in the pattern. Break pattern is left out, as CE leaves it out.
- **None** is the default. A rhythm with no FX writes exactly what 1.0 writes.

## 2. The screen

No new page. The Rhythm page's fourth and fifth columns change between two pairs:

| View | Columns | How to get there |
|---|---|---|
| As now | Rhythm, Length, Step, Level, Instrument | the Instrument key, or Left from FX |
| Step FX | Rhythm, Length, Step, FX, Value | the FX1 or FX2 key, or Right from Instrument |

- `arpfill-rhythm.svg`: the page as it opens. New: each step's FX under its instrument, and a reminder of the
  FX keys at the top right. The boxes are 124 pixels high, 16 less than now, to make room for the line.
- `arpfill-stepfx.svg`: the step FX view, with step 3 on Chance 50.
- `arpfill-fxlist.svg`: the FX key held. CE's Fx list opens, the jog, Up, Down or a pad picks, and letting go
  closes it. The button under FX does the same when held, as Rhythm and Instrument do now.
- `arpfill-example4.svg`: the pattern after Fill, with the rhythm's FX in FX 2.
- 32 steps, each with an instrument and an FX, fit: `test_arpfill_screen.py` draws them.

Letting go of an FX key puts the red frame on Value, so the next turn of the jog sets it; with the FX on
None it stays on FX, as Value has nothing to set. Picking another FX
sets the value to CE's default for it, as CE does. For most FX that's 0, so Chance starts at 0 and the
step is silent until its value is turned up. With FX on None, Value shows `--`.

FX1 and FX2 do the same thing here, and still do nothing on the other pages. The name under FX is CE's
short one; the longest (`CC A / MACRO 1`) is cut at the column's edge, and the step shows its letter.

## 3. What Fill writes

| The rhythm's step | What is written |
|---|---|
| Plays a note | The note as now, and the FX in FX 2 |
| Rest or tie, nothing else on that step | The FX in FX 2 at the start of the step, FX 1 empty, no note, and the instrument |
| Rest or tie where the note before ends (an OFF) | The OFF, and the FX if it can't change the OFF (below) |
| FX on None | As 1.0 |

- **The instrument on a step with no note.** CE sends CC and Macro FX to the step's own instrument number
  (`stepToSend.instrument` in `play_microStep`), so without it a macro on a rest would do nothing, or reach
  the wrong instrument. CE shows the number on such a step for synths and MIDI.
- **With an OFF**, only Off, Tempo, Swing, Panning, Micro-tune, Delay Send, Reverb Send and CC/Macro `a` to
  `f` are written. The others are left out there: Chance could skip the OFF and leave the note hanging,
  Micro-move and Gate Length would move it, and Random Note would turn it into a note.
- **Three FX take over from Arp Fill's own value on that step**: Gate Length (`q`) replaces Gate,
  Micro-move (`m`) replaces the step's timing, and Volume/Velocity (`V`) replaces Velocity and Level.

Things CE does that the user page has to say:

- On a sample, an FX lasts for its note. On a synth, Panning, the sends and the macros stay on for the
  notes after it, until another value or Off (`!`). Arp Fill writes only what's picked; it adds no Off.
- **Random FX value** (`x`) changes the other FX on the step, which here is Arp Fill's Gate Length.
- **Arp** (`A`) needs MIDI Chord in the other FX column, so it does nothing here.
- **Glide** (`G`) with Legato on and the note before held gives a slide on chosen steps.

## 4. Saved settings

- **`mods.bin`:** 64 bytes more, 32 pairs of type and value: 305 bytes. All mods' largest records
  together become 10,075 of the 10,496-byte buffer.
- **A saved rhythm:** version 2, 135 bytes.
- **Going back to 1.0:** with no step FX, both are written in 1.0's layout, so 1.0 reads them. With step
  FX, 1.0 shows its default settings for that project and "Couldn't load" for that saved rhythm. The pattern's
  steps aren't affected.
- Everything 1.0 saved still loads, with every FX on None.
- `storeIfEdited` must compare the lengths too: taking out the last FX only makes the record shorter.

Changing an FX makes Rhythm read Custom, as Level and Instrument do. A ready-made rhythm has no FX, so
picking one clears them, as it clears the instruments.

## 5. Where the work is

| Part | Change |
|---|---|
| `arpfill.h`, `arpfill.cpp` | the FX type and value per step, `Written`, `fill()`, the record and the rhythm file, `clamp` |
| `arpfillCe.cpp` | two columns, the second view, the FX list, `writeStep`, the text under each step |
| `fPatternEdit.cpp` | `arpfillTakesStepKey` passes FX1 and FX2 on, as it does Instrument |
| `arpfill_model.py`, tests, mockups, user page, README | the same rules, checked against the firmware |

- **Interrupt and CPU:** nothing new runs in the interrupt. `writeStep` already writes both FX before the
  note. Playing the FX costs what the same FX costs typed in by hand.
- **Memory**, measured against 1.0's image: flash +2,548 B, SDRAM +288 B, DTCM gap 5,584 to 5,264 B (floor
  4,096). The first build left only 3,528: the 64 new bytes pushed `.data` past a 2 KB boundary. The settings
  now start as zeros, outside `.data`, and `init()` sets their defaults (`CE_FIRMWARE_MAP.md`, "The 2 KB step").
- **Display:** the page at its fullest, with the Fx or instrument list held, takes 6,748 of a frame's 8,172
  bytes (5,828 in 1.0).

## 6. Other mods

- **Legato:** Arp Fill can now write `G`, so its steps can slide. No code is shared.
- **Humanize:** writes m and V. `m` or `V` as a step's FX overrides it on that step, as in CE.
- **Synth FX, Master FX:** Panning, sends and macros are the same FX as typed in by hand.
- **Slice Loop:** `S` picks a slice, as it does in a pattern.
- **The other mods:** no new contact. The merge checklist runs again before any merge.

## 7. Tests

1. Host tests and the Python model: every row of section 3, all 44 FX and None, records of all five sizes, both
   rhythm file versions, and that a rhythm with no FX writes byte for byte what 1.0 writes.
2. Emulator: the steps in RAM, then played. A macro on a rest reaches the right synth, Chance on a rest never
   leaves a note hanging, and an autosave or Cancel with the page open keeps the old steps.
3. Emulator: every button on every page again, with the FX keys' new job, and each new screen as drawn, with
   its bytes counted.
4. The release tier, then one short run on the Tracker+ with a project made for it: pick FX with the key, the
   button and the pads, hear them, Fill, save, power off and on.

## 8. Not in this version

- A second FX per step. FX 1 is free only where a note needs no Gate Length, so it would come and go with
  the Gate setting.
- Setting several steps' FX at once, or ramps between steps.

## 9. Added beyond the request

- The Delete key sets the picked step's FX to None in the step FX view, as it clears an FX in the pattern.
- The two reminders at the top right.

## 10. The other way considered

A page of its own, "Step FX" (Step, FX, Value), as the first plan had it. It needs no second view, but it
makes eight pages, repeats the step boxes, and puts an FX and its step's Level on different pages.

## 11. Checked (2026-12-17)

- **CE's rules of section 3**, run on 1.0's image before any code was written: what each FX does to an OFF, which FX
  wins when two meet, and that a macro on a step with no note needs the step's instrument. All as planned.
- **Host tests:** all pass, 600 random settings against the model. The 300 without an FX are 1.0's, unchanged.
- **`test_arpfill.py` (f):** CE's range for each of the 44 FX is the model's; the keys, the list, the pads and
  Delete; 396 rhythms of every FX on notes, rests, ties and OFFs in the pattern as the model has them; played: a macro
  on a rest reaches the step's own synth or MIDI channel once each time round, and no FX on the rest where a note ends
  changes the order of the notes and OFFs.
- **`test_arpfill_screen.py`:** the new view as drawn, every FX's name and value in its column, the bytes (section 5).
- **`test_arpfill_keys.py`:** every button on the step FX view and with the Fx list held, as on the other pages.
- **Release tier** on the final images: 74 of 74 run passed; 11 more were unchanged since their last pass.
- **The unit's steps**, walked through in the emulator with the recorder image, the pattern playing, then Fill, Undo,
  Redo, a project save and a second power-on from the same card. It found the user page's example 4
  wrong: Length 4 on Straight adds three rests, so the example starts from Accent 4.
- **The unit** (2026-12-17, the recorder image diag16, project "AF4 Step FX"): Chance 0 and 50 and Roll 4 heard while
  playing, the FX list from FX1 and from the button under FX, a rhythm saved in the Library and loaded back while
  playing, Delete, Fill with `C 50` on every 4th row, Undo and Redo, a project save, and after a power-off the step's
  FX still there. The user reported every step passed.
  Its log: 15 plays of AF4 Step FX, 68 s the longest, ACD on one voice, and the power-off's second start. Average 8 to
  14 %, slowest block 25 %, no block over time, the synth never over its limit, pool peak 15 of 80, free heap at least
  71,920 B, max stack 8,469 B. The longest main-loop gap was 21 ms.

Not checked: a 1.0 image reading a project saved by 1.1 (the sizes are tested, not the older firmware), the other 42
FX on the unit (the emulator ran all 44), and the release's own image on a unit (the run was the recorder build of the
same code).

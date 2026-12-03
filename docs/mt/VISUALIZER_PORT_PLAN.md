# Visualizer: build plan

Status: **built and passed on the unit (2026-12-03).** The plan was approved as written on 2026-12-02
(the three decisions in section 11 as recommended); after the first build the user asked for a mode you
turn on, as in 1.2.0 (section 11, item 4), with no message, and after the first device run for the pads
to show only the smoke and the pads held down, as on 1.2.0 (section 3, item 5). Section 15 says what was
built and what ran. Branch `mod/visualizer`, cut from `origin/modular` at `f6dfac9` (Legato 1.0), with
`origin/modular` `cfad8d3` (the recorder's named play line) merged in. Mod id 5 (`Mod::visualizer`).

The user's design, in their words: *"The visualizer is meant to look more "trippy" than anything. It can
be like a slow moving cloud of smoke. Every project starts with a "seed" for the smoke, so it always
starts the same for that project. Then, as a pattern plays, the step, note, and fx1/fx2 values "change"
the smoke visualizer. The changes should be slow and gradual."*

User page (with the mockups): [docs/mods/visualizer.md](../mods/visualizer.md). Mockups come from
`tools/docs/mockups_visualizer.py`, whose smoke model is section 3's algorithm in Python.

## 1. What the user gets

- With the mod on, while a pattern plays on the Pattern screen with edit mode and Rec off, the 48 pads
  show slow drifting smoke instead of staying dark.
- Each project has its own smoke: its shape, drift direction and speed come from a seed taken from the
  project's name. Every Play starts it the same way (decision 2 in section 11).
- As the pattern plays, its steps, notes and FX1/FX2 values change the smoke, over seconds, never with a
  jump. When the music goes quiet the smoke drifts back to the project's own look over about a minute.
- While it shows, the pads show only the smoke and the pads held down, as on 1.2.0: CE's own lights
  (the playing note, instrument or FX) don't show over it. A held pad lights at the pads brightness.
- **Shift + Pattern** on the Pattern screen (edit mode off; Pattern is the button by FX2, not the one
  under the screen) turns it on or off, with no message; a **Visual** button on page 3 of the bottom bar
  does the same and shows the state. It's Off whenever a project opens: a mode you turn on, as in 1.2.0.
- It also shows while a song plays, on the Pattern screen, and carries on across the pattern changes.
- Anything that needs the pads (edit mode, Rec, holding a bottom-bar button that lights them, a popup,
  naming) gets CE's pads back at
  once, exactly as CE would have drawn them.

## 2. What 1.2.0's vz6 did, and what we keep

vz6 (`Modular-Trackular/patch/visualizer/`, tested on hardware) drew smoke plus ripples from each note,
switched on with Note+Instr+FX1+FX2 held together. The parts worth keeping:

| vz6 | Here |
|---|---|
| Animates only while showing; hidden, only a clock ran | Hidden or off, **nothing** runs: no clock either (section 7) |
| Firmware's own pad writes kept in CE's pad manager and dropped while showing; the stock pads come back exactly on hide | The same, inside `cMtPadsBacklight` (we have its source now), plus a held pad lit over the smoke (asked by the user, 2026-12-03). The first build showed `max(smoke, CE's layers)`, so CE's playback lights flashed over the smoke: that was a deviation, fixed |
| Short flush: only the changed brightness bytes, every pad left enabled, the stock flush for the first frame and after a failed write | The same, in `mtLED::update`, plus CE's register check once a second instead of never |
| Smoke: three sine waves bent into each other, eased towards nudges | Replaced by a seeded, domain-warped value-noise smoke (section 3): the per-project seed needs a field that differs by project, which sine waves alone don't give |
| Ripples from each note | Dropped: the new design is smoke only |
| Reset at each take; "the same take looks the same" | Kept as the recommended reset rule (decision 2) |
| Step reads in the audio interrupt (`seq_advance_step` hook) | **Dropped.** The main loop reads each track's play position (section 6), so nothing runs in the interrupt |
| Four-button chord to switch on | Replaced by a page-3 button (decision 1): CE's column buttons now do more on press (below) |

Why not the chord on CE: CE's `functNote` toggles the Micro-move/Volume view when Note is pressed while
already on Note, and all four call `changePatternViewMode`, `cancelPopups` and `focusOnPattern`
(`fPatternEdit.cpp` L2695–2950). Eating presses to make a chord would have to undo or skip all that; a
page-3 button needs no change to CE's buttons. The chord stays possible if you prefer it (decision 1).

## 3. The smoke on the pads

**The pads:** 12 x 4, white, one brightness each. `LedsImpl::setLed(idx, on, level)` takes a level
0–31, which the IS31FL3731 driver (`platforms/imx/3rdparty/Leds/LedsDriver.cpp`) turns into a PWM duty
through its `gamma32` table. So the smoke has 32 levels per pad, gamma-spaced.

**The field**, evaluated at each pad's centre (column c, row r), once a frame:

1. A 16 x 16 lattice of random bytes from the seed, wrapping: value noise, smooth (smoothstep)
   interpolation. `fbm` = 0.65 x noise + 0.35 x noise at twice the frequency.
2. Domain warp, which makes the swirl: `q1 = fbm(p + o1 + churn)`, `q2 = fbm(p + o2 - churn)`, then
   `v = fbm(p + warp x 2 x (q - 0.5) + drift)`, with `p = (c, r) x scale`.
3. Brightness: `smoothstep(lo, lo + soft, v)` with `lo` set by density, plus a 5 % haze so thin smoke
   still glows faintly; times the fade-in gain; times the top level.
4. **Top level:** 3/4 of Config's pads brightness (`mtConfig.values.padsLightFront`, 31 by default), so
   a pressed pad (full brightness) still stands out.
5. **Composite:** each pad shows the smoke, or, while it's held down, the pads brightness. CE's front
   and back layers (the playing note, instrument or FX, as the pattern plays) are kept for when it
   hides, not shown. The first build showed `max(smoke, CE's front layer, CE's back layer)`, on the
   wrong assumption that outside edit mode the back layer is empty and the front layer is the pads you
   hold: CE lights the playing note, instrument or FX there as the pattern plays.
6. **No flicker:** a pad moves at most one level per frame. The host test checks it.

`drift` and `churn` are accumulated (position += speed x dt), so a change of speed or boil never makes
the smoke jump.

**Parameters** (section 3's numbers are the mockup model's; they'll be tuned on the unit, which is the only
place the look can be judged):

| Parameter | What you see | Range | The project's own value (from the seed) |
|---|---|---|---|
| scale | size of the clouds: low = big billows, high = fine smoke | 0.18–0.55 cells/pad | 0.24–0.38 |
| warp | swirl | 0.30–2.50 | 0.80–1.50 |
| density | how much of the grid is lit | 0.20–0.85 | 0.40–0.58 |
| soft | edges: high = fog, low = thin sharp wisps | 0.20–0.80 | 0.50–0.65 |
| speed | how fast the wind carries it | 0.02–0.25 cells/s | 0.04–0.07 |
| boil | how fast it churns in place | 0.01–0.12 | 0.02–0.035 |
| wind angle | which way it drifts | any | any |

**Frame rate:** a frame every 40 ms (25 a second), from the Pattern screen's `update()` in the main loop.
Slow smoke needs no more; section 8 has the bus time.

**Fade:** 1.5 s in when it appears. On Stop it fades out over 1 s, then CE's pads come back. Anything
else that hides it (edit mode, a popup) hands the pads back at once.

## 4. The seed

**Recommended: the project's name.** FNV-1a of `newFileManager.getCurrentProjectName()`, then xorshift32
from it fills the lattice, the two warp offsets, each parameter's own value within its range, and the
wind angle. No stored field, no format change, no `mods.bin` record.

What follows from that:

- Two projects with different names have different smoke; the same project always starts the same.
- **Save As** or a rename gives the copy a new name, so a new smoke. A template's new project is unnamed
  until saved, like any new project.
- Every never-saved project is named CE's `cNewProjectName` ("New Project"), so they all share one
  smoke until saved.

**Alternative (decision 3):** a 32-bit seed stored in a Visualizer record in the project's `mods.bin`
(our file; CE's formats untouched), made from the name the first time the mod is on in the project, then
kept. A rename or Save As keeps the smoke. Cost: a record, its version, import/copy rules
(`onProjectCopySaved` already copies `mods.bin`), and tests for them.

## 5. How the music changes it

Each frame, for each of the 16 tracks (8 sample, 8 MIDI), the main loop compares the track's play
position (`sequencer.ptrPlayer->track[t].actual_pos`, an `int16_t` the interrupt writes; a single aligned
read) with the last one it saw. A track that moved, isn't muted (`trackMute`, `midiTrackMute`) and whose
new step has a note or an FX gives one event, read from `getPatternToUI()->track[t].step[pos]`. A track
that moved several steps between frames gives only the newest: a missed step at a very fast tempo only
makes a nudge slightly smaller.

What each part of an event does (it moves a **target**; the smoke follows its targets):

| Input | Target it moves | How much per event |
|---|---|---|
| **Step** (any event) | energy: +0.12, which raises speed and boil up to 3 x and density by up to +0.25 | energy falls away with an 8 s time constant |
| **Step position** in the pattern | wind angle: sways ±0.6 rad (about ±35°) once per pattern loop | set, not added |
| **Note** (0–127) | scale: C1 and below → big billows (0.18), C7 and above → fine (0.55) | 8 % of the way there |
| **FX1 value** | warp: 0 → 0.30 (calm), 100 and up → 2.50 (swirling) | 10 % of the way |
| **FX2 value** | soft: 0 → 0.80 (fog), 100 and up → 0.20 (sharp wisps) | 10 % of the way |

Instrument and Volume don't take part (not in the design). The FX type doesn't either: only its value.

**Slow and gradual, by construction:**

- Each parameter follows its target with a 5 s time constant (one-pole, `dt / 5 s` a frame), clamped to
  its range.
- Each target drifts back to the project's own value with a 40 s time constant, so a quiet passage
  returns the project's smoke.
- A pad moves at most one level per frame.

So a pattern change shows over 5–15 s; nothing reacts on the beat. (The model's numbers: a busy pattern of
high notes with FX1 90 and FX2 95 reaches its look in about a minute; see the `busy` mockup.)

## 6. When it shows, and the pads

It shows while all of these hold, checked each Pattern screen `update()`:

- the mod is on in the project, and Visual is On (Shift + Pattern or the Visual button);
- the sequencer is playing (or fading out after Stop) and not in performance mode;
- edit mode is off and Rec is off (`editMode == 0`, `!sequencer.isRec()`);
- no bottom-row button is showing its own pads (`selectedPlace < 0`: Pattern, Length or Step held);
- no step popup is up (`mtPopups.getStepPopupState() == stepPopupNone`; the popups light pads through
  `padsBacklight`);
- the name keyboard is not up (`keyboardManager.keyboardActiveFlag == 0`; it writes the LEDs directly).

**Owning the pads:** `cMtPadsBacklight::setFrontLayer` / `setBackLayer` still keep their layers while it
shows, but don't call `leds->setLed`; the visualizer writes the smoke and the held pads. On hide it writes each pad
from the layers, as CE's own code would (`max(front, back)`, enabled if non-zero). CE's blink timer goes
through `setFrontLayer`, so it's covered too.

**Leaving the screen:** `cPatternEditor::stop()` hides it first, before CE's `clearGlobalPads`.

**Playing the pads:** outside edit mode pads still play notes as in CE. Which pads are held comes from
`Interface::padPressed` / `padReleased` (main loop, `updateHardware`), on every screen, so a release
on another screen still clears it; a press lights the pad at once, a release gives it back to the smoke.

## 7. Turning it on

- **Project Settings → Mods → Visualizer** (saved with the project) and **Config → Mods → Visualizer**
  (new projects), the switches every mod has. Labels and descriptions are in the user page.
- **Visual** on page 3: the fourth mod button (after Humanize, Copy to and Trk Len when all are on;
  page 3 has 5 free). Second line **On** or **Off**. It's a "hold"-type entry in `modPatternButtons`
  (CE's `setButtonObj(button, callback)`), so it works out of edit mode, where the smoke shows; it acts on
  the press. The On/Off state is kept in RAM, not saved: it's Off whenever a project opens.
- **Shift + Pattern** (`interfaceButtonPattern`, the Pattern button by FX1/FX2, not the bottom bar's
  Pattern), edit mode off, on the Pattern screen: the same toggle, in CE's `functPattern` on the press.
  No message: the user asked for none (2026-12-02). CE gives Shift + Pattern no meaning of its own there:
  its paste with Pattern held is edit mode only, so in edit mode the combo is CE's. The press still runs
  CE's `cancelPopups`, and the release CE's own Pattern release. Shift's release redraws page 3's labels, so the Visual button shows the new state.
- Song mode: the Pattern screen shows it while a song plays (it reads the playing pattern through
  `getPatternToUI` and starts from the seed only on Stop -> Play, so a pattern change in the song doesn't
  restart it). The Song screen keeps CE's pads.
- With the mod Off, or Visual Off: one byte compare per Pattern `update()` and per pad write; the LED
  driver runs CE's own flush.

## 8. Where the code goes

All of it is main-loop code. New files: `core/mods/visualizer.h`, `core/mods/visualizer.cpp`. Every CE hook
is marked `// MT:` and sits under `MT_HAS_VISUALIZER`.

| Hook | File | Runs in | What |
|---|---|---|---|
| Registry descriptor, switch lines | `modsRegistry.cpp`, `modsBuild.h`, `mods.h`, `configMenu.cpp` | main loop | Like Legato's: no record of its own (decision 3 changes that) |
| Play start | `mods::update()` (`TrackerImpl::update`) | main loop | Sees Stop → Play, from any screen; resets to the seed (decision 2) |
| Show/hide, events, frame | `cPatternEditor::update()` | main loop | Section 6's checks; section 5's reads; a frame every 40 ms |
| Hide | `cPatternEditor::stop()` | main loop | Before `clearGlobalPads` |
| Gate | `cMtPadsBacklight::setFrontLayer`, `setBackLayer`, plus a read of a pad's layers | main loop (see below) | Layers kept, LED write skipped while owned |
| Visual button | `modPatternButtons` in `fPatternEdit.cpp` | main loop (button events come from `updateHardware`) | Toggles, refreshes its second line |
| Short flush | `mtLED::update` (`platforms/imx/3rdparty/Leds/LedsDriver.cpp`) | main loop (`updateHardware` → `i2cBus4.update`) | Section 9 |

Callers checked so far: `padsBacklight` is used from interface modules and `Tracker.cpp`'s `update()`
(main loop). Before building, every caller of `setFrontLayer` / `setBackLayer` is traced up to an entry
point, as `CLAUDE.md` asks; if any is reachable from a MIDI handler, the gate is still safe there (it reads
one byte and writes a layer byte, which CE already does).

## 9. The LED bus

The pads' LED chip is on `LPI2C4` at 400 kHz with the pad keys and the battery gauge, and every transfer
blocks (`LPI2C_MasterTransferBlocking`), in the main loop. CE's flush, whenever any pad changed:

- `checkAndRepair`: 13 function registers read back, each a bank select plus a read: about 2.6 ms;
- a page select, then 180 bytes (enables, blink bits, PWM): about 4.2 ms.

About **6.8 ms** per flush. At 25 frames a second that would hold the main loop 17 % of the time, which
is what made the screen lag on 1.2.0. So, while the visualizer owns the pads (as vz6):

- every pad stays enabled (dark is level 0), so only PWM bytes change;
- the flush sends the page select and the changed PWM bytes (the dirty range the visualizer records, in
  runs, merged across gaps under 8 bytes): typically 5–20 bytes, **0.2–0.6 ms**; at most all 144, 3.3 ms;
- CE's `checkAndRepair` runs once a second instead of every flush (vz6 skipped it entirely while showing),
  then the page is selected again;
- the first flush after it appears, every flush while it's hidden, and the flush after a failed write are
  CE's own.

Note, not changed (CE's code): `checkAndRepair` loops to register `0x0D` while `functionRegBuff` has 13
entries, so it reads one byte past the array; when the chip differs, the write-back stores the same value
it read. Harmless as far as I can see; a follow-up for CE, not this mod.

## 10. Cost

**Audio interrupt: none.** No visualizer code runs there: no hook on the sequencer, the engine or the MIDI
handlers. The main loop only reads `actual_pos` and pattern bytes that the interrupt writes; it never
writes sequencer state and never waits on it. Evidence, in the tests (section 12): the emulator fails if
any visualizer function executes while the rig is inside the interrupt, and the rendered audio of a take
is compared sample for sample with Visual On and Off. On the unit: the Profiler with all 8 synth voices,
Visual On against Off.

**Main loop:**

Measured in the emulator (2026-12-03, a busy pattern, instructions counted, not timed):

- Visual Off, or the mod Off: 28 instructions per Pattern-screen update, nothing on the LED bus;
- Visual On: a frame (the steps read, the model, 48 pads, the pad writes) is about 24,500 instructions,
  and the LED driver's short flush about 2,100: about 27,000 every 40 ms, roughly 0.1 % of the CPU at
  528 MHz;
- LED bus, steady: about 610 bytes a second in 125 transfers (5 a frame), about 15 ms of bus time a
  second (1.5 %), plus CE's register check once a second (about 2.6 ms); the biggest steady frame was
  136 bytes (about 3 ms). The fade-in's first flush is CE's own (about 6.8 ms). Each transfer blocks the
  main loop, never the audio interrupt;
- on the unit (VZ5 against VZ6, 8 synth voices): the same interrupt load (42 % average) and the same
  longest main loop gap (8-11 ms) with Visual On and Off;
- `-fno-builtin`: no `floorf` (a real call); the integer part comes from a cast with a sign fix-up.

The stall-bound part: per frame the frame reads its ~600-byte state and 256-byte lattice (cached after
the first frame) and writes 48 levels; nothing touches sample memory.

**Memory** (estimates; `tools/mem_budget.py` gives the real figures at build):

| Region | Cost | What |
|---|---|---|
| SDRAM (`__NOINIT(EXTERNAL_RAM)`, zeroed by its init) | about 600 B | parameters and targets, lattice 256 B, last level per pad 48 B, last position per track 32 B, dirty range, timers |
| DTCM | 0 B planned | nothing per sample or per step; the driver's short-flush state lives in the mod's SDRAM block |
| ITCM | 0 B | not audio code |
| Flash | about 3–4 KB | code, the two descriptions, "Visualizer", "Visual" |
| Heap, OCRAM | 0 | |

**Display:** no new control. The Visual button is page 3's existing label for that slot (text and second
line, about 100 bytes of display list); the test checks page 3 with all four mod buttons stays under
`kFrameControlBytes` (8,172) with `displayList::overflows` at 0.

## 11. Decisions (approved 2026-12-02: all three as recommended)

1. **Turning it on and off live:** the page-3 **Visual** button (recommended), or vz6's
   Note+Instr+FX1+FX2 chord (more work and risk on CE, section 2).
2. **When the smoke starts from the seed:** at every Play from Stop (recommended: "always starts the
   same"), or only when the project is opened (it then carries on across Stop and Play).
3. **Where the seed comes from:** the project's name (recommended: no stored field; Save As and rename
   change the smoke, unsaved projects share one), or a seed stored in `mods.bin` (survives rename and
   Save As; more code and tests).
4. **A mode you turn on** (asked by the user after the first build, 2026-12-02): as in 1.2.0, the smoke
   is Off when a project opens. 1.2.0's four-button chord isn't free in CE, so **Shift + Pattern** (edit
   mode off, Pattern screen) turns it on or off, proposed and accepted; the Visual button stays. Song
   mode: fine if it works on the Pattern screen.

## 12. Tests

Read first: `docs/mt/PAST_FAILURES.md`. What applies: the page rig must call `update()` only while
`moduleRefresh` is set; the rig must prove it ran what it claims (print the visualizer's state and frame
count); a build tree synced without stale objects, and the fix found in the image (`nm`).

**Host** (`core/mods/tests/test_visualizer.cpp`, the existing Makefile):

- the C++ frames match the Python model's (`mockups_visualizer.py`) for the same seed and events, to one
  level;
- seed: the same name gives the same frames; names differing by one character give different lattices;
- no pad above the top level; no pad moves more than one level a frame; the fade-in;
- each input moves its own parameter the right way and slowly (no parameter jumps more than
  `dt / 5 s` of its distance a frame), and everything returns to the project's values with no events;
- garbage in: note -1 or 127, FX value 255, `dt` 0 or 10 s, an empty name: no NaN, nothing out of range.

**Emulator** (`tools/emu/test_visualizer.py`, full build and the `MT_NO_MODS` build, on the boot rig with
CE's `.psyn` engines on the fake card):

1. Config: the project switch and the default, saved like the other mods'.
2. Off: the pad writes and LED flushes are the same as plain CE's on the same steps.
3. On, playing: frames every 40 ms; pads within the top level; at most one level a frame; CE's own
   lights not shown; a pad pressed through `Interface::padPressed` at the pads brightness at once.
4. Hide and restore: edit mode, Rec, Pattern held, a step popup, the name keyboard, Stop (after the fade),
   leaving the screen, Visual Off. After each, every pad is exactly what plain CE shows at that moment.
5. Seed and reset: two Plays of a project give the same first frames; another name gives others.
6. Inputs: a pattern of high notes gives a finer field than low notes, FX1 values more warp, FX2 values
   sharper edges (measured on the frames).
7. **Nothing in the interrupt:** a code hook over the visualizer's functions fails the test if one runs
   with `in_interrupt` set; also under `--preempt`.
8. **Audio unaffected:** a take rendered with Visual On and Off gives the same samples.
9. LED bus: the real `mtLED::update` on a fake I2C controller (new rig work: the rigs fake the platform, so
   the driver doesn't run today). While showing, each flush is a page select and PWM runs, no reads except
   the once-a-second check; the fake chip ends up with exactly the driver's frame; hidden, CE's flush.
   Bus-busy share per second, against CE's flush at the same frame rate.
10. Display: page 3 with all four mod buttons under 8,172 bytes, `overflows` 0.

**Release tier:** `tools/run_tests.py --tier release` (with `--jobs 2` during the day; under 75 % CPU).

**Plain CE:** the `MT_NO_MODS` build byte-identical to upstream CE's at the merge base, as for every mod.

**Memory:** `python3 tools/mem_budget.py <axf>` on the mods build: real free space per region, above the
floors.

**Mockups:** `tools/docs/check_mockups.py` (passes once the firmware has the new labels).

**What the emulator can't show:** how the smoke looks (only the unit; the frame-rate and level-step checks
are proxies), real I2C timing and the chip's behaviour (the fake chip only follows the protocol), real
main-loop timing, and pad-key latency while frames are sent.

## 13. Hardware checks

On the recorder build (`MT_LOCKUP_RECORDER`, `build/TrackerPlus_MT_visualizer_diag.ptf`), with the
projects `tools/emu/make_visualizer_test_projects.py` writes (VZ1-VZ7, its docstring says what each
holds). The steps the user runs are in the report; in short:

- **VZ1** Off when the project opens; Shift + Pattern (no message) and the smoke fades in; the
  look (slow drift, no flicker); Stop fades it out; Play again starts the same; Shift + Pattern again
  gives the pads back; a held pad lights fully; edit mode (Rec) and holding the bottom bar's Pattern
  give CE's pads back at once, and Shift + Pattern in edit mode changes nothing; page 3's Visual button.
- **VZ2** another name: another smoke.
- **VZ3** busy: finer, swirlier and faster over a minute; pattern 0x02 settles it back.
- **VZ7** song: started on the Song screen, the smoke shows on the Pattern screen and carries on across
  the changes between 0x01 and 0x02; the Song screen keeps CE's pads.
- **VZ5** all 8 synth voices: the recorder's line for each Stop (interrupt average and slowest, longest
  main loop gap) with Visual Off, first play and a steady play, then On, two plays.

Left out, as asked: Break FX, performance mode, Export and per-mod Saving. VZ4 and VZ6 stay on the card
for re-checks; the mod's switch Off is the emulator's (every I2C byte as CE's).

## 14. Risks and what isn't checked yet

- The look is only judged on the unit. The numbers above are a starting point.
- The short flush changes how CE's LED driver talks to its chip while the visualizer shows. vz6 did the
  same on 1.2.0 and passed on hardware; CE's driver is the same code, but that is a reading, not a test.
- The bus is shared with the pad keys: frames of up to 3.3 ms could delay a key scan by that much.
  Measured in the emulator as bus share; felt on the unit (V4).
- Effort: S–M. Most of it is the emulator's LED-bus rig and the hide/restore cases.

## 15. As built

**Code** (all main loop; nothing in the audio interrupt):

- `core/mods/visualizer.h/.cpp`: the model (section 3, the same as `mockups_visualizer.py`'s, plus a
  1 s fade-out after Stop), the Pattern screen's glue (`patternUpdate`, `hide`, `tick`, the Visual
  button's press and second line) and the LED driver's three `extern "C"` hooks.
- `core/source/mtPadsBacklight.h/.cpp`: while `ownsPads()`, `setFrontLayer` and `setBackLayer` keep the
  layer and don't write the LED; `mtLevel` and `mtSetLed` for the mod.
- `platforms/imx/3rdparty/Leds/LedsDriver.h/.cpp`: the short flush (`mtShortFlush`), under
  `MT_LED_VISUALIZER` (Tracker+ mods builds only; nothing in an `MT_NO_MODS` or Mini build).
- `core/interface/patternEditor/fPatternEdit.cpp`: the Visual button (a hold-type page-3 entry), Shift +
  Pattern in `functPattern` (edit mode off), the hide in `stop()`, the call in `update()` with the
  screen's pads-free check (`visualizerPadsFree`).
- `core/interface/configEditor/configMenu.cpp`: the two switches and their descriptions (which name
  Shift + Pattern); `mods.h`, `modsBuild.h`,
  `modsRegistry.cpp`, `mods.cpp` (the `tick` in `mods::update`).

Where it differs from the plan: the state is 540 bytes, not about 600; the model fades out over 1 s
after Stop (section 6 said the pads go back after the fade; the Python model has no fade-out, so the
host test checks it on its own).

**Memory** (`tools/mem_budget.py`, against the Legato image `f6dfac9` merged): flash +5,136 B, SDRAM
+512 B (the 540-byte state, in `__NOINIT(EXTERNAL_RAM)`, zeroed by `init`), DTCM +56 B (`owned`, one
byte in .bss, and the two menu items), ITCM 0, OCRAM 0, heap 0. Free after it: DTCM 6,304 B (floor
4,096), SDRAM 605,492 B, ITCM 36,800 B, OCRAM 9,556 B.

**LED bus** (the emulator's fake chip, bytes on the wire with address and register bytes): CE's flush
276 B (its 13-register check and 180 bytes); the short flush 0–62 B a frame, 29 B on average, 97–139 B
on the frames with CE's once-a-second check. At 400 kHz that is about 6.2 ms for CE's flush, 0.65 ms
for an average frame and 1.4 ms at most (3.1 ms with the check). Real timing is for the unit.

**What ran:**

- Host (`core/mods/tests`, `make all`): every suite, `test_visualizer` 50 checks (the C++ model against
  the Python model's frames for three cases, seed, slew, fade in and out, inputs, garbage in),
  `test_registry` 370, the partial build 152.
- Emulator (`tools/emu/test_visualizer.py`, full build and `MT_NO_MODS` build): Config; the button
  (with all four mod buttons, page 3's text under page 2's); Off = CE (switch Off, Visual Off,
  stopped, pads in use: every I2C byte the same as the no-mods build's); seed (the lattice and values
  equal the Python model's for two names; Play starts from the seed again); showing through CE's own
  `padsBacklight`, `LedsImpl` and `mtLED::update` on a fake IS31FL3731 (fade in, one level a frame,
  top at 3/4 of the pads brightness, every pad enabled, CE's full flush first, then PWM-only flushes,
  the check once a second, CE's own lights kept but not shown, a pad pressed through CE's
  `Interface::padPressed` lit at once at the pads brightness and back to the smoke on release, a failed
  write recovered); hiding (pads in use,
  Visual Off, switch Off, leaving the screen, Stop after the fade: the chip shows CE's layers and CE's
  flush is back; performance mode doesn't show); inputs (notes, FX1, FX2, empty steps, a muted track);
  main loop only (no Visualizer instruction while the sequencer ticks, with a positive control; the
  notes sent and the patterns the same with it showing as Off); song (a song played with
  `playSongFromPosition` past two pattern ends: no restart, the gain and churn carry on); Shift + Pattern
  through CE's own `functPattern` (Off at open, On and Off with no message, Pattern alone, edit mode
  and the switch Off do nothing, Off while playing gives CE's pads, a project opening turns it Off).
  111 checks, 0 failures.
- `MT_NO_MODS` image byte-identical to `origin/modular` `cfad8d3`'s `MT_NO_MODS` image (`.ptf` sha256
  `f4103a89…`; before the merge, identical to `f6dfac9`'s, `43f7e65a…`).
- `tools/emu/test_lockup_recorder.py` on the recorder build: the play line names the project and lists
  Visualizer among the mods that are On.
- `tools/docs/check_mockups.py`: 84 images, 0 failures.
- The release tier (`tools/run_tests.py --tier release --jobs 2`, with the recorder build and the
  usual source project), on the final build (the pad fix and the merge): 0 failed of 62 run; the other
  5 of 67 were cached (plugin packs, sim kernel, dco6, inputs unchanged). The `visualizer` and
  `lockup recorder` jobs are among those run.
- The real boot path (`tools/emu/verify_card.py` on the recorder build, which now also presses
  Shift + Pattern and reports the Visualizer): all seven projects, opened by CE's own File > Open, are
  Off at open; after a real Shift + Pattern VZ1-VZ5 and VZ7 are On and, played, show the smoke (CE's
  `cPatternEditor::update` with the inlined pads-free check) from their own name's seed; VZ6 (the mod
  Off) stays Off and doesn't show. VZ7 is played in pattern mode there, not as a song.

**On the unit** (recorder build, the user's runs):

- 2026-12-02, first build: every step passed (VZ1-VZ7: Off at open, Shift + Pattern, the look, Stop and
  Play, edit mode, the Song screen, the page-3 button, VZ3's busy pattern and pattern change, VZ7 as a
  song). The user found CE's playback lights (instrument column) flashing over the smoke: fixed, as
  above. VZ6 (Off) and VZ5 (On), 8 synth voices: 42 % average interrupt, slowest 66-67 % and 64-65 %, no
  blocks over time, longest main loop gap 11 ms and 8-11 ms (that log didn't name projects: matched by
  order).
- 2026-12-03, with the fix and the merge: every step passed (no playback flashes in any column, a held
  pad lit at once and back on release, quick presses, Rec gives CE's pads, a pad released on the Song
  screen doesn't stay lit). VZ5 (On): 41 % average, slowest 67-68 %, no blocks over time, synth never
  over its limit, longest main loop gap 12-13 ms; VZ1 4-5 %, gap 5-11 ms. The gap is 1-2 ms above the
  first run's; with no VZ6 play on this image it isn't known whether that is the change or run-to-run
  spread. It is main-loop time, not the interrupt.

**Not checked in the emulator:** `visualizerPadsFree` is inlined into `cPatternEditor::update`: the
boot rig shows it true on a plain playing Pattern screen, but each condition that makes it false (edit
mode, Rec, a bottom button's pads, the step popups, the menu popup, the name keyboard) is checked on the
unit (the V4 steps); the LED rig calls `patternUpdate` with the answer. The audio
was not rendered with Visual On against Off: the check is that no Visualizer code runs in the
interrupt's sequencer tick and the notes sent are the same. The `--preempt` runs of the release tier
cover the interrupt firing inside main-loop code generally, not this mod's code specifically. The look,
the real bus timing, key latency and the CPU figures are the unit's.

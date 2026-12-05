# PNEM's QoL Mods: survey and port plan

Status: **approved 2026-12-04, building.** The user took every recommendation in section 9 ("Approve as
recommended"). Branch `mod/pnemqol`, cut from `origin/modular` `59df496` (CE `95333a0`). Telling PNEM is
the user's to do, before the merge into `modular`.

Source: P-N-E-M's fork of CE, [P-N-E-M/tracker-ce](https://github.com/P-N-E-M/tracker-ce), branch `main`
at `2da0abe` (tag `PNEMv2`, 2026-11-26). The fork is built on CE `998b06d` (2026-11-06); CE has moved
on by about 90 commits since, and some of them touch the same code (section 3). Every feature has its own
`feature/<name>` branch, merged into the fork's `main` after PNEM tested it on a Tracker+. There are no
PRs or issues on the fork, and none from PNEM on `polyend/tracker-ce`.

PNEM also designed and wrote the Song Loop mod already in MT+ (for 1.2.0, ported to CE here).

## 1. Summary

The user asked for two features: **Synth Mute** and **Align mute keys**. Both are small and fit MT+ well.
Six more of PNEM's additions are the same kind of small Pattern-screen or mixer convenience and fit in the
same bundle. The recommendation is one mod, **PNEM QoL**, with one On/Off for each item:

| In the bundle | What the user gets |
|---|---|
| Synth Mute | Mute or solo Synth 1-3 from the Global Mixer page; the headers show the synth model |
| Align mute keys | Shift + a button under the screen mutes the tracks you can see, not tracks 1-8 |
| Track wrap | Left on the first track goes to the last one, and back |
| Navigate within track | The arrows step through a track's columns before moving to the next track |
| 8 track view | The Pattern screen opens with 8 tracks; a tap on Pattern switches 8 and 4 |
| Delete note: full row | Delete on a note clears the whole row on synth and MIDI tracks too |
| ~~Pads 16~~ | Dropped while building: CE's `6ff1eaa` already shows every track up to Max tracks |
| Transpose in scale | The jog moves notes by steps of the project's scale, chords to the next chord |
| MIDI Mixer (optional, last) | A MIDI Track Mixer page on the Master screen for tracks 9-16 |

Left out: X FX, Loop Crossfade, WT Cycle and Build kit (each is a real feature, worth its own plan, not
a QoL item); Save instrument and the pad LED fix (CE has both now); Song Loop (MT+ has it); and the two
Performance-mode features (skipped, as asked). Section 2 gives every item and the reason.

Only Synth Mute (and the optional MIDI Mixer) runs anything in the audio interrupt. Everything else is
main-loop UI code. The bundle's expected cost: about 5-8 KB of flash, under 300 B of ITCM, under 64 B
of DTCM, nothing in SDRAM or OCRAM, no heap, and no measurable CPU (section 6).

## 2. Every addition, with a verdict

Sizes are the lines PNEM added and removed in `core/` (README lines left out). "Audio" means the change
runs in the audio interrupt or on the audio path. "Screen" means it changes what the screen shows.

| # | PNEM's addition (commit) | What it does for the user | Files and functions | Size | Screen | Audio | Verdict and reason |
|---|---|---|---|---|---|---|---|
| 1 | **Synth Mute** (`027e4d3`, README fix `88e425a`) | Global Mixer: the button under Synth 1-3 mutes or unmutes it on release; Shift + button solos it (the other two muted), again unsolos. Holding the button to change the gain doesn't toggle on release. A muted synth's label, bar and meter turn gray (also a part with no voices). Headers show the model (`ACD`, `ACD 2` when two parts share it, `Off`). The synth keeps running; its output and its delay and reverb sends fade to silence over one block. Not saved. | `synth_PolySynth.cpp/.h` `update`, new `applyMute`, `setMuted`, `isMuted`; `mtAudioEngine` `setSynthMuted`, `isSynthMuted`; `fMasterParams.cpp` `functSelectSynth1-3`, `changeSynthGain`, `setDefaultSynthGain`, new `toggleSynthMute`; `gMasterParams.cpp` `showMixerDelayReverbScreen`, `showLevelBar`, `showSynthGain`, new `isSynthGrey`, `makeSynthHeader` | +170 / -7 | Yes | **Yes**, `PolySynth::update` (ITCM) | **Port.** Asked for. Its audio half must be rewritten on CE's new `PolySynth::update` (section 5.1) |
| 2 | **Align mute keys** (`abceea3`) | Pattern screen, Shift + a button under the screen mutes (Shift + Rec + button: arms) the tracks on screen; the last track on screen is the last button. With tracks 6-9 on screen the buttons are tracks 2-9; in the 8-track view exactly the tracks on screen. The labels name those tracks. CE: tracks 1-8, or 9-16 with the cursor on a MIDI track. | `fPatternEdit.cpp` `functMuteTrack`, `functRecArmTrack`, new `pnemSoftkeyTrack`; `gPatternEdit.cpp` `showMuteButtons`, `showRecordArmingButtons` | +37 / -13 | Yes (labels) | No | **Port.** Asked for. Must also respect CE's new Max tracks (section 5.2) |
| 3 | **Track wrap** (`2f86d6b`) | Left on the first track goes to the last, Right on the last to the first; the view follows. Shift + arrows as in CE. | `fPatternEdit.cpp` `previousTrack`, `nextTrack`, new `pnemWrapTrack` | +38 | Cursor only | No | **Port.** Small. The last track must be CE's Max tracks, not 16 |
| 4 | **Navigate within track** (`7a59a21`) | The arrows step through Note, Instr, FX1, FX2 (or m, V) of a track before moving to the next track; in the 8-track view only the columns on screen. Shift + arrows and the column buttons as in CE. | `fPatternEdit.cpp` `changeActualStep`, new `pnemNavigateWithinTrack`, `pnemSetEditParam` | +100 / -5 | Cursor only | No | **Port.** Check against CE's newer m/V view (`bc7522d`), which PNEM's base doesn't have |
| 5 | **8 track view** (`6ee7247`) | After a start of the Tracker the Pattern screen opens with 8 tracks (CE's Note + Instr view); a plain tap on Pattern switches 8 and 4. Pattern + Note, Instr, FX1 or FX2 as in CE. | `fPatternEdit.cpp` `start`, `functPattern`, new `pnemTogglePatternView`; `patternEditor.h` | +45 / -1 (and the options code, row 19) | Yes | No | **Port.** Clashes with Visualizer's Shift + Pattern (section 4); guard it |
| 6 | **Delete note: full row** (`4831088`) | Delete on the Note column clears the whole row (note, instrument, FX1, FX2, volume, micro-move) on synth and MIDI steps too, as CE already does on sample steps. | `fPatternEdit.cpp` `functDeleteBackspace` | +5 / -1 | No | No | **Port.** One line |
| 7 | **Pads 16** (`7b52b17`) | With Config > General > Pads preview on Pattern, the pads show the notes of all 16 tracks (CE: 1-8). | `fPatternEdit.cpp` `lightUpPadBoard` | +2 / -1 | Pads | No | **CE has it** (found while building): CE's `6ff1eaa` loops `lightUpPadBoard` to `getProjectMaxTracks()`, so all 16 tracks show with Max tracks 16. Not ported |
| 8 | **Transpose in scale** (`15c31d7`) | Project Settings > Transpose: Chromatic (CE) or In scale. In scale, the jog moves notes by steps of the project's Notes scale from its Root note; a selection moves as a chord to the next chord of the scale. Octaves stay octaves. Saved with the project. | `mtSequencer_patternEdit.cpp` `changeSelectionNote`; new `pnemTranspose.cpp/.h`; `configMenu.cpp` (Project Settings item); `fProjEdit.cpp` `loadProjectValues`; `mtStructs.h` (2 bytes of padding in `strMtValues`) | +140 / -5 | Yes (one setting) | No (main loop only; its two callers are UI) | **Port.** Setting goes in `mods.bin`, not CE's padding |
| 9 | **MIDI Mixer** (`737b5e3`) | A fourth Master page, MIDI Track Mixer 3/4, for tracks 9-16: Mute, Shift = Solo across all 16 tracks (the Sample Track Mixer's Solo too), a level 0-127 that scales each note's velocity (not saved), and a meter from the velocities. Global Mixer becomes 4/4. | `mtSequencer.cpp` `sendMidiChordOn`, `sendNoteOn`, new `applyMidiTrackLevel`; `fMasterParams.cpp`, `gMasterParams.cpp` (a new page, page cycling, solo) | +419 / -9 | Yes (a new page) | **Yes**, per note-on (a few cycles) | **Optional, last stage.** Mute-related and useful, but it adds a page beside Master FX's hooks, changes CE's Solo, and renumbers the Master pages in Master FX's mockups. Your call (decision 2) |
| 10 | **X FX: tempo multiplier** (`553ee22`) | A new step FX, `X`, 1/8 to 8 times the tempo from that step until the next X, pattern or stop. MIDI clock out stays at the project tempo. | `mtSequencer.cpp` `tick`, `play_microStep`, `stop`, `cancelFxes`, `switchRamPatternsNow`, new `tempoMultiplierClock`, `applyPatternStartTempoMultiplier`; FX tables in `interfaceDefs.h`, `interfaceFxDesc.h`, `mtStructs.h` | +164 / -8 | Yes (FX list) | **Yes**, the sequencer clock | **Not in this bundle.** A new FX (type 200 in pattern files), new `double` math in `Sequencer::tick`, up to 8 times the sequencer's interrupt work at X 8, and it meets Global Swing, Humanize, Track Length, Interpolate, Legato, Song Loop, export and MIDI clock. Worth its own plan |
| 11 | **Loop Crossfade** (`184f3a2`) | A Crossfade time per instrument for Forward and Backward Loop: the loop end fades into its start. Sample Playback's buttons get two pages in those modes. Saved in the instrument (padding). | `play_memory_loop_forward.cpp`, `play_memory_loop_backward.cpp`, `play_memory.h`, new `loopCrossfade.cpp/.h`; `fSamplePlay.cpp`, `gSamplePlay.cpp`; `mtStructs.h` (`strInstrument` padding) | +699 / -43 | Yes | **Yes**, the sample players' inner loop | **Not in this bundle.** A sound feature in the hottest loop: during the fade each sample reads sample memory twice, and SDRAM traffic is what limits the unit. It shares `play_memory.h` and the Sample Playback screen with Slice Loop. Worth its own plan |
| 12 | **WT Cycle** (`3e50d30`) | A Sample Editor effect after WT Smoother: builds a wavetable of one cycle per position from a pitched sample. | new `mtEffectWavetableCycle.cpp/.h`, `pnemFft.h`; `mtSampleEditorEngine`, `ptfx_manager`, `fSampleEdit.cpp` | +777 / -5 | Yes (effect list) | No (offline) | **Not in this bundle.** Better as a `.ptfx` plugin for CE's Sample Editor SDK, with no firmware change at all |
| 13 | **Save instrument** (`41de180`) | Sample Loader: More > Save instrument writes a `.pti` anywhere on the card. | new `InstrumentFileSave.cpp/.h`, `pnemSaveInstrument.cpp`; `fSampleImport.cpp`, `gSampleImport.cpp`, `FileBrowser`, `fileManager` | +861 / -14 | Yes | No | **CE has it.** CE `1c9b595` added Save .pti (Instrument Effects, page 2 of Instrument Parameters) with the global file browser |
| 14 | **Build kit** (`2fbf125`) | Sample Loader: a run of instruments becomes one Beat Slice instrument (a drum kit), saved as `.pti`. | `InstrumentFileSave`, `pnemSaveInstrument.cpp`, `fSampleImport.cpp` | +373 / -58 on top of row 13 | Yes | No | **Not in this bundle.** It sits on row 13's code and the old Sample Loader; CE rebuilt the loader on its file browser (`632c098`). A rewrite on CE's Save .pti; worth its own plan |
| 15 | **Pad LEDs fix** (`004026b`) | Keyboard pads go dark again after a press. | `mtPadsBacklight.cpp`, `mtLED.cpp` | +24 / -80 | Pads | No | **CE has it.** PNEM took CE's own `1343677` early; the files equal CE's `main` |
| 16 | **Song Loop & Queue** (`fdc4d8c`, README `d63ae08`) | PNEM's own CE port of Song Loop. | new `songLoop.cpp/.h`; `fSongEdit.cpp`, `gSongEdit.cpp`, `songPlayer.cpp`, `songTimer.cpp`, `display.cpp`, `mtSequencer.cpp`, `fileManagerSong.cpp` | +841 / -20 | Yes | Yes | **MT+ has it** (Song Loop, from PNEM's 1.2.0 sl4). PNEM's CE version changes a few rules: Undo works during a block, the song grid's Delete, Copy and Paste work, and Play Song with a block plays from the block's start and drops it. Those could be a Song Loop 1.1 later; not part of this bundle |
| 17 | **Performance Scenes** (`3bd7b52`, fix `4c7b0ea`) | A Performance column type whose pads recall three scenes of the other columns. | `performanceEngine`, `performanceFx`, `fPerformance`, `gPerformance`, `mtConfig.cpp`, `fProjEdit.cpp` | +364 | Yes | Yes | **Performance mode, skipped** |
| 18 | **MIDI CC in Performance** (`86cdb12`, rest value `a45a012`) | Performance column types MIDI CC A-F that send CCs to external gear; the top pad is the rest value. | new `perfMidiCc.cpp/.h`; `performanceEngine`, `performanceFx`, `mtSequencer.cpp`, `mtConfig.cpp`, `fProjEdit.cpp` | +325 / -23 | Yes | Yes | **Performance mode, skipped** |
| 19 | **Options in Config > General** (`6ee7247`, `3b82752`) | The On/Off items for rows 2-6, stored as bits in a padding byte of CE's config. | new `pnemOptions.cpp/.h`; `configMenu.cpp`, `mtConfig.cpp`, `mtStructs.h` | +100 / -30 | Yes | No | **Not ported as is.** MT+ keeps settings in `mods.cfg` / `mods.bin` and its own Config groups (section 5.0) |
| 20 | Edition name, README, release notes (`ff9db9b`, docs branches) | Builds "PNEM" editions. | `version.mk`, `README.md` | small | No | No | **Not applicable** |

### 2.1 The fork's other branches

All 26 branches were fetched. Every `feature/` and `fix/` branch is merged into the fork's `main`, and
the `docs/` branches only change the README, so `main` holds everything above. Nothing is unmerged.

## 3. What CE changed under PNEM's code since `998b06d`

These CE commits touch the same code, so nothing here can be cherry-picked; each item is rewritten on
today's CE, following PNEM's design:

- `7482cc8`, `0238786` (2026-11-14/15): `PolySynth::update` rewritten (+514/-350): the null-is-silence
  graph, `prepareSilentInstrument` skips, `part_clip`, the realtime budget. Synth Mute's audio part moves
  (section 5.1).
- `6ff1eaa` (2026-11-19): **Max tracks** (4, 8, 12, 16) per project. `functMuteTrack` now refuses tracks
  at or past `getProjectMaxTracks()`. Align mute keys and Track wrap use 16 tracks
  (`kAllTracks`) and must use the project's maximum instead. The same commit made Pads 16 CE's own.
- `bc7522d` (2026-11-06, not in PNEM's base): the m/V and FX1/FX2 views. Navigate within track's column
  order needs checking on it.
- `1c9b595`, `632c098` (2026-11-22/23): Save .pti and the Sample Loader rebuilt (rows 13 and 14).
- `ca039dc5` (2026-11-18) added a field to the config; PNEM's padding byte in `strGeneralValues` is not
  used here anyway (section 5.0).

## 4. Against MT+'s mods

Checked against every mod on `modular` (`core/mods/`, the `// MT:` hooks, and `mods.h`):

| MT+ mod | Shared ground | Result |
|---|---|---|
| **Synth FX** | `PolySynth::update`: `holdsPart` keeps a part rendering for its effect tail; `synthfx::run` runs before the sends and fader | Synth Mute goes **after** `synthfx::run`, so a muted part's effect is muted too, and doesn't change `holdsPart` |
| **Master FX** | Global Mixer page: no MT hooks on it (Master FX hooks the Master and Limiter pages). Master FX ducks synth parts at their amplifiers; its slots take the synth sends | Synth Mute: no shared code; muted sends are silent in the plugin slots as in CE's. MIDI Mixer adds a page and renumbers "Master 1/3" in Master FX's mockups (decision 2) |
| **Synths** (WAVE, PHASE, DCO6) and CE's OXIDE | `getSynthName` | The model headers work for any engine; check width with `OXIDE 2`, `DCO6 2` |
| **Resample** | Its Trk Record takes the master; CE's `Sequencer::setSynthMute` (the Sample Recorder's note gate, used by Resample) | Different thing with a similar name; Synth Mute's names avoid `setSynthMute`. A muted synth is silent in a Trk Record take, as you'd hear it |
| **Visualizer** | Shift + Pattern turns it on; it owns the pads while it shows; reads track mutes | Both use the Pattern button, at different moments: Visualizer acts on the press when Shift is held, 8 track view on the release when no column was chosen, without looking at Shift. Unguarded, one Shift + Pattern would turn the Visualizer on and also switch the view. Fix: note at the press whether Shift was held, and skip the view switch on that release (Shift is often let go first, so checking it at the release isn't enough). Pads 16: no clash (Visualizer draws over the pads only while it shows) |
| **Variable Track Length**, **Humanize**, **Copy to New** | Page 3 buttons and the cursor's track in the Pattern screen | No shared code. Navigate within track and Track wrap move the cursor through CE's own functions, so Trk Len's label still follows the cursor's track |
| **Song Loop** | None (Song screen) | None |
| **Interpolate** (on `mod/interpolate`, not merged) | `configMenu.cpp` group counts; `mtSequencer.cpp` | Only the menu counts overlap; whichever merges second adjusts them |
| Global Swing, Color Song, Slice Loop, Legato, Templates | None | None |

Nothing in the bundle is already in MT+ or CE except rows 13, 15 and 16 above.

## 5. Proposed mod

### 5.0 Layout and settings

**One mod, `pnemqol`, id 17, `MT_HAS_PNEMQOL`.** Config name **PNEM QoL**. Code in `core/mods/pnemqol.cpp/.h`,
hooks one or two lines each, marked `// MT:`, as every mod. With the mod Off, every hook falls through to
CE's code; an `MT_HAS_PNEMQOL=0` build has none of it.

Under it, one On/Off per item (PNEM's own defaults: Off for anything that changes how an existing
control behaves; On for things that only act when you use them):

| Item | Default | Where its setting lives |
|---|---|---|
| Synth Mute | On | the switch: see decision 3 |
| Align mute keys | Off | the switch |
| Track wrap | Off | the switch |
| Navigate within track | Off | the switch |
| 8 track view | Off | the switch |
| Delete note: full row | Off | the switch |
| Transpose | Chromatic | the project (`mods.bin` record), as PNEM saves it with the project |
| MIDI Mixer (if wanted) | Off | the switch |

**Recommended scope (decision 1): device-wide**, like Project Templates. The Pattern-screen items are
habits of the hands: the arrows and mute buttons shouldn't change from one project to the next, and PNEM
made them device settings in Config > General. So the On/Off switches live in Config > Mods > PNEM QoL
(the PNEM QoL switch and six items) and in `mods.cfg` (a new record). Transpose, a musical setting, stays per project
in Project Settings > PNEM QoL > Transpose and `mods.bin`. The other choice is MT+'s usual per-project
set, with the items' defaults in Config > Mods.

PNEM's own option byte in CE's config padding is not used: MT+ keeps CE's formats untouched, and CE has
since started adding config fields.

Synth mutes themselves are **not saved**, as in PNEM's design: all three synths play when a project opens
(decision 3).

### 5.1 Synth Mute

- **UI** (main loop): `functSelectSynth1-3` release, `changeSynthGain` and `setDefaultSynthGain` (the
  "gain changed, don't toggle" flag), `showMixerDelayReverbScreen`, `showLevelBar`, `showSynthGain`. As
  PNEM built it, with two changes: the header is built in a `char` buffer, not `std::string` (mods use no
  heap; CE's `getSynthName` already returns a `std::string`, so the hook copies it once into CE's
  10-byte `synthVoiceLabel`, which holds `OXIDE 2`), and the labels use the Mute / Unmute / Solo /
  Unsolo strings CE already draws on that page (`showMixerDelayReverbScreen`).
- **Audio** (`PolySynth::update`, ITCM): per part a mute flag (set from the main loop) and a gain. After
  `synthfx::run`, if the target differs from the gain, the block's output and send buffers ramp over the
  block (PNEM's `applyMute`). While fully muted, the recommended version sends nothing for the part
  instead of multiplying by 0: with `AUDIO_NULL_IS_SILENCE` the mixer, sends and Master FX then skip it,
  so a muted synth costs less than a playing one. The engine still renders, so voices, envelopes and LFOs
  run on as PNEM intended.
- **New since PNEM's base, must be handled:** when CE skips a silent part (`prepareSilentInstrument`, no
  voices, or loading), the gain must jump to the target. Otherwise a note that starts on a part muted
  while it was silent fades from 1 to 0 over its first block and leaks about 3 ms of sound. PNEM's code
  predates this skip (CE `0238786`, 2026-11-15).
- **Export** renders with the mute as set, like CE's track mutes. To confirm on CE's render path
  (`AudioStream::renderMode`).

### 5.2 Align mute keys

- `functMuteTrack`, `functRecArmTrack`, `showMuteButtons`, `showRecordArmingButtons`: the softkey's track
  from one function, as PNEM's `pnemSoftkeyTrack`: first = first track on screen + tracks on screen - 8,
  at least 0; buttons past the project's Max tracks show nothing and do nothing.
- Today's CE handler indexes `trackMute[button]` and `midiTrackMute[button]`; the hook replaces both with
  the track's own index, as PNEM did.
- To check: the labels are drawn when Shift goes down. If the view scrolls while Shift is held, they must
  redraw (CE's own refresh may already do it).

### 5.3 Track wrap, Navigate within track, 8 track view, Delete note: full row

- Track wrap: `previousTrack` / `nextTrack`, without Shift, at track 0 or Max tracks - 1.
- Navigate within track: `changeActualStep` left/right, before CE's `previousTrack` / `nextTrack`; works
  with Track wrap through them. Column order rechecked on CE's m/V view.
- 8 track view: `start` (once per boot) and `functPattern` release; not when Shift is held (Visualizer),
  and check with Max tracks 4.
- Delete note: full row: `functDeleteBackspace`, `ELEMENTS_ALL_NO_PREFERENCES` on the Note column.
- Pads 16: dropped, CE has it (`6ff1eaa`).

### 5.4 Transpose in scale

`changeSelectionNote`: in scale, each note (or a selection, as a chord) moves to the next scale step from
the project's Notes scale and Root note; octave moves unchanged. PNEM's `pnemTranspose` logic moves into
`core/mods/` where host tests can reach it. Setting in Project Settings > PNEM QoL > Transpose
(Chromatic / In scale), saved in `mods.bin`.

### 5.5 MIDI Mixer (only if decision 2 says so)

A fourth Master page as PNEM built it, behind its own switch, Off by default. The velocity scaling hook in
`sendNoteOn` / `sendMidiChordOn` runs in the interrupt: a table read and a multiply per note, state 16 B
in DTCM. With the switch Off, Master keeps CE's three pages and CE's Solo.

## 6. Cost on the device

Estimates, to be replaced by `tools/mem_budget.py` figures after the build:

- **Flash:** about 5-8 KB for the UI hooks and logic (PNEM's whole bundle, minus the options code); MIDI
  Mixer adds about 4 KB.
- **ITCM:** under 300 B (the mute check and ramp in `PolySynth::update`, which is `AUDIO_CORE_RAM`).
- **DTCM:** under 64 B (three mute flags, three gains, the option bits; MIDI Mixer's 16 B more).
- **SDRAM, OCRAM, heap:** none.
- **CPU in the interrupt:** per block, a flag test per synth part. During a mute change, one block's
  ramp over 2-4 buffers of 128 floats per part: about 1,000 cycles, under 0.1 % of a block, in buffers
  that live in internal RAM (to confirm in the `.map`), so no SDRAM traffic. A fully muted part sends
  nothing, which saves downstream work. MIDI Mixer: a few cycles per note-on.
- **Display lists:** no new controls. Synth Mute and Align mute keys change the text and colors of
  existing labels, so the frame grows only by a few characters.

## 7. Build order

On a new branch `mod/pnemqol` from `origin/modular`, one commit per stage (on the user's OK):

1. **Scaffold:** id 17, `MT_HAS_PNEMQOL`, registry, Config > Mods line and the PNEM QoL group, the
   `mods.cfg` record (or `mods.bin`, per decision 1), host tests for the store.
2. **Synth Mute:** the only interrupt work, so first, and measured first.
3. **Align mute keys.**
4. **Track wrap, Navigate within track, 8 track view, Delete note: full row** (they meet in the
   same functions, so together).
5. **Transpose in scale.**
6. **MIDI Mixer**, if wanted.
7. **User page and mockups** (section 8.4), README row, `CE_PORT_PLAN.md` entry, release tier, device run.

## 8. Tests

Read `PAST_FAILURES.md` for this plan. What applies: the page rig must call a screen's `update` only while
`moduleRefresh` is set; device projects must be opened by the card's firmware before the steps are
written; sends must be checked on the right channel too (the send-leak failure); the rig must say what it
ran.

### 8.1 Host (`core/mods/tests/test_pnemqol.cpp`)

- Softkey to track: every first-visible track, 4- and 8-track view, Max tracks 4, 8, 12, 16, MIDI and
  sample cursor; Off gives CE's mapping.
- Wrap targets and the column walk for each view mask and Max tracks.
- Transpose: every scale in CE's list, every root, single notes, chords, notes outside the scale, the top
  and bottom of the note range, Chromatic as CE.
- Mute ramp: gain per sample, the last sample at the target; the silent-skip jump.
- Headers: shared models get the slot number; buffer never overflows.
- Settings record: read, write, damaged, missing.

### 8.2 Emulator (`tools/emu/test_pnemqol.py`, full build, CE's `.psyn` engines on the fake card)

- Global Mixer: button release mutes and unmutes; Shift solos and unsolos; a gain change while held
  doesn't toggle; labels, colors and headers as the mockups show.
- Audio: a muted part's output **and both sends** are silent (left and right), the unmute ramps without a
  step, a part muted while silent doesn't leak its first block, Synth FX on a muted part is silent, Master
  FX slots get no muted sends. The rig hooks only CE's open `PolySynth` host; the engines stay a black box
  (output level only).
- Pattern screen: Shift + softkeys mute the right tracks for each view, scroll and Max tracks; Shift +
  Rec arms them; wrap; the column walk; Delete on a synth and a MIDI note;
  Shift + Pattern with Visualizer on doesn't switch the view.
- Transpose through the jog on the Pattern screen, saved and reopened.
- Off: every hook gives the same result as the `MT_NO_MODS` build (note for note, audio block for block).
- Pairs: with Synth FX, Master FX, Resample Trk Record, Visualizer, Track Length.

### 8.3 Release tier, then the device

`tools/run_tests.py --tier release --jobs 2` first, then `DEVICE_TEST_LADDER.md` on the lockup recorder
build. The device list will be short (about 10 minutes), with generated projects:

- **QOL1:** three synth parts playing (8 voices in total), each with delay and reverb sends, one with a
  Synth FX slot: mute, solo, unmute while playing; listen for clicks and leaks; the recorder logs CPU.
- **QOL2:** 16 named tracks, Max tracks 16: Align mute keys in both views, Track wrap, Navigate within
  track, Delete note, Transpose.
- **QOL3:** the same with Max tracks 8.

What only the unit can show: clicks on mute and unmute, real CPU with the mute on, and how the keys feel.

### 8.4 User page and mockups

The bundle changes the screen, so it needs `docs/mods/pnemqol.md`, linked from the README's Mods table,
with SVG mockups in `docs/mods/img/` before it can merge into `modular`:

- `pnemqol-mixer.svg` (synth headers with models, Mute labels, one synth muted in gray),
  `pnemqol-mixer-solo.svg` (Shift held: Solo / Unsolo);
- `pnemqol-pattern4.svg` (Shift held, tracks 7-10 on screen, buttons tracks 3-10),
  `pnemqol-pattern8.svg` (8-track view, tracks 5-12);
- `pnemqol-config.svg` (Config > Mods > PNEM QoL), `pnemqol-transpose.svg` (Project Settings);
- MIDI Mixer's page, and Master FX's mockups updated, if it goes in.

Every label copied from the firmware's strings; what the mod adds or changes outlined.

## 9. Decisions for you

1. **Which items.** Recommended: rows 1-8 (Synth Mute, Align mute keys, Track wrap, Navigate within track,
   8 track view, Delete note: full row, Transpose in scale; Pads 16, row 7, turned out to be CE's own).
2. **MIDI Mixer:** in the bundle as the last stage, behind its own switch? Recommended: leave it for later,
   to keep the bundle small and away from Master FX's pages.
3. **Synth mutes saved with the project?** Recommended: no, as PNEM designed it.
4. **Scope:** device-wide switches (recommended, like Templates) or per project like the other mods.
5. **One mod or several?** Recommended: one mod with an On/Off per item. The other choice is two mods,
   "Synth Mute" (mixer) and "PNEM QoL" (Pattern screen).
6. **Telling PNEM.** Their code is under CE's licence, so the port is allowed; telling them first would be
   a courtesy, as with Song Loop's PR.

## 10. Licence and credit

- The fork has no licence of its own: its README says CE's `LICENSE` (MIT with CE's wholesale clone
  restriction) and `NOTICE.md` apply, and the fork leaves both files unchanged. PNEM's commits are under
  those terms, the same as MT+'s fork as a whole, so porting them is allowed. The closed synth engines
  aren't involved.
- Credit as for Song Loop:
  - file headers in `core/mods/pnemqol.*`: "after P-N-E-M's PNEM CE (github.com/P-N-E-M/tracker-ce,
    PNEMv2)";
  - each Config > Mods item's description: "by P-N-E-M";
  - the README row and the user page: "Designed by P-N-E-M for their CE fork".

## 11. Not checked

- Nothing was built or run: every cost in section 6 is an estimate from the code.
- PNEM's features were read in the source, not run (their `.ptf` wasn't downloaded).
- Whether CE redraws the mute labels when the view scrolls with Shift held (5.2).
- Navigate within track on CE's newer m/V view (`bc7522d`).
- Where `PolySynth::update`'s temporary buffers sit in memory (section 6 assumes internal RAM).
- Export with a muted synth (5.1).
- The differences between PNEM's CE Song Loop and MT+'s were read from PNEM's README and comments only.

## 12. As built (2026-12-04)

Built on `mod/pnemqol` from `59df496` (`origin/modular`, CE `95333a0`), uncommitted until the user's OK.

### 12.1 What went in

- **Registry:** `Mod::pnemqol` = 17, `MT_HAS_PNEMQOL`, record 18. The unit's switch is `defaults[17]` in
  `Mods/mods.cfg`; the six items are their own `mods.cfg` record (a byte each, a longer or shorter record
  from another build keeps the items both know). Transpose is the project's `mods.bin` record 18 (1 byte).
  Config > Mods > PNEM QoL (the switch, then the items) and Project Settings > PNEM QoL > Transpose.
  The PNEM QoL switch starts Off; Synth Mute starts On under it, the other items Off (section 5.0).
- **Files:** `core/mods/pnemqol.{h,cpp}` (the rules, host-tested), `pnemqolCe.cpp` (the hooks into CE's
  screens, main loop), `pnemqolMute.h` (the interrupt's part: three flags and three gains, 16 B, and the
  fade in ITCM). CE files: `synth_PolySynth.cpp`, `fMasterParams.cpp`, `gMasterParams.cpp`,
  `fPatternEdit.cpp`, `gPatternEdit.cpp`, `mtSequencer_patternEdit.cpp`, `configMenu.cpp`, each hook
  behind `#if MT_HAS_PNEMQOL` with CE's code in the `#else`.
- **Synth Mute's audio** (`PolySynth::update`): after `synthfx::run` and the budget check, `mute::apply`
  fades L, R and both sends over the block when the target changes; a muted part that has settled
  releases its blocks instead of sending them (`AUDIO_NULL_IS_SILENCE`), and in render mode sends a
  zeroed block instead. On CE's skip paths (loading, no voices, `prepareSilentInstrument`, the cooldown and
  budget returns) the gain jumps to the target, so a note on a part muted while silent doesn't leak.
- **The headers** come from CE's `Synth::getSynthName` ("Synth 2 (ACD)"), as CE's title bar takes them: a
  `std::string` built and freed in the main loop, the only heap use, and CE's own. All three are read when
  part 0's header is drawn, then cut into `synthVoiceLabel`'s 10 bytes.
- **Pads 16** was dropped: CE's `6ff1eaa` already has it.
- **Credit:** the file headers, the PNEM QoL switch's description ("by P-N-E-M"), the README row and the
  user page ("Designed by P-N-E-M for their CE fork"). The items' own descriptions don't repeat it: they
  are one group under the switch.

### 12.2 Memory (`tools/mem_budget.py` on the full build)

Free: ITCM 36,352 B, DTCM 5,896 B, OCRAM 9,556 B, SDRAM 605,492 B, all above the floors. The mod's own
symbols: flash 4,039 B, DTCM 392 B (mostly the Config menu's items; the mute state is 16 B), ITCM 122 B
(the fade). The hooks' growth inside CE's functions wasn't measured apart (no build without the mod was
compared).

### 12.3 Tests

All on the full build (`build/emu/TrackerPlus_MT_full.axf`, CE reference `TrackerPlus_ref_full.axf`) unless
named. Everything below ran in the emulator or on the host. Nothing has run on the unit.

- **Host tests** (`core/mods/tests/test_pnemqol.cpp`): 135 checks, 0 failures. The rules: the switch and
  items, the `mods.cfg` record (missing, shorter, longer, damaged), the Transpose record, the align
  mapping, wrap and column moves, scale steps.
- **Emulator** (`tools/emu/test_pnemqol.py`, run by `run_tests.py` as `pnemqol`): 87 checks, 0 failures.
  - config 10: the lines of Config > Mods > PNEM QoL and Project Settings > PNEM QoL, and their bytes.
  - sound 17: the real `PolySynth::update` with CE's factory engines (ACD, PERC). A mute silences the part,
    sends included; the fade has no step bigger than the note's own; a part muted before its note
    is never heard; a part beside a muted one is sample for sample as in plain CE.
  - mixer 19: Global Mixer 3/3's handlers and labels: mute, solo, unsolo, gain turned while held,
    Synth Mute Off and the switch Off as CE, another page, the headers, a project load resets.
  - pattern 30: Align mute keys (4 and 8 views, Max tracks 4 and 12, labels after a scroll); Off
    matches the CE build button for button. Track wrap; Navigate within track; 8 track view's tap.
  - transpose 11: In scale steps, chords, out-of-scale notes, octaves, Chromatic.
- **Release tier** (`tools/run_tests.py --tier release --jobs 2`, 68 jobs): 66 passed. 2 failed, both in
  older tests that read Config > Mods names from each child's own name field. PNEM QoL is the first
  mod whose Config > Mods line is a group, and a group keeps its name elsewhere. What the firmware
  shows: the list is `childsNames` (`cMenuGroup::getNames`), which has "PNEM QoL" in A–Z order. The
  fixes, then each rerun alone, 0 failures:
  - `test_step0.py`: Project Settings has 16 items with PNEM QoL built (its Transpose group last).
    PNEM QoL is counted device-wide like Templates, read from `childsNames`.
  - `test_copypattern.py`: the A–Z check reads `childsNames`.
  - Found while reading the logs: the pattern section's first rig runs on the CE build. There, the
    tracklen rig's own size check printed a `FAIL` that `test_pnemqol.py` didn't count. The CE build's
    `strTrackerPattern` is 32 B shorter: no `pastLengthRows[16]` (`MT_HAS_TRACKLEN`, at the struct's end,
    unused by the rig). That build is now checked against its own size, and the test now fails when a
    borrowed rig's check fails.
- **Mockups:** `tools/docs/check_mockups.py`, 90 images, 0 failures.
- **Device projects** (`tools/emu/make_pnemqol_test_projects.py`): each opened in the boot rig on the
  diagnostic build (`verify_card`), no failures. QOL1: parts DIRT, ACD, ACD; Overdrive on Synth 3 FX1;
  8 notes. QOL2: 19 notes. QOL3: 11 notes; Max tracks 8 holds.

### 12.4 Not checked

- **Device (ran 2026-12-05, 12.5):** clicks, CPU, the buttons and screens, 8 track view after a power
  cycle, Delete, Rec arming and Synth FX on a muted synth. All passed by the user's run; the log's limits
  are in 12.5.
- **Device gap:** no reading of the same project on the same base without PNEM QoL, so the mute's own CPU
  cost isn't separated (analysis: a gain per sample over 4 buffers, only on a block where the mute
  changes).
- **Analysis gap:** max stack 8,469 B is higher than the last reading in `CE_FIRMWARE_MAP.md`, 7,733 B on
  2026-11-18. Two CE merges and Visualizer came in since, so the rise isn't pinned on PNEM QoL. It is 41 %
  of the 20,480 B stack.
- **Emulator gap:** Delete note: full row isn't run in the emulator. It's one argument to CE's
  `deleteStep` (`ELEMENTS_ALL_NO_PREFERENCES`), read by analysis only. Passed on the unit (QOL2 step 0x0C).
- **Emulator gap:** Rec + Shift arming the aligned tracks. Only the mute targets run. Analysis: the same
  mapping feeds both. Passed on the unit (QOL2).
- **Emulator gap:** Synth FX on a muted part. The fade is applied after `synthfx::run`, by analysis.
  Passed on the unit with Overdrive on Synth 3 (QOL1).
- **Emulator gap:** render mode (Export), where a muted part sends a zeroed block. Not run. Export is
  left out of the device lists.
- **Analysis gap:** QOL1 is loud: per-block peaks of 14k–32k at −21 dB gain. The cause wasn't found;
  likely the source project's master settings. The device steps say to keep the volume low.
- **Analysis gap:** the hooks' size inside CE's functions (12.2).
- **Emulator gap:** Navigate within track on the Pattern screen's other views (m/V). Only the 4- and
  8-track views ran.

### 12.5 Device run (2026-12-05)

Recorder build `TrackerPlus_MT_diag.ptf` from this branch's `d90bfa5` source, the 30-step list with the
projects from `tools/emu/make_pnemqol_test_projects.py` (QOL1 synth mute, QOL2 16 tracks, QOL3 8 tracks),
every PNEM QoL line On. The user reported every step passed. `/mfx_log.txt`, 39 lines:

- **QOL1 synth mute**, 5 plays (10, 26, 16, 6, 23 s), voices 4 2 2, Synth FX On: audio interrupt average
  36–37 %, slowest 54–57 %, 0 of 28,670 blocks over time, the synth never over its limit, pool peak 19 of
  80, longest main-loop gap 58 ms (play 2, the others 1–10 ms), free heap 71,156–72,844 B, max stack
  8,469 B. The first play read no higher than the rest.
- **QOL2 16 tracks**, 34 lines of "play 0 s" (39–219 blocks each): average 12–13 %, slowest 24–27 %,
  0 over time, free heap 73,376 B. These are short starts while editing with Rec on, not long plays.
- **QOL3 8 tracks:** no line. Its steps play nothing, so the log confirms nothing there beyond the user's
  report.
- The log's "mods on" listed Synth FX and Templates but not PNEM QoL: the recorder read PNEM QoL's
  per-project switch, which is always 0. Fixed after the run (`lockupRecorder.cpp` counts it from
  Config > Mods like Templates; `test_lockup_recorder.py` now checks both device-wide mods with their
  project switches at 0; it passed on the rebuilt recorder build). The run's figures are unaffected.
- No lockup, fault or block over time in any line.

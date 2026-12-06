# PNEM CE's remaining features: feasibility for MT+

Status: **survey, 2026-12-05.** Since then, item A of section 2 shipped as Song Loop 1.1 (`songloop-1.1`, modular
`8f19b13`, passed on the unit 2026-12-06, CE_PORT_PLAN.md 3.9), and items B, C, E and F as Song Loop 1.2
(`songloop-1.2`, passed on the unit 2026-12-06). Nothing else is built. Every finding below comes from reading code:
P-N-E-M's fork ([P-N-E-M/tracker-ce](https://github.com/P-N-E-M/tracker-ce), `main` at `2da0abe`, tag
PNEMv2, built on CE `998b06d`; unchanged since 2026-11-26) against MT+'s `modular` at `4dc5baa` (CE
`95333a0` plus every merged mod, PNEM QoL 1.0 included).

PNEM QoL 1.0 already has seven of PNEM's features (docs/mt/PNEM_QOL_PORT_PLAN.md, section 2). This survey
covers the rest. All of it is P-N-E-M's design and code; whatever is ported gets the same credit as PNEM
QoL (NOTICE.md section 10, the user page, the README row).

## 1. Summary

Ease: 1 = a few lines, 5 = a rewrite with open questions. Risk is to the unit: the audio interrupt,
timing, saved data, the SD card.

| # | Feature | What it is | Ease | Risk | Value | Recommendation |
|---|---|---|---|---|---|---|
| 1 | **Song Loop changes** | PNEM's own CE Song Loop: decides the next pattern once, Undo during a block, Play Song from the block's top, and more | 2 | Medium (pattern-end path) | High | Done: A in **Song Loop 1.1** (2.1), B, C, E and F in **Song Loop 1.2** |
| 2 | **MIDI Mixer** | A MIDI Track Mixer page for tracks 9-16: mute, solo, a velocity level, meters | 3 | Low | Medium-high | **A new PNEM QoL item**, Off by default |
| 3 | **WT Cycle** | A Sample Editor effect that turns a pitched sample into a one-cycle-per-position wavetable | 2 | Low (main loop only) | Medium-high, niche | **Its own small mod** (a built-in effect) for now; a `.ptfx` once CE's SDK can host it |
| 4 | **Loop Crossfade** | A crossfade time per instrument for Forward and Backward Loop | 3 | Moderate (sample players' inner loop) | High | **Its own mod**, after a CPU budget check |
| 5 | **Build kit** | A run of instruments saved as one Beat Slice `.pti` | 3 | Moderate (SD writes) | Medium | **Its own mod**, rebuilt on CE's Save .pti, with three SD fixes |
| 6 | **MIDI CC in Performance** | Performance column types MIDI CC A-F for outside gear | 3-4 | Low-moderate (MIDI sends in the interrupt) | High for MIDI users | **A Performance+ mod** with 7 |
| 7 | **X FX** | A step FX: 1/8 to 8 times the tempo from that step on | 3 | Medium-high (up to 8 times the sequencer's interrupt work) | Medium-high | **Its own mod**, with design changes; measure CPU first |
| 8 | **Performance Scenes** | A Performance column whose pads recall three scenes of the other columns | 4 | Low for crashes, moderate for saved data | Medium | **Performance+** with 6 |

Not portable or not needed: PNEM's Config > General options (MT+ keeps settings in `mods.cfg` / `mods.bin`),
the edition name, and Save instrument, the pad LED fix and Pads 16 (CE has all three now).

Suggested order (Song Loop is done: 1.1 and 1.2): MIDI Mixer, WT Cycle, Loop Crossfade,
Build kit, then Performance+ (MIDI CC and Scenes), and X FX last, because it needs the most measuring on
the unit. Performance+ can only be verified in the emulator, since you won't test it on the unit.

## 2. Song Loop changes (PNEM `fdc4d8c`)

PNEM wrote their own CE version of Song Loop after MT+'s port of their 1.2.0 patch. None of their
sequencer hooks apply as written: their base has none of CE's `c476ce1`, `1e9a9e5`, `15c3d23`, `98468f0`.
The behavior differences, each checked in both sources:

| Item | PNEM CE | MT+ today | Verdict | Ease |
|---|---|---|---|---|
| A. When the next pattern is decided | Once per pattern, kept until the pattern end | Again on each preload call; the pattern-end check reads the block as it is then (2.1) | PNEM's is safer | 2 |
| B. Undo during a block | Works | Locked (`fSongEdit.cpp:1756`, `songloop.cpp:194`); CE's song Undo only rewrites a pattern's contents, never the slots, so the lock protects nothing | PNEM's | 1 |
| C. The block while the cursor is on the grid or tempo, or Rec goes off | Kept, its frame grayed | Dropped unless it's looping (`songloop.cpp:206-211`) | PNEM's: select, edit, then play. Changes mockups | 2-3 |
| D. Selecting without Rec while stopped | Allowed | Needs Rec | Taste; leave it | 2 |
| E. Play Song with a block, from stop | Plays from the block's top and drops it | Plays from the cursor (the block's last row) and keeps it | PNEM's | 1 |
| F. Repeat sign after the block moves away from the play position | Shows the start sign only | Keeps both signs (`entered` stays set) | PNEM's is accurate | 1 |
| G. Play line at a pattern end | Reads position and step together, interrupts off | Can show the old row briefly (`fSongEdit.cpp:965-978`, CE's code) | A CE bug; could go to CE | 1 |
| H. Preload in Performance | A `play_microStep` change | CE's `1e9a9e5` covers it | Skip | - |
| I. Repeat-sign drawing, jog without a loop | Font patched at load | MT+ writes glyphs to RAM_G and restores them | Keep MT+'s | - |

Already the same in both: Shift + Down selects, the song plays on to a block ahead and jumps back to a block
behind, Up/Down and the jog move the block, Continue Song, the locked slot edits, Performance kept on, any
Stop ends it, nothing saved, MIDI Start from stop never starts a loop. The earlier survey said the grid's
Delete, Copy and Paste were a difference; they aren't (MT+ never locks them).

### 2.1 A bug in MT+'s Song Loop 1.0 (emulator, 2026-12-05; fixed in 1.1)

`songloop::preload` (`core/mods/songloop.cpp:127`) runs once per step on the last `1 + BPM/75` steps of a
pattern (CE's lookahead, sized for a 200 ms load) and names the next pattern from the block as it is
then. `move()` (`:290`) and Continue Song change the block from the main loop at any time. So a move late
in the block's last pattern asks for the new next pattern only at the next step's preload call, with one
step or less left for the load. If the load takes longer, CE's check at the pattern end stops the song
(`stopForMissingNextPattern`, `mtSequencer.cpp:2276`). No data is at risk.

**Emulator check** (Song Loop's rig, `tools/emu/test_songloop.py`, with pattern loads that take time
instead of loading at once; 400 BPM, 8-step patterns, block 2-3 moved to 3-4 on its last pattern):

- no move, or a move at step 5: loops on, with loads of 10, 30 and 40 ms;
- a move at step 6 with 40 ms loads: the load is asked for at step 7, one step (37.5 ms) before the end,
  and the **song stops** at the pattern end;
- a move at step 7: no stop, because the step 7 preload had already decided to go back to the block's
  start, and the moved block's start is the pattern playing, so CE reuses it. The order is then off by
  one repeat.

At 120 BPM the window is the last two steps (250 ms). A move after the last step's preload call made
the pattern end read the moved block's start, whose pattern wasn't loaded: the same stop, unless it was
the pattern playing (emulator, with the fix's test on the 1.0 build). How long a pattern load takes on the unit is
not measured; CE allows 200 ms. A device check: loop a block, move it during the last step of its last
pattern, a few times.

**Fix, PNEM's design:** decide the next position once, at the first preload call of a pattern, and keep it
to the pattern end; a move or Continue Song then takes effect one pattern later. Block interrupts around
`move()`'s two writes, and clear the choice in `setSongPos`. About 40 lines, plus this rig as a test.

**Done in Song Loop 1.1 (2026-12-05):** the fix above, item A, with the rig as a test (`test_songloop.py`'s
`late` section). It passed on the unit on 2026-12-06.

**Done in Song Loop 1.2 (2026-12-06):** B, C, E and F; it passed on the unit the same day. D, G, H
and I stay as the table says. The plan before it was built: **Song Loop 1.2:** B, E, F, and C if you want it (it changes mockups). About 150-250 lines, host and
emulator tests, the user page and `songloop-select.svg` (it shows Undo grayed). Device: one short run on
the lightest step of the device test ladder (DEVICE_TEST_LADDER.md), with a late move and a late Continue Song.

## 3. MIDI Mixer (PNEM `737b5e3`)

**What it is.** A page, "MIDI Track Mixer 3/4", between the Sample Track Mixer and the Global Mixer, whose
title becomes 4/4. Each button mutes a MIDI track (CE's own `midiTrackMute`, saved as CE saves it);
Shift + button solos across all 16 tracks, and the Sample Track Mixer's Solo then mutes MIDI tracks too.
Hold a button and turn the jog: a level 0-127 that scales note velocity on tracks 9-16 (not saved). A meter
per track from the velocities. CE ignores all of it.

**Against today's CE.** `functSoloMuteTrack` (`fMasterParams.cpp:2055`) now loops over CE's Max tracks;
PNEM's page assumes 16 tracks and would show or mute hidden ones. The velocity hook in `sendNoteOn` /
`sendMidiChordOn` (`mtSequencer.cpp:2772, 2849`) applies: integers only, per note-on, in ITCM, which meets
CLAUDE.md's interrupt rules. 16 B of state.

**Against MT+.**
- Master FX hooks heavily into the same files (`fMasterParams.cpp:97, 182-1765, 2317-2357`); the new page
  must hide Master FX's controls the way `switchToMixer` does today (not traced). Page titles change in 4
  Master FX mockups and `masterfx.md:137`.
- PNEM QoL's Synth Mute: same Global Mixer page (now 4/4); its check on `mixerDelayReverb` is safe. Its
  user page and two mockups say "Global Mixer 3/3". The two Solos stay separate: the MIDI page's Solo
  doesn't mute synth parts, and Synth Solo only covers synths. The user page must say so.
- Visualizer and Resample read the same mutes, so they stay consistent. Legato, Humanize: no overlap.

**Rating.** Ease 3, risk low, value medium-high for MIDI users, about 450-550 lines plus mockups.
Emulator: velocity scaling and chords (MIDI out is already stubbed for Legato's tests), mute and solo,
page cycling, display bytes. Unit: the meters and the frame budget.

**Recommendation.** A PNEM QoL item, Off by default. Off keeps CE's three pages and CE's Solo. Skip the
page when the project has no MIDI tracks, show only active tracks, bound Solo by Max tracks.

## 4. WT Cycle (PNEM `3e50d30`)

**What it is.** A Sample Editor effect after WT Smoother: Window Num 1-1024 (256), Window Len 32-2048
(2048), Smooth 0-16 (2). It finds the pitch and builds one cycle per position across the selection, with
each harmonic's phase locked. Its own FFT. 45 KB of work memory behind the sample in the edit buffer.

**Against CE and MT+.** Main loop only. Adds an 18th built-in effect (`kBuiltInEffectsCount`), which
shifts the indexes after it; whether anything saves an effect index isn't checked. CE changed the Sample
Editor since PNEM's base (`75b633f1`, `048809b8`, `f0fc2fef`); whether its undo now uses the space behind
the sample isn't checked. No MT+ mod touches the Sample Editor.

**As a `.ptfx` plugin?** Not with today's SDK: `mtEffectModular::processBlock` streams the input in blocks
with input and output in lockstep, and the plugin never learns the selection length or chooses its output
length. WT Cycle needs the whole selection up front and an output of Num x Len. It would need an SDK
extension (whole-input access, set output length), which is CE's SDK, so a proposal to CE.

**Rating.** Ease 2, risk low, value medium-high for wavetable users (WAVE and PHASE read wavetables),
about 650 lines and 10 KB flash. Emulator: output checks on known tones. Unit: run time on long samples, how
it sounds.

**Recommendation.** Its own small mod as a built-in effect, Off hides it. Propose the SDK extension to CE
separately; if CE takes it, move WT Cycle to a `.ptfx` and drop the mod.

## 5. Loop Crossfade (PNEM `184f3a2`)

**What it is.** In Forward Loop and Backward Loop, Sample Playback gets two pages of buttons; page 2 has
Loop Start, Loop End and Crossfade, 0.000 to 10.000 s, default 0 (CE's plain jump). Equal-power fade in
the sample's own time, cut to the loop length, off for streamed samples. Saved in the instrument
(project and `.pti`) in `strInstrument` padding: offsets 1-2 (an `XF` tag) and 70-71 (milliseconds), with
`offsetof` asserts; the 372-byte size doesn't change. CE and 1.2.0 keep the bytes and play a plain loop.
No MT+ mod uses those bytes.

**Against today's CE.** PNEM's diff doesn't apply: CE's `7482cc8` and `0238786` split each of the four
loop renders into a fast path (playhead in locals, one 32-bit read) and the old path for glide and streamed
samples. All 8 loops need the fade written by hand.

**Cost, estimated.** Outside the fade: about 3-5 cycles a sample, about 0.4 % CPU for 8 stereo voices;
a check per block instead brings that near 0. Inside the fade: a second interpolated read from sample
memory (SDRAM), about 5 multiplies and 2 table loads, about 2-4 % CPU with all voices fading at once,
which long fades make common. PNEM's 1 KB gain table is in flash; it should go in ITCM. The Profiler with
8 voices must measure it.

**Against MT+.** Slice Loop plays through the same Forward Loop render; PNEM's own bounds turn the fade off
there, but the mod should check the play mode too. The real clash is the screen: PNEM rewrites Sample
Playback's buttons and labels (315 lines), where Slice Loop has 8 hooks (`fSamplePlay.cpp:1096-1820`,
`gSamplePlay.cpp:237-242`) and CE added 215 lines since.

**Rating.** Ease 3, risk moderate (interrupt CPU, read bounds), value high, about 150 lines of DSP and
350 of UI, ITCM about 1.5 KB. Emulator: bit-exact renders, read bounds, save round trip. Unit: CPU, sound.

**Recommendation.** Its own mod. Keep PNEM's byte layout (files then open the same in PNEM CE and MT+),
table in ITCM, check the fade zone per block, gate on the switch, the loop modes and not streamed.

## 6. Build kit (PNEM `2fbf125`, on Save instrument `41de180`)

**What it is.** On the Sample Loader, Shift + Up/Down selects 2 or more instruments with samples; Build kit
makes each one's start-to-end a slice, with a few ms of silence between, in one Beat Slice instrument (up
to 48 slices, stereo if any part is), saved as `.pti`.

**Against today's CE.** PNEM's Save instrument is replaced by CE's own Save .pti
(`saveInstrumentToPtiFile`, `fileManagerInstrument.cpp:910`) and global file browser, with its overwrite
confirmation. CE rebuilt the Sample Loader (`632c098`) but kept the instrument range selection. The port
is a rewrite: a `saveKitToPtiFile` modeled on CE's function, and a Build kit button that opens CE's browser.

**SD risks, to fix in the port.**
1. CE's save is synchronous and doesn't check the file manager: refuse unless it's idle (autosave, pattern
   load).
2. The destination must not be a selected part's stream file, or a file in the open project's folders.
3. PNEM deletes an existing destination before writing; a failed write then loses the old file. Write to a
   temporary name and rename.

**Rating.** Ease 3, risk moderate (SD), value medium, about 400 lines and 4 KB flash. Emulator: the fake
card checks bytes, slices, stereo. Unit: SD timing, large kits, streamed sources, how long the screen
freezes.

**Recommendation.** Its own mod, on CE's Save .pti and browser, with the three fixes.

## 7. MIDI CC in Performance (PNEM `86cdb12`, `a45a012`)

**What it is.** Performance column types MIDI CC A-F. The lower three pads send 0-127, the top pad is the
rest value, sent when the column turns off. They go out on the channel of the instrument each track last
played, as that channel's CC A-F mapping (CE's Send CC setting: a CC, Program Change or aftertouch).

**Against today's CE.** CE changed Performance four times since PNEM's base (`d268a410`, `16f50d07`,
`3518bac3`, `6ff1eaa7`); PNEM's row handling must keep CE's new rules. A hook in `sendNoteOn` and in
`play_microStep`. No MT+ hooks in the Performance files.

**Interrupt.** Up to 6 CCs per MIDI note-on from the interrupt, as CE's own Send CC FX already does.
Open question: whether a DIN or USB send can block. If it can, the audio interrupt stalls. 192 B of state.

**Storage.** No new fields: type ids 47-52 and the column's existing value slots. In CE the columns become
another effect type and lose the rest value.

**Rating.** Ease 3-4, risk low-moderate, value high for outside gear, about 250 lines. Emulator: the
captured CC, Program Change and aftertouch sends for every pad, the rest value, Max tracks. Unit: real gear,
DIN timing.

## 8. Performance Scenes (PNEM `3bd7b52`, `4c7b0ea`)

**What it is.** A column type "Performance scene" with pads Off, Sc 1, Sc 2, Sc 3. A scene pad sets every
other column to its stored row; with Rec, a press stores the current rows into that scene; holding a scene
pad lets the jog move all its effects together.

**Storage.** No new fields: 66 bits in the scene column's four values and 2 bits per column in
`perfTracksState`, which CE marks unused (`mtStructs.h:919, 1125`). It goes where Performance presets go
(config or project). Type id 46.

**Risks.** A future CE type at 46 would misread saved scenes; in CE a scene column becomes another effect
with out-of-range values (the class of bug CE's `16f50d07` fixed). With the mod Off, the load checks that
keep the scenes must stay on, or a save destroys them.

**Rating.** Ease 4 (many edits inside CE's private Performance engine, which CE keeps changing), value
medium, about 400 lines. Emulator: bit-packing host tests, pads driven in the rig, save and reload.

**Recommendation for 7 and 8.** One "Performance+" mod with both, sharing the top-row and load-check
changes, with a type-id policy written down (stay above CE's list; check it at every CE merge).

## 9. X FX (PNEM `553ee22`)

**What it is.** An FX "X - Tempo multiplier", 1/8, 1/4, 1/2, 1, 2, 4, 8 (default 1), from its step until
the next X, a pattern switch or Stop. Rolls, arps, gate and micro-moves scale with it. MIDI clock out stays
at the project tempo. Exports follow it. Type id 200 in the existing FX byte: no format change, CE shows
an empty FX, `ce_to_120.py` strips it.

**Against today's CE.** PNEM's tick change doesn't apply: CE's `7482cc8` replaced the tick accumulator with
`InternalTickClock`. PNEM's version also adds `double` math to the interrupt; the port should shift the
period instead. CE's `1e9a9e5` added pattern reuse branches that call only `cancelFxes()`, which would drop
X to 1 each pass of a reused pattern. FX hints now live on the card (`fx_hints.txt`), so the port also adds
card text.

**Cost.** All sequencer work scales with X: at 400 BPM and X 8, about 30 micro-step passes over 16 tracks
per audio block, against CE's worst case of about 4. On an outside clock, each pulse plays a burst of 768
ticks in one block. Needs the Profiler.

**Against MT+.**
- The card guard (`modsCardGuard.cpp:33-36`, used by Color Song and Copy to New) times the next pattern load
  from the project tempo; at X 8 the load comes 8 times sooner, so a mod's card access can delay it and
  the song stops. It needs the effective tempo. So does CE's preload lookahead (`mtSequencer.cpp:417`).
- Song Loop: looping one position uses the reuse branch, so X resets each pass (the fix above).
- Global Swing: CE's period cache is keyed by swing; X stays outside that key.
- Humanize, Track Length, Legato: count ticks, scale correctly. Synths, Master FX's delay sync, CE's delay,
  LFO sync and slides read the project tempo, so they don't follow X.
- `mod/interpolate` (not merged) edits the same tick function.

**Rating.** Ease 3, risk medium-high, value medium-high, about 200-300 lines over 10 files plus the mod.
Emulator: ticks per step, clock pulses, resets, the lookahead and guard. Unit: CPU at 400 BPM and X 8
with 8 synth voices, outside clock, pattern loads at high effective tempo.

**Recommendation.** Its own mod, not in PNEM QoL (it runs in the interrupt). Keep id 200 so PNEM's
projects open. Integer period shift; lookahead and card guard by the effective tempo; re-apply X on the
reuse branches; consider a cap on the effective tempo; Off ignores type 200 as CE does.

## 10. Not checked

- **Analysis:** whether MIDI DIN or USB sends can block in the interrupt (MIDI CC); the arp path (MIDI
  Mixer, MIDI CC); how Master FX hides its controls on page changes (MIDI Mixer); whether an effect index
  is saved anywhere, and whether the Sample Editor's undo uses the space behind the sample (WT Cycle);
  whether every part's stream file is guarded as a destination (Build kit); how the grid draws X, and how
  export finds its end (X FX); 1.2.0's Performance type numbering; non-Plus builds.
- **Emulator:** only 2.1's check ran. It is now `test_songloop.py`'s `late` section (Song Loop 1.1).
- **Device:** every CPU figure is an estimate (Loop Crossfade, X FX, MIDI Mixer); none of it is measured.
- Memory figures are estimates from the source; no `mem_budget.py` run.

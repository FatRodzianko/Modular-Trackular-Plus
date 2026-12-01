# Slice Loop (slicethru): build plan

Port of Modular-Trackular's Beat Slice Thru **Loop** (`patch/slicethru/` there, hardware-tested on
1.2.0) to MT+. CE already has Play Thru for Slice and Beat Slice instruments (`slicePlayThru`,
`mtStructs.h`), which is our old Thru, so only Loop is new. Section 3.12 of
[CE_PORT_PLAN.md](CE_PORT_PLAN.md) is the summary.

## What the user gets

On page 2 (More) of a Slice or Beat Slice instrument's Sample Playback screen, the 5th button, which CE
leaves blank, reads **Loop** with **Off** or **On** under it. With Loop on, a note plays from its slice
to the end of the sample, jumps to the sample's first frame and plays the whole sample again, until
note-off (OFF, the end of a gate, CUT, FADE, the next note, Stop, mute). Reverse (`r`) plays once, as on
1.2.0. There is no crossfade at the jump, as with CE's Forward Loop.

Mockups (tools/docs/mockups_slicethru.py; marked: the Loop button):

- `docs/mods/img/slicethru-off.svg`: Play Thru Off, Loop Off.
- `docs/mods/img/slicethru-on.svg`: Play Thru On, Loop On, a note on its second pass.
- `docs/mods/img/slicethru-ce.svg`: the mod Off: CE's page, 5th button blank.

## What CE does today

- `playSlice` / `playBeatSlice` (`play_memory_slice.cpp`, `play_memory_beat_slice.cpp`) work out the
  slice's start and end in frames. With Play Thru the end is `MAX_16BIT`, the sample's end. The
  voice then renders with `updateSingleShot`, which stops at `constrainsInSamples.endPoint`.
- Positions in the render are relative to the slice's start (`next = start address + start`,
  `iPitchCounter` from 0).
- Streamed samples (256 KB and up, when CE picks streaming): reads go through `readSampleAtRel`,
  which turns the relative position into an absolute frame, so a negative relative position is fine.
  The first frames of the sample stay in RAM (32,768 frames; 16,384 for a sliced instrument, whose
  other half holds per-slice caches). `VoiceStreamManager` refills its ring from the playhead.
- The Forward Loop render (`updateLoopForwardNormal`, in ITCM) wraps at `loopPoint2` to
  `loopPoint1 + overshoot`, sample-exact, in RAM and streamed.

## Hooks

All under `MT_HAS_SLICETHRU`, marked `// MT:`.

1. **Note-on** (`playSlice`, `playBeatSlice`, after the points are set; audio interrupt or main loop
   with interrupts masked, as CE's): if the mod is On, the instrument's Loop bit is set, Play Thru is
   on, the end is the sample's end and the note isn't reverse, the voice is marked looping and
   `constrainsInSamples.loopPoint1/loopPoint2/loopLength` are set for the whole sample: loop start
   = minus the slice's start (the sample's first frame, relative), loop end = the end. Otherwise
   the mark is cleared. A few instructions per slice note-on.
2. **Render** (`updateSlice`, `updateBeatSlice`, ITCM): a looping voice whose instrument still has
   Loop, Play Thru and the mod on, and isn't reverse, renders with CE's own `updateLoopForwardNormal`;
   everything else goes to `updateSingleShot` as now. One test per block. No new per-sample code.
   - Loop switched off during a note: the voice goes back to the 1-shot render and stops at the
     sample's end (1.2.0's "the pass finishes").
   - Reverse switched on during a note: the 1-shot reverse render, which plays once.
3. **Streamed wrap** (same place): when a looping streamed voice's position jumps back, channel 0
   calls `voiceStreamManager.notifyNoteOn` again for the sample from frame 0. Without it the
   stream manager keeps the slice note's pre-cache end and never fetches the frames between the RAM
   head and the slice's start, which would play as silence on the second pass. Once per pass.
4. **Screen** (`gSamplePlay.cpp`, `fSamplePlay.cpp`, main loop):
   - `showDefaultScreen`, page 2: if `label[4]` (the 5th button) is still empty when CE has finished (checked at
     run time, so a CE change that fills it hides Loop rather than drawing over it), Loop and its
     value go there.
   - the 5th button on page 2 (CE returns there): as CE's Play Thru: the first press frames it, a
     press while framed toggles it; the encoder and +/- change it while framed.
   - Left and Right on page 2: Play Thru -> Loop -> Play Mode and back (CE goes Play Thru -> Play Mode).
   - Delete while Loop is framed: Off (CE's `setDefault` for the other places).
   - `showZoomValue` writes `label[4]` on Slice instruments; not on page 2, checked in the build.
5. **Play Thru and Loop together**: Loop On also turns Play Thru On; Play Thru Off also turns Loop Off
   (hook in `modSlicePlayThru`). So Loop On always means it plays.

## The setting

- One bit per instrument (48), in the project's `mods.bin`, record `Mod::slicethru + 1` = 11, version
  1: the Loop mask (8 bytes, bits 48 to 63 zero) and a pending-Thru mask (8 bytes, for the import).
  CE's `.pti` format is untouched; Play Thru stays CE's own field in the instrument.
- RAM: the audio interrupt's copy of the Loop mask in DTCM (8 bytes), and one byte per voice object
  (`AudioPlayMemory`, a member under the flag) for the looping mark.
- The bit belongs to the slot, as on 1.2.0. An instrument copied to another slot or saved as a `.pti`
  doesn't take Loop with it. A slot that gets another instrument keeps its bit, but it only plays with
  Play Thru on and in Slice or Beat Slice; the screen shows the effective state. (Clearing the bit on
  instrument load is possible with one more hook in the file manager; not planned.)
- Config -> Mods and Project Settings -> Mods: a switch named **Slice Loop**. Off: no Loop button,
  every note plays as CE.

## Import of 1.2.0's slicethru.bin

Through the existing importer list (`modsProject.cpp`), once per project, only while the mod has no
record and is Off, as the other mods:
- `BTS2` (24 bytes: magic, Thru mask, Loop mask, FNV-1a checksum) and `BTS1` (16 bytes, no Loop).
  A damaged file, or bits above 47, is ignored. Loop without Thru is dropped (1.2.0's rule).
- Thru bits go to the record's pending mask; Loop bits to the Loop mask. The importer returns true
  (mod On) only if a Loop bit is set.
- After the Workspace loads (main loop, file manager idle), each pending instrument that is a Beat
  Slice instrument gets CE's `slicePlayThru = 1` through CE's own setter path
  (`setInstrumentStructChanged`, so CE saves it into the instrument), and the pending mask is cleared.
  This runs whether the mod is On or Off, since Play Thru is CE's. The project shows as changed once.

## Memory cost (estimates, measured with `tools/mem_budget.py` in the build)

- DTCM: 8 bytes (Loop mask).
- Voice objects: 1 byte each (16 objects), wherever CE puts them.
- ITCM: about 40 bytes (the test in two render functions).
- Flash: about 2 KB (note-on hook, screen, record, import).
- `mods.bin`: 20 bytes per project with the record.
- Display: "Loop" and "On"/"Off" in a label CE already builds, about 30 bytes more in the frame;
  counted in the build.
- CPU: a looping voice costs what a Forward Loop voice does; a non-looping slice voice one test more
  per block.

## Tests

Host (`core/mods/tests/test_slicethru.cpp`):
- the record: round trip, damaged or short records, bits above 47;
- the import: `BTS2`, `BTS1`, damaged, Loop without Thru, the pending-Thru rules;
- the Loop/Play Thru coupling and the "voice loops" predicate.

Emulator (`tools/emu/test_slicethru.py`, full build with CE's `.psyn` on the fake card):
- **Off is CE**: every play mode, Slice and Beat Slice with Play Thru off and on, reverse, the Slice
  FX, stereo: rendered blocks identical to the `modular` base image, with the mod Off and also with
  Loop bits set and the mod Off.
- **Loop, in RAM**: notes from slices 1, 2 and 4 (Beat Slice and Slice), sample-exact positions for
  three passes against a reference computed in the test, at pitch 1, 2 and 3 (Slice notes), stereo
  voices in step. No loop with Play Thru off, the mod Off, reverse, another play mode. Loop off
  mid-note: stops at the sample's end. OFF, CUT, FADE and a held pad's release end a looping note.
- **Loop, streamed**: a sliced sample over 256 KB on the fake card, streamed: three passes equal the
  same sample in RAM, sample for sample, including the second pass's frames between the RAM head and
  the slice start (the case hook 3 fixes). This needs the rig to serve the stream's reads from the
  fake card; no rig does yet, so it is the new rig work.
- **Screen** (page rig): page 2's labels with the mod On and Off, every button, Left/Right, encoder and
  Delete path; display bytes against `kFrameControlBytes`.
- **File**: record round trip through Save and Open; a real 1.2.0 project with `slicethru.bin` (Thru
  and Loop) opens with Play Thru set and Loop on, once only.
- `boot_rig.py --preempt` with a looping note playing.
- Then `tools/run_tests.py --tier release`.

## As built (2026-11-30): what changed from the plan

- **Streamed wrap (hook 3)**: channel 0 can't call `notifyNoteOn` in the block it wraps. That resets
  the ring before channel 1 renders the same block, and the right channel played 5 frames of zeros
  before each wrap in the emulator. Channel 0 marks the voice (`modsSliceLoop = 2`) and calls it at
  the start of its next block. Still once per pass.
- **The `label[4]` check (hook 4)** is not a run-time test in the firmware. The emulator's screen test
  asserts that CE leaves the 5th button on page 2 blank, so a CE change that fills it fails the test.
- **Play Thru Off (hook 5)** clears Loop only while the mod is On. With the mod Off, page 2 is CE's
  and changes nothing of ours.
- **The import** writes the cleared pending mask in the Workspace's `mods.bin` when CE's next
  Workspace save finishes (`onWorkspaceSaved`), after the instruments.
- **Measured cost** (`tools/mem_budget.py`, against `modular` at eb8f796): Flash +2,544 B, ITCM
  +256 B (the loop and stream-restart helper is in ITCM), DTCM +144 B (the Loop mask and a byte in each
  voice object, padded), OCRAM and SDRAM 0. Page 2's frame: 5,712 bytes of controls against CE's
  5,656, limit 8,172; no overflows.
- **Tests run against the plan**: host 49 checks. Emulator (`test_slicethru.py`, in the release
  tier): loop in RAM and streamed, both channels, sample by sample over several passes; Slice mode;
  Loop Off mid-note; note off; mod Off and non-looping notes bit for bit against a `-DMT_NO_MODS`
  build; page 2 (labels, buttons, Left/Right, encoder, Delete, coupling, display bytes); the 1.2.0
  import and a second start from the same card. Not done: pitch 2 and 3, CUT, FADE and a held pad's
  release, Save and Open through the UI (the Workspace save and a restart are), and
  `boot_rig.py --preempt` with a looping note.
- **Device projects**: `tools/emu/make_slicethru_test_projects.py`.

## On the unit (2026-12-01, recorder build, projects from make_slicethru_test_projects.py)

All passed: SL1's loop in RAM and streamed with no gap at the wrap, Loop Off on page 2 ending the
note at the sample's end, SL2's import (Play Thru on 11 to 13, Loop on 12 and 13, the mod On).
One press turned Loop Off because the frame was already on Loop, as CE's Play Thru does; the user
page says so. `/mfx_log.txt`, 0 blocks over time in every play, main loop gap 7 ms at most:

| Project | Play | Interrupt average | Slowest |
|---|---|---|---|
| SL1, 1 looping voice | 42 s | 3 % | 15 % |
| SL3, 8 looping voices (4 streamed) | 21 s, then 12 s | 9 %, 9 % | 23 %, 26 % |
| SL4, the same with the mod Off | 27 s, then 7 s | 5 %, 5 % | 21 %, 20 % |

SL4's notes end after 1 to 4 s of each 16 s pattern, so only the slowest block compares: 8 looping
voices read 2 to 6 points above 8 voices playing once.

## Hardware checks (draft; final list with the projects in the report)

1. Beat Slice instrument, RAM sample, Loop On: a long note on slice 3 loops through the whole sample;
   OFF stops it.
2. The same with a streamed sample (over 256 KB): no gap on the second pass.
3. A 1.2.0 project with `slicethru.bin` opens with Play Thru and Loop set.
4. CPU: the Profiler with 8 looping slice voices against the same project with Loop off.

# MT+ performance audit (December 2026)

This covers the audio interrupt and the main loop, mostly CE's own code, plus MT+'s mods. Only #6 and the do-first fixes have been measured on the unit ("Results, 2026-12-09" and "Results, 2026-12-10"). Each figure says where it comes from:

- **emulator**: the BootRig profiler, described under "Method". It counts instructions and memory lines, but has no cache model.
- **device before**: an earlier reading on the unit, from the docs named next to it.
- **code**: an estimate from reading the code. It uses the model below.

Every gain is an expectation, with a confidence. Nothing in here is "tested".

Baseline: `modular` at 22bfa43 (Song Loop 1.2). CE `upstream/main` has nothing after 95333a0, and no open performance PRs.

## Summary

- **The audio interrupt is mostly in good shape.** CE already put the heavy loops in ITCM: sample players, mixers, filters, the limiter, reverb, the delay loops and the synth host. It also skips silent work.
- **What's left on the interrupt is spread thinly.**
  - About 4 KB of per-block code still runs from flash, plus the envelope/LFO generator.
  - Several libgcc `double` calls.
  - A few paths that fall back to slow loops: streamed samples, and Glide after it ends.
  - One write pattern that's very bad for SDRAM: USB audio out.
  - One large spike: a delay mode switch shortly after the sound stops. On the unit it took the slowest block to 58 %, about 1.2 ms on its own, enough to miss a block in a busy project (fixed on `claude/perf-fixes`).
- **The main loop's long gaps have likelier causes than CPU load.** Blocking I²C writes to the pad LEDs on every playhead row. A config save in 10 separate SD writes. Font uploads sent byte by byte over SPI.
- **Flash→ITCM moves do pay here.** The earlier Master FX ITCM move measured about zero on the unit. This audit's A/B (2026-12-09) moved about 3.8 KB of per-block code and lowered the average interrupt by 1 point on N7 and 2 on P1 (whole percents, one run each).

## Hardware and memory facts this audit relies on

From the source: `platforms/imx/board/*.c`, `platforms/imx/linker/linkerScript.ld`, the makefiles, `core/config/config.h`.

| Fact | Value | Source |
|---|---|---|
| CPU | Cortex-M7, 720 MHz, 32 KB I-cache and 32 KB D-cache, 32-byte lines | board.c |
| Block | 128 samples = 2.9 ms ≈ 2.09 M cycles; 1 % ≈ 20.9 k cycles | |
| SDRAM | SEMC at 132 MHz, 16-bit, CAS 3, `kSEMC_Sdram_BurstLen1` | peripherals.c, clock_config.c |
| SDRAM MPU (region 8) | TEX 0, C 1, B 1: write-back, **no write-allocate**. A store that misses goes straight to the bus | board.c:329-330 |
| Flash | QSPI XIP. The FlexSPI clock is set by the bootloader, so it's unknown here | clock_config.c (skipped under `XIP_EXTERNAL_FLASH`) |
| ITCM | `AUDIO_CORE_RAM` = `.audio_ram_functions`, copied to ITCM at boot. 36,352 B free in the mods build | linkerScript.ld, `nm` |
| DTCM | `.data`, `.bss`, heap, the audio block pool (`AudioMemory(80)`) | linkerScript.ld |
| Flash data | `.rodata`, vtables included. 3 vtables checked: `AudioMixer<21>`, `AudioAmplifier`, `AudioPlayMemory` | `nm` |
| String/memory functions | `memcpy`, `memset`, `memmove`, `memcmp` are in ITCM (`fastmem.S`). libm (`powf`, `sqrtf`, `floorf`, …) and the libgcc double helpers are in flash | `nm` |
| `-fno-builtin` | core and platforms. `memset`, `floorf` and similar are real calls | makefiles |
| GCC placement trap | `AUDIO_CORE_RAM` is **dropped** on template instances and on out-of-line `inline` functions (COMDAT `.text`), so those land in flash. Example: the delay's `runPingpong<>`, `runMono<>` and `processBlock<false>` are marked for ITCM but are at 0x600f0c0c and nearby | `nm` |
| I²C to the pad LEDs | LPI2C4 at 400 kHz | peripherals.c |

**Cost model (code estimates).** From 1.2.0's timing work (`Modular-Trackular` `docs/TIMING_HEADROOM_PLAN.md` §14 and `FINDINGS.md`):

- about 350 cycles for each SDRAM or flash line that misses the cache;
- code that misses runs at about 4 cycles per instruction (1.2.0's stock sequencer at its worst: about 277 k cycles for 27.7 k instructions).

Both are upper-end figures.

## Method

**Emulator profiler.** A scratch script, not in the repo: `profile_lines.py`, built on `tools/emu/boot_rig.py`.

- It boots the real firmware and plays a project.
- For 300 audio interrupts, it records every distinct 32-byte line touched per interrupt, split by region: flash code, flash data, SDRAM, OCRAM. `memset`/`memcpy` are charged to their caller.
- The `.psyn` pool is left out: no hooks in it and no accesses from code in it (licence §2(c)).
- With no cache model, "lines per block" is an **upper bound** on misses. It's the real count only if the cache starts cold each block.

**Static call graph.** A scratch script, `isr_graph.py`, listed every function reachable from the interrupt entry and placed in flash. Sizes come from `nm`.

**Builds.** A fresh WSL tree of this branch, both plain CE (`pa_ref.axf`) and the mods build (`pa_MT.axf`). The axf files are gitignored, in `build/emu/`.

**Code reading.** Three read-only passes, all partly re-checked against the code: the sequencer and MIDI, the main loop and I/O, the audio render path.

**Not repeated.** Master FX cost (`MASTERFX_PORT_PLAN.md` §3 and §8), the CHIP stall (`CHIP_STALL.md`, PR polyend/tracker-ce#52), device readings in `CE_FIRMWARE_MAP.md`, the synth-engine decision of 2026-10-28.

### Emulator figures (plain CE, distinct lines per interrupt, 300 interrupts)

| Project | Flash code avg / max | Flash data avg / max | SDRAM read avg / max | OCRAM |
|---|---|---|---|---|
| A light real project from the card | 92.5 / – | 36 / – | 24.5, of which 24 are the delay's idle `memset` writes | 10 |
| `W0` worst, no synth, 800 BPM (`make_masterfx_test_project.py --worst`, 0 synth voices) | 98.8 / 139 | 33.5 / – | 27 / – | 16 |
| `W` worst with synths (4 + 2 + 2 voices) | 164 / 237 | 53 / 68 | 72 / 90, plus 42 write lines | – |

What uses those lines in `W`:

- **SDRAM:** the delay's `runPingpong` 34 lines, the reverb 35 lines.
- **Flash code:**
  - `AudioEffectDynamics` (line-in gates) 19;
  - the `PsynVoiceWrapper` set about 40;
  - the input chain about 18;
  - `runPingpong` 11;
  - the Profiler 9;
  - `handleUpdateEnvelope` 7;
  - `TrackerImpl` 4.
- **Flash data:** `update_all` reads 14-16 lines per block, the vtables.

**Upper bound.** If every flash line in `W` missed every block, it would cost (164 + 53) × 350 ≈ 76 k cycles, about 3.6 % of a block. The real figure is lower by however much stays in the I-cache across blocks, which is unknown. In the mods build, no mod code ran from flash; Master FX plugin code ran from its ITCM code areas.

## Ranked fixes

Ranked by expected gain on the unit, weighed against risk and size. "Interrupt" items save time inside the 2.9 ms block; "main loop" items shorten UI and SD gaps.

**Key**

- **Gain** is in device terms.
- **Confidence:** H = from the code, exact; M = mechanism certain, size estimated; L = the size could be near zero.
- **Size** counts lines changed.
- **Upstream:** whether it suits a CE PR. Anything touching `core/mods/` is MT+-only.

| # | Fix | Where | Cost now (source) | Expected gain (confidence) | Ease / size | Effect on CE and mods | Testing | Upstream |
|---|---|---|---|---|---|---|---|---|
| 1 | **Bound the delay's mode-switch clear.** It can drop blocks | `AudioEffectShortDelay::syncIdleMode`, `effect_shortDelay.cpp:325-375` | Turning Ping-Pong on or off between one and two *delay times* after the sound into the delay stops `memset`s `count` samples per line in the interrupt. (The idle path starts one delay time after the last sound in; the window is known zero one more delay time later. In `D1 Delay switch` that is 4.5-8 s after Play.) That's up to 154,350 samples (3,500 ms max) × 2 B × 2 lines ≈ 617 KB of SDRAM writes, an estimated 2.5-6 ms. So one or two blocks missed, heard as a click (code) | No missed blocks in that case (M on cost, H on cause) | Small: clear in bounded chunks over the next blocks, or leave `ppDepth`/`monoDepth` short and let `runSwitching` fade in (about 30 lines) | Master FX's delay hook (`mods::masterfx::activeDelay`) shares this object. The idle branch already excludes it, so the fix keeps that | Emulator: toggle Ping-Pong right after Stop with a 3,500 ms delay and count blocks over time. Unit: the same on the recorder build | Yes |
| 2 | **Pad LEDs: send only what changed, and check registers once a second** | `mtLED::update` → `checkAndRepair` + a 182-byte write, `LedsDriver.cpp:94-135`. Called through `lightUpPadBoard` on every playhead row (`fPatternEdit.cpp:339-342`) | `setLED` marks the pads for update even when nothing changed. Each update reads back 13 registers, then sends a 1 + 182-byte write at 400 kHz. About 6.4 ms of blocking main loop per row (code, from the bus rate). At fast tempos that's most of each row's main-loop time | Main-loop gaps on the Pattern screen shorter by several ms per row (M). A likely large share of the 7-37 ms gaps (device before) | Medium. **MT+ already has it:** the Visualizer mod's `mtShortFlush` sends only changed PWM runs and checks once a second. Making CE's path do the same, also for the on/off bytes, is about 40 lines | It must stay compatible with the Visualizer, which owns this flush while it shows. It's the same mechanism, so the merge is small | Unit: the zero-code check in the device list first (Pattern vs Song screen), then the fix image. Pads must still recover from an I²C glitch (the reason for `checkAndRepair`) | Yes, if CE wants it. The I²C bus speed stays at 400 kHz: the IS31FL3731 is rated 400 kHz (not checked further) |
| 3 | **Config save in one write** | `forceSaveConfig`, `mtConfig.cpp`: 10 `configManager->writeData` calls, each open/write/close | 10 SD open/write/close cycles in one main-loop pass. The likely source of the 209 ms single gap (device before; attribution is code) | That gap down to one write, an estimated 20-40 ms (M) | Small to medium: build the buffer, write once | None found in `core/mods/`. Mods keep their own files (`mods.bin`) | Emulator: the config round-trip test. Unit: Save in Config, with the recorder's longest gap | Yes |
| 4 | **Font upload in chunks** | Font load to the display coprocessor sends about 48 KB byte by byte over SPI | The likely source of the 105 ms single gap (device before; attribution is code) | Gap cut to the SPI's word rate, or spread over passes (M) | Medium: `writeWords` or chunked over several passes | Display limit rules in CLAUDE.md are not affected (no display-list change) | Unit: theme/font change with the recorder's gap | Yes |
| 5 | **USB audio out: write rows, not columns** | `fillUsbAudioChannelData`, `platforms/imx/usb/audio_unified.c:256-273`. Called 28 times per block by `UsbOutputStream::update` | 3,584 separate 2-byte stores with a 56-byte stride into `audioRecBuff` (SDRAM). Every store is its own bus write (no write-allocate). The USB interrupt then reads about 7 KB back. An estimated 100 k+ cycles per block, about 5 %, **only while USB audio streams** (code) | Most of that 5 % back while streaming (M on size, H on the pattern) | Medium: interleave 16 frames into a DTCM stack buffer, then `memcpy` each chunk out (about 40 lines). Or collect all 28 channels in one call | None in `core/mods/` | Unit only: USB audio into a computer, with the recorder's average interrupt time, and listen for glitches. The emulator has no USB | Yes |
| 6 | **Per-block flash code into ITCM: placement only** | About 4 KB that runs every block from flash. The entry chain (`AudioOutputI2S::isr` 112, `updateBuffers` 68, `EDMA_HandleIRQ` 196, `DMA0_DMA16_DriverIRQHandler` 76, `TrackerImpl::updateAudioBuffers` 148). `midiUpdate` 88, `getCurrentTempo` 68, Profiler start/stop 42/154. `AudioMixer<4/7/11/21>::update` and `isInputSilenced`, 26 each. `handleUpdateEnvelope` 636, `handleUpdateRefreshAmpLFO` 276, `handleUpdateRefreshWtPosLFO` 324. The delay's template instances, about 1.3 KB | Up to about 100-160 flash code lines per block (emulator, upper bound) | Unknown: between 0 and about 2 % of a block (L). The earlier Master FX move measured about zero. **Measure first** (device list, image B) | Easy but fiddly: templates and out-of-line `inline` need explicit section attributes or a linker-script rule. About 4 KB of the 36 KB of ITCM free. Image B missed Master FX's `AudioMixer<11>::modsBusUpdate<11>` (500 B, runs every block while a dynamics bus is set): it stays in flash and the moved `update()` reaches it through a linker veneer. A real fix moves it too, and `bus_update` in `tools/emu/test_masterfx_rig.py` must skip `_veneer` symbols, or that check fails whenever the caller and the function sit in different memories | None: no mod code is on these paths, and the mods' ITCM figure in `CE_FIRMWARE_MAP.md` shrinks | Device A/B only (the emulator has no cache). `tools/mem_budget.py` for the floor | Yes, the template trap especially |
| 7 | **Envelope/LFO generator into ITCM, without `double`** | `envelopeGenerator::calc` (3,316 B), `calcSyncSeq` (460), `getOut`, `syncTrackerSeq`, `core/source/mtEnvelopeGenerator.cpp`. Line 581 `currentSeqSpeed / 15.0` and lines 279, 315, 643 `/ 1000.0` are libgcc `double` calls. Each `calc` reads `elapsedMicrosAudio` several times, each read a virtual call down to `TimeControl::micros` | Per active envelope or LFO, per voice, per block. An estimated 1 % per block cold once any is active (code) | 0.5-1 % with LFOs in use (L-M) | Easy: float literals, one timer read per `calc`, `AUDIO_CORE_RAM`. About 4 KB of ITCM | None in `core/mods/` | Emulator: same envelope output sample for sample (`/ 15.0` → `/ 15.0f` can change the last bit, so compare within 1 LSB). Unit: a project with LFOs on 8 voices | Yes |
| 8 | **Glide: back to the fast loop once the glide ends** | `calculateGlidePitch`, `play_memory.cpp:1283-1320`, sets `constrainsInSamples.pitchSmoothing` while Glide is non-zero. Nothing clears it, even when `pitchSmoothingControl` is 0 (same note). The fast paths need `!pitchSmoothing` (`play_memory_single_shot.cpp:135/271` and the loop, backward and ping-pong players) | Every block of every voice whose instrument has Glide set takes the generic per-sample loop for the whole note. Estimated 1-2 k cycles per channel per block per voice (code) | Up to about 0.1-0.2 % per such voice (M) | Small: let the fast path run when `pitchSmoothingControl == 0` or the counter has passed the glide length. The counter's end condition must be matched exactly. Also `* 44.1` → `* 44.1f` (lines 582, 1289, 1309) | Slice Loop's `modsUpdateSliceLoop` calls `updateLoopForwardNormal` and `updateSingleShot`, so the change goes inside those functions | Emulator: sample-for-sample output with Glide on, the same note and a new note. Sound test | Yes |
| 9 | **Streamed samples: block fast path** | `readSampleAtRel` → `VoiceStreamManager::getSample` per sample, `play_memory.h:332`, `VoiceStreamManager.cpp:1042`. Fast paths are gated by `!currentIsStreamed` | Estimated 40-60 cycles per sample per channel, so 0.5-0.7 % of a block per stereo streamed voice (code) | Several % with many streamed voices (M) | Medium to large: per block, if the frames needed lie wholly in the pre-cache, slice cache or ring (no wrap, fade done), take a pointer and run the existing `pm_read` loop. Otherwise fall back | Slice Loop's update calls, as in #8 | Emulator: sample-for-sample output, streamed vs not, across ring wraps. Unit: a long-sample project, SD timing (the emulator fakes the card) | Yes |
| 10 | **Delay idle: stop zeroing zeros** | `AudioEffectShortDelay::update`, `effect_shortDelay.cpp:186-215`. Three 256-byte `memset`s into SDRAM every silent block, for ever | 24 SDRAM write lines per idle block (emulator). An estimated 0.2-0.4 % of a block (code) | That, while the delay is idle, which is most of the time in most projects (M) | Tiny: skip the three `memset`s when `zeroedAllSamples >= MAX_DELAYLINE_LENGTH`, still move the head. Exact: every line is zero by then, and `clear()` sets the same state | The idle branch already requires `mods::masterfx::activeDelay == 0`. Master FX's `runCe`/`runPlugin` use `clear()`. Check `delayCleared()` after the change | Emulator: the delay's own tests, state identical after N idle blocks | Yes |
| 11 | **Synth host: cache the soft-clip gain** | `PolySynth::update`, `synth_PolySynth.cpp:279/299/304` → `saturateSoftClip` → `dbToAmplitude` → `powf` (libm, flash), even at 0 dB. The mono path already caches it (`gainCache`, line 224) | Up to 3 `powf` per block per stereo part or part with sends. Estimated 2-20 k cycles per block (code) | 0.1-1 % (M) | Small: cache like the mono path; skip the multiply at 0 dB | Sits after Synth FX's `synthfx::run` and the mute hook. Keep that order | Emulator: identical output | Yes |
| 12 | **Line-in chain: skip, or ITCM** | `AudioInputStream::update`, `AudioStereoToMono::update`, `AudioEffectDynamics::update` ×2, `analyse_rms`: all `AUDIO_CORE_FLASH`, run every block even with nothing on Line In | About 37 flash lines per block (emulator: Dynamics 19 + chain 18) | 0.2-0.6 % (L-M) | Small: skip the chain when Line In isn't routed, monitored or recorded. Or move about 1.5 KB to ITCM | Resample's tap uses the recorder, not this chain (to be confirmed) | Emulator: input tests. Unit: monitor and record from Line In still work | Yes |
| 13 | **`double` in event-time maths** | Envelope setters (`effect_envelope.cpp:36` `SAMPLES_PER_MSEC` = `/ 1000.0`, :223 `* 1073741823.0`, :925 `/ 15.0`, :1104). `modPanning` (`mtAudioEngine.cpp:1675-1695` `/ 50.0`, per block with a pan LFO), :2529 `/ 15.0`. Under external MIDI clock the tempo jitters, so `currentSeqTempo != lastSeqTempo` re-runs these nearly every pulse (`mtAudioUpdateHandle.cpp:~105`) | A few hundred cycles per call plus cold libgcc lines (code). The note-on chain was measured at about 10 cycles per instruction on 1.2.0 (device before) | Small per note. Noticeable under external clock with LFOs (L-M) | Easy: `f` literals, a tolerance on the tempo compare | None | Emulator: output within 1 LSB | Yes |
| 14 | **Note-on chain into ITCM** | About 9-10 KB: `switchRowStep` 1,428, `handleNoteOn` 2,448, `applyRowCustomFx` 440, the `play*` family, `refreshStartParameters`, `handleInit*`, `initEnvelopesParameters`, `setSyncParamsLFO`, `sendMidiNoteOn/Off`, snap-to-zero, `VoiceStreamManager::notifyNoteOn` | Runs only on steps with notes. This is 1.2.0's 10-cycles-per-instruction step spike (device before) | Lower peak block time on busy steps (L-M) | Medium: about 10 KB of ITCM. Pick after #6's A/B | Slice Loop's `modsSliceLoopNoteOn` is `AUDIO_CORE_FLASH`. Move it with the chain | Device A/B, slowest interrupt on N7 and P1 | Yes |
| 15 | **Small interrupt costs** | (a) `disableAudioInterrupt`/`enableAudioInterrupt` run NVIC writes plus DSB/ISB even inside the audio interrupt: return early when IPSR says so. (b) `getMaxReadableFramesForAddress` scans 48 instruments in OCRAM. (c) `calcStepLength` scan. (d) Granular: all six `updateGranular*` are `AUDIO_CORE_FLASH`, with an SDIV per sample (`mapClamped`); `updateWavetable` is in flash. (e) Pattern step reads from SDRAM, about 20 lines per step. (f) Profiler start/stop are virtual calls in flash | Small each (code). (d) only for voices in granular or wavetable mode | Under 0.5 % together, except (d) for those modes (L) | Easy to medium | None | Emulator: identical output. (d) a sound test | Yes |
| 16 | **Autosave and song-mode SD in smaller passes** | Autosave writes several files in one pass. A song-mode pattern change saves and loads in one pass. `getFileSize` opens the file twice. CMD13 is sent before every SD command | Main-loop gaps while playing (code). Part of the 7-37 ms (device before, attribution not checked) | Shorter gaps (M) | Medium: one file per pass. These are SD paths, and per `fix-sd-corruption-risks`, any change here needs the save/load tests and a power-cut thought-through | Song Loop's `expectedNext` and `isPatternPreloaded` rely on the preload timing (CLAUDE.md). Recheck it | Emulator: save/load tests. Unit: song-mode run, recorder's gap, project reopens intact | Yes, carefully |
| 17 | **SD streaming pump** | At most about 3 transfers per main-loop pass. Long passes (#2-#4, #16) risk underrun. A file in more than 31 fragments falls back to blocking reads | Underrun risk, not CPU (code) | Fewer streaming dropouts (L) | Medium to large: call `updateSdStream` more often, or chain transfers from the USDHC interrupt | None | Unit only: real SD timing | Yes |
| 18 | **MIDI queue bounds** | `mtMidi.cpp:80` drains USB MIDI with no bound, in the interrupt (`midiUpdate`). The USB send primes with a busy-wait with interrupts off. UART drops single bytes when full (a correctness issue) | A burst lands in one block (code) | Lower worst case under heavy MIDI (L) | Small: at most N messages per block | Mods registered as MIDI handlers run inside this loop. A bound only spreads them | Unit: a dense MIDI burst, recorder's slowest | Yes |
| 19 | **DTCM back: USB MIDI send buffers** | `platforms/imx/usb/usb_midi.c:31-35`: `static uint32_t sendBuf[6][64]` = 1,536 B, of which 64 B per buffer are used | 1,152 B of DTCM wasted (code) | Memory, not speed (H) | Tiny | Frees DTCM for mods | Emulator: USB MIDI tests | Yes |
| 20 | **Snap-to-zero scan cap** | `calculatePointPositionAndSnapToZero`, `play_memory.cpp:726/787`. `find_if` over (128 / 65535) × sample length in SDRAM, from flash, at note-on | For a long sample with no zero crossing, up to about 32 k frames (code). It usually stops early | Removes a rare slow note-on (L) | Small: cap the scan | None | Emulator | Yes |

### Experiments, not fixes

| Experiment | Why | Risk |
|---|---|---|
| SDRAM write-allocate (TEX 1) | Every SDRAM store pattern on the path pays for no write-allocate: the delay and reverb writes, the recorder, USB audio, the `.psyn` arena | DMA coherency for the recorder, USB and SD. Needs its own review before any image |
| SEMC burst length (BL1 → BL8) | Could speed SDRAM line fills | Polyend's board domain. Not proposed |
| Vtables in RAM (linker script) | 14-16 flash data lines per block from `update_all` | Linker-script change, about 1-2 KB of DTCM |
| Recorder: tag main-loop sections | Would name the code behind each long gap, so #2-#4 and #16 can be confirmed rather than inferred | Recorder build only. A code change, so it needs your OK |

## Do first

Small, low risk, real expected gain. Each one is its own small change; none needs another. Items 1-6 and #6 are made on `claude/perf-fixes` ("Fixes made, 2026-12-09" below), not yet on the unit.

1. **#1, the delay's mode-switch clear.** The largest single spike found (about 1.2 ms on the unit). About 30 lines.
2. **#10, delay idle.** Five lines, exact.
3. **#8, Glide's fast path,** with the `44.1f` literals.
4. **#11, the soft-clip gain cache.**
5. **#7 and #13, the float literals only** (not the ITCM move yet).
6. **#3, config save in one write.**
7. **The device checks below.** Done 2026-12-09: #6 is worth its ITCM. Whether the pad LEDs (#2) are the main-loop gap is still open: the Song-screen play (step 4) wasn't run.

Then decide #2, #5 and #9 from what the device checks show. Since 2026-12-10, #2 is unlikely to be the longest gap ("Results, 2026-12-10").

## Fixes made, 2026-12-09

On branch `claude/perf-fixes`, from `modular` at 22bfa43. The do-first list above, plus #6 done properly. Each fix aims to leave the sound exactly as it was; where it can't, it says so.

| # | What changed | How it was checked (emulator, old build against new) | Result |
|---|---|---|---|
| 1 | `syncIdleMode` no longer zeroes the whole window in one block. It zeroes it 1,024 samples per line per block, going back from what is already zero, and switches once it's all zero: at most about 151 blocks (0.44 s) at the longest delay time. Sound that arrives meanwhile switches the usual way, with the crossfade. The new `zeroAllLinesBehind` stays in flash: it runs only during such a wait. Before the idle path starts, a switch crossfades as it always did, in both builds | The delay alone (`DelayRig`), 3,500 ms, Ping-Pong history, then Mono, silence until idle, then Ping-Pong on. Once after a long silence, once with an impulse 10 blocks after the switch | The output is the same as the old build, sample for sample, in both cases. The most `memset` in one block went from 618,168 B to 6,912 B. On the real boot with `D1 Delay switch` (one ACD note, delay 3,500 ms), PingPong turned On 6 s after Play: 618,680 B in one block on image B, 7,424 B on this branch |
| 10 | The idle branch skips its three head `memset`s once every sample of all three lines is known zero. The head still moves | With #1 above, and the four projects below | The same output. On P1, `memset` during play went from 656 KB to 195 KB over 600 blocks, and after Stop from 768 KB to 307 KB |
| 8 | The four sample players take their fast path once the glide is over (`glideIdle()`: no glide, or the counter past its length), which is exactly when the generic loop's glide step stops changing anything. Granular and wavetable are unchanged. `* 44.1` became `* 441 / 10` in integers (`glideSamples`), which gives the same count for every `uint16_t`; `44.1f` would differ for 1,313 values | Four noise instruments with Glide 80 ms, one per play mode (Single Shot, Loop Forward, Loop Backward, Ping-Pong); a note, a glide to a new note, the same note again, a note off | Every voice is the same in both builds, sample for sample. Once the glide is over, the player code run per block is 27-38 % lower |
| 11 | `PolySynth::update`'s post-fader soft clip uses the gain cache the mono path already had, and the send path uses an amplitude of 1 (0 dB) without calling `powf`. Same loop as the SDK's `saturateSoftClip`, with the gain already converted. The SDK header is unchanged | By reading only: the loop is the SDK's line for line, the cached gain comes from the same `polysynth::sdk::dbToAmplitude(gainDB)`, and `powf(10, 0)` is exactly 1. None of the four projects has a synth part with sends or in stereo, so no run reached this path | Not run |
| 7, 13 | Float literals only, where the result is the same: `/ 1000.0f` (three places) and `/ 15.0f` in `mtEnvelopeGenerator.cpp`; `/ 15.0f` and the level and time bounds in `effect_envelope.cpp`; `/ 50.0f` twice and `/ 15.0f` in `mtAudioEngine.cpp`. A float divided by a `double` and rounded back to float gives the same float as dividing in float (no change in exhaustive and random checks). Left as they were: `SAMPLES_PER_MSEC` (`/ 1000.0`), because float changes 0.16 % of the envelope counts, and `level * 1073741823.0`, because float can't hold that product exactly. No ITCM move, no timer-read change, no tempo tolerance | The four projects below | The same output |
| 3 | `forceSaveConfig` writes the config file once, header to the end of `common`, instead of ten times. Each write on the Plus opened, wrote and closed the file. The struct has 2 bytes of padding after the 10-byte header (the next part holds a float); nothing reads them, and the save now writes them as zeros, where the ten writes left the file's old bytes. Static asserts hold the layout: the header at 0, only that padding after it, and no gap between the other parts, which `readConfig` also relies on | Five random configs over a random 400-byte file, mods and plain CE | The same file, byte for byte, except those 2 padding bytes, now zero. 1 write instead of 10 |
| 6 | Image B's 30 rules, plus Master FX's `AudioMixer<11>::modsBusUpdate<11>` (500 B). `bus_update` in `tools/emu/test_masterfx_rig.py` skips `_veneer` symbols | Symbol addresses in both builds; `tools/mem_budget.py` | All 31 functions are in ITCM in the mods build, none reached through a veneer (30 in plain CE, which has no `modsBusUpdate`). ITCM free: 36,352 → 31,968 B. No other region changes |

**All fixes together.** The mods builds, old and new, boot `N7`, `P1`, `held` and `worst`, play 600 blocks, stop, and run 600 more. The output is the same, sample for sample, on all four.

**Release tier** on the new builds (`run_tests.py --tier release --jobs 2`, with a recorder build of this branch as `--diag`): 68 jobs, 63 run and all passed, `masterfx bus` included with its veneer fix. The other 5 came from the cache with the same keys as before (`sim kernel`, `dco6 level a`, `synthfx plugins`, `synthfx pack`, `masterfx pack`): they don't run on these builds. The lockup recorder test and the diagnostic worst case ran on the recorder build. As the tier says, a pass says nothing about real time.

**Not checked for these fixes:**
- The CPU and gap savings themselves. The emulator has no cache and no real time, so they need a device run: N7 and P1 against the image B figures above, Ping-Pong switched within the delay time after Stop with a 3,500 ms delay, and Save in Config with the recorder's longest gap. *(device)*
- #11 on a synth part with sends or in stereo. *(emulator, not run)*
- The gain of #7, #8, #10 and #11 on the unit; each is still the estimate in its row. *(device)*

## Main loop

The main loop has been measured with gaps of 7-37 ms, and single gaps of 105 and 209 ms (device before). No section of the main loop is tagged in the recorder, so the attribution below is from the code.

| Gap | Likely cause | Where | Fix (table #) |
|---|---|---|---|
| A few ms every playhead row on the Pattern screen | Blocking I²C pad LED refresh, with a register read-back first | `LedsDriver.cpp`, `fPatternEdit.cpp:339-342` | #2 |
| 209 ms once | Config save, 10 SD writes | `mtConfig.cpp` `forceSaveConfig` | #3 |
| 105 ms once | Font upload byte by byte over SPI | display driver font load | #4 |
| Tens of ms while playing a song | Autosave and song-mode pattern save + load in one pass | file manager | #16 |
| Rare, long | Whole-sample copies in one pass. Song copy/paste | file manager, song editor | Not ranked: user-initiated, SD-sensitive |

Long passes matter beyond the UI: the SD streaming pump runs between them (#17).

## The mods

Starting from the existing audits (`MASTERFX_PORT_PLAN.md` §3 and §8, `CE_FIRMWARE_MAP.md`), not redoing them.

- **No mod code runs from flash on the interrupt path** (emulator, mods build). Master FX's plugin code runs from its ITCM code areas, 24,576 B.
- **`mods::on()` is a byte array in DTCM**, and `mods::update()` is cheap. The Visualizer is frame-limited and only touches the pads.
- **Slice Loop's `modsSliceLoopNoteOn` is `AUDIO_CORE_FLASH`.** It runs at note-on only, and belongs with #14.
- **Where fixes touch mods:**
  - #1 and #10: the Master FX delay;
  - #2: the Visualizer (it already has the short flush);
  - #8 and #9: Slice Loop;
  - #11: Synth FX and the mute hook;
  - #14: Slice Loop;
  - #16: Song Loop.
- Nothing found in the mods is worth fixing for performance on its own.

## Synth engines

**Covered by the decision of 2026-10-28 (ruled out by the user).** Listed here so nothing is lost. Not ranked with the rest, and not measured: the closed `.psyn` engines are a black box under their licence §2(c).

- **Idle cost is mostly solved by CE.** CE's host now puts an idle voice to sleep for the engines in `isKnownStockIdleSleepSynth`: ACD, CHIP, DIRT, DWA, FAT, GRAIN, PERC, PHZ, PMD, VAP, WAVS, WTFM. It also does so for any engine with `PSYN_FLAG_SUPPORTS_IDLE_SLEEP`. This replaces 1.2.0's "8 idle voices cost about 80 %" finding for those engines. OXIDE's status is unknown.
- **Engine code runs from SDRAM through the I-cache.** It's relocated into `s_psynRamPool` by `PsynLoader`. Factory engines are 66-127 KB each, against a 32 KB I-cache, so with several engines sounding, misses are likely heavy. The host could relocate one engine into ITCM instead: `PsynLoader` already relocates. That's a host-only change, but it would take much of the free ITCM. **Your decision**, if the topic is ever reopened.
- **Host glue in flash.** The `PsynVoiceWrapper` methods (`isActive`, `hasTickIdle`, `renderVoiceAudio`, `renderPostProcessAudio`, `hasPostProcess`, `getActiveApi`, `pluginRecord`) and `SynthImpl::renderAudioBuffer` are in flash: about 40 flash lines per block in `W` (emulator). About 2 KB to ITCM. Host code, so allowed.
- **A per-voice accumulate pass.** `InstrumentImpl::renderAudioBuffer` adds each voice into `tempBuffer` in its own pass (ITCM, DTCM).
- **CHIP's open source.** `synth-plugin-sdk/engines/chip.cpp:502` writes `lastGraphSamples` (512 B per voice per block, used only for the UI graph) into the SDRAM arena. Write it only while the graph shows. CHIP's stall is already fixed upstream (polyend/tracker-ce#52).
- CPU per engine is measured on the unit with the Profiler, all 8 voices sounding (CLAUDE.md). N7 (DIRT) read 83 % (device before).

## Device checks

Only after you OK building the images. Both are the recorder build (`MT_LOCKUP_RECORDER`), from this branch brought up to `origin/modular`:

- **Image A:** that build as it stands, `TrackerPlus_MT_perfA.ptf`. All 31 functions of #6 (3,788 B) are in flash.
- **Image B:** A plus #6, placement only, `TrackerPlus_MT_perfB.ptf`. Rules in `platforms/imx/linker/linkerScript.ld` (marked PERF-AUDIT, for this image only) put 30 of those functions in ITCM, 3,768 B. `Profiler::resetMeasuringAudio` stays in flash; it doesn't run every block. So does Master FX's `modsBusUpdate`, which B missed (#6); Master FX is Off in both test projects (their `mods.bin` has the switch at 0 and no Master FX record), so it never runs in this A/B. ITCM free goes from 36,320 to 32,544 B (`tools/mem_budget.py`); no other region changes.

Projects:

- `N7 8 voices DIRT`, from the ladder;
- a new `P1 Worst samples`, the emulator's `W0` project: 0 synth voices, every track on samples, 800 BPM.

Both projects were made with `tools/emu/make_masterfx_test_project.py` from a real project (`--engines` for N7; `--worst --voices 0,0,0` for P1). Both images use the card's existing `System` folder: nothing that goes into it has changed since Song Loop 1.1's device run.

About 10 minutes in all. Each stop writes a line to `/mfx_log.txt`, so there's nothing to write down. When you're done, put the card in the PC and I'll read the log.

**Image A**

1. Flash image A and open project `N7 8 voices DIRT`. Leave the pads' Visual button Off. It's Off whenever a project opens, so CE's own LED path is what's measured.
2. On the Pattern screen, press Play. Wait 30 seconds, then press Play again to stop. This is the first play.
3. Press Play. Wait 30 seconds, then press Play again to stop. This is the steady play.
4. Press Song to open the Song screen. Press Play, wait 30 seconds, then press Play again to stop. The pads don't follow the playhead here, so this is the main-loop gap without the LED refresh.
5. Open project `P1 Worst samples`, then repeat steps 2 and 3.

**Image B**

6. Flash image B, then repeat steps 1-3 and 5.

**What the log will say**

- **Step 4 against step 3.** If the longest main-loop gap is much shorter on the Song screen, the pad LEDs are the gap: do #2.
- **B against A, steady plays.** Average and slowest interrupt. If B is lower by about 1 point or more on N7 or P1, flash code costs real time: do #6, then consider #12 and #14. If not, drop the placement fixes.

### Results, 2026-12-09

From the unit's `/mfx_log.txt`, 8 lines. Master FX Off, the other mods On, as the projects set them.

| Project | Play | Image A: average / slowest | Image B: average / slowest | Longest main-loop gap A / B |
|---|---|---|---|---|
| N7 | first | 34 % / 58 % | 33 % / 57 % | 10 / 14 ms |
| N7 | second | 34 % / 48 % | 33 % / 56 % | 10 / 10 ms |
| P1 | first (80 s on A) | 19 % / 46 % | 17 % / 41 % | 11 / 8 ms |
| P1 | second (163 s on A) | 19 % / 47 % | 17 % / 42 % | 9 / 11 ms |

No block over time on either image, and none back to back.

How the lines were matched:
- The log doesn't name the firmware. Lines 1-4 are taken as image A and lines 5-8 as image B, from their order and because free heap changes between them (N7 70,992 → 70,920 B; P1 67,468 → 67,376 B).
- The steps make 9 stops and the log has 8: step 4, the Song-screen play, wasn't run (confirmed by the user). Every line is a Pattern-screen play, two per project on each image, which fits the order above.

What it shows:
- **#6, placement: worth doing.** B's average is lower on both projects and both plays: 1 point on N7, 2 on P1. P1's slowest block is 5 points lower too. That passes the bar set above ("about 1 point or more"). The figures are whole percents from one run per image, so N7's 1 point could be anywhere from just over 0 to about 2. N7's slowest block went the other way on the second play (48 → 56 %): one block in 10,000, and the first plays match (58 / 57 %).
- **#2, pad LEDs: not settled.** Step 4 wasn't run, so there's no Song-screen gap to compare. It goes into the next device run: one 30-second play on the Song screen, any image. Every longest main-loop gap here is 8-14 ms, at the low end of the 7-37 ms range measured before. A 6.4 ms refresh per row (item 7 below) fits inside it.
- P1 sounding on the unit wasn't reported then. It was on 2026-12-10: it makes sound.

### Results, 2026-12-10: the fixes on the unit

Image B against the recorder build of `claude/perf-fixes` (`TrackerPlus_MT_perfF.ptf`), from `/mfx_log.txt`, 20 lines. Master FX Off, the other mods On.

How the lines were matched. The log names the project but not the firmware:
- Lines 1-9 are image B and lines 10-14 the new image, all `D1 Delay switch`. The max stack figure drops from 7,921 to 6,909 between lines 9 and 10, which fits the reflash, and free heap moves from 72,164 to 72,176 B there.
- Lines 15-20 are the new image: `N7` then `P1`, each two Pattern-screen plays and one Song-screen play (the user played P1 on the Song screen too).
- Line 8 is image B's Config play: 16 s, and free heap changes after it. No line on the new image fits a Config play (every D1 line there is 5-8 s, and free heap never changes): it wasn't run on the new image (confirmed by the user), so the Config comparison is missing.

| Project | Play | Image B (2026-12-09 or lines 1-9): average / slowest / longest gap | This branch: average / slowest / longest gap |
|---|---|---|---|
| N7 | Pattern, first | 33 % / 57 % / 14 ms | 32 % / 57 % / 10 ms |
| N7 | Pattern, second | 33 % / 56 % / 10 ms | 32 % / 55 % / 10 ms |
| N7 | Song screen | — | 32 % / 54 % / 12 ms |
| P1 | Pattern, first | 17 % / 41 % / 8 ms | 16 % / 41 % / 10 ms |
| P1 | Pattern, second | 17 % / 42 % / 11 ms | 16 % / 41 % / 8 ms |
| P1 | Song screen | — | 15 % / 40 % / 12 ms |
| D1 | PingPong switch | 9 plays: slowest 13-19 %, and 58 % in one (line 6, 7 s) | 5 plays: slowest 13-17 % |
| D1 | Config change while playing | 34 ms (line 8) | not run |

No block over time on either image, and none back to back.

What it shows:
- **#1, the delay switch: smaller than estimated, and gone on this branch as far as the unit showed.** Image B's one play that hit the window (line 6) had a slowest block of 58 %. That is the 618 KB clear: about 1.2 ms (58 % less the usual 15 % of a 2.9 ms block) on top of the D1 project's usual load, not the 2.5-6 ms estimated above, so it doesn't miss a block on its own. In a busy project (N7's slowest is 55-57 %) it would. On this branch, the slowest block in 5 plays was 13-17 %. The log can't tell whether those plays hit the 4.5-8 s window: image B hit it once in 9 tries. The emulator shows the new build at 7,424 B in that block.
- **All fixes together, steady plays:** the average is 1 point lower than image B on N7 (33 → 32 %) and on P1 (17 → 16 %). The slowest block is the same or 1 point lower. Whole percents from one run each, so 1 point could be anywhere from just over 0 to about 2. N7 is synth voices with no sends, which #8, #10 and #11 don't touch, so its point most likely comes from #10 (the delay idles in N7 too) and the float literals.
- **#2, pad LEDs: not the longest gap.** On the Song screen, where the pads don't follow the playhead, the longest gap was 12 ms on both N7 and P1. On the Pattern screen it was 8-10 ms. If the LED refresh set the longest gap, the Song screen would be shorter. So #2 drops down the list; what sets the 8-14 ms gaps is still open (recorder tagging, Experiments).
- **#3, config save:** image B's Config play had a 34 ms longest gap, much longer than the plays around it (0-15 ms). Without the same play on this branch there's nothing to compare yet. It needs one more play on the new image: about 20 seconds.
- P1 makes sound on the unit (reported).

## Not checked

Each item says what kind of gap it is:

- **emulator gap:** the emulator can't show it;
- **device:** needs the unit;
- **analysis:** not read or not worked out.

1. On the unit: #6 (2026-12-09), #1 and all the do-first fixes together (2026-12-10), and #2's Song-screen comparison. #3 still needs its play on the new image. Every other gain is an expectation. *(device)*
2. The emulator has no cache, so all line counts are upper bounds on misses. *(emulator gap)*
3. The real cost of a flash miss: the FlexSPI clock is set by the bootloader and wasn't read. *(device; the register could be logged at boot on the recorder build)*
4. Whether the I-cache is cold each block. The A/B above says flash code costs real time (1-2 points for about 3.8 KB), so it is at least partly cold. How much #12 and #14 would gain is still an estimate. *(device)*
5. Sample tracks are silent on the boot rig (peak 0), on plain CE too: the fake card doesn't give the firmware a project's samples (`PAST_FAILURES.md`, the fake-card row). So the emulator figures above leave out the sample players' SDRAM reads, which is why `W0` showed almost none. `P1` is silent in the emulator for the same reason. On the unit it plays the source project's own sample instruments, but that hasn't been seen yet. *(emulator gap)*
6. Which code causes the 105 and 209 ms gaps, and the 7-37 ms ones. Inferred from code, not tagged. *(device: recorder tagging)*
7. The 6.4 ms per LED refresh is from the bus rate, not timed. *(device)*
8. USB audio cost (#5). USB isn't in the emulator. *(device)*
9. SD timing: streaming underrun, autosave, preload. The emulator fakes the card. *(emulator gap; device)*
10. External MIDI clock tempo jitter (#13). *(device)*
11. Interrupt races in any fix. *(emulator gap)*
12. The closed `.psyn` engines: not read or measured (licence). OXIDE's idle-sleep status. *(analysis; out of scope)*
13. The recorder's SD write path. Only its sleep when off was checked. *(analysis)*
14. The cost figures for #5, #7, #8, #9, #11 and #13 are code estimates only. *(analysis)*
15. Function sizes come from the plain-CE build. The mods build wasn't listed function by function. ITCM after any move needs `tools/mem_budget.py`. *(analysis)*
16. Granular and wavetable modes weren't in any emulator project. *(emulator, not run)*
17. Whether Resample's tap uses the line-in chain (#12). *(analysis)*
18. Whether the IS31FL3731 tolerates a faster I²C clock. Not proposed, not checked. *(analysis)*

19. Emulator runs on image B, the release tier's jobs that cover placement, run directly (`run_tests.py` wants unrelated Synth FX and Level A builds first): the lockup recorder test, boot of `held`, `worst`, `N7` and `P1` (300 blocks each), `held` with the interrupt preempting main-loop code (300 blocks), the diagnostic worst case (20 main loops), the simulator boot, USB audio. All passed. Then the full release tier on image B (`run_tests.py --tier release --jobs 2`, 68 jobs): 67 passed. `masterfx bus` failed one check, "the tracks mixer's bus update is in the build": its name lookup wants exactly one `modsBusUpdate` symbol and image B has two, the function and the veneer the linker added to reach it from ITCM (see #6). Rerun with that lookup skipping `_veneer` symbols (a scratch wrapper; the repo's test is unchanged): all 53 checks passed, including "once a block, from the left tracks mixer only (5 in 5 blocks)". On image A, which is `modular` at the Song Loop 1.2 tag plus the recorder define: the lockup recorder test and the diagnostic worst case passed, and the worst case ended with the same counts as on image B (47,728 notes, 5,342 interrupts inside main-loop code). Image A's source passed the full release tier at the Song Loop 1.2 merge; the recorder define itself was not run through the tier. *(emulator)*

## Found in passing, not performance

- **`AudioConnection::disconnect`** (`core/libs/Audio/AudioStream.cpp`) has two bugs:
  - It returns with audio interrupts still masked when `src->destination_list == NULL`.
  - Its middle-node unlink loop never unlinks.
  No caller exists today: `mtAudioEngine.cpp:2020` calls the filter's own method. So both are latent; fix them before anything uses it.
- **`loop_forward` and the granular players** have an unreachable `return nullptr` without `release()` when `playing` is not 0 or 1.
- **UART MIDI** drops single bytes when its buffer is full (#18).

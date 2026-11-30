# Synth FX Plugins (`.ptsfx`) - Developer Guide

A Synth FX plugin is an effect for the synth parts, in a file on the card. Each synth part has two effect slots, FX1 and FX2, and each slot runs one plugin from `/System/SynthFX/`. The firmware loads the plugin's code into its own memory and runs it in the audio interrupt, once per block of 128 samples, on the part's audio. It works on every synth engine, since it only hears the engine's output.

Synth FX is on the `IMX` devices (**Polyend Tracker+** and **Polyend Tracker Mini**), the ones built with `FEATURE_SYNTH`. The SDK is [`synth-fx-sdk/`](../synth-fx-sdk/); the firmware's side is [`core/synth/fx/`](../core/synth/fx/). The user guide is [`docs/synth_fx.md`](synth_fx.md).

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [SDK Contents](#2-sdk-contents)
3. [Plugin Lifecycle & Audio Model](#3-plugin-lifecycle--audio-model)
4. [Step-by-Step Tutorial: Building a Plugin](#4-step-by-step-tutorial-building-a-plugin)
5. [On the Patch Editor](#5-on-the-patch-editor)
6. [The Header: Flags, State & Knobs (`PTSFX_INFO`)](#6-the-header-flags-state--knobs-ptsfx_info)
7. [Host API Reference (`PtsfxHost`)](#7-host-api-reference-ptsfxhost)
8. [The `.ptsfx` Binary Specification](#8-the-ptsfx-binary-specification)
9. [Firmware Architecture: Memory, Loading, Guards & Storage](#9-firmware-architecture-memory-loading-guards--storage)
10. [Real-Time Audio, CPU & Memory Guidelines](#10-real-time-audio-cpu--memory-guidelines)
11. [Reference Implementations](#11-reference-implementations)
12. [How Synth FX Relates to CE's Plugin Systems](#12-how-synth-fx-relates-to-ces-plugin-systems)

---

## 1. Architecture Overview

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│                          Tracker+ / Tracker Mini firmware                    │
│                                                                              │
│  Main loop                                                                   │
│  ┌───────────────────────────────┐   ┌────────────────────────────────────┐  │
│  │ SynthPatchEditor, button 3:   │   │ core/synth/fx/                     │  │
│  │ the Synth FX rows (FX1, FX2,  │──▶│  catalog of /System/SynthFX/*.ptsfx│  │
│  │ their knobs)                  │   │  loader: code pool 96 KB,          │  │
│  └───────────────────────────────┘   │  state pool 192 KB (SDRAM)         │  │
│                                      │  slots per part, synth_fx.bin      │  │
│                                      └──────────────────┬─────────────────┘  │
│                                                         │ publishes          │
│  Audio interrupt (PolySynth::update), per synth part:   ▼                    │
│  ┌───────────────┐   ┌───────────────┐   ┌──────────────────────────────┐    │
│  │ engine renders│──▶│ FX1 ─▶ FX2    │──▶│ CE's synth time check, sends,│    │
│  │ (any .psyn)   │   │ (in place)    │   │ fader                        │    │
│  └───────────────┘   └───────────────┘   └──────────────────────────────┘    │
└──────────────────────────────────────────────────────────────────────────────┘
                                  ▲
                    ┌─────────────┴──────────────┐
                    │ SD card /System/SynthFX/   │
                    │  *.ptsfx, built with       │
                    │  ptsfx_builder.py          │
                    └────────────────────────────┘
```

### Key facts

* **One code copy, many instances.** A plugin's code is loaded once into the code pool and serves every slot that uses it. Each instance has its own state in the state pool, zeroed before `init`. So a plugin has no globals that change.
* **Position-independent code.** The code runs wherever it lands in the pool. The builder compiles it position independent and checks it by linking it twice at different addresses.
* **On the part's output.** The slots run on what the part's engine has rendered, after `renderAudioBuffer` and before CE's synth time check, the sends and the fader. An engine is never touched from inside: Synth FX only hears its output, so it works the same on CE's prebuilt engines and on any `.psyn`.
* **Settings follow the part, not the patch.** A patch can't hold extra settings, so each part's slots are stored in the project's own file, `synth_fx.bin` (section 9.5). A patch stays as it was.
* **The plugins come on the card.** `make ptsfx` builds the pack and the examples, and CI puts the pack in the SD card download's `System/SynthFX/`. The firmware carries no plugins.

---

## 2. SDK Contents

| File | Purpose |
| :--- | :--- |
| [`synth-fx-sdk/include/ptsfx.h`](../synth-fx-sdk/include/ptsfx.h) | The format: `PtsfxHeader` (476 bytes), `PtsfxParam` (32 bytes), the flags, the knob displays, `PtsfxHost`, the entry types, and the `PTSFX_INFO`, `PTSFX_KNOB` and entry macros. The firmware builds with this same file (`core/makefile` has `-I../synth-fx-sdk/include`). |
| [`synth-fx-sdk/ptsfx_builder.py`](../synth-fx-sdk/ptsfx_builder.py) | Builds a plugin from C or C++ sources and refuses one that breaks the rules. Based on CE's `editor-fx-sdk/ptfx_builder.py`. |
| [`synth-fx-sdk/ptsfx_support.c`](../synth-fx-sdk/ptsfx_support.c) | `memset`, `memcpy` and `memmove`, linked into every plugin (the code has no C library). |
| [`synth-fx-sdk/examples/tremolo.c`](../synth-fx-sdk/examples/tremolo.c) | The smallest useful plugin. |
| [`synth-fx-sdk/examples/delay.c`](../synth-fx-sdk/examples/delay.c) | A short stereo delay with a 64 KB state that widens a mono part. |
| [`synth-fx-sdk/pack/`](../synth-fx-sdk/pack/) | The pack's sources: Bit Crusher, Chorus, Distortion, Flanger, Overdrive and Phaser. |

You need the Arm GNU toolchain, `arm-none-eabi-gcc` (Arm's 10.3 release builds the firmware), and Python 3. From the repository's top:

```bash
make ptsfx
```

builds the pack into `synth-fx-sdk/build/System/SynthFX/` and the examples into `synth-fx-sdk/build/examples/`.

---

## 3. Plugin Lifecycle & Audio Model

### 3.1 The entries

| Entry | Runs in | When |
| :--- | :--- | :--- |
| `PTSFX_INIT(void *st, const PtsfxHost *host)` | main loop | once per instance, on zeroed state |
| `PTSFX_SET_PARAM(void *st, uint32_t index, float value)` | interrupt | before a block: every knob after `init`, then each knob that changed |
| `PTSFX_PROCESS(void *st, float *L, float *R, uint32_t frames, uint32_t in_channels)` | interrupt | each block, in place; `frames` is 128 |
| `PTSFX_RESET(void *st)` | interrupt | the part starts again, or after bad output |
| `PTSFX_FORMAT(const PtsfxHost *host, uint32_t index, float value, char *out, uint32_t size)` | main loop | optional: a knob's text for the screen |

`init`, `set_param`, `process` and `reset` are required; the builder refuses a plugin without them. `format` is optional.

### 3.2 Lifecycle order

1. **Catalog.** Once the card is ready, the firmware makes `/System/SynthFX/` if it is missing, then lists every `.ptsfx` in it (up to 64, in file-name order) and checks each header and file size. A file that fails stays in the list with the reason. The list is read again each time the Synth FX rows open.
2. **Load.** When a slot first picks a plugin, its code is read into the code pool and the instruction cache is synced over it. The code stays while any instance uses it.
3. **Instance.** State is taken from the state pool and zeroed, `init` runs, and every knob is set to its default (or to the project's values) through `set_param`.
4. **Publish.** The main loop makes the instance visible to the interrupt last. From then on the interrupt calls `set_param` for changed knobs and `process` every block.
5. **Swap or remove.** A new plugin fades in over its first block; the one it replaces fades out over its last block. Then the old instance is retired, and its state, and its code if no other instance uses it, go back to the pools.

### 3.3 Channels

* **Mono part:** `R` is null; the plugin works on `L` only.
* **Stereo part** (an engine whose patch metadata gives it stereo output): `R` is given and `in_channels` is 2.
* **Widening plugin on a mono part** (`PTSFX_FLAG_WIDENS`): `R` is given for output only and `in_channels` is 1. The part goes out as stereo (one more audio block) while such a plugin is in a slot.
* **An engine that renders its own sends** (its `.psyn` header's `renders_aux_sends`) has only its main output in the slots; its sends stay as the engine made them.

---

## 4. Step-by-Step Tutorial: Building a Plugin

### Step 1: Write the plugin (`tremolo.c`)

The whole of [`examples/tremolo.c`](../synth-fx-sdk/examples/tremolo.c), shortened:

```c
#include "ptsfx.h"

typedef struct
{
    const PtsfxHost *host;
    float phase;                            /* the LFO, 0 to 1 */
    float rate, depth, depth_now;
    uint32_t shape, started;
} Tremolo;

PTSFX_INFO = {
    0, 0, 0, "Tremolo", "FatRodzianko", 3, {0, 0, 0}, sizeof(Tremolo), 0, 0, 0, 0, 0, 0, 0,
    {
        PTSFX_KNOB("Rate", 0.1, 20, 4, 0.1, "Hz", PTSFX_PARAM_FLOAT),
        PTSFX_KNOB("Depth", 0, 100, 50, 1, "%", PTSFX_PARAM_INT),
        PTSFX_KNOB("Shape", 0, 2, 0, 1, "", PTSFX_PARAM_LIST),
    },
};

PTSFX_INIT(void *st, const PtsfxHost *host)
{
    ((Tremolo *)st)->host = host;           /* state is zeroed; keep host for process() */
}

PTSFX_SET_PARAM(void *st, uint32_t index, float value)
{
    Tremolo *t = (Tremolo *)st;
    if (index == 0) t->rate = value;
    else if (index == 1) t->depth = value * 0.01f;
    else t->shape = (uint32_t)value;
}

PTSFX_RESET(void *st)                       /* back to a fresh instance */
{
    Tremolo *t = (Tremolo *)st;
    t->phase = 0.0f;
    t->started = 0;
}

PTSFX_PROCESS(void *st, float *L, float *R, uint32_t frames, uint32_t in_channels)
{
    /* the gain once per 16 frames, the host's sinf, L and R (if given) in place */
}

PTSFX_FORMAT(const PtsfxHost *host, uint32_t index, float value, char *out, uint32_t size)
{
    /* "Sine", "Square" or "Triangle" for knob 2; leave out empty for the others */
}
```

The first fields of `PTSFX_INFO` (magic, version, flags) are `0, 0, flags`; then the name, the author, the number of knobs, three reserved bytes, the state size, seven zeros (the builder fills in the code's place and the entries' offsets) and the knobs.

### Step 2: Build it

```bash
python synth-fx-sdk/ptsfx_builder.py synth-fx-sdk/examples/tremolo.c -o Tremolo.ptsfx --toolchain <prefix>
```

`<prefix>` is the toolchain's path and name prefix, such as `/opt/arm-gnu-toolchain/bin/arm-none-eabi-`; leave `--toolchain` out if `arm-none-eabi-gcc` is on the path. Several sources can be given. Other options:

| Option | What it does |
| :--- | :--- |
| `-o`, `--output` | The `.ptsfx` file to write (required) |
| `--toolchain` | The tools' prefix |
| `-I`, `-D` | Include folders and defines, as for the compiler |
| `--allow-double` | Accepts calls to double-precision helpers (slow; see section 10) |

The builder compiles for the Cortex-M7 (`-mcpu=cortex-m7 -mfpu=fpv5-sp-d16 -mfloat-abi=hard -mthumb`, `-O2`, `-fPIC`), links the code twice at different addresses, and refuses the plugin if:

* an entry is missing, or `PTSFX_INFO` is;
* it has writable globals (`.data`, `.bss` or a GOT);
* its code differs between the two links, so it wouldn't run where it is loaded;
* it calls double-precision helpers, unless `--allow-double`;
* the header's fields are out of range (section 6).

### Step 3: Put it on the card

Copy `Tremolo.ptsfx` to `/System/SynthFX/` on the card. The file name is what a project stores, so keep it once a project uses the plugin. The header's name is what the list shows. Then open a synth part's Edit Patch screen, press button 3 (**Synth FX**) and pick it in FX1 or FX2.

---

## 5. On the Patch Editor

Button 3 on a synth part's Edit Patch screen shows the Synth FX rows: FX1, its plugin's knobs, FX2, its plugin's knobs. Button 3 again, or picking a section, goes back. On the row of a sample slot (an engine whose metadata gives it sample slots), button 3 is CE's Load WAV instead; its label says which.

* **A slot's row** picks the plugin: None, then every plugin in `/System/SynthFX/` that loaded cleanly, by its header's name, without the one in the part's other slot.
* **A pick is loaded once the encoder rests** for 0.4 s, so turning through the list loads none of the plugins it passes. Until then the old plugin plays on. Delete empties a slot at once.
* **While a plugin loads,** the row reads Loading. The page redraws when the plugin is ready.
* **A knob's row** shows its label and its text. A `PTSFX_PARAM_LIST` knob with up to 16 steps is a list; any other knob is a bar, centered when its range is symmetric (min = -max).
* **The encoder** moves a knob one step a tick. A knob with more than 200 steps moves more per tick, so a turn still crosses its range. Delete puts a knob back to its default, or empties a slot.
* **A project stores** each slot's file name and its knobs' values, for each part. A slot whose file is missing or refused keeps its name and says why, such as `Missing: Delay`. It loads again when the page next opens, once the file is back.
* **A swap** fades the old plugin out over one block and the new one in over its first block, so a slot can change while the part plays.

---

## 6. The Header: Flags, State & Knobs (`PTSFX_INFO`)

### 6.1 Fields you fill in

| Field | Limits |
| :--- | :--- |
| `flags` | `PTSFX_FLAG_WIDENS` or 0 |
| `name` | up to 31 characters; shown in the slot's list |
| `author` | up to 15 characters |
| `num_params` | 0 to 12 |
| `state_size` | 1 byte to 64 KB per instance |
| `params` | the knobs, `PTSFX_KNOB(label, min, max, default, step, unit, display)` |

The code may be up to 32 KB.

### 6.2 Flags (`PTSFX_FLAG_*`)

| Flag | Value | Meaning |
| :--- | :--- | :--- |
| `PTSFX_FLAG_WIDENS` | `0x0001` | Makes stereo from mono, as a chorus does. On a mono part, `process` gets `L` in and writes `L` and `R` (`in_channels` 1). |

Every other bit is reserved: the builder and the firmware refuse a plugin that sets one.

### 6.3 Knobs (`PtsfxParam`)

* a label of up to 10 characters;
* a min, a max and a step over 0. Max - min must be a whole number of steps, at most 100,000 of them;
* a default, on a step;
* a unit of up to 3 characters, shown after the value;
* a display:

| Display | Value | Shown as |
| :--- | :--- | :--- |
| `PTSFX_PARAM_FLOAT` | `'f'` | the value with one decimal |
| `PTSFX_PARAM_INT` | `'d'` | the value as a whole number |
| `PTSFX_PARAM_LIST` | `'l'` | whole steps from min to max, each shown by `format()` |

The host keeps every knob on its steps: its value is always `min + i * step` for a whole `i`, rounded once to single precision (`fmaf(i, step, min)`). Out-of-range values are held at the ends.

---

## 7. Host API Reference (`PtsfxHost`)

`init` gets a pointer to the host's table; keep it in the state if `process` needs it. The functions may be called anywhere, `process` included, except `print`.

| Member | Type | What it is |
| :--- | :--- | :--- |
| `version` | `uint32_t` | 1 |
| `sample_rate` | `float` | 44,100 |
| `block` | `uint32_t` | 128 |
| `sinf`, `cosf`, `tanf`, `tanhf`, `expf`, `logf`, `sqrtf`, `fabsf` | `float (*)(float)` | single-precision maths |
| `powf`, `fminf`, `fmaxf` | `float (*)(float, float)` | single-precision maths |
| `random` | `uint32_t (*)(void)` | 32 fast random bits |
| `print` | `int (*)(char *out, uint32_t size, const char *fmt, float value)` | `snprintf` with one float, such as `"%.1f kHz"`; for `format()` only (the main loop) |

The host's functions are calls into the firmware: use them once per block or per 16 samples, not per sample, where that is enough.

There is no file, screen, memory or MIDI access. A plugin that needs a table brings it as constant data in its code.

---

## 8. The `.ptsfx` Binary Specification

A `.ptsfx` file is the 476-byte header, then the code. Everything is little-endian.

### 8.1 Header (`PtsfxHeader`, 476 bytes)

| Offset | Size | Field | Set by | Meaning |
| ---: | ---: | :--- | :--- | :--- |
| 0 | 4 | `magic` | builder | `0x46535450` (`"PTSF"`) |
| 4 | 2 | `format_version` | builder | 1 |
| 6 | 2 | `flags` | plugin | `PTSFX_FLAG_*` |
| 8 | 32 | `name` | plugin | ended by a 0 |
| 40 | 16 | `author` | plugin | ended by a 0 |
| 56 | 1 | `num_params` | plugin | 0 to 12 |
| 57 | 3 | `reserved` | plugin | 0 |
| 60 | 4 | `state_size` | plugin | bytes per instance |
| 64 | 4 | `code_offset` | builder | where the code starts in the file |
| 68 | 4 | `code_size` | builder | up to 32 KB |
| 72 | 4 | `init_offset` | builder | from the code's start, Thumb bit clear |
| 76 | 4 | `set_param_offset` | builder | |
| 80 | 4 | `process_offset` | builder | |
| 84 | 4 | `reset_offset` | builder | |
| 88 | 4 | `format_offset` | builder | `0xFFFFFFFF` (`PTSFX_NO_ENTRY`) if there is none |
| 92 | 384 | `params` | plugin | 12 `PtsfxParam` of 32 bytes |

### 8.2 Knob (`PtsfxParam`, 32 bytes)

| Offset | Size | Field |
| ---: | ---: | :--- |
| 0 | 11 | `label` (ended by a 0) |
| 11 | 1 | `display_type` |
| 12 | 4 | `min_val` (float) |
| 16 | 4 | `max_val` (float) |
| 20 | 4 | `default_val` (float) |
| 24 | 4 | `step` (float) |
| 28 | 4 | `unit` (ended by a 0) |

### 8.3 What the firmware checks

At listing: the magic and version; no unknown flags; a name and an author that end within their fields; at most 12 knobs and the reserved bytes 0; a state size from 1 byte to 64 KB and a code size from 1 byte to 32 KB; the code right after the header and ending at the file's end; every entry inside the code on an even offset; and every knob's label, display, range, step and default. A plugin that fails is listed with the reason and can't be picked.

---

## 9. Firmware Architecture: Memory, Loading, Guards & Storage

### 9.1 Where it runs

| Part | Where | File |
| :--- | :--- | :--- |
| `begin` (before a part's blocks are taken) and `run` (after the engine renders) | audio interrupt, `PolySynth::update` (`core/libs/Audio/synth_PolySynth.cpp`) | `SynthFxInsert.cpp` |
| catalog, loader, pools, guards | main loop; `process` and `reset` in the interrupt | `SynthFxPlugins.cpp`, `SynthFxPlatform.cpp` |
| slots and picks | main loop, from `Tracker::update` | `SynthFxSlots.cpp` |
| the project's file | main loop, from CE's project open, save and Workspace steps | `SynthFxSettings.cpp` |
| the rows | main loop | `SynthFxRows.cpp`, hooks in `SynthPatchEditor.cpp` |

The interrupt only reads what the main loop publishes. An instance's `active` byte is set last when it is made and cleared first when it goes; on this single core the main loop never runs while the interrupt does, so a cleared instance is never running. For a knob, the main loop stores the value and then sets the knob's dirty byte; the interrupt clears the byte, reads the value and calls `set_param`.

`SynthFxPlugins.cpp` reaches the card only through a small interface (`core/include/pluginkit/FileIo.h`, shared with Master FX), and its tables through `core/include/pluginkit/`, so it builds and runs on a computer too.

### 9.2 Memory

| Pool | Size | Where | Holds |
| :--- | ---: | :--- | :--- |
| Code pool | 96 KB | SDRAM (`EXTERNAL_RAM`), 32-byte aligned, executable | each loaded plugin's code, once |
| State pool | 192 KB | SDRAM, 32-byte aligned | each instance's state |
| Limits | | | 8 different plugins loaded, 6 instances (3 parts x 2 slots), 64 catalog entries |

A slot whose plugin doesn't fit shows **No room**. The six pack plugins fit every slot at once with room to spare. The limits matter for big plugins: three instances with the largest state (64 KB, such as the Delay example's 64,020 bytes) fill the state pool, and three plugins with 30 KB of code fill the code pool (two with the largest, 32 KB).

Neither pool moves a block once given, since the interrupt may be running it: first fit, holes reused. Synth FX uses no heap. Its pools, tables and buffers take 315,600 bytes of SDRAM, out of 320 KB taken from `SAMPLE_MEMORY_SIZE` on `IMX` ([`docs/memory_map.md`](memory_map.md)); they are separate from CE's 6 MB `.psyn` pool (`PSYN_RAM_POOL_SIZE`). In the CPU's fast internal memory it adds 148 bytes of variables (DTCM) and 704 bytes of audio-interrupt code (ITCM).

### 9.3 Loading and the cache

The code is read from the card in the main loop, then the data cache is cleaned and the instruction cache invalidated over it with CE's `PtfxLoader::syncInstructionCache`, the same step CE's `.ptfx` and `.psyn` loaders take. Plugin code runs from SDRAM through the caches.

The firmware leaves the card alone while it is missing or lent to a computer over USB storage.

### 9.4 Guards

A plugin is someone else's code in the audio interrupt, so the firmware watches it:

* **Time.** Each `process` call is timed with the cycle counter. Over a quarter of a block (about 435,000 cycles at 600 MHz) for 8 blocks in a row, the slot is bypassed and the row says so. If CE's synth limit (below) trips in a block where the plugin was over that quarter, it is bypassed at once instead, so CE silences the synth only that once. It stays bypassed, even if a knob makes the plugin faster, until you pick the plugin again or open the project again.
* **Output.** NaN or infinity becomes 0, and the plugin is reset before its next block. Anything beyond ±4 is held at ±4.
* **Start.** A marker file, `/System/SynthFX/.starting`, is on the card from when a new plugin is first made until it has run 5 seconds. If the unit stops in that time, from a hang or a crash, the marker is still there at the next start. Then the plugins a project asks for aren't loaded until you pick a plugin yourself and it runs 5 seconds.
* A plugin that crashes or never returns can't be stopped: the start marker is for that.

CE's synth has its own guard on top: `PolySynth::update` stops rendering the synth parts for 32 blocks (about 93 ms) when the parts together take more than 2.1 ms of a block's 2.9 ms. The slots run before that check, so their time counts. A heavy set of slots that stays under Synth FX's quarter-block guard can still trip CE's, and then nothing is bypassed: CE's silences repeat until the load comes down.

### 9.5 Storage

Each part's two slots are in `synth_fx.bin` in the project's folder, next to CE's own files. CE's project steps carry it: opening a project copies it into the Workspace, saving copies it back, and the Workspace's copy is written when the slots have changed. A project without it opens with every slot empty, and a patch never holds Synth FX settings, so projects and patches keep working on a build without Synth FX.

`synth_fx.bin`, version 1, 584 bytes, little-endian:

| Offset | Size | Field |
| ---: | ---: | :--- |
| 0 | 4 | `"PSFX"` |
| 4 | 1 | version (1) |
| 5 | 1 | parts (3) |
| 6 | 1 | slots per part (2) |
| 7 | 1 | knobs per slot (12) |
| 8 | 576 | for each part, FX1 then FX2: the plugin's file name (48 bytes, ended by a 0 and zeros after it; empty for none), then its 12 knobs (floats; NaN for the plugin's default) |

A file that is missing, damaged or of another version reads as every slot empty. A bad file name empties its slot, a knob that isn't finite reads as NaN, and a plugin in both slots of a part stays in FX1 only.

---

## 10. Real-Time Audio, CPU & Memory Guidelines

1. **Single precision.** Use `float`, `0.5f`, and the host's `sinf` and others. A `double`, or a literal like `0.5` without `f`, is done in software and is slow. The builder refuses double-precision helpers unless `--allow-double`.
2. **No globals that change.** All state is in the instance's memory. Constant tables are fine.
3. **No heap, no files, no screen, nothing that waits.**
4. **`reset` gives a fresh instance.** Starting lazily on the first block, from the knobs as they are then, is the easy way.
5. **Smooth knob moves** that would click, as the Tremolo does with Depth.
6. **Hoist work out of the sample loop.** The host's functions are calls.
7. **Keep big state access local.** The state is in SDRAM behind the data cache: a big state read all over the place (a long delay line) costs more on the unit than its instruction count says.

### Cost

Six slots can be running, two on each of three parts, beside the synths' own voices, and the synths alone can use most of the CPU. Aim for a small fraction of a block.

Instructions per block, counted in an emulator over each plugin's settings (every knob's ends, every knob swept, random settings): the mean and the most on a mono part (widened, for a widening plugin) and on a stereo part. A block is 1,741,497 cycles at 600 MHz.

| Plugin | Mono: mean / most | Stereo: mean / most | Most, as a share of a block |
| :--- | ---: | ---: | ---: |
| Bit Crusher | 3,334 / 4,283 | 6,659 / 8,556 | 0.49 % |
| Chorus (widens) | 8,613 / 8,616 | 8,998 / 9,001 | 0.52 % |
| Distortion (4x oversampled) | 35,679 / 39,265 | 71,548 / 78,783 | 4.52 % |
| Flanger (widens) | 9,895 / 9,898 | 10,279 / 10,283 | 0.59 % |
| Overdrive (2x oversampled) | 21,740 / 25,349 | 43,627 / 50,147 | 2.88 % |
| Phaser (widens) | 9,352 / 9,355 | 9,637 / 9,641 | 0.55 % |
| Tremolo (example) | 1,247 / 1,253 | 1,631 / 1,637 | 0.09 % |
| Delay (example, widens) | 8,520 / 8,734 | 8,391 / 8,605 | 0.50 % |

The runtime's own work around a plugin, measured on two of them, adds 1,004 instructions per block (Overdrive) and 1,810 (Chorus, widened). The Distortions cost twice as much on a stereo part, where they run on each side. Instructions aren't cycles: SDRAM and the caches add to them on the unit. CE's 2.1 ms synth limit (section 9.4) applies to the engine and its slots together.

---

## 11. Reference Implementations

* **`examples/tremolo.c`:** the smallest useful plugin. It has a list knob shown by `format()`, uses the host's `sinf`, smooths Depth, and starts lazily so `reset` matches a fresh instance.
* **`examples/delay.c`:** a short stereo delay, up to 180 ms. It has a 64 KB state, widens a mono part, and reads a smoothed time between samples.
* **`pack/`:** the pack. Each plugin is a few lines in its own file around `pack.h`; the arithmetic is in `synthFxDsp.h`. Chorus, Flanger and Phaser widen.

---

## 12. How Synth FX Relates to CE's Plugin Systems

CE has two plugin formats of its own: `.psyn` synth engines ([`docs/custom_synth_sdk.md`](custom_synth_sdk.md)) and `.ptfx` sample-editor effects ([`docs/modular_effects_system.md`](modular_effects_system.md)). Synth FX follows them where the job is the same and differs where it isn't.

| | `.psyn` | `.ptfx` | `.ptsfx` (Synth FX) |
| :--- | :--- | :--- | :--- |
| What it is | a synth engine | an offline sample-editor effect | a real-time effect on a synth part |
| Card folder | `/System/Synths/` | `/System/Effects/` | `/System/SynthFX/` |
| Header | 128 bytes, magic and API version | 472 bytes, magic and version | 476 bytes, magic and version |
| Host table | `PsynHostApi` | `PtfxHostApi` | `PtsfxHost` (versioned) |
| Code | relocated ELF, `.data`/`.bss` and constructors allowed | position-independent | position-independent, no `.data`/`.bss` |
| Instances | one engine, voices as objects | one run on a buffer | one code copy, state per instance (up to 6) |
| Memory | 1,920 KB arena in CE's 6 MB pool, LRU eviction | the sample editor's shared scratch | 96 KB code and 192 KB state pools, no eviction |
| Cache | data clean and instruction invalidate | `syncInstructionCache` | `syncInstructionCache` |
| Runs in | audio interrupt | main loop | audio interrupt |
| Loads | boot preload up to 1 MB, then on selection | when applied | on selection, after the encoder rests |
| Guards | CE's 2.1 ms synth limit | none needed (main loop) | time, output and start marker, inside CE's limit |
| File I/O for the plugin | `read_file`, `load_wav_file` (outside the audio thread) | file parameters | none |
| Builder | `psyn_builder.py` from an ELF | `ptfx_builder.py` | `ptsfx_builder.py` (from `ptfx_builder.py`) |
| Shipped | CE's SD card download | CE's SD card download | CE's SD card download |

Why the differences:

* **No `.data`/`.bss`.** One `.psyn` engine is loaded once, and its voices are objects. A Synth FX plugin's one code copy can serve several slots at once, so its state must be per instance. Relocating writable globals per instance would mean a code copy each.
* **No eviction.** The interrupt may be running any loaded plugin; a block is never moved or reused while an instance has it.
* **No file access.** Everything a plugin does happens in the audio interrupt or the screen's text, where the card can't be used.

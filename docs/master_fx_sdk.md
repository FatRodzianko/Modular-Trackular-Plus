# Master FX Plugins (`.ptmfx`) - Developer Guide

A Master FX plugin is a master effect in a file on the card. The Polyend Tracker, Tracker+ and Tracker Mini have three master slots: the reverb, the delay and the limiter (called the dynamics slot here). Each slot plays CE's own effect (Stock) or one plugin from `/System/MasterFX/` made for that slot. The firmware copies the plugin's code into the slot's own code area and runs it in the audio interrupt, once per block of 128 samples, where CE's effect would run.

Master FX is on all three units, and one build of a plugin runs on each. The SDK is [`master-fx-sdk/`](../master-fx-sdk/); the firmware's side is [`core/AudioEngine/masterfx/`](../core/AudioEngine/masterfx/), with hooks in CE's reverb, delay, limiter, amplifier and mixer objects ([`core/libs/Audio/`](../core/libs/Audio/)) and in the Master page ([`core/interface/masterParams/`](../core/interface/masterParams/)). The user guide is [`docs/master_fx.md`](master_fx.md).

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [SDK Contents](#2-sdk-contents)
3. [Plugin Lifecycle & Audio Model](#3-plugin-lifecycle--audio-model)
4. [Step-by-Step Tutorial: Building a Plugin](#4-step-by-step-tutorial-building-a-plugin)
5. [On the Master Page](#5-on-the-master-page)
6. [The Header: Slot, Flags, Labels, State & Knobs (`PTMFX_INFO`)](#6-the-header-slot-flags-labels-state--knobs-ptmfx_info)
7. [Host API Reference (`PtmfxHost`)](#7-host-api-reference-ptmfxhost)
8. [The `.ptmfx` Binary Specification](#8-the-ptmfx-binary-specification)
9. [Firmware Architecture: Memory, Loading, Guards & Storage](#9-firmware-architecture-memory-loading-guards--storage)
10. [Real-Time Audio, CPU & Memory Guidelines](#10-real-time-audio-cpu--memory-guidelines)
11. [Reference Implementations](#11-reference-implementations)
12. [How Master FX Relates to CE's Plugin Systems](#12-how-master-fx-relates-to-ces-plugin-systems)

---

## 1. Architecture Overview

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│                  Tracker / Tracker+ / Tracker Mini firmware                  │
│                                                                              │
│  Main loop                                                                   │
│  ┌───────────────────────────────┐   ┌────────────────────────────────────┐  │
│  │ Master page: Reverb, Delay    │   │ core/AudioEngine/masterfx/         │  │
│  │ and Limiter lists; the slots' │──▶│  catalog of MasterFX/*.ptmfx       │  │
│  │ pages: own knobs, Ducks and   │   │  loader: an 8 KB code area a slot  │  │
│  │ Tracks lists                  │   │  (ITCM; SDRAM on the Tracker)      │  │
│  └───────────────────────────────┘   │  master_fx.bin per project         │  │
│                                      └──────────────────┬─────────────────┘  │
│                                                         │ installs           │
│  Audio interrupt, in CE's own objects:                  ▼                    │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────────────────────────┐  │
│  │ reverb send  │ │ delay send   │ │ the master (and the Sidechain key)   │  │
│  │ ─▶ reverb    │ │ ─▶ delay     │ │ ─▶ dynamics slot, in CE's limiter    │  │
│  │    slot      │ │    slot      │ │ (ducked tracks: their amplifiers;    │  │
│  │              │ │              │ │  a bus: CE's tracks mixer)           │  │
│  └──────────────┘ └──────────────┘ └──────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────────────┘
                                  ▲
                    ┌─────────────┴──────────────┐
                    │ SD card /System/MasterFX/  │
                    │  *.ptmfx, built with       │
                    │  ptmfx_builder.py          │
                    └────────────────────────────┘
```

### Key facts

* **One plugin a slot, in CE's place.** A slot's plugin runs inside CE's own object (the reverb, the delay or the limiter), on the same blocks CE's effect gets. CE's effect stays in the firmware: Stock in a slot is CE's effect, unchanged. There is no other switch.
* **CE's knobs stay CE's.** Size, Damping, Predelay and Diffusion; PingPong, Sync, Rate, Time, Feedback and Filter; Attack, Release and Threshold stay in the project as CE keeps them. The plugin reads them from the block every time and may rename their labels on the slot's page. It can add up to two knobs of its own; a dynamics plugin can have five, three of them in place of Attack, Release and Threshold on the page (section 3.6).
* **Fixed memory, given by the slot.** The code is copied into the slot's 8 KB code area (fast RAM, ITCM, on the Tracker+ and Mini; SDRAM on the Tracker). The state (up to 1 KB for the reverb, 512 bytes for the others) is in SDRAM, and the slot's buffers are CE's own: the reverb's two 32 KB buffers, the delay's three 512 KB lines, and 64 KB of SDRAM for the dynamics slot. A plugin has no globals that change and no heap.
* **One build for all three units.** The builder compiles for the Cortex-M4 with its single-precision FPU (FPv4-SP), the Tracker's processor. The Tracker+'s and Mini's Cortex-M7 runs the same code, as it runs CE's `.ptfx` plugins.
* **Position-independent code.** The slots' code areas are fixed in one firmware but move between builds and differ between units, so the builder compiles the code position independent and checks it by linking it twice at different addresses.
* **Settings follow the project.** Each slot's file name and own knobs' values, and the dynamics slot's Ducks or Tracks list, are in the project's own file, `master_fx.bin` (section 9.5). CE's fields aren't touched, so the project opens on a build without Master FX and plays CE's effects there.
* **The plugins come on the card.** `make ptmfx` builds the pack and the examples, and CI puts the pack in the SD card download's `System/MasterFX/` (section 9.6). The firmware carries no plugins: with none on the card, every slot plays Stock.

---

## 2. SDK Contents

| File | Purpose |
| :--- | :--- |
| [`master-fx-sdk/include/ptmfx.h`](../master-fx-sdk/include/ptmfx.h) | The format: `PtmfxHeader` (336 bytes), `PtmfxParam` (32 bytes), the slots, the flags, `PtmfxHost`, `PtmfxMemory`, CE's knobs for each slot (`PtmfxReverbKnobs`, `PtmfxDelayKnobs`, `PtmfxDynamicsKnobs`), `PtmfxBlock`, the entry types, and the `PTMFX_INFO`, `PTMFX_KNOB` and entry macros. The firmware builds with this same file (`core/makefile` has `-I../master-fx-sdk/include`). |
| [`master-fx-sdk/ptmfx_builder.py`](../master-fx-sdk/ptmfx_builder.py) | Builds a plugin from C or C++ sources and refuses one that breaks the rules. Built on Synth FX's `synth-fx-sdk/ptsfx_builder.py`, itself adapted in part from CE's `editor-fx-sdk/ptfx_builder.py`. |
| [`master-fx-sdk/ptmfx_support.c`](../master-fx-sdk/ptmfx_support.c) | `memset`, `memcpy` and `memmove`, linked into every plugin (the code has no C library). |
| [`master-fx-sdk/examples/room.c`](../master-fx-sdk/examples/room.c) | A small reverb: float blocks, both of the reverb slot's memory areas, CE's four knobs and one own knob. |
| [`master-fx-sdk/examples/ducker.c`](../master-fx-sdk/examples/ducker.c) | A sidechain ducker for the dynamics slot: a key, a renamed label, a list knob shown by `format()`, the meter, and ducking chosen tracks (`PTMFX_FLAG_DUCK`). |
| [`master-fx-sdk/pack/`](../master-fx-sdk/pack/) | The pack's sources. `pack.cpp` builds the six reverbs and two delays, one `-DFX_*` define each, from the `*_dsp.h` headers; `glue.cpp` and `compressor.cpp` are the two dynamics plugins. |

You need the Arm GNU toolchain, `arm-none-eabi-gcc` (Arm's 10.3 release builds the firmware), and Python 3. From the repository's top:

```bash
make ptmfx
```

builds the pack into `master-fx-sdk/build/System/MasterFX/` and the examples into `master-fx-sdk/build/examples/`.

---

## 3. Plugin Lifecycle & Audio Model

### 3.1 The entries

| Entry | Runs in | When |
| :--- | :--- | :--- |
| `PTMFX_INIT(void *st, const PtmfxMemory *mem, const PtmfxHost *host)` | main loop | once, on zeroed state, when the plugin is put in its slot. Keep `mem` and `host`; don't write to the memory yet |
| `PTMFX_SET_PARAM(void *st, uint32_t index, float value)` | interrupt | before a block: every own knob after `init`, then each one that changed |
| `PTMFX_RESET(void *st)` | interrupt | before the first block, and after every clear of the slot's memory: start over in it |
| `PTMFX_PROCESS(void *st, const PtmfxBlock *b)` | interrupt | each block; returns the gain it applied, for the Limiter page's meter (1.0 is none; the reverb and delay return 1.0) |
| `PTMFX_FORMAT(const PtmfxHost *host, uint32_t index, float value, char *out, uint32_t size)` | main loop | optional: an own knob's text for the screen |

`init`, `set_param`, `process` and `reset` are required; the builder refuses a plugin without them. `format` is optional.

### 3.2 Lifecycle order

1. **Catalog.** Once the card is usable, the firmware makes the `MasterFX` folder in the card's system folder if it is missing, then lists every `.ptmfx` in it (up to 64, in file-name order; a name of more than 47 characters isn't listed) and checks each header and the file's size. Only the files that pass are offered in the lists. The folder is listed again each time a project opens and each time the Master page opens, so a file copied to the card since shows then, and a project's file that was missing plays.
2. **Read.** When a slot gets a plugin (picked on the Master page, or asked for by a project), its file is read into a load buffer in SDRAM and checked again, for that slot. What plays keeps playing meanwhile.
3. **Install.** CE's object for the slot is stopped (the limiter instead passes the master through untouched). The code is copied into the slot's code area and the instruction cache synced over it, the state is zeroed, `init` runs, and the own knobs are set to the project's values (or their defaults).
4. **Clear, then play.** CE's own clear empties the reverb's or the delay's buffers (the dynamics slot's 64 KB is zeroed); the effect is silent for the clear, and the dry sound isn't touched. Then `reset` runs before the first block, `set_param` for each knob, and `process` every block from then on.
5. **Swap or remove.** Picking another plugin stops the slot and installs the next one the same way; the old plugin's code and state are overwritten. Picking Stock stops the slot and starts CE's effect again, in buffers CE clears itself.

`reset` also runs whenever CE clears the slot's buffers (a project load, an export, the sample editor, the recorder), when CE resets its limiter (the dynamics slot), and after a float plugin's output wasn't a number (section 9.4).

### 3.3 Blocks

`PtmfxBlock` holds 16-bit pointers (Q15, CE's own samples) or, with `PTMFX_FLAG_FLOAT`, float pointers (±1.0 at full scale); a float plugin uses only the float ones. `frames` is 128. `knobs` points at CE's knobs for the slot, as its page left them (section 6.4).

| Slot | In | Out | `knobs` |
| :--- | :--- | :--- | :--- |
| Reverb | `left`/`right` (`fleft`/`fright`): the reverb send | the return, in place | `PtmfxReverbKnobs` |
| Delay | `in` (`fin`): the mono delay send | `left`/`right` (`fleft`/`fright`): the return, to fill | `PtmfxDelayKnobs` |
| Dynamics | `left`/`right` (`fleft`/`fright`): the master; `key_left`/`key_right` (`fkey_left`/`fkey_right`): the Sidechain key, or null when it is off | the master, in place | `PtmfxDynamicsKnobs` |

* **The reverb's return,** as CE makes it: `send + (wet - send) * amount`. `input_gain` is CE's gain into the reverb.
* **The delay's return** starts as whatever was in the blocks: write every frame of both sides.
* **A key** is the Sidechain list's pick on the Limiter page. With a key, CE's limiter turns down everything but the key; Compressor and the Ducker do the same (`out = key + gain * (master - key)`).
* **Float blocks** are converted from CE's 16-bit samples before `process` and back after it, rounded and held at 16-bit full scale: nothing limits the output after a plugin, so past ±1.0 it clips. The host's conversions and its output check (section 9.4) aren't counted by the time guard.

### 3.4 Ducking chosen tracks (`PTMFX_FLAG_DUCK`)

A float dynamics plugin with `PTMFX_FLAG_DUCK` can turn down chosen tracks instead of the master. On the Limiter page (section 5), the Ducks list picks them: sample tracks 1 to 8 and, on the Tracker+ and Mini, synth parts 1 to 3. While the list has any and a key is chosen:

* `b->gain` points at 128 floats for the plugin to fill: for each frame, the factor it would apply to the master there, its makeup included.
* `fleft`/`fright` and `fkey_left`/`fkey_right` all hold the key. What the plugin leaves in `fleft`/`fright` is thrown away; the master passes through untouched.
* The host multiplies each chosen track by the gain at the track's panning amplifier, after its volume and panning. The track's reverb and delay sends are taken before that point, so they aren't ducked. The gain is held within 0 to 4; a value that isn't a number becomes 1 and the plugin is reset.
* The gain is worked out once a block, from that block's key. A track the audio engine updates after the key's source gets this block's gain; one it updates before gets the block before's, 2.9 ms late.
* `process` still returns the meter's value; the meter shows the gain's turning down.

Without a key, or with no tracks in the list, the plugin runs on the master as usual and `b->gain` is null.

### 3.5 A bus of chosen tracks (`PTMFX_FLAG_BUS`)

A float dynamics plugin with `PTMFX_FLAG_BUS` can work on a group of tracks instead of the master, as a bus compressor on a drum group does. Its Limiter page has the Tracks list in the Sidechain list's place, always up (section 5): Master, sample tracks 1 to 8 and, on the Tracker+ and Mini, synth parts 1 to 3. With Master, the plugin runs on the master as usual. With tracks in the list:

* It runs in CE's tracks mixer, where the tracks and synth parts are summed, not on the master. `fleft`/`fright` hold the chosen tracks' sum as that mixer gets them: after each track's volume and panning, without the reverb and delay returns. With several loud tracks it can be past ±1.0.
* The plugin works on it in place, as it would on the master. The host adds what the plugin left to the other tracks' sum, and CE's mixer saturates the total as it would its own sum (the project's Saturation). So the other tracks, the sends and the returns aren't touched.
* There is no key: `fkey_left`/`fkey_right` are null, `key_on` is 0 and the Sidechain list isn't shown. `BUS` and `DUCK` can't be set together.
* When the bus starts (the list goes from Master to tracks), the limiter passes the master through and the bus begins a block later. While it runs, the limiter passes the master through and its meter shows the plugin's gain.
* The output is guarded as any float block's (section 9.4), but held within ±11.0 (CE's tracks mixer's 11 inputs at full scale) instead of ±4.0.

### 3.6 Own Attack, Release and Threshold (`PTMFX_FLAG_OWN_DYNAMICS`)

A dynamics plugin with `PTMFX_FLAG_OWN_DYNAMICS` has three to five own knobs. Knobs 0, 1 and 2 take the Limiter page's first three columns, where CE's Attack, Release and Threshold are; knobs 3 and 4 take columns 5 and 6, before Back. CE's three knobs stay in the project and in the block (`PtmfxDynamicsKnobs`), unchanged, and the page doesn't show them, so the plugin's `labels` for them aren't used. Without the flag a plugin has at most two own knobs. Glue uses it, with Attack, Release and Threshold of its own ranges, Ratio and Makeup.

---

## 4. Step-by-Step Tutorial: Building a Plugin

### Step 1: Write the plugin (`ducker.c`)

The heart of [`examples/ducker.c`](../master-fx-sdk/examples/ducker.c), shortened, with the author left for you to fill in:

```c
#include "ptmfx.h"

typedef struct
{
    const PtmfxHost *host;
    float depth;                            /* 0 to 1: how far down a full duck goes */
    uint32_t smooth;                        /* the curve: 0 linear, 1 smooth */
    float attackMs, releaseMs, threshold;   /* CE's knobs as last seen */
    float attack, release, inverse;         /* worked out from them */
    float level;                            /* the follower */
} Ducker;

PTMFX_INFO = {
    0, 0, PTMFX_FLAG_FLOAT | PTMFX_FLAG_DUCK, /* magic and version (the builder's), flags */
    PTMFX_SLOT_DYNAMICS, 2, {0, 0},         /* slot, own knobs, reserved */
    "Ducker", "Your Name",
    {"", "", "Trigger"},                    /* CE's Attack and Release as they are; Threshold renamed */
    sizeof(Ducker),
    0, 0, 0, 0, 0, 0, 0,                    /* the code's place and the entries (the builder's) */
    {0, 0, 0},
    {
        PTMFX_KNOB("Depth", 0, 100, 60, 1, "%", PTMFX_PARAM_INT),
        PTMFX_KNOB("Curve", 0, 1, 1, 1, "", PTMFX_PARAM_LIST),
    },
};

PTMFX_INIT(void *st, const PtmfxMemory *mem, const PtmfxHost *host)
{
    Ducker *d = (Ducker *)st;               /* state is zeroed */
    d->host = host;                         /* keep it for process() */
    d->attackMs = d->releaseMs = d->threshold = -1.0f;   /* worked out on the first block */
}

PTMFX_SET_PARAM(void *st, uint32_t index, float value)
{
    /* Depth as 0 to 1, or the curve */
}

PTMFX_RESET(void *st)                       /* the slot starts over */
{
    ((Ducker *)st)->level = 0.0f;
}

PTMFX_PROCESS(void *st, const PtmfxBlock *b)
{
    /* CE's Attack, Release and Threshold from b->knobs, when they change;
       then per frame: follow the key (or the master), and write the gain into b->gain when it
       is set, or turn the master down by it; return the block's mean gain for the meter */
}

PTMFX_FORMAT(const PtmfxHost *host, uint32_t index, float value, char *out, uint32_t size)
{
    /* "Linear" or "Smooth" for knob 1; leave out empty for Depth, which keeps the host's text */
}
```

The fields of `PTMFX_INFO` in order: magic and version (`0, 0`, the builder's), the flags, the slot, the number of own knobs, two reserved bytes, the name, the author, the labels for CE's knobs, the state size, seven zeros (the builder fills in the code's place and the entries' offsets), three reserved words, and the own knobs.

The name is shown in the slot's list and its page's title. A name too wide for the Master page's column can have a short one after it, for that column: `"Compressor\0Comp"`. The name, its 0, the short name and its 0 must fit in the 32 bytes.

### Step 2: Build it

```bash
python master-fx-sdk/ptmfx_builder.py master-fx-sdk/examples/ducker.c -o Ducker.ptmfx --toolchain <prefix>
```

`<prefix>` is the toolchain's path and name prefix, such as `/opt/arm-gnu-toolchain/bin/arm-none-eabi-`; leave `--toolchain` out if `arm-none-eabi-gcc` is on the path. Several sources can be given, C or C++. Other options:

| Option | What it does |
| :--- | :--- |
| `-o`, `--output` | The `.ptmfx` file to write (required) |
| `--toolchain` | The tools' prefix |
| `-I`, `-D` | Include folders and defines, as for the compiler |
| `--allow-double` | Accepts calls to double-precision helpers (slow; see section 10) |

The builder compiles for the Cortex-M4 (`-mcpu=cortex-m4 -mfpu=fpv4-sp-d16 -mfloat-abi=hard -mthumb`, `-O2`, `-fPIC`), the same target as CE's `.ptfx` builder, so one file runs on the Tracker, the Tracker+ and the Mini. FPv4-SP has no double-precision instructions, so the code never contains any: a `double` is done by the compiler's software helpers instead. The builder links the code twice at different addresses and refuses the plugin if:

* an entry is missing, or `PTMFX_INFO` is;
* it has writable globals (`.data`, `.bss` or a GOT);
* its code differs between the two links, so it wouldn't run where it is loaded;
* it calls double-precision helpers, unless `--allow-double`;
* its code and constants are over 8 KB, the slot's code area;
* the header's fields are out of range (section 6).

### Step 3: Put it on the card

Copy `Ducker.ptmfx` to `/System/MasterFX/` on the card (`/.system/MasterFX/` on a card whose system folder is the hidden `/.system/`). The file name is what a project stores, so keep it once a project uses the plugin. The header's name is what the lists show. Then pick it in the Master page's Limiter column.

---

## 5. On the Master Page

The user guide, with each page: [`docs/master_fx.md`](master_fx.md).

* **The Master page** has three lists, Reverb, Delay and Limiter, after Volume. Each has Stock (CE's effect), then every plugin in `/System/MasterFX/` made for that slot that passed the checks, by its header's name, in file-name order. Delete in a list goes back to Stock. A pick plays once the encoder has rested on it for 150 ms, or when you leave the page; the slot's effect is silent while its memory is cleared. Under each column the choice's name (or its short name) is cut to what fits in the column's 94 px, so keep names short. A project's file that isn't on the card, or that the checks refuse, reads `Missing` in the list and under the column; the slot's page title names the file.
* **The slot's page** (the Reverb, Delay or Limiter button) is CE's, with the plugin's labels in place of CE's where it gives them. A Limiter plugin that gives none gets `Attack`, `Release` and `Threshold`, not CE's `LimiterAtt`, `LimiterRls` and `LimiterThr`: a plugin's page doesn't say Limiter. The title says what plays: `Reverb: Shimmer`; a Limiter plugin's name alone, such as `Glue`; `Reverb: Missing: Gone.ptmfx`.
* **Own knobs** sit in columns 5 and 6 of the Reverb and Limiter pages, and with `PTMFX_FLAG_OWN_DYNAMICS` in the Limiter page's columns 0 to 2 too: the label, the text (the plugin's `format()`, else the value and the unit), and a bar. The buttons under the columns pick them, the encoder and Up and Down step them, and Delete puts a knob back to its default. The Delay page has no free column: a delay plugin's own knobs play at their defaults, so give a delay plugin defaults that work.
* **The Ducks list** (section 3.4) is in column 4 of the Limiter page, always up while a plugin with `PTMFX_FLAG_DUCK` plays. The source comes first: CE's Sidechain list moves to column 3, whose button then does what CE's column 4 button does, and CE's Gain Reduce meter moves above Back. The list has Master, Track 1 to 8 and, on the Tracker+ and Mini, Synth 1 to 3. The button under column 4 selects it, then marks or clears the item under the cursor (Master clears them all); the encoder moves the cursor; Delete goes back to Master. The column's label says `Master`, the one track (`Track 3`, `Synth 1`), or how many (`3 tracks`).
* **The Tracks list** (section 3.5) is in column 4, in CE's Sidechain list's place, always up while a plugin with `PTMFX_FLAG_BUS` plays (a bus plugin has no key). It has the same items and works the same way; Gain Reduce stays in column 3. Picking another plugin in the Limiter slot sets the Ducks or Tracks list back to Master.
* **A project stores** each slot's file name and its own knobs' values, and the Ducks or Tracks list. A file that is missing or refused plays Stock meanwhile, and the slot's title says so; it is looked for again when a project is next opened or the Master page next opens.
* **A plugin stopped by the time guard** (section 9.4) reads `Bypassed` under the slot's column on the Master page, and its page's title adds `(bypassed)`. It stays bypassed until it is installed again: pick another choice in the slot, then the plugin. Opening a project that uses the same plugin keeps the installed one, bypassed.

---

## 6. The Header: Slot, Flags, Labels, State & Knobs (`PTMFX_INFO`)

### 6.1 Fields you fill in

| Field | Limits |
| :--- | :--- |
| `flags` | `PTMFX_FLAG_FLOAT`; `PTMFX_FLAG_DUCK` (with `FLOAT`, dynamics only); `PTMFX_FLAG_BUS` (with `FLOAT`, dynamics only, not with `DUCK`); `PTMFX_FLAG_OWN_DYNAMICS` (dynamics only, with 3 knobs or more); or 0 |
| `slot` | `PTMFX_SLOT_REVERB`, `PTMFX_SLOT_DELAY` or `PTMFX_SLOT_DYNAMICS` |
| `num_params` | 0 to 2 own knobs; 3 to 5 with `PTMFX_FLAG_OWN_DYNAMICS` |
| `name` | 1 to 31 characters, then optionally a short name (section 4); shown in the slot's list, under its column on the Master page (cut to the column's 94 px) and in the page's title |
| `author` | up to 15 characters |
| `labels` | one for each of CE's knobs on the slot's page, up to 11 characters; empty keeps CE's |
| `state_size` | 1 byte up to 1 KB (reverb) or 512 bytes (delay, dynamics) |
| `params` | the own knobs, `PTMFX_KNOB(label, min, max, default, step, unit, display)` |

The code and its constants may be up to 8 KB.

### 6.2 Flags (`PTMFX_FLAG_*`)

| Flag | Value | Meaning |
| :--- | :--- | :--- |
| `PTMFX_FLAG_FLOAT` | `0x0001` | Float blocks (±1.0) instead of CE's 16-bit ones. The host converts in and out and guards the output (section 9.4). |
| `PTMFX_FLAG_DUCK` | `0x0002` | A dynamics plugin with `FLOAT` that can duck chosen tracks: it fills `b->gain` when that is set (section 3.4). |
| `PTMFX_FLAG_OWN_DYNAMICS` | `0x0004` | A dynamics plugin whose own knobs 0 to 2 take the Limiter page's Attack, Release and Threshold columns (section 3.6). |
| `PTMFX_FLAG_BUS` | `0x0008` | A dynamics plugin with `FLOAT` that can work on a bus of chosen tracks, picked in the Tracks list (section 3.5). |

Every other bit is reserved: the builder and the firmware refuse a plugin that sets one.

### 6.3 Labels

`labels[i]` is the slot page's column `i`, in the page's order:

| Slot | Columns |
| :--- | :--- |
| Reverb | Size, Damping, Predelay, Diffusion |
| Delay | PingPong, Sync, Rate, Time, Feedback, Filter |
| Dynamics | Attack, Release, Threshold |

A label past the slot's columns must be empty. A label only renames: the knob's value and its text on the page stay CE's.

### 6.4 CE's knobs (`b->knobs`)

| Struct | Field | What it is |
| :--- | :--- | :--- |
| `PtmfxReverbKnobs` | `amount` | how much of the return is wet (section 3.3) |
| | `input_gain` | CE's gain into the reverb |
| | `size` | Size, 0 to 1 |
| | `diffusion` | Diffusion, 0 to 0.85 |
| | `lp` | 1 - Damping, 0 to 1 |
| | `predelay` | Predelay in samples, 0 to 5,000 |
| `PtmfxDelayKnobs` | `time` | the delay in samples (Time, or Sync and Rate) |
| | `filter_pole` | Filter: -pole x 1023 |
| | `feedback` | Feedback, 0 to 252 |
| | `pingpong` | 0 or 1 |
| `PtmfxDynamicsKnobs` | `attack`, `release` | Attack and Release in ms |
| | `threshold` | Threshold, 0 to 1 of full scale, after CE's own curve |
| | `key_on` | 1 when the Sidechain list has a key |

### 6.5 Own knobs (`PtmfxParam`)

* a label of 1 to 10 characters;
* a min, a max and a step over 0. Max - min must be a whole number of steps, at most 100,000 of them (the builder also wants max over min);
* a default, on a step;
* a unit of up to 3 characters, shown after the value;
* a display:

| Display | Value | Shown as |
| :--- | :--- | :--- |
| `PTMFX_PARAM_FLOAT` | `'f'` | the value with one decimal |
| `PTMFX_PARAM_INT` | `'d'` | the value as a whole number |
| `PTMFX_PARAM_LIST` | `'l'` | whole steps from min to max, each shown by `format()` |

The host keeps every knob on its steps: its value is always `min + i * step` for a whole `i`, rounded once to single precision (`fmaf(i, step, min)`). Out-of-range values are held at the ends. A knob is the same 32 bytes as a Synth FX knob (`PtsfxParam`), and the host checks and steps both with the same code (`core/include/pluginkit/PluginKit.h`).

---

## 7. Host API Reference (`PtmfxHost`)

`init` gets a pointer to the host's table; keep it in the state if `process` needs it. The functions may be called anywhere, `process` included, except `print`.

| Member | Type | What it is |
| :--- | :--- | :--- |
| `version` | `uint32_t` | 1 |
| `sample_rate` | `float` | 44,100 |
| `block` | `uint32_t` | 128 |
| `sinf`, `cosf`, `tanf`, `tanhf`, `expf`, `logf`, `sqrtf`, `fabsf` | `float (*)(float)` | single-precision math |
| `powf`, `fminf`, `fmaxf` | `float (*)(float, float)` | single-precision math |
| `random` | `uint32_t (*)(void)` | 32 fast random bits |
| `print` | `int (*)(char *out, uint32_t size, const char *fmt, float value)` | `snprintf` with one float, such as `"%.1f:1"`; for `format()` only (the main loop) |
| `tempo` | `float (*)(void)` | the project's tempo in BPM |

The memory (`PtmfxMemory`, given to `init`):

| Slot | `area[0]` | `area[1]` | `area[2]` |
| :--- | :--- | :--- | :--- |
| Reverb | 32 KB: fast RAM on the Tracker+ and Mini, SDRAM on the Tracker | 32 KB, SDRAM | none |
| Delay | 512 KB, SDRAM | 512 KB, SDRAM | 512 KB, SDRAM |
| Dynamics | 64 KB, SDRAM | none | none |

`size[i]` gives each area's bytes; an unused area is null with size 0. Each area is aligned to 4 bytes. The host clears every area after `init` and before every `reset`, so don't write to it in `init`. The reverb's and delay's areas are CE's own buffers for those effects, which Stock uses when it plays.

The host's functions are calls into the firmware: use them once per block or per few samples, not per sample, where that is enough. There is no file, screen, memory or MIDI access. A plugin that needs a table brings it as constant data in its code.

---

## 8. The `.ptmfx` Binary Specification

A `.ptmfx` file is the 336-byte header, then the code. Everything is little-endian.

### 8.1 Header (`PtmfxHeader`, 336 bytes)

| Offset | Size | Field | Set by | Meaning |
| ---: | ---: | :--- | :--- | :--- |
| 0 | 4 | `magic` | builder | `0x464D5450` (`"PTMF"`) |
| 4 | 2 | `format_version` | builder | 2 |
| 6 | 2 | `flags` | plugin | `PTMFX_FLAG_*` |
| 8 | 1 | `slot` | plugin | 1 reverb, 2 delay, 3 dynamics |
| 9 | 1 | `num_params` | plugin | 0 to 5 |
| 10 | 2 | `reserved` | plugin | 0 |
| 12 | 32 | `name` | plugin | ended by a 0; then, if any, the short name for the Master page's column, ended by a 0 |
| 44 | 16 | `author` | plugin | ended by a 0 |
| 60 | 72 | `labels` | plugin | 6 labels of 12 bytes, each ended by a 0 |
| 132 | 4 | `state_size` | plugin | bytes of state |
| 136 | 4 | `code_offset` | builder | where the code starts in the file: 336 |
| 140 | 4 | `code_size` | builder | up to 8 KB |
| 144 | 4 | `init_offset` | builder | from the code's start, Thumb bit clear |
| 148 | 4 | `set_param_offset` | builder | |
| 152 | 4 | `process_offset` | builder | |
| 156 | 4 | `reset_offset` | builder | |
| 160 | 4 | `format_offset` | builder | `0xFFFFFFFF` (`PTMFX_NO_ENTRY`) if there is none |
| 164 | 12 | `reserved2` | plugin | 0 |
| 176 | 160 | `params` | plugin | 5 `PtmfxParam` of 32 bytes |

### 8.2 Knob (`PtmfxParam`, 32 bytes)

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

At listing and again when it reads a file (`checkHeader` in `MasterFxPlugins.cpp`): the magic and format version 2; no unknown flags, `DUCK` and `BUS` only with `FLOAT` on a dynamics plugin and not together, `OWN_DYNAMICS` only on a dynamics plugin with 3 knobs or more, and more than 2 knobs only with `OWN_DYNAMICS`; a slot from 1 to 3; a name that isn't empty and a name and an author that end within their fields; at most 5 knobs and the reserved fields 0; a state size from 1 byte to the slot's most and a code size from 1 byte to 8 KB; the code right after the header and ending at the file's end; every entry inside the code on an even offset; every label ended within its 12 bytes, and none past the slot's columns; and every knob's label, unit, display, range, steps and default. A file that fails isn't offered in any list. A file in the wrong slot's list is refused when read, as is one that changed since it was listed.

---

## 9. Firmware Architecture: Memory, Loading, Guards & Storage

### 9.1 Where it runs

| Part | Where | File |
| :--- | :--- | :--- |
| the reverb slot | audio interrupt, `AudioEffectPolyverb::update` | `core/libs/Audio/effect_polyverb.cpp`, `MasterFxDsp.cpp` |
| the delay slot | audio interrupt, `AudioEffectShortDelay::update` | `core/libs/Audio/effect_shortDelay.cpp`, `MasterFxDsp.cpp` |
| the dynamics slot | audio interrupt, `AudioEffectLimiter::update` (the left object runs the plugin once on both sides) | `core/libs/Audio/effect_limiter.cpp`, `MasterFxDsp.cpp` |
| ducked tracks | audio interrupt, `AudioAmplifier::update` on the tracks' and synth parts' panning amplifiers | `core/libs/Audio/amplifier.cpp`, `MasterFxDsp.cpp` |
| a bus of tracks | audio interrupt, `AudioMixer::update` of CE's tracks mixer (the left object runs the plugin once on both sides) | `core/libs/Audio/mixer.cpp`, `MasterFxDsp.cpp` |
| catalog, loader, guards | main loop; `process` and `cleared` in the interrupt | `MasterFxPlugins.cpp` |
| memory, host table, applying a project's choices | main loop, from `Tracker::update` | `MasterFxPlatform.cpp` |
| lists, page titles, own knobs, Ducks and Tracks lists | main loop | `MasterFx.cpp`, hooks in `core/interface/masterParams/` |
| the project's file | main loop, from CE's project open, save and Workspace steps | `MasterFxSettings.cpp` |

The interrupt only reads what the main loop publishes. A slot's `active` byte is set last when a plugin is installed and cleared first when it goes, and CE's object for the slot is stopped meanwhile; on this single core the main loop never runs while the interrupt does. For an own knob, the main loop stores the value and then sets the knob's dirty byte; the interrupt clears the byte, reads the value and calls `set_param`.

`MasterFxPlugins.cpp` reaches the card only through a small interface (`core/include/pluginkit/FileIo.h`, shared with Synth FX), and its knob and guard helpers through `core/include/pluginkit/PluginKit.h`, so it builds and runs on a computer too.

### 9.2 Memory

| What | Size | Where |
| :--- | ---: | :--- |
| Code areas | 8 KB a slot | ITCM on the Tracker+ and Mini; SDRAM on the Tracker. Executable, 32-byte aligned |
| State | reverb 1 KB, delay and dynamics 512 B | SDRAM, 8-byte aligned |
| The slot's memory | section 7's table | CE's reverb and delay buffers; the dynamics slot's own 64 KB in SDRAM |
| Float blocks | 2 KB, shared | SDRAM |
| Load buffer | 8,528 B (a header and 8 KB of code) | SDRAM |
| Catalog, slots' records, lists | 64 files | SDRAM |
| Ducking gain | two blocks of 128 floats | SDRAM |

Master FX uses no heap. Nothing moves while a slot plays: a slot has one plugin and fixed memory, so there is no pool to share or evict. On the Tracker+ and Mini, 90 KB of SDRAM is set aside for these tables and buffers, taken from `SAMPLE_MEMORY_SIZE` (`core/source/mtStructs.h`); the reverb and delay areas are CE's buffers and cost nothing more. On the Tracker, whose sample memory is fixed, they take about 118 KB of SDRAM's free space, the 24 KB of code areas included ([`docs/memory_map.md`](memory_map.md)). The runtime's own interrupt code is in CE's audio-interrupt code section (`AUDIO_CORE_RAM`).

### 9.3 Loading and the cache

The file is read from the card in the main loop into the load buffer while the slot plays on. Then, with the slot stopped, the code is copied into the slot's code area and the data cache cleaned and the instruction cache invalidated over it with CE's `PtfxLoader::syncInstructionCache`, the step CE's `.ptfx` loader takes. On the Tracker+ and Mini the code then runs from ITCM; on the Tracker it runs from SDRAM, as CE's `.ptfx` code does there.

The firmware leaves the card alone while it is missing or lent to a computer over USB storage.

### 9.4 Guards

A plugin is someone else's code in the audio interrupt, so the firmware watches it:

* **Time.** Each `process` call is timed with the cycle counter. Over an eighth of a block (362 µs: about 217,200 cycles at 600 MHz, 65,160 at 180 MHz) for 8 blocks in a row, the slot is bypassed and its page says so. A bypassed reverb or delay returns silence; a bypassed dynamics slot passes the master through (and ducks nothing). It stays bypassed, even if a knob makes the plugin faster, until it is installed again (section 5).
* **Output (float plugins).** NaN or infinity becomes 0, and the plugin is reset before its next block. Anything beyond ±4 is held at ±4 (±11 for a bus, section 3.5). Then the block goes back to 16 bits, held at full scale. A 16-bit plugin's output can't be either.
* **The ducking gain** is held within 0 to 4; NaN becomes 1, and the plugin is reset.
* **The meter's value** is held within 0 to 1; one that isn't a number reads as 1.
* **Start.** A marker file, `.starting` in the `MasterFX` folder, is on the card from when a plugin is installed until it has run 5 seconds. If the unit stops in that time, from a hang or a crash, the marker is still there at the next start. Then the plugins a project asks for aren't loaded until you pick a plugin yourself and it runs 5 seconds.
* A plugin that crashes or never returns can't be stopped: the start marker is for that.

On the Tracker+ and Mini, CE's synth time limit (2.1 ms of a block's 2.9 ms) counts only the synth parts' rendering, so the master slots are outside it. Their time still comes out of the same block.

### 9.5 Storage

Each slot's file name and five own knobs' values, and the dynamics slot's Ducks or Tracks list, are in `master_fx.bin` in the project's folder, next to CE's own files. CE's project steps carry it: opening a project copies it into the Workspace (or removes the Workspace's when the project has none), saving copies it back (or removes the project's when the Workspace has none), and the Workspace's copy is written when the choices have changed. A project without it opens with Stock in every slot. CE's knobs stay in CE's own fields.

`master_fx.bin`, version 1, 216 bytes, little-endian:

| Offset | Size | Field |
| ---: | ---: | :--- |
| 0 | 4 | `"PMFX"` |
| 4 | 1 | version (1) |
| 5 | 1 | slots (3) |
| 6 | 1 | own knobs per slot (5) |
| 7 | 1 | 0 |
| 8 | 204 | for each slot, reverb, delay then dynamics: the plugin's file name (48 bytes, ended by a 0 and zeros after it; empty for Stock), then its 5 own knobs (floats; NaN for the plugin's default) |
| 212 | 2 | the Ducks or Tracks list: bit `d` is destination `d`, 0 to 7 the sample tracks, 8 to 10 the synth parts; 0 is the master |
| 214 | 2 | 0 |

A file that is missing, damaged or of another version reads as Stock in every slot. A bad file name (not printable, a path, or not ending in `.ptmfx`) plays Stock in its slot, a knob that isn't finite reads as NaN, and set bits past the eleven destinations are dropped. The Tracker has no synth parts: it keeps bits 8 to 10 in the file, so a project from a Tracker+ or Mini has them back there, but doesn't use them.

### 9.6 How the pack is shipped

`make ptmfx` builds the ten pack plugins into `master-fx-sdk/build/System/MasterFX/` (`Freeverb.ptmfx`, `Plate.ptmfx`, `Spring.ptmfx`, `Shimmer.ptmfx`, `Gated.ptmfx`, `Reverse.ptmfx`, `Tape.ptmfx`, `BBD.ptmfx`, `Glue.ptmfx` and `Compressor.ptmfx`) and the two examples into `master-fx-sdk/build/examples/`, which aren't shipped. CE's CI runs it and copies the pack into the SD card download's `System/MasterFX/` (the `polyend-tracker-ce-sd-card` build in `.github/workflows/build.yml`), beside the `.ptfx`, `.psyn` and `.ptsfx` plugins. The firmware has no copy of the pack and never writes one: a card without the files plays Stock in every slot. Projects store the file names, so a new pack keeps them.

---

## 10. Real-Time Audio, CPU & Memory Guidelines

1. **Single precision.** Use `float`, `0.5f`, and the host's `sinf` and others. A `double`, or a literal like `0.5` without `f`, is done in software and is slow. The builder refuses double-precision helpers unless `--allow-double`.
2. **No globals that change.** All state is in the state and the slot's memory. Constant tables are fine.
3. **No heap, no files, no screen, nothing that waits.**
4. **`reset` starts over.** The memory has just been cleared; put back everything in the state that depends on it (positions, filters, followers). Laying lines out on the first block after a `reset`, as the pack does, is the easy way.
5. **Don't write the memory in `init`.** It is cleared after `init`, before `reset`.
6. **Read CE's knobs every block,** and work out coefficients only when they change, as the examples do.
7. **Smooth what would click** when a knob moves.
8. **Hoist work out of the sample loop.** The host's functions are calls.
9. **Keep floats 4-byte aligned** in the slot's memory: the Cortex-M4 faults on an unaligned float load or store. The areas themselves are aligned to 4 bytes.
10. **16-bit blocks are cheaper.** A float plugin's blocks are converted in and out and checked by the host every block, outside the plugin's time. The pack's reverbs and delays use 16-bit blocks, as CE's effects do.
11. **Mind the clipping.** Nothing limits the master after the dynamics slot: a makeup gain past full scale clips.
12. **Mind the Tracker.** It runs at 180 MHz, a third of the others' clock, with its code areas, state and the reverb's first area in SDRAM. The time guard's eighth of a block is about 65,160 cycles there.

### Cost

The three slots run beside the sample tracks and the synths, which can use most of the CPU. Aim for a small fraction of a block.

The pack and the examples, counted in an emulator for the Cortex-M4 builds: the most instructions in the plugin per 128-sample block over every setting tried, and that as a share of the time guard's eighth of a block and of a whole block (1,741,497 cycles at 600 MHz), and of the guard's eighth on the Tracker (65,160 cycles at 180 MHz), at one cycle per instruction.

| Plugin | Slot | Blocks | Instructions | Guard, 600 MHz | Block, 600 MHz | Guard, 180 MHz |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: |
| Freeverb | reverb | 16-bit | 44,643 | 20.6 % | 2.6 % | 68.5 % |
| Plate | reverb | 16-bit | 38,929 | 17.9 % | 2.2 % | 59.7 % |
| Spring | reverb | 16-bit | 35,009 | 16.1 % | 2.0 % | 53.7 % |
| Shimmer | reverb | 16-bit | 48,777 | 22.5 % | 2.8 % | 74.9 % |
| "Gated" | reverb | 16-bit | 37,226 | 17.1 % | 2.1 % | 57.1 % |
| Reverse | reverb | 16-bit | 37,226 | 17.1 % | 2.1 % | 57.1 % |
| Tape | delay | 16-bit | 26,804 | 12.3 % | 1.5 % | 41.1 % |
| BBD | delay | 16-bit | 35,318 | 16.3 % | 2.0 % | 54.2 % |
| Glue | dynamics | float | 6,144 | 2.8 % | 0.4 % | 9.4 % |
| Compressor | dynamics | float | 8,447 | 3.9 % | 0.5 % | 13.0 % |
| Room (example) | reverb | float | 26,287 | 12.1 % | 1.5 % | 40.3 % |
| Ducker (example) | dynamics | float | 7,081 | 3.3 % | 0.4 % | 10.9 % |

These are instruction counts, not cycles: on the unit the caches and SDRAM add to them, and the host's own work around a plugin (float conversions, the output check, a bus's sums) isn't in them. On the Tracker the heavy reverbs take most of the guard's allowance before SDRAM's fetch costs, so Shimmer, Freeverb and Plate may be bypassed there.

Readings on a Tracker+ (CPU use of one block, the mean, on builds that log it; no slot was bypassed):

* One project: stock CE 8.8 %; this firmware with every slot on Stock 9.5 %; Plate, Tape and Glue 11.6 %; Shimmer, BBD and Compressor 13.0 %.
* A project of drums and a synth: Compressor ducking Synth 1, 13.9 %, where stock CE's limiter keyed the same way reads 12.3 %; Shimmer, BBD and Compressor ducking all eleven destinations, with the drums sending to the reverb and the delay, 18.3 %, where stock CE reads 12.4 %.
* The worst single block seen: 41.0 %, on the first play of that last project.

The Tracker and the Mini haven't been measured on the unit.

---

## 11. Reference Implementations

* **`examples/room.c`:** a small reverb, four combs and two all-passes a side. Float blocks; the combs and all-passes in the reverb slot's first area, the predelay in its SDRAM area, both laid out in `init` and started over in `reset`; CE's Size, Damping, Predelay and Diffusion; Width as an own knob. If an area is too small it passes the send through.
* **`examples/ducker.c`:** a sidechain ducker for the dynamics slot. It follows the key (or the master) with CE's Attack and Release, renames Threshold to Trigger, has a list knob shown by `format()`, returns the meter's value, and fills the gain to duck chosen tracks.
* **`pack/`:** the pack. `pack.cpp` includes one `*_dsp.h` header inside a struct, so the effect's variables are the plugin's state and its tables are constants, and builds one plugin per `-DFX_*` define. Each effect lays its lines out in the slot's cleared buffers on its first block after a `reset`. The reverbs and delays use 16-bit blocks and no own knobs; they rename CE's knobs where they use them for something else.
  * **Freeverb** (reverb): Jezar's public-domain Freeverb, eight combs and four all-passes a side, its lines as 16-bit samples in CE's two reverb buffers. It shows CE's four knobs read every block and the return mixed as CE mixes it.
  * **Plate** (reverb): Dattorro's plate (1997), its delays 1.2 times the paper's to fit CE's buffers, Size renamed Decay. It shows lines sharing one ring per buffer, so every access is a constant offset and a mask.
  * **Spring** (reverb): a two-spring tank after Välimäki, Parker and Abel (2010), chains of all-passes in delay loops, run at a quarter of the sample rate. It shows saving time by running part of an effect at a lower rate inside the block; Size and Diffusion are renamed Decay and Drip.
  * **Shimmer** (reverb): the plate with an octave-up pitch shifter in its feedback. It shows a CE knob given a new job: Diffusion is the shimmer amount, renamed Shimmer, with Size as Decay and Damping as Tone. The pack's heaviest plugin.
  * **"Gated"** (reverb): a dense burst of reflections that stops after the set length, 20 taps a side summed in integers. It shows fixed-point arithmetic on 16-bit blocks; Size, Damping and Diffusion are renamed Length, Tone and Release.
  * **Reverse** (reverb): the same burst swelling up over its length and then cutting off. It shows two plugins from one effect: the same code as "Gated", with one argument changed.
  * **Tape** (delay): a tape echo with wow, flutter and drift, whose playback point glides when the time changes, in CE's delay buffers. It shows the delay slot's mono send in and stereo return out, and CE's Time, Feedback, Filter and PingPong from `PtmfxDelayKnobs`.
  * **BBD** (delay): a bucket-brigade delay whose filters darken as the time gets longer. It shows a second model on the same inputs, sharing the tape's helpers.
  * **Glue** (dynamics): `glue.cpp`, a bus compressor with float blocks, its own Attack, Release and Threshold (`PTMFX_FLAG_OWN_DYNAMICS`; Attack and Release as list knobs of steps), Ratio and Makeup, a soft knee and a linked stereo detector, on the master or a bus of chosen tracks (`PTMFX_FLAG_BUS`).
  * **Compressor** (dynamics): `compressor.cpp`, a compressor on CE's Attack, Release and Threshold with Ratio and Makeup as own knobs, keyed by the Sidechain list, which can duck chosen tracks (`PTMFX_FLAG_DUCK`). It has the short name `Comp` for the Master page's column.

---

## 12. How Master FX Relates to CE's Plugin Systems

CE has two plugin formats of its own: `.psyn` synth engines ([`docs/custom_synth_sdk.md`](custom_synth_sdk.md)) and `.ptfx` sample-editor effects ([`docs/modular_effects_system.md`](modular_effects_system.md)), and Synth FX adds `.ptsfx` effects on the synth parts ([`docs/synth_fx_sdk.md`](synth_fx_sdk.md)). Master FX follows them where the job is the same and differs where it isn't.

| | `.psyn` | `.ptfx` | `.ptsfx` (Synth FX) | `.ptmfx` (Master FX) |
| :--- | :--- | :--- | :--- | :--- |
| What it is | a synth engine | an offline sample-editor effect | a real-time effect on a synth part | a real-time master reverb, delay or dynamics effect |
| Units | Tracker+, Mini | Tracker, Tracker+, Mini | Tracker+, Mini | Tracker, Tracker+, Mini |
| Card folder | `/System/Synths/` | `/System/Effects/` | `/System/SynthFX/` | `/System/MasterFX/` |
| Header | 128 bytes, magic and API version | 472 bytes, magic and version | 476 bytes, magic and version | 336 bytes, magic and version |
| Host table | `PsynHostApi` | `PtfxHostApi` | `PtsfxHost` (versioned) | `PtmfxHost` (versioned) |
| Code | relocated ELF, `.data`/`.bss` and constructors allowed | position-independent | position-independent, no `.data`/`.bss` | position-independent, no `.data`/`.bss`, up to 8 KB |
| Instances | one engine, voices as objects | one run on a buffer | one code copy, state per instance (up to 6) | one plugin a slot, three slots |
| Memory | 1,920 KB arena in CE's 6 MB pool, LRU eviction | the sample editor's shared scratch | 96 KB code and 192 KB state pools, no eviction | a fixed code area, state and CE's own buffers per slot |
| Cache | data clean and instruction invalidate | `syncInstructionCache` | `syncInstructionCache` | `syncInstructionCache` |
| Runs in | audio interrupt | main loop | audio interrupt | audio interrupt, inside CE's effect objects |
| Loads | boot preload up to 1 MB, then on selection | when applied | on selection, after the encoder rests | on selection, after the encoder rests, or when a project opens |
| Guards | CE's 2.1 ms synth limit | none needed (main loop) | time, output and start marker, inside CE's limit | time, output and start marker |
| File I/O for the plugin | `read_file`, `load_wav_file` (outside the audio thread) | file parameters | none | none |
| Builder | `psyn_builder.py` from an ELF | `ptfx_builder.py` (Cortex-M4) | `ptsfx_builder.py` (from `ptfx_builder.py`) | `ptmfx_builder.py` (from `ptsfx_builder.py`, Cortex-M4) |
| Shipped | CE's SD card download | CE's SD card download | CE's SD card download | CE's SD card download |

Why the differences:

* **Fixed memory per slot.** A master effect runs every block, on the master, in the slot CE's own effect used. So the plugin gets what CE's effect had: CE's buffers, and a code area of its own in fast RAM where the unit has it. The code area is fixed, so a plugin has 8 KB of code and constants.
* **One plugin a slot.** There is one master: no instances, no pools, nothing to evict.
* **CE's knobs, not the plugin's.** The slots keep CE's pages and project fields, so a project opens on a build without Master FX with its sound as close as CE's own effects make it, and a plugin adds at most two knobs of its own where the page has room (five on the Limiter page with `PTMFX_FLAG_OWN_DYNAMICS`).
* **One build for all three units.** The master slots exist on every unit, so the builder targets the Cortex-M4, as CE's `.ptfx` builder does, rather than the Cortex-M7 that `.psyn` and `.ptsfx` target.
* **No file access.** Everything a plugin does happens in the audio interrupt or the screen's text, where the card can't be used.

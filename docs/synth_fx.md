# Synth FX - User Guide

Two effect slots, **FX1** then **FX2**, on each of the three synth parts, for every synth engine. Each slot runs one plugin, a `.ptsfx` file in `/System/SynthFX/` on the card (or `/.system/SynthFX/`, when the card uses CE's hidden system folder). Synth FX is on the **Polyend Tracker+** and the **Polyend Tracker Mini** (`IMX`), the devices with synth parts.

* The slots belong to the part, not the patch. Loading another patch keeps them, and they are saved with the project.
* A slot runs on the part's sound after the engine, before the part's sends and fader, so the sends get the effect too. An engine that renders its own sends (its `.psyn` header says so) gets the effect on its main output only.
* The six plugins of the pack are in CE's SD card download (`PolyendTracker_CE_SD_Card.zip`), in `System/SynthFX/`: [what each one does](#4-the-plugins-of-the-pack). Anyone can build more: [`docs/synth_fx_sdk.md`](synth_fx_sdk.md).
* What it costs, measured on a Tracker+ playing eight held DIRT voices (4, 2 and 2 on the three parts), 30 seconds each: the audio interrupt took 32.5 % of each block on average on stock CE and 33.4 % with every slot empty. With Distortion in FX1 and Overdrive in FX2 on all three parts, the heaviest pair of the pack, it took 51.6 % on average and 74.2 % in its slowest block. No block ran over its time, and CE's synth guard cut no part.

---

## Table of Contents

1. [Installing the Plugins](#1-installing-the-plugins)
2. [Opening the Slots](#2-opening-the-slots)
3. [Picking a Plugin & Setting Its Knobs](#3-picking-a-plugin--setting-its-knobs)
4. [The Plugins of the Pack](#4-the-plugins-of-the-pack)
5. [What a Slot's Row Can Say](#5-what-a-slots-row-can-say)

---

## 1. Installing the Plugins

1. Copy the `.ptsfx` files to `/System/SynthFX/` on the card. The firmware makes the folder if it isn't there. CE's SD card download has the six plugins of the pack in that folder already.
2. The list in a slot is read again each time you open the slots, so a file copied over USB storage shows up without a restart.

A project stores each slot's **file name** and its knobs' values. Keep a plugin's file name once a project uses it: a project whose file is gone opens with that slot showing **Missing** and the name, and the slot loads again once the file is back.

---

## 2. Opening the Slots

1. Open a synth part's patch editor: on **Synth Parameters 1/2**, press **Edit Patch**, the last button.
2. Press **Synth FX**, the fourth button from the left.

![The patch editor on CHIP's Osc section, with the Synth FX button marked](img/synthfx-button.svg)

*The patch editor, here on CHIP's Osc section. Marked: the Synth FX button.*

The pictures in this guide are drawn from the firmware's code, at the screen's 800 × 480. The dashed blue outline marks what Synth FX adds. The section icons are drawn as dots, and the font is close to the unit's, not the same.

The parameter list now shows the part's slots: **FX1**, the knobs of FX1's plugin, **FX2**, the knobs of FX2's plugin. Under the list it says **Synth FX**. Press **Synth FX** again, or pick a section with the pads, to go back to the patch's own parameters.

On the row of an engine's sample slot, the fourth button is CE's **Load WAV**, as before; its label says which.

---

## 3. Picking a Plugin & Setting Its Knobs

### Picking a plugin

1. Select **FX1** or **FX2** with Up or Down. Column 8 lists the plugins: **None**, then each plugin in `/System/SynthFX/`, in the order of their file names.
2. Turn the jog wheel to pick one. The slot starts it once the wheel has been still for 0.4 seconds, so turning past a plugin doesn't start it. Until then the old plugin plays on.
3. Press **Delete** on the slot's row to set it to **None** at once.

![Synth FX's rows for a part with no plugins: FX1 None, FX2 None, FX1 selected, column 8 lists None, Bit Crusher, Chorus, Distortion, Flanger, Overdrive, Phaser](img/synthfx-picker.svg)

*A part with no plugins, FX1 selected: column 8 lists None and the six plugins of the pack. Marked: the slots' rows, the plugin list, the Synth FX button and the list's name.*

A slot doesn't offer the plugin the other slot has. Here FX1 has Overdrive, so FX2's list leaves it out:

![Synth FX's rows with FX1 Overdrive and FX2 Chorus; FX2 selected, its list without Overdrive](img/synthfx-fx2.svg)

*FX2 selected: its list has None, Bit Crusher, Chorus, Distortion, Flanger and Phaser, without FX1's Overdrive. Marked: as above.*

A new plugin fades in over its first block and the old one fades out, so a slot can change while the part plays.

### Setting a plugin's knobs

Below each slot's row are its plugin's knobs, with the names and values the plugin gives them.

1. Select a knob with Up or Down. Column 8 shows its bar, or its choices for a knob with up to 16 named steps.
2. Turn the jog wheel to change it. A knob with more than 200 steps moves several steps per tick, so a turn still crosses its range.
3. Press **Delete** to set it back to the plugin's default.

![Synth FX's rows: FX1 Overdrive with Gain +24 dB, Tone 50 %, Level +0.0 dB; FX2 Chorus with Rate 0.50 Hz, Depth 50 %, Mix 50 %; Gain selected with its bar](img/synthfx-knobs.svg)

*FX1 Overdrive and FX2 Chorus at their default knobs, with Overdrive's Gain selected. Marked: the slots' rows and knobs, Gain's bar, the Synth FX button and the list's name.*

---

## 4. The Plugins of the Pack

Six plugins, in the order the list shows them. Each one works in either slot. Every knob goes back to its default with **Delete**.

**Cost** is how much of the unit's time the plugin takes on one part: the most it used, over all its settings, as a share of one audio block (128 samples, 2.9 ms). It is a count of instructions in an emulator, not a reading from the unit, where memory adds to it. Six slots can run at once, two on each of three parts, beside the synths' own voices.

### Bit Crusher

Lo-fi grit: it rounds the sound to fewer bits and holds it at a lower sample rate. It doesn't smooth the result, so a low rate adds harsh, metallic tones.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Bits | Fewer bits are crunchier and noisier; 16 is almost clean. | 4.0 bit to 16.0 bit | 10.0 bit |
| Rate | How often it takes a new sample: lower is grainier and more metallic; 44.1 kHz leaves the rate alone. | 1.0 kHz to 44.1 kHz | 6.6 kHz |
| Level | The output level. | −30.0 dB to +6.0 dB, in 0.5 dB steps | +0.0 dB |

Cost: up to 0.5 % of a block. On a stereo part it runs once for each side, which is the most.

### Chorus

Thickens and widens the sound with two slowly moving copies of it, after the Roland Juno's chorus. It makes a mono part stereo.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Rate | How fast the pitch wobbles. | 0.05 Hz to 5.00 Hz | 0.50 Hz |
| Depth | How far the pitch wobbles. | 0 % to 100 % | 50 % |
| Mix | How much of the effect: 0 % is only the dry sound, 100 % only the effect. | 0 % to 100 % | 50 % |

Cost: up to 0.5 % of a block.

### Distortion

A hard distortion, after the Boss DS-1 pedal: it clips the sound flat.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Gain | How hard it drives. | +10 dB to +50 dB | +30 dB |
| Tone | Higher is brighter: from bass-heavy at 0 % to thin and bright at 100 %. | 0 % to 100 % | 50 % |
| Level | The output level. At 0 dB and the default Gain a note is about as loud as with the plugin off. | −30.0 dB to +6.0 dB, in 0.5 dB steps | +0.0 dB |

Cost: up to 4.5 % of a block, the most of the six. On a stereo part it runs once for each side, which is the most.

### Flanger

A sweeping, ringing sound, swept the opposite way on each side. It makes a mono part stereo.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Rate | How fast it sweeps. | 0.05 Hz to 5.00 Hz | 0.50 Hz |
| Depth | How far it sweeps. | 0 % to 100 % | 50 % |
| Feedback | How strongly it rings: more is sharper and more metallic. Below 0 the feedback is turned upside down, which rings at other pitches. | −95 % to +95 % | +50 % |
| Mix | How much of the effect: 0 % is only the dry sound, 100 % only the effect. | 0 % to 100 % | 50 % |

Cost: up to 0.6 % of a block.

### Overdrive

A drive after the Tube Screamer pedal. Part of the clean sound stays under the drive.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Gain | How hard it drives: more is fuller and fuzzier. | +6 dB to +41 dB | +24 dB |
| Tone | Higher is brighter: the treble is cut from 700 Hz at 0 % up to 6 kHz at 100 %. | 0 % to 100 % | 50 % |
| Level | The output level. At 0 dB and the default Gain a note is about as loud as with the plugin off. | −30.0 dB to +6.0 dB, in 0.5 dB steps | +0.0 dB |

Cost: up to 2.9 % of a block. On a stereo part it runs once for each side, which is the most.

### Phaser

A sweep through the sound's tone, swept the opposite way on each side. It makes a mono part stereo.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Rate | How fast it sweeps. | 0.05 Hz to 5.00 Hz | 0.50 Hz |
| Depth | How wide the sweep is: from 200 Hz up to 3.2 kHz at 100 %. | 0 % to 100 % | 50 % |
| Feedback | How strongly it rings: more is sharper. Below 0 the feedback is turned upside down, which rings at other pitches. | −95 % to +95 % | +50 % |
| Mix | How much of the effect: 0 % is only the dry sound, 100 % only the effect. | 0 % to 100 % | 50 % |

Cost: up to 0.6 % of a block.

---

## 5. What a Slot's Row Can Say

The slot's row shows the plugin's name while it runs. Otherwise it shows:

* **None**: no plugin.
* **Loading**: the plugin is being started.
* **Slow:** and the name: the plugin took too long and was stopped, so the part plays without it. It stays stopped until you pick it again or open the project again.
* **Missing**, **Bad file**, **Too big**, **No room**, **Safe mode**, **Read error** or **Not loaded**, and the name: the plugin couldn't start. Opening the slots again tries it again, for example after copying the file to the card.

**Safe mode** means the unit stopped (a hang or a crash) while a newly started plugin had been running for under 5 seconds. Until you pick a plugin yourself and it runs for 5 seconds, the plugins a project asks for aren't started.

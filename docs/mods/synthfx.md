# Synth FX

Two effect slots, **FX1** then **FX2**, on each synth part, for every engine: CE's eight, and the
[Synths](synths.md) mod's WAVE, PHASE and DCO6. Each slot runs one plugin, a `.ptsfx` file from the card's
`/SynthFX/` folder.

- Turn it on in **Project Settings → Mods → Synth FX** (for new projects: **Config → Mods**).
- The firmware writes its default pack to `/SynthFX/` when a file is missing: Overdrive, Distortion,
  Bit Crusher, Chorus, Flanger and Phaser ([what each one does](#the-default-plugins)). When a new
  release fixes one of them, it replaces the old file if you haven't changed it; a file you changed
  is left alone. Anyone can build more: [docs/synthfx_plugins.md](../synthfx_plugins.md).
- Since December 2026 Overdrive plays 6 dB louder and Distortion 8.5 dB louder at the same settings,
  to suit the synths, which all play at about the same level now. For the old level in an older
  project, turn their Level down by that much: −6.0 dB and −8.5 dB.
- The slots belong to the part, not the patch. Loading another patch keeps them, and they are saved
  with the project.
- A slot runs on the part after the engine. On PERC the effects reach the main output, not its sends.
- The Distortion and Phaser cost the most CPU: 8 DIRT voices with both on every part reach about 95 %.

The pictures are drawn from the firmware's code, at the screen's 800 × 480. The dashed blue outline
marks what the mod adds. The section icons are drawn as dots, and the font is close to the unit's,
not the same.

## Open the slots

1. Open a synth part's patch editor: on **Synth Parameters 1/2**, press **Edit Patch**.
2. Press **Synth FX**, the fourth button from the left.

![The patch editor on WAVE's Osc section, with the Synth FX button marked](img/synthfx-button.svg)

*The patch editor, here on WAVE's Osc section. Marked: the Synth FX button.*

The parameter list now shows the part's slots: **FX1**, the knobs of FX1's plugin, **FX2**, the knobs
of FX2's plugin. Under the list it says **Synth FX**. Press **Synth FX** again, or pick a section with
the pads, to go back to the patch's own parameters.

## Pick a plugin

1. Select **FX1** or **FX2** with Up or Down. Column 8 lists the plugins: **None**, then each plugin in
   `/SynthFX/`, the default pack first.
2. Turn the jog wheel to pick one. The slot starts it once the wheel has been still a moment, so
   turning past a plugin doesn't start it.
3. Press **Delete** on the slot's row to set it to **None** at once.

![Synth FX's rows for a part with no plugins: FX1 None, FX2 None, FX1 selected, column 8 lists None, Overdrive, Distortion, Bit Crusher, Chorus, Flanger, Phaser](img/synthfx-picker.svg)

*A part with no plugins, FX1 selected: column 8 lists None and the six plugins of the default pack.
Marked: the slots' rows, the plugin list, the Synth FX button and the list's name.*

A slot doesn't offer the plugin the other slot has. Here FX1 has Overdrive, so FX2's list leaves it
out:

![Synth FX's rows with FX1 Overdrive and FX2 Chorus; FX2 selected, its list without Overdrive](img/synthfx-fx2.svg)

*FX2 selected: its list has None, Distortion, Bit Crusher, Chorus, Flanger and Phaser, without FX1's
Overdrive. Marked: as above.*

## Set a plugin's knobs

Below each slot's row are its plugin's knobs, with the names and values the plugin gives them.

1. Select a knob with Up or Down. Column 8 shows its bar, or its choices for a knob with a few named
   steps.
2. Turn the jog wheel to change it.
3. Press **Delete** to set it back to the plugin's default.

![Synth FX's rows: FX1 Overdrive with Gain +24 dB, Tone 50 %, Level +0.0 dB; FX2 Chorus with Rate 0.50 Hz, Depth 50 %, Mix 50 %; Gain selected with its bar](img/synthfx-knobs.svg)

*FX1 Overdrive and FX2 Chorus at their default knobs, with Overdrive's Gain selected. Marked: the
slots' rows and knobs, Gain's bar, the Synth FX button and the list's name.*

## The default plugins

The six plugins the firmware writes to `/SynthFX/`, in the order the list shows them. Each one works
in either slot. Every knob goes back to its default with **Delete**.

**Cost** is how much of the unit's time the plugin takes on one part: the most it used, over all its
settings, as a share of one audio block (128 samples, 2.9 ms). The plugin checker counts it in the
emulator ([docs/synthfx_plugins.md](../synthfx_plugins.md#cost)). It is a count of instructions, not
a reading from the unit, where memory adds to it. Six slots can run at once, two on each of three
parts, beside the synths' own voices. On the unit, 8 DIRT voices with the Distortion and the Phaser
on every part reach about 95 %.

### Overdrive

A drive after the Tube Screamer pedal. Part of the clean sound stays under the drive.

| Knob | What it changes | Range | Default |
|---|---|---|---|
| Gain | How hard it drives: more is fuller and fuzzier. | +6 dB to +41 dB | +24 dB |
| Tone | Higher is brighter: the treble is cut from 700 Hz at 0 % up to 6 kHz at 100 %. | 0 % to 100 % | 50 % |
| Level | The output level. At 0 dB and the default Gain a note is about as loud as with the plugin off, on most synths. | −30.0 dB to +6.0 dB, in 0.5 dB steps | +0.0 dB |

Cost: up to 2.9 % of a block. On a stereo part it runs once for each side, which is the most.

### Distortion

A harder distortion, after the Boss DS-1 pedal: it clips the sound flat.

| Knob | What it changes | Range | Default |
|---|---|---|---|
| Gain | How hard it drives. | +10 dB to +50 dB | +30 dB |
| Tone | Higher is brighter: from bass-heavy at 0 % to thin and bright at 100 %. | 0 % to 100 % | 50 % |
| Level | The output level. At 0 dB and the default Gain a note is about 2 dB quieter than with the plugin off, on most synths, so that its loudest settings don't clip. | −30.0 dB to +6.0 dB, in 0.5 dB steps | +0.0 dB |

Cost: up to 4.5 % of a block, the most of the six. On a stereo part it runs once for each side,
which is the most.

### Bit Crusher

Lo-fi grit: it rounds the sound to fewer bits and holds it at a lower sample rate. It doesn't smooth
the result, so a low rate adds harsh, metallic tones.

| Knob | What it changes | Range | Default |
|---|---|---|---|
| Bits | Fewer bits are crunchier and noisier; 16 is almost clean. | 4.0 bit to 16.0 bit | 10.0 bit |
| Rate | How often it takes a new sample: lower is grainier and more metallic; 44.1 kHz leaves the rate alone. | 1.0 kHz to 44.1 kHz | 6.6 kHz |
| Level | The output level. | −30.0 dB to +6.0 dB, in 0.5 dB steps | +0.0 dB |

Cost: up to 0.5 % of a block. On a stereo part it runs once for each side, which is the most.

### Chorus

Thickens and widens the sound with two slowly moving copies of it, after the Roland Juno's
chorus. It makes a mono part stereo.

| Knob | What it changes | Range | Default |
|---|---|---|---|
| Rate | How fast the pitch wobbles. | 0.05 Hz to 5.00 Hz | 0.50 Hz |
| Depth | How far the pitch wobbles. | 0 % to 100 % | 50 % |
| Mix | How much of the effect: 0 % is only the dry sound, 100 % only the effect. | 0 % to 100 % | 50 % |

Cost: up to 0.6 % of a block.

### Flanger

A sweeping, ringing sound, swept the opposite way on each side. It makes a mono part stereo.

| Knob | What it changes | Range | Default |
|---|---|---|---|
| Rate | How fast it sweeps. | 0.05 Hz to 5.00 Hz | 0.50 Hz |
| Depth | How far it sweeps. | 0 % to 100 % | 50 % |
| Feedback | How strongly it rings: more is sharper and more metallic. Below 0 the feedback is turned upside down, which rings at other pitches. | −95 % to +95 % | +50 % |
| Mix | How much of the effect: 0 % is only the dry sound, 100 % only the effect. | 0 % to 100 % | 50 % |

Cost: up to 0.6 % of a block.

### Phaser

A sweep through the sound's tone, swept the opposite way on each side. It makes a mono part stereo.

| Knob | What it changes | Range | Default |
|---|---|---|---|
| Rate | How fast it sweeps. | 0.05 Hz to 5.00 Hz | 0.50 Hz |
| Depth | How wide the sweep is: from 200 Hz up to 3.2 kHz at 100 %. | 0 % to 100 % | 50 % |
| Feedback | How strongly it rings: more is sharper. Below 0 the feedback is turned upside down, which rings at other pitches. | −95 % to +95 % | +50 % |
| Mix | How much of the effect: 0 % is only the dry sound, 100 % only the effect. | 0 % to 100 % | 50 % |

Cost: up to 0.6 % of a block.

## What a slot's row can say

The slot's row shows the plugin's name while it runs. Otherwise it shows:

- **None**: no plugin.
- **Loading**: the plugin is being started.
- **Slow:** and the name: the plugin took too long and was stopped, so the part plays without it.
- **Missing**, **Bad file**, **Too big**, **No room**, **Safe mode**, **Read error** or **Not loaded**,
  and the name: the plugin couldn't start. Opening the slots again tries it again, for example after
  copying the file to the card.

## Old WAVE and PHASE patches

WAVE and PHASE used to have their own effects. An old patch has them moved into the slots. WAVE's old
Placement Pre is gone: a project saved with it opens with those effects in the slots, after the
engine.

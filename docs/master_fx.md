# Master FX - User Guide

Three slots on the Master page, **Reverb**, **Delay** and **Limiter**. Each plays CE's own effect (**Stock**) or a plugin, a `.ptmfx` file in `/System/MasterFX/` on the card (or `/.system/MasterFX/`, when the card uses CE's hidden system folder). Every send goes through them as it does through CE's effects, the synth parts' sends included. Master FX is on the **Polyend Tracker**, the **Polyend Tracker+** and the **Polyend Tracker Mini**.

* With **Stock** in a slot, CE's effect runs as it always has, with its own knobs. A new project has Stock in all three.
* The ten plugins of the pack are in CE's SD card download (`PolyendTracker_CE_SD_Card.zip`), in `System/MasterFX/`: six reverbs (Freeverb, Plate, Spring, Shimmer, "Gated" and Reverse), two delays (Tape and BBD) and two compressors for the Limiter slot (Glue and Compressor). [What each one does](#6-the-plugins-of-the-pack). Anyone can build more: [`docs/master_fx_sdk.md`](master_fx_sdk.md).
* CE's knobs stay CE's. A plugin can give them its own names on the slot's page, and add up to two knobs of its own on the Reverb and Limiter pages. A Limiter plugin can also have its own Attack, Release and Threshold in place of CE's (Glue does).
* A Limiter plugin can work on chosen tracks instead of the whole master: Compressor ducks chosen tracks from a key, and Glue compresses a group of tracks together.
* The choices are saved with the project, in `master_fx.bin`: each slot's file and its own knobs, and the Ducks or Tracks list. A project without the file opens with Stock in every slot.
* What it costs, measured on a Tracker+, 30 seconds each: the audio interrupt took 8.8 % of each block on average on stock CE and 9.5 % on this firmware with Stock in every slot. With Plate, Tape and Glue it took 11.6 %; with Shimmer, BBD and Compressor, the heaviest of each slot, 13.0 %. On a project with drums and a synth, Compressor ducking Synth 1 from the kick took 13.9 % (stock CE's limiter keyed by the kick: 12.3 %), and Shimmer, BBD and Compressor ducking all eleven tracks, with the drums sending to both effects, took 18.3 % on average and 41.0 % in its slowest block (stock CE's own effects on the same project: 12.4 %). No block ran over its time, and no plugin was bypassed.

---

## Table of Contents

1. [Installing the Plugins](#1-installing-the-plugins)
2. [Picking the Effects](#2-picking-the-effects)
3. [A Slot's Page & a Plugin's Own Knobs](#3-a-slots-page--a-plugins-own-knobs)
4. [Ducking Chosen Tracks](#4-ducking-chosen-tracks)
5. [Glue on Chosen Tracks](#5-glue-on-chosen-tracks)
6. [The Plugins of the Pack](#6-the-plugins-of-the-pack)
7. [Bypassed, Missing & Safe Mode](#7-bypassed-missing--safe-mode)
8. [On the Polyend Tracker](#8-on-the-polyend-tracker)

---

## 1. Installing the Plugins

1. Copy the `.ptmfx` files to `/System/MasterFX/` on the card. The firmware makes the folder if it isn't there. CE's SD card download has the ten plugins of the pack in that folder already.
2. The lists are read again each time you open the Master page or a project, so a file copied over USB storage shows up without a restart.

A project stores each slot's **file name** and its own knobs' values. Keep a plugin's file name once a project uses it: a project whose file is gone opens with that slot showing **Missing**, playing Stock meanwhile, and the plugin plays again once the file is back ([Missing](#missing)).

---

## 2. Picking the Effects

1. Open the Master page with **Master**.
2. Move to the **Reverb**, **Delay** or **Limiter** column with Left or Right. The red frame shows where you are.
3. Turn the jog wheel to pick. The slot starts the pick once the wheel has been still for 0.15 seconds, so turning past a plugin doesn't start it, and at once when you leave the page. It works while the song plays; the slot is silent for a moment while its memory is cleared.

Each list has **Stock**, then the slot's plugins on the card, in the order of their file names. Under each column is what plays. A name too long for the column is cut, or the plugin gives a short one there: Compressor shows as **Comp**. Press **Delete** in a list to go back to Stock.

![The Master page with Master FX: the Reverb list with Shimmer, the Delay list with BBD and the Limiter list with Glue, the Reverb column framed](img/masterfx-master.svg)

*Shimmer, BBD and Glue picked, the Reverb column selected. Marked: the three lists and the names under them.*

The pictures in this guide are drawn from the firmware's code, at the screen's 800 × 480. The dashed blue outline marks what Master FX adds or changes. The font is close to the unit's, not the same.

![The Master page with Compressor picked in the Limiter list, and Comp under the Limiter column](img/masterfx-comp.svg)

*Compressor picked in the Limiter list. Marked: the text under the Limiter column, its short name Comp. The Limiter page's title still says Compressor.*

---

## 3. A Slot's Page & a Plugin's Own Knobs

Press the button under **Reverb**, **Delay** or **Limiter** to open that slot's page. It is CE's page. The title says what plays, and the plugin's names for CE's knobs replace CE's where it has them: Shimmer calls Size, Damping and Diffusion **Decay**, **Tone** and **Shimmer**. On the Limiter page the title is the plugin's name alone, such as **Compressor**, and CE's **LimiterAtt**, **LimiterRls** and **LimiterThr** read **Attack**, **Release** and **Threshold**.

![The Reverb page with Shimmer: the title Reverb: Shimmer, and the columns Decay, Tone, Predelay, Shimmer and Line in](img/masterfx-reverb.svg)

*The Reverb page with Shimmer. Marked: the title and Shimmer's names for CE's knobs.*

CE's knobs belong to the project, so the Stock effect and every plugin in the slot share their settings. Press **Back** to go back to the Master page.

### A plugin's own knobs

A plugin's own knobs sit in the two columns before **Back**, on the Reverb and Limiter pages. Compressor has **Ratio** and **Makeup**:

1. Press the button under the knob.
2. Turn the jog wheel, or press Up or Down, to change it one step at a time.
3. Press **Delete** to set it back to the plugin's default.

![The Limiter page with Compressor: the title Compressor; Attack, Release and Threshold; the Sidechain list, then the Ducks list on Master; Ratio 4.0:1 and Makeup +0.0 dB; Gain Reduce over Back; Ratio framed](img/masterfx-knobs.svg)

*The Limiter page with Compressor, Ratio selected. Marked: the title, Attack, Release and Threshold (CE's knobs, named without Limiter), and Compressor's own knobs.*

The Delay page has no free column, so a delay plugin's own knobs keep their defaults. The pack's delays have none.

---

## 4. Ducking Chosen Tracks

A Limiter plugin that can duck (Compressor can) turns chosen tracks down by its gain, instead of the whole master. It follows the key you pick in CE's **Sidechain** list, for example the kick's track.

1. On the Limiter page, pick the key in the **Sidechain** list, the column after **Threshold**. Its button works as on CE's Limiter page: the first press selects the list, the next ones step it.
2. Press the button under **Ducks**, the next column, to select the **Ducks** list: what the key turns down. It lists **Master**, **Track 1** to **Track 8** and **Synth 1** to **Synth 3**.
3. Move the cursor with the jog wheel or Up and Down, and press the button under **Ducks** to mark or unmark the item under it. Marked items are red. The change plays at once.
4. Under the column is what is ducked: **Master**, the one track, or the number of tracks.
5. **Master**, or **Delete**, unmarks them all: the plugin works on the whole master again.

With a plugin that can duck, the **Gain Reduce** meter is above **Back**: the label there says **Gain Reduce** over **Back**, and the button still goes back.

![The Limiter page with Compressor: the Sidechain list on Track 1, then the Ducks list with Track 3 and Synth 1 in red and the cursor on Synth 1, 2 tracks under it; Ratio and Makeup; the Gain Reduce meter above Back](img/masterfx-ducks.svg)

*Track 1 (the kick) as the key, Track 3 and Synth 1 marked: the kick turns those two down and leaves the rest of the mix alone. Marked: the Sidechain and Ducks columns, and the Gain Reduce meter above Back.*

The Ducks list is there only while a plugin that can duck plays in the Limiter slot. A track's sends to the reverb and delay aren't ducked. Picking another Limiter plugin sets the list back to **Master**.

---

## 5. Glue on Chosen Tracks

Glue has its own page: its own **Attack**, **Release** and **Threshold** where CE's limiter knobs were, **Gain Reduce**, the **Tracks** list, then **Ratio** and **Makeup**. Change a knob as above: press the button under it, turn the jog wheel or press Up or Down, and **Delete** sets it back to Glue's default.

![Glue's page: the title Glue; Attack 10.0 ms, Release 200 ms, Threshold -12.0 dB, Gain Reduce, the Tracks list on Master, Ratio 4.0:1 and Makeup +0.0 dB, Attack framed](img/masterfx-glue.svg)

*Glue on the master, as a new pick has it. Marked: the title, Glue's own Attack, Release and Threshold, the Tracks list and its Ratio and Makeup.*

With **Master** in the Tracks list, Glue works on the whole mix, as CE's limiter does. Pick tracks, and it works only on those, all together, as one group: for example the drum tracks, glued into one kit. The rest of the mix isn't touched.

1. On Glue's page, move to the **Tracks** column with Left or Right.
2. Move the cursor with the jog wheel or Up and Down, and press the button under the column to mark or unmark the item under it. Marked items are red.
3. Under the column is what Glue works on: **Master**, the one track, or the number of tracks.
4. **Master**, or **Delete**, unmarks them all: Glue works on the whole master again.

![Glue's Tracks list: Master, Track 1 to 8, Synth 1 to 3; Track 1, 2 and 3 in red, the cursor on Track 3, 3 tracks under the column](img/masterfx-glue-tracks.svg)

*Track 1, 2 and 3 marked: Glue compresses those three together and leaves the rest alone. Marked: the Tracks list and its column.*

The Tracks list is always up on Glue's page: Glue has no key, so there's no **Sidechain** list. A track's sends to the reverb and delay aren't compressed. Picking another Limiter plugin sets the list back to **Master**.

On chosen tracks, Glue works where the tracks are mixed, before the mix's **Saturation** (on the **Master 1/3** page). So the project's Saturation shapes the compressed tracks the same way it shapes the rest of the mix.

---

## 6. The Plugins of the Pack

Ten plugins: six reverbs for the Reverb slot, two delays for the Delay slot, and Glue and Compressor for the Limiter slot.

The pack's reverbs and delays have no knobs of their own: they use CE's knobs on the slot's page, with CE's ranges, and some give them other names. **Line in** stays CE's. The defaults below are a new project's.

**Cost** is how much of the unit's time the plugin takes: the most it used, over every setting it was tried at, as a share of one audio block (128 samples, 2.9 ms) at the Tracker+'s 600 MHz. It is a count of instructions in an emulator, not a reading from the unit, where memory adds to it. A plugin that takes more than an eighth of a block is stopped ([Bypassed](#bypassed)).

### Freeverb (Reverb)

The classic Freeverb reverb, by Jezar at Dreampoint.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Size | How long it rings: a bigger room. | 0 to 100 | 50 |
| Damping | Higher is darker: it takes more treble out of the tail. | 0 to 100 | 50 |
| Predelay | A gap before the reverb starts: 0 to about 113 ms. | 0 to 100 | 50 |
| Diffusion | Higher smears the first echoes into a smoother wash; lower is grainier. | 0 to 100 | 80 |

Cost: up to 2.6 % of a block.

### Plate (Reverb)

A plate reverb, after the design Jon Dattorro published in 1997.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Decay (CE's Size) | How long it rings. | 0 to 100 | 50 |
| Damping | Higher is darker: it takes more treble out of the tail. | 0 to 100 | 50 |
| Predelay | A gap before the reverb starts: 0 to about 113 ms. | 0 to 100 | 50 |
| Diffusion | Higher makes the start of the reverb smoother and denser. | 0 to 100 | 80 |

Cost: up to 2.2 % of a block.

### Spring (Reverb)

A tank of two springs: a thin sound with the springs' drip and boing.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Decay (CE's Size) | How long it rings. | 0 to 100 | 50 |
| Damping | Higher is darker: each pass round the springs loses more treble. | 0 to 100 | 50 |
| Predelay | A gap before the reverb starts: 0 to about 113 ms. | 0 to 100 | 50 |
| Drip (CE's Diffusion) | More of the springs' falling, dripping chirp. | 0 to 100 | 80 |

Cost: up to 2.0 % of a block.

### Shimmer (Reverb)

A plate whose tail is shifted up an octave and fed back in, so each pass adds a layer an octave higher and the tail rises into a bright, organ-like wash.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Decay (CE's Size) | How long it rings. | 0 to 100 | 50 |
| Tone (CE's Damping) | Higher is darker: it takes more treble out of the tail. | 0 to 100 | 50 |
| Predelay | A gap before the reverb starts: 0 to about 113 ms. | 0 to 100 | 50 |
| Shimmer (CE's Diffusion) | How much of the octave-up layer: at 0 it is a plain plate. | 0 to 100 | 80 |

Cost: up to 2.8 % of a block, the most of the reverbs.

### "Gated" (Reverb)

A dense burst of echoes that lasts exactly the set length and then stops, after the non-linear programs of the AMS RMX16. Not a reverb behind a noise gate.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Length (CE's Size) | How long the burst lasts: 10 ms at 0 to 368 ms at 100. | 0 to 100 | 50 |
| Tone (CE's Damping) | Higher is darker. | 0 to 100 | 50 |
| Predelay | A gap before the reverb starts: 0 to about 113 ms. | 0 to 100 | 50 |
| Release (CE's Diffusion) | How the burst ends: a hard cut at 0, a fade over the whole length at 100. | 0 to 100 | 80 |

With Length and Predelay both near the top, the length is shortened so the two fit together.

Cost: up to 2.1 % of a block.

### Reverse (Reverb)

The same burst as "Gated", swelling up over its length and then cutting off, like a reverb played backwards. Its knobs are "Gated"'s.

Cost: up to 2.1 % of a block.

### Tape (Delay)

A tape echo, after the Roland Space Echo. The echoes wobble a little, get darker and thinner each time round, and saturate warmly instead of clipping.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| PingPong | Off: the same echo on both sides. On: the echoes go right, left, right ... | Off, On | Off |
| Sync | On: the echo time follows the tempo, set by Rate. | Off, On | Off |
| Rate | The echo time as a note length, with Sync On. | 8 to 1/32 | 8 |
| Time | The echo time, with Sync Off. Changing it bends the echoes' pitch, as a tape machine changing speed. | 1 ms to 3500 ms | 500 ms |
| Feedback | How many times it repeats. Near the top the echoes build up and sustain; the saturation keeps them from growing without limit. | 0 to 99 | 50 |
| Filter | Cuts the treble of every echo, the first included: lower is darker. | 100 Hz to 20000 Hz | 20000 Hz |

Cost: up to 1.5 % of a block.

### BBD (Delay)

An analog delay chip, after pedals such as the Boss DM-2: the longer the time, the darker the echoes (about 7 kHz at 100 ms, 2.4 kHz at 300 ms, 600 Hz at the longest), with a little grit.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| PingPong | Off: the same echo on both sides. On: the echoes go right, left, right ... | Off, On | Off |
| Sync | On: the echo time follows the tempo, set by Rate. | Off, On | Off |
| Rate | The echo time as a note length, with Sync On. | 8 to 1/32 | 8 |
| Time | The echo time, with Sync Off. It also sets how dark the echoes are. Changing it sweeps the pitch briefly. | 1 ms to 3500 ms | 500 ms |
| Feedback | How many times it repeats. Near the top the echoes sustain. | 0 to 99 | 50 |
| Filter | Cuts the treble of every echo, the first included: lower is darker. | 100 Hz to 20000 Hz | 20000 Hz |

Cost: up to 2.0 % of a block.

### Glue (Limiter)

A bus compressor in place of CE's limiter, with its own Attack, Release and Threshold: it turns the mix down when it gets loud, gently, so the parts sit together. It works on the whole master or on chosen tracks, together ([Glue on Chosen Tracks](#5-glue-on-chosen-tracks)). It follows the louder side, so the stereo picture stays put, and it pays little attention to the lowest bass.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Attack | How fast it turns down when the level rises. | 0.10 ms to 100 ms, 20 steps a tenfold | 10.0 ms |
| Release | How fast it comes back up when the level falls. | 50 ms to 2.00 s, 6 steps a doubling | 200 ms |
| Threshold | The level it starts turning down at; the change starts gently, 3 dB below it. | -40.0 dB to 0.0 dB, in 0.5 dB steps | -12.0 dB |
| Tracks | Master: the whole mix. Marked tracks: only those, together. | Master, Track 1 to Track 8, Synth 1 to Synth 3 | Master |
| Ratio | How strongly it turns down past Threshold: 1.0:1 does nothing, 10.0:1 is strong. | 1.0:1 to 10.0:1, in 0.1 steps | 4.0:1 |
| Makeup | Lifts the result. On the master nothing limits it after that: past full scale the sound clips. On chosen tracks the result goes through the mix's Saturation, as the tracks do. | +0.0 dB to +12.0 dB, in 0.5 dB steps | +0.0 dB |

Gain Reduce shows how far it turns down, without the Makeup.

Cost: up to 0.4 % of a block.

### Compressor (Limiter)

A compressor in place of CE's limiter, with CE's knobs. It turns the whole mix down when it gets loud, or follows a key and ducks chosen tracks ([Ducking Chosen Tracks](#4-ducking-chosen-tracks)). It follows the louder side, so the stereo picture stays put, and it pays little attention to the lowest bass.

| Knob | What it changes | Range | Default |
| :--- | :--- | :--- | :--- |
| Attack (CE's LimiterAtt) | How fast it turns down when the level rises. | 0.001 s to 1.000 s | 0.100 s |
| Release (CE's LimiterRls) | How fast it comes back up when the level falls. | 0.001 s to 1.000 s | 0.001 s |
| Threshold (CE's LimiterThr) | The level it starts turning down at; the change starts gently, 3 dB below it. | up to 0.00 dB | -6.00 dB |
| Sidechain (CE's) | Disable: it follows the mix. Anything else: it follows that (the key), and the key keeps its own level. | Disable, the eight tracks, Line in L, Line in R, Synth 1 to Synth 3 | Disable |
| Ducks | Master: it turns the whole mix down. Marked tracks: the key turns only those down. | Master, Track 1 to Track 8, Synth 1 to Synth 3 | Master |
| Ratio | How strongly it turns down past Threshold: 1.0:1 does nothing, 20.0:1 is nearly a limiter. | 1.0:1 to 20.0:1, in 0.5 steps | 4.0:1 |
| Makeup | Lifts the result. Nothing limits it after that: past full scale the sound clips. | +0.0 dB to +12.0 dB, in 0.5 dB steps | +0.0 dB |

Gain Reduce, above Back, shows how far it turns down, without the Makeup.

Cost: up to 0.5 % of a block.

---

## 7. Bypassed, Missing & Safe Mode

### Bypassed

A plugin that takes more than an eighth of a block is stopped, so the audio keeps playing. A stopped reverb or delay returns nothing, so the dry sound plays on without the effect; a stopped Limiter plugin lets the mix through untouched. Its column on the Master page says **Bypassed**, and its page's title ends in **(bypassed)**. It stays bypassed until you pick something else in the slot and then the plugin again.

![The Master page with Bypassed under the Limiter column](img/masterfx-bypassed.svg)

*The Limiter slot's plugin was stopped. Marked: Bypassed under the Limiter column.*

### Missing

When the project's plugin isn't on the card, the slot plays **Stock** meanwhile. The list and the column say **Missing**, and the slot's page title names the file, for example **Limiter: Missing: Ducker.ptmfx**.

Copy the file to `/System/MasterFX/` on the card. The firmware looks for it again when you open a project or the Master page.

![The Master page with Missing in the Limiter list and under the Limiter column](img/masterfx-missing.svg)

*The project's Limiter plugin isn't on the card. Marked: the Limiter list and its column.*

### Safe mode

If the unit stops (a hang or a crash) while a newly started plugin has been running for under 5 seconds, then on the next start the plugins a project asks for aren't started: their slots play Stock. Pick a plugin yourself, and once it has run for 5 seconds, projects start their plugins again.

---

## 8. On the Polyend Tracker

The Polyend Tracker has no synth parts, so the Ducks and Tracks lists are **Master** and **Track 1** to **Track 8**, and CE's Sidechain list has no Synth rows.

![The Tracker's Ducks list: Master and Track 1 to 8, Track 3 and Track 8 marked](img/masterfx-original-ducks.svg)

*The Ducks list on the Tracker, Track 3 and Track 8 marked. Marked: the Sidechain and Ducks columns, and the Gain Reduce meter above Back.*

A project saved on a Tracker+ or Mini keeps its Synth 1 to Synth 3 marks on a Tracker, where they do nothing, and has them again back on a Tracker+ or Mini.

The Tracker's processor is slower (180 MHz), so the eighth of a block a plugin may take is shorter. By the emulator's count, at one cycle per instruction, Shimmer needs about 75 % of it, Freeverb 68 % and Plate 60 %, before the time the Tracker's memory adds: on the Tracker, the heavy reverbs may be bypassed. Master FX hasn't been measured on a Tracker yet.

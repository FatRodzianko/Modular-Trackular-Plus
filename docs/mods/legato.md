# Legato

A Glide FX (`G`) on a MIDI or synth note plays that note legato. The Tracker sends the new note's
note-on before the previous note's note-off, so a mono synth slides into the new note, or keeps its
envelopes going, instead of starting them again.

- Turn it on in **Project Settings → Mods → Legato** (for new projects: **Config → Mods**).
- Nothing else to set: `G`'s value doesn't matter, and no CC or portamento message is sent.
- Off: `G` on MIDI and synth notes does nothing, as in CE. On sample notes `G` is always CE's own
  glide; the mod doesn't change that.

The pictures are drawn from the firmware's code, at the screen's 800 × 480. The dashed blue outline
marks what the mod adds or changes. The font is close to the unit's, not the same.

## Turn it on

1. Press **Config**, pick **Project Settings**, then **Mods**.
2. Go down to **Legato**. The right-hand column shows what it does.
3. Change it to **On**.

![Config, Project Settings, Mods: the Legato line Off, selected, with its description](img/legato-off.svg)

*Legato Off, selected. Marked: the Legato line, which the mod adds, and its description.*

![The same with Legato On](img/legato-on.svg)

*Legato On. Marked: the same.*

**Config → Mods → Legato** sets whether new projects start with it on. The choice in Project
Settings is saved with the project.

## Play notes legato

1. On a track, put notes with a MIDI instrument (`M01`–`M16`) or a synth (`S1`, `S2`, …).
2. On each note that should slide from the one before, put **Glide** (`G`) in either FX column. Any
   value works.
3. Play. Each `G` note starts before the track's previous note ends. Notes without `G` end the
   previous note first, as in CE.

![The Pattern screen: Track 1 with MIDI instrument M01 and Track 2 with synth S1, a Glide FX on some notes](img/legato-pattern.svg)

*Track 1 plays a mono synth on MIDI channel 1 (`M01`); steps 3, 4, 7 and 11 have `G 50` and play
legato from the note before. Track 2 plays synth `S1`; steps 4 and 12 have `G  0` and play legato.
The other notes start fresh. Marked: the `G` FX, which the mod makes play legato on these notes.*

### What you hear

- **An external synth** needs to be mono and set to legato, or to fingered (legato) portamento.
  Then a `G` note slides into its pitch, or keeps the filter and amp envelopes going. How long the
  slide takes is set on the synth.
- **A Tracker synth** plays legato when its **Polyphony** is 1 and its **Glide Mode** is
  **Legato** or **Legato O.**: a `G` note keeps the envelopes going, and glides if **Glide Time** is
  above 0. With **Always** or **Overlap** the envelopes start again, as when you hold one pad and
  press the next. With Polyphony above 1 the new note takes another voice, so `G` changes nothing
  you can hear.

### When `G` changes nothing

The previous note still ends first, as in CE, when:

- the new note has the same pitch on the same channel ("on, then off" would end the new note). To
  hold a note, leave the next step empty: a note sounds until the track's next note;
- the previous note has already ended: its Gate (`q`) ran out, or an OFF step ended it;
- either note has **Chord** or **Arp**;
- the two notes are on different kinds of instrument: a MIDI instrument and a synth, two different
  synths, or a sample;
- the `G` step has no note.

Two MIDI instruments on different channels still play legato: the new channel's note-on goes first.

**With other FX:** Micro-move moves both messages together. Volume, CCs and Random note work as
usual; with Random note, the same-pitch rule uses the note it picks. A step that Chance skips sends
nothing, as in CE. Stop, mute and pattern changes end notes as in CE.

## Projects from other firmware

- A project from CE, or from 1.2.0, opens with Legato Off. A 1.2.0 project that used the Legato
  patch plays legato again once you turn it on: its `G` FX are still in the patterns.
- CE plays a project made with Legato normally, without the legato: it ignores `G` on MIDI and
  synth notes and keeps it in the pattern.

# Slice Loop

A slice that plays on to the end of the sample and then loops the whole sample until you let the
note go. For Slice and Beat Slice instruments. It adds **Loop** next to CE's own **Play Thru**.

- Turn it on in **Project Settings → Mods → Slice Loop** (for new projects: **Config → Mods**).
- Loop is set per instrument and saved with the project.
- Off: the Sample Playback screen is CE's, and every slice plays as in CE.

The pictures are drawn from the firmware's code, at the screen's 800 × 480. The dashed blue outline
marks what the mod adds. The waveform is a stand-in; the font is close to the unit's, not the same.

## Turn Loop on

1. Pick a Slice or Beat Slice instrument and open the **Sample Playback** screen.
2. Press **More** (the 6th button) for page 2. The 5th button reads **Loop**, with **Off** under it.
3. Press the 5th button to select Loop, then press it again to turn it **On**. If Loop is already
   selected, one press changes it. Up, Down and the jog wheel change it too while it's selected,
   and Delete turns it Off.

![Page 2 of the Sample Playback screen: Slice Auto, Slice Evenly, No of Slices, Play Thru Off, Loop Off selected, More, Play Mode](img/slicethru-off.svg)

*Page 2 with Play Thru and Loop Off, Loop selected. Marked: Loop, which the mod adds on the 5th
button.*

Loop needs Play Thru: turning Loop On turns **Play Thru** On too, and turning Play Thru Off turns
Loop Off. Left and Right move between Play Thru and Loop.

![Page 2 with Play Thru On and Loop On; the play position is back near the sample's start](img/slicethru-on.svg)

*Play Thru and Loop On, a note from slice 3 on its second time round: the play position is back
near the start of the sample. Marked: Loop.*

## How a note plays

With Loop On, a note plays its slice, carries on to the end of the sample, then plays the whole
sample from the start, again and again, until the note ends (a note off, or the next note on the
track). Slices further on don't stop it.

- Reverse (the Reverse FX) plays once, as Play Thru does in CE.
- With Loop Off, Play Thru plays to the end of the sample once, as in CE.
- It works the same for samples held in memory and for long samples streamed from the card.

With the mod Off, page 2's 5th button is blank, as in CE, and each instrument keeps its Loop for
when the mod is turned on again. Turning Play Thru Off while the mod is Off doesn't change it.

![Page 2 with the mod Off: CE's screen, Play Thru On and the 5th button blank](img/slicethru-ce.svg)

*The mod Off: CE's page 2. Nothing is marked.*

## Projects from 1.2.0

A project saved with Modular-Trackular's Beat Slice Thru on 1.2.0 keeps what it had. The first
time it opens, each Beat Slice instrument that had Thru gets CE's Play Thru, and Loop is set where
it was set; Slice Loop is turned on if any instrument had Loop. This happens once per project.

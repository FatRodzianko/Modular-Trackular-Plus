# Visualizer

While a pattern plays, the 48 pads show a slow, drifting cloud of smoke. Each project has its own smoke,
and it starts the same way every time you press Play. As the pattern plays, its steps, notes and FX values
slowly change the smoke: its size, its swirl, its edges and how fast it drifts. Nothing changes on the
beat; a new pattern shows over several seconds, and when the music goes quiet the smoke drifts back to the
project's own look.

- Turn the mod on in **Project Settings → Mods → Visualizer** (for new projects: **Config → Mods**).
- Then turn the smoke on with **Shift + Pattern** on the Pattern screen, or with **Visual** on page 3 of
  its bottom bar. **Pattern** here is the Pattern button on the right of the unit, next to FX2, not the
  Pattern button under the screen. The smoke is off whenever you open a project.
- It shows only while a pattern or a song plays on the Pattern screen with edit mode and Rec off. Whenever
  you need the pads for something else, they go straight back to normal.

The screen pictures are drawn from the firmware's code, at the screen's 800 × 480. The dashed blue
outline marks what the mod adds or changes. The font is close to the unit's, not the same. The pad
pictures show the 12 × 4 pads on their own, lit as the firmware would light them.

## Turn it on

1. Press **Config**, pick **Project Settings**, then **Mods**.
2. Go down to **Visualizer**. The right-hand column shows what it does.
3. Change it to **On**.

![Config, Project Settings, Mods: the Visualizer line Off, selected, with its description](img/visualizer-off.svg)

*Visualizer Off, selected. Marked: the Visualizer line, which the mod adds, and its description.*

![The same with Visualizer On](img/visualizer-on.svg)

*Visualizer On. Marked: the same.*

**Config → Mods → Visualizer** sets whether new projects start with it on. The choice in Project Settings
is saved with the project.

## Watch the smoke

1. Open the Pattern screen, with edit mode off.
2. Hold **Shift** and press **Pattern**, the button on the right next to FX2. Nothing changes on the
   screen unless page 3 of the bottom bar is up, where **Visual** now shows **On** (see
   [Turn it off](#turn-it-off)).
3. Press **Play**. Over a second and a half the pads fade up into the project's smoke. If the pattern is
   already playing, the smoke fades up straight away.

![The 48 pads 3 seconds after Play: soft clouds of light, brighter in some places, dim in others](img/visualizer-pads-start.svg)

*A project named Demo, 3 seconds after Play. Each pad is one point of the cloud; the brightest smoke is
three quarters of the pads brightness set in Config, so a pad you press still stands out. While the
smoke shows, the pads don't light up with the notes, instruments or FX as the pattern plays: they show
only the smoke.*

4. Press **Stop**. The smoke fades out over a second and the pads are dark again, as usual.
5. Press **Play** again: the smoke starts exactly as it did the first time.

With edit mode on, Shift + Pattern does what it does without the mod, and the smoke stays as it is.

The smoke also shows while a song plays, as long as the Pattern screen is open. It carries on from one
pattern to the next without starting again. On the Song screen the pads work as usual.

Another project has another smoke, even with the same pattern:

![The same moment in a project named Night Drive: a different cloud](img/visualizer-pads-other.svg)

*A project named Night Drive, the same pattern, the same moment. The smoke comes from the project's name,
so renaming a project or saving it under a new name with Save As gives it a new smoke. Every new project
that hasn't been saved yet has the same smoke.*

## What changes the smoke

The smoke follows the music slowly, over seconds, never on the beat:

| In the pattern | What the smoke does |
|---|---|
| **Steps** that play (a note or an FX) | The more steps play, the faster the smoke drifts and churns, and the thicker it gets. It calms down over several seconds once fewer steps play. |
| **Where the pattern is** | The wind sways one way and back as the pattern goes through its steps. |
| **Notes** | Low notes make big, slow billows; high notes make fine smoke. |
| **FX1 values** | Higher values make it swirl more. |
| **FX2 values** | Higher values give it thin, sharp wisps; low values a soft fog. |

The FX type doesn't matter, only its value (100 and above count as 100). Muted tracks don't count.
Instruments and Volume don't change the smoke.

![The Demo project's pads after a minute of a busy pattern](img/visualizer-pads-busy.svg)

*The Demo project after a minute of a busy pattern with high notes, FX1 at 70–90 and FX2 at 80–95: the
smoke is finer, more twisted and sharper-edged than in the first picture, and moves faster. Going back to a
calmer pattern lets it drift back over a minute or so.*

## Playing the pads

With edit mode off you can still play notes on the pads while the smoke shows. A pad you hold lights at
the pads brightness on top of the smoke, and goes back to the smoke when you let go.

![The smoke with one pad held, lit fully](img/visualizer-pads-press.svg)

*The first picture's smoke with one pad held. Marked: the held pad.*

## Turn it off

Hold **Shift** and press **Pattern** (next to FX2) again. The pads go back to normal.

The **Visual** button on page 3 does the same, and shows whether the smoke is on:

1. Press **More** until the third page of buttons shows. The dots under More show the page.
2. Press **Visual**. Its second line changes between **On** and **Off**.

![Page 3 of the Pattern screen's bottom bar while playing: the Visual button shows On](img/visualizer-button-on.svg)

*While playing, edit mode off. Marked: the Visual button, which the mod adds. Humanize and Copy to are
greyed out because they work only in edit mode. Visual takes the next free button after the other mods'
buttons that are on, so it may sit further left.*

![The same with Visual showing Off](img/visualizer-button-off.svg)

*Visual Off. Marked: the same.*

The smoke is off again whenever you open the project; On or Off isn't saved.

## When the pads go back to normal

The smoke steps aside at once, and the pads show exactly what they would without the mod, while:

- edit mode or **Rec** is on;
- you hold a button under the screen that lights the pads, such as **Pattern** or **Length** on the
  first page of buttons;
- a popup that lights the pads is open, such as the instrument list;
- you're naming something with the on-screen keyboard;
- you're on any screen other than the Pattern screen, or the pattern is stopped.

When that ends and the pattern is still playing, the smoke fades back in where it left off.

## Cost

The smoke is worked out between screen updates, never in the audio processing, so it doesn't touch the
sound or the timing. It sends the pads only the brightness values that changed, which takes less time
than the firmware's usual pad update. It uses about 600 bytes of memory, and nothing on the card.

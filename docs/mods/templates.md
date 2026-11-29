# Project Templates

Save a project as a template, then start new projects from it. A template keeps everything the
project had: Project Settings, track names, BPM, Performance mode settings (Per Project), synth
engines and patches, volumes, Master FX with its plugins, samples with their edits and settings,
step jump, which mods are on, and, if you choose, the patterns with their notes.

- Turn it on in **Config → Mods → Templates**. It's one switch for the whole unit.
- Off: the button isn't on the File screen. Templates stay on the card.

Master volume and the Performance presets choice are settings of the unit, not of a project, so a
template doesn't change them.

The pictures are drawn from the firmware's code, at the screen's 800 × 480. The dashed blue outline
marks what the mod adds. The font is close to the unit's, not the same.

![Config, Mods, with the Templates line marked](img/templates-config.svg)

*Config → Mods. Marked: the Templates line and its description.*

## Save a template

Saving a template doesn't change the project you're in: you stay in it, with its name and any
unsaved changes, and the template is a separate copy.

1. Open the project you want as a template.
2. Press **File**, then **Templates**.

![File screen with the Templates button marked](img/templates-file.svg)

*The File screen. Marked: the Templates button, on the screen's free button.*

3. Choose what happens to your patterns with **Notes**. Each press switches it:
   - **Leave out** (the choice after each power-on): the template gets one empty pattern, pattern 1,
     with pattern 1's length, track lengths and name, and a song of just that pattern.
   - **Include**: the template gets every pattern with its notes, and the song.

![The Templates bar with New from Template, Save as Template, Notes Leave out and Cancel marked](img/templates-bar.svg)

*After Templates. Marked: the four buttons; Notes shows Leave out. Cancel goes back.*

![The Templates bar with Notes set to Include](img/templates-bar-include.svg)

*Notes after one press. Marked: Include.*

4. Press **Save as Template**. The browser opens in `/Templates`. Press **Save Here**, type a name,
   and confirm. If a template with that name is already there, the unit asks before writing over it.

![Save as Template browser in /Templates](img/templates-save.svg)

*Save as Template. Marked: the title, the `/Templates` folder and Save Here.*

5. The File screen comes back with your project still open, and says **Template saved**.

![File screen after Save as Template, with your project still open](img/templates-saved.svg)

*After saving. Marked: the popup, and your project's name, still at the top right.*

You can save a template while the pattern plays.

## Start a project from a template

1. Press **File**, **Templates**, then **New from Template**.
2. Pick a template and press **Load from Template**. The browser shows it on the first and last
   buttons, as Open does; either works. If the project you're in has unsaved changes, the unit asks first, as
   for Open.

![New from Template browser in /Templates](img/templates-new.svg)

*New from Template. Marked: the title, the `/Templates` folder and Load from Template.*

The new project has everything from the template and no name yet. The top right says
**New Project**, and the first Save asks for a name. The template itself is never changed.

![File screen after New from Template, top right says New Project](img/templates-unnamed.svg)

*After New from Template. Marked: New Project, the unnamed project.*

## Edit or delete a template

- To change a template, open it with **File → Open**, go to `/Templates`, and Save when done.
- To delete one, press **Delete** in either Templates browser.

## If something is missing

- A Master FX or Synth FX plugin that isn't on the card shows as missing, as in any project.
- A synth engine (`.psyn`) that isn't on the card: CE then gives that part another engine. Keep the
  engines a template uses in `System/Synths`.
- Each template keeps its own copy of its samples, so it takes card space like a project.

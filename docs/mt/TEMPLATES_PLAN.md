# Project Templates: plan

Status: all decisions answered 2026-11-28, on `modular` at `fbdb41f` (`CE_20261126`). Firmware code
written in this worktree, not committed; see section 10 for what has been built and run.
User page draft: [docs/mods/templates.md](../mods/templates.md). Background: `CE_PORT_PLAN.md`
section 1.12 sketched templates as a later feature of step 0b; this plan builds on that sketch.

## 1. What is asked

Save a project as a template, and start a new project from it, so the same set-up isn't redone each
time. A template holds Project Settings, track names, BPM, the project's Performance mode settings,
the synth engines and their patches, the volumes, the Master FX settings (in MT+ also the plugins),
the samples with their edits and instrument settings, some pattern settings such as step jump, and
in MT+ the project's mod set.

## 2. Does it exist already?

**No, not as a feature.** Nothing in CE's source or docs is called a template, a default project or
an init project (`grep` of `core/` and `docs/`: the only hits are DSP C++ templates and our own
section 1.12). Polyend's Tracker+ manual page returns 404 today, so the 1.2.0 manual was not read;
1.2.0 behaviour below is from the CE source, which grew out of it.

What comes close:

- **New Project** (`cFileManager::createNewProjectInWorkspace`) empties the Workspace and starts
  from `getDefaultProject`: fixed CE defaults, no samples, one empty pattern. Nothing is configurable.
- **Open, then Save As.** CE's Open browser treats any folder holding `project.mt` anywhere on the
  card as a project, and Save As writes a complete copy, samples included. So a user can keep a
  "template" project today, open it, and Save As under a new name before working. This carries
  everything on the list. The gap: until the user remembers Save As, the project is still the
  template, and **Save** (or the "save changes?" prompt) overwrites it. Templates fixes exactly that.
- **Import Mod** (`.mod` / `.it`) builds a new project from a tracker module: samples and patterns,
  none of the Tracker's own settings.
- **File Manager** (CE's two-pane manager) copies files and folders, so `.pti` instruments can be
  copied between project folders by hand. It doesn't open them into the current project.

## 3. Where each item lives, and what New Project does to it

Paths: a project folder is `<path>/<name>/` with `project.mt`, `patterns/pattern_NN.mtp`,
`patterns/patternsMetadata`, `instruments/<n> <name>.pti` (instrument struct and its sample in one
file), the synth patches `0.ptp`..`2.ptp`, and in MT+ `mods.bin`. The Workspace mirrors it.

| Item | Stored in | New Project | Open (and so a template) |
| --- | --- | --- | --- |
| Project Settings (Pattern divider, Notes scale, Root note, Notes layout, Anti-aliasing, Limiter mode, Sends mode, Extra headroom, Snap to zero, Max tracks) | `project.mt`, `strMtValues` | reset to CE defaults | kept |
| Project Settings → Performance presets | **`mtConfig`** (device), not the project | unchanged (device) | unchanged (device) |
| MT+ Project Settings groups (Mods, Global Swing, Humanize, Master FX) | `mods.bin` | Config → Mods defaults | kept |
| Track names | `strMtValues.TrackNames`, `midiTrackNames` | defaults | kept |
| BPM | `strMtValues.globalTempo` | default | kept |
| Performance mode, per project | `strMtValues.perf*` (used when Performance presets is Per Project) | reset | kept |
| Performance mode, global | `mtConfig` | unchanged (device) | unchanged (device) |
| Synth engine per part, voices, gain, pan, sends, macros, patch name | `strMtValues.synthPart[3]` | defaults | kept |
| Synth patches | `0.ptp`..`2.ptp`, copied by `Synth::copyWorkspacePatches` | none | kept |
| Track volumes, reverb, delay, dry volumes and mutes | `strMtValues.trackVolume` etc. | defaults | kept |
| **Master volume** | **`mtConfig.audioCodecConfig.volume`** (device) | unchanged (device) | unchanged (device) |
| CE Master FX: reverb, delay, limiter, EQ, bass and stereo boost | `strMtValues` | defaults | kept |
| MT+ Master FX plugin per slot and its knobs | `mods.bin` | Config → Mods defaults | kept |
| Samples, Sample Editor edits, playback and instrument settings | `instruments/*.pti` (edits are written into the sample data) | none | kept, copied to the Workspace |
| Step jump | `strMtValues.patternEditStep` | default 1 | kept |
| Default pattern length | `strMtValues.patternLength` | default | kept |
| Patterns, their notes and lengths, song | `patterns/`, `strSong` | one empty pattern | kept, or one empty pattern with Notes: Leave out (section 5) |
| MT+ per-pattern data (Track Length, Color Song) | `mods.bin` | empty | kept |
| MT+ mod set | `mods.bin` record 0 | Config → Mods defaults | kept |

`Workspace/project.mt` also stores the project's name and path. That is how the unit knows, after a
restart, which folder Save writes to.

## 4. Feasibility

None of these changes a file format: a template is an ordinary project folder.

| Item | How hard | Notes |
| --- | --- | --- |
| Project Settings | easy | in `project.mt` |
| Performance presets source | not in a template unless added | device setting in CE; decision 4 |
| Track names, BPM, step jump | easy | in `project.mt` |
| Performance mode (Per Project) | easy | in `project.mt`; Global stays the device's |
| Synth engines and patches | easy, one CE caveat | `synthType` is an index into the engines found on the card, so with a `.psyn` missing a part shifts to another engine. Pre-existing CE behaviour for any project (map section 13). |
| Track and send volumes | easy | in `project.mt` |
| Master volume | possible, not recommended | device setting; decision 4 |
| CE Master FX | easy | in `project.mt` |
| MT+ Master FX plugins | easy | `mods.bin`; a missing `.ptmfx` shows Master FX's existing "missing" state |
| Samples with edits and settings | easy | `.pti` files carry the sample; cost below |
| Pattern settings | easy | step jump and default length in `project.mt` |
| MT+ mod set and mod settings | easy | `mods.bin`, copied like any project's |

**Format impact:** none. `strInstrument`, `strEnv`, `strPattern` and `strMtValues` are untouched.
The only new stored byte is the Templates switch in `Mods/mods.cfg` (a record the store already
keeps for unknown builds).

**SD and sample memory:** New from Template is CE's Open: it copies the template's patterns,
instruments (samples inside) and patches into the Workspace, so it takes as long as opening that
project and needs the same free card space again for the Workspace copy. Each template holds its
own copy of its samples. Sample memory is checked by CE's own load test
(`fileManagerInstrument.cpp`), and samples of 256 KB or more stream in all modes but Wavetable and
Granular, so a template costs what the same project costs.

**Missing pieces when a template loads:**

- Sample: it's inside the `.pti`, so it can only be missing if the `.pti` was deleted from the
  template folder; CE's open then has no file for that instrument. Not checked line by line.
- Synth engine (`.psyn`): CE's caveat above. A WAVE, PHASE or DCO6 part also needs the Synths mod On.
- Master FX or Synth FX plugin: each mod's existing missing-plugin handling.

**Each mod with templates** (all their data is in `mods.bin`, so the template's copy wins over
Config → Mods defaults, as for any opened project):

| Mod | Interaction |
| --- | --- |
| Color Song | colours go with the template's patterns |
| Copy to New, Song Loop, Humanize, Global Swing, Resample | switch and settings carried |
| Master FX | plugins by file name and knobs carried; missing file shows as missing |
| Synths | switch carried; engines need their `.psyn` on the card |
| Synth FX | part slots carried; missing plugin handled by the mod |
| Track Length | lengths per pattern carried with the patterns |
| Importers (1.2.0 side files) | a template saved by MT+ has `mods.bin`, so they've had their turn. A template made in plain CE has none: New from Template then starts from Config → Mods defaults, like New Project. |
| Lockup recorder | not affected |

## 5. Design

Decided on 2026-11-28 (section 8): one switch for the whole unit; Save as Template keeps you in
your project; a Notes choice when saving; master volume and the Performance presets choice stay
device settings; built so the CE part can become a pull request to CE.

**Storage:** `/Templates/<name>/` at the card's root, an ordinary project folder. The user can also
Open a template through CE's normal Open browser to edit it in place, then Save.

**Screens** (mockups in `docs/mods/img/templates-*.svg`; CE's labels are copied from the firmware,
the new labels are proposals):

1. File screen: a **Templates** button on its free slot (button 6 today, found at run time: the first
   of buttons 0–7 with no function after CE sets the bar; with none free, no button).
2. Templates bar: **New from Template**, **Save as Template**, **Notes** (shows **Leave out** or
   **Include**; each press switches), and **Cancel** on the slot Templates was on.
3. New from Template: CE's global file browser, `kLoadFolderPackage`, title "New from Template",
   rooted at `/Templates`, confirm label "Load from" / "Template" on two lines (`confirmButtonLabel2`, a small addition to CE's browser config; empty keeps one line). Playing and unsaved changes go through CE's own
   stop and "save changes?" popups first (the `executePendingBrowserOpen` path).
4. Save as Template: the same browser, `kSaveFolderPackage`, title "Save as Template", rooted at
   `/Templates`, CE's Save Here and keyboard. Afterwards the File screen is back with your project
   still open, and a popup says **Template saved**.
5. After New from Template, the File screen shows **New Project** at the top right.
6. Config → Mods: a **Templates** line (MT+ only; CE's version has no switch).

**New from Template:** CE's `openProject("Templates", name)`. In `ProjectOpen::openProjectFinish`,
after `mods::onProjectOpenCopy` has copied the template's `mods.bin` and before
`openProjectFromWorkspace`, the name becomes "New Project", the path is cleared,
`projectNotSavedFlag = 2`, and `Workspace/project.mt` is written. So Save asks for a name and the
template is never written, also after a restart. The template isn't added to Recent.
**Second trap found in the source:** CE's Open copies only each instrument's header into the
Workspace and reads the sample from the project's own file (`resolveProjectInstrumentPtiPath`),
which refuses once the project has no name. So New from Template copies each instrument file whole,
sample included.

**Save as Template, staying in your project.** CE's `ProjectSave` always saves the project it has
open: every path comes from `getCurrentProjectPath/Name` (34 places), and `saveProject` renames the
open project first. So the copy is a second mode of `ProjectSave` with its own destination:

- The 34 places read a destination the save was given. A normal Save or Save As gives the open
  project's, so it behaves exactly as now.
- Copy mode doesn't rename the open project, doesn't touch Recent, and never does an incremental
  save (the template folder's old instruments are cleared first, as for Save As).
- It flushes the Workspace as an ordinary autosave first. **Trap found in the source:**
  `WorkspaceProjectSave` sets `projectNotSavedFlag = 0` when the status is
  `fmSavingProjectToProjects`, and `saveProjectFinish` does too. In copy mode neither may happen:
  otherwise a project with unsaved changes, or a never-saved New Project, would look saved, and the
  "save changes?" prompt would be skipped. Copy mode keeps CE's status, and both places check
  `isSavingProjectCopy()` and leave the flag alone.
- The template's `project.mt` is written from the project with the template's own name and path and
  the flag 0, instead of copying `Workspace/project.mt`, which carries the open project's name.
- The template folder's old patterns are removed first, so an earlier template's patterns don't
  stay behind. Writing over an existing template asks first: CE's Save browser asks "Do you want
  overwrite project" (`confirmOverwrite`, on by default).
- Streamed instruments keep streaming from where they did: the copy doesn't re-point them at the
  template's files (`setupInstrumentStream` is skipped).
- Patterns metadata and synth patches go to the destination; in MT+, so does `mods.bin`
  (`mods::project::saveToProject` with the template folder).
- At the end: status back to idle, inputs unblocked, the **Template saved** popup. No
  after-save operation runs.

**Notes: Leave out or Include.** Include copies every pattern and the song, as Save As does.
Leave out (the default, decision 6) writes:

- one pattern, pattern 1, with every step empty (notes, instruments, volumes, FX), keeping pattern 1's
  length and each track's length in the file;
- the song as just pattern 1;
- pattern 1's name only;
- in MT+, `mods.bin` with the per-pattern data trimmed to pattern 1: Track Length keeps pattern 1's
  lengths, Color Song's colors are dropped (they come from content, and there is none). This is one
  function, `mods::templates::trimWithoutNotes`, working on the record format (records are fixed at
  id + 1), so it needs neither mod in the build; other records are copied as they are.

The empty pattern is read from the Workspace's pattern 1 into a buffer, every track cleared with
CE's `clearSingleTrack`, and written with CE's `writePatternFile` (which sets the CRC). Its buffer is
taken from CE's modal scratch, `externalRamScratchBuff` at 328 KB, in the region CE's File Manager
and Sample Loader use (`[328 KB .. 744 KB]`, `docs/memory_map.md` section 3); a `static_assert`
checks it ends below 744 KB, the browser's own part. The trimmed `mods.bin` has its own 10,496-byte
buffer in SDRAM (`__NOINIT(EXTERNAL_RAM)`), from the mods' 1 MiB.

**Upstream shape (decision 5).** Two layers, so the CE part can go to CE as it is:

- **CE layer**, in CE's own files, no `core/mods/` includes: the `ProjectSave` copy mode, the
  Leave out pattern writer, New from Template's rename step, the Templates bar and both browsers in
  `fProjEdit.cpp`/`gProjEdit.cpp`, and `InputProcessor::isButtonSet` for the free-button finder.
  The Tracker Mini and the Original use the same File screen code, so there is no separate Mini menu
  work; CE needs all three devices to build. Always on in CE.
- **MT+ layer**, behind `#if MT_MODS // MT:` lines only: the Templates switch (no button when Off),
  and `mods.bin` to the template (trimmed for Leave out). The MT+ files are
  `core/mods/templates.{h,cpp}` (mod id 16, `MT_HAS_TEMPLATES`), a registry entry, and the Config
  line. Removing the `MT:` lines gives the CE pull request.

CE's `CONTRIBUTING.md` asks for: a GitHub Discussion or Backstage topic first for a major feature;
one feature per PR; goal, behaviour and test steps; the target devices; which devices were tested on
hardware (here only the Tracker+; Original and Mini need community testers); `make all` and
`make ptfx` building all three; no AI `Co-authored-by:` lines; human commit authors. This file,
`CLAUDE.md` and `core/mods/` stay off the PR branch.

**Interrupt safety:** none of it runs in the audio interrupt. It is all File screen and file manager
work in the main loop. Save as Template can run while playing, as Save does (it only reads the
Workspace); New from Template stops playback first, as Open does.

## 6. Build plan

1. CE layer: `ProjectSave` destination and copy mode; the Leave out writer; the rename step in
   `ProjectOpen`; Templates bar, Notes toggle, both browsers, Template saved popup; Mini File menu.
2. MT+ layer: `core/mods/templates.{h,cpp}` with the switch and the free-slot finder (mod id 16;
   `kImportsRecord` is 32 bits wide), `mods.bin` to the template, `trimForTemplate` for Track Length
   and Color Song.
3. Host tests (`core/mods/tests`): free-slot finder, `mods.bin` from template vs defaults vs a
   plain-CE template without one, `trimForTemplate` for each mod, the cleared pattern's CRC.
4. Emulator tests (`tools/run_tests.py`, `--jobs 2`, under 75 % CPU), full build with CE's factory
   `.psyn` on the fake card:
   - Save as Template, Include: `/Templates/T` matches a Save As of the same project, file for file,
     except `project.mt`'s name and path.
   - Save as Template, Leave out: one pattern, steps empty, lengths kept, CRC valid, song = 1.
   - After either: the open project's name, path, Recent list and `projectNotSavedFlag` are what
     they were; with unsaved changes, New still asks to save. Also for a never-saved New Project.
   - Save as Template while playing: playback goes on; no block over time.
   - New from Template: Workspace matches the template; `project.mt` says New Project, never saved;
     Save opens the name keyboard; the template folder is byte-identical afterwards.
   - The same after a simulated restart between New from Template and Save.
   - Each mod's record arrives (Swing amount, Master FX slot, Synth FX slot, Track Length).
   - A template without `mods.bin` gets Config → Mods defaults.
   - Missing `.ptmfx` in the template: Master FX shows it missing, nothing else changes.
   - File screen display bytes against `kFrameControlBytes` (labels change text; no new control).
   - A plain-CE build (`MT_NO_MODS`) of the CE layer passes the same Save and New tests.
5. `make all` for Original, Plus and Mini (CE's rule); the Mini's menu entries checked in its build.
6. User page and mockups checked against the built labels.
7. `tools/run_tests.py --tier release`, then the device checks (below).

**Memory, measured** (`tools/mem_budget.py`, against the same commit without Templates): flash
+4,520 B; DTCM +328 B, almost all of it the copy's destination path and name (PATCH_SIZE + 33) in
CE's `ProjectSave`, which is part of the file manager object CE keeps in DTCM; SDRAM +10,496 B (the
trimmed `mods.bin`); ITCM and OCRAM 0. Every region stays above its floor (DTCM 6,616 B free). Heap:
the browser's own temporary use, as CE's Open. No new display control: the File bar's labels are
reused, and the popups are CE's.

## 7. Hardware checks

On the recorder build (`TrackerPlus_MT_diag.ptf`), after `run_tests.py --tier release`. Short, all on
one boot.

Test project: `tools/emu/make_template_test_projects.py "<project>" build/device/templates_card/Projects`
writes `TP1 template source`, a copy of a real project (read only) with its name changed and its CRC
cleared, everything else byte for byte: 16 sample instruments, three synth patches, 36 patterns and
the 1.2.0 side files. Copy it into the card's `Projects` folder.

Checks (the device steps list in the report gives every button):

1. Config → Mods → Templates On. Pass: the File screen has Templates on button 6.
2. Open `TP1`, change one track name (unsaved), Save as Template `TT1` with Notes Leave out. Pass:
   Template saved; the top right still says `TP1 template source`; New asks to save changes (cancel it).
3. Save as Template `TT2` with Notes Include, while the pattern plays. Pass: playback goes on.
4. New from Template `TT1`, don't save. Pass: the samples play on the pads; one empty pattern; the
   top right says New Project.
5. Power off and on. Pass: still New Project; Save asks for a name.
6. New from Template `TT2`, don't save. Pass: its patterns play as in `TP1`; `/mfx_log.txt` shows no
   lockup and no blocks over time.

## 8. Decisions

Answered on 2026-11-28:

1. **Switch:** one for the whole unit, in Config → Mods.
2. **Save as Template:** keeps you in your project (section 5).
3. **Patterns:** a Notes choice when saving, Leave out or Include.
4. **Device settings:** master volume and the Performance presets choice stay device settings.
5. **Upstream:** planned in two layers so the CE layer can become a CE pull request.

6. **What Leave out keeps:** one empty pattern 1 with its length and track lengths, and the song as
   pattern 1.
7. **The Notes choice's default:** Leave out, back to Leave out at each power-on (not saved).
8. **CE discussion:** you post it after the MT+ device check passes; I draft the text.

## 9. Not checked

Kinds: analysis (read or reasoned, not run), emulator gap (the rig can't show it), device (needs the
unit; in section 7's list).

- The 1.2.0 / Tracker+ manual (page 404); CE's wiki. Analysis gap.
- What CE's open does with a deleted `.pti`. Analysis, not read line by line.
- What `PatchStore` does with a patch file when the part shifted to another engine. Analysis.
- The overwrite prompt when a template of that name exists: read in CE's browser code, not run.
- Whether CE's Save while playing is safe for every file the copy writes (the copy reads only the
  Workspace). Analysis; device check 3 passed once, with one project.
- Folder removal on the card (Delete in the browsers, and writing over a template): the rig stubs
  `removeOnlyDirFiles` and `removeDirWithFiles`. Emulator gap; device check 2 covers the save.
- The Track Length trim on a real project: the test project has no pattern-1 track lengths. Host test
  only (`test_templates.cpp`).
- The Tracker Mini's and Original's File screens: both build, neither run on a unit or in the rig.
- That `[328 KB .. 744 KB]` of the scratch is free on the File screen on all three devices (from
  `docs/memory_map.md`, not the code).
- The Config description pane's exact layout in the mockup (drawn approximately).

## 10. What was built and ran

On 2026-11-28 and 29, on `fbdb41f` with the change uncommitted.

Built (WSL `tp.sh`): full, ref (`MT_NO_MODS`), diag (recorder), orig, mini and psyn. No new warnings
in the touched files.

Ran:

- Host tests (`core/mods/tests`): all pass, `test_templates` (15 checks), `test_registry` (265) and
  `test_registry_partial` (152) among them.
- `tools/emu/test_templates.py`: 0 failures. Save as Template with Leave out and with Include, each
  file checked; a copy onto the open project's own folder refused; New from Template; the File screen
  with Templates Off and On, the bar's labels, the Notes toggle and Cancel.
- `tools/run_tests.py --tier release --jobs 2`: 61 of 63 passed first time. The two failures were
  test setup, not firmware:
  - `step0` expected one Project Settings → Mods line per built mod. Templates is device-wide
    (decision 1) and has none, so the test now counts the Config → Mods lines that are device-wide.
  - `project patches` needed `core/mods/synths/psyn/build/*.psyn`; the psyn build had copied only
    the `.elf` files. Copied.
  Both passed on a rerun of those two jobs; the other 61 were not rerun.
- `check_mockups.py`: 70 images, 0 failures.

Memory (`mem_budget.py` against the same base, clean tree): flash +4,520 B; DTCM +328 B (`destPath`
and `destName` in CE's file manager, which lives in DTCM); SDRAM +10,496 B (`copyBuffer`); ITCM and
OCRAM 0. Every region is above its floor (DTCM 6,616 B free).

On the unit, 2026-11-29, recorder build: section 7's checks 1–6 all passed (the user's
templates were named differently; the steps were the same). New from Template's browser shows
**New** on button 1 and button 8: that is CE's browser, which puts the confirm label on button 1 as
File → Open does; either works. At the user's request the label became **Load from** / **Template**
afterwards (two lines). Checked on the unit the same day: both lines fit on both buttons, the
last one opens the template as New Project, and File → Open still shows Open on one line. `/mfx_log.txt`: three runs, 0 audio blocks over time, slowest block
29 %, synth never over its limit, free heap about 100 KB, max stack 7,525 B. The longest main-loop gap
was 592 ms in the 62 s run that held Save as Template while playing; audio carried on.

Not run on the unit: Delete in the browsers, writing over an existing template, the Mini and the
Original.

CE pull request, 2026-11-29: polyend/tracker-ce#152 (https://github.com/polyend/tracker-ce/pull/152),
branch `feat/project-templates` (7ff5e9b on CE `main` 17c4b3a), with Discussion #153
(https://github.com/polyend/tracker-ce/discussions/153). Its own Tracker+ build passed every How to
Test step on the unit, Delete included (`docs/mt/TEMPLATES_CE_PR.md`). Not on hardware: writing over
a template, the Original and the Mini.

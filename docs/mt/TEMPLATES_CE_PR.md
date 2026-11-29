# Draft: CE pull request for Project Templates

Branch `feat/project-templates` (worktree `.claude/worktrees/ce-pr-templates`), one commit (7ff5e9b)
on CE's `main` at 17c4b3a, authored by the user with no AI trailer. Opened as https://github.com/polyend/tracker-ce/pull/152
on 2026-11-29. The body follows CE's `PULL_REQUEST_TEMPLATE.md`. Link the Discussion where
marked. Edit freely.

---

**Title:** Project templates: Save as Template and New from Template on the File screen

**Body:**

## Summary & Goal

Starting a new project usually means rebuilding the same setup each time: the same kit, synth
patches, track names, volumes, FX and Project Settings. This adds project templates: save any
project as a template, and start new projects from it.

Discussion: <link to the Discussion post>

## Behavior & Changes

**File screen.** A **Templates** button goes on the first of the File screen's buttons that has no
function (the sixth on the Tracker+). It opens a bar with:

- **New from Template**: CE's file browser in `/Templates`. **Load from Template** opens the chosen
  template as a new, unnamed project: the top right says New Project, and the first Save asks for a
  name. The template itself is never changed. Playing and unsaved changes go through the same stop
  and "save changes?" popups as Open.
- **Save as Template**: CE's file browser in `/Templates`, with Save Here and the keyboard. It writes
  a copy of the open project to `/Templates/<name>`, and you stay in your project with its name and
  any unsaved changes. Writing over an existing template asks first. It works while the pattern
  plays, as Save does. A popup says **Template saved**.
- **Notes**: what happens to the patterns when saving. Each press switches it:
  - **Leave out** (the default after each power-on): one empty pattern 1 that keeps pattern 1's
    length, track lengths and name, and a song of just that pattern.
  - **Include**: every pattern with its notes, and the song.
- **Cancel** (on the button Templates was on): back to the File screen.

A template keeps everything else in the project: Project Settings, track names, BPM, synth engines
and patches, volumes, master FX, samples with their edits and settings. Master volume and the
Performance presets choice are device settings and aren't touched. A template is an ordinary
project folder, so File → Open can open one to edit it, and either Templates browser can delete
one.

**Technical details:**

- `ProjectSave`: a copy mode (`saveProjectCopy`) that writes the Workspace to another folder. It
  leaves `projectNotSavedFlag`, the current project's path and name, and the instrument stream
  alone (`WorkspaceProjectSave` checks `isSavingProjectCopy()`). project.mt goes through
  `saveProjectFileCopy`. Without notes it writes one empty pattern 1, built in the modal part of
  the shared scratch buffer ([328 KB .. 744 KB], as the File Manager and Sample Loader use it),
  and `PatternsMetadata::copyFirstPatternMetadata` keeps pattern 1's name only.
- `cFileManager::openProjectAsNew`: CE's open, then the project becomes New Project with no path
  and the not-saved flag set.
- `GlobalFileBrowser`: an optional `confirmButtonLabel2` for a two-line confirm label. Empty keeps
  one line, so other browsers are unchanged.
- `InputProcessor::isButtonSet`, so the Templates button finds the File screen's free button at run
  time instead of a fixed one.
- Nothing runs in the audio interrupt. It's all main-loop File screen and file manager work, and no
  heap allocations were added.
- No changes to any file format or serialized struct. A template is written in the existing
  project format.

## Target Devices

- [x] **Original Polyend Tracker** (`MK66`)
- [x] **Polyend Tracker+** (`IMX`)
- [x] **Polyend Tracker Mini** (`IMX`)

All three use the same File screen code and build with `make all`.

## Hardware Testing Status

| Device | Tested on Hardware by Author | Needs Community Hardware Testing | Not Applicable | Notes / Tested By |
| :--- | :---: | :---: | :---: | :--- |
| **Original Tracker** (`MK66`) | [ ] | [x] | [ ] | Builds; not run on hardware |
| **Tracker+** (`IMX`) | [x] | [ ] | [ ] | All steps below passed, on this branch's own build |
| **Tracker Mini** (`IMX`) | [ ] | [x] | [ ] | Builds; not run on hardware |

On the Tracker+ I flashed this branch's own build and ran every step below, plus deleting a template
from the New from Template browser. Not yet tested on hardware: writing over an existing template.

## How to Test

1. Open a project with samples, a synth patch and a few patterns. Press **File**.
   - Pass: there's a **Templates** button on a button that was empty.
2. Change something (for example a track name) and don't save. Press **Templates**. **Notes** shows
   **Leave out**.
3. Press **Save as Template**, then **Save Here**, name it `T1` and confirm.
   - Pass: **Template saved**, the top right still shows your project's name, and the change is
     still there.
4. Press **Templates**, press **Notes** once so it shows **Include**. Press **Play**, then while it
   plays press **Save as Template**, **Save Here**, name it `T2` and confirm.
   - Pass: playback carries on, and **Template saved** shows. Stop playback.
5. Press **Templates** → **New from Template**, pick `T1` and press **Load from Template**. Choose
   not to save when asked.
   - Pass: the top right says **New Project**, the samples play on the pads, and there's one empty
     pattern with the source's pattern 1 length.
6. Turn the unit off and on.
   - Pass: still **New Project**, and **Save** asks for a name. Cancel.
7. **New from Template** again with `T2`, and press **Play**.
   - Pass: the patterns play as in the source project.
8. Press **File** → **Open**.
   - Pass: the confirm button still shows **Open** on one line.
9. Press **File** → **Templates** → **New from Template**, highlight `T1` and press **Delete**.
   - Pass: it asks first, then `T1` is gone from the list.

## Developer Checklist

- [x] I have read and understood the Contribution & Pull Request Guidelines (`CONTRIBUTING.md`).
- [x] This PR implements **one single feature or bug fix** (no unrelated refactors or formatting sweeps).
- [x] `make all` compiles cleanly for all three devices (`Original`, `Plus`, `Mini`).
- [x] Memory usage (`SRAM_DTC`, `EXTERNAL_RAM`, `FLASH`) was checked and stays within safe hardware headroom.
- [x] No heap allocations (`new`/`malloc`) or SD card I/O were added to real-time audio callbacks.
- [x] Existing `.mt` projects, `.pti` instruments, `.pts` synth patches, and `mtConfig` settings remain backward-compatible.

**Memory** (`make all` linker output, against `main` at 17c4b3a):

| Device | Region | `main` | This PR | Change |
| :--- | :--- | ---: | ---: | ---: |
| Original | `FLASH` | 906,236 B | 910,596 B | +4,360 B |
| Original | `RAM` | 180,860 B | 181,180 B | +320 B |
| Tracker+ | `SRAM_DTC` | 346,996 B | 347,312 B | +316 B (13,136 B free) |
| Tracker Mini | `SRAM_DTC` | 345,340 B | 345,656 B | +316 B |

`SRAM_ITC`, `SRAM_OC` and `EXTERNAL_RAM` are unchanged on all three. The DTC/RAM growth is the copy
destination's path and name in the file manager. The empty pattern for Leave out is built in the
existing scratch buffer, so there's no new SDRAM.

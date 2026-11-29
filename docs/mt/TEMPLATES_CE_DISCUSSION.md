# Draft: CE Discussion for Project Templates

For the user to post in polyend/tracker-ce's Discussions (Ideas), as `CONTRIBUTING.md` asks before a
major feature's PR. Posted as https://github.com/polyend/tracker-ce/discussions/153 on 2026-11-29.

---

**Title:** Project templates: save a project as a template, start new projects from it

**Body:**

I'd like to propose project templates for CE. There's a working version in a PR: <link to the PR>

**What it does**

Two buttons on the File screen, under a **Templates** button on the screen's free slot:

- **Save as Template** writes a copy of the open project into `/Templates/<name>` on the card. You
  stay in your project, with its name and any unsaved changes; the copy is separate. It works while
  the pattern plays, as Save does.
- **New from Template** opens a template as a new, unnamed project: the top right says New Project
  and the first Save asks for a name. The template itself is never changed.

A **Notes** button next to them chooses what happens to the patterns when saving:

- **Leave out** (the default after each power-on): one empty pattern 1 that keeps pattern 1's
  length, track lengths and name, and a song of just that pattern.
- **Include**: every pattern with its notes, and the song.

Everything else in the project goes into the template: Project Settings, track names, BPM, synth
engines and patches, volumes, samples with their edits and settings, and so on. Master volume and
the Performance presets choice stay device settings.

A template is an ordinary project folder, so you can also open one with File → Open to edit it, and
delete one with Delete in either browser.

**How it's built**

- A copy mode in `ProjectSave` that writes to another folder and leaves the project-not-saved flag
  and the instrument stream alone. Leave out writes the empty pattern in the existing scratch buffer
  and keeps only pattern 1's metadata.
- `openProjectAsNew`: CE's open, then the project becomes New Project with no path.
- Both browsers are CE's `GlobalFileBrowser` (`kSaveFolderPackage` and `kLoadFolderPackage`, rooted
  at `/Templates`). I added one optional field, `confirmButtonLabel2`, for a two-line confirm label
  ("Load from" / "Template"); empty keeps one line, so other browsers don't change.
- `InputProcessor::isButtonSet`, so the Templates button goes on the first button the File screen
  leaves free rather than a fixed one.
- Nothing runs in the audio interrupt; it's all main-loop File screen and file manager work.
- Memory: about 4.4 KB flash and about 320 B of DTC/RAM (the copy's destination path and name in
  the file manager). No new SDRAM: the empty pattern is built in the existing scratch buffer.

**Tested**

On a Tracker+, with the PR's own build: saving templates both ways (one while playing), New from
Template from each, a power cycle in between, the patterns playing as in the source project, and
deleting a template. Not tested yet: writing over an existing template. The Tracker Mini and Original
build and use the same File screen code, but I can't test them on hardware, so I'd need help from
someone with those units. The PR's Checks tab has `.ptf` files for all three.

**Questions**

1. Does this fit CE?
2. Is `/Templates` at the card's root the right place, or would you prefer it somewhere else?
3. Is the Templates button on the File screen's free slot OK, or is there a better place for it?
4. Is the Notes choice wanted, or would you rather a template always kept (or always dropped) the
   patterns?

// SPDX-License-Identifier: MIT
//
// Synth FX: two effect slots on every synth part, FX1 then FX2. Each slot runs a plugin from the
// SynthFX folder of the card's system root (SynthFxPlugins.h), or nothing. One part can't have
// the same plugin in both slots; two parts can. The slots run on what the part's engine has
// rendered, in PolySynth::update, before the sends and the fader, so both get the result, and
// inside CE's synth time budget (its check comes after them). Every engine works: the slots
// take the part's output buffer and never reach inside a .psyn engine.
//
// A mono part stays mono until a slot holds a plugin that widens (PTSFX_FLAG_WIDENS: the
// Chorus, Flanger and Phaser of the pack), then it goes out as stereo. A stereo engine's
// plugins get both sides (an engine says so in its metadata). An engine that renders its own
// sends has only its main output in the slots.
//
// A slot fades: in over the first block of a new plugin, out over the last block of the one it
// lets go. Each part's slots follow the part, not its patch: they are in the project's
// synth_fx.bin (SynthFxSettings.cpp), carried the way CE carries the synth patches, and edited
// on the patch editor's Synth FX rows (button 3; on a sample slot's row button 3 is CE's Load
// WAV, and its label says which).

#ifndef SYNTH_FX_SYNTHFX_H_
#define SYNTH_FX_SYNTHFX_H_

#include "ptsfx.h"

#include <cstddef>
#include <cstdint>

namespace synthfx
{

constexpr int kParts = 3;        // CE's kSynthParts
constexpr int kSlots = 2;        // FX1, FX2
constexpr size_t kKnobs = 12;    // PTSFX_MAX_PARAMS
constexpr size_t kFileSize = 48; // plugins::kFileNameSize: a file name in the folder with its 0

// ---- the platform (SynthFxPlatform.cpp, main loop) -----------------------------------------

// Every main-loop pass (TrackerImpl::update): starts the plugins once the card is there, removes
// the start marker when it is due, makes a project's slots and lets go of old plugins.
void update();

// ---- the project's slots (SynthFxSettings.cpp, main loop) ----------------------------------

// A slot's setting: its plugin's file name ("" for none) and its knobs' values. A knob that is
// NaN takes the plugin's default when the plugin is made; knobs past the plugin's own count are
// kept as they are. Main loop only: the audio interrupt never reads these.
struct Slot
{
    char file[kFileSize];
    float knobs[kKnobs];
};
extern Slot slots[kParts][kSlots];

// The file, in the project's folder and in the Workspace while the project is open
constexpr char kSettingsFile[] = "synth_fx.bin";

// The file manager's steps, after its own for the synth patches:
// - Open: the project's file is copied into the Workspace, or the Workspace's removed if the
//   project has none.
// - Save: the Workspace's file is copied into the project's folder, or the project's removed if
//   the Workspace has none.
// - Workspace load (boot, Open, New Project): the slots from the Workspace's file, all empty
//   without one, and made again by the next update().
// - Workspace save: the slots written to the Workspace if they were edited.
void copySettings(const char* fromFolder, const char* toFolder);
void loadFromWorkspace();
void saveToWorkspace();
// Whether the slots were edited since the last Workspace save (the file manager saves then).
bool settingsEdited();
// The page's edits: the slots changed (the project shows unsaved, the Workspace saves soon).
void markEdited();

// Main loop: a slot emptied, or set to a file with every knob NaN.
void clearSlot(int part, int slot);
void setSlotFile(int part, int slot, const char* file);
// Whether file (case aside) is the other slot's on this part.
bool usedByOtherSlot(int part, int slot, const char* file);
// Whether loadFromWorkspace ran since the last call.
bool takeLoaded();
// The first update(): every slot empty, unless a Workspace load came first (SDRAM isn't
// cleared at startup).
void initSlots();

// ---- the audio interrupt (SynthFxInsert.cpp) -----------------------------------------------

// What begin found for a part this block: whether its slots run, whether the part goes out as
// stereo, and whether its right side is the engine's own, not a copy of the left.
struct Insert
{
    bool on;
    bool stereo;
    bool inStereo;
};

// Audio interrupt (PolySynth::update), for each part before its audio blocks are taken.
// engineStereo: the engine renders stereo. With both slots empty it is two tests and the part
// plays as without Synth FX.
Insert begin(int part, bool engineStereo);

// Audio interrupt, before CE's silent-part check (PolySynth::update): whether a slot of the part
// still runs, a plugin or one fading out. While one does the part renders, so the plugin's tail
// plays out and its delay lines don't hold an old block for the next note.
bool holdsPart(int part);

// Audio interrupt, after the engine has rendered the part's block into left (and right, if
// engineStereo): the slots, in place. right is written whenever insert.stereo.
void run(const Insert& insert, int part, float* left, float* right, bool engineStereo);

// Audio interrupt, right after run, when CE's synth time limit has tripped with the part's
// block: each of its slots whose plugin was over the time guard's budget in that block is
// bypassed at once. Otherwise CE would silence the synth each time, until the guard had seen
// plugins::kOverBlocks such blocks in a row.
void overSynthLimit(int part);

// The main loop's side of a slot in the interrupt. id: the slot's plugin instance, or -1.
void publish(int part, int slot, int id, bool widens); // fades in from its next block
void retire(int part, int slot);                       // fades out over its next block
bool retired(int part, int slot);                      // faded out, or never was in
int published(int part, int slot);                     // the id the interrupt runs, or -1

// ---- the slots' plugins (SynthFxSlots.cpp, main loop) --------------------------------------

// What a slot's plugin is doing, for the page
enum class SlotState : uint8_t
{
    empty,    // no file
    loading,  // being made, or the last one still fading out
    running,  // made and running
    bypassed, // made, and stopped by the time guard
    failed,   // the file is set but no plugin is made (slotStatus says why)
};

// Every pass (update): makes the slots' plugins after a load, and lets go of the ones no slot
// has. Returns whether a slot changed; takeSlotsChanged says so to the page (once), which
// redraws.
bool updateSlots();
bool takeSlotsChanged();
// The slot's plugin made again now, from its setting (the page's pick: a user's choice, so safe
// mode doesn't skip it; a project's: fromProject).
void remake(int part, int slot, bool fromProject);
// The page's pick from a slot's list, made once the encoder has rested kPickRestMs (a user's
// choice), so turning past a plugin doesn't make it. Until then the old plugin plays on and the
// slot is loading, with no knob rows.
constexpr uint32_t kPickRestMs = 400;
void remakeWhenStill(int part, int slot);
// The slots that failed are tried again (the page opens; the card may have changed).
void retryFailed();
SlotState slotState(int part, int slot);
uint8_t slotStatus(int part, int slot); // plugins::Status of the last try
int slotInstance(int part, int slot);   // plugins' id, or -1

// ---- the patch editor's rows (SynthFxRows.cpp, main loop) ----------------------------------
// FX1, its plugin's knobs; the same for FX2.

constexpr int kMaxRows = kSlots * (1 + static_cast<int>(kKnobs));
constexpr int kMaxChoices = 66;         // None, the catalog's 64, the slot's own file if not listed
constexpr uint32_t kListKnobSteps = 16; // a PTSFX_PARAM_LIST knob with up to this many is a list
constexpr int kStepsPerTurn = 200;      // a knob with more steps moves several per encoder tick

int rowCount(int part);
void rowName(int part, int row, char* out, size_t size);
void rowText(int part, int row, char* out, size_t size); // the value shown in the row
bool rowIsList(int part, int row);                       // a slot, or a short list knob
bool rowBipolar(int part, int row);                      // a knob from -x to x
int rowSteps(int part, int row);                         // a slot's choices, or a knob's steps
int rowStep(int part, int row);
void rowItemText(int part, int row, int step, char* out, size_t size); // a list's item
int rowEncoderSteps(int part, int row, int ticks);
// An edit: a slot picks its choice (and its plugin is made again: a user's pick), a knob its
// step. Returns whether the rows changed (a slot's plugin and so its knob rows).
bool setRowStep(int part, int row, int step);
bool defaultRow(int part, int row); // a slot: None; a knob: its default
// The rows open: the plugins started if they weren't, the card listed again, and the slots that
// failed tried again.
void pageOpened();

} // namespace synthfx

#endif // SYNTH_FX_SYNTHFX_H_

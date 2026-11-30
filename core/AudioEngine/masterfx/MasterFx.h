// SPDX-License-Identifier: MIT
//
// Master FX: plugins from the MasterFX folder of the card's system root (MasterFxPlugins.h) in
// CE's own reverb, delay and limiter slots, chosen per project on the Master page. Sends,
// returns, the Reverb, Delay and Limiter pages and CE's knobs stay CE's; a plugin may rename
// CE's knobs and add two of its own. A dynamics plugin may instead have five: its own Attack,
// Release and Threshold in place of CE's, and two more (PTMFX_FLAG_OWN_DYNAMICS).
//
// Stock chosen, or the chosen file missing: CE's own effect runs and nothing here does.
//
// The choice is made in the main loop (the Master page, a project's open). apply() reads the
// plugin from the card while what plays keeps playing, then blocks the effect, puts the plugin
// in, clears the effect's buffers through CE's own clear and sets what plays. The effect is
// silent for that long and the dry sound isn't touched.

#ifndef MASTER_FX_MASTERFX_H_
#define MASTER_FX_MASTERFX_H_

#include <cstddef>
#include <cstdint>

namespace masterfx
{

// The slots, as MasterFxPlugins.h numbers them
constexpr uint8_t kReverb = 0;
constexpr uint8_t kDelay = 1;
constexpr uint8_t kDynamics = 2;
constexpr size_t kSlots = 3;

constexpr size_t kFileSize = 48; // a plugin's file name with its 0
constexpr size_t kOwnKnobs = 5;  // a slot's own knobs kept in the settings (PTMFX_MAX_PARAMS)
constexpr size_t kPageKnobs = 2; // shown in columns 5 and 6 (all but an own-dynamics plugin's)

// One slot's choice: the file ("" is Stock) and the plugin's own knobs (NaN: the plugin's
// default). A knob the plugin doesn't have is kept as it is.
struct SlotSetting
{
    char file[kFileSize];
    float knob[kOwnKnobs];
};

// What the dynamics slot ducks, or for a bus plugin the tracks it works on: bit d is destination
// d (0 to 7 the sample tracks, 8 to 10 the synth parts); 0 is the master, as CE. The Tracker has no
// synth parts, so only the sample tracks there.
constexpr uint8_t kDuckTracks = 8;
#ifdef FEATURE_SYNTH
constexpr uint8_t kDuckSynths = 3; // config.h's kSynthParts
#else
constexpr uint8_t kDuckSynths = 0;
#endif
constexpr uint16_t kDuckAll = (1u << (kDuckTracks + kDuckSynths)) - 1u;
// The project's file keeps all eleven on every unit, so a project from a Tracker+ keeps its synth
// parts' bits on a Tracker (where they do nothing) and has them back on a Tracker+
constexpr uint16_t kDuckFileBits = (1u << 11) - 1u;

struct Settings
{
    SlotSetting slot[kSlots];
    uint16_t tracks; // kDuckFileBits' bits: the Ducks list, or the Tracks list (kDuckAll's play)
};

extern Settings settings; // the open project's. Main loop only.

// ---- the project's file (MasterFxSettings.cpp, main loop) ----------------------------------

// The file, in the project's folder and in the Workspace while the project is open
constexpr char kSettingsFile[] = "master_fx.bin";

// The file manager's steps:
// - Open: the project's file is copied into the Workspace, or the Workspace's removed if the
//   project has none.
// - Save: the Workspace's file is copied into the project's folder, or the project's removed if
//   the Workspace has none.
// - Workspace load (boot, Open, New Project): settings from the Workspace's file, Stock in every
//   slot without one, and applied by the next update().
// - Workspace save: settings written to the Workspace if they were edited.
void copySettings(const char* fromFolder, const char* toFolder);
void loadFromWorkspace();
void saveToWorkspace();
// Whether settings were edited since the last Workspace save (the file manager saves then).
bool settingsEdited();
// The page's edits: settings changed (the project shows unsaved, the Workspace saves soon).
void markEdited();
// Whether loadFromWorkspace ran since the last call.
bool takeLoaded();
// The first update(): Stock everywhere, unless a Workspace load came first (SDRAM isn't
// cleared at startup).
void initSettings();

// ---- the lists the pages show (MasterFx.cpp) ---------------------------------------------
// For each slot: Stock, the slot's plugins in the card's order (sorted by file name), then
// "Missing" when the project's file isn't usable (the page title names the file). Rebuilt by
// refreshChoices (after a load, a choice or a new list of the card).
void refreshChoices();
uint8_t choiceCount(uint8_t slot);
const char* const* choiceNames(uint8_t slot);
uint8_t choice(uint8_t slot); // the project's, in that list
const char* choiceName(uint8_t slot);
const char* choiceColumnName(
  uint8_t slot); // the Master page's column: the plugin's short name, if it has one
// The user's pick in the list: the file goes into settings (its own knobs at the plugin's
// defaults). Doesn't apply it.
void choose(uint8_t slot, uint8_t index);
// The project's file for the slot isn't on the card (or can't be used): CE's effect plays.
bool missing(uint8_t slot);

// ---- the slot's own page (Reverb, Delay, Limiter) ----------------------------------------
// Its title: "<word>: <plugin>", with " (bypassed)" once the time guard has stopped it, or
// "<word>: Missing: <file>" when the project's file can't play. nullptr: CE's own plays, CE's
// title.
const char* pageTitle(uint8_t slot, const char* word);
// A CE knob's label on the slot's page: the plugin's, or nullptr for CE's.
const char* knobLabel(uint8_t slot, uint8_t index);
// The slot's plugin was stopped by the time guard (it plays silence, or the master untouched).
bool bypassed(uint8_t slot);
// A slot whose plugin the time guard has stopped since the last call, or -1.
int takeBypassed();

// The plugin's own knobs: in the page's columns 5 and 6, or for an own-dynamics plugin 0 to 2
// (its Attack, Release and Threshold, in place of CE's) and 5 and 6. 0 when nothing of ours plays.
uint8_t ownKnobs(uint8_t slot);
bool ownDynamics(uint8_t slot);                    // knobs 0 to 2 are in CE's columns 0 to 2
uint8_t ownKnobColumn(uint8_t slot, uint8_t knob); // the page's column for the knob
int ownKnobAt(uint8_t slot, uint8_t column);       // the knob in a column, or -1
const char* ownKnobLabel(uint8_t slot, uint8_t knob);
void ownKnobText(uint8_t slot, uint8_t knob, char* out, size_t size);
uint8_t ownKnobPercent(uint8_t slot, uint8_t knob); // its step as 0 to 100, for the bar
// The encoder's steps, or the plugin's default: the plugin hears it at its next block and settings
// keep it (marked edited).
void stepOwnKnob(uint8_t slot, uint8_t knob, int steps);
void defaultOwnKnob(uint8_t slot, uint8_t knob);

// The Limiter page's Ducks list: the master, or a set of tracks the dynamics plugin ducks by its
// gain from the key. Only while a plugin that can do it plays (PTMFX_FLAG_DUCK).
constexpr uint8_t kDuckItems = 1 + kDuckTracks + kDuckSynths; // "Master", then each destination
bool canDuck();
const char* const* duckNames(); // kDuckItems
bool ducked(uint8_t item);      // item 0: the master
// The item pressed: the master clears the set; a track goes in or out of it. Takes effect at once
// (marked edited).
void toggleDuck(uint8_t item);
const char* ducksText(); // "Master", "Track 3", "Synth 1" or "3 tracks"

// The Limiter page's Tracks list, while a bus plugin plays (PTMFX_FLAG_BUS): the same set as the
// Ducks list (ducked, toggleDuck and ducksText), the tracks the plugin compresses together. The
// master: all of it, as a plugin without the flag. Picking another dynamics plugin sets it back to
// the master.
bool canBus();

// ---- the main loop (MasterFxPlatform.cpp) ------------------------------------------------

// Every main-loop pass (TrackerImpl::update): starts the plugins once the card is there, removes
// the start marker when it is due, and applies a project's settings after a Workspace load.
void update();

// Makes the effects that play match settings. Does nothing until started(). A plugin's own knobs
// are set from settings; one that settings leave unset plays at the plugin's default, and
// settings aren't changed.
void apply();

// The unit has started (the Pattern screen is up). Cheap to call again.
void started();

// When the Master page opens: lists the folder again (files copied there since) and applies, so
// a project's file that was missing plays now. Not while the card is lent.
void pageOpened();

// The Master page's encoder: a switch reads the card and clears 1.5 MB, so it waits until the
// encoder has stopped on a choice for a moment. pollApply, from the page's update, does it then;
// flushApply, when leaving the page, does it now.
void applySoon();
void pollApply();
void flushApply();

// CE's limiter was reset (AudioEffectLimiter::begin): the dynamics slot's memory is cleared with
// the master passed through, and its plugin starts over.
void dynamicsReset();

// ---- between MasterFx.cpp and MasterFxPlatform.cpp ---------------------------------------

// The user chose the slot's plugin since the last apply (so safe mode doesn't skip it)
extern bool picked[kSlots];
// What plays ducks, or buses, the tracks settings say (Ducks or Tracks list), if the dynamics
// slot's plugin can
void applyTracks();

} // namespace masterfx

#endif // MASTER_FX_MASTERFX_H_

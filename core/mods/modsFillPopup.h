// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// What Arp Fill (arpfillCe.cpp) and TR T0T (trtotCe.cpp) share on CE's Fill popup: the pattern copy and its
// guards, the popup's frame, the list shown while a button is held, and the library: its name keyboard,
// questions and files. Each mod keeps its own pages, settings, writing and flags, and describes itself in a constant Popup.
// Only one of the two can be open, so there is one copy. Plan: docs/mt/TRTOT_PLAN.md, 2.1 and 18.
//
// Main loop only. Nothing here runs in the audio interrupt.

#ifndef MODS_MODSFILLPOPUP_H_
#define MODS_MODSFILLPOPUP_H_

#include "modsBuild.h"

#if (MT_HAS_ARPFILL || MT_HAS_TRTOT) && !defined(MT_HOST_TEST)

#include "mods.h"

#include "modsFileIo.h"

#include "display.h"
#include "displayControls.h"
#include "mtSequencer.h"
#include "patternEditor/patternEditor.h"

#include <cstddef>
#include <cstdint>

namespace mods
{
namespace fillpopup
{

using Pattern = Sequencer::strPattern;
using Step = Sequencer::strPattern::strTrack::strStep;

inline cPatternEditor& editor()
{
    return patternEditor;
}

// ---- the layout (gPatternEdit.cpp's popup) ------------------------------------------------------

constexpr uint8_t kColumns = 5;
constexpr uint8_t kPads = 48;
constexpr size_t kNameRoom = 33; // a library name, 32 characters and the 0: both mods' kNameSize
constexpr int16_t kColumnWidth = 800 / 8;
constexpr int16_t kListY = 58;
constexpr int16_t kListH = 364;
constexpr int16_t kLabelY = 423;
constexpr int16_t kLabelH = 55;

constexpr int16_t columnX(uint8_t c)
{
    return static_cast<int16_t>(kColumnWidth * c + 1);
}

// What a column shows: its label's two lines, and a list or a bar above it.
struct Column
{
    const char* title = "";
    const char* value = "";
    const char* const* rows = nullptr; // a list
    uint16_t count = 0;
    int16_t at = 0;
    int8_t bar = -1;              // a bar, 0-100
    const char* button = nullptr; // a button: "", or its label's second line
    bool enabled = true;
    bool grey = false;            // shown but fixed
    uint8_t width = 1;            // columns
};

using ValueTexts = char[kColumns][24]; // the columns' values, a text each

// ---- a mod's library -----------------------------------------------------------------------------

// Save and Delete: what's on screen in place of the page, and the card work the mod's update() does
enum Dialog : uint8_t
{
    dialogNone,
    dialogName,      // CE's name keyboard
    dialogOverwrite, // "This name already exists."
    dialogDelete,    // "Do you want to delete file:"
};
enum Job : uint8_t
{
    jobNone,
    jobSave,
    jobDelete,
};

constexpr uint8_t kLibraryMax = 64;
using SavedName = char[kNameRoom + 4]; // room for the suffix, as the card lists it

// Each mod saves two kinds of file: Arp Fill chords and rhythms, TR T0T kits and beats. "first" below is
// the first of the two.
struct Library
{
    const char* root;
    const char* dirs[2];
    const char* suffixes[2];
    const char* saveTitles[2]; // the keyboard's
    SavedName* names[2];
    uint8_t* counts[2];
    const uint8_t* picks[2];   // the Library page's
    const bool* second;        // the page shows the second kind
    char* jobName;             // kNameRoom long: a job can outlive the popup, so it's the mod's
    FileIo& (*files)();
    bool (*validName)(const char* name);
};

// What this module needs of a mod: a constant in flash. The flags are the mod's own, by their addresses.
struct Popup
{
    Mod mod;
    uint8_t fillState;           // CE's fillState while it's open: 2 Arp Fill, 3 TR T0T
    bool* opened;                // and CE's fillState is the one above: the mod's update() closes it if not (lost)
    void (*close)();             // as Cancel, when the screen goes to something else
    void (*beforePatternLoad)(); // as Cancel, and CE's screen again
    uint8_t pages;
    const uint8_t* page;
    const uint8_t* column;       // the one with the red frame
    const hControl* control;     // the mod's own, over the popup
    ValueTexts* valueTexts;
    bool* heldOpen;              // a held button's list is up
    void (*describe)(uint8_t c, Column& col); // column c of the page
    uint8_t* heldBy;             // the button or key held, or kNotHeld
    bool* heldWasOn;             // the frame was there already: a tap is one value on
    uint32_t* heldSince;
    bool* redrawPending;
    const Library* library;
    uint8_t* dialog;             // a Dialog
    bool* nameEntered;           // the keyboard's Save was pressed: update() calls checkName
    void (*beforeDialog)();      // or null
    void (*bindButtons)();
    void (*queueJob)(uint8_t what, bool first); // a Job, on the library's jobName
};

// ---- the pattern copy --------------------------------------------------------------------------

// open(): false if the popup can't open now, else the pattern on screen is copied. hold() follows once the mod
// has found something to fill, and until release() the copy is that mod's.
bool begin(const Popup& popup);
void hold(const Popup& popup);
// Once the pattern has the copy's steps again: from here a save writes the pattern itself (patternToSave)
void release(const Popup& popup);

// The pattern it opened on, wherever it is now: the audio interrupt can swap the two RAM patterns. After a swap
// that's the one the next load fills, so a write there can't reach another pattern's steps.
Pattern* openedPattern();
const Pattern& copy(); // as it was then
// False once the sequencer has moved on to another pattern by itself: song mode, or a queued pattern, whose
// file was already loaded when the mod opened, so beforePatternLoad() had nothing to catch.
bool onItsPattern();
// Open, but its pattern is gone or CE's screen is no longer the mod's: it has to close as Cancel. Open behind
// another screen it would draw over CE's and stop open() until power-off (Arp Fill's diag13 device run).
bool lost(const Popup& popup);

// The steps a track plays: Variable Track Length's, or the pattern's
uint8_t trackLength(uint8_t track, uint8_t patternLength);

// ---- the frame ---------------------------------------------------------------------------------

void clearLists();              // createControl(): SDRAM is junk until then
void enter(const Popup& popup); // open(): CE's own places, dots and focus put away, and its fillState the mod's
void leave(const Popup& popup, bool restartScreen); // finish(): all of CE's back

// A page: startPage, then showColumns, showButtons, the title and endPage, in that order.
struct PageLayout
{
    bool lists;        // the columns' lists and bars are shown
    int16_t listY;
    int16_t listH;
    uint8_t lines;     // a list's
    bool frameOnLabel; // for a column with neither
};
void startPage();
void showColumns(const Popup& popup, const PageLayout& layout);
void showButtons(const Popup& popup); // More and its dots, Cancel, Fill
void showTitle(const Popup& popup, const char* title); // in place of the pattern
void endPage(const Popup& popup);
void hidePage(const Popup& popup); // for the name keyboard

// ---- the held lists ----------------------------------------------------------------------------

constexpr uint8_t kNotHeld = 255;
constexpr uint8_t kInstrumentKey = 8; // heldBy: 0-7 the screen's buttons

extern strList* const heldList; // the mod sets its rows, then calls showHeld

uint32_t nowMs();
void startHeld(const Popup& popup, uint8_t by, bool wasOn); // a press that may be held
bool heldLongEnough(const Popup& popup); // for its list, after CE's delay for a step popup
void showHeld(const Popup& popup, const char* title, int16_t row);
void dropHeld(const Popup& popup);

// ---- Save and Delete: CE's name keyboard and confirm popup --------------------------------------

// The card is free for a mod's own files. lent: as USB storage
bool cardFree(bool lent);
void libraryPath(char* out, size_t size, const Library& library, bool first, const char* name, const char* suffix);
void startSave(const Popup& popup);
void askDelete(const Popup& popup);
void checkName(const Popup& popup); // the keyboard's Save, once the card is free
void endDialog(const Popup& popup);

// The files, once the card is free
void readNames(const Library& library, bool first); // the kind's names and count, after what a cut Save left
bool dropName(const Library& library, bool first, uint8_t index); // out of the list; false if it isn't there
int savedIndex(const Library& library, bool first, const char* name); // -1 if it isn't in the list
bool saveFile(const Library& library, bool first, const uint8_t* data, size_t size); // under jobName
void removeFile(const Library& library, bool first);

// text cut to a width in pixels
const char* fitText(char* out, size_t size, const char* text, uint8_t font, int16_t width);

} // namespace fillpopup
} // namespace mods

#endif // (MT_HAS_ARPFILL || MT_HAS_TRTOT) && !MT_HOST_TEST

#endif /* MODS_MODSFILLPOPUP_H_ */

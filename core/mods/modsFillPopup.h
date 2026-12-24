// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// What Arp Fill (arpfillCe.cpp) and TR T0T (trtotCe.cpp) share on CE's Fill popup: the pattern copy and its
// guards. Each mod keeps its own pages, settings, writing and flags, and describes itself in a constant Popup.
// Only one of the two can be open, so there is one copy. Plan: docs/mt/TRTOT_PLAN.md, 2.1 and 18.
//
// Main loop only. Nothing here runs in the audio interrupt.

#ifndef MODS_MODSFILLPOPUP_H_
#define MODS_MODSFILLPOPUP_H_

#include "modsBuild.h"

#if (MT_HAS_ARPFILL || MT_HAS_TRTOT) && !defined(MT_HOST_TEST)

#include "mods.h"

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

// What this module needs of a mod: a constant in flash. The flags are the mod's own, by their addresses.
struct Popup
{
    Mod mod;
    uint8_t fillState;           // CE's fillState while it's open: 2 Arp Fill, 3 TR T0T
    bool* opened;                // and CE's fillState is the one above: the mod's update() closes it if not (lost)
    void (*close)();             // as Cancel, when the screen goes to something else
    void (*beforePatternLoad)(); // as Cancel, and CE's screen again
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

} // namespace fillpopup
} // namespace mods

#endif // (MT_HAS_ARPFILL || MT_HAS_TRTOT) && !MT_HOST_TEST

#endif /* MODS_MODSFILLPOPUP_H_ */

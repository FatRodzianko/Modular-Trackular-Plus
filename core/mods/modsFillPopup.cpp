// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// The parts of CE's Fill popup that Arp Fill and TR T0T share (modsFillPopup.h). Main loop only.

#include "modsFillPopup.h"

#if (MT_HAS_ARPFILL || MT_HAS_TRTOT) && !defined(MT_HOST_TEST)

#if MT_HAS_TRACKLEN
#include "tracklen.h"
#endif

#include "core/interfacePopups.h"
#include "mtStructs.h"

#include "modsSdram.h"
#include <cstring>

namespace mods
{

namespace fillpopup
{

namespace
{

MT_SDRAM(Pattern) patternCopy;
const Popup* holder = nullptr; // the mod whose popup is open: patternCopy is its pattern
Pattern* openedOn = nullptr;   // the RAM pattern it opened on
uint8_t openedNumber = 0;      // and its number

} // namespace

// ---- the pattern copy --------------------------------------------------------------------------

bool begin(const Popup& popup)
{
    // a step popup's end gives the screen back to CE (cancelPopups), so not while one is up
    if (*popup.opened || editor().fillState != 0 || !on(popup.mod) || mtPopups.getStepPopupState() != stepPopupNone)
    {
        return false;
    }
    // Left while it plays, performance mode keeps other patterns' tracks in this one until it ends (the
    // title says Pattern PERF). A fill would mark the mix as changed, and CE would save it as the pattern.
    if (sequencer.isPerformancePatternChanged())
    {
        return false;
    }
    // The other mod still open here means something took CE's fillState from it since its last update(). Its
    // Cancel needs the copy, so it goes first.
    if (holder != nullptr)
    {
        holder->close();
    }
    DISABLE_GLOBAL_INTERRUPTS(); // the two together: the interrupt changes both on a pattern switch
    openedOn = sequencer.getPatternToUI();
    openedNumber = mtProject.values.actualPattern;
    ENABLE_GLOBAL_INTERRUPTS();
    memcpy(&patternCopy, openedOn, sizeof(Pattern));
    return true;
}

void hold(const Popup& popup)
{
    *popup.opened = true;
    holder = &popup;
}

void release(const Popup& popup)
{
    *popup.opened = false;
    holder = nullptr;
}

Pattern* openedPattern()
{
    return openedOn;
}

const Pattern& copy()
{
    return patternCopy;
}

bool onItsPattern()
{
    return sequencer.getPatternToUI() == openedOn && mtProject.values.actualPattern == openedNumber;
}

bool lost(const Popup& popup)
{
    return *popup.opened && (!onItsPattern() || editor().fillState != popup.fillState);
}

uint8_t trackLength(uint8_t track, uint8_t patternLength)
{
#if MT_HAS_TRACKLEN
    if (on(Mod::tracklen))
    {
        return static_cast<uint8_t>(
          tracklen::ownLength(tracklen::stored(mtProject.values.actualPattern, track), patternLength));
    }
#endif
    (void)track;
    return patternLength;
}

} // namespace fillpopup

// ---- CE's file manager (mods.h) ----------------------------------------------------------------

void* fillPatternToSave(void* pattern)
{
    using namespace fillpopup;
    return holder != nullptr && pattern == openedOn ? &patternCopy : pattern;
}

void fillBeforePatternLoad()
{
    if (fillpopup::holder != nullptr)
    {
        fillpopup::holder->beforePatternLoad();
    }
}

} // namespace mods

#endif // (MT_HAS_ARPFILL || MT_HAS_TRTOT) && !MT_HOST_TEST

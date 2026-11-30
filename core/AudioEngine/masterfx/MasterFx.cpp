// SPDX-License-Identifier: MIT
//
// Master FX's lists, the slots' pages, the own knobs and the Ducks and Tracks lists (MasterFx.h).
// Main loop only.

#include "MasterFx.h"
#include "MasterFxPlugins.h"

#include "pluginkit/PluginKit.h"

#include <cr_section_macros.h>
#include <cstdio>
#include <cstring>

namespace masterfx
{

namespace
{

namespace pl = plugins;
using pluginkit::copyText;
using pluginkit::sameText;

static_assert(kReverb == pl::kReverb && kDelay == pl::kDelay && kDynamics == pl::kDynamics &&
              kSlots == pl::kSlots);
static_assert(kFileSize == pl::kFileNameSize && kOwnKnobs == PTMFX_MAX_PARAMS &&
              kPageKnobs == pl::kPageKnobs);

// A knob not set yet: the plugin's default, filled in when it is put in
float unset()
{
    const uint32_t bits = 0x7FC00000u;
    float f;
    memcpy(&f, &bits, sizeof f);
    return f;
}

void stock(SlotSetting& s)
{
    memset(&s, 0, sizeof(s));
    for (float& k : s.knob)
    {
        k = unset();
    }
}

// ---- the lists --------------------------------------------------------------------------

constexpr size_t kMaxChoices = 1 + pl::kCatalogSize + 1; // Stock, the plugins, Missing
constexpr char kMissing[] = "Missing: ";
// The list's line and the Master page's text under the column for a project's file that can't
// play: the column is narrow, so the file's name is in the slot's page title only
constexpr char kMissingLine[] = "Missing";

// Rebuilt before use: SDRAM
__NOINIT(EXTERNAL_RAM) const char* names[kSlots][kMaxChoices];
__NOINIT(EXTERNAL_RAM) char missingText[kSlots][sizeof(kMissing) + kFileSize];
__NOINIT(EXTERNAL_RAM) uint8_t counts[kSlots];
__NOINIT(EXTERNAL_RAM) uint8_t chosen[kSlots];
bool built = false; // zeroed at startup

void build()
{
    if (!built)
    {
        refreshChoices();
    }
}

} // namespace

bool picked[kSlots] = {};

void refreshChoices()
{
    built = true;
    for (uint8_t s = 0; s < kSlots; s++)
    {
        const pl::Slot slot = static_cast<pl::Slot>(s);
        const char* file = settings.slot[s].file;
        size_t n = 0;
        names[s][n++] = "Stock";
        chosen[s] = 0;
        const size_t plugins = pl::slotCount(slot);
        for (size_t i = 0; i < plugins && n + 1 < kMaxChoices; i++)
        {
            const pl::CatalogEntry* e = pl::slotAt(slot, i);
            if (file[0] != 0 && sameText(e->file, file))
            {
                chosen[s] = static_cast<uint8_t>(n);
            }
            names[s][n++] = e->name;
        }
        if (file[0] != 0 && chosen[s] == 0) // the project's plugin isn't usable here
        {
            copyText(missingText[s], sizeof(missingText[s]), kMissing);
            pluginkit::appendText(missingText[s], sizeof(missingText[s]), file);
            chosen[s] = static_cast<uint8_t>(n);
            names[s][n++] = kMissingLine;
        }
        counts[s] = static_cast<uint8_t>(n);
    }
}

uint8_t choiceCount(uint8_t slot)
{
    build();
    return slot < kSlots ? counts[slot] : 1;
}

const char* const* choiceNames(uint8_t slot)
{
    build();
    return names[slot < kSlots ? slot : 0];
}

uint8_t choice(uint8_t slot)
{
    build();
    return slot < kSlots ? chosen[slot] : 0;
}

const char* choiceName(uint8_t slot)
{
    build();
    return slot < kSlots ? names[slot][chosen[slot]] : "";
}

const char* choiceColumnName(uint8_t slot)
{
    build();
    if (slot >= kSlots || chosen[slot] == 0 || names[slot][chosen[slot]] == kMissingLine)
    {
        return choiceName(slot); // Stock, Missing
    }
    // a catalog entry's name (32 bytes): its short name follows the name's 0, if it has one
    const char* name = names[slot][chosen[slot]];
    const size_t at = pluginkit::textLength(name, 32) + 1u;
    return at < 32 && name[at] != 0 ? name + at : name;
}

bool missing(uint8_t slot)
{
    build();
    return slot < kSlots && settings.slot[slot].file[0] != 0 &&
           names[slot][chosen[slot]] == kMissingLine;
}

void choose(uint8_t slot, uint8_t index)
{
    build();
    if (slot >= kSlots || index >= counts[slot] || index == chosen[slot])
    {
        return;
    }
    if (names[slot][index] == kMissingLine) // the Missing line: it stays as it is
    {
        return;
    }
    SlotSetting& s = settings.slot[slot];
    stock(s);
    if (slot == kDynamics)
    {
        settings.tracks = 0; // another plugin's set: back to the master
    }
    if (index > 0)
    {
        copyText(s.file, sizeof(s.file), pl::slotAt(static_cast<pl::Slot>(slot), index - 1u)->file);
    }
    picked[slot] = true;
    markEdited();
    refreshChoices();
}

// ---- the slot's own page --------------------------------------------------------------

namespace
{

__NOINIT(EXTERNAL_RAM) char titleText[16 + sizeof(kMissing) + kFileSize]; // written before use

bool ours(uint8_t slot)
{
    return slot < kSlots && pl::installed(static_cast<pl::Slot>(slot));
}

} // namespace

const char* pageTitle(uint8_t slot, const char* word)
{
    if (slot >= kSlots)
    {
        return nullptr;
    }
    if (ours(slot))
    {
        // a dynamics plugin isn't the stock limiter: its page has its name alone
        if (slot == kDynamics)
        {
            snprintf(titleText,
                     sizeof(titleText),
                     "%s%s",
                     choiceName(slot),
                     bypassed(slot) ? " (bypassed)" : "");
        }
        else
        {
            snprintf(titleText,
                     sizeof(titleText),
                     "%s: %s%s",
                     word,
                     choiceName(slot),
                     bypassed(slot) ? " (bypassed)" : "");
        }
        return titleText;
    }
    if (missing(slot))
    {
        snprintf(titleText, sizeof(titleText), "%s: %s", word, missingText[slot]);
        return titleText;
    }
    return nullptr;
}

const char* knobLabel(uint8_t slot, uint8_t index)
{
    return slot < kSlots ? pl::label(static_cast<pl::Slot>(slot), index) : nullptr;
}

bool bypassed(uint8_t slot)
{
    return slot < kSlots && pl::bypassed(static_cast<pl::Slot>(slot));
}

int takeBypassed()
{
    return pl::takeBypassed();
}

uint8_t ownKnobs(uint8_t slot)
{
    if (!ours(slot))
    {
        return 0;
    }
    const uint32_t n = pl::knobs(static_cast<pl::Slot>(slot));
    const uint32_t most = ownDynamics(slot) ? kOwnKnobs : kPageKnobs;
    return static_cast<uint8_t>(n < most ? n : most);
}

bool ownDynamics(uint8_t slot)
{
    return slot == kDynamics && ours(slot) && pl::ownDynamics(pl::kDynamics);
}

uint8_t ownKnobColumn(uint8_t slot, uint8_t knob)
{
    if (ownDynamics(slot))
    {
        return static_cast<uint8_t>(knob < 3 ? knob : knob + 2); // 0 to 2, then 5 and 6
    }
    return static_cast<uint8_t>(5 + knob);
}

int ownKnobAt(uint8_t slot, uint8_t column)
{
    const uint8_t n = ownKnobs(slot);
    for (uint8_t k = 0; k < n; k++)
    {
        if (ownKnobColumn(slot, k) == column)
        {
            return k;
        }
    }
    return -1;
}

const char* ownKnobLabel(uint8_t slot, uint8_t knob)
{
    return knob < ownKnobs(slot) ? pl::knobLabel(static_cast<pl::Slot>(slot), knob) : "";
}

void ownKnobText(uint8_t slot, uint8_t knob, char* out, size_t size)
{
    if (size == 0)
    {
        return;
    }
    out[0] = 0;
    if (knob < ownKnobs(slot))
    {
        pl::knobText(static_cast<pl::Slot>(slot), knob, out, static_cast<uint32_t>(size));
    }
}

uint8_t ownKnobPercent(uint8_t slot, uint8_t knob)
{
    if (knob >= ownKnobs(slot))
    {
        return 0;
    }
    const pl::Slot s = static_cast<pl::Slot>(slot);
    const uint32_t steps = pl::knobSteps(s, knob);
    return steps > 1 ? static_cast<uint8_t>(pl::knobStep(s, knob) * 100u / (steps - 1u)) : 0;
}

void stepOwnKnob(uint8_t slot, uint8_t knob, int steps)
{
    if (knob >= ownKnobs(slot))
    {
        return;
    }
    const pl::Slot s = static_cast<pl::Slot>(slot);
    pl::stepKnob(s, knob, steps);
    settings.slot[slot].knob[knob] = pl::knob(s, knob);
    markEdited();
}

void defaultOwnKnob(uint8_t slot, uint8_t knob)
{
    if (knob >= ownKnobs(slot))
    {
        return;
    }
    const pl::Slot s = static_cast<pl::Slot>(slot);
    pl::resetKnob(s, knob);
    settings.slot[slot].knob[knob] = pl::knob(s, knob);
    markEdited();
}

// ---- the Ducks and Tracks lists ------------------------------------------------------

namespace
{

const char* const kDuckNames[kDuckItems] = {
    "Master",  "Track 1", "Track 2", "Track 3", "Track 4",
    "Track 5", "Track 6", "Track 7", "Track 8",
#ifdef FEATURE_SYNTH
    "Synth 1", "Synth 2", "Synth 3",
#endif
};

__NOINIT(EXTERNAL_RAM) char ducksLine[16]; // written before use

} // namespace

bool canDuck()
{
    return ours(kDynamics) && pl::ducks(pl::kDynamics);
}

bool canBus()
{
    return ours(kDynamics) && pl::bus(pl::kDynamics);
}

const char* const* duckNames()
{
    return kDuckNames;
}

bool ducked(uint8_t item)
{
    if (item == 0)
    {
        return (settings.tracks & kDuckAll) ==
               0; // a Tracker+'s synth parts on a Tracker: the master
    }
    return item < kDuckItems && ((settings.tracks >> (item - 1)) & 1u) != 0;
}

void toggleDuck(uint8_t item)
{
    if (item == 0)
    {
        settings.tracks = 0;
    }
    else if (item < kDuckItems)
    {
        settings.tracks = static_cast<uint16_t>(settings.tracks ^ (1u << (item - 1)));
    }
    markEdited();
    applyTracks();
}

const char* ducksText()
{
    uint8_t count = 0;
    uint8_t one = 0;
    for (uint8_t item = 1; item < kDuckItems; item++)
    {
        if (ducked(item))
        {
            count++;
            one = item;
        }
    }
    if (count <= 1)
    {
        return kDuckNames[one]; // "Master" when none
    }
    snprintf(ducksLine, sizeof(ducksLine), "%u tracks", static_cast<unsigned>(count));
    return ducksLine;
}

} // namespace masterfx

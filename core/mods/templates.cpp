// Modular-Trackular mods. SPDX-License-Identifier: MIT

#include "modsBuild.h"

#if MT_MODS

#include "templates.h"

#include <cstring>

namespace mods
{
namespace templates
{

namespace
{

// Record ids are fixed (id + 1), so the trim works on the file format and needs neither mod
// in the build. Track Length's record: entries of the pattern's number then 16 lengths.
constexpr uint8_t kColorsongRecord = static_cast<uint8_t>(Mod::colorsong) + 1;
constexpr uint8_t kTracklenRecord = static_cast<uint8_t>(Mod::tracklen) + 1;
constexpr size_t kTracklenEntry = 1 + 16;

} // namespace

bool trimWithoutNotes(Store& store)
{
    bool changed = false;

    if (store.find(kColorsongRecord, nullptr, nullptr) != nullptr)
    {
        store.remove(kColorsongRecord);
        changed = true;
    }

    uint8_t version = 0;
    uint16_t length = 0;
    const uint8_t* data = store.find(kTracklenRecord, &version, &length);
    if (data != nullptr)
    {
        uint8_t first[kTracklenEntry];
        bool found = false;
        if (length % kTracklenEntry == 0)
        {
            for (size_t i = 0; i < length; i += kTracklenEntry)
            {
                if (data[i] == 1)
                {
                    memcpy(first, data + i, kTracklenEntry);
                    found = true;
                    break;
                }
            }
        }
        if (found && length == kTracklenEntry)
        {
            return changed; // pattern 1's entry only already
        }
        store.remove(kTracklenRecord);
        if (found)
        {
            store.put(kTracklenRecord, version, first, kTracklenEntry); // fits: smaller than before
        }
        changed = true;
    }

    return changed;
}

} // namespace templates
} // namespace mods

#endif // MT_MODS

// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// Host tests for Project Templates' mods.bin trim (Save as Template, Notes: Leave out).

#include "templates.h"

#include "modsProject.h"
#include "modsStore.h"
#include "modsSwitches.h"

#include <cstdio>
#include <cstring>

using namespace mods;

namespace
{

int failures = 0;
int checks = 0;

void check(bool condition, const char* name)
{
    checks++;
    if (!condition)
    {
        failures++;
        printf("FAIL %s\n", name);
    }
}

constexpr uint8_t kColorsong = static_cast<uint8_t>(Mod::colorsong) + 1;
constexpr uint8_t kTracklen = static_cast<uint8_t>(Mod::tracklen) + 1;
constexpr uint8_t kHumanize = static_cast<uint8_t>(Mod::humanize) + 1;
constexpr size_t kEntry = 17;

uint8_t buffer[10496];

void entry(uint8_t* out, uint8_t pattern, uint8_t fill)
{
    out[0] = pattern;
    memset(out + 1, fill, kEntry - 1);
}

void testTrimsTracklenToPatternOne()
{
    Store store(buffer, sizeof(buffer), project::kMagic);
    store.clear();
    uint8_t data[3 * kEntry];
    entry(data, 2, 5);
    entry(data + kEntry, 1, 7);
    entry(data + 2 * kEntry, 9, 3);
    store.put(kTracklen, 1, data, sizeof(data));

    check(templates::trimWithoutNotes(store), "tracklen: changed");
    uint8_t version = 0;
    uint16_t length = 0;
    const uint8_t* got = store.find(kTracklen, &version, &length);
    check(got != nullptr && length == kEntry, "tracklen: one entry left");
    check(got != nullptr && got[0] == 1 && got[1] == 7 && got[16] == 7, "tracklen: it is pattern 1's");
    check(version == 1, "tracklen: version kept");

    check(!templates::trimWithoutNotes(store), "tracklen: pattern 1 only, nothing to do");
}

void testDropsTracklenWithoutPatternOne()
{
    Store store(buffer, sizeof(buffer), project::kMagic);
    store.clear();
    uint8_t data[kEntry];
    entry(data, 4, 2);
    store.put(kTracklen, 1, data, sizeof(data));

    check(templates::trimWithoutNotes(store), "tracklen without pattern 1: changed");
    check(store.find(kTracklen, nullptr, nullptr) == nullptr, "tracklen without pattern 1: record gone");
}

void testDropsDamagedTracklen()
{
    Store store(buffer, sizeof(buffer), project::kMagic);
    store.clear();
    uint8_t data[kEntry + 3] = { 1 };
    store.put(kTracklen, 1, data, sizeof(data));

    check(templates::trimWithoutNotes(store), "damaged tracklen: changed");
    check(store.find(kTracklen, nullptr, nullptr) == nullptr, "damaged tracklen: record gone");
}

void testDropsColorsongKeepsTheRest()
{
    Store store(buffer, sizeof(buffer), project::kMagic);
    store.clear();
    const uint8_t switches[kModCount] = { 1, 1 };
    writeSwitches(store, switches, kModCount);
    const uint8_t colors[8] = { 1, 2, 3, 4, 5, 6, 7, 8 };
    store.put(kColorsong, 1, colors, sizeof(colors));
    const uint8_t humanize[4] = { 9, 9, 9, 9 };
    store.put(kHumanize, 1, humanize, sizeof(humanize));

    check(templates::trimWithoutNotes(store), "colorsong: changed");
    check(store.find(kColorsong, nullptr, nullptr) == nullptr, "colorsong: record gone");
    uint16_t length = 0;
    const uint8_t* h = store.find(kHumanize, nullptr, &length);
    check(h != nullptr && length == 4 && h[0] == 9, "humanize kept");
    uint8_t read[kModCount] = {};
    readSwitches(store, read, kModCount);
    check(read[0] == 1 && read[1] == 1, "switches kept");

    // The trimmed image still validates as a mods.bin.
    const size_t size = store.finalize();
    Store again(buffer, sizeof(buffer), project::kMagic);
    check(again.validate(size), "trimmed image validates");
}

void testNothingToTrim()
{
    Store store(buffer, sizeof(buffer), project::kMagic);
    store.clear();
    check(!templates::trimWithoutNotes(store), "empty store: unchanged");
}

} // namespace

int main()
{
    testTrimsTracklenToPatternOne();
    testDropsTracklenWithoutPatternOne();
    testDropsDamagedTracklen();
    testDropsColorsongKeepsTheRest();
    testNothingToTrim();
    printf("%d checks, %d failures\n", checks, failures);
    return failures == 0 ? 0 : 1;
}

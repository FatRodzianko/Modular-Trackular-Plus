// SPDX-License-Identifier: MIT
//
// Master FX's settings (MasterFx.h): each slot's file and own knobs, the Ducks and Tracks set,
// and the project's master_fx.bin. Main loop only. No heap.
//
// master_fx.bin, version 1, 216 bytes, little-endian:
//   0    "PMFX"
//   4    the version (1), the slots (3), the own knobs per slot (5), 0
//   8    for each slot, reverb, delay then dynamics: the plugin's file name (48 bytes, ended by a
//        0 and zeros after it; empty for Stock), then its five own knobs (floats; NaN for the
//        plugin's default)
//   212  the Ducks or Tracks set (16 bits: bit d is destination d, 0 to 7 the sample tracks, 8 to
//        10 the synth parts; 0 is the master), then two zero bytes
// A file that is missing, damaged or of another version reads as Stock in every slot. A bad file
// name plays Stock in its slot, a knob that isn't finite reads as NaN, and set bits past the
// destinations are dropped.

#include "MasterFx.h"
#include "MasterFxPlugins.h"

#include "fileManagerDefs.h"

#include <cr_section_macros.h>
#include <cstdio>
#include <cstring>

namespace masterfx
{

__NOINIT(EXTERNAL_RAM) Settings settings; // loadFromWorkspace or initSettings sets it

namespace
{

constexpr char kMagic[4] = { 'P', 'M', 'F', 'X' };
constexpr uint8_t kVersion = 1;
constexpr size_t kHeaderSize = 8;
constexpr size_t kSlotBytes = kFileSize + 4 * kOwnKnobs;
constexpr size_t kTracksAt = kHeaderSize + kSlots * kSlotBytes;
constexpr size_t kFileBytes = kTracksAt + 4;
static_assert(kFileBytes == 216, "master_fx.bin's size");

constexpr size_t kPathSize = kMaxFilePathLen + 1;

bool settingsSet = false;
bool loadedSince = false;
bool editedSince = false;

// Working space, not on the stack
__NOINIT(EXTERNAL_RAM) uint8_t bytes[kFileBytes];
__NOINIT(EXTERNAL_RAM) char pathA[kPathSize];
__NOINIT(EXTERNAL_RAM) char pathB[kPathSize];

float noKnob()
{
    const uint32_t bits = 0x7FC00000u; // the one NaN a knob ever holds
    float f;
    memcpy(&f, &bits, sizeof f);
    return f;
}

bool finite(float f)
{
    uint32_t bits;
    memcpy(&bits, &f, sizeof bits);
    return (bits & 0x7F800000u) != 0x7F800000u;
}

char lower(char c)
{
    return c >= 'A' && c <= 'Z' ? static_cast<char>(c - 'A' + 'a') : c;
}

bool sameFile(const char* a, const char* b)
{
    for (; *a != 0 && lower(*a) == lower(*b); a++, b++)
    {
    }
    return lower(*a) == lower(*b);
}

// A name in the plugins' folder: printable, no path, ending in .ptmfx, with room for its 0
bool goodFile(const char* file, size_t size)
{
    const void* end = memchr(file, 0, size);
    if (end == nullptr)
    {
        return false;
    }
    const size_t length = static_cast<size_t>(static_cast<const char*>(end) - file);
    const size_t suffix = sizeof(plugins::kSuffix) - 1;
    if (length <= suffix || !sameFile(file + length - suffix, plugins::kSuffix))
    {
        return false;
    }
    for (size_t i = 0; i < length; i++)
    {
        const unsigned char c = static_cast<unsigned char>(file[i]);
        if (c < 0x20 || c > 0x7E || c == '/' || c == '\\' || c == ':')
        {
            return false;
        }
    }
    return true;
}

void stock(SlotSetting& s)
{
    memset(s.file, 0, sizeof s.file);
    for (float& k : s.knob)
    {
        k = noKnob();
    }
}

void allStock()
{
    for (SlotSetting& s : settings.slot)
    {
        stock(s);
    }
    settings.tracks = 0;
}

// The file's bytes into settings: false (and Stock everywhere) if they aren't a version 1 file
bool fromBytes(const uint8_t* data, size_t size)
{
    allStock();
    if (size != kFileBytes || memcmp(data, kMagic, sizeof kMagic) != 0 || data[4] != kVersion ||
        data[5] != kSlots || data[6] != kOwnKnobs)
    {
        return false;
    }
    for (size_t slot = 0; slot < kSlots; slot++)
    {
        const uint8_t* p = data + kHeaderSize + slot * kSlotBytes;
        const char* file = reinterpret_cast<const char*>(p);
        if (!goodFile(file, kFileSize))
        {
            continue; // a bad name: Stock
        }
        SlotSetting& s = settings.slot[slot];
        memcpy(s.file, file, strnlen(file, kFileSize - 1));
        for (size_t k = 0; k < kOwnKnobs; k++)
        {
            float f;
            memcpy(&f, p + kFileSize + 4 * k, sizeof f);
            s.knob[k] = finite(f) ? f : noKnob();
        }
    }
    const uint16_t tracks = static_cast<uint16_t>(data[kTracksAt] | data[kTracksAt + 1] << 8);
    settings.tracks = tracks & kDuckFileBits;
    return true;
}

void toBytes(uint8_t* data)
{
    memset(data, 0, kFileBytes);
    memcpy(data, kMagic, sizeof kMagic);
    data[4] = kVersion;
    data[5] = kSlots;
    data[6] = kOwnKnobs;
    for (size_t slot = 0; slot < kSlots; slot++)
    {
        uint8_t* p = data + kHeaderSize + slot * kSlotBytes;
        const SlotSetting& s = settings.slot[slot];
        memcpy(p, s.file, strnlen(s.file, kFileSize - 1));
        for (size_t k = 0; k < kOwnKnobs; k++)
        {
            const float f = finite(s.knob[k]) ? s.knob[k] : noKnob();
            memcpy(p + kFileSize + 4 * k, &f, sizeof f);
        }
    }
    const uint16_t tracks = settings.tracks & kDuckFileBits;
    data[kTracksAt] = static_cast<uint8_t>(tracks & 0xFFu);
    data[kTracksAt + 1] = static_cast<uint8_t>(tracks >> 8);
}

bool pathIn(const char* folder, char* out)
{
    const int n = snprintf(out, kPathSize, "%s/%s", folder, kSettingsFile);
    return n > 0 && static_cast<size_t>(n) < kPathSize;
}

} // namespace

void copySettings(const char* fromFolder, const char* toFolder)
{
    FileIo& io = pluginkit::cardIo();
    if (fromFolder == nullptr || toFolder == nullptr || !pathIn(fromFolder, pathA) ||
        !pathIn(toFolder, pathB))
    {
        return;
    }
    const size_t size = io.read(pathA, bytes, sizeof bytes);
    if (size == FileIo::kReadFailed || size > sizeof bytes)
    {
        io.remove(pathB); // none to carry (or not one of ours): the other has none either
        return;
    }
    io.write(pathB, bytes, size);
}

void loadFromWorkspace()
{
    FileIo& io = pluginkit::cardIo();
    size_t size = FileIo::kReadFailed;
    if (pathIn(cWorkspacePath, pathA))
    {
        size = io.read(pathA, bytes, sizeof bytes);
    }
    if (size == FileIo::kReadFailed || !fromBytes(bytes, size))
    {
        allStock();
    }
    settingsSet = true;
    editedSince = false;
    loadedSince = true;
}

void initSettings()
{
    if (!settingsSet)
    {
        allStock();
        settingsSet = true;
    }
}

void saveToWorkspace()
{
    if (!editedSince)
    {
        return;
    }
    editedSince = false;
    if (!pathIn(cWorkspacePath, pathA))
    {
        return;
    }
    toBytes(bytes);
    pluginkit::cardIo().write(pathA, bytes, sizeof bytes);
}

bool settingsEdited()
{
    return editedSince;
}

void markEdited()
{
    editedSince = true;
}

bool takeLoaded()
{
    const bool was = loadedSince;
    loadedSince = false;
    return was;
}

} // namespace masterfx

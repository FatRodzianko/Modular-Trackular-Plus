// SPDX-License-Identifier: MIT
//
// Synth FX's slot settings (SynthFx.h): the file and knobs of each part's two slots, and the
// project's synth_fx.bin. Main loop only. No heap.
//
// synth_fx.bin, version 1, 584 bytes, little-endian:
//   0  "PSFX"
//   4  the version (1), the parts (3), the slots per part (2), the knobs per slot (12)
//   8  for each part, FX1 then FX2: the plugin's file name (48 bytes, ended by a 0 and zeros
//      after it; empty for none), then its twelve knobs (floats; NaN for the plugin's default)
// A file that is missing, damaged or of another version reads as every slot empty. A bad file
// name empties its slot, a knob that isn't finite reads as NaN, and a plugin in both slots of a
// part stays in FX1 only.

#ifdef FEATURE_SYNTH

#include "SynthFx.h"
#include "SynthFxPlugins.h"

#include "config.h"
#include "fileManagerDefs.h"

#include <cr_section_macros.h>
#include <cstdio>
#include <cstring>

namespace synthfx
{

__NOINIT(EXTERNAL_RAM) Slot slots[kParts][kSlots]; // loadFromWorkspace sets every slot

namespace
{

constexpr char kMagic[4] = { 'P', 'S', 'F', 'X' };
constexpr uint8_t kVersion = 1;
constexpr size_t kHeaderSize = 8;
constexpr size_t kSlotBytes = kFileSize + 4 * kKnobs;
constexpr size_t kFileBytes = kHeaderSize + kParts * kSlots * kSlotBytes;
static_assert(kFileBytes == 584, "synth_fx.bin's size");

constexpr size_t kPathSize = kMaxFilePathLen + 1;

bool slotsSet = false;
bool loadedSince = false;
bool editedSince = false;

// Working space (main loop), not on the stack
__NOINIT(EXTERNAL_RAM) uint8_t bytes[kFileBytes];
__NOINIT(EXTERNAL_RAM) char pathA[kPathSize];
__NOINIT(EXTERNAL_RAM) char pathB[kPathSize];

bool validSlot(int part, int slot)
{
    return part >= 0 && part < kParts && slot >= 0 && slot < kSlots;
}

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

// A name in the plugins' folder: printable, no path, ending in .ptsfx, with room for its 0
bool goodFile(const char* file, size_t size)
{
    const void* end = memchr(file, 0, size);
    if (end == nullptr)
    {
        return false;
    }
    const size_t length = static_cast<size_t>(static_cast<const char*>(end) - file);
    static const char kSuffix[] = ".ptsfx";
    const size_t suffix = sizeof(kSuffix) - 1;
    if (length <= suffix || !sameFile(file + length - suffix, kSuffix))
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

void empty(Slot& s)
{
    memset(s.file, 0, sizeof s.file);
    for (float& k : s.knobs)
    {
        k = noKnob();
    }
}

void emptyAll()
{
    for (auto& part : slots)
    {
        for (Slot& s : part)
        {
            empty(s);
        }
    }
}

void setFile(Slot& s, const char* file)
{
    empty(s);
    const size_t length = strnlen(file, kFileSize - 1);
    memcpy(s.file, file, length);
}

// The file's bytes into slots: false (and every slot empty) if they aren't a version 1 file
bool fromBytes(const uint8_t* data, size_t size)
{
    emptyAll();
    if (size != kFileBytes || memcmp(data, kMagic, sizeof kMagic) != 0 || data[4] != kVersion ||
        data[5] != kParts || data[6] != kSlots || data[7] != kKnobs)
    {
        return false;
    }
    for (int part = 0; part < kParts; part++)
    {
        for (int slot = 0; slot < kSlots; slot++)
        {
            const uint8_t* p = data + kHeaderSize + (part * kSlots + slot) * kSlotBytes;
            const char* file = reinterpret_cast<const char*>(p);
            if (!goodFile(file, kFileSize) || (slot == 1 && sameFile(file, slots[part][0].file)))
            {
                continue; // a bad name, or the plugin FX1 has: an empty slot
            }
            Slot& s = slots[part][slot];
            setFile(s, file);
            for (size_t k = 0; k < kKnobs; k++)
            {
                float f;
                memcpy(&f, p + kFileSize + 4 * k, sizeof f);
                s.knobs[k] = finite(f) ? f : noKnob();
            }
        }
    }
    return true;
}

void toBytes(uint8_t* data)
{
    memcpy(data, kMagic, sizeof kMagic);
    data[4] = kVersion;
    data[5] = kParts;
    data[6] = kSlots;
    data[7] = kKnobs;
    for (int part = 0; part < kParts; part++)
    {
        for (int slot = 0; slot < kSlots; slot++)
        {
            uint8_t* p = data + kHeaderSize + (part * kSlots + slot) * kSlotBytes;
            const Slot& s = slots[part][slot];
            memset(p, 0, kFileSize);
            memcpy(p, s.file, strnlen(s.file, kFileSize - 1));
            for (size_t k = 0; k < kKnobs; k++)
            {
                const float f = finite(s.knobs[k]) ? s.knobs[k] : noKnob();
                memcpy(p + kFileSize + 4 * k, &f, sizeof f);
            }
        }
    }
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
        emptyAll();
    }
    slotsSet = true;
    editedSince = false;
    loadedSince = true;
}

void initSlots()
{
    if (!slotsSet)
    {
        emptyAll();
        slotsSet = true;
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

void clearSlot(int part, int slot)
{
    if (validSlot(part, slot))
    {
        empty(slots[part][slot]);
    }
}

void setSlotFile(int part, int slot, const char* file)
{
    if (!validSlot(part, slot))
    {
        return;
    }
    if (file == nullptr || !goodFile(file, strnlen(file, kFileSize - 1) + 1))
    {
        empty(slots[part][slot]);
        return;
    }
    setFile(slots[part][slot], file);
}

bool usedByOtherSlot(int part, int slot, const char* file)
{
    if (!validSlot(part, slot) || file == nullptr || file[0] == 0)
    {
        return false;
    }
    return sameFile(slots[part][1 - slot].file, file);
}

} // namespace synthfx

#endif // FEATURE_SYNTH

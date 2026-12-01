// Modular-Trackular mods. SPDX-License-Identifier: MIT

#include "slicethru.h"

#if MT_HAS_SLICETHRU

#include "modsProject.h"

#include <cstdio>
#include <cstring>

#ifndef MT_HOST_TEST
#include "fileManager.h"
#include "mtStructs.h"
#endif

namespace mods
{
namespace slicethru
{

namespace
{

constexpr char kSideFileName[] = "slicethru.bin";
constexpr uint32_t kMagicV2 = 0x32535442u; // "BTS2"
constexpr uint32_t kMagicV1 = 0x31535442u; // "BTS1"
constexpr size_t kSizeV2 = 24;
constexpr size_t kSizeV1 = 16;

uint32_t get32(const uint8_t* b)
{
    return static_cast<uint32_t>(b[0]) | static_cast<uint32_t>(b[1]) << 8 |
           static_cast<uint32_t>(b[2]) << 16 | static_cast<uint32_t>(b[3]) << 24;
}

void put32(uint8_t* b, uint32_t v)
{
    b[0] = static_cast<uint8_t>(v);
    b[1] = static_cast<uint8_t>(v >> 8);
    b[2] = static_cast<uint8_t>(v >> 16);
    b[3] = static_cast<uint8_t>(v >> 24);
}

uint32_t fnv1a(const uint8_t* bytes, size_t count)
{
    uint32_t hash = 2166136261u;
    for (size_t i = 0; i < count; i++)
    {
        hash = (hash ^ bytes[i]) * 16777619u;
    }
    return hash;
}

uint32_t pending[2] = { 0, 0 }; // main loop only

} // namespace

volatile uint32_t loopMask[2] = { 0, 0 };

bool fromRecord(const uint8_t* data, uint16_t length, Masks* masks)
{
    *masks = Masks{};
    if (data == nullptr || length != kRecordSize)
    {
        return false;
    }
    Masks m;
    m.loop[0] = get32(data);
    m.loop[1] = get32(data + 4);
    m.pendingThru[0] = get32(data + 8);
    m.pendingThru[1] = get32(data + 12);
    if ((m.loop[1] & ~kHighMask) != 0 || (m.pendingThru[1] & ~kHighMask) != 0)
    {
        return false;
    }
    *masks = m;
    return true;
}

void toRecord(const Masks& masks, uint8_t* data)
{
    put32(data, masks.loop[0]);
    put32(data + 4, masks.loop[1] & kHighMask);
    put32(data + 8, masks.pendingThru[0]);
    put32(data + 12, masks.pendingThru[1] & kHighMask);
}

bool parseSideFile(const uint8_t* file, size_t size, uint32_t thru[2], uint32_t loop[2])
{
    thru[0] = thru[1] = loop[0] = loop[1] = 0;
    const bool v2 = size == kSizeV2 && get32(file) == kMagicV2 && get32(file + 20) == fnv1a(file + 4, 16) &&
                    (get32(file + 16) & ~kHighMask) == 0;
    const bool v1 = size == kSizeV1 && get32(file) == kMagicV1 && get32(file + 12) == fnv1a(file + 4, 8);
    if (!(v1 || v2) || (get32(file + 8) & ~kHighMask) != 0)
    {
        return false;
    }
    thru[0] = get32(file + 4);
    thru[1] = get32(file + 8);
    loop[0] = v2 ? get32(file + 12) & thru[0] : 0; // Loop only with Thru
    loop[1] = v2 ? get32(file + 16) & thru[1] : 0;
    return true;
}

void load(const Store& store)
{
    uint16_t length = 0;
    const uint8_t* data = store.find(kRecord, nullptr, &length);
    Masks m;
    fromRecord(data, length, &m);
    loopMask[0] = m.loop[0];
    loopMask[1] = m.loop[1];
    pending[0] = m.pendingThru[0];
    pending[1] = m.pendingThru[1];
}

bool store(Store& target)
{
    Masks m;
    m.loop[0] = loopMask[0];
    m.loop[1] = loopMask[1];
    m.pendingThru[0] = pending[0];
    m.pendingThru[1] = pending[1];
    uint8_t data[kRecordSize];
    toRecord(m, data);
    return target.put(kRecord, kRecordVersion, data, kRecordSize);
}

bool importSideFile(FileIo& io, const char* projectFolder, Store& store)
{
    char path[project::kPathSize];
    const int n = snprintf(path, sizeof(path), "%s/%s", projectFolder, kSideFileName);
    if (n <= 0 || static_cast<size_t>(n) >= sizeof(path))
    {
        return false;
    }

    uint8_t file[kSizeV2];
    const size_t size = io.read(path, file, sizeof(file));
    Masks m;
    if (size == FileIo::kReadFailed || size > sizeof(file) ||
        !parseSideFile(file, size, m.pendingThru, m.loop))
    {
        return false;
    }
    if ((m.pendingThru[0] | m.pendingThru[1]) == 0)
    {
        return false; // nothing to bring over
    }
    uint8_t data[kRecordSize];
    toRecord(m, data);
    return store.put(kRecord, kRecordVersion, data, kRecordSize) && (m.loop[0] | m.loop[1]) != 0;
}

const uint32_t* pendingThru()
{
    return pending;
}

void clearPendingThru()
{
    pending[0] = pending[1] = 0;
}

bool setLoop(size_t instr, bool on)
{
    if (instr >= kInstruments || loopOn(instr) == on)
    {
        return false;
    }
    const size_t w = instr >> 5;
    const uint32_t b = 1u << (instr & 31);
    loopMask[w] = on ? (loopMask[w] | b) : (loopMask[w] & ~b); // one word store
    return true;
}

#ifndef MT_HOST_TEST

void apply()
{
    if ((pending[0] | pending[1]) == 0)
    {
        return;
    }
    for (size_t i = 0; i < kInstruments; i++)
    {
        if (bit(pending, i) && mtProject.instrument[i].isActive &&
            mtProject.instrument[i].playMode == playModeBeatSlice &&
            mtProject.instrument[i].slicePlayThru == 0)
        {
            mtProject.instrument[i].slicePlayThru = 1;
            newFileManager.setInstrumentStructChanged(static_cast<uint8_t>(i));
        }
    }
    clearPendingThru();
    slicethruChanged();
}

#else

void apply()
{
    clearPendingThru(); // no instruments on the host
}

#endif // MT_HOST_TEST

} // namespace slicethru
} // namespace mods

#endif // MT_HAS_SLICETHRU

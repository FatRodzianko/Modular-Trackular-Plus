// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// Host tests for Slice Loop (slicethru): the record, 1.2.0's slicethru.bin and its import, the Loop
// mask's edits, and which notes loop (docs/mt/SLICETHRU_PORT_PLAN.md). Build and run with
// `make -C core/mods/tests`.

#include "modsProject.h"
#include "slicethru.h"

#include <cstdint>
#include <cstdio>
#include <map>
#include <string>
#include <vector>

using namespace mods;
using namespace mods::slicethru;

namespace
{

int failures = 0;
int checks = 0;

void check(bool condition, const std::string& name)
{
    checks++;
    if (!condition)
    {
        failures++;
        printf("FAIL %s\n", name.c_str());
    }
}

class FakeIo : public FileIo
{
  public:
    size_t read(const char* path, uint8_t* buffer, size_t capacity) override
    {
        auto it = files.find(path);
        if (it == files.end())
        {
            return kReadFailed;
        }
        for (size_t i = 0; i < it->second.size() && i < capacity; i++)
        {
            buffer[i] = it->second[i];
        }
        return it->second.size();
    }
    bool write(const char* path, const uint8_t* data, size_t length) override
    {
        files[path] = std::vector<uint8_t>(data, data + length);
        return true;
    }
    void remove(const char* path) override { files.erase(path); }
    void makeDir(const char*) override {}

    std::map<std::string, std::vector<uint8_t>> files;
};

void put32(std::vector<uint8_t>& f, uint32_t v)
{
    for (int i = 0; i < 4; i++)
    {
        f.push_back(static_cast<uint8_t>(v >> (8 * i)));
    }
}

uint32_t fnv(const std::vector<uint8_t>& f, size_t from, size_t count)
{
    uint32_t h = 2166136261u;
    for (size_t i = from; i < from + count; i++)
    {
        h = (h ^ f[i]) * 16777619u;
    }
    return h;
}

std::vector<uint8_t> bts2(uint32_t t0, uint32_t t1, uint32_t l0, uint32_t l1)
{
    std::vector<uint8_t> f = { 'B', 'T', 'S', '2' };
    put32(f, t0);
    put32(f, t1);
    put32(f, l0);
    put32(f, l1);
    put32(f, fnv(f, 4, 16));
    return f;
}

std::vector<uint8_t> bts1(uint32_t t0, uint32_t t1)
{
    std::vector<uint8_t> f = { 'B', 'T', 'S', '1' };
    put32(f, t0);
    put32(f, t1);
    put32(f, fnv(f, 4, 8));
    return f;
}

// slicethru.bin files a 1.2.0 unit with the MT patch saved: Thru on instruments 10, 11 and 12 with
// Loop on 11 and 12, and Thru and Loop on instrument 0.
const std::vector<uint8_t> kSavedOn120a = { 0x42, 0x54, 0x53, 0x32, 0x00, 0x1c, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
                                            0x00, 0x18, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x99, 0x2a, 0x3a, 0xd8 };
const std::vector<uint8_t> kSavedOn120b = { 0x42, 0x54, 0x53, 0x32, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
                                            0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xe5, 0xf5, 0x6e, 0x92 };

const char kFolder[] = "/Projects/Song";
const char kPath[] = "/Projects/Song/slicethru.bin";

void reset()
{
    loopMask[0] = 0;
    loopMask[1] = 0;
    clearPendingThru();
}

void testIds()
{
    check(static_cast<int>(Mod::slicethru) == 10 && kRecord == 11, "mod 10, record 11");
    check(kRecordSize == 16, "record of 16 bytes");
}

void testParse()
{
    uint32_t thru[2], loop[2];
    check(parseSideFile(kSavedOn120a.data(), kSavedOn120a.size(), thru, loop), "a 1.2.0 unit's file parses");
    check(thru[0] == 0x1c00 && thru[1] == 0 && loop[0] == 0x1800 && loop[1] == 0, "its masks");
    check(bts2(0x1c00, 0, 0x1800, 0) == kSavedOn120a, "the test's layout is the one 1.2.0 wrote");
    check(parseSideFile(kSavedOn120b.data(), kSavedOn120b.size(), thru, loop) && thru[0] == 1 && loop[0] == 1,
          "the other unit file: instrument 0");

    auto f = bts2(0x5, 0, 0x6, 0);
    check(parseSideFile(f.data(), f.size(), thru, loop) && thru[0] == 5 && loop[0] == 4,
          "Loop without Thru is dropped");
    f = bts2(0, 0x8000, 0, 0x8000);
    check(parseSideFile(f.data(), f.size(), thru, loop) && thru[1] == 0x8000 && loop[1] == 0x8000,
          "instrument 47 (bit 15 of the high word)");
    f = bts2(0, 0x10000, 0, 0);
    check(!parseSideFile(f.data(), f.size(), thru, loop), "Thru past 47 refused");
    f = bts2(0, 0x10000, 0, 0x10000);
    check(!parseSideFile(f.data(), f.size(), thru, loop), "Loop past 47 refused");
    f = bts1(0x3, 0x1);
    check(parseSideFile(f.data(), f.size(), thru, loop) && thru[0] == 3 && thru[1] == 1 && loop[0] == 0 && loop[1] == 0,
          "BTS1: Thru, no Loop");
    f = kSavedOn120a;
    f[22] ^= 1;
    check(!parseSideFile(f.data(), f.size(), thru, loop), "a bad checksum refused");
    f = kSavedOn120a;
    f[3] = '3';
    check(!parseSideFile(f.data(), f.size(), thru, loop), "another magic refused");
    f = bts1(1, 0);
    f[3] = '2';
    check(!parseSideFile(f.data(), f.size(), thru, loop), "BTS2's magic at BTS1's size refused");
    f = kSavedOn120a;
    f.pop_back();
    check(!parseSideFile(f.data(), f.size(), thru, loop), "a short file refused");
}

void testRecord()
{
    Masks m;
    m.loop[0] = 0x80000001u;
    m.loop[1] = 0x8001u;
    m.pendingThru[0] = 0x10u;
    m.pendingThru[1] = 0x2u;
    uint8_t data[kRecordSize];
    toRecord(m, data);
    Masks back;
    check(fromRecord(data, kRecordSize, &back), "a record reads back");
    check(back.loop[0] == m.loop[0] && back.loop[1] == m.loop[1] && back.pendingThru[0] == m.pendingThru[0] &&
            back.pendingThru[1] == m.pendingThru[1],
          "the same masks");
    check(data[0] == 0x01 && data[3] == 0x80 && data[4] == 0x01 && data[5] == 0x80, "little-endian");
    check(!fromRecord(data, kRecordSize - 1, &back) && back.loop[0] == 0, "a short record: none");
    data[6] = 1;
    check(!fromRecord(data, kRecordSize, &back) && back.loop[0] == 0, "bits past 47: none");
    check(!fromRecord(nullptr, 0, &back), "no record: none");
}

void testStoreAndLoad()
{
    reset();
    uint8_t buffer[256];
    Store st(buffer, sizeof(buffer), "TEST");
    st.clear();

    load(st);
    check(loopMask[0] == 0 && loopMask[1] == 0, "no record: no Loop");

    check(setLoop(3, true) && loopOn(3), "Loop on slot 3");
    check(!setLoop(3, true), "on again: no change");
    check(setLoop(47, true) && loopOn(47) && loopMask[1] == 0x8000, "slot 47");
    check(!setLoop(48, true) && !loopOn(48), "slot 48 is none");
    check(slicethru::store(st), "stored");

    reset();
    load(st);
    check(loopOn(3) && loopOn(47) && !loopOn(4), "loaded back");
    check(setLoop(3, false) && !loopOn(3), "Loop off");

    uint8_t bad[kRecordSize] = { 0 };
    bad[7] = 0xFF;
    st.put(kRecord, kRecordVersion, bad, kRecordSize);
    load(st);
    check(loopMask[0] == 0 && loopMask[1] == 0, "a damaged record: no Loop");
    reset();
}

void testImport()
{
    reset();
    FakeIo io;
    uint8_t buffer[256];
    Store st(buffer, sizeof(buffer), "TEST");
    st.clear();

    check(!importSideFile(io, kFolder, st) && st.empty(), "no side file: nothing");

    io.files[kPath] = kSavedOn120a;
    check(importSideFile(io, kFolder, st), "a file with Loop: the mod goes On");
    load(st);
    check(loopOn(11) && loopOn(12) && !loopOn(10), "Loop bits");
    check(pendingThru()[0] == 0x1c00 && pendingThru()[1] == 0, "Thru waits for the instruments");

    st.clear();
    reset();
    io.files[kPath] = bts2(0x6, 0, 0, 0);
    check(!importSideFile(io, kFolder, st), "Thru only: the mod stays Off");
    check(!st.empty(), "but the record holds the Thru to apply");
    load(st);
    check(pendingThru()[0] == 6 && loopMask[0] == 0, "pending Thru, no Loop");

    st.clear();
    reset();
    io.files[kPath] = bts2(0, 0, 0, 0);
    check(!importSideFile(io, kFolder, st) && st.empty(), "nothing set: no record");

    io.files[kPath] = bts1(0x1, 0);
    check(!importSideFile(io, kFolder, st) && !st.empty(), "BTS1: Thru only");

    st.clear();
    auto broken = kSavedOn120a;
    broken[10] ^= 1;
    io.files[kPath] = broken;
    check(!importSideFile(io, kFolder, st) && st.empty(), "a damaged file: nothing");
    io.files[kPath] = std::vector<uint8_t>(40, 0);
    check(!importSideFile(io, kFolder, st) && st.empty(), "a long file: nothing");

    std::string longFolder(project::kPathSize, 'a');
    check(!importSideFile(io, longFolder.c_str(), st), "a path too long: nothing");
    reset();
}

void testNoteLoops()
{
    check(noteLoops(true, true, true, true, true, false), "all set: loops");
    check(!noteLoops(false, true, true, true, true, false), "mod Off: plays as CE");
    check(!noteLoops(true, false, true, true, true, false), "no Loop bit");
    check(!noteLoops(true, true, false, true, true, false), "Play Thru off");
    check(!noteLoops(true, true, true, false, true, false), "not a slice mode");
    check(!noteLoops(true, true, true, true, false, false), "the note ends before the sample's end");
    check(!noteLoops(true, true, true, true, true, true), "reverse plays once");
}

} // namespace

int main()
{
    testIds();
    testParse();
    testRecord();
    testStoreAndLoad();
    testImport();
    testNoteLoops();
    printf("%d checks, %d failures\n", checks, failures);
    return failures == 0 ? 0 : 1;
}

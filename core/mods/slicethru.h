// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// slicethru (Slice Loop): with Loop on, a Slice or Beat Slice note with CE's Play Thru plays from
// its slice to the end of the sample, then loops the whole sample, from its first frame, until the
// note ends. Reverse plays once. Loop is one bit per instrument slot in the project's mods.bin;
// Play Thru stays CE's own field in the instrument. Loop On turns Play Thru On, and Play Thru Off
// turns Loop Off. Design: docs/mt/SLICETHRU_PORT_PLAN.md.
//
// A looping note plays with CE's own Forward Loop render, its loop the whole sample (play_memory).
// Off: every note plays as CE.

#ifndef MODS_SLICETHRU_H_
#define MODS_SLICETHRU_H_

#include "mods.h"

#if MT_HAS_SLICETHRU

#include "modsFileIo.h"
#include "modsStore.h"

#include <cstddef>
#include <cstdint>

namespace mods
{
namespace slicethru
{

constexpr uint8_t kRecord = static_cast<uint8_t>(Mod::slicethru) + 1;
constexpr uint8_t kRecordVersion = 1;
constexpr size_t kInstruments = 48; // CE's kSampleInstrumentsCount
constexpr uint32_t kHighMask = 0x0000FFFFu; // instruments 32 to 47 in the second word

// The record, 16 bytes, little-endian: the Loop mask (two words), then the instruments whose Play
// Thru a 1.2.0 import still has to set (two words). Bits 48 to 63 are zero.
constexpr uint16_t kRecordSize = 16;

struct Masks
{
    uint32_t loop[2] = { 0, 0 };
    uint32_t pendingThru[2] = { 0, 0 };
};

inline bool bit(const uint32_t* mask, size_t instr)
{
    return instr < kInstruments && (mask[instr >> 5] >> (instr & 31) & 1u) != 0;
}

inline void setBit(uint32_t* mask, size_t instr, bool on)
{
    if (instr >= kInstruments)
    {
        return;
    }
    const uint32_t b = 1u << (instr & 31);
    mask[instr >> 5] = on ? (mask[instr >> 5] | b) : (mask[instr >> 5] & ~b);
}

// The record's bytes into masks: false (masks empty) for a wrong length or bits past 47.
bool fromRecord(const uint8_t* data, uint16_t length, Masks* masks);
void toRecord(const Masks& masks, uint8_t* data);

// 1.2.0's slicethru.bin: "BTS2" (24 bytes: magic, Thru mask, Loop mask, FNV-1a of the masks) or
// "BTS1" (16 bytes: magic, Thru mask, FNV-1a; no Loop). False for anything else, or bits past 47.
// Loop without Thru is dropped, as 1.2.0 did.
bool parseSideFile(const uint8_t* file, size_t size, uint32_t thru[2], uint32_t loop[2]);

// The Loop mask the audio interrupt reads (DTCM): written only by the main loop, one word at a time.
extern volatile uint32_t loopMask[2];

inline bool loopOn(size_t instr)
{
    return instr < kInstruments && (loopMask[instr >> 5] >> (instr & 31) & 1u) != 0;
}

// Whether a slice note loops: the mod On, the slot's Loop bit, Play Thru on, Slice or Beat Slice,
// the note's end the sample's end (Play Thru, or the last slice), and not reverse.
inline bool noteLoops(bool modOn, bool loopBit, bool playThru, bool sliceMode, bool endIsSampleEnd,
                      bool reverse)
{
    return modOn && loopBit && playThru && sliceMode && endIsSampleEnd && !reverse;
}

// The project's record into the masks (none if it has no record or a damaged one).
void load(const Store& store);

// The masks into store's record. False if it doesn't fit.
bool store(Store& target);

// A project from stock 1.2.0: its slicethru.bin into store's record, Thru as pending. True if a
// Loop bit is set, so the project starts with the mod On.
bool importSideFile(FileIo& io, const char* projectFolder, Store& store);

// The instruments a 1.2.0 import still has to give Play Thru, and clearing them.
const uint32_t* pendingThru();
void clearPendingThru();

// The main loop's edits of a slot's Loop bit. True if it changed.
bool setLoop(size_t instr, bool on);

// Workspace loaded, after load (main loop): a pending import's Play Thru onto its Beat Slice
// instruments, then the pending mask cleared and stored.
void apply();

} // namespace slicethru
} // namespace mods

#endif // MT_HAS_SLICETHRU

#endif /* MODS_SLICETHRU_H_ */

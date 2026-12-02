// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// legato: a Glide FX (G, any value) on a MIDI or synth note plays it legato. The sequencer sends
// the new note's note-on before the track's old note's note-off, so a mono synth set to legato or
// fingered portamento slides into it or keeps its envelopes going. Synth parts do the same with
// their Glide Mode (Legato, Legato O.) and the Synth SDK's isLegatoStep. G's value isn't used, and
// no CC is sent (the user's choice, 2026-10-22). CE does nothing with G on MIDI and synth notes;
// on sample notes G is CE's glide, which the mod leaves alone.
//
// The order stays CE's (note-off, then note-on) unless all of these hold:
// - the new step has a note and G in FX1 or FX2;
// - the old note is still sounding (its gate hasn't ended it, nor an OFF step);
// - both notes are on MIDI instruments, or both on the same synth instrument;
// - neither note has Chord or Arp;
// - the new note doesn't have the old one's pitch on its channel ("on 60, off 60" would end it).
//
// Hook: Sequencer::play_microStep, which runs in the audio interrupt. The old note is kept in a
// local there between the two calls, so the mod has no state and nothing goes in mods.bin.

#ifndef MODS_LEGATO_H_
#define MODS_LEGATO_H_

#include "mods.h"

#if MT_HAS_LEGATO

#include <cstdint>

namespace mods
{
namespace legato
{

// The registry gives every mod a mods.bin record id; Legato keeps nothing there.
constexpr uint8_t kRecord = static_cast<uint8_t>(Mod::legato) + 1;
constexpr uint8_t kRecordVersion = 0;

enum class Kind : uint8_t
{
    other, // a sample instrument, or no instrument
    midi,
    synth,
};

// What the rule needs from a step: the sequencer fills it in.
struct Note
{
    int16_t note;    // a pitch (0-127), or CE's empty / note-off values (negative)
    uint8_t instrument;
    uint8_t channel; // MIDI channel, or the synth part's
    Kind kind;
    bool glide;      // G in FX1 or FX2
    bool chord;      // Chord or Arp in FX1 or FX2
};

// At the old note's note-off, just before a new note plays: whether to keep the old note
// sounding until after the new note-on. `sounding`: the old note hasn't ended yet.
constexpr bool holds(const Note& next, const Note& old, bool sounding)
{
    return sounding && next.glide && next.note >= 0 && old.note >= 0 && next.kind != Kind::other &&
           next.kind == old.kind && (next.kind == Kind::midi || next.instrument == old.instrument) &&
           !next.chord && !old.chord;
}

// Just before the new note-on, for a kept note: whether the note-off now goes after it. Random
// note, Random instrument and the track's transpose may have changed the step since `holds`.
// False: the note-off goes first, as in CE.
constexpr bool sendsAfter(const Note& next, const Note& old)
{
    return holds(next, old, true) && !(next.note == old.note && next.channel == old.channel);
}

} // namespace legato
} // namespace mods

#endif // MT_HAS_LEGATO

#endif // MODS_LEGATO_H_

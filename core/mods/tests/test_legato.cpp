// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// Host tests for the legato mod's rule: when a G note keeps the old note sounding, and when its
// note-off still goes first. CE's own sequencer, with the hook, is tested in
// tools/emu/test_legato.py. Build and run with `make -C core/mods/tests`.

#include "legato.h"

#include <cstdio>
#include <string>

using namespace mods::legato;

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

constexpr int16_t kEmpty = -1;   // CE's STEP_NOTE_EMPTY
constexpr int16_t kNoteOff = -2; // one of CE's note-off values

// A MIDI note on channel `ch` (CE's instruments 48-63), a synth note on part `part`.
Note midi(int16_t note, uint8_t ch, bool glide = false, bool chord = false)
{
    return Note{ note, static_cast<uint8_t>(47 + ch), ch, Kind::midi, glide, chord };
}

Note synth(int16_t note, uint8_t part, bool glide = false, bool chord = false)
{
    return Note{ note, static_cast<uint8_t>(63 + part), part, Kind::synth, glide, chord };
}

Note sample(int16_t note, uint8_t instrument, bool glide = false)
{
    return Note{ note, instrument, 0, Kind::other, glide, false };
}

void testHolds()
{
    check(holds(midi(62, 1, true), midi(60, 1), true), "MIDI G after a sounding MIDI note");
    check(holds(midi(62, 2, true), midi(60, 1), true), "MIDI on another channel");
    check(holds(synth(62, 1, true), synth(60, 1), true), "synth G after the same part");
    check(holds(midi(60, 1, true), midi(60, 1), true), "same pitch is held here, sendsAfter decides");

    check(!holds(midi(62, 1, false), midi(60, 1), true), "no G: CE's order");
    check(!holds(midi(62, 1, true), midi(60, 1), false), "old note ended (gate, OFF)");
    check(!holds(Note{ kEmpty, 48, 1, Kind::midi, true, false }, midi(60, 1), true), "no note on the G step");
    check(!holds(midi(62, 1, true), Note{ kNoteOff, 48, 1, Kind::midi, false, false }, true),
          "old step was a note-off");
    check(!holds(synth(62, 2, true), synth(60, 1), true), "another synth part");
    check(!holds(synth(62, 1, true), midi(60, 1), true), "synth after MIDI");
    check(!holds(midi(62, 1, true), synth(60, 1), true), "MIDI after synth");
    check(!holds(sample(62, 3, true), sample(60, 3), true), "samples: G is CE's glide");
    check(!holds(midi(62, 1, true), sample(60, 3), true), "MIDI after a sample");
    check(!holds(sample(62, 3, true), midi(60, 1), true), "sample after MIDI");
    check(!holds(midi(62, 1, true, true), midi(60, 1), true), "Chord or Arp on the new note");
    check(!holds(midi(62, 1, true), midi(60, 1, false, true), true), "Chord or Arp on the old note");
    check(!holds(synth(62, 1, true, true), synth(60, 1), true), "synth Chord or Arp");
}

void testSendsAfter()
{
    check(sendsAfter(midi(62, 1, true), midi(60, 1)), "other pitch: note-off after");
    check(sendsAfter(midi(60, 2, true), midi(60, 1)), "same pitch, other channel: after");
    check(sendsAfter(synth(62, 1, true), synth(60, 1)), "synth other pitch: after");
    check(!sendsAfter(midi(60, 1, true), midi(60, 1)), "same pitch and channel: first");
    check(!sendsAfter(synth(60, 1, true), synth(60, 1)), "synth same pitch: first");
    // Random instrument may turn the step into another kind between the two calls
    check(!sendsAfter(sample(62, 3, true), midi(60, 1)), "now a sample: first");
    check(!sendsAfter(synth(62, 1, true), midi(60, 1)), "now a synth: first");
    check(!sendsAfter(synth(62, 2, true), synth(60, 1)), "now another part: first");
}

void testRecord()
{
    check(kRecord == static_cast<uint8_t>(mods::Mod::legato) + 1, "record is id + 1");
    check(static_cast<int>(mods::Mod::legato) == 8, "legato keeps the 1.2.0 web patcher's id 8");
}

} // namespace

int main()
{
    testHolds();
    testSendsAfter();
    testRecord();
    printf("%d checks, %d failures\n", checks, failures);
    return failures ? 1 : 0;
}

// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// Host tests for Arp Fill's rules (arpfill.h): the fill against vectors from the plan's model
// (tools/docs/arpfill_model.py, written by tools/docs/arpfill_vectors.py), CE's Micro-move and
// Gate Length formulas, the ready-made lists, Add and Delete, the record and the library files.
// Build and run with `make -C core/mods/tests`.

#include "arpfill.h"
#include "modsStore.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>

#include "arpfill_vectors.inc"

using namespace mods;
using namespace mods::arpfill;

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

// ---- the model's vectors -----------------------------------------------------------------------

void testVectors()
{
    const int16_t* p = kVectors;
    int n = 0;
    int bad = 0;
    while (*p != -32768)
    {
        Settings s;
        s.root = static_cast<uint8_t>(*p++);
        s.scale = static_cast<uint8_t>(*p++);
        s.octaves = static_cast<uint8_t>(*p++);
        s.order = static_cast<uint8_t>(*p++);
        s.time = static_cast<uint8_t>(*p++);
        s.gate = static_cast<uint8_t>(*p++);
        s.velocity = static_cast<uint8_t>(*p++);
        s.place = static_cast<uint8_t>(*p++);
        s.seed = static_cast<uint16_t>(*p++);
        s.rests = static_cast<uint8_t>(*p++);
        uint8_t bar = static_cast<uint8_t>(*p++);
        uint8_t length = static_cast<uint8_t>(*p++);
        s.chordCount = static_cast<uint8_t>(*p++);
        for (uint8_t c = 0; c < s.chordCount; c++)
        {
            s.chord[c].degree = static_cast<uint8_t>(*p++);
            s.chord[c].type = static_cast<uint8_t>(*p++);
            s.chord[c].inversion = static_cast<uint8_t>(*p++);
            s.chord[c].steps = static_cast<uint8_t>(*p++);
            s.chord[c].order = static_cast<uint8_t>(*p++);
            s.chord[c].start = static_cast<uint8_t>(*p++);
        }
        s.rhythmLength = static_cast<uint8_t>(*p++);
        for (uint8_t i = 0; i < s.rhythmLength; i++)
        {
            s.level[i] = static_cast<uint8_t>(*p++);
        }
        for (uint8_t i = 0; i < s.rhythmLength; i++)
        {
            s.instrument[i] = static_cast<uint8_t>(*p++);
        }
        Written want[kMaxSteps];
        int16_t count = *p++;
        for (int16_t i = 0; i < count; i++)
        {
            int16_t step = *p++;
            want[step].note = static_cast<int8_t>(*p++);
            want[step].micromove = static_cast<int8_t>(*p++);
            want[step].volume = static_cast<int8_t>(*p++);
            want[step].gate = static_cast<int8_t>(*p++);
            want[step].instrument = *p++;
        }
        Written got[kMaxSteps];
        fill(s, length, bar, got);
        for (uint8_t i = 0; i < length; i++)
        {
            const Written& a = got[i];
            const Written& b = want[i];
            if (a.note != b.note || a.micromove != b.micromove || a.volume != b.volume || a.gate != b.gate ||
                a.instrument != b.instrument)
            {
                if (bad < 5)
                {
                    printf("  vector %d step %d: got note %d m %d V %d q %d i %d, model note %d m %d V %d q %d i %d\n",
                           n, i, a.note, a.micromove, a.volume, a.gate, a.instrument, b.note, b.micromove,
                           b.volume, b.gate, b.instrument);
                }
                bad++;
                break;
            }
        }
        n++;
    }
    check(n == 300, "300 vectors read");
    check(bad == 0, "every vector writes what the model writes (" + std::to_string(bad) + " differ)");
}

// ---- CE's formulas -----------------------------------------------------------------------------

void testFormulas()
{
    bool ok = true;
    for (uint8_t want = 1; want <= 47; want++)
    {
        int8_t m = micromoveFor(want);
        int got = 1 + (m + 1) * 47 / 100; // CE: map(m + 1, 0, 100, 1, 48)
        int before = m > 0 ? 1 + m * 47 / 100 : 0;
        ok = ok && got >= want && got - want <= 1 && before < want;
    }
    check(ok, "Micro-move: each delay 1-47 by the smallest m, within 1 microstep");
    check(micromoveFor(0) == -1, "Micro-move: no delay is no m");
    ok = true;
    for (uint8_t want = 0; want <= 47; want++)
    {
        uint8_t v = gateFxFor(want);
        int got = v * 47 / 100; // CE: mapClamped(v, 0, 100, 0, 47)
        ok = ok && got >= want && got - want <= 1 && (v == 0 || (v - 1) * 47 / 100 < want);
    }
    check(ok, "Gate Length: each length 0-47 by the smallest value, within 1 microstep");
    check(gateFxFor(24) == 52, "Gate 50% at 1/16 is q 52");
}

// ---- times, names and lists --------------------------------------------------------------------

void testTimes()
{
    Interval i = interval(0, 16);
    check(i.num == 1 && i.den == 1, "1/16 is a step");
    i = interval(1, 16);
    check(i.num == 4 && i.den == 3, "1/12 is 4/3 steps");
    i = interval(9, 16);
    check(i.num == 6 && i.den == 1, "3/8 is 6 steps");
    i = interval(kDivisions + 4, 16);
    check(i.num == 16 && i.den == 5, "5/bar is 16/5 steps at a 16-step bar");
    i = interval(kDivisions + 4, 12);
    check(i.num == 12 && i.den == 5, "5/bar is 12/5 steps at a 12-step bar");
    check(timeAvailable(kDivisions + 15, 16) && !timeAvailable(kDivisions + 15, 12) &&
            timeAvailable(kDivisions + 11, 12),
          "N/bar only up to the bar's steps");
    bool atLeastAStep = true;
    for (uint8_t bar = 1; bar <= kMaxBarLength; bar++)
    {
        for (uint8_t t = 0; t < kTimes; t++)
        {
            if (timeAvailable(t, bar))
            {
                Interval iv = interval(t, bar);
                atLeastAStep = atLeastAStep && iv.num >= iv.den;
            }
        }
    }
    check(atLeastAStep, "every Time that can be used is at least a step: one note a step");
    check(strcmp(timeName(5, false), "3/16") == 0 && strcmp(timeName(5, true), "1/8D") == 0, "3/16 is 1/8D");
    check(strcmp(timeName(9, false), "3/8") == 0 && strcmp(timeName(9, true), "1/4D") == 0, "3/8 is 1/4D");
    check(strcmp(timeName(7, true), "5/16") == 0, "5/16 has no note name");
    check(strcmp(timeName(kDivisions + 4, true), "5/bar") == 0, "5/bar either way");
    check(strcmp(typeName(0), "Triad") == 0 && strcmp(typeName(kScaleTypes + 4), " 47") == 0,
          "type names: scale types, then CE's chord names by value");
    check(strcmp(orderName(0), "Same") == 0 && strcmp(orderName(1 + orderRandom), "Random") == 0,
          "a chord's order names");
}

void testPresets()
{
    Settings s;
    loadProgression(s, 2, 16); // 1-5-6-4
    check(s.chordCount == 4 && s.chord[1].degree == 5 && s.chord[3].steps == 16 && s.chords == 2,
          "1-5-6-4: four chords of a bar");
    loadProgression(s, 12, 12); // Canon at a 12-step bar
    check(s.chordCount == 8 && s.chord[0].steps == 6, "Canon: half a bar each");
    loadProgression(s, 13, 32); // Blues 12 at a 32-step bar: 4 bars is 128
    check(s.chordCount == 7 && s.chord[0].steps == 128 && s.chord[0].type == 1, "Blues 12: 4 bars, capped at 128");
    check(strcmp(progressionName(0), "Custom") == 0 && strcmp(progressionName(13), "Blues 12") == 0,
          "progression names");
    loadRhythm(s, 12); // Euclid 7
    const uint8_t euclid7[] = { 100, 0, 0, 100, 0, 100, 0, 100, 0, 0, 100, 0, 100, 0, 100, 0 };
    check(s.rhythmLength == 16 && memcmp(s.level, euclid7, 16) == 0, "Euclid 7");
    loadRhythm(s, 2); // Accent 4
    check(s.rhythmLength == 4 && s.level[0] == 100 && s.level[1] == 60, "Accent 4");
    loadRhythm(s, 6); // Dotted
    check(s.rhythmLength == 3 && s.level[1] == kTie, "Dotted has a tie");
}

void testAddDelete()
{
    Settings s;
    loadProgression(s, 2, 16);
    s.chord[1].order = 1 + orderDown;
    check(addChord(s, 1) && s.chordCount == 5 && s.chord[2].degree == 5 && s.chord[2].order == 1 + orderDown &&
            s.chord[3].degree == 6 && s.chords == kCustom,
          "Add: a copy after it, the rest move up, Chords is Custom");
    check(deleteChord(s, 0) && s.chordCount == 4 && s.chord[0].degree == 5, "Delete: the rest move down");
    while (s.chordCount < kMaxChords)
    {
        addChord(s, 0);
    }
    check(!addChord(s, 0) && s.chordCount == kMaxChords, "Add at 8 chords does nothing");
    while (s.chordCount > 1)
    {
        deleteChord(s, 0);
    }
    check(!deleteChord(s, 0) && s.chordCount == 1, "Delete leaves at least 1 chord");
}

// ---- the record and the files ------------------------------------------------------------------

void testRecord()
{
    Settings s;
    loadProgression(s, 9, 16);
    loadRhythm(s, 7);
    s.instrument[2] = 5;
    s.chord[3].order = 3;
    s.chord[3].start = 2;
    s.barLength = 12;
    s.seed = 0xBEEF;
    s.rests = restsMove;
    s.chords = kSavedProgression;
    strcpy(s.chordsName, "A verse of thirty-two characters");
    strcpy(s.rhythmName, "Funk 1");
    uint8_t buffer[kRecordSize];
    check(encode(s, buffer) == kRecordSize, "the record's size");
    Settings d;
    check(decode(buffer, kRecordSize, d), "the record decodes");
    uint8_t again[kRecordSize];
    encode(d, again);
    check(memcmp(buffer, again, kRecordSize) == 0, "the record round trip");
    check(d.rests == restsMove, "Rests and ties round trip");
    check(kRecordSize == 193 && kRecordSizeV2 == 161 && kRecordSizeV1 == 160, "the three records' sizes");
    check(strcmp(d.chordsName, "A verse of thirty-two characters") == 0 && strcmp(d.rhythmName, "Funk 1") == 0,
          "names of up to 32 characters round trip");
    // the records with 16-character names, as arpfill-diag12 and before wrote them
    uint8_t old[kRecordSizeV2] = {};
    memcpy(old, buffer, kRecordNamesAt);
    memcpy(old + kRecordNamesAt, "Sixteen letters.", kOldNameLength);
    memcpy(old + kRecordNamesAt + kOldNameLength, "Funk 1", 6);
    old[kRecordSizeV2 - 1] = restsMove;
    check(decode(old, kRecordSizeV2, d) && d.rests == restsMove && d.seed == 0xBEEF &&
            strcmp(d.chordsName, "Sixteen letters.") == 0 && strcmp(d.rhythmName, "Funk 1") == 0,
          "a record with 16-character names reads whole");
    check(decode(old, kRecordSizeV1, d) && d.rests == restsMute && d.seed == 0xBEEF &&
            strcmp(d.chordsName, "Sixteen letters.") == 0 && strcmp(d.rhythmName, "Funk 1") == 0,
          "a record from before Rests and ties: the rest read, Mute note");
    check(!decode(old, kRecordSizeV1 - 1, d) && !decode(buffer, kRecordSize - 1, d), "a short record is refused");
    buffer[kRecordSize - 1] = 7;
    check(decode(buffer, kRecordSize, d) && d.rests == restsMute, "Rests and ties out of range: Mute note");
    buffer[kRecordSize - 1] = restsMove;
    buffer[0] = 200;   // root out of range
    buffer[5] = 99;    // time out of range
    decode(buffer, kRecordSize, d);
    check(d.root == 48 && d.time == 0, "values out of range clamp");

    // through mods.bin
    static uint8_t image[4096];
    Store store(image, sizeof(image), "MTM1");
    setProjectKey(62, 2); // D, Major
    settings = Settings{};
    load(store);
    check(settings.root == 50 && settings.scale == 2, "no record: the project's key, in octave 4");
    settings = s;
    check(storeIfEdited(store), "stored when edited");
    check(!storeIfEdited(store), "not stored again when unchanged");
    settings = Settings{};
    load(store);
    encode(settings, again);
    encode(s, buffer);
    check(memcmp(buffer, again, kRecordSize) == 0, "load gives back what was stored");
}

// The user page's example: C E G up, 16 steps at 1/16, rhythm x - x x x _ - x x - x _ _ - x x
void testRests()
{
    Settings s;
    s.root = 48;   // C4
    s.scale = 2;   // Major
    s.gate = kHold;
    const uint8_t levels[16] = { 100, kRest, 100, 100, 100, kTie, kRest, 100, 100, kRest, 100, kTie, kTie, kRest, 100, 100 };
    s.rhythmLength = 16;
    memcpy(s.level, levels, 16);
    Written out[16];
    auto notes = [&](const char* name, const int8_t* want) {
        fill(s, 16, 16, out);
        bool same = true;
        for (uint8_t i = 0; i < 16; i++)
        {
            same = same && out[i].note == want[i];
        }
        check(same, name);
    };
    const int8_t C = 48, E = 52, G = 55, x = kNoteEmpty;
    const int8_t mute[16] = { C, x, G, C, E, x, x, E, G, x, E, x, x, x, G, C };
    const int8_t move[16] = { C, x, E, G, C, x, x, E, G, x, C, x, x, x, E, G };
    notes("Mute note: a rest or tie uses up its note", mute);
    s.rests = restsMove;
    notes("Move note: the next note that plays takes it", move);
}

void testFiles()
{
    Settings s;
    loadProgression(s, 8, 16);
    s.chord[2].start = 1;
    uint8_t file[kChordsFileSize];
    check(encodeChords(s, file) == kChordsFileSize, "a progression file's size");
    Settings d;
    check(decodeChords(file, kChordsFileSize, d) && d.chordCount == 4 && d.chord[2].start == 1 &&
            d.chord[1].degree == 6,
          "a progression file round trip");
    file[0] = 'X';
    check(!decodeChords(file, kChordsFileSize, d), "a wrong magic is refused");
    check(!decodeChords(file, kChordsFileSize - 1, d), "a short file is refused");

    loadRhythm(s, 9);
    s.instrument[0] = 3;
    uint8_t rfile[kRhythmFileSize];
    check(encodeRhythm(s, rfile) == kRhythmFileSize, "a rhythm file's size");
    check(decodeRhythm(rfile, kRhythmFileSize, d) && d.rhythmLength == 16 && d.instrument[0] == 3,
          "a rhythm file round trip");
    rfile[4] = 9;
    check(!decodeRhythm(rfile, kRhythmFileSize, d), "an unknown version is refused");

    check(validName("Verse") && validName("Chorus A") && validName("a-b_c 1") && validName("A.B") &&
            validName("me@home") && validName("1+1") && validName(" lead") &&
            validName("12345678901234567890123456789012"),
          "names that work: what CE's keyboard types, up to 32 characters");
    check(!validName("") && !validName("  ") && !validName("a/b") && !validName("a:b") && !validName("a*") &&
            !validName("123456789012345678901234567890123"),
          "names that don't: empty, only spaces, characters a file name can't have, 33 characters");
}

// ---- rules worth a direct look -----------------------------------------------------------------

void testCases()
{
    // The user's example: G B D in its 2nd inversion (VII of A minor), Down, from its 2nd note
    Settings s;
    s.root = 45;
    s.scale = 1;
    s.chordCount = 1;
    s.chord[0] = Chord{ 7, 0, 2, 16, 1 + orderDown, 1 };
    s.gate = kHold;
    Written w[kMaxSteps];
    fill(s, 4, 16, w);
    check(w[0].note == 55 && w[1].note == 50 && w[2].note == 59 && w[3].note == 55,
          "Down from the 2nd note: G4 D4 B4 G4");

    // 5/bar on 16 steps: steps 0, 3, 6, 9, 12 with m -, 19, 38, 59, 78 (the plan's 6.2)
    s = Settings{};
    s.time = kDivisions + 4;
    s.gate = kHold;
    fill(s, 16, 16, w);
    check(w[0].micromove == -1 && w[3].micromove == 19 && w[6].micromove == 38 && w[9].micromove == 59 &&
            w[12].micromove == 78,
          "5/bar: the plan's steps and m");

    // Chords of 16, 8, 8, 32 fill 64 steps; the progression starts again after
    s = Settings{};
    s.chordCount = 4;
    s.chord[0] = Chord{ 1, 0, 0, 16 };
    s.chord[1] = Chord{ 2, 0, 0, 8 };
    s.chord[2] = Chord{ 3, 0, 0, 8 };
    s.chord[3] = Chord{ 4, 0, 0, 32 };
    s.gate = kHold;
    fill(s, 128, 16, w);
    check(w[0].note == 48 && w[16].note == 50 && w[24].note == 51 && w[32].note == 53 && w[64].note == 48,
          "Steps per chord, and the progression repeats");

    // A rest and a tie use up their note
    s = Settings{};
    s.rhythmLength = 4;
    s.level[0] = 100;
    s.level[1] = kRest;
    s.level[2] = kTie;
    s.level[3] = 100;
    s.gate = 100;
    fill(s, 4, 16, w);
    check(w[0].note == 48 && w[1].note == kNoteOff && w[2].note == kNoteEmpty && w[3].note == 48,
          "rests and ties use up their note: the 4th slot plays the 4th note of the cycle");
}

void testNames()
{
    char name[12];
    auto numeral = [&](uint8_t scale, uint8_t degree, uint8_t type) {
        Chord c;
        c.degree = degree;
        c.type = type;
        degreeName(48, scale, c, name, sizeof(name));
        return std::string(name);
    };
    check(numeral(2, 1, 0) == "I" && numeral(2, 2, 0) == "ii" && numeral(2, 7, 0) == "viio",
          "numerals: Major's I, ii and viio");
    check(numeral(2, 5, 1) == "V7" && numeral(1, 3, 0) == "III" && numeral(1, 2, 0) == "iio",
          "numerals: V7 in Major, III and iio in Minor");
    check(numeral(2, 1, kScaleTypes) == "I", "numerals: CE's shapes add nothing");

    uint8_t buffer[64];
    Store cfg(buffer, sizeof(buffer), "MTC1");
    cfg.clear();
    check(readTimeNames(cfg) == 0, "Time names: Fractions with no record");
    writeTimeNames(cfg, 1);
    check(readTimeNames(cfg) == 1, "Time names: Triplet, dotted kept");
    check(kBarLengthTexts[0] == std::string("Metronome") && kBarLengthTexts[64] == std::string("64"),
          "Bar length's list: Metronome, 1 to 64");
}

} // namespace

int main()
{
    testVectors();
    testFormulas();
    testTimes();
    testPresets();
    testAddDelete();
    testRecord();
    testRests();
    testFiles();
    testCases();
    testNames();
    printf("%d checks, %d failed\n", checks, failures);
    return failures == 0 ? 0 : 1;
}

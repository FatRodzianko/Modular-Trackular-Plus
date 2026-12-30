// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// Host tests for TR T0T's rules (trtot.h): the fill against vectors from the plan's model
// (tools/docs/trtot_model.py, written by tools/docs/trtot_vectors.py), the Steps page's keys, the kit's
// defaults, the ready-made beats, the record and the library files. Build and run with
// `make -C core/mods/tests`.

#include "../../AudioEngine/ConstantValues/ampLogarythmicValues.h"
#include "modsStore.h"
#include "trtot.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "trtot_vectors.inc"

using namespace mods;
using namespace mods::trtot;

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

bool sameSettings(const Settings& a, const Settings& b);

// ---- the model's vectors -----------------------------------------------------------------------

struct Hit
{
    uint8_t track;
    uint8_t step;
    Written w;
};

struct Sink
{
    std::vector<Hit> hits;
    uint16_t cleared = 0;
    bool clearedFirst = true;
};

void clearTrack(void* ctx, uint8_t track)
{
    Sink& sink = *static_cast<Sink*>(ctx);
    sink.cleared = static_cast<uint16_t>(sink.cleared | 1u << track);
}

void writeStep(void* ctx, uint8_t track, uint8_t step, const Written& w)
{
    Sink& sink = *static_cast<Sink*>(ctx);
    sink.clearedFirst = sink.clearedFirst && ((sink.cleared >> track) & 1);
    sink.hits.push_back({ track, step, w });
}

void testVectors()
{
    const int16_t* p = kVectors;
    int n = 0;
    int bad = 0;
    while (*p != -32768)
    {
        Settings s;
        setDefaults(s);
        Instrument inst[kInstruments] = {};
        s.speed = static_cast<uint8_t>(*p++);
        s.layout = static_cast<uint8_t>(*p++);
        const uint8_t firstTrack = static_cast<uint8_t>(*p++);
        const uint8_t middleC = static_cast<uint8_t>(*p++);
        s.sampleAccent = static_cast<uint8_t>(*p++);
        s.humanizeSeed = static_cast<uint8_t>(*p++);
        uint8_t region[kTracks];
        for (uint8_t& r : region)
        {
            r = static_cast<uint8_t>(*p++);
        }
        for (uint8_t r = 0; r < kRows; r++)
        {
            Row& row = s.row[r];
            row.name = static_cast<uint8_t>(*p++);
            row.instrument = static_cast<uint8_t>(*p++);
            Instrument a = { static_cast<uint8_t>(p[0]), static_cast<uint8_t>(p[1]), p[2] != 0,
                             static_cast<uint8_t>(p[3]), static_cast<uint8_t>(p[4]) };
            p += 5;
            if (row.instrument)
            {
                inst[row.instrument - 1] = a;
            }
            row.sound = static_cast<uint8_t>(*p++);
            row.track = static_cast<uint8_t>(*p++);
            row.length = static_cast<uint8_t>(*p++);
            s.humanize[r] = static_cast<uint8_t>(*p++);
            row.accentInstrument = static_cast<uint8_t>(*p++);
            Instrument b = { static_cast<uint8_t>(p[0]), static_cast<uint8_t>(p[1]), p[2] != 0,
                             static_cast<uint8_t>(p[3]), static_cast<uint8_t>(p[4]) };
            p += 5;
            if (row.accentInstrument)
            {
                inst[row.accentInstrument - 1] = b;
            }
            row.accentSound = static_cast<uint8_t>(*p++);
            for (uint8_t i = 0; i < row.length; i++)
            {
                s.step[r][i] = static_cast<uint8_t>(*p++);
            }
            for (uint8_t i = 0; i < row.length; i++)
            {
                setAccent(s, r, i, *p++ != 0);
            }
            const int16_t fxCount = *p++;
            for (int16_t f = 0; f < fxCount; f++)
            {
                const uint8_t i = static_cast<uint8_t>(*p++);
                for (uint8_t& b : s.fx[r][i])
                {
                    b = static_cast<uint8_t>(*p++);
                }
            }
        }
        Placement pl;
        place(s, inst, firstTrack, pl);
        bool ok = true;
        for (uint8_t r = 0; r < kRows; r++)
        {
            ok = ok && pl.status[r] == p[r] && pl.track[r] == p[kRows + r];
        }
        p += 2 * kRows;
        const uint16_t leftOutWant = static_cast<uint16_t>(*p++);
        const uint16_t maskWant = static_cast<uint16_t>(p[0] | p[1] << 8);
        p += 2;
        Sink sink;
        uint16_t leftOut = 0;
        RowTracks on;
        memset(&on, 0xFF, sizeof(on));
        const uint16_t mask = fill(s, inst, middleC, firstTrack, region, clearTrack, writeStep, &sink, leftOut, 0, false, &on);
        for (uint8_t r = 0; r < kRows; r++, p += 2)
        {
            ok = ok && on.tracks[r] == static_cast<uint16_t>(p[0] | p[1] << 8);
        }
        ok = ok && on.leftOut == *p++;
        ok = ok && mask == maskWant && leftOut == leftOutWant && sink.cleared == mask && sink.clearedFirst;
        // The model's are by track, then step; the fill's in time order
        std::vector<Hit> got = sink.hits;
        std::sort(got.begin(), got.end(),
                  [](const Hit& a, const Hit& b) { return a.track != b.track ? a.track < b.track : a.step < b.step; });
        const int16_t count = *p++;
        ok = ok && static_cast<size_t>(count) == got.size();
        for (int16_t i = 0; i < count; i++)
        {
            if (ok && static_cast<size_t>(i) < got.size())
            {
                const Hit& h = got[static_cast<size_t>(i)];
                ok = h.track == p[0] && h.step == p[1] && h.w.note == p[2] && h.w.instrument == p[3] &&
                     h.w.volume == p[4] && h.w.micromove == p[5] && h.w.fx[0] == p[6] && h.w.fx[1] == p[7] &&
                     h.w.fx[2] == p[8] && h.w.fx[3] == p[9];
            }
            p += 10;
        }
        // Silent rows: the same tracks and places, a note-off for each of their hits, or nothing
        const uint8_t silent = static_cast<uint8_t>(n * 37);
        RowTracks offsOn;
        Sink offs;
        Sink none;
        ok = ok && fill(s, inst, middleC, firstTrack, region, clearTrack, writeStep, &offs, leftOut, silent, true, &offsOn) == mask;
        ok = ok && memcmp(offsOn.tracks, on.tracks, sizeof(on.tracks)) == 0 && offsOn.leftOut == on.leftOut;
        ok = ok && fill(s, inst, middleC, firstTrack, region, clearTrack, writeStep, &none, leftOut, silent) == mask;
        ok = ok && offs.hits.size() == sink.hits.size() && offs.cleared == mask && none.cleared == mask;
        size_t kept = 0;
        for (size_t i = 0; ok && i < offs.hits.size(); i++)
        {
            const Hit& h = offs.hits[i];
            const Hit& was = sink.hits[i];
            ok = h.track == was.track && h.step == was.step && h.w.micromove == was.w.micromove;
            if (h.w.note == kNoteOff)
            {
                ok = ok && silent != 0 && h.w.instrument == -1 && h.w.volume == -1 && h.w.fx[0] == 0 && h.w.fx[2] == 0;
                continue;
            }
            ok = ok && memcmp(&h.w, &was.w, sizeof(h.w)) == 0 && kept < none.hits.size() &&
                 memcmp(&h.w, &none.hits[kept].w, sizeof(h.w)) == 0 && h.step == none.hits[kept].step;
            kept++;
        }
        ok = ok && kept == none.hits.size();
        if (!ok && bad++ < 5)
        {
            printf("vector %d differs from the model\n", n);
        }
        n++;
    }
    check(bad == 0, "the fill matches the model's " + std::to_string(n) + " vectors");
}

// ---- Humanize (the plan's 4.9) ------------------------------------------------------------------

// The microstep a hit starts on, from the region's first step: as Sequencer::play_microStep maps m
int startOf(const Hit& h)
{
    return h.step * 48 + (h.w.micromove < 0 ? 0 : 1 + (h.w.micromove + 1) * 47 / 100);
}

std::vector<Hit> filled(const Settings& s, const Instrument* inst, const uint8_t* region, uint16_t& leftOut)
{
    Sink sink;
    fill(s, inst, 2, 0, region, clearTrack, writeStep, &sink, leftOut);
    return sink.hits;
}

void testHumanizeFill()
{
    Instrument inst[kInstruments] = {};
    inst[64] = { kindPerc, 0, false, 0, 0 };
    uint8_t region[kTracks];
    memset(region, 64, sizeof(region));
    static Settings s;
    int early = 0;
    int onTime = 0;
    int late = 0;
    int most = 0;
    bool same = true;
    bool near = true;
    bool inside = true;
    bool apart = true;
    bool all = true;
    bool notFewer = true;
    for (uint8_t beat = 1; beat <= kBeats; beat++)
    {
        for (uint8_t layout = 0; layout < kLayouts; layout++)
        {
            setDefaults(s);
            loadBeat(s, beat);
            s.layout = layout;
            for (uint8_t r = 0; r < kRows; r++)
            {
                s.row[r].instrument = 65;
                s.row[r].sound = static_cast<uint8_t>(60 + r); // a note a row, to tell them apart
            }
            uint16_t left0 = 0;
            const std::vector<Hit> before = filled(s, inst, region, left0);
            s.humanizeSeed = 77;
            uint16_t left1 = 0;
            const std::vector<Hit> zero = filled(s, inst, region, left1);
            same = same && zero.size() == before.size() && left0 == left1;
            for (size_t i = 0; same && i < zero.size(); i++)
            {
                same = zero[i].track == before[i].track && zero[i].step == before[i].step &&
                       memcmp(&zero[i].w, &before[i].w, sizeof(Written)) == 0;
            }
            memset(s.humanize, 20, kRows);
            const std::vector<Hit> moved = filled(s, inst, region, left1);
            const std::vector<Hit> again = filled(s, inst, region, left1);
            all = all && moved.size() == before.size() && left0 == left1 && again.size() == moved.size();
            notFewer = notFewer && moved.size() >= before.size();
            uint32_t taken[kTracks][2] = {};
            for (size_t i = 0; all && i < moved.size(); i++) // both in the beat's order, row by row
            {
                const Hit& h = moved[i];
                const int by = startOf(h) - startOf(before[i]);
                all = h.w.note == before[i].w.note && h.w.volume == before[i].w.volume && startOf(again[i]) == startOf(h);
                near = near && by >= -humanizeReach(20) && by <= humanizeReach(20);
                inside = inside && startOf(h) >= 0 && h.step < 64;
                apart = apart && !(taken[h.track][h.step / 32] >> (h.step % 32) & 1);
                taken[h.track][h.step / 32] |= 1u << (h.step % 32);
                most = layout == layoutFewest && h.track + 1 > most ? h.track + 1 : most;
                if (layout == layoutOwn)
                {
                    (by < 0 ? early : by > 0 ? late : onTime)++;
                }
            }
        }
    }
    check(same, "Humanize 0 %: the 34 beats fill as without it, whatever the seed");
    check(all && notFewer, "at 20 % every hit of the 34 beats is there, in its order, and the same seed gives the same fill");
    check(near, "  none further than 20 %: 10 microsteps");
    check(inside, "  none before the first step or past the last");
    check(apart, "  no two on one step of a track");
    check(early > 0 && late > 0 && most <= 6,
          "  early " + std::to_string(early) + ", on time " + std::to_string(onTime) + ", late " + std::to_string(late) +
              "; Fewest needs " + std::to_string(most) + " tracks");

    // where nothing holds a hit, early is as likely as late, and each distance too
    int counts[21] = {};
    int n = 0;
    for (int seed = 1; seed < 256; seed++)
    {
        setDefaults(s);
        s.row[0].instrument = 65;
        s.humanize[0] = 20;
        s.humanizeSeed = static_cast<uint8_t>(seed);
        for (uint8_t i = 2; i < 16; i = static_cast<uint8_t>(i + 2))
        {
            s.step[0][i] = 100;
        }
        uint16_t left = 0;
        for (const Hit& h : filled(s, inst, region, left))
        {
            const int by = startOf(h) - (startOf(h) + 24) / 48 * 48; // hits are 2 steps apart
            counts[by + 10]++;
            n++;
        }
    }
    bool even = true;
    int before = 0;
    int after = 0;
    for (int i = 0; i < 21; i++)
    {
        even = even && counts[i] > n / 21 * 8 / 10 && counts[i] < n / 21 * 12 / 10;
        (i < 10 ? before : after) += i == 10 ? 0 : counts[i];
    }
    check(even && std::abs(before - after) * 100 < 3 * n,
          "free hits: every microstep from -10 to +10 about as often, early " + std::to_string(before) + ", late " +
              std::to_string(after));

    // an FX that starts with its step holds its hit; the others move with it
    const auto moves = [&](uint8_t instrument, uint8_t fx, uint8_t offset) {
        inst[0] = { kindNote, 0, true, 50, 0 };
        inst[48] = { kindMidi, 0, false, 127, offset };
        int away = 0;
        for (int seed = 1; seed < 60; seed++)
        {
            setDefaults(s);
            s.row[0].instrument = instrument;
            s.humanize[0] = 100;
            s.humanizeSeed = static_cast<uint8_t>(seed);
            s.step[0][8] = 100;
            s.fx[0][8][seed % 2 * 2] = fx;
            uint16_t left = 0;
            const Hit h = filled(s, inst, region, left)[0];
            away += startOf(h) != 8 * 48;
        }
        return away;
    };
    std::string wrong;
    for (uint8_t fx = 0; fx < 45; fx++)
    {
        const bool always = fx == 1 || fx == 2 || fx == 3 || (fx >= 8 && fx <= 13) || fx == 15 || fx == 17 || fx == 34 || fx == 37;
        const bool synth = fx >= 30 && fx <= 32;
        for (const uint8_t instrument : { uint8_t{ 1 }, uint8_t{ 49 }, uint8_t{ 65 } })
        {
            const bool stays = always || (synth && instrument == 65);
            const int away = moves(instrument, fx, 0);
            if (stays ? away != 0 : away < 50)
            {
                wrong += " " + std::to_string(fx) + " on " + std::to_string(instrument);
            }
        }
    }
    check(wrong.empty(), "the FX that hold a hit, on a sample, MIDI and a synth" + wrong);
    check(midiOffset(0) == 0 && midiOffset(1) == 1 && midiOffset(100) == 46, "CE's Offset in microsteps");
    bool within = true;
    for (uint8_t offset = 1; offset <= 100; offset++)
    {
        inst[48] = { kindMidi, 0, false, 127, midiOffset(offset) };
        for (int seed = 1; seed < 256; seed++)
        {
            setDefaults(s);
            s.row[0].instrument = 49;
            s.humanize[0] = 60;
            s.humanizeSeed = static_cast<uint8_t>(seed);
            s.step[0][8] = 100;
            uint16_t left = 0;
            const Hit h = filled(s, inst, region, left)[0];
            within = within && startOf(h) - h.step * 48 + midiOffset(offset) < 48;
        }
    }
    check(within, "with any MIDI Offset the note still starts in the step it's written in");
}

void testHumanizeSet()
{
    static Settings s;
    uint8_t own[kRows];
    const auto is = [&](std::initializer_list<int> want) {
        uint8_t r = 0;
        for (const int w : want)
        {
            if (s.humanize[r++] != w)
            {
                return false;
            }
        }
        return true;
    };
    setDefaults(s);
    takeOwnHumanize(s, own);
    check(highestHumanize(s) == 0 && s.humanizeSeed == 0, "a new project: every row at 0 %, no seed");
    setAllHumanize(s, own, 20, 9);
    check(is({ 20, 20, 20, 20, 20, 20, 20, 20 }) && s.humanizeSeed == 9, "All to 20 % sets every row, and takes the seed");
    setRowHumanize(s, own, 0, 0, 33);
    setAllHumanize(s, own, 30, 33);
    check(is({ 0, 30, 30, 30, 30, 30, 30, 30 }) && s.humanizeSeed == 9, "KD at 0 % stays there when All goes on to 30 %; the seed too");
    setRowHumanize(s, own, 1, 10, 33);
    setAllHumanize(s, own, 5, 33);
    check(is({ 0, 5, 5, 5, 5, 5, 5, 5 }), "All down to 5 %: no row over it");
    setAllHumanize(s, own, 40, 33);
    check(is({ 0, 10, 40, 40, 40, 40, 40, 40 }), "and up again: SN has its 10 % back");
    setRowHumanize(s, own, 7, 60, 33);
    check(highestHumanize(s) == 60, "a row over the rest is All's");
    setAllHumanize(s, own, 70, 33);
    check(is({ 0, 10, 40, 40, 40, 40, 40, 70 }), "and the only one that follows it then");
    setAllHumanize(s, own, 255, 33);
    check(s.humanize[7] == 100, "100 % at most");
    setAllHumanize(s, own, 0, 33);
    check(highestHumanize(s) == 0 && s.humanizeSeed == 0, "all at 0 %: no seed");
    setAllHumanize(s, own, 1, 0);
    check(s.humanizeSeed == 1, "over 0 % again: another seed, never 0");
    check(humanizeReach(0) == 0 && humanizeReach(1) == 1 && humanizeReach(10) == 5 && humanizeReach(20) == 10 &&
              humanizeReach(100) == 47,
          "the reach: 1 % is a microstep, 10 % 5, 20 % 10, 100 % 47");
}

void testHumanizeStore()
{
    static uint8_t image[2][16384];
    static uint8_t with[kRecordMax];
    static uint8_t without[kRecordMax];
    Store store(image[0], sizeof(image[0]), "MTP1");
    store.clear();
    init();
    settings().row[0].instrument = 65;
    storeIfEdited(store);
    const size_t plain = store.payloadSize();
    const size_t n0 = encode(settings(), without);
    uint8_t own[kRows];
    takeOwnHumanize(settings(), own);
    setAllHumanize(settings(), own, 20, 200);
    setRowHumanize(settings(), own, 3, 100, 1);
    const size_t n1 = encode(settings(), with);
    check(n0 == n1 && memcmp(with, without, n0) == 0, "TR T0T's own record is the same bytes with Humanize");
    check(storeIfEdited(store) && store.payloadSize() == plain + 13 && !storeIfEdited(store), "Humanize's is 13 bytes, written once");
    uint8_t version = 0;
    uint16_t length = 0;
    const uint8_t* kept = store.find(kRecord, &version, &length);
    check(version == 1 && length == n0 && memcmp(kept, without, n0) == 0, "and the kit and beat's stays version 1");
    static Settings saved;
    saved = settings();
    init();
    load(store);
    check(sameSettings(settings(), saved), "both load back");
    check(!storeIfEdited(store), "an opened project isn't an edited one");

    // The file read back whole, as a power-on does
    Store file(image[1], sizeof(image[1]), "MTP1");
    const size_t size = store.finalize();
    memcpy(file.image(), store.image(), size);
    check(file.validate(size), "the file is valid");
    load(file);
    check(sameSettings(settings(), saved), "and loads the same");

    setAllHumanize(settings(), own, 0, 1);
    check(storeIfEdited(store) && store.find(kHumanizeRecord, nullptr, nullptr) == nullptr && store.payloadSize() == plain,
          "every row at 0 %: its record is taken out");
    check(!storeIfEdited(store), "once");

    // Records this build can't read: 0 %, the kit and the beat as they are, and the record stays
    const uint8_t good[kHumanizeSize] = { 10, 0, 0, 0, 0, 0, 0, 0, 5 };
    uint8_t tooMuch[kHumanizeSize] = { 101, 0, 0, 0, 0, 0, 0, 0, 5 };
    const struct
    {
        uint8_t version;
        const uint8_t* data;
        uint16_t length;
        const char* what;
    } records[] = { { 2, good, 9, "a newer version" }, { 1, good, 8, "a short one" }, { 1, tooMuch, 9, "101 %" } };
    for (const auto& record : records)
    {
        store.put(kHumanizeRecord, record.version, record.data, record.length);
        setAllHumanize(settings(), own, 50, 1);
        load(store);
        check(highestHumanize(settings()) == 0 && settings().humanizeSeed == 0 && settings().row[0].instrument == 65,
              std::string(record.what) + ": 0 % on every row, the kit kept");
    }
    store.put(kHumanizeRecord, 2, good, 9);
    load(store);
    check(!storeIfEdited(store) && store.find(kHumanizeRecord, &version, nullptr) != nullptr && version == 2,
          "a newer version's record is left alone");
    takeOwnHumanize(settings(), own);
    setAllHumanize(settings(), own, 10, 4);
    storeIfEdited(store);
    check(store.find(kHumanizeRecord, &version, nullptr) != nullptr && version == 1, "until this project sets it");

    // Another project without the record: nothing of the last one's stays
    Store empty(image[1], sizeof(image[1]), "MTP1");
    empty.clear();
    load(empty);
    check(highestHumanize(settings()) == 0 && settings().humanizeSeed == 0 && !storeIfEdited(empty), "a project without it: 0 %");

    // a kit or a beat loaded, a ready-made one picked: the percentages stay, and none is in the files
    static uint8_t buffer[kRecordMax];
    setAllHumanize(settings(), own, 30, 7);
    const size_t kit = encodeKit(settings(), buffer);
    check(decodeKit(buffer, kit, settings()) && highestHumanize(settings()) == 30, "a kit leaves them");
    const size_t beat = encodeBeat(settings(), buffer);
    check(decodeBeat(buffer, beat, settings()) && highestHumanize(settings()) == 30, "a saved beat too");
    loadBeat(settings(), 3);
    check(highestHumanize(settings()) == 30 && settings().humanizeSeed == 7, "and a ready-made one");
}

// ---- the grid's keys ---------------------------------------------------------------------------

void testKeys()
{
    Settings s;
    setDefaults(s);
    s.row[0].velocity = 70;
    noteKey(s, 0, 3);
    check(s.step[0][3] == 70 && !accentAt(s, 0, 3), "Note: a hit at the row's velocity");
    noteKey(s, 0, 3);
    check(s.step[0][3] == 100 && accentAt(s, 0, 3) && s.row[0].velocity == 70, "Note again: an accent, at 100");
    noteKey(s, 0, 3);
    check(s.step[0][3] == 0 && !accentAt(s, 0, 3), "Note a third time: nothing");
    noteKey(s, 0, 3);
    muteKey(s, 0, 3);
    check(s.step[0][3] == (70 | kMuted) && !hasHits(s, 0), "Shift + Note mutes; a muted hit isn't a hit");
    noteKey(s, 0, 3);
    check(s.step[0][3] == 70, "Note on a muted hit unmutes it");
    muteKey(s, 0, 4);
    check(s.step[0][4] == 0, "Shift + Note on an empty step does nothing");
    s.fx[0][3][0] = 4;
    s.fx[0][3][1] = 50;
    setVelocity(s, 0, 3, 0);
    check(s.step[0][3] == 0 && s.fx[0][3][0] == 4, "velocity 0 takes the hit off, its FX stay");
    setVelocity(s, 0, 3, 55);
    check(s.step[0][3] == 55 && s.row[0].velocity == 55, "a velocity adds a hit and becomes the row's");
    setVelocity(s, 0, 3, kAccentVelocity);
    check(s.step[0][3] == 100 && accentAt(s, 0, 3) && velocityValue(s, 0, 3) == kAccentVelocity,
          "the value after 100: an accent");
    setVelocity(s, 0, 3, 100);
    check(s.step[0][3] == 100 && !accentAt(s, 0, 3) && velocityValue(s, 0, 3) == 100, "back down to 100: a plain hit");
    muteKey(s, 0, 3);
    setVelocity(s, 0, 3, kAccentVelocity);
    check(s.step[0][3] == (100 | kMuted) && accentAt(s, 0, 3), "an accent on a muted hit stays muted");
    muteKey(s, 0, 3);
    clearStep(s, 0, 3);
    check(s.step[0][3] == 0 && !accentAt(s, 0, 3) && !hasFx(s, 0, 3), "Delete clears hit, accent and FX");
    s.row[2].length = 100;
    check(longest(s) == 100, "the longest row");
}

// The beat's Length and Duplicate (the plan's 4.13)
void testBeatLength()
{
    Settings s;
    uint8_t own[kRows];
    setDefaults(s);
    const uint8_t lengths[kRows] = { 32, 32, 16, 12, 16, 16, 32, 32 };
    for (uint8_t r = 0; r < kRows; r++)
    {
        s.row[r].length = lengths[r];
        for (uint8_t i = 0; i < kMaxLength; i++)
        {
            s.step[r][i] = static_cast<uint8_t>(1 + (r * 31 + i) % 100);
        }
    }
    static Settings start;
    start = s;
    takeOwnLengths(s, own);
    check(own[0] == 0 && own[2] == 16 && own[3] == 12, "the longest rows follow, shorter ones have their own");

    bool ok = true;
    for (int n = 1; n <= kMaxLength; n++) // every Length, from the rows as they are after the last one
    {
        for (int down = 0; down < 2; down++)
        {
            const int to = down ? kMaxLength + 1 - n : n;
            setBeatLength(s, own, static_cast<uint8_t>(to));
            ok = ok && longest(s) == to;
            for (uint8_t r = 0; r < kRows; r++)
            {
                const int kept = lengths[r] < 32 ? lengths[r] : to;
                ok = ok && s.row[r].length == (kept < to ? kept : to);
            }
        }
    }
    check(ok, "every Length: the longest rows at it, shorter ones at their own or cut to it");
    setBeatLength(s, own, 14);
    check(s.row[2].length == 14 && s.row[3].length == 12, "32 to 14: the 16 is cut, the 12 stays");
    setBeatLength(s, own, 32);
    check(memcmp(&s, &start, sizeof(s)) == 0, "back at 32: every row and every step as it was");
    setBeatLength(s, own, 0);
    check(longest(s) == 1, "0 is 1");
    setBeatLength(s, own, 255);
    check(longest(s) == kMaxLength, "past 128 is 128");

    setBeatLength(s, own, 14);
    setRowLength(s, own, 3, 10);
    setBeatLength(s, own, 32);
    check(s.row[3].length == 10 && s.row[2].length == 16, "a row's own Length changed while another is cut: both kept");
    setRowLength(s, own, 0, 48);
    check(longest(s) == 48 && s.row[1].length == 32 && own[1] == 32 && own[0] == 0, "a row past the beat makes it longer");
    setRowLength(s, own, 3, 48);
    setBeatLength(s, own, 64);
    check(s.row[3].length == 64 && s.row[0].length == 64 && s.row[1].length == 32, "a row brought to the beat's follows it");

    s = start;
    setAccent(s, 0, 3, true);
    s.step[0][5] = 40 | kMuted;
    s.fx[0][7][0] = 4;
    s.fx[0][7][1] = 50;
    setAccent(s, 0, 32 + 6, true); // kept past the end: replaced
    s.fx[0][32 + 9][2] = 7;
    static Settings before;
    before = s;
    takeOwnLengths(s, own);
    check(canDuplicate(s) && duplicateBeat(s, own), "Duplicate at 32");
    ok = true;
    for (uint8_t r = 0; r < kRows; r++)
    {
        const bool full = lengths[r] == 32;
        ok = ok && s.row[r].length == (full ? 64 : lengths[r]);
        for (int i = 0; i < kMaxLength; i++)
        {
            const uint8_t from = static_cast<uint8_t>(full && i >= 32 && i < 64 ? i - 32 : i);
            ok = ok && s.step[r][i] == before.step[r][from] && memcmp(s.fx[r][i], before.fx[r][from], 4) == 0 &&
                 accentAt(s, r, static_cast<uint8_t>(i)) == accentAt(before, r, from);
        }
        for (int k = 0; k < 2 * kMaxLength; k++) // what the pattern plays at each step
        {
            const int a = k % before.row[r].length;
            const int b = k % s.row[r].length;
            ok = ok && s.step[r][b] == before.step[r][a];
        }
    }
    check(ok, "Duplicate: the longest rows copied whole, shorter ones as they were, and the same beat plays");
    check(own[0] == 0 && own[3] == 12, "the copied rows follow Length");
    check(duplicateBeat(s, own) && longest(s) == 128, "again: 128");
    before = s;
    check(!canDuplicate(s) && !duplicateBeat(s, own) && memcmp(&s, &before, sizeof(s)) == 0, "not past 128");
    setBeatLength(s, own, 65);
    check(!canDuplicate(s), "65 is too long");
    setBeatLength(s, own, 17);
    check(duplicateBeat(s, own) && s.row[0].length == 34 && s.row[2].length == 16 && s.step[0][17] == s.step[0][0],
          "an odd length: 17 to 34");
}

// ---- the kit -----------------------------------------------------------------------------------

void testKit()
{
    Instrument inst[kInstruments] = {};
    for (uint8_t i = 0; i < kInstruments; i++)
    {
        inst[i] = i < 48 ? Instrument{ kindNote, 0, true, 50, 0 } : i < 64 ? Instrument{ kindMidi, 0, false, 127, 0 }
                                                                         : Instrument{ kindPerc, 0, false, 0, 0 };
    }
    inst[11] = { kindBeatSlice, 6, true, 50, 0 };
    inst[12] = { kindSlice, 4, true, 50, 0 };
    Settings s;
    setDefaults(s);
    check(s.row[0].name == nameKD && s.row[7].name == nameSH && s.row[0].instrument == 0, "the default kit");
    setInstrument(s, 0, 65, inst); // S1 PERC on KD
    check(s.row[0].sound == 60 && s.row[0].accentInstrument == 65 && s.row[0].accentSound == 61,
          "KD on PERC: C5, accent C#5");
    setInstrument(s, 3, 65, inst); // RS: no accent
    check(s.row[3].sound == 71 && s.row[3].accentInstrument == 0, "RS on PERC: B5, no accent");
    setInstrument(s, 4, 49 + 9, inst); // CH on MIDI 10
    check(s.row[4].sound == 42 && s.row[4].accentInstrument == 0, "CH on MIDI: GM 42, no accent");
    setInstrument(s, 6, 12, inst); // RD on a Beat Slice sample, row 7
    check(s.row[6].sound == 5, "row 7 on a 6-slice sample: its last slice");
    setInstrument(s, 1, 12, inst);
    check(s.row[1].sound == 1, "row 2 on a Beat Slice sample: slice 2");
    s.row[1].sound = 5;
    setInstrument(s, 1, 13, inst); // the same kind of instrument? no: Slice, so the defaults again
    check(s.row[1].sound == 1, "another kind: the default slice");
    s.row[1].sound = 3;
    inst[13] = { kindSlice, 2, true, 50, 0 };
    setInstrument(s, 1, 14, inst);
    check(s.row[1].sound == 1, "the same kind with fewer slices: its last");
    setInstrument(s, 0, 66, inst); // S2 PERC: the accent moves along
    check(s.row[0].accentInstrument == 66 && s.row[0].accentSound == 61, "the accent follows its instrument");
    check(sampleRow(s.row[1], inst) && !sampleRow(s.row[0], inst), "sample rows");
    setAccentInstrument(s, 0, 20, inst);
    check(sampleRow(s.row[0], inst), "a sample accent makes it a sample row");
    setName(s, 0, nameSN, inst);
    check(s.row[0].sound == 62 && s.row[0].accentInstrument == 20, "a new Name: its sound; a sample accent stays");
    int16_t slice = 0;
    check(noteFor(inst[48], 36, 2, slice) == 36 && slice == -1, "MIDI at Middle C 2: as sent");
    check(noteFor(inst[48], 36, 0, slice) == 12, "MIDI at Middle C 0: 24 lower");
    check(noteFor(inst[11], 3, 2, slice) == 27, "Beat Slice: C2 + the slice");
    check(noteFor(inst[12], 3, 2, slice) == 60 && slice == 3, "Slice: C5 and the Slice FX");
}

// ---- the ready-made beats ----------------------------------------------------------------------

void testBeats()
{
    Settings s;
    setDefaults(s);
    loadBeat(s, 1);
    check(std::string(beatName(1)) == "House 1" && s.beat == 1, "House 1 is the first");
    check(s.step[0][0] == 100 && s.step[0][4] == 100 && s.step[0][1] == 0, "KD's four on the floor");
    check(s.step[2][4] == 100 && s.step[5][2] == 70 && s.row[1].length == 16 && !hasHits(s, 1),
          "CP and OH land on their rows; SN is empty");
    int amen = 0;
    for (uint8_t n = 1; n <= kBeats; n++)
    {
        check(beatLength(n) >= 16 && beatLength(n) <= kMaxLength, std::string(beatName(n)) + "'s length");
        if (std::string(beatName(n)) == "Amen")
        {
            amen = n;
        }
    }
    check(amen && beatLength(static_cast<uint8_t>(amen)) == 64, "Amen is 64 steps");
    check(std::string(beatName(0)) == "Custom", "0 is Custom");

    // The numbers projects keep: 1.0's beats and its saved one as they were, a new beat's own, no number twice. Two of
    // 1.0's are gone (Rock 2 and Half-time): theirs read as Custom, not as the beat that has Rock 2's name now
    static const char* const kOld[] = { "House 1", "House 2", "House 3", "Jackin", "Minimal", "Tech hse", "Detroit",
                                        "Thumping", "Disco", "Boom bap", "Hip hop", "W. Coast", "Trap 1", "Trap 2",
                                        "UK drill", "Miami", "Amen", "DnB", "Raw DnB", "Neuro", "DnB half", "UKG",
                                        "2-step", "2-step 2", "Electro", "UK broken", "Rock 1", nullptr, "Funk",
                                        nullptr, "Bossa", "Reggaeton", "Son 3-2", "Rumba" };
    bool old = beatId(0) == 0 && beatOfId(0) == 0 && beatId(kSavedBeat) == 35 && beatOfId(35) == kSavedBeat;
    for (uint8_t i = 0; i < 34; i++)
    {
        const uint8_t n = beatOfId(static_cast<uint8_t>(i + 1));
        old = old && (kOld[i] == nullptr ? n == 0 : std::string(beatName(n)) == kOld[i]);
    }
    check(old, "1.0's numbers read as the same beats");
    bool ids = true;
    for (uint8_t n = 1; n <= kSavedBeat; n++)
    {
        ids = ids && beatId(n) != 0 && beatOfId(beatId(n)) == n;
    }
    for (int id = kBeats + 4; id < 256; id++) // past the last: the beats, the saved one and the two gone
    {
        ids = ids && beatOfId(static_cast<uint8_t>(id)) == 0;
    }
    check(ids, "every beat has its own number, and one this version doesn't have is Custom");
}

uint8_t beatNamed(const char* name)
{
    for (uint8_t n = 1; n <= kBeats; n++)
    {
        if (std::string(beatName(n)) == name)
        {
            return n;
        }
    }
    return 0;
}

uint8_t rowNamed(const Settings& s, uint8_t name)
{
    uint8_t r = 0;
    while (r < kRows - 1 && s.row[r].name != name)
    {
        r++;
    }
    return r;
}

// The beats' Rolls, late hits and note lengths: in FX 2, on hits, gone with the next beat, and a Roll ended by its row's next hit on
// both layouts, on samples, a synth, MIDI and a Slice row
void testBeatFx()
{
    Settings s;
    setDefaults(s);
    loadBeat(s, beatNamed("Trap 2"));
    const uint8_t ch = rowNamed(s, nameCH);
    check(s.fx[ch][6][2] == kFxRoll && s.fx[ch][6][3] == 2 && s.fx[ch][22][2] == kFxRoll && s.step[ch][7] == 70 &&
            s.step[ch][23] == 70 && s.fx[ch][6][0] == kFxNone && !hasFx(s, ch, 7),
          "Trap 2: a Roll of 2 on steps 7 and 23, a hit after each");
    loadBeat(s, beatNamed("UK drill"));
    const uint8_t oh = rowNamed(s, nameOH);
    check(!hasFx(s, ch, 6) && s.fx[ch][15][2] == kFxRoll && s.fx[ch][15][3] == 21 && s.step[ch][15] == 40 &&
            s.step[ch][13] == 40 && s.step[oh][2] == 70 && s.step[oh][5] == 70 && s.step[oh][8] == 0 && s.step[oh][18] == 70,
          "UK drill: open hats on 3, 6 and 19, a quiet hat on 14, a rising Roll on 16; Trap 2's Rolls are gone");
    loadBeat(s, beatNamed("House 1"));
    bool none = true;
    for (uint8_t r = 0; r < kRows; r++)
    {
        for (uint8_t i = 0; i < kMaxLength; i++)
        {
            none = none && !hasFx(s, r, i);
        }
    }
    check(none, "House 1 has no FX left from the beat before");

    Instrument inst[kInstruments] = {};
    inst[0] = { kindNote, 0, true, 50, 0 };
    inst[1] = { kindSlice, 8, true, 50, 0 };
    inst[48] = { kindMidi, 0, false, 127, 0 };
    inst[64] = { kindPerc, 0, false, 0, 0 };
    uint8_t region[kTracks];
    memset(region, 128, sizeof(region));
    int withFx = 0;
    bool onHits = true;
    bool ends = true;
    bool kept = true;
    for (uint8_t beat = 1; beat <= kBeats; beat++)
    {
        for (const uint8_t instrument : { 1, 2, 49, 65 })
        {
            for (uint8_t layout = 0; layout < kLayouts; layout++)
            {
                setDefaults(s);
                for (uint8_t r = 0; r < kRows; r++)
                {
                    s.row[r].instrument = instrument;
                    s.row[r].sound = static_cast<uint8_t>(r); // a note or a slice a row, to tell them apart
                }
                loadBeat(s, beat);
                s.layout = layout;
                uint16_t left = 0;
                const std::vector<Hit> hits = filled(s, inst, region, left);
                for (uint8_t r = 0; r < kRows; r++)
                {
                    for (uint8_t i = 0; i < s.row[r].length; i++)
                    {
                        if (!hasFx(s, r, i))
                        {
                            continue;
                        }
                        withFx += instrument == 1 && layout == 0;
                        onHits = onHits && s.step[r][i] != 0;
                    }
                }
                for (const Hit& h : hits)
                {
                    if (h.w.fx[2] != kFxRoll || h.step + 1 >= 128)
                    {
                        continue;
                    }
                    bool next = false;
                    for (const Hit& g : hits)
                    {
                        next = next || (g.track == h.track && g.step == h.step + 1);
                    }
                    ends = ends && next;
                    kept = kept && (instrument != 2 || h.w.fx[0] == kFxSlice);
                }
            }
        }
    }
    check(withFx >= 30 && onHits, "the beats' FX are on hits (" + std::to_string(withFx) + ")");
    check(ends, "every Roll ends on the next step, on its own track, on both layouts");
    check(kept, "a Slice row keeps its slice in FX 1");
}

// ---- the accent's V, and its setting -----------------------------------------------------------

void testAccentVolume()
{
    const Instrument at0dB = { kindNote, 0, true, 50, 0 };
    const Instrument quiet = { kindNote, 0, true, 30, 0 };
    const Instrument loud = { kindNote, 0, true, 95, 0 };
    const Instrument silent = { kindNote, 0, true, 0, 0 };
    const Instrument synth = { kindPerc, 0, false, 0, 0 };
    const Instrument midi = { kindMidi, 0, false, 64, 0 };
    check(accentVolume(at0dB, 10) == 60, "a sample at 0 dB: V 60 by default");
    check(accentVolume(quiet, 10) == 40, "a quieter sample: 10 over its own Volume");
    check(accentVolume(loud, 10) == 100 && accentVolume(at0dB, 50) == 100, "never over 100");
    check(accentVolume(at0dB, 0) == 50, "50: as loud as the sample's other hits");
    check(accentVolume(silent, 10) == 0, "a silent sample stays silent");
    check(accentVolume(synth, 10) == 100 && accentVolume(midi, 0) == 100, "synths and MIDI: 100, whatever the setting");

    bool texts = true;
    for (uint8_t i = 0; i < kSampleAccents; i++)
    {
        char want[24];
        snprintf(want, sizeof(want), "%d (%0.02f dB)", 50 + i, static_cast<double>(20 * std::log10(ampLogValues[50 + i])));
        texts = texts && std::string(kSampleAccentTexts[i]) == want;
    }
    check(texts, "the setting's list: V and the dB CE shows for it");

    init();
    check(settings().sampleAccent == 10 && sampleAccentMenu == 10, "a new project: 60 in Config");
    sampleAccentMenu = 25; // Config's Enter
    sampleAccentChanged();
    check(settings().sampleAccent == 25, "Config sets the project's");
    static uint8_t image[2][8192];
    Store store(image[0], sizeof(image[0]), "MTP1");
    store.clear();
    check(storeIfEdited(store), "and it's saved, though nothing else is edited");
    init();
    load(store);
    check(settings().sampleAccent == 25 && sampleAccentMenu == 25, "and read back, into Config too");
    check(!storeIfEdited(store), "an opened project isn't an edited one");
    Store empty(image[1], sizeof(image[1]), "MTP1");
    empty.clear();
    load(empty);
    check(settings().sampleAccent == 10 && sampleAccentMenu == 10, "a project with no record: the default again");
}

// ---- the record and the files ------------------------------------------------------------------

void randomSettings(Settings& s, unsigned seed)
{
    srand(seed);
    setDefaults(s);
    s.beat = static_cast<uint8_t>(rand() % (kSavedBeat + 1));
    s.speed = static_cast<uint8_t>(rand() % kSpeeds);
    s.layout = static_cast<uint8_t>(rand() % kLayouts);
    s.page = static_cast<uint8_t>(rand() % 4);
    s.sampleAccent = static_cast<uint8_t>(rand() % kSampleAccents);
    snprintf(s.beatName, kNameSize, "beat %u", seed);
    snprintf(s.kitName, kNameSize, "a kit with a long name %u", seed);
    for (uint8_t r = 0; r < kRows; r++)
    {
        Row& row = s.row[r];
        row.name = static_cast<uint8_t>(rand() % kNames);
        row.instrument = static_cast<uint8_t>(rand() % (kInstruments + 1));
        row.sound = static_cast<uint8_t>(rand() % 128);
        row.track = static_cast<uint8_t>(rand() % 18);
        row.length = static_cast<uint8_t>(1 + rand() % kMaxLength);
        row.accentInstrument = static_cast<uint8_t>(rand() % (kInstruments + 1));
        row.accentSound = static_cast<uint8_t>(rand() % 128);
        row.velocity = static_cast<uint8_t>(1 + rand() % 100);
        row.muted = static_cast<uint8_t>(rand() % 4 == 0);
        for (uint8_t i = 0; i < row.length; i++)
        {
            if (rand() % 3 == 0)
            {
                s.step[r][i] = static_cast<uint8_t>((1 + rand() % 100) | (rand() % 8 == 0 ? kMuted : 0));
                setAccent(s, r, i, rand() % 4 == 0);
            }
            if (rand() % 5 == 0)
            {
                s.fx[r][i][0] = static_cast<uint8_t>(1 + rand() % 40);
                s.fx[r][i][1] = static_cast<uint8_t>(rand() % 128);
            }
        }
    }
}

bool sameSettings(const Settings& a, const Settings& b)
{
    return memcmp(&a, &b, sizeof(Settings)) == 0;
}

void testRecord()
{
    static uint8_t buffer[kRecordMax + 8];
    Settings s;
    setDefaults(s);
    check(encode(s, buffer) == 294, "a new project's record is 294 bytes");
    Settings full;
    setDefaults(full);
    for (uint8_t r = 0; r < kRows; r++)
    {
        full.row[r].length = kMaxLength;
        for (uint8_t i = 0; i < kMaxLength; i++)
        {
            full.step[r][i] = 100;
            full.fx[r][i][0] = 3;
            full.fx[r][i][2] = 4;
        }
    }
    check(encode(full, buffer) == kRecordMax && kRecordMax == 5510, "every step with both FX: 5,510 bytes");
    bool roundTrips = true;
    bool damagedFails = true;
    for (unsigned seed = 1; seed <= 200; seed++)
    {
        Settings a;
        randomSettings(a, seed);
        const size_t n = encode(a, buffer);
        Settings b;
        setDefaults(b);
        roundTrips = roundTrips && decode(buffer, n, b) && encode(b, buffer + 0) == n;
        Settings c = b;
        Settings d = b;
        damagedFails = damagedFails && !decode(buffer, n - 1, c) && !decode(buffer, n + 1, c) && sameSettings(c, d);
        // what it held comes back, byte for byte, once clamped
        static uint8_t one[kRecordMax];
        static uint8_t two[kRecordMax];
        Settings e = a;
        clamp(e);
        const size_t n1 = encode(e, one);
        Settings f;
        setDefaults(f);
        const bool ok = decode(one, n1, f);
        roundTrips = roundTrips && ok && encode(f, two) == n1 && memcmp(one, two, n1) == 0;
    }
    check(roundTrips, "the record round-trips");
    check(damagedFails, "a record one byte short or long fails and changes nothing");

    Settings muted;
    setDefaults(muted);
    muted.row[2].muted = 1;
    muted.row[2].track = 17;
    const size_t mutedSize = encode(muted, buffer);
    Settings back;
    setDefaults(back);
    check(mutedSize == 294 && decode(buffer, mutedSize, back) && back.row[2].muted == 1 && back.row[2].track == 17 &&
              mutedRows(back) == 4,
          "a muted row comes back with its Track, in the same 294 bytes");

    // Sample accent: every value comes back in the same 294 bytes, and a record from before it is the default
    bool accents = true;
    for (uint8_t v = 0; v < kSampleAccents; v++)
    {
        for (uint8_t layout = 0; layout < kLayouts; layout++)
        {
            Settings to;
            setDefaults(to);
            to.sampleAccent = v;
            to.layout = layout;
            Settings from;
            setDefaults(from);
            from.sampleAccent = 33;
            accents = accents && encode(to, buffer) == 294 && decode(buffer, 294, from) && sameSettings(from, to);
        }
    }
    check(accents, "each Sample accent with each Layout comes back in 294 bytes");
    Settings plain;
    setDefaults(plain);
    plain.layout = layoutFewest;
    encode(plain, buffer);
    check(buffer[2] == layoutFewest && plain.sampleAccent == 10, "the default Sample accent leaves the record as it was before it");
    buffer[2] = 0xFF;
    check(decode(buffer, 294, plain) && plain.sampleAccent == 10, "one out of range is the default");

    // the kit and the beat files
    Settings a;
    randomSettings(a, 7);
    clamp(a);
    const size_t kit = encodeKit(a, buffer);
    Settings b;
    setDefaults(b);
    b.row[0].length = 9;
    b.row[4].muted = 1;
    check(kit == kKitFileSize && kit == 62 && decodeKit(buffer, kit, b), "a kit file is 62 bytes and loads");
    check(b.row[3].instrument == a.row[3].instrument && b.row[3].accentSound == a.row[3].accentSound &&
              b.row[0].length == 9 && mutedRows(b) == 16,
          "a kit brings the sounds and tracks, not the beat's lengths or the mutes");
    check(!decodeKit(buffer, kit - 1, b), "a short kit file fails");
    // A beat goes in by Name
    Settings beat;
    setDefaults(beat);
    beat.row[0].length = 12;
    beat.step[0][2] = 80;
    setAccent(beat, 0, 2, true);
    beat.fx[0][2][0] = 4;
    beat.fx[0][2][1] = 30;
    beat.row[1].length = 20; // SN
    beat.step[1][19] = 40;
    beat.speed = speedTriplet;
    const size_t n = encodeBeat(beat, buffer);
    check(n <= kBeatFileMax && kBeatFileMax == 5407, "a beat file's largest is 5,407 bytes");
    Settings target;
    setDefaults(target);
    target.row[0].name = nameSN; // swapped
    target.row[1].name = nameKD;
    target.row[2].name = nameLT; // not in the beat
    target.step[2][0] = 100;
    check(decodeBeat(buffer, n, target), "a beat file loads");
    check(target.row[1].length == 12 && target.step[1][2] == 80 && accentAt(target, 1, 2) &&
              target.fx[1][2][1] == 30,
          "KD's steps go to the KD row");
    check(target.row[0].length == 20 && target.step[0][19] == 40, "SN's to the SN row");
    check(target.row[2].length == 20 && target.step[2][0] == 0, "a row the beat has no Name for is emptied");
    check(target.speed == speedTriplet, "the beat's Speed");
    check(!decodeBeat(buffer, n - 1, target), "a short beat file fails");
    check(validName("Rock 1") && !validName("   ") && !validName("a/b") &&
              !validName("123456789012345678901234567890123"),
          "library names");
}

void testStore()
{
    static uint8_t buffer[16384];
    Store store(buffer, sizeof(buffer), "MTP1");
    store.clear();
    init();
    check(!storeIfEdited(store), "the defaults aren't written");
    settings().row[0].instrument = 65;
    check(storeIfEdited(store), "an edit is written");
    check(!storeIfEdited(store), "and only once");
    setDefaults(settings());
    load(store);
    check(settings().row[0].instrument == 65, "it loads back");
}

void testMicromove()
{
    // A triplet's second step is 4/3 of a step from the first: 16 microsteps late
    check(micromoveFor(16) >= 0 && 1 + (micromoveFor(16) + 1) * 47 / 100 >= 16 &&
              1 + micromoveFor(16) * 47 / 100 < 16,
          "m for 16 microsteps is the smallest that reaches them");
    check(micromoveFor(0) == -1, "no m for 0");
}

void testTrackNames()
{
    const auto names = [](uint16_t tracks) {
        char text[40];
        trackNames(tracks, text, sizeof(text));
        return std::string(text);
    };
    check(names(0x0001) == "Track 1" && names(0x8000) == "Track 16", "Plays on: one track");
    check(names(0x0003) == "Tracks 1, 2" && names(0x0005) == "Tracks 1, 3", "  two");
    check(names(0x0007) == "Tracks 1-3" && names(0x0317) == "Tracks 1-3, 5, 9, 10" && names(0xFFFF) == "Tracks 1-16",
          "  three or more in a row as a range");
    size_t longest = 0;
    for (uint32_t t = 1; t < 0x10000; t++)
    {
        longest = std::max(longest, names(static_cast<uint16_t>(t)).size());
    }
    check(longest <= 39, "  never over 39 characters, the Kit page's buffer: " + std::to_string(longest));
    char small[8];
    trackNames(0xFFFF, small, sizeof(small));
    check(strlen(small) < sizeof(small), "  cut to a small buffer");
}

void testVolume()
{
    // A sample's V is in its Volume's steps (50 = 0 dB, 0.48 dB a step): half a step under it a velocity point
    const Instrument at0dB = { kindNote, 0, true, 50, 0 };
    check(stepVolume(at0dB, 70) == 35 && stepVolume(at0dB, 71) == 36 && stepVolume(at0dB, 99) == 50 &&
              stepVolume(at0dB, 1) == 1,
          "a sample at 0 dB: half the velocity (70 gives 35, -7.2 dB)");
    const Instrument at12dB = { kindBeatSlice, 6, true, 75, 0 };
    check(stepVolume(at12dB, 70) == 60 && stepVolume(at12dB, 1) == 26,
          "a sample at +12 dB: 70 gives 7.2 dB under it (+4.8 dB)");
    const Instrument low = { kindNote, 0, true, 10, 0 };
    const Instrument off = { kindNote, 0, true, 0, 0 };
    check(stepVolume(low, 50) == 1 && stepVolume(off, 50) == 0, "never under -24 dB; a sample at -inf stays there");
    const Instrument top = { kindSlice, 4, true, 100, 0 };
    check(stepVolume(top, 1) == 51, "a sample at +24 dB");
    // On MIDI, CE plays V * 127 / 100, and a hit at 100 (no V) the instrument's own velocity
    bool under = true;
    bool share = true;
    bool full = true;
    for (int own = 0; own <= 127; own++)
    {
        const Instrument midi = { kindMidi, 0, false, static_cast<uint8_t>(own), 0 };
        for (int velocity = 1; velocity < 100; velocity++)
        {
            const int v = stepVolume(midi, static_cast<uint8_t>(velocity));
            const int plays = v * 127 / 100;
            under = under && plays <= own && (own == 0) == (v == 0);
            share = share && (v == 1 || std::abs(plays - own * velocity / 100) <= 2);
            full = full && (own != 127 || v == velocity);
        }
    }
    check(under, "MIDI: no hit below 100 is louder than one at 100, and none is silent but for an own velocity of 0");
    check(share, "  it plays its share of the instrument's own velocity");
    check(full, "  at the default 127, V is the velocity, as before");
    check(stepVolume(Instrument{ kindMidi, 0, false, 64, 0 }, 70) == 35 &&
              stepVolume(Instrument{ kindMidi, 0, false, 100, 0 }, 60) == 47,
          "  own velocity 64: 70 gives V 35, which plays 44");
    check(stepVolume(Instrument{ kindPerc, 0, false, 0, 0 }, 70) == 70 &&
              stepVolume(Instrument{ kindNote, 0, false, 0, 0 }, 1) == 1,
          "synths: the velocity");
}

} // namespace

int main()
{
    testVectors();
    testHumanizeFill();
    testHumanizeSet();
    testHumanizeStore();
    testKeys();
    testBeatLength();
    testKit();
    testTrackNames();
    testBeats();
    testBeatFx();
    testAccentVolume();
    testRecord();
    testStore();
    testMicromove();
    testVolume();
    printf("%d checks, %d failures\n", checks, failures);
    return failures ? 1 : 0;
}

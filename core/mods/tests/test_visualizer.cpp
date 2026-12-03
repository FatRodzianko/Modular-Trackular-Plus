// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// Host tests for the Visualizer's smoke model (core/mods/visualizer.cpp): its frames against the
// Python model's (tools/docs/mockups_visualizer.py --reference), the seed, the slew and fade, each
// input's direction, and garbage in. The firmware side (the pads, the LED driver, the screen) is
// tested in tools/emu/test_visualizer.py. Build and run with `make -C core/mods/tests`.

#include "visualizer.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

using namespace mods::visualizer;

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

// A pattern: per track, per step (0-15), a note and two FX values, -1 for none. 16 steps.
struct Event
{
    int track, pos, note, fx1, fx2;
};
struct Pattern
{
    const Event* events;
    int count;
};

const Event kSimple[] = { { 0, 0, 48, -1, -1 }, { 0, 4, 48, -1, -1 }, { 0, 8, 48, -1, -1 }, { 0, 12, 48, -1, -1 } };
const Event kBusy[] = {
    { 0, 0, 84, 90, -1 },  { 0, 2, 84, 90, -1 },  { 0, 4, 84, 90, -1 },  { 0, 6, 84, 90, -1 },
    { 0, 8, 84, 90, -1 },  { 0, 10, 84, 90, -1 }, { 0, 12, 84, 90, -1 }, { 0, 14, 84, 90, -1 },
    { 1, 1, 91, -1, 95 },  { 1, 3, 91, -1, 95 },  { 1, 5, 91, -1, 95 },  { 1, 7, 91, -1, 95 },
    { 1, 9, 91, -1, 95 },  { 1, 11, 91, -1, 95 }, { 1, 13, 91, -1, 95 }, { 1, 15, 91, -1, 95 },
    { 2, 0, 79, 70, 80 },  { 2, 3, 79, 70, 80 },  { 2, 6, 79, 70, 80 },  { 2, 10, 79, 70, 80 },
    { 2, 12, 79, 70, 80 },
};
const Pattern simplePattern{ kSimple, sizeof(kSimple) / sizeof(kSimple[0]) };
const Pattern busyPattern{ kBusy, sizeof(kBusy) / sizeof(kBusy[0]) };

struct RefBase
{
    float base[kParams];
    float angle;
    uint8_t lattice[8];
};
struct RefCase
{
    const char* name;
    const Pattern& pattern;
    double seconds;
    int every;
    int frames;
    const RefBase* base;
    const uint8_t (*levels)[48];
};

#include "visualizer_reference.inc"

// The Python model's run(): at 120 BPM, 4 steps a beat, the events of each step in track order,
// then a 40 ms frame. Calls `each` with every frame's levels.
template <typename F> void play(Model& m, const Pattern& p, double seconds, uint8_t top, F each)
{
    const double stepS = 60.0 / 120.0 / 4.0;
    double t = 0.0, nextStep = 0.0;
    int pos = 0, count = 0;
    while (t < seconds)
    {
        while (nextStep <= t)
        {
            for (int track = 0; track < 3; track++)
            {
                for (int i = 0; i < p.count; i++)
                {
                    const Event& e = p.events[i];
                    if (e.track == track && e.pos == pos)
                    {
                        step(m, pos, 16, e.note, e.fx1, e.fx2);
                    }
                }
            }
            pos = (pos + 1) % 16;
            nextStep += stepS;
        }
        advance(m, kFrameS);
        uint8_t levels[kPads];
        frame(m, top, levels);
        t += 0.040;
        each(++count, levels);
    }
}

void testAgainstPython(const RefCase& ref)
{
    Model m;
    reset(m, seedOf(ref.name));
    const std::string n = ref.name;
    bool baseOk = std::fabs(m.baseAngle - ref.base->angle) < 1e-5f;
    for (int k = 0; k < kParams; k++)
    {
        baseOk = baseOk && std::fabs(m.base[k] - ref.base->base[k]) < 1e-5f;
    }
    check(baseOk, n + ": the seed gives the Python model's parameters");
    check(memcmp(m.lattice, ref.base->lattice, 8) == 0, n + ": and its lattice");

    int compared = 0, off = 0, offByMore = 0;
    play(m, ref.pattern, ref.seconds, 31, [&](int count, const uint8_t* levels) {
        if (count % ref.every != 0 || count / ref.every > ref.frames)
        {
            return;
        }
        const uint8_t* want = ref.levels[count / ref.every - 1];
        compared++;
        for (int p = 0; p < kPads; p++)
        {
            const int d = std::abs(levels[p] - want[p]);
            off += d != 0;
            offByMore += d > 1;
        }
    });
    check(compared == ref.frames, n + ": every reference frame compared");
    // float here, double in Python: a level can round the other way, never more than one
    check(offByMore == 0, n + ": no pad more than one level from the Python model's");
    check(off * 100 <= compared * kPads, n + ": at most 1 % of pads one level off (" + std::to_string(off) + ")");
}

void testSeed()
{
    check(seedOf("Demo") == seedOf("Demo"), "the same name, the same seed");
    check(seedOf("Demo") != seedOf("Demp"), "one letter apart, another seed");
    check(seedOf("") == 0x811C9DC5u && seedOf(nullptr) == 0x811C9DC5u, "no name: FNV's start");
    Model a, b;
    reset(a, seedOf("Demo"));
    reset(b, seedOf("Demp"));
    check(memcmp(a.lattice, b.lattice, sizeof(a.lattice)) != 0, "another seed, another lattice");
    for (int k = 0; k < kParams; k++)
    {
        check(a.base[k] >= kRanges[k].baseLo && a.base[k] <= kRanges[k].baseHi, "the project's own value in its range");
    }
    Model z;
    reset(z, 0);
    check(z.lattice[0] != 0 || z.lattice[1] != 0, "seed 0 still makes a lattice");
}

void testSlewAndFade()
{
    Model m;
    reset(m, seedOf("Slew"));
    uint8_t prev[kPads] = {};
    bool slew = true, inTop = true;
    int maxSeen = 0, fadeFrames = 0;
    play(m, busyPattern, 30.0, 31, [&](int count, const uint8_t* levels) {
        for (int p = 0; p < kPads; p++)
        {
            slew = slew && std::abs(levels[p] - prev[p]) <= 1;
            inTop = inTop && levels[p] <= 23; // 3/4 of 31
            maxSeen = levels[p] > maxSeen ? levels[p] : maxSeen;
            prev[p] = levels[p];
        }
        if (m.gain < 1.0f)
        {
            fadeFrames = count;
        }
    });
    check(slew, "no pad moves more than one level a frame");
    check(inTop, "no pad above 3/4 of the pads brightness");
    check(maxSeen >= 15, "the smoke gets bright somewhere");
    check(fadeFrames >= 36 && fadeFrames <= 38, "the fade in takes 1.5 s");

    m.fadingOut = true;
    int out = 0;
    while (m.gain > 0.0f && out < 100)
    {
        advance(m, kFrameS);
        out++;
    }
    check(out >= 24 && out <= 26, "the fade out takes 1 s");
    uint8_t levels[kPads];
    for (int i = 0; i < 30; i++)
    {
        frame(m, 31, levels);
    }
    bool dark = true;
    for (uint8_t l : levels)
    {
        dark = dark && l == 0;
    }
    check(dark, "faded out: every pad dark");

    Model low;
    reset(low, seedOf("Slew"));
    for (int i = 0; i < 200; i++)
    {
        advance(low, kFrameS);
        frame(low, 8, levels);
    }
    bool dim = true;
    for (uint8_t l : levels)
    {
        dim = dim && l <= 6;
    }
    check(dim, "a low pads brightness: the smoke stays under 3/4 of it");
}

void testInputs()
{
    // Each input moves its own target the right way, a little at a time.
    Model m;
    reset(m, seedOf("Inputs"));
    const float scale0 = m.tgt[kScale], warp0 = m.tgt[kWarp], soft0 = m.tgt[kSoft];
    step(m, 0, 16, 96, -1, -1);
    check(m.tgt[kScale] > scale0 && m.tgt[kScale] - scale0 < 0.03f, "a high note: finer, a little");
    reset(m, seedOf("Inputs"));
    step(m, 0, 16, 24, -1, -1);
    check(m.tgt[kScale] < scale0, "a low note: bigger billows");
    reset(m, seedOf("Inputs"));
    step(m, 0, 16, -1, 100, -1);
    check(m.tgt[kWarp] > warp0 && m.tgt[kWarp] - warp0 < 0.2f, "FX1 high: more swirl, a little");
    check(m.tgt[kScale] == scale0 && m.tgt[kSoft] == soft0, "FX1 changes only the swirl");
    reset(m, seedOf("Inputs"));
    step(m, 0, 16, -1, -1, 100);
    check(m.tgt[kSoft] < soft0, "FX2 high: sharper edges");
    reset(m, seedOf("Inputs"));
    step(m, 4, 16, -1, -1, -1);
    check(m.angleTgt > m.baseAngle, "a quarter through the pattern: the wind sways");
    check(m.energy > 0.0f, "a step adds energy");

    // Parameters follow slowly: a frame moves each by dt / 5 s of its distance at most.
    reset(m, seedOf("Inputs"));
    for (int i = 0; i < 50; i++)
    {
        step(m, 0, 16, 127, 255, 255);
    }
    float before[kParams];
    memcpy(before, m.cur, sizeof(before));
    advance(m, kFrameS);
    bool slow = true;
    for (int k = 0; k < kParams; k++)
    {
        const float range = kRanges[k].hi - kRanges[k].lo;
        slow = slow && std::fabs(m.cur[k] - before[k]) <= range * kFrameS / 5.0f + 1e-6f;
    }
    check(slow, "no parameter jumps: at most dt / 5 s of its range a frame");

    // A busy minute moves the look; three quiet minutes bring the project's own back.
    reset(m, seedOf("Inputs"));
    play(m, busyPattern, 60.0, 31, [](int, const uint8_t*) {});
    check(m.cur[kScale] > m.base[kScale] + 0.08f, "a busy minute of high notes: finer");
    check(m.cur[kWarp] > m.base[kWarp] + 0.4f, "and swirlier");
    check(m.cur[kSoft] < m.base[kSoft] - 0.1f, "and sharper");
    check(m.cur[kSpeed] > m.base[kSpeed] * 2.0f, "and faster");
    for (int i = 0; i < 180 * 25; i++)
    {
        advance(m, kFrameS);
    }
    bool home = true;
    for (int k = 0; k < kParams; k++)
    {
        home = home && std::fabs(m.cur[k] - m.base[k]) < 0.02f * (kRanges[k].hi - kRanges[k].lo);
    }
    check(home, "three quiet minutes: back to the project's own smoke");
}

void testGarbage()
{
    Model m;
    reset(m, seedOf("Garbage"));
    step(m, -5, 0, 300, 255, 255);
    step(m, 1000, 1, -128, -1, 1000);
    advance(m, 0.0f);
    advance(m, -3.0f);
    advance(m, 1e9f);
    for (int i = 0; i < 20000; i++) // over half an hour of steps with every input at its top
    {
        step(m, i % 16, 16, 127, 100, 100);
        advance(m, 0.1f);
    }
    uint8_t levels[kPads];
    frame(m, 255, levels);
    bool ok = true;
    for (int k = 0; k < kParams; k++)
    {
        ok = ok && std::isfinite(m.cur[k]) && m.cur[k] >= kRanges[k].lo && m.cur[k] <= kRanges[k].hi;
    }
    ok = ok && std::isfinite(m.driftX) && std::isfinite(m.driftY) && std::isfinite(m.churn) &&
         std::isfinite(m.angle) && std::fabs(m.driftX) <= 4096.0f && std::fabs(m.driftY) <= 4096.0f;
    check(ok, "garbage in: everything finite and in range");
    bool levelsOk = true;
    for (uint8_t l : levels)
    {
        levelsOk = levelsOk && l <= kLevelMax;
    }
    check(levelsOk, "a brightness over 31 is taken as 31");
}

void testRecord()
{
    check(kRecord == static_cast<uint8_t>(mods::Mod::visualizer) + 1, "record is id + 1");
    check(static_cast<int>(mods::Mod::visualizer) == 5, "visualizer keeps the 1.2.0 web patcher's id 5");
}

} // namespace

int main()
{
    testAgainstPython(kRef0);
    testAgainstPython(kRef1);
    testAgainstPython(kRef2);
    testSeed();
    testSlewAndFade();
    testInputs();
    testGarbage();
    testRecord();
    printf("%d checks, %d failures\n", checks, failures);
    return failures ? 1 : 0;
}

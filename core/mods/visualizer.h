// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// Visualizer: a mode turned on with Shift + Pattern (or page 3's Visual button), Off whenever a project
// opens. While it's on and a pattern plays on the Pattern screen (edit mode and Rec off), the 48 pads
// show slow drifting smoke. Each project's smoke comes from a seed made from its name, and every Play
// starts it from there. The steps, notes and FX1/FX2 values that play move the smoke's parameters
// slowly. Plan: docs/mt/VISUALIZER_PORT_PLAN.md; user page: docs/mods/visualizer.md. The model is
// tools/docs/mockups_visualizer.py's, which the host test checks it against.
//
// All of it runs in the main loop: the model, the Pattern screen's update, the pad writes and the
// LED driver's short flush. Nothing here is called from the audio interrupt. The main loop reads
// the sequencer's play positions and the pattern, and never writes sequencer state.
//
// While it shows, it owns the pads: cMtPadsBacklight keeps CE's layers but doesn't write the LEDs
// (ownsPads), and the visualizer writes only the smoke and the pads held down, as on 1.2.0: CE's own
// lights (the playing note, instrument or FX) don't show over it. On hide it writes every pad from
// CE's layers, so the pads are what CE would show.

#ifndef MODS_VISUALIZER_H_
#define MODS_VISUALIZER_H_

#include "mods.h"

#if MT_HAS_VISUALIZER

#include <cstddef>
#include <cstdint>

namespace mods
{
namespace visualizer
{

// The registry gives every mod a mods.bin record id; the Visualizer keeps nothing there.
constexpr uint8_t kRecord = static_cast<uint8_t>(Mod::visualizer) + 1;
constexpr uint8_t kRecordVersion = 0;

constexpr uint8_t kPadCols = 12;
constexpr uint8_t kPadRows = 4;
constexpr uint8_t kPads = 48;
constexpr uint8_t kLevelMax = 31;        // the LED driver's levels, 0-31 (gamma32)
constexpr uint32_t kFrameMs = 40;        // a frame every 40 ms while it shows
constexpr float kFrameS = 0.040f;

// ---- the model: pure, no CE state (host tests) -------------------------------------------------

enum Param : uint8_t
{
    kScale,   // noise cells per pad: low = big billows, high = fine smoke
    kWarp,    // the swirl
    kDensity, // how much of the grid is lit
    kSoft,    // edges: high = fog, low = thin sharp wisps
    kSpeed,   // noise cells a second the wind moves it
    kBoil,    // how fast it churns in place
    kParams
};

struct Range
{
    float lo, hi;         // the parameter's range
    float baseLo, baseHi; // where the seed puts the project's own value
};

extern const Range kRanges[kParams];

struct Model
{
    uint8_t lattice[256]; // 16 x 16 value noise, wraps
    float o1x, o1y, o2x, o2y;
    float base[kParams], cur[kParams], tgt[kParams];
    float baseAngle, angle, angleTgt;
    float driftX, driftY; // accumulated, so a change of speed never makes the smoke jump
    float churn;          // the same for boil
    float energy;
    float gain;           // fade: 0 dark, 1 full
    bool fadingOut;
    uint8_t sent[kPads];  // the smoke's level per pad (before CE's layers)
};

uint32_t seedOf(const char* name); // FNV-1a of the name

// The project's smoke from its seed, dark (gain 0) and fading in.
void reset(Model& m, uint32_t seed);

// A step a track moved to that has a note or an FX. note: 0-127, or negative for none; fx1, fx2:
// the FX values, or negative for no FX there. length: the pattern's steps.
void step(Model& m, int pos, int length, int note, int fx1, int fx2);

// Time passes: targets relax, parameters follow, the smoke moves, the fade goes on. dt in
// seconds, clamped to 0.1.
void advance(Model& m, float dt);

// Each pad's smoke level for the pads brightness `top` (0-31), at most one level from the last
// frame's. Written to m.sent and to levels.
void frame(Model& m, uint8_t top, uint8_t* levels);

// ---- the firmware side (main loop) ---------------------------------------------------------

// While true, cMtPadsBacklight keeps its layers and doesn't write the LEDs. In .bss (zero at
// boot), not in SDRAM, so a pad write before the mod's init can't read a stale value.
extern bool owned;

inline bool ownsPads()
{
    return owned;
}

void init();    // registry init: the SDRAM state zeroed
void apply();   // a Workspace loaded: Visual Off, and Play starts from this project's seed

#ifndef MT_HOST_TEST
void tick();    // mods::update, every main loop pass: sees Stop -> Play from any screen

// cPatternEditor::update. padsFree: nothing on the Pattern screen needs the pads (edit mode and
// Rec off, no bottom button showing its pads, no popup, no keyboard).
void patternUpdate(bool padsFree);

// cPatternEditor::stop, and anything else that needs the pads back now.
void hide();

// Shift + Pattern and the Visual button (page 3): the press (On <-> Off) and the button's second line.
void visualPressed();
const char* visualText();

// Interface::padPressed / padReleased (main loop, from updateHardware), on every screen: which pads are
// held. While the smoke shows, the pads show only the smoke and the pads held down.
void padChange(uint8_t pad, bool pressed);
#endif

} // namespace visualizer
} // namespace mods

#endif // MT_HAS_VISUALIZER

#endif /* MODS_VISUALIZER_H_ */

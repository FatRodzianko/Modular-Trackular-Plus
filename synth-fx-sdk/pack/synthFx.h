// Polyend Tracker CE: the Synth FX pack. SPDX-License-Identifier: MIT
//
// The pack's effects: the settings, the states and the value conversions that the plugins
// (pack.h) and the arithmetic (synthFxDsp.h) share.
//
// The settings: ten floats in this order, passed as a pointer to the first. Each plugin
// sets the ones its knobs move and fixes the type it runs:
//   0 Effect      None, Chorus, Flanger, Phaser
//   1 Rate        0..1: 0.05-5 Hz
//   2 Depth       0..1
//   3 Mix         0..1: dry to wet; 50 % equal (the deepest notches for Flanger and Phaser)
//   4 Feedback    -0.95..0.95 (Flanger and Phaser)
//   5 Distortion  Off, Overdrive, Distortion, Bit Crusher
//   6 Gain        0..1 (Bit Crusher: Bits, 4-16)
//   7 Tone        0..1 (Bit Crusher: Rate, 1-44.1 kHz)
//   8 Placement   Post (the pack's plugins always run on the part's output)
//   9 Level       -30..+6 dB
//
// Everything here runs in the audio interrupt: no heap, no SD, single precision.

#ifndef SYNTHFX_PACK_SYNTHFX_H_
#define SYNTHFX_PACK_SYNTHFX_H_

#include "fxDsp.h"

#include <cstdint>

namespace fxdsp
{

enum : uint32_t
{
    FXP_EFFECT,
    FXP_RATE,
    FXP_DEPTH,
    FXP_MIX,
    FXP_FEEDBACK,
    FXP_DIST,
    FXP_GAIN,
    FXP_TONE,
    FXP_PLACEMENT,
    FXP_LEVEL,
    FXP_COUNT // 10
};

enum : uint32_t { FX_NONE, FX_CHORUS, FX_FLANGER, FX_PHASER, FX_TYPES };
enum : uint32_t { DIST_OFF, DIST_OVERDRIVE, DIST_DISTORTION, DIST_CRUSHER, DIST_TYPES };
enum : uint32_t { PLACE_PRE, PLACE_POST };

#define FX_LEN              512u            /* a delay line: 11.6 ms (a power of two) */
#define FX_STEP             0.05f           /* Mix, Depth and the Distortion's fade: the most they move per block */

/* A 2x half-band filter's state (the clippers' oversampling): each path's input one step
 * back, and each all-pass's output one step back (which is also the next all-pass's input).
 * HB_COEFS: 44.1 to 88.2 kHz and back; HB2_COEFS: 88.2 to 176.4 kHz (Distortion only). */
#define HB_COEFS            8u
#define HB2_COEFS           3u
template <uint32_t N>
struct mt_hb
{
    float in1[2];
    float y1[N];
};

/* One Distortion's running state, for one side */
struct mt_dist
{
    float x1;                               /* the input one sample back (Overdrive, Distortion: at 2x) */
    float hp;                               /* the high-pass into the clipper (Bit Crusher: the rate's phase) */
    float u1;                               /* the clipper's input one sample back (anti-aliasing) */
    float lp;                               /* Tone: the low-pass (Bit Crusher: the sample held) */
    float hp2;                              /* Tone (Distortion): the high-pass's state */
    float v1;                               /* ... and its input one sample back */
    float gain;                             /* the clipper's gain where the last block ended (Bit Crusher: the step) */
    float level;                            /* the output level where the last block ended */
    float amount;                           /* 0 dry .. 1 the distortion alone */
    uint32_t type;                          /* the type running */
    mt_hb<HB_COEFS> up, down;               /* Overdrive at 2x, Distortion at 4x: the first stage */
    mt_hb<HB2_COEFS> up2, down2;            /* Distortion: the second */
};

/* A modulation effect's running state. Its two Distortions are not used by the pack; they
 * stay so the plugins' code and state are the ones that were tested on the unit. */
struct mt_fx
{
    uint32_t running;                       /* the modulation effect is in use */
    uint32_t active;                        /* ... which one */
    uint32_t pos;                           /* where the next sample goes */
    float phase;                            /* the LFO, 0..1 */
    float lp[2];                            /* the Chorus's taps' low-passes */
    float mix, depth;                       /* where the last block ended */
    float ap[2][4];                         /* the Phaser's all-passes, each side */
    float fb[2];                            /* the Phaser's last outputs (its feedback) */
    struct mt_dist dist;                    /* unused */
    struct mt_dist dist2;                   /* unused */
    /* the delay lines last: a new owner clears everything before them */
    float buf[FX_LEN];                      /* Chorus, Flanger L */
    float buf2[FX_LEN];                     /* Flanger R */
};

} // namespace fxdsp

#endif // SYNTHFX_PACK_SYNTHFX_H_

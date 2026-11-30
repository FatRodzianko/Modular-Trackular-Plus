// SPDX-License-Identifier: MIT
//
// The firmware's side of Master FX: each slot's code area (ITCM on the Tracker+ and Mini, which the
// MPU lets run code; SDRAM on the Tracker, where CE runs .ptfx code), the plugins' state, the
// float scratch and the dynamics slot's memory in SDRAM, the reverb and delay slots' memory (CE's
// own buffers), CE's cache sync from the .ptfx loader, the cycle counter, the host table plugins
// call, and the main loop's update and apply. The card is pluginkit's (PluginCardIo.cpp). Main
// loop only.

#include "MasterFx.h"
#include "MasterFxDsp.h"
#include "MasterFxPlugins.h"

#include "pluginkit/PluginKit.h"

#include "Platform.h"
#include "SdPaths.h"
#include "Tracker.h"
#include "core/interface.h"
#include "effect_shortDelay.h"
#include "mtAudioEngine.h"
#include "mtSequencer.h"
#include "ptfx_loader.h"

#include <cmath>
#include <cr_section_macros.h>
#include <cstdio>
#include <cstring>

extern int16_t externalRamDelayBuff[];

namespace masterfx
{

namespace
{

namespace pl = plugins;
using pluginkit::sameText;

// ---- the plugins' memory and host table --------------------------------------------------------

constexpr uint32_t kDynamicsMemory = 64u * 1024u;
constexpr uint32_t kReverbBuffer =
  32768u; // bytes in each of CE's two reverb buffers (16384 samples)

// Not zeroed at startup: the runtime copies a plugin's code in and zeroes its state. The Tracker
// has no ITCM: its code areas are in SDRAM, as CE's .ptfx code buffer is, and syncCode does what
// CE's loader does there (the System MPU off, the code cache pushed and invalidated).
#ifdef PLATFORM_IMX
__NOINIT(SRAM_ITC) alignas(32) uint8_t codeAreas[pl::kSlots][pl::kCodeArea];
#else
__NOINIT(EXTERNAL_RAM) alignas(32) uint8_t codeAreas[pl::kSlots][pl::kCodeArea];
#endif
__NOINIT(EXTERNAL_RAM) alignas(8) uint8_t reverbState[PTMFX_STATE_REVERB];
__NOINIT(EXTERNAL_RAM) alignas(8) uint8_t delayState[PTMFX_STATE_DELAY];
__NOINIT(EXTERNAL_RAM) alignas(8) uint8_t dynamicsState[PTMFX_STATE_DYNAMICS];
__NOINIT(EXTERNAL_RAM) alignas(8) float scratch[pl::kScratchFloats];
__NOINIT(EXTERNAL_RAM) alignas(32) uint8_t dynamicsMemory[kDynamicsMemory];
__NOINIT(EXTERNAL_RAM) alignas(4) uint8_t loadBuffer[pl::kMaxFile];

Timer* timer()
{
    return Tracker::getInstance()->getPlatform()->getTimer();
}

uint32_t cycles()
{
    return timer()->clockCycles();
}

uint32_t millis()
{
    return timer()->millis();
}

void syncCode(void* addr, uint32_t size)
{
    PtfxLoader::syncInstructionCache(addr, size);
}

uint32_t randomState = 0x2545F491u;

uint32_t random()
{
    uint32_t x = randomState; // xorshift32
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    randomState = x;
    return x;
}

float hostSin(float x)
{
    return sinf(x);
}
float hostCos(float x)
{
    return cosf(x);
}
float hostTan(float x)
{
    return tanf(x);
}
float hostTanh(float x)
{
    return tanhf(x);
}
float hostExp(float x)
{
    return expf(x);
}
float hostLog(float x)
{
    return logf(x);
}
float hostPow(float x, float y)
{
    return powf(x, y);
}
float hostSqrt(float x)
{
    return sqrtf(x);
}
float hostAbs(float x)
{
    return fabsf(x);
}
float hostMin(float x, float y)
{
    return fminf(x, y);
}
float hostMax(float x, float y)
{
    return fmaxf(x, y);
}

int print(char* out, uint32_t size, const char* format, float value)
{
    return snprintf(out, size, format, static_cast<double>(value)); // format() only: the main loop
}

float tempo()
{
    return sequencer.getCurrentTempo();
}

const PtmfxHost host = {
    1u,      PTMFX_RATE, PTMFX_BLOCK, hostSin, hostCos, hostTan, hostTanh, hostExp, hostLog,
    hostPow, hostSqrt,   hostAbs,     hostMin, hostMax, random,  print,    tempo,
};

bool cardUsable()
{
    FileSystem* fs = Tracker::getInstance()->getPlatform()->getFileSystem();
    return fs != nullptr && fs->isSdCardInserted() && mtInterface.isSdCardUsable();
}

void startPlugins()
{
    AudioEffectPolyverb* reverb = engine.getMixerAndFx()->getPolyverb();
    limiters[0] = engine.getAudioOutput()->getLimiter(AudioOutput::OutputChannels::kLeft);
    limiters[1] = engine.getAudioOutput()->getLimiter(AudioOutput::OutputChannels::kRight);
    keyMuxes[0] =
      engine.getAudioOutput()->getLimiterSidechainMux(AudioOutput::OutputChannels::kLeft);
    keyMuxes[1] =
      engine.getAudioOutput()->getLimiterSidechainMux(AudioOutput::OutputChannels::kRight);
    // the bus runs in CE's tracks mixer; its inputs are the destinations
    static_assert(MixerAndFxs<audioEngine::kVoices>::kTracksAndSynthVoices == kBusInputs,
                  "the tracks mixer's inputs");
    static_assert(kDuckSynths == kSynthParts && kDuckDestinations == kDuckTracks + kDuckSynths,
                  "the destinations");
    busMixers[0] = engine.getMixerAndFx()->getTracksMixer(MixerAndFxChannelType::kLeft);
    busMixers[1] = engine.getMixerAndFx()->getTracksMixer(MixerAndFxChannelType::kRight);
    static_assert(pl::kScratchFloats >= 2 * PTMFX_BLOCK, "the bus, left and right, in the scratch");
    busFloats = scratch;
    // Ducks: the tracks' panning amplifiers, after their faders, are the destinations
    for (uint8_t t = 0; t < 8; t++)
    {
        AudioVoice* voice = instrumentPlayer[t].getAudioVoice();
        voice->getPanningAmplifier(AudioVoice::VoiceChannels::kLeft)->setMasterFxDuck(t);
        voice->getPanningAmplifier(AudioVoice::VoiceChannels::kRight)->setMasterFxDuck(t);
    }
#ifdef FEATURE_SYNTH
    static_assert(kSynthParts == kDuckDestinations - 8, "a destination for each synth part");
    SynthVoice* synth = engine.getSynthVoice();
    for (int p = 0; p < kSynthParts; p++)
    {
        synth->getPanningAmplifier(p, SynthVoice::Channels::kLeft)
          ->setMasterFxDuck(static_cast<uint8_t>(8 + p));
        synth->getPanningAmplifier(p, SynthVoice::Channels::kRight)
          ->setMasterFxDuck(static_cast<uint8_t>(8 + p));
    }
#endif

    FileSystem* fs = Tracker::getInstance()->getPlatform()->getFileSystem();
    const std::string dir = SdPaths::masterFxDir(fs); // the runtime copies it
    pl::Env env = {};
    env.dir = dir.c_str();
    for (size_t s = 0; s < pl::kSlots; s++)
    {
        env.code[s] = codeAreas[s];
    }
    env.state[pl::kReverb] = reverbState;
    env.state[pl::kDelay] = delayState;
    env.state[pl::kDynamics] = dynamicsState;
    env.memory[pl::kReverb] = { { reverb->getBuffer(0), reverb->getBuffer(1), nullptr },
                                { kReverbBuffer, kReverbBuffer, 0u } };
    env.memory[pl::kDelay] = {
        { &externalRamDelayBuff[0],
          &externalRamDelayBuff[MAX_DELAYLINE_LENGTH],
          &externalRamDelayBuff[2 * MAX_DELAYLINE_LENGTH] },
        { 2u * MAX_DELAYLINE_LENGTH, 2u * MAX_DELAYLINE_LENGTH, 2u * MAX_DELAYLINE_LENGTH }
    };
    env.memory[pl::kDynamics] = { { dynamicsMemory, nullptr, nullptr },
                                  { kDynamicsMemory, 0u, 0u } };
    env.loadBuffer = loadBuffer;
    env.scratch = scratch;
    env.syncCode = syncCode;
    env.cycles = cycles;
    env.millis = millis;
    // An eighth of a block: 128 frames at 44.1 kHz is 2,902 us
    env.budgetCycles = timer()->clockCyclesPerUs() * (2902u / 8u);
    env.host = &host;
    pl::start(pluginkit::cardIo(), env);
    refreshChoices();
}

// ---- apply
// ---------------------------------------------------------------------------------------

constexpr uint32_t kApplyWaitMs = 150;

bool hasStarted = false;
bool applyPending = false;
uint32_t applyAskedAt = 0;

void clearDynamicsMemory()
{
    memset(dynamicsMemory, 0, sizeof(dynamicsMemory));
}

// Nothing of ours runs in the slot from here. The reverb and delay objects are stopped (CE's clear
// lets them run again). The limiter isn't, since the dry master goes through it: its hook passes
// the master through untouched instead.
void stop(uint8_t slot)
{
    if (slot == kReverb)
    {
        engine.getMixerAndFx()->getPolyverb()->blockUpdate();
        activeReverb = 0;
    }
    else if (slot == kDelay)
    {
        engine.getMixerAndFx()->getDelay()->blockUpdate();
        activeDelay = 0;
    }
    else
    {
        activeDynamics = kDynamicsDry;
        duckMask = 0; // applyTracks sets them again for the plugin that plays next
        busMask = 0;
    }
}

// After stop(): the slot's installed plugin plays, in cleared memory
void runPlugin(uint8_t slot)
{
    if (slot == kReverb)
    {
        activeReverb = 1;
        engine.getMixerAndFx()->getPolyverb()->reset(); // calls reverbCleared, unblocks
    }
    else if (slot == kDelay)
    {
        activeDelay = 1;
        engine.getMixerAndFx()->getDelay()->clear(); // calls delayCleared, unblocks
    }
    else
    {
        clearDynamicsMemory();
        pl::cleared(pl::kDynamics);
        activeDynamics = 1;
    }
}

// After stop(): CE's own plays, in buffers it lays out again itself (the limiter's state was kept
// as at power-up while the plugin played)
void runCe(uint8_t slot)
{
    if (slot == kReverb)
    {
        engine.getMixerAndFx()->getPolyverb()->reset();
    }
    else if (slot == kDelay)
    {
        engine.getMixerAndFx()->getDelay()->clear();
    }
    else
    {
        activeDynamics = 0;
    }
}

// The settings' own knobs on the slot's plugin: a saved value, else the plugin's default. A knob
// already there isn't sent again (setKnob), so this is safe while the plugin plays.
void applyKnobs(pl::Slot s, const SlotSetting& want)
{
    for (uint32_t k = 0; k < kOwnKnobs && k < pl::knobs(s); k++)
    {
        if (pluginkit::finite(want.knob[k]))
        {
            pl::setKnob(s, k, want.knob[k]); // held on the plugin's steps; settings keep the value
        }
        else
        {
            pl::resetKnob(s, k);
        }
    }
}

// The slot's plugin as settings say. Safe mode skips a plugin the user didn't just pick.
void applySlot(uint8_t slot)
{
    const bool fromProject = !picked[slot];
    picked[slot] = false;
    const pl::Slot s = static_cast<pl::Slot>(slot);
    SlotSetting& want = settings.slot[slot];
    const bool wantPlugin = want.file[0] != 0;
    if (wantPlugin && pl::installed(s) && sameText(pl::file(s), want.file))
    {
        applyKnobs(s, want); // it plays on, with the last project's knobs until these are set
        return;
    }
    pl::Status status = pl::Status::missing;
    if (wantPlugin)
    {
        status = pl::read(s, want.file, fromProject); // the card, while what plays keeps playing
    }
    if (status != pl::Status::ok)
    {
        if (pl::installed(s))
        {
            stop(slot);
            pl::remove(s);
            runCe(slot);
        }
        return;
    }
    stop(slot);
    pl::install(s);
    applyKnobs(s, want);
    runPlugin(slot);
}

} // namespace

void applyTracks()
{
    duckMask = (canDuck() ? settings.tracks : 0u) & kDuckAll;
    busMask = (canBus() ? settings.tracks : 0u) & kDuckAll;
}

void dynamicsReset()
{
    if (activeDynamics != 1)
    {
        return;
    }
    activeDynamics = kDynamicsDry;
    clearDynamicsMemory();
    pl::cleared(pl::kDynamics);
    activeDynamics = 1;
}

void apply()
{
    applyPending = false;
    if (!hasStarted || !pl::started())
    {
        return;
    }
    applySlot(kReverb);
    applySlot(kDelay);
    applySlot(kDynamics);
    applyTracks();
    refreshChoices();
}

void update()
{
    initSettings();
    if (!pl::started())
    {
        if (!cardUsable())
        {
            return;
        }
        startPlugins();
    }
    pl::update();
    if (takeLoaded()) // a project's settings: the card listed again (files copied since), then
                      // played
    {
        pl::scan();
        refreshChoices();
        apply();
    }
}

void started()
{
    if (!hasStarted)
    {
        hasStarted = true;
        apply();
    }
}

void pageOpened()
{
    if (!pl::started() || !cardUsable())
    {
        return;
    }
    pl::scan(); // files copied to the folder since the last list
    if (hasStarted)
    {
        apply(); // a project's file that is there now plays; what plays already is kept
    }
    else
    {
        refreshChoices();
    }
}

void applySoon()
{
    applyPending = true;
    applyAskedAt = millis();
}

void pollApply()
{
    if (applyPending && millis() - applyAskedAt >= kApplyWaitMs)
    {
        apply();
    }
}

void flushApply()
{
    if (applyPending)
    {
        apply();
    }
}

} // namespace masterfx

#include "MIMXRT1051.h"
#include "config.h"

static volatile uint32_t s_audioIrqDisableCount = 0;

AUDIO_CORE_FLASH void enableAudioInterrupt()
{
    if (s_audioIrqDisableCount > 0)
    {
        --s_audioIrqDisableCount;
    }
    if (s_audioIrqDisableCount == 0)
    {
        NVIC_EnableIRQ(IRQn_Type::DMA0_DMA16_IRQn);
    }
}

#ifdef MT_LOCKUP_RECORDER // MT: diagnostic builds log the count (core/mods/lockupRecorder.cpp)
extern "C" uint32_t mtLockupAudioDisableCount()
{
    return s_audioIrqDisableCount;
}
#endif

AUDIO_CORE_FLASH void disableAudioInterrupt()
{
    NVIC_DisableIRQ(IRQn_Type::DMA0_DMA16_IRQn);
    __DSB();
    __ISB();
    ++s_audioIrqDisableCount;
}

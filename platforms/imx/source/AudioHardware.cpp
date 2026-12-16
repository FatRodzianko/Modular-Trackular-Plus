#include "AudioHardware.h"
#include "Sgtl5000Impl.h"
#include "fsl_gpio.h"
#include "interruptsConfig.h"
#include "pin_mux.h"

// MT: CE fix. SAI1 stops after a FIFO error (a transmit underrun or a receive overflow) and goes on
// only once the error flag is cleared. Nothing cleared it, so a start whose first DMA write lost the
// race with the transmitter stayed silent until a restart: no DMA request, so no audio interrupt.
// The SAI's own error interrupt resets that FIFO and clears the flag; it costs nothing until an
// error happens. Counted for the diagnostic builds' log.
static volatile uint32_t s_saiTxFifoErrors = 0;
static volatile uint32_t s_saiRxFifoErrors = 0;

extern "C" void SAI1_IRQHandler(void)
{
    // Written back as read: the control bits stay, the flags written as 1 clear (FEF, and the word
    // start and sync error flags with it), and FR empties the FIFO, which the reference manual allows
    // while FEF is set. The DMA then refills it from the next request.
    // An error that keeps coming back would take this interrupt over and over, so a side that has
    // had kGiveUp of them is left alone (FEIE off); the log shows the count.
    constexpr uint32_t kGiveUp = 10000;
    const uint32_t tx = SAI1->TCSR;
    if (tx & I2S_TCSR_FEF_MASK)
    {
        const uint32_t count = s_saiTxFifoErrors + 1;
        s_saiTxFifoErrors = count;
        SAI1->TCSR = (tx | I2S_TCSR_FR_MASK) & (count >= kGiveUp ? ~I2S_TCSR_FEIE_MASK : ~0u);
    }
    const uint32_t rx = SAI1->RCSR;
    if (rx & I2S_RCSR_FEF_MASK)
    {
        const uint32_t count = s_saiRxFifoErrors + 1;
        s_saiRxFifoErrors = count;
        SAI1->RCSR = (rx | I2S_RCSR_FR_MASK) & (count >= kGiveUp ? ~I2S_RCSR_FEIE_MASK : ~0u);
    }
    __DSB(); // the flag is clear before the interrupt returns, so it isn't taken again
}

extern "C" uint32_t mtSaiTxFifoErrors()
{
    return s_saiTxFifoErrors;
}

extern "C" uint32_t mtSaiRxFifoErrors()
{
    return s_saiRxFifoErrors;
}

void AudioHardware::init(Sgtl5000* codec,
                         void (*updateAudioBuffersFunc)(void* left, void* right),
                         void (*updateAudioInputFunc)(void* data))
{
    i2sOut.begin(updateAudioBuffersFunc);
    i2sInput.begin(updateAudioInputFunc);

    // MT: CE fix (see SAI1_IRQHandler). An error already flagged is taken as soon as this is on.
    // The status registers are changed bit by bit, so no flag is cleared here by accident.
    SAI1->TCSR = (SAI1->TCSR & ~(I2S_TCSR_WSF_MASK | I2S_TCSR_SEF_MASK | I2S_TCSR_FEF_MASK)) | I2S_TCSR_FEIE_MASK;
    SAI1->RCSR = (SAI1->RCSR & ~(I2S_RCSR_WSF_MASK | I2S_RCSR_SEF_MASK | I2S_RCSR_FEF_MASK)) | I2S_RCSR_FEIE_MASK;
    NVIC_SetPriority(SAI1_IRQn, kAudioOutputInterruptLevel);
    NVIC_EnableIRQ(SAI1_IRQn);

    codec->init();
}

void AudioHardware::update()
{
    //
}
void AudioHardware::enableOutput(bool enabled)
{
    // audio output pin is initialized in common file generated from .mex
    GPIO_WritePinOutput(BOARD_INITPINS_AUDIO_OUTPUT_ENABLE_PERIPHERAL,
                        BOARD_INITPINS_AUDIO_OUTPUT_ENABLE_PIN,
                        enabled);
}

bool AudioHardware::isOutputEnabled()
{
    return GPIO_ReadPinInput(BOARD_INITPINS_AUDIO_OUTPUT_ENABLE_PERIPHERAL,
                             BOARD_INITPINS_AUDIO_OUTPUT_ENABLE_PIN);
}

AudioHardware audioHardware;

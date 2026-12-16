// Modular-Trackular mods. SPDX-License-Identifier: MIT
// Planted bugs, to show the emulator's checks catch them (tools/emu/plants/README.md). Never in a real
// build: build_plants.sh copies this file into a throwaway tree with mtPlantConfig.h choosing one plant,
// and calls mtPlantMain() from TrackerImpl::update (the main loop).
#include <cr_section_macros.h>
#include <cstdint>

#include "mtPlantConfig.h"

#if MT_PLANT_SDRAM_CTOR
// A global in SDRAM whose type has default member values that aren't constants: the compiler gives it a
// static constructor, which writes SDRAM before main has set it up (Arp Fill 1.0's first image). With
// constant values only, it would try to put them in the section and fail to build instead. MT_SDRAM
// refuses both.
__attribute__((noinline)) int plantFirstValue()
{
    return 1;
}
struct PlantCtor
{
    int a = plantFirstValue();
    int b[4] = {};
};
__NOINIT(EXTERNAL_RAM) PlantCtor plantCtor;
#endif

#if MT_PLANT_SDRAM_DATA
// An initialised global in SDRAM: ResetISR's data copy writes it before main has set SDRAM up.
__DATA(EXTERNAL_RAM) volatile int plantData[4] = { 1, 2, 3, 4 };
#endif

#if MT_PLANT_SDRAM_BSS
// A zeroed global in SDRAM: ResetISR's bss zeroing writes it before main has set SDRAM up.
__BSS(EXTERNAL_RAM) volatile int plantBss[4];
#endif

#if MT_PLANT_JUNK_COUNT
// A table in SDRAM whose count is used before the owner sets it: with zeros nothing happens, with junk
// it writes far past the table.
struct PlantTable
{
    uint32_t count;
    uint8_t items[64];
};
__NOINIT(EXTERNAL_RAM) PlantTable plantTable;
#endif

#if MT_PLANT_JUNK_FLAG
// A word in DTCM's .noinit read once before anything writes it: quiet, it only changes how long one
// main loop takes.
__attribute__((section(".noinit.mtPlantFlag"))) volatile uint32_t plantFlag;
#endif

#if MT_PLANT_STACK
// Deep recursion in the main loop: 48 frames of at least 256 bytes, over 12 KB.
__attribute__((noinline)) static int plantRecurse(int depth)
{
    volatile uint8_t frame[256];
    frame[0] = static_cast<uint8_t>(depth);
    frame[255] = static_cast<uint8_t>(depth >> 8);
    if (depth == 0)
        return frame[0];
    return plantRecurse(depth - 1) + frame[255];
}
#endif

void mtPlantMain()
{
    static bool done = false;
    if (done)
        return;
    done = true;
#if MT_PLANT_SDRAM_CTOR
    plantCtor.b[0] = plantCtor.a;
#endif
#if MT_PLANT_SDRAM_DATA
    plantData[1] = plantData[0];
#endif
#if MT_PLANT_SDRAM_BSS
    plantBss[1] = plantBss[0] + 1;
#endif
#if MT_PLANT_JUNK_COUNT
    for (uint32_t i = 0; i < plantTable.count; i++)
        plantTable.items[i] = 0;
    plantTable.count = 0;
#endif
#if MT_PLANT_JUNK_FLAG
    for (uint32_t i = 0; i < (plantFlag & 0xFF); i++)
        __asm volatile("nop");
    plantFlag = 0;
#endif
#if MT_PLANT_STACK
    static volatile int sink;
    sink = plantRecurse(48);
#endif
}

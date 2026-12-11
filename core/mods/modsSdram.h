// Modular-Trackular mods. SPDX-License-Identifier: MIT
// A mod's global in SDRAM: MT_SDRAM(Type) name[...]; or MT_SDRAM_ALIGNED(32, Type) name[...];
//
// SDRAM works only once main has run BOARD_InitBootPeripherals (SEMC_Init): the boot header has no
// DCD (XIP_BOOT_HEADER_DCD_ENABLE=0). Static constructors run before main, so a global in SDRAM
// whose type needs one hangs the unit at boot, on a white screen. Arp Fill 1.0's first image did
// (docs/mt/PAST_FAILURES.md). A type with default member values gets a constructor, or its values
// are silently never set, since startup doesn't load or zero this region either.
//
// So the type must be trivially default-constructible: no constructor and no default member values.
// Keep such state as raw bytes and set it in the owner's init, as arpfillCe.cpp's writtenBytes does.
// tools/emu/test_static_init.py checks the built image for the same thing.
#pragma once

#include <type_traits>

#if defined(MT_HOST_TEST)
#define MT_SDRAM_SECTION
#else
#include <cr_section_macros.h>
#define MT_SDRAM_SECTION __NOINIT(EXTERNAL_RAM)
#endif

#define MT_SDRAM_CHECK(T)                                                                                 \
    static_assert(std::is_trivially_default_constructible<std::remove_all_extents_t<T>>::value,          \
                  "an SDRAM global's type can't have a constructor or default member values: they would " \
                  "run before main sets SDRAM up and hang the unit at boot (core/mods/modsSdram.h)")

#define MT_SDRAM(T)                                                                                       \
    MT_SDRAM_CHECK(T);                                                                                    \
    MT_SDRAM_SECTION T

#define MT_SDRAM_ALIGNED(A, T)                                                                            \
    MT_SDRAM_CHECK(T);                                                                                    \
    MT_SDRAM_SECTION alignas(A) T

// Modular-Trackular mods. SPDX-License-Identifier: MIT
//
// Project Templates: a project saved as a template is an ordinary project folder in
// /Templates; New from Template opens one as a new, unnamed project. CE's side is in the file
// manager and the File screen. Here: the switch, and the template's mods.bin.
//
// A template saved with Notes: Leave out keeps one empty pattern 1 and a song of pattern 1.
// Its mods.bin follows: records that hold something per pattern or per song position keep
// pattern 1's part only, or go.

#ifndef MODS_TEMPLATES_H_
#define MODS_TEMPLATES_H_

#include "mods.h"

#if MT_MODS

#include "modsStore.h"

namespace mods
{
namespace templates
{

// Its mods.bin record id, as the registry gives every mod one. Templates keeps nothing in
// mods.bin, so the record is never written.
constexpr uint8_t kRecord = static_cast<uint8_t>(Mod::templates) + 1;
constexpr uint8_t kRecordVersion = 0;

// A template's mods.bin without notes: Track Length's record keeps pattern 1's entry (none:
// the record goes), Color Song's record goes. Everything else is kept. True if store was
// changed. Main loop.
bool trimWithoutNotes(Store& store);

} // namespace templates
} // namespace mods

#endif // MT_MODS

#endif /* MODS_TEMPLATES_H_ */

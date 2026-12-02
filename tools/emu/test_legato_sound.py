# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Legato into the synths (sound test stage 1, docs/mt/SOUND_TEST_PLAN.md): the note order the mod
sends, played into CE's real synth host and every engine on the card, through the same port the
sequencer uses (Synth::triggerTestNote and sendMidiNoteOn with toSynth both go to the host's
midiAdapter). tools/emu/test_legato.py shows the sequencer sends that order; this shows what the
engines do with it.

For each engine (CE's, a black box, and ours), one voice (Polyphony 1):
1. CE's order: note 60, then at the G step note-off 60, note-on 62.
2. The mod's order: note 60, then note-on 62, note-off 60.
Then 62 is held, and ended by its own note-off.

Checks, from the audio only ("does a note end", not how the engine works):
- while 62 is held, the mod's order sounds: the old note's late note-off doesn't end the new note
  (an engine whose note-off ignores the pitch would go quiet here, unless the host holds it back);
- after 62's note-off, the mod's order ends no later than CE's order: nothing is left sounding.
WAVE and PHASE also run with Glide Mode Legato (their own parameter, 2).

Usage: python tools/emu/test_legato_sound.py build/emu/TrackerPlus_MT_full.axf
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sound_rig import psyn_header, synth_files  # noqa: E402
from test_synths import PHASE, WAVE, Rig  # noqa: E402

GLIDE_MODE = 35                     # WP_GLIDE_MODE, PP_GLIDE_MODE
LEGATO = 2.0
BEFORE, HELD, TAIL = 20, 30, 150    # blocks: note 60 alone, 62 held, after 62's note-off
WINDOW = 10                         # the last blocks of each part that are measured

failures: list[str] = []


def check(ok: bool, what: str) -> None:
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        failures.append(what)


def rms(x) -> float:
    return math.sqrt(sum(v * v for v in x) / len(x)) if x else 0.0


def play(axf, type_id: int, legato: bool, params=()) -> tuple[float, float]:
    r = Rig(axf)
    r.set_instrument(0, type_id)
    r.set_voices(0, 1)
    for pid, v in params:
        r.set_param(0, pid, v)
    r.blocks(2)
    r.note(0, 60, True)
    r.blocks(BEFORE)
    if legato:
        r.note(0, 62, True)
        r.note(0, 60, False)
    else:
        r.note(0, 60, False)
        r.note(0, 62, True)
    held, _ = r.blocks(HELD)
    r.note(0, 62, False)
    tail, _ = r.blocks(TAIL)
    n = len(held) // HELD
    return rms(held[-WINDOW * n:]), rms(tail[-WINDOW * n:])


def main() -> int:
    axf = Path(sys.argv[1])
    engines = []
    for name, data in sorted(synth_files().items()):
        h = psyn_header(data)
        engines.append((h["code_name"], h["type_id_play_tracker"], ()))
    engines += [("WAVE Legato", WAVE, ((GLIDE_MODE, LEGATO),)), ("PHASE Legato", PHASE, ((GLIDE_MODE, LEGATO),))]
    for name, type_id, params in engines:
        ce_held, ce_tail = play(axf, type_id, False, params)
        lg_held, lg_tail = play(axf, type_id, True, params)
        print(f"  {name}: held {lg_held:.0f} (CE's order {ce_held:.0f}), after {lg_tail:.0f} (CE's order {ce_tail:.0f})")
        if ce_held > 20:
            check(lg_held >= 0.5 * ce_held, f"{name}: the G note sounds while held")
        else:
            print(f"  {name}: quiet while held in CE's order too (a short sound): not compared")
        check(lg_tail <= ce_tail * 1.1 + 2, f"{name}: ends after its note-off, no later than CE's order")
    print(f"{len(failures)} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

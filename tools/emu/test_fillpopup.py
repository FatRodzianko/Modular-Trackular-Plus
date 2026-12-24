# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Arp Fill and TR T0T keep the pattern as it was in one copy (modsFillPopup.cpp): whichever way one opens and
closes, the copy it puts back must be its own.

Each opens over the other in the state the shared copy adds: one is still open, but something took CE's
fillState from it and the main loop hasn't run since, so its update() hasn't closed it. Without the guard
the second would copy the first one's preview as the pattern, and Cancel would leave it in the pattern.
Then what CE's saves and pattern loads get from the copy, with neither open and with each.

    python tools/emu/test_fillpopup.py <axf> <source project>

The source project is read only (make_trtot_test_projects.py copies it).
"""
from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_trtot_test_projects as projects  # noqa: E402
import test_arpfill_keys as ak  # noqa: E402
from test_arpfill_screen import open_arp  # noqa: E402
from test_trtot_screen import BEAT, BUTTON, KIT, TrUi  # noqa: E402

CANCEL, FILL = BUTTON[6], BUTTON[7]
NAMES = {"arpfill": "Arp Fill", "trtot": "TR T0T"}
FILL_STATES = {"arpfill": 2, "trtot": 3}
failures = 0


def check(cond: bool, name: str, detail: str = "") -> bool:
    global failures
    print(("PASS " if cond else "FAIL ") + name + (f" ({detail})" if detail else ""), flush=True)
    failures += not cond
    return cond


class Both:
    def __init__(self, axf: Path, folder: Path):
        self.u = u = TrUi(axf, folder)
        self.m = m = u.m
        check(u.start_project(folder.name), "the project opens on the Pattern screen")
        self.flag = {mod: u.sym(f"{mod}12_GLOBAL__N_16openedE") for mod in NAMES}
        self.copy = u.sym("11patternCopyE")
        self.fill_state = m.addr("patternEditor") + ak.FILL_STATE
        seq = m.addr("sequencer")
        words = struct.unpack("<604I", bytes(m.read(seq, 2416)))
        at = next(i for i in range(603) if words[i] > 0x20000000 and abs(words[i] - words[i + 1]) == ak.PATTERN_SIZE)
        self.current = seq + 4 * at                              # Sequencer::currentPattern

    def pattern(self) -> bytes:
        return bytes(self.m.read(self.m.r32(self.current), ak.PATTERN_SIZE))

    def copied(self) -> bytes:
        return bytes(self.m.read(self.copy, ak.PATTERN_SIZE))

    def open_now(self) -> list[str]:
        return [mod for mod, at in self.flag.items() if self.m.r8(at)]

    def call(self, name: str, *args: int) -> int:
        return self.m.call(self.m.addr(name), *args, max_insns=300_000_000)

    def open(self, mod: str) -> None:
        """With its button, and with something in its preview"""
        open_arp(self.u) if mod == "arpfill" else self.u.open_trtot()
        self.u.loops(20)
        check(self.open_now() == [mod], f"{NAMES[mod]} opens", str(self.open_now()))

    def tap(self, button: int) -> None:
        self.u.press(button)
        self.u.loops(10)


def kit(b: Both) -> None:
    """TR T0T's kit on S1 (PERC) and House 1, kept in the project, so its preview has hits (test_trtot_keys.py)"""
    u = b.u
    u.to_page(KIT)
    u.select(0)
    u.jog(-1)
    u.select(2)
    u.jog(1)
    u.to_page(BEAT)
    u.select(0)
    u.jog(1)


def one_over_the_other(b: Both, first: str, second: str, original: bytes) -> None:
    name = f"{NAMES[second]} over {NAMES[first]}"
    b.open(first)
    check(b.pattern() != original, f"{name}: the first one's preview is in the pattern")
    b.m.write(b.fill_state, bytes([0]))                          # and no main loop before the next line
    b.call(f"_ZN4mods{len(second)}{second}4openEv")
    check(b.open_now() == [second] and b.m.r8(b.fill_state) == FILL_STATES[second], f"{name}: only the second is open",
          f"{b.open_now()}, fillState {b.m.r8(b.fill_state)}")
    check(b.copied() == original, f"{name}: the copy is the pattern, not the first one's preview")
    b.u.loops(20)
    check(b.open_now() == [second], f"{name}: it stays open", str(b.open_now()))
    b.tap(CANCEL)
    check(not b.open_now() and b.m.r8(b.fill_state) == 0, f"{name}: Cancel closes it", str(b.open_now()))
    check(b.pattern() == original, f"{name}: after Cancel the pattern is as it was")


def hooks(b: Both, original: bytes) -> None:
    current = b.m.r32(b.current)
    other = b.m.r32(b.current + 4)
    save, load = "_ZN4mods17fillPatternToSaveEPv", "_ZN4mods21fillBeforePatternLoadEv"
    check(b.call(save, current) == current, "neither open: a save writes the pattern itself")
    b.call(load)
    check(b.pattern() == original and not b.open_now(), "neither open: a pattern load changes nothing")
    for mod, name in NAMES.items():
        b.open(mod)
        check(b.pattern() != original and b.call(save, current) == b.copy and b.copied() == original,
              f"{name} open: a save writes the pattern without the preview")
        check(b.call(save, other) == other, f"{name} open: a save of the other RAM pattern writes that one")
        b.call(load)
        check(not b.open_now() and b.pattern() == original, f"{name} open: a pattern load closes it as Cancel first")
        check(b.call(save, current) == current, f"{name} closed: a save writes the pattern itself again")
        b.u.loops(20)
    for mod, name in NAMES.items():                              # last: these change the pattern
        before = b.pattern()
        b.open(mod)
        shown = b.pattern()
        b.tap(FILL)
        check(not b.open_now() and b.pattern() == shown != before, f"{name}: Fill keeps the preview")


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    axf = Path(sys.argv[1])
    print(f"-- {axf.name} --")
    with tempfile.TemporaryDirectory() as tmp:
        folder = next(f for f in projects.make_all(Path(sys.argv[2]), Path(tmp)) if f.name == "TT4 Buttons")
        b = Both(axf, folder)
    original = b.pattern()
    b.open("trtot")
    kit(b)
    b.tap(CANCEL)
    check(b.pattern() == original, "TR T0T set up and cancelled: the pattern is as it was")
    one_over_the_other(b, "arpfill", "trtot", original)
    one_over_the_other(b, "trtot", "arpfill", original)
    hooks(b, original)
    print(f"{failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

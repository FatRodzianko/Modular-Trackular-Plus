# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""TR T0T by ear, as far as the emulator hears: the notes CE is told to play and to end.

The Kit page plays a row's sound while stopped, once, and ends it; never while playing, on All or on coming to
the page. Solo and Mute change what plays, end a Roll that's going, and Fill writes every row but the muted.

    python tools/emu/test_trtot_listen.py <axf> <source project>

The source project is only read. What this can't show: how it sounds.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_trtot_test_projects as projects  # noqa: E402
import test_trtot  # noqa: E402
from test_trtot import FILL, PLAY, Run, check  # noqa: E402
from test_trtot_screen import BEAT, BUTTON, DOWN, FX1, KIT, NOTE, RIGHT, STEPS, UP, pattern_steps  # noqa: E402

KICK, CLAP, OPEN_HAT, KICK_ACCENT = 60, 70, 66, 61      # House 1 on PERC
NOTE_OFF = 0xFC                                         # STEP_NOTE_OFF_DEFAULT
REST, LONG = 120, 600                                   # loops of about 2 ms: past 80 ms, past 800 ms


class Heard:
    def __init__(self, run: Run):
        self.run, self.offs = run, []
        run.r.watch(run.m.addr("_Z15sendMidiNoteOffhhhb"), lambda mm: self.offs.append(mm.arg(0) & 0xFF))
        self.sample_offs = []
        run.r.watch(run.m.addr("_ZN12playerEngine7noteOffEa"), lambda mm: self.sample_offs.append(1))

    def after(self, act, loops: int = REST):
        """(synth and MIDI notes, sample notes, note-offs) from doing act()"""
        for log in (self.run.midi, self.run.notes, self.offs, self.sample_offs):
            log.clear()
        act()
        self.run.u.loops(loops)
        return [n for n, _, _ in self.run.midi], list(self.run.notes), list(self.offs)


def offs_on(run: Run, track: int) -> list[int]:
    raw = run.raw()
    return [k for k, s in enumerate(run.steps(raw, track, 0x40)) if s[0] == NOTE_OFF - 256]


def test_perc(axf: Path, folder: Path) -> None:
    run = Run(axf, folder)
    u, h = run.u, Heard(run)
    check(run.open(), "TR T0T opens on TT1 PERC")
    u.to_page(KIT)
    u.select(0)
    u.jog(-8)
    u.select(2)
    on, _, _ = h.after(lambda: u.jog(1))
    check(on == [], "Row All, S1 on every row: nothing plays", str(on))
    u.to_page(STEPS)
    on, _, _ = h.after(lambda: u.to_page(KIT))
    check(on == [], "coming to the Kit page: nothing plays", str(on))
    on, _, offs = h.after(lambda: u.press(DOWN), LONG)
    check(on == [KICK] and offs.count(KICK) == 1, "Down to row 1: its kick once, and its note-off", f"{on} {offs}")
    on, _, _ = h.after(lambda: u.press(NOTE))
    check(on == [KICK_ACCENT], "Note: the accent sound", str(on))
    on, _, _ = h.after(lambda: u.press(NOTE))
    check(on == [KICK], "Note again: the normal sound", str(on))
    u.loops(LONG)
    on, _, _ = h.after(lambda: u.press(NOTE, shift=True))
    check(on == [KICK], "Shift + Note: the sound again", str(on))
    u.select(3)
    def spin():
        for _ in range(5):
            u.jog(1)
    on, _, _ = h.after(spin)
    check(on == [KICK + 5], "the jog through Sound: only the one it rests on", str(on))
    for _ in range(5):
        u.jog(-1)
    u.loops(LONG)

    # while playing: no preview
    u.to_page(BEAT)
    u.select(0)
    u.jog(1)                                            # House 1
    u.to_page(KIT)
    h.after(lambda: u.press(DOWN), 4)                   # a sound is about to play, and Play comes first
    u.press(PLAY)
    u.loops(40)
    on, _, _ = h.after(lambda: (u.press(DOWN), u.press(DOWN), u.press(DOWN), u.press(NOTE, shift=True)), LONG)
    check(on and set(on) <= {KICK, CLAP, OPEN_HAT}, "while playing, no sound but the beat's", str(sorted(set(on))))

    # Solo and Mute while it plays
    u.to_page(STEPS)
    for _ in range(9):
        u.press(UP)                                     # All, above row 1
    u.press(DOWN)                                       # KD
    check(u.var("allRows") == 0 and u.var("rowAt") == 0, "the cursor is on KD")
    u.press(BUTTON[0], shift=True)
    u.loops(200)
    on, _, _ = h.after(lambda: None, 1200)
    check(on and set(on) == {KICK}, "KD soloed: only the kick plays", str(sorted(set(on))))
    u.press(BUTTON[0], shift=True)
    u.press(BUTTON[1], shift=True)
    u.loops(200)
    on, _, _ = h.after(lambda: None, 1200)
    check(on and set(on) == {CLAP, OPEN_HAT}, "KD muted: the clap and the hat play", str(sorted(set(on))))
    check(offs_on(run, 0) == list(range(0, 0x40, 4)), "its hits are note-offs while TR T0T is open", str(offs_on(run, 0)))
    u.press(BUTTON[1], shift=True)

    # a Roll on the open hat ends when another row is soloed
    for _ in range(5):
        u.press(DOWN)                                   # OH
    for _ in range(2):
        u.press(RIGHT)
    u.hold(FX1)
    u.jog(11)
    u.let_go(FX1)
    u.jog(3)
    u.loops(700)
    on, _, _ = h.after(lambda: None, 1200)
    rolling = on.count(OPEN_HAT)
    for _ in range(5):
        u.press(UP)
    u.press(BUTTON[0], shift=True)
    u.loops(900)                                        # past the hat's next hit
    on, _, _ = h.after(lambda: None, 1200)
    check(rolling > 6 and OPEN_HAT not in on and KICK in on, "a Roll ends once its row is silent",
          f"{rolling} hats before, {on.count(OPEN_HAT)} after")

    # Fill: Solo doesn't count, Mute does
    for _ in range(2):
        u.press(DOWN)                                   # CP
    u.press(BUTTON[1], shift=True)                      # muted, KD still soloed
    u.press(PLAY)
    u.loops(20)
    u.press(BUTTON[FILL])
    u.loops(10)
    notes = pattern_steps(u)
    sounds = {t: {n[1] for n in v} for t, v in notes.items()}
    check(not run.is_open() and sounds == {1: {KICK}, 3: {OPEN_HAT}},
          "Fill: the kick on track 1 and the hat on 3; the muted clap's track 2 is empty", str(sounds))
    check(all(not offs_on(run, t) for t in range(16)), "no note-off is left in the pattern")
    check(run.open(), "TR T0T opens again")
    check(u.var("soloRows") == 0, "Solo is off again")
    u.to_page(STEPS)
    strings = u.r.shoot().strings()
    check(strings.count("Mute") == 1, "the mute is kept", str(strings[:24]))
    u.to_page(KIT)
    check("Muted" in u.r.shoot().strings(), "the Kit page says Muted under Plays on")


def test_samples(axf: Path, folder: Path) -> None:
    run = Run(axf, folder)
    u, h = run.u, Heard(run)
    check(run.open(), "TR T0T opens on TT2 Samples")
    u.to_page(KIT)
    u.select(2)
    _, notes, _ = h.after(lambda: u.jog(4))
    check([n[1:] for n in notes] == [(0, KICK)], "row 1 on instrument 01: the sample at C5", str(notes))
    _, notes, _ = h.after(lambda: u.jog(11))
    check([n[1:] for n in notes] == [(11, 24)], "on instrument 12: slice 1", str(notes))
    h.sample_offs.clear()
    u.loops(LONG)
    check(len(h.sample_offs) >= 1, "and its note-off")
    before = run.raw()
    h.after(lambda: u.press(NOTE, shift=True), 60)
    _, _, _ = h.after(lambda: u.press(BUTTON[6]), 20)
    check(len(h.sample_offs) >= 1 and not run.is_open(), "Cancel ends a sound that's playing")
    check(run.raw() == before, "hearing sounds writes nothing into the pattern")


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    axf, source = Path(sys.argv[1]), Path(sys.argv[2])
    with tempfile.TemporaryDirectory() as tmp:
        made = {f.name: f for f in projects.make_all(source, Path(tmp))}
        test_perc(axf, made["TT1 PERC"])
        test_samples(axf, made["TT2 Samples"])
    print(f"{test_trtot.failures} failures")
    return 1 if test_trtot.failures else 0


if __name__ == "__main__":
    sys.exit(main())

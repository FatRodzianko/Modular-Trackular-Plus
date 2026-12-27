# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Every button of the Tracker+, and three of its pads, on every page and state of TR T0T, tapped, held and
with Shift, stopped and playing, in the boot rig (docs/mt/TRTOT_PLAN.md 13, item 5).

Arp Fill's diag13 unit run found CE's own Fill opening over Arp Fill when FX1 was held, and Arp Fill couldn't
be opened again until power-off (docs/mt/PAST_FAILURES.md). TR T0T shares CE's hooks with Arp Fill, so each
press here starts from the same memory and card (Arp Fill's test's Snapshot): TR T0T open on "TT1 PERC" with
the kit on S1 (PERC) and House 1, on one page or with one of its questions or lists up. After it:

1. TR T0T is either open on the Pattern screen (its flag, CE's fillState 3, its title, its labels, edit
   mode on, no step popup) or closed (the flag, fillState 0, nothing of it on the screen). Never one without
   the other, and never CE's Fill (1) or Arp Fill (2) over it.
2. Open, the pattern holds the preview. Closed, it's the pattern as it was, or the fill after Fill.
3. Cancel puts the pattern back; back on the Pattern screen, TR T0T opens again, and Cancel puts it back.

    python tools/emu/test_trtot_keys.py <axf> <source project> [--places 0,1] [--states stopped,playing]
        [--how tap,hold,shift] [--report <file>] [--shots <folder>]

The source project is read only.
"""
from __future__ import annotations

import argparse
import struct
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_trtot_test_projects as projects  # noqa: E402
import test_arpfill_keys as ak  # noqa: E402
from test_arpfill_keys import KEYS, PADS, Snapshot, same_picture  # noqa: E402
from test_arpfill_screen import BORDER, BORDER_EDGES, labels  # noqa: E402
from test_trtot_screen import BEAT, BUTTON, DELETE, INSTRUMENT, KIT, LIBRARY, NOTE, PATTERN, REC, SHIFT, SONG, STEPS, \
    TITLES, UP, FX1, TrUi  # noqa: E402

EDIT_MODE, FILL_STATE, ACTION_PAGE = ak.EDIT_MODE, ak.FILL_STATE, ak.ACTION_PAGE
PLAY, CANCEL, FILL = ak.PLAY, ak.CANCEL, ak.FILL
DOWN, INSERT = ak.DOWN, ak.INSERT
TRTOT_BUTTON = 2                         # its button on page 3 in "TT1 PERC", the only mod button on
PLACES = TITLES + ("the name keyboard", "the delete question", "Kit, the instrument list held",
                   "Kit, the sound list held", "Steps, the Fx list held", "Kit, the accent sound", "Kit, the Row list held",
                   "Steps, a row soloed and muted", "Steps, on All", "Beat, on Length",
          "Steps, on Humanize", "Steps, on All and Humanize")
PLACE_PAGE = (BEAT, STEPS, KIT, LIBRARY, LIBRARY, LIBRARY, KIT, KIT, STEPS, KIT, KIT, STEPS, STEPS, BEAT, STEPS, STEPS)
HELD_BY = {6: INSTRUMENT, 7: BUTTON[3], 8: FX1, 10: BUTTON[0]}
DIALOG_NAME, DIALOG_DELETE = 1, 3        # trtotCe.cpp's Dialog

failures = 0


def check(cond: bool, name: str, detail: str = "") -> bool:
    global failures
    if not cond:
        failures += 1
        print(f"FAIL {name}" + (f" ({detail})" if detail else ""), flush=True)
    return cond


class Keys:
    def __init__(self, axf: Path, folder: Path):
        self.u = u = TrUi(axf, folder)
        self.m = m = u.m
        self.ok = u.start_project("TT1 PERC")
        self.opened = u.sym("trtot12_GLOBAL__N_16openedE")
        self.page = u.sym("trtot12_GLOBAL__N_14pageE")
        self.dialog = u.sym("trtot12_GLOBAL__N_16dialogE")
        self.editor, self.interface = m.addr("patternEditor"), m.addr("mtInterface")
        self.popups = m.addr("mtPopups")
        self.step_popup = m.addr("_ZN15InterfacePopups17getStepPopupStateEv")
        self.modules = {s.addr: n for n, s in u.r.syms.items() if not s.is_func and s.size > 20 and 0x20000000 <= s.addr < 0x90000000}
        seq = bytes(m.read(m.addr("sequencer"), 2416))
        words = struct.unpack(f"<{len(seq) // 4}I", seq)
        at = [i for i in range(len(words) - 1) if words[i] > 0x20000000 and abs(words[i] - words[i + 1]) == ak.PATTERN_SIZE]
        self.current = m.addr("sequencer") + 4 * at[0]          # Sequencer::currentPattern
        self.tracker_pattern = m.addr("_ZN14cPatternEditor14trackerPatternE")

    def raw(self) -> bytes:
        """The RAM pattern's tracks, as its file has them"""
        return bytes(self.m.read(self.m.r32(self.current) + ak.TRACKS_AT, ak.PATTERN_SIZE - ak.TRACKS_AT))

    def pattern(self) -> bytes:
        notes = __import__("test_trtot_screen").pattern_steps(self.u, 0x40)
        return repr(sorted(notes.items())).encode()

    def module(self) -> str:
        return self.modules.get(self.m.r32(self.interface + ak.ON_SCREEN_MODULE), "?")

    def state(self) -> tuple:
        m = self.m
        return (m.r8(self.opened), m.r8(self.editor + FILL_STATE), m.r8(self.editor + EDIT_MODE),
                m.call(self.step_popup, self.popups) & 0xFF)

    tap = ak.Keys.tap
    hold = ak.Keys.hold
    settle = ak.Keys.settle

    def open_trtot(self) -> bool:
        m = self.m
        if not m.r8(self.editor + EDIT_MODE):
            self.tap(REC)
        for _ in range(4):
            if m.r8(self.editor + ACTION_PAGE) == 2:
                break
            self.tap(BUTTON[7])
        self.tap(BUTTON[TRTOT_BUTTON])
        return m.r8(self.opened) == 1 and m.r8(self.editor + FILL_STATE) == 3

    def to_page(self, page: int) -> bool:
        for _ in range(4):
            if self.m.r8(self.page) == page:
                return True
            self.tap(BUTTON[5])
        return self.m.r8(self.page) == page


def title(frame) -> str:
    return next((t.strip()[len("TR T0T: "):] for t in frame.strings() if t.strip().startswith("TR T0T: ")), "")


def setup(k: Keys) -> None:
    """The kit on S1 (PERC), every row; House 1; the frame back on Row 1"""
    u = k.u
    k.to_page(KIT)
    u.select(0)
    u.jog(-1)
    u.select(2)
    u.jog(1)
    u.select(0)
    u.jog(1)
    k.to_page(BEAT)
    u.select(0)
    u.jog(1)


def enter(k: Keys, place: int) -> None:
    u = k.u
    if place == 4 or place == 5:
        k.tap(BUTTON[3])                 # Save
        k.tap(DOWN)
        k.tap(INSERT)                    # a letter: CE takes no empty name
        if place == 5:
            k.tap(BUTTON[7])
            u.loops(40)
            u.select(1)
            k.tap(DELETE)
        k.settle()
        want = DIALOG_NAME if place == 4 else DIALOG_DELETE
        check(k.m.r8(k.dialog) == want, f"{PLACES[place]} is up", str(k.m.r8(k.dialog)))
    elif place in HELD_BY:
        u.hold(HELD_BY[place])
    elif place == 9:
        k.tap(NOTE)
        check("Acc. Instr." in labels(u.r.shoot()), "the accent view is up")
    elif place == 11:
        k.tap(BUTTON[0], True)
        k.tap(BUTTON[1], True)
        check("Solo: KD   Shift+Row: off" in u.r.shoot().strings() and u.var("soloRows") == 1, "KD is soloed and muted")
    elif place == 12:
        u.press(UP)
        u.select(1)
        check("All" in labels(u.r.shoot()) and u.var("allRows") == 1, "the Steps page is on All")
    elif place == 13:
        u.select(3)
        u.jog(16)
        check(u.var("column") == 3 and "17-32" in u.r.shoot().strings(), "Length is 32")
    elif place in (14, 15):
        if place == 15:
            u.press(UP)
        k.tap(BUTTON[2], True)
        u.jog(20)
        check("Humanize" in labels(u.r.shoot()) and u.var("humanizeOn") == 1 and u.var("allRows") == place - 14,
              "the column is Humanize, at 20 %")


class Case:
    def __init__(self, k: Keys, place: str, original: bytes, playing: bool, page: int, dialog: int, start, held):
        self.k, self.place, self.original, self.playing = k, place, original, playing
        self.page, self.dialog, self.labels, self.picture, self.held = page, dialog, labels(start), start, held

    def run(self, snap: Snapshot, key: int, how: str, shots: Path | None) -> str:
        k, m = self.k, self.k.m
        snap.restore()
        name = f"{self.place}, {'Shift + ' if how == 'shift' else ''}{KEYS[key]} {'held' if how == 'hold' else 'tapped'}"
        preview = k.pattern()
        done = "?"
        try:
            k.hold(key) if how == "hold" else k.tap(key, how == "shift")
            k.settle()
            if self.held is not None and self.held in k.u.r.held:
                k.u.let_go(self.held)
                k.settle()
            opened, fill, edit, step = k.state()
            frame = k.u.r.shoot()
            if shots:
                frame.save(shots / f"{name.replace(', ', '_').replace(' ', '_').replace('+', '')}.png")
            module, border = k.module(), sum(frame.count_color(BORDER, e) for e in BORDER_EDGES)
            check(bool(opened) == (fill == 3) and fill in (0, 3) and not (opened and module != "patternEditor"),
                  f"{name}: TR T0T's flag and CE's fillState agree", f"opened {opened}, fillState {fill}, on {module}")
            check(step == 0, f"{name}: no step popup is left open", str(step))
            check(border == 0, f"{name}: no cyan border (that's Arp Fill's Pattern page)", str(border))
            now = k.pattern()
            if opened:
                page, dialog = m.r8(k.page), m.r8(k.dialog)
                want = "Kit, Accent" if TITLES[page] == "Kit" and k.u.var("accentView") else TITLES[page]
                check(dialog != 0 or title(frame) == want, f"{name}: the title is the page's",
                      f"{title(frame)!r}, want {want!r}")
                check(dialog != 0 or {"More", "Cancel", "Fill"} <= set(labels(frame)), f"{name}: TR T0T's labels",
                      str(labels(frame)))
                check(edit == 1, f"{name}: edit mode stays on")
                check(now != self.original, f"{name}: the pattern holds the preview")
                done = "nothing" if (page, dialog) == (self.page, self.dialog) and labels(frame) == self.labels \
                    and now == preview else f"stays open: {title(frame) or 'a question'}"
                if done == "nothing" and not self.playing and key != PLAY and not same_picture(frame, self.picture):
                    done = "changes the page's drawing"
            else:
                filled = key == FILL and self.dialog == 0
                check((now != self.original) == filled, f"{name}: the pattern is {'the fill' if filled else 'as it was'}")
                check(title(frame) == "", f"{name}: nothing of TR T0T is left on the screen", title(frame))
                done = f"closes, pattern {'filled' if filled else 'put back'}, on {module}"
            self.again(name, fresh=not (key == FILL and self.dialog == 0))
            check(len(k.u.r.failures) == snap.failures, f"{name}: no assert and no failed malloc", str(k.u.r.failures[-2:]))
        except Exception as e:  # noqa: BLE001  an emulated crash is a result: the next case restores the memory
            check(False, f"{name}: runs", str(e)[:200])
            done = "stops the firmware"
        return done

    def again(self, name: str, fresh: bool) -> None:
        """Cancel, leave, come back: TR T0T must open and Cancel as at first"""
        k = self.k
        if k.m.r8(k.opened):
            if k.m.r8(k.dialog):
                k.tap(BUTTON[CANCEL])
            k.tap(BUTTON[CANCEL])
            k.settle()
            check(not k.m.r8(k.opened) and k.m.r8(k.editor + FILL_STATE) == 0, f"{name}: then Cancel closes TR T0T")
            if fresh:
                check(k.pattern() == self.original, f"{name}: then Cancel puts the pattern back")
        elif ak.STOPS in (f := k.u.r.shoot()).strings():
            k.tap(BUTTON[next(int(x) // 100 for x, _, _, t, _ in f.texts if t == "Yes")])
            k.settle()
        k.tap(SONG)
        k.settle()
        k.tap(PATTERN)
        k.settle()
        if not check(k.module() == "patternEditor", f"{name}: back to the Pattern screen", k.module()):
            return
        before = k.pattern()
        if check(k.open_trtot(), f"{name}: TR T0T opens again", str(k.state())):
            check(k.pattern() != self.original or not fresh, f"{name}: with its preview")
            k.tap(BUTTON[CANCEL])
            k.settle()
            check(k.pattern() == before, f"{name}: and Cancel puts the pattern back")


def events(k: Keys, base: Snapshot, shots: Path | None) -> None:
    """What isn't a button, each with TR T0T open on Beat and on Steps (Arp Fill's test's events)"""
    m, u, r = k.m, k.u, k.u.r
    fm, seq = m.addr("newFileManager"), m.addr("sequencer")
    number = lambda: m.r8(m.addr("mtProject") + ak.ACTUAL_PATTERN)  # noqa: E731
    workspace = lambda n: bytes(r.sd.files[f"Workspace/patterns/pattern_{n:02d}.mtp"])[ak.TRACKS_AT:]  # noqa: E731
    same = ak.same_steps
    base.restore()
    k.tap(BUTTON[CANCEL])
    k.settle()
    original = k.raw()
    base.restore()

    def opened() -> bool:
        return m.r8(k.opened) == 1 and m.r8(k.editor + FILL_STATE) == 3

    def closed() -> bool:
        return m.r8(k.opened) == 0 and m.r8(k.editor + FILL_STATE) == 0

    def clean(name: str) -> None:
        f = r.shoot()
        check(closed() and title(f) == "", f"{name}: closed, and nothing of it on the screen", f"{k.state()}, {title(f)}")

    def opens(name: str) -> None:
        if k.module() != "patternEditor":
            k.tap(PATTERN)
            k.settle()
        before = k.raw()
        if check(k.open_trtot(), f"{name}: TR T0T opens again", str(k.state())):
            check(k.raw() != before, f"{name}: with its preview")
            k.tap(BUTTON[CANCEL])
            k.settle()
            check(k.raw() == before, f"{name}: and Cancel puts the pattern back")

    def start(page: int) -> None:
        base.restore()
        k.to_page(page)
        k.settle()

    changed = lambda: m.call(m.addr("_ZN12cFileManager29setActualPatternStructChangedEv"), fm)  # noqa: E731
    for page in (BEAT, STEPS):
        on = f"{TITLES[page]}: "

        start(page)
        changed()
        m.call(m.addr("_ZN9Sequencer27requestStoppedPatternSwitchEh"), seq, 2)
        u.loops(40)
        check(number() == 2, f"{on}a Program Change goes to pattern 2", str(number()))
        clean(f"{on}a Program Change")
        check(same(workspace(1), original), f"{on}a Program Change: pattern 1's file has no preview")
        check(same(k.raw(), workspace(2)), f"{on}a Program Change: pattern 2 is its file")
        opens(f"{on}after a Program Change")

        start(page)
        preview = k.raw()
        step = bytes(m.read(k.tracker_pattern + ak.ACTUAL_STEP, 2))
        for note in ("_ZN9Sequencer12handleNoteOnEhhas", "_ZN9Sequencer13handleNoteOffEhhhs"):
            m.call(m.addr("_Z13sendSelectionv"))
            m.call(m.addr(note), seq, ak.OUTSIDE, 60, 100, 160)
            u.loops(8)
        m.call(m.addr("_ZN14cPatternEditor24moveCursorByStepParallelEv"), k.editor)
        u.loops(4)
        check(opened() and k.raw() == preview, f"{on}a MIDI note leaves the preview as it is", str(k.state()))
        check(bytes(m.read(k.tracker_pattern + ak.ACTUAL_STEP, 2)) == step, f"{on}a MIDI note leaves the cursor where it was")
        k.tap(BUTTON[CANCEL])
        k.settle()
        check(k.raw() == original, f"{on}a MIDI note, then Cancel: the pattern is as it was")

        start(page)
        changed()
        m.call(m.addr("_ZN12cFileManager18flushWorkspaceSaveEv"), fm, max_insns=2_000_000_000)
        check(same(workspace(1), original), f"{on}a save while open writes the pattern without the preview")
        check(opened(), f"{on}a save leaves TR T0T open", str(k.state()))
        k.tap(BUTTON[FILL])
        k.settle()
        filled = k.raw()
        m.call(m.addr("_ZN12cFileManager18flushWorkspaceSaveEv"), fm, max_insns=2_000_000_000)
        check(filled != original and same(workspace(1), filled), f"{on}after Fill a save writes the beat")

        start(page)
        m.call(m.addr("_ZN12cFileManager22stopOperationWithErrorEh"), fm, ak.FM_SAVE_ERROR)
        u.loops(40)
        clean(f"{on}a file error")
        check(k.raw() == original, f"{on}a file error: the pattern is as it was")
        opens(f"{on}after a file error")

        if page == BEAT:
            for key in (18, 19, 20, 21):             # a step key held while TR T0T's button is pressed
                base.restore()
                k.tap(BUTTON[CANCEL])
                k.settle()
                for _ in range(4):
                    if m.r8(k.editor + ACTION_PAGE) != 2:
                        k.tap(BUTTON[7])
                for held in (30, 250):
                    snap = Snapshot(u)
                    r.press(key)
                    u.loops(held // ak.BLOCK_MS + 1)
                    was = k.raw()
                    r.press(BUTTON[TRTOT_BUTTON])
                    u.loops(250)
                    r.release(BUTTON[TRTOT_BUTTON])
                    r.release(key)
                    u.loops(20)
                    name = f"{KEYS[key]} held {held} ms before TR T0T's button"
                    _, fill, _, popup = k.state()
                    check(opened() or closed(), f"{name}: open or closed, not between", str(k.state()))
                    check(popup == 0 and fill in (0, 3), f"{name}: no popup and no Fill over it", str(k.state()))
                    if opened():
                        k.tap(BUTTON[CANCEL])
                        k.settle()
                        check(k.raw() == was, f"{name}: Cancel puts the pattern back")
                    opens(name)
                    snap.restore()

        for late in (False, True):
            name = f"{on}a queued pattern, opened {'after' if late else 'before'} its load"
            start(page)
            if late:
                k.tap(BUTTON[CANCEL])
                k.settle()
            k.tap(PLAY)
            m.call(m.addr("_ZN9Sequencer27requestStoppedPatternSwitchEh"), seq, 2)
            loaded = m.addr("_ZN12cFileManager18isPatternPreloadedEh")
            for _ in range(6000):
                u.loops(1)
                if m.call(loaded, fm, 2) & 0xFF:
                    break
            if late:
                for _ in range(4):
                    if m.r8(k.editor + ACTION_PAGE) != 2:
                        k.tap(BUTTON[7])
                m.call(m.addr("_ZN4mods5trtot4openEv"), max_insns=50_000_000)
                check(number() == 1 and opened(), f"{name}: open on pattern 1 with pattern 2 loaded", f"{number()}, {k.state()}")
            for _ in range(3000):
                u.loops(1)
                if number() == 2:
                    break
            u.loops(40)
            check(number() == 2, f"{name}: pattern 2 plays", str(number()))
            clean(name)
            check(same(k.raw(), workspace(2)), f"{name}: pattern 2 is its file, untouched")
            check(same(workspace(1), original), f"{name}: pattern 1's file has no preview")
            k.tap(PLAY)
            k.settle()
            opens(name)

        for what, on_, off in (("the card pulled", ("_Z18onSDCardSlotChangeb", 0), None),
                               ("USB storage", ("_ZN9Interface22handleFileTransferModeEh", 1), ("Exit", 0)),
                               ("the power button, let go", ("_Z19onPowerButtonChangei", 1),
                                ("_Z19onPowerButtonChangei", 0))):
            start(page)
            for symbol, value in (s for s in (on_, off) if s):
                if symbol == "Exit":
                    k.tap(BUTTON[next(int(x) // 100 for x, _, _, t, _ in r.shoot().texts if t == "Exit")])
                    u.loops(60)
                    continue
                args = (k.interface, value) if "Interface" in symbol else (value,)
                m.call(m.addr(symbol), *args, max_insns=2_000_000_000)
                u.loops(60)
            if off is None:
                check(closed() and k.raw() == original, f"{on}{what}: closed, the pattern as it was", str(k.state()))
                continue
            if k.module() != "patternEditor":
                k.tap(PATTERN)
                k.settle()
            check(k.module() == "patternEditor", f"{on}{what}: back on the Pattern screen", k.module())
            clean(f"{on}{what}")
            check(k.raw() == original, f"{on}{what}: the pattern is as it was")
            opens(f"{on}{what}")

        for value in (0, 1, 2):                      # CE's Fill or Arp Fill taking fillState: TR T0T closes itself
            start(page)
            m.write(k.editor + FILL_STATE, bytes([value]))
            u.loops(20)
            check(m.r8(k.opened) == 0, f"{on}fillState {value} under it: TR T0T closes", str(k.state()))
            check(k.raw() == original, f"{on}fillState {value} under it: the pattern is as it was")
            m.write(k.editor + FILL_STATE, bytes([0]))
            u.loops(4)
            opens(f"{on}fillState {value} under it")

    start(BEAT)
    k.tap(BUTTON[CANCEL])
    k.settle()
    k.tap(PLAY)
    m.call(m.addr("_ZN9Sequencer20enterPerformanceModeEv"), seq)
    m.write(m.addr("mtProject") + ak.PERF_TRACKS, struct.pack("<2H", 1, 2))
    was = m.r32(k.current), k.raw()
    for _ in range(4):
        if m.r8(k.editor + ACTION_PAGE) != 2:
            k.tap(BUTTON[7])
    k.tap(BUTTON[TRTOT_BUTTON])
    k.settle()
    check(closed() and (m.r32(k.current), k.raw()) == was, "with performance tracks loaded TR T0T doesn't open",
          str(k.state()))
    print(f"events: done, {failures} failures so far", flush=True)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("axf", type=Path)
    a.add_argument("project", type=Path)
    a.add_argument("--report", type=Path)
    a.add_argument("--shots", type=Path)
    a.add_argument("--places", default=",".join(str(i) for i in range(len(PLACES))))
    a.add_argument("--keys", default=",".join(str(i) for i in KEYS))
    a.add_argument("--how", default="tap,hold,shift")
    a.add_argument("--states", default="stopped,playing")
    a.add_argument("--events", nargs="?", const="yes", help="also MIDI, pattern switches, saves and the card; 'only' them")
    args = a.parse_args()
    print(f"-- {args.axf.name} --")
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = next(f for f in projects.make_all(args.project, Path(tmp)) if f.name == "TT1 PERC")
        k = Keys(args.axf, folder)
    check(k.ok, "the project opens on the Pattern screen")
    original = k.pattern()
    check(k.open_trtot(), "TR T0T opens")
    setup(k)
    check(k.pattern() != original, "with S1 on every row and House 1, the pattern holds the preview")
    k.u.r.shoot()
    base = Snapshot(k.u)
    if args.events:
        events(k, base, args.shots)
        if args.events == "only":
            print(f"{failures} failures")
            return 1 if failures else 0
    rows: dict[tuple, dict] = {}
    count = 0
    keys = [int(x) for x in args.keys.split(",")]
    for at in (int(x) for x in args.places.split(",")):
        for state in args.states.split(","):
            base.restore()
            check(k.to_page(PLACE_PAGE[at]), f"to {TITLES[PLACE_PAGE[at]]}")
            enter(k, at)
            if state == "playing":
                k.tap(PLAY)
            k.settle()
            place = PLACES[at] + (", playing" if state == "playing" else "")
            snap = Snapshot(k.u)
            held = HELD_BY.get(at)
            if held is not None:
                k.u.let_go(held)
                k.settle()
            case = Case(k, place, original, state == "playing", PLACE_PAGE[at], k.m.r8(k.dialog), k.u.r.shoot(), held)
            for key in keys:
                for how in args.how.split(","):
                    if how == "shift" and key == SHIFT:
                        continue
                    failed = failures
                    done = case.run(snap, key, how, args.shots)
                    rows.setdefault((place, key), {})[how] = done + (" **FAIL**" if failures > failed else "")
                    count += 1
            print(f"{place}: done, {failures} failures so far", flush=True)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        with args.report.open("w", encoding="utf-8") as f:
            for place in dict.fromkeys(p for p, _ in rows):
                f.write(f"\n## {place}\n\n| Button | Tapped | Held | With Shift |\n|---|---|---|---|\n")
                for (p, key), r in rows.items():
                    if p == place:
                        f.write(f"| {KEYS[key]} | {r.get('tap', '')} | {r.get('hold', '')} | {r.get('shift', '')} |\n")
    print(f"{count} presses, {failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

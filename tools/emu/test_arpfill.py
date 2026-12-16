# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""Arp Fill checks on full Tracker+ builds (docs/mt/ARPFILL_PLAN.md, section 12.2).

(d) CE's own timing, which Arp Fill's writing relies on (plan 6.2 and 6.5): a note on a step with
    Micro-move starts late by CE's map(m + 1, 0, 100, 1, 48) microsteps, and an OFF step with
    Micro-move ends the note late by the same amount. Run on plain CE (MT_NO_MODS) and on the mods
    build. The sequencer runs in time, as the audio interrupt runs it, and what it sends is caught at
    sendMidiNoteOn and sendMidiNoteOff (the Legato rig's Rig).

(m) The Library on the fake card: Save through CE's name keyboard, saving over a name after the
    confirm, a power cut's leftovers put right (a .bak with no file is the old file; a .tmp goes),
    Delete after the confirm, Save greyed while the card is lent as USB storage.
(n) Arp Fill's own control (page dots, chord row, step row) at its largest: 8 chords with an order and
    start each, 32 rhythm steps with an instrument each. An upper bound per call, as
    test_masterfx_rig.py counts it (text 24 B + 12 B a character, other commands 4 B).
(p) The buttons: pressing the button of the column with the red frame goes one value on and from the
    last to the first, as CE's Fill, for every setting on every page; the frame never goes on Save,
    Add or Delete; the Library's Delete acts on the list with the frame; the Delete key presses the
    page's Delete, is backspace on the name keyboard and does nothing on the other pages.
(a, b, c, e, o) Arp Fill on CE's own Pattern screen code (mods build only): the page 3 button's
    open on the cursor's track and on a selection, the preview written from the copy (notes, m, V,
    q, the fill's instrument, the FX kept and removed), a jog's rewrite, Cancel putting the pattern
    back byte for byte, Fill with one Undo revision, the pattern-load guard, a rhythm step's own
    instrument and the fallback on tracks 9-16, More and Shift + More. The display and the buttons'
    binding are caught (test_tracklen.py's Screen); what's written is compared with
    tools/docs/arpfill_model.py.

Usage: python tools/emu/test_arpfill.py <axf> [<axf> ...]
       (the open/Fill checks run on builds that have Arp Fill)
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "docs"))
from test_legato import MIDI1, NOTE_OFF, PLAIN, Rig  # noqa: E402
import test_tracklen as tl  # noqa: E402
import test_step0 as step0  # noqa: E402
from test_step0 import FakeSd  # noqa: E402
from sound_rig import SoundRig  # noqa: E402
import arpfill_model as model  # noqa: E402

SETTINGS_SIZE = 196              # sizeof(arpfill::Settings): its two names are 33 bytes each

ARPFILL_ID = 18                 # Mod::arpfill
FX_CHANCE, FX_VOLUME, FX_GATE = 4, 18, 20
SHIFT = 29                      # interfaceButtonShift
MIDI_INSTR = 48                 # MIDI 1 (kSampleInstrumentsCount)

failures = 0


def check(cond: bool, name: str, detail: str = "") -> None:
    global failures
    print(("PASS " if cond else "FAIL ") + name + (f" ({detail})" if detail else ""))
    if not cond:
        failures += 1


def micro_delay(m: int) -> int:
    """CE's Micro-move: map(m + 1, 0, 100, 1, 48) microsteps, integer"""
    return 1 + (m + 1) * 47 // 100


def first(log, kind, note):
    return next((b for b, k, n, _, _ in log if k == kind and n == note), None)


def test_micromove_off(axf: Path) -> None:
    r = Rig(axf)
    step = PLAIN                      # blocks a step
    micro = step / 48                 # blocks a microstep
    tol = 1.5                         # blocks: a message lands in the block its microstep falls in
    # A: note at 0, plain OFF at 2. B: note at 4, OFF at 6 with m. C: note at 8 with m, OFF at 10 with m.
    r.clear(16)
    r.put(0, note=60, instrument=MIDI1)
    r.put(2, note=NOTE_OFF, instrument=MIDI1)
    r.put(4, note=62, instrument=MIDI1)
    r.put(6, note=NOTE_OFF, instrument=MIDI1, micromove=49)
    r.put(8, note=64, instrument=MIDI1, micromove=19)
    r.put(10, note=NOTE_OFF, instrument=MIDI1, micromove=78)
    log = r.take(14)
    on_a, off_a = first(log, "on", 60), first(log, "off", 60)
    on_b, off_b = first(log, "on", 62), first(log, "off", 62)
    on_c, off_c = first(log, "on", 64), first(log, "off", 64)
    print(f"  {axf.name}: blocks a step {step:.2f}; A on {on_a} off {off_a}; B on {on_b} off {off_b}; "
          f"C on {on_c} off {off_c}")
    if None in (on_a, off_a, on_b, off_b, on_c, off_c):
        check(False, f"{axf.name}: every note played and ended", str(log))
        return
    base = on_a                       # step 0's start, as the rig sees it
    check(abs((off_a - base) - 2 * step) <= tol, f"{axf.name}: a plain OFF ends the note on its step",
          f"{off_a - base} blocks, want {2 * step:.1f}")
    want_b = 6 * step + micro_delay(49) * micro
    check(abs((off_b - base) - want_b) <= tol, f"{axf.name}: an OFF with m 49 ends the note half a step late",
          f"{off_b - base} blocks, want {want_b:.1f}")
    want_on_c = 8 * step + micro_delay(19) * micro
    check(abs((on_c - base) - want_on_c) <= tol, f"{axf.name}: a note with m 19 starts late",
          f"{on_c - base} blocks, want {want_on_c:.1f}")
    want_off_c = 10 * step + micro_delay(78) * micro
    check(abs((off_c - base) - want_off_c) <= tol, f"{axf.name}: an OFF with m 78 ends the note late",
          f"{off_c - base} blocks, want {want_off_c:.1f}")


# ---- (a, b, c, e, o) the Pattern screen ---------------------------------------------------------
class Ui:
    """Arp Fill on cPatternEditor, with the display and the buttons' binding caught."""

    def __init__(self, axf: Path):
        self.r = r = tl.Rig(axf)
        self.s = tl.Screen(r)
        m = self.m = r.m
        self.press: dict[int, int] = {}
        m.stub_function(m.addr("_ZN14InputProcessor12setButtonObjEhhPFvvE"),
                        lambda mm: self.press.__setitem__(mm.arg(1), mm.arg(3)))
        self.undo = 0
        self.changed = 0
        m.stub_function(m.addr("_ZN12cFileManager24storePatternUndoRevisionEv"), self._undo)
        m.stub_function(m.addr("_ZN12cFileManager29setActualPatternStructChangedEv"), self._changed)
        for name in m.elf.symbols:
            if name.startswith(("_ZN14cPatternEditor5start", "_ZN14cPatternEditor13hideFillPopup",
                                "_ZN14cPatternEditor19fillInstrumentNames", "_ZN14cPatternEditor14focusOnPattern",
                                "_ZN14cPatternEditor14refreshPattern", "_ZN8cDisplay18synchronizeRefresh")):
                if m.elf.symbols[name].is_func:
                    m.stub_function(m.addr(name), lambda mm: 0)
        # The pads' lights: the real boot gives padsBacklight its Leds (test_arpfill_screen.py boots); this
        # rig doesn't, so they're caught: (kind, pad) for each set, ("clear",) for a clear
        self.lights: list[tuple] = []
        for name, sy in m.elf.symbols.items():
            if name.startswith("_ZN16cMtPadsBacklight") and sy.is_func:
                kind = "back" if "setBackLayer" in name else "front" if "setFrontLayer" in name else \
                    "clear" if "clearGlobalPads" in name else None
                m.stub_function(sy.addr, lambda mm, k=kind: self.lights.append((k, mm.arg(3))) if k else None)
        m.stub_function(m.addr("_ZN14cPatternEditor15lightUpPadBoardEv"), lambda mm: self.lights.append(("ce", 0)))
        # fonts[], whose character widths cut a value to its column: the unit's display start fills it
        # (cDisplay::loadFont) before any screen, which this rig skips, and it's junk until then
        SoundRig._font_metrics(SimpleNamespace(m=m, syms=m.elf.symbols))
        m.call(m.addr("_GLOBAL__sub_I__ZN4mods4initEP10FileSystem"))
        self.sd = FakeSd(m)
        m.call(m.addr("_ZN4mods4initEP10FileSystem"), self.sd.obj)
        m.write(m.addr("_ZN4mods8switchesE") + ARPFILL_ID, b"\x01")
        self.fn = {n: m.addr(f"_ZN4mods7arpfill{n}") for n in
                   ("4openEv", "3jogEs", "6updateEb", "5arrowEaa", "17beforePatternLoadEv")}
        # as the Pattern screen's start does before Arp Fill can open: it clears its lists, junk until then
        m.call(m.addr("_ZN4mods7arpfill13createControlEv"))

    def _undo(self, m) -> None:
        self.undo += 1

    def _changed(self, m) -> None:
        self.changed += 1

    def open(self) -> bool:
        self.m.call(self.fn["4openEv"], max_insns=50_000_000)
        return self.is_open()

    def is_open(self) -> bool:
        # isOpen() has no caller in the image, so the linker drops it: the flag itself
        return self.m.r8(self.m.addr("_ZN4mods7arpfill12_GLOBAL__N_16openedE")) != 0

    def update(self) -> None:
        self.m.call(self.fn["6updateEb"], 0, max_insns=50_000_000)

    def jog(self, v: int) -> None:
        self.m.call(self.fn["3jogEs"], v & 0xFFFFFFFF)
        self.update()

    def button(self, b: int, shift: bool = False) -> None:
        if shift:
            self.s.held.add(SHIFT)
        self.m.call(self.press[b], max_insns=50_000_000)
        self.s.held.discard(SHIFT)
        self.update()

    def right(self, n: int = 1) -> None:
        for _ in range(n):
            self.m.call(self.fn["5arrowEaa"], 1, 0)
        self.update()


def expect(settings: model.Settings, length: int) -> dict[int, model.Written]:
    return model.fill(settings, length)


def matches(u: Ui, buf: int, track: int, first: int, length: int, w: dict, instr: int, before: bytes,
            midi_instr_fallback: bool = False) -> list[str]:
    """Differences between the pattern's region and what Arp Fill should write there."""
    bad = []
    for i in range(length):
        note, ins, f0t, f0v, f1t, f1v, vol, mm = u.r.get(buf, track, first + i)
        o = struct.unpack("<bBBBBBbb", before[i * 8:(i + 1) * 8])
        x = w.get(i)
        want_note = x.num if x else -1
        if note != want_note:
            bad.append(f"step {first + i}: note {note}, want {want_note}")
            continue
        if x and x.num >= 0:
            want_i = instr if x.instrument is None else x.instrument
            if ins != want_i:
                bad.append(f"step {first + i}: instrument {ins}, want {want_i}")
            if vol != (x.v if x.v is not None else -1):
                bad.append(f"step {first + i}: V {vol}, want {x.v}")
        if x and (mm != (x.m if x.m is not None else -1)):
            bad.append(f"step {first + i}: m {mm}, want {x.m}")
        fx = [(f0t, f0v), (f1t, f1v)]
        if x and x.num != -1:
            # a note or an OFF replaces the step whole: the gate in FX 1 (CE's fx[1]), FX 2 (fx[0]) empty
            want_fx = [(0, 0), (FX_GATE, x.q) if x.num >= 0 and x.q is not None else (0, 0)]
            if fx != want_fx:
                bad.append(f"step {first + i}: FX {fx}, want {want_fx}")
        else:
            # an empty step keeps its FX but q, m and V
            kept = [(t, v) if t not in (2, FX_VOLUME, FX_GATE) else (0, 0) for t, v in ((o[2], o[3]), (o[4], o[5]))]
            if fx != kept:
                bad.append(f"step {first + i}: FX {fx}, want {kept}")
    return bad


def test_ui(axf: Path) -> None:
    probe = tl.Machine(axf) if hasattr(tl, "Machine") else None
    if probe is not None and "_ZN4mods7arpfill4openEv" not in probe.elf.symbols:
        print(f"skip {axf.name}: no Arp Fill")
        return
    u = Ui(axf)
    r, m = u.r, u.m
    r.clear(16)
    # the existing track: a note with instrument 3 on step 5, Chance on step 2, a Volume FX on step 3
    r.put(0, 0, 5, note=40)
    m.write(r.step_at(0, 0, 5) + 1, bytes([3]))
    r.put(0, 0, 2, fx=(FX_CHANCE, 50))
    r.put(0, 0, 3, fx=(FX_CHANCE, 40), fx2=(FX_VOLUME, 30))
    original = r.image(0)
    u.s.set_track(0)
    # the pads laid out as a new project's (Chromatic, offset 11, root C3), as Project Settings does
    pad_note = next(sy.addr for n, sy in m.elf.symbols.items() if n.startswith("_ZN11cMtPadBoard14getNoteFromPad"))
    board = m.addr("mtPadBoard")
    m.call(next(sy.addr for n, sy in m.elf.symbols.items() if n.startswith("_ZN11cMtPadBoard11setPadNotes")), board, 0, 11, 24)
    u.lights.clear()
    check(u.open(), "(a) the button opens Arp Fill on the cursor's track")
    # Root, the first column, takes a pad: its pads lit as CE lights a step's note, CE's own light cleared
    root_pads = [p for p in range(48) if m.call(pad_note, board, p, 0) & 0xFF == 48]
    lit = sorted(p & 0xFF for k, p in u.lights if k == "back")
    check(("clear" in [k for k, _ in u.lights]) and lit == root_pads,
          "(a) on Root the pads of the root (C4) are lit, and nothing else", f"lit {lit}, C4's pads {root_pads}")
    buf = 0 if r.image(0) != original else 1
    check(r.image(0) != original, "(a) the preview is written into the workspace pattern at once")
    before = original[tl.TRACK0 + 1: tl.TRACK0 + 1 + 16 * 8]
    w = expect(model.Settings(), 16)
    bad = matches(u, buf, 0, 0, 16, w, 3, before)
    check(not bad, "(b) the region holds the model's arp: notes, m, V, the fill's instrument (the first "
          "note's), each note's step replaced whole (q in FX 1, Chance and Volume gone)", "; ".join(bad[:4]))

    u.jog(2)            # Notes page, Root: C4 -> D4
    w2 = expect(model.Settings(root=50), 16)
    bad = matches(u, buf, 0, 0, 16, w2, 3, before)
    check(not bad, "(c) a jog on Root rewrites the region from the copy", "; ".join(bad[:4]))

    # Project Settings' Rests and ties (Settings::rests, its last byte: arpfill.h) with a rhythm of
    # play, rest, play, play: Move note gives every note of the order, as the model does
    st = m.elf.symbols.get("_ZN4mods7arpfill8settingsE")
    RESTS, RHYTHM_LENGTH, LEVEL = SETTINGS_SIZE - 1, 64, 65      # offsetof(Settings, ...) in arpfill.h's order
    check(st is not None and st.size == SETTINGS_SIZE, f"(c) Settings is {SETTINGS_SIZE} bytes, Rests and ties last",
          str(st.size if st else None))
    if st is not None and st.size == SETTINGS_SIZE:
        m.write(st.addr + RHYTHM_LENGTH, bytes([4]))
        m.write(st.addr + LEVEL, bytes([100, 0, 100, 100]))
        m.write(st.addr + RESTS, bytes([1]))
        u.jog(1)
        u.jog(-1)       # a rewrite, Root D4 again
        wm = expect(model.Settings(root=50, rhythm=[100, 0, 100, 100], rests="Move note"), 16)
        bad = matches(u, buf, 0, 0, 16, wm, 3, before)
        check(not bad and wm != expect(model.Settings(root=50, rhythm=[100, 0, 100, 100]), 16),
              "(c) Rests and ties Move note: the firmware's fill is the model's (and not Mute note's)",
              "; ".join(bad[:4]))
        m.write(st.addr + RESTS, bytes([0]))
        m.write(st.addr + RHYTHM_LENGTH, bytes([1]))
        m.write(st.addr + LEVEL, bytes([100]))
        u.jog(1)
        u.jog(-1)
        bad = matches(u, buf, 0, 0, 16, w2, 3, before)
        check(not bad, "(c) back to Mute note and Straight: the arp as before", "; ".join(bad[:4]))

    u.button(5)         # Timing: the frame stays on the first column, Time
    u.jog(6)            # Time 1/4: notes on steps 0, 4, 8, 12, OFFs on 2, 6, ...; 1, 3, 5 ... empty
    w8 = expect(model.Settings(root=50, time="1/4"), 16)
    bad = matches(u, buf, 0, 0, 16, w8, 3, before)
    check(not bad and r.get(buf, 0, 3)[2:4] == (FX_CHANCE, 40),
          "(b) a step left empty between notes keeps its own FX (Chance) but loses q, m and V",
          "; ".join(bad[:4]) + f" step 3 {r.get(buf, 0, 3)}")
    u.jog(-6)           # back to 1/16
    u.button(5, shift=True)  # and back to the Notes page, where the checks below start

    u.changed = 0
    u.lights.clear()
    u.button(6)         # Cancel
    check(not u.is_open() and r.image(0) == original, "(c) Cancel puts the pattern back, byte for byte")
    check(("ce", 0) in u.lights, "(c) closing gives the pads back to CE (lightUpPadBoard)", str(u.lights[-3:]))
    check(u.undo == 0 and u.changed == 1, "(c) Cancel stores no Undo revision and marks the pattern changed",
          f"undo {u.undo} changed {u.changed}")

    u.open()
    u.button(7)         # Fill
    bad = matches(u, buf, 0, 0, 16, w2, 3, before)
    check(not u.is_open() and not bad, "(c) Fill keeps the arp for the settings shown (Root D4 kept)",
          "; ".join(bad[:4]))
    check(u.undo == 1, "(c) Fill stores one Undo revision", str(u.undo))

    # the pattern-load guard (8.2)
    r.clear(16)
    original = r.image(0)
    u.open()
    m.call(u.fn["17beforePatternLoadEv"], max_insns=50_000_000)
    check(not u.is_open() and r.image(0) == original, "(e) a pattern load closes Arp Fill as Cancel, before "
          "the pattern is saved")

    # Rhythm page: More four times; Instr (column 4) to MIDI 2 on step 1
    r.clear(16)
    u.s.set_track(0)
    u.open()
    for _ in range(4):
        u.button(5)
    u.right(4)
    u.jog(MIDI_INSTR + 2)   # 0 Default, then CE's instrument + 1: MIDI 2 is 50
    ins = r.get(buf, 0, 0)[1]
    check(ins == MIDI_INSTR + 1, "(b) a rhythm step's Instr gives its note that instrument", str(ins))
    u.button(5, shift=True)     # back to Chord Arp
    u.button(5)                 # and on to Rhythm again
    u.jog(-(MIDI_INSTR + 2) + 6)  # instrument 6 (a sample instrument, index 5)
    ins = r.get(buf, 0, 0)[1]
    check(ins == 5, "(o) Shift + More goes back a page and More forward: Instr is still the column jogged",
          str(ins))
    u.button(6)

    # a selection: tracks 8 and 9 (a sample track and a MIDI one), steps 4-11; nothing else changes
    r.clear(16)
    original = r.image(0)
    base = u.s.tp + tl.TP_ACTUAL_TRACK
    m.write(base + 16, bytes([2]))                       # selectState: a selection
    m.write(base + 19, bytes([7]))                       # selectStartTrack
    m.write(base + 20, struct.pack("<h", 4))             # selectStartStep
    m.write(base + 22, bytes([8]))                       # selectEndTrack
    m.write(base + 24, struct.pack("<h", 11))            # selectEndStep
    m.write(base + 26, bytes([0]))                       # selectColumn
    u.open()
    w = expect(model.Settings(root=50, instruments=[5]), 8)
    now = r.image(0)
    stride, size = tl.TRACK_STRIDE, 8
    outside = []
    for t in range(16):
        for st in range(16):
            o = tl.TRACK0 + t * stride + 1 + st * size
            inside = t in (7, 8) and 4 <= st <= 11
            if not inside and now[o:o + size] != original[o:o + size]:
                outside.append((t, st))
    check(not outside, "(a) a selection fills only its tracks and steps", str(outside[:4]))
    first_notes = [r.get(buf, t, 4) for t in (7, 8)]
    check(first_notes[0][0] == w[0].num and first_notes[0][1] == 5,
          "(b) the selection's first step plays the arp's first note on the step's own instrument",
          str(first_notes[0]))
    check(first_notes[1][0] == w[0].num and first_notes[1][1] >= MIDI_INSTR,
          "(b) on tracks 9-16 a sample instrument falls back to the fill's (a MIDI or synth one)",
          str(first_notes[1]))
    u.button(6)
    m.write(base + 16, bytes([1]))

    # Track Length: a track 6 steps long in a 16-step pattern is filled only to its own length
    r.clear(16)
    r.set_switch(True)
    r.set_pattern(1)
    ok_len = r.set_length(0, 6, 16)
    original = r.image(0)
    u.s.set_track(0)
    u.open()
    written = [st for st in range(16) if r.get(buf, 0, st)[0] != -1]
    check(ok_len and written and max(written) < 6,
          "(a) with Track Length, a 6-step track is filled on its steps 0x00-0x05 only", str(written))
    u.button(6)
    check(r.image(0) == original, "(c) and Cancel puts it back")
    r.set_switch(False)


# ---- (m) the Library on the fake card ------------------------------------------------------------
LIB = "Mods/Arp Fill"


def test_library(axf: Path) -> None:
    probe = tl.Machine(axf) if hasattr(tl, "Machine") else None
    if probe is not None and "_ZN4mods7arpfill4openEv" not in probe.elf.symbols:
        return
    u = Ui(axf)
    r, m, sd = u.r, u.m, u.sd
    # The firmware lists one folder by several suffixes; its filter is a std::function the stub
    # can't call. Its lambda's one capture, the suffix, is the first word of the function object.
    plain_list = sd.list_dir

    def list_dir():
        folder = tl.card_path(m.cstr(m.arg(1))) if hasattr(tl, "card_path") else m.cstr(m.arg(1)).strip("/")
        if folder.startswith(LIB):
            suffix = m.cstr(m.r32(m.arg(3))).lower()
            sd.list_filters[folder] = lambda name, x=suffix: name.lower().endswith(x) and len(name) > len(x)
        return plain_list()
    sd.list_dir = list_dir
    impl_vt = sd.vtable
    # re-point the vtable's listDirContents slot at the wrapper
    for i in range(m.sym("_ZTV14FileSystemImpl").size // 4 - 2):
        target = m.r32(m.addr("_ZTV14FileSystemImpl") + 8 + 4 * i) & ~1
        name = next((n for n, sy in m.elf.symbols.items()
                     if sy.addr & ~1 == target and n.startswith("_ZN14FileSystemImpl")), "")
        if "listDirContents" in name:
            m.w32(impl_vt + 4 * i, m.add_stub(lambda mm: sd._log("listDirContents", list_dir)))

    popups: list[tuple] = []
    # the keyboard's drawing and LEDs (the compiler may split or inline some of them)
    for name in ("_ZN17mtKeyboardManager12showKeyboardEv", "_ZN17mtKeyboardManager12showKeyboardEv.part.0",
                 "_ZN17mtKeyboardManager12hideKeyboardEv", "_ZN17mtKeyboardManager20showKeyboardEditNameEv",
                 "_ZN17mtKeyboardManager12hideEditNameEv", "_ZN14cPatternEditor20showKeyboardNameEditEPKcb",
                 "_ZN14cPatternEditor12showTitleBarEv", "_ZN15InterfacePopups13hideInfoPopupEv"):
        if name in m.elf.symbols:
            m.stub_function(m.addr(name), lambda mm: 0)
    m.stub_function(m.addr("_ZN15InterfacePopups13showInfoPopupEPKcS1_"),
                    lambda mm: popups.append((mm.cstr(mm.arg(1)), mm.cstr(mm.arg(2)) if mm.arg(2) else "")))
    kb = m.addr("_ZN14cModuleBase15keyboardManagerE") if "_ZN14cModuleBase15keyboardManagerE" in m.elf.symbols \
        else None
    fill_name = m.addr("_ZN17mtKeyboardManager8fillNameEPKc")
    get_state = m.addr("_ZN17mtKeyboardManager8getStateEv")
    if kb is None:
        kb = next(sy.addr for n, sy in m.elf.symbols.items() if n.endswith("15keyboardManagerE"))
    text = m.alloc(64, 4)

    def typed(name: str) -> None:
        m.write(text, name.encode() + b"\0")
        m.call(fill_name, kb, text)

    def keyboard() -> bool:
        return m.call(get_state, kb) & 0xFF != 0

    chords = f"{LIB}/Chords"
    for d in ("Mods", LIB, chords):                 # the folders, as a card that has saved before has them
        sd.dirs.add(d)
    sd.files[f"{chords}/Old.bak"] = bytes(8)        # a Save cut short: the old file, renamed
    sd.files[f"{chords}/Half.tmp"] = bytes(3)       # a Save cut short while writing
    r.clear(16)
    u.s.set_track(0)
    u.open()
    u.update()
    check(f"{chords}/Old.afc" in sd.files and f"{chords}/Old.bak" not in sd.files
          and f"{chords}/Half.tmp" not in sd.files,
          "(m) a power cut's leftovers: the .bak with no file becomes the file again, the .tmp goes",
          str(sorted(sd.files)))
    for _ in range(5):
        u.button(5)                                  # More to the Library page
    u.button(1)                                      # Save, next to Chords
    check(keyboard(), "(m) Save opens CE's name keyboard")
    typed("Verse 1")
    u.button(7)                                      # the keyboard's Save
    u.update()
    check(not keyboard(), "(m) the keyboard's Save closes it")
    f = sd.files.get(f"{chords}/Verse 1.afc")
    check(f is not None and bytes(f)[:4] == b"AFC1" and len(f) == 55,
          "(m) the progression is written as Verse 1.afc, 55 bytes, AFC1",
          str(None if f is None else (bytes(f)[:4], len(f))))
    check(not [p for p in sd.files if p.endswith((".tmp", ".bak"))], "(m) nothing is left behind")

    u.button(1)
    typed("Verse 1")
    u.button(7)
    u.update()
    check(popups and popups[-1][0] == "This name already exists.",
          "(m) saving over a name asks first, with CE's question", str(popups[-1:]))
    before = bytes(sd.files[f"{chords}/Verse 1.afc"])
    u.button(6)                                      # No: back to the name
    check(keyboard(), "(m) No goes back to the keyboard")
    u.button(6)                                      # the keyboard's Cancel
    u.update()
    check(bytes(sd.files[f"{chords}/Verse 1.afc"]) == before, "(m) No and Cancel write nothing")

    u.button(1)
    typed("Verse 1")
    u.button(7)
    u.update()
    u.button(7)                                      # Yes
    u.update()
    check(f"{chords}/Verse 1.afc" in sd.files and not [p for p in sd.files if p.endswith((".tmp", ".bak"))],
          "(m) Yes replaces it, with nothing left behind")

    u.button(4)                                      # Delete: the Chords list has the frame
    check(popups and popups[-1][0] == "Do you want to delete file:", "(m) Delete asks first",
          str(popups[-1:]))
    deleted = popups[-1][1]
    u.button(7)
    u.update()
    check(deleted and f"{chords}/{deleted}.afc" not in sd.files, f"(m) Yes deletes {deleted}.afc",
          str(sorted(sd.files)))

    m.call(u.fn["6updateEb"], 1, max_insns=50_000_000)   # the card lent as USB storage
    u.button(1)
    check(not keyboard(), "(m) Save does nothing while the card is lent")
    u.update()
    u.button(6)


# ---- (p) a column's button again, the frame and the Delete key ------------------------------------
# The pages (arpfillCe.cpp's kItems): each page's columns that are settings, not buttons
SETTINGS = [[0, 1, 2, 3, 4], [0, 1, 2, 3, 4], [0, 1, 2, 3, 4], [0, 1, 2], [0, 1, 2, 3, 4], [0, 2],
            [0, 1, 2, 3, 4]]
CHORD_ARP, RHYTHM, LIBRARY = 3, 4, 5
INSTRUMENT = 97                 # offsetof(Settings, instrument): after rhythmLength (64) and 32 levels


class AnyCase(step0.CardFiles):
    """The fake card's files, found whatever the capitals, as FatFs finds them (step0.card_path says the
    rig's card doesn't model that). A file that's written over keeps the name it has."""

    def _as_on_card(self, key):
        path = step0.card_path(key)
        return next((k for k in self if k.lower() == path.lower()), path)

    def __setitem__(self, key, value):
        super().__setitem__(self._as_on_card(key), value)

    def __getitem__(self, key):
        return super().__getitem__(self._as_on_card(key))

    def __contains__(self, key):
        return isinstance(key, str) and super().__contains__(self._as_on_card(key))

    def get(self, key, default=None):
        return super().get(self._as_on_card(key), default)

    def pop(self, key, *default):
        return super().pop(self._as_on_card(key), *default)


def test_buttons(axf: Path) -> None:
    probe = tl.Machine(axf) if hasattr(tl, "Machine") else None
    if probe is not None and "_ZN4mods7arpfill4openEv" not in probe.elf.symbols:
        return
    u = Ui(axf)
    r, m, sd = u.r, u.m, u.sd

    class BySuffix(dict):
        """the listing's filter: its lambda's one capture, the suffix, is the function object's first word"""
        def get(self, folder, default=None):
            if folder.startswith(LIB):
                suffix = m.cstr(m.r32(m.arg(3))).lower()
                return lambda name: name.lower().endswith(suffix) and len(name) > len(suffix)
            return dict.get(self, folder, default)
    sd.list_filters = BySuffix(sd.list_filters)
    popups: list[tuple] = []
    for name in ("_ZN17mtKeyboardManager12showKeyboardEv", "_ZN17mtKeyboardManager12showKeyboardEv.part.0",
                 "_ZN17mtKeyboardManager12hideKeyboardEv", "_ZN17mtKeyboardManager20showKeyboardEditNameEv",
                 "_ZN17mtKeyboardManager12hideEditNameEv", "_ZN14cPatternEditor20showKeyboardNameEditEPKcb",
                 "_ZN14cPatternEditor12showTitleBarEv", "_ZN15InterfacePopups13hideInfoPopupEv"):
        if name in m.elf.symbols:
            m.stub_function(m.addr(name), lambda mm: 0)
    m.stub_function(m.addr("_ZN15InterfacePopups13showInfoPopupEPKcS1_"),
                    lambda mm: popups.append((mm.cstr(mm.arg(1)), mm.cstr(mm.arg(2)) if mm.arg(2) else "")))
    anon = "_ZN4mods7arpfill12_GLOBAL__N_1"
    own = {n: next(sy.addr for s, sy in m.elf.symbols.items() if s.startswith(anon + f"{len(n)}{n}E"))
           for n in ("page", "column", "dialog", "valueTexts")}
    settings = m.addr("_ZN4mods7arpfill8settingsE")
    kb = next(sy.addr for n, sy in m.elf.symbols.items() if n.endswith("15keyboardManagerE"))
    fill_name = m.addr("_ZN17mtKeyboardManager8fillNameEPKc")
    get_state = m.addr("_ZN17mtKeyboardManager8getStateEv")
    get_name = m.addr("_ZN17mtKeyboardManager7getNameEv")
    text = m.alloc(64, 4)

    def typed(name: str) -> None:
        m.write(text, name.encode() + b"\0")
        m.call(fill_name, kb, text)

    def column() -> int:
        return m.r8(own["column"])

    def value(c: int) -> str:
        if m.r8(own["page"]) == RHYTHM and c == 4:      # Instr: this rig has no instrument names
            return str(m.r8(settings + INSTRUMENT))     # step 1's: Step is back on 1 by then
        return m.cstr(own["valueTexts"] + 24 * c)

    def delete_key() -> None:
        m.call(m.addr("_ZN4mods7arpfill9deleteKeyEv"), max_insns=50_000_000)
        u.update()

    def to_page(p: int) -> None:
        for _ in range(7):
            if m.r8(own["page"]) == p:
                return
            u.button(5)

    r.clear(16)
    u.s.set_track(0)
    u.open()
    # two chords, so Chord has somewhere to go
    to_page(CHORD_ARP)
    u.button(3)                             # Add
    check(column() == 0 and value(0) == "2/2", "(p) Add adds a chord and the frame stays on Chord",
          f"column {column()}, {value(0)}")
    u.right(4)
    check(column() == 2, "(p) Right stops at Start, the last setting before Add and Delete", str(column()))

    # every setting: its button pressed again and again gives what the jog gives, then the first again
    bad = []
    for p, columns in enumerate(SETTINGS):
        if p == LIBRARY:
            continue                        # its lists are empty here; below
        to_page(p)
        for c in columns:
            if column() == c:               # put the frame elsewhere, so the press below only selects
                u.button(columns[0] if c != columns[0] else columns[1])
            if (p, c) == (RHYTHM, 2):       # Length is back on 1: 3 steps, so Step has somewhere to go
                u.button(1)
                u.jog(2)
            u.button(c)
            if column() != c:
                bad.append(f"page {p} column {c}: the press didn't select it")
                continue
            u.jog(-1000)
            first_text = value(c)
            by_jog = []
            for _ in range(200):
                u.jog(1)
                if value(c) == (by_jog[-1] if by_jog else first_text):
                    break
                by_jog.append(value(c))
            u.button(columns[0] if c != columns[0] else columns[1])   # away and back: a first press
            held = by_jog[-1] if by_jog else first_text
            u.button(c)
            if value(c) != held:
                bad.append(f"page {p} column {c}: the first press changed {held} to {value(c)}")
            u.jog(-1000)
            by_button = []
            for _ in range(len(by_jog)):
                u.button(c)
                by_button.append(value(c))
            u.button(c)
            if not by_jog or by_button != by_jog or value(c) != first_text:
                bad.append(f"page {p} column {c}: jog {first_text} {by_jog[:4]}..{by_jog[-1:]}, "
                           f"button {by_button[:4]}..{by_button[-1:]}, then {value(c)}")
    check(not bad, "(p) a framed column's button goes one value on, as the jog, and from the last to the first, "
          "on every setting; the first press only selects", "; ".join(bad[:4]))

    # the picked column is kept past a page where it's a button
    to_page(2)
    u.button(4)                             # Steps
    u.button(5)
    on_arp = column()
    u.button(5)
    check((on_arp, column()) == (2, 4), "(p) picked Steps, the frame is on Start on Chord Arp and on Instr after it",
          f"{on_arp}, {column()}")

    # the Delete key on Chord Arp: as its Delete; on the other pages, nothing
    to_page(CHORD_ARP)
    u.button(1)
    before = value(0)
    u.button(3)
    added = value(0)
    delete_key()
    check(added.endswith(f"/{int(before.split('/')[1]) + 1}") and value(0).endswith("/" + before.split("/")[1])
          and column() == 1, "(p) the Delete key removes the chord on Chord Arp, as Delete, and the frame stays",
          f"{before}, Add {added}, the key {value(0)}, column {column()}")
    for _ in range(9):
        delete_key()
    check(value(0) == "1/1", "(p) and stops at one chord", value(0))
    bad = []
    for p in (0, 1, 2, 4, 6):
        to_page(p)
        image, kept = r.image(0), bytes(m.read(settings, SETTINGS_SIZE))
        delete_key()
        if r.image(0) != image or bytes(m.read(settings, SETTINGS_SIZE)) != kept or m.r8(own["dialog"]) or not u.is_open():
            bad.append(f"page {p}")
    check(not bad, "(p) on the other pages the Delete key does nothing", str(bad))

    # the Library: a progression and a rhythm saved, the frame, and Delete on the framed list
    to_page(LIBRARY)
    u.button(0)
    at = column()
    u.button(1)
    typed("Some chords")
    u.button(7)
    u.update()
    u.button(1)                             # the keyboard again, with the saved name in it, all selected
    name = m.cstr(m.call(get_name, kb))
    delete_key()
    cleared = m.cstr(m.call(get_name, kb))
    check(name == "Some chords" and cleared == "" and not popups,
          "(p) the Delete key is backspace on the name keyboard", f"{name!r}, then {cleared!r}")
    u.button(6)                             # its Cancel
    check(at == 0 and column() == 0, "(p) Save leaves the frame on the Chords list", f"column {at}, {column()}")
    u.button(3)
    typed("A rhythm")
    u.button(7)
    u.update()
    files = sorted(p for p in sd.files if p.startswith(LIB))
    check(files == [f"{LIB}/Chords/Some chords.afc", f"{LIB}/Rhythms/A rhythm.afr"], "(p) both are on the card",
          str(files))
    u.right()
    check(column() == 2, "(p) Right goes from Chords to Rhythms, past Save", str(column()))
    u.right()
    check(column() == 2, "(p) and not on to Save or Delete", str(column()))
    u.button(4)                             # Delete, with no jog on the list since
    asked = popups[-1:]
    u.button(6)                             # No
    delete_key()
    check(asked == [("Do you want to delete file:", "A rhythm")] and popups[-1:] == asked and len(popups) == 2,
          "(p) Delete and the Delete key ask about the list with the frame, the rhythms", str(popups))
    delete_key()
    check(len(popups) == 2, "(p) the Delete key does nothing while the question is on screen", str(popups))
    u.button(7)                             # Yes
    u.update()
    files = sorted(p for p in sd.files if p.startswith(LIB))
    check(files == [f"{LIB}/Chords/Some chords.afc"] and column() == 2,
          "(p) Yes deletes the rhythm, the progression stays, and so does the frame", f"{files}, column {column()}")
    delete_key()
    check(len(popups) == 2, "(p) with the framed list empty, the Delete key does nothing", str(popups))
    u.button(0)
    delete_key()
    check(popups[-1] == ("Do you want to delete file:", "Some chords"), "(p) back on Chords, it asks about them",
          str(popups[-1:]))
    u.button(6)

    # (q) names: every character CE's keyboard types, and a name the card already has
    sd.files = AnyCase(sd.files)
    folder = f"{LIB}/Chords"
    exists = ("This name already exists.", "Do you want to overwrite it?")

    def on_card() -> list[str]:
        return sorted(p[len(folder) + 1:] for p in list(sd.files) if p.startswith(folder))

    def open_keyboard() -> bool:
        return m.call(get_state, kb) & 0xFF != 0

    def save(name: str) -> None:
        """Save next to Chords, the name, the keyboard's Save; the main loop runs on"""
        u.button(1)
        typed(name)
        u.button(7)
        u.update()

    def leave() -> None:
        """No and Cancel, back to the page"""
        for _ in range(2):
            if m.r8(own["dialog"]):
                u.button(6)
        u.update()

    for name in ("A.B", "me@home", "1+1", "a-b", "a.afc", " lead", ".dot", "32 characters, all of them kept.".replace(",", "+")):
        save(name)
        check(f"{name}.afc" in on_card() and not m.r8(own["dialog"]), f"(q) {name!r} is saved under that name",
              f"dialog {m.r8(own['dialog'])}, {on_card()}")
        leave()
    for name in ("", "   "):
        before = on_card()
        save(name)
        check(open_keyboard() and on_card() == before, f"(q) {name!r} is no name: the keyboard stays, as CE's does",
              str(on_card()))
        leave()

    files = on_card()
    old = bytes(sd.files[f"{folder}/Some chords.afc"])
    asked = len(popups)
    save("some CHORDS")
    check(popups[asked:] == [exists] and on_card() == files, "(q) a name that differs only in capitals asks first",
          f"{popups[asked:]}, {on_card()}")
    leave()
    check(on_card() == files and bytes(sd.files[f"{folder}/Some chords.afc"]) == old,
          "(q) No and Cancel leave the old one as it was", str(on_card()))
    asked = len(popups)
    save("some CHORDS")
    if popups[asked:] == [exists]:
        u.button(7)                         # Yes
        u.update()
    check(on_card() == sorted(["some CHORDS.afc"] + [f for f in files if f != "Some chords.afc"]),
          "(q) Yes replaces it, under the new capitals, with nothing left behind", str(on_card()))

    u.button(1)                             # Save while the card is lent: it waits, and Cancel drops it
    typed("Waiting")
    m.call(u.press[7], max_insns=50_000_000)    # not u.button, which runs update() with the card free
    m.call(u.fn["6updateEb"], 1, max_insns=50_000_000)
    check(open_keyboard() and "Waiting.afc" not in on_card(), "(q) with the card lent, Save waits on the keyboard",
          str(on_card()))
    leave()
    check("Waiting.afc" not in on_card(), "(q) and Cancel drops it", str(on_card()))

    # a Save that has to wait for the card writes what was there when it was pressed, not what came after
    def busy(button: int) -> None:
        """A button, then the main loop with the card lent (not u.button, whose update() has it free)"""
        m.call(u.press[button], max_insns=50_000_000)
        m.call(u.fn["6updateEb"], 1, max_insns=50_000_000)

    save("wait")
    pressed = bytes(sd.files[f"{folder}/wait.afc"])
    sd.files[f"{folder}/wait.afc"] = old[:6] + bytes(len(old) - 6)      # so the write below shows
    u.button(1)
    typed("wait")
    u.button(7)                             # it's there: the question
    busy(7)                                 # Yes, with the card busy
    held = bytes(sd.files[f"{folder}/wait.afc"])
    asked = len(popups)
    busy(1)                                 # Save and Delete are off until it's done
    busy(4)
    check(held != pressed and not m.r8(own["dialog"]) and len(popups) == asked and not open_keyboard(),
          "(q) with a Save waiting, Save and Delete do nothing", f"dialog {m.r8(own['dialog'])}, {popups[asked:]}")
    were = [m.r8(settings + at) for at in (2, 15)]
    later = [1, 1 if were[1] != 1 else 2]   # Settings::chords and chordCount, as another project could have them
    for at, v in zip((2, 15), later):
        m.write(settings + at, bytes([v]))
    u.update()
    check(bytes(sd.files[f"{folder}/wait.afc"]) == pressed, "(q) the waiting Save writes what Save was pressed on")
    check([m.r8(settings + at) for at in (2, 15)] == later, "(q) and leaves the settings that came after alone")
    for at, v in zip((2, 15), were):
        m.write(settings + at, bytes([v]))

    for i in range(70):                     # more than the 64 the list takes; the last isn't in it
        sd.files[f"{folder}/n{i:02}.afc"] = old
    sd.files[f"{folder}/zz last.afc"] = old
    save("b")                               # reads the list again
    asked = len(popups)
    save("zz last")
    check(popups[asked:] == [exists], "(q) a name past the 64 listed asks too", str(popups[asked:]))
    leave()

    # (t) what the audit after diag13 found by reading (2026-12-16)
    saved_count = next(sy.addr for n, sy in m.elf.symbols.items() if n.startswith(anon + "16savedChordsCountE"))

    def lend() -> None:
        """USB storage and back: the computer can have changed the files"""
        m.call(u.fn["6updateEb"], 1, max_insns=50_000_000)
        u.update()
        u.update()

    def frame(c: int) -> None:
        u.button(c if column() != c else (1 if c == 0 else 0))
        if column() != c:
            u.button(c)

    def set_to(c: int, text: str) -> bool:
        frame(c)
        u.jog(-1000)
        for _ in range(130):
            if value(c) == text:
                return True
            u.jog(1)
        return False

    for name in [p for p in list(sd.files) if p.startswith(folder)]:
        sd.files.pop(name)
    sd.files[f"{folder}/a1.afc"] = old
    sd.files[f"{folder}/b2.afc"] = old[:20]             # damaged
    sd.files[f"{folder}/c3.afc"] = old
    lend()
    check(m.r8(saved_count) == 3, "(t) the list is read again after USB storage", str(m.r8(saved_count)))
    to_page(0)
    frame(2)
    u.jog(-1000)
    seen = []
    for _ in range(30):
        u.jog(1)
        u.update()
        seen.append(value(2))
    check(seen[-1] == "c3" and "a1" in seen, "(t) the jog goes past a damaged file, one step at a time", str(seen[-18:]))
    u.button(2)                                         # at the last one: round to the first
    check(value(2) == "Custom", "(t) and the button goes round from the last", value(2))

    check(set_to(1, "Major") and set_to(2, "1-5-6-4"), "(t) Major, 1-5-6-4", f"{value(1)}, {value(2)}")
    chords_were = bytes(m.read(settings + 16, 48))
    frame(1)
    for way in (1, -1):
        for _ in range(40):
            u.jog(way)
    set_to(1, "Major")
    check(bytes(m.read(settings + 16, 48)) == chords_were and value(2) == "1-5-6-4",
          "(t) Scale through the short scales and back leaves the progression as it was",
          f"{value(2)}, {bytes(m.read(settings + 16, 48)).hex()}")

    to_page(2)                                          # Chord, Degree, Type, Inversion, Steps
    frame(2)
    u.jog(-1000)
    u.jog(1)                                            # a 7th: four notes
    frame(3)
    u.jog(3)
    seventh = value(3)
    frame(2)
    u.jog(-1)
    check((seventh, value(3)) == ("3rd", "2nd"), "(t) a triad shows the inversion that plays, after a 7th's 3rd",
          f"{seventh}, {value(3)}")
    frame(3)
    u.jog(-1000)

    to_page(0)
    frame(3)
    u.jog(1000)                                         # 4 octaves
    to_page(CHORD_ARP)
    frame(2)
    u.jog(1000)                                         # the last of them
    to_page(1)
    frame(3)
    u.jog(-1000)
    u.jog(1)                                            # the first ready-made rhythm: no rest on step 1
    to_page(0)
    frame(3)
    u.jog(-1000)                                        # 1 octave: the start is past its notes now
    to_page(CHORD_ARP)
    plays = max(r.get(buf, 0, 0)[0] for buf in (0, 1))  # the RAM pattern the arp isn't in is empty
    notes_at = m.addr("_ZL7mtNotes")                    # CE's note names, 5 characters each
    size = 5
    check(value(2) == m.cstr(notes_at + size * plays), "(t) Start shows the note that plays first",
          f"{value(2)}, note {plays}")
    u.button(6)


# ---- (n) the control's display list -------------------------------------------------------------
FRAME_LIMIT = 8172                  # kFrameControlBytes
CONTROL_LIMIT = 8192                # kFragmentWords * 4


def test_display(axf: Path) -> None:
    probe = tl.Machine(axf) if hasattr(tl, "Machine") else None
    if probe is not None and "_ZN4mods7arpfill4openEv" not in probe.elf.symbols:
        return
    u = Ui(axf)
    r, m = u.r, u.m
    count = [0]

    def counted(name):
        short = name.split("API_")[1]

        def f(mm):
            if short.startswith("CMD_TEXT"):
                count[0] += 24 + 12 * len(mm.cstr(mm.arg(4), 128))
            else:
                count[0] += 4
            return 0
        return f
    for name, sy in m.elf.symbols.items():
        if name.startswith("_Z") and "API_" in name and sy.is_func:
            m.stub_function(sy.addr, counted(name))
    update = next(sy.addr for n, sy in m.elf.symbols.items() if "11cArpFillRow6updateEv" in n and sy.is_func)
    obj = m.alloc(256, 8)

    def drawn() -> int:
        count[0] = 0
        m.call(update, obj, max_insns=50_000_000)
        return count[0]

    r.clear(16)
    u.s.set_track(0)
    u.open()
    for _ in range(3):
        u.button(5)                             # Chord Arp
    for _ in range(7):
        u.button(3)                             # Add: 8 chords
    for i in range(8):
        u.button(0)
        u.jog(-8)
        u.jog(i)                                # chord i
        u.button(1)
        u.jog(3)                                # an Order of its own
        u.button(2)
        u.jog(2)                                # and a Start
    chords = drawn()
    # the five lists' storage: listsBytes since the boot fix (raw bytes, see arpfillCe.cpp), lists before
    lists_sym = next(sy for n, sy in m.elf.symbols.items()
                     if n.endswith("arpfill12_GLOBAL__N_110listsBytesE") or n.endswith("arpfill12_GLOBAL__N_15listsE"))
    list_size = lists_sym.size // 5

    def shown_lists() -> list[int]:
        """the lists showPage filled for this page: their strList, with rows"""
        return [lists_sym.addr + i * list_size for i in range(5)
                if struct.unpack("<H", m.read(lists_sym.addr + i * list_size + 2, 2))[0] > 0]
    arp_lists = shown_lists()
    u.button(5, shift=True)                     # Chords
    chords_page = drawn()
    chords_lists = shown_lists()
    u.button(5)                                 # Chord Arp
    u.button(5)                                 # Rhythm
    u.button(1)
    u.jog(31)                                   # Length 32
    for i in range(32):
        u.button(2)
        u.jog(-40)
        u.jog(i)
        u.button(4)
        u.jog(MIDI_INSTR + 16)                  # M16: three characters
    steps = drawn()
    worst = max(chords, steps)
    print(f"  Arp Fill's control: Chords/Chord Arp {chords} B, Rhythm {steps} B (upper bounds)")
    check(worst < CONTROL_LIMIT, f"(n) the control's list is under one control's limit: {worst} of {CONTROL_LIMIT} B")

    # CE's controls on the same screen, drawn by their own code: the 8 labels, the page title, the
    # popup's background, the bottom background, the frame, and the title bar's title as a label.
    fonts = m.sym("fonts")
    size = fonts.size // tl.FONT_COUNT
    for i in range(tl.FONT_COUNT):
        a = fonts.addr + i * size
        m.write(a, bytes([0]) + bytes([10] * 127))
        m.write(a + size - 24 + 4, struct.pack("<h", i + 1))
        m.write(a + size - 24 + 16, struct.pack("<HH", 10, 20))
    colors = m.alloc(4 * 32, 4)
    for i in range(32):
        m.w32(colors + 4 * i, 0x100000 + i)
    strings = m.alloc(1024, 4)
    at = [strings]

    def cstr(t: str) -> int:
        a = at[0]
        m.write(a, t.encode() + b"\0")
        at[0] += len(t) + 1
        return a

    def control(cls: str, text: str, style: int, x: int, y: int, w: int, h: int, value: int = 0, data: int = 0,
                text2: str | None = None) -> int:
        props = m.alloc(28, 4)
        m.write(props, struct.pack("<IiIIIHHHH", cstr(text), value, data, style, colors, x, y, w, h))
        obj = m.alloc(512, 8)
        m.call(m.addr(f"_ZN{len(cls)}{cls}C1EP20strControlProperties"), obj, props)
        if text2 is not None:
            m.call(m.addr("_ZN6cLabel8setText2EPKc"), obj, cstr(text2))
            m.call(m.addr("_ZN6cLabel9setStyle2Em"), obj, 4 | 8 | 512)
        count[0] = 0
        vt = m.r32(obj)
        for stage in range(5):
            m.call(m.r32(vt + 4 * stage), obj, max_insns=5_000_000)
        return count[0]

    def ce_bytes(labels) -> int:
        at[0] = strings
        total = 0
        for i, (t1, t2) in enumerate(labels):
            total += control("cLabel", t1, 1 | 4 | 8 | 768, 100 * i + 50, 424, 94, 55, text2=t2)
        total += control("cLabel", " Arp Fill: Chord Arp", 1 | 8 | 1024 | (1 << 13), 0, 28, 799, 27)
        total += control("cLabel", "", 1 | 4 | (1 << 13) | (1 << 15), 400, 32, 800, 389)
        total += control("cBgLabel", "", 1 | (1 << 15), 0, 425, 800, 54, value=255)
        total += control("cLabel", "Pattern 01", 1 | 8 | 1024 | (1 << 13), 0, 0, 799, 27)
        frame = m.alloc(256, 4)
        places = m.alloc(8 * 5, 4)
        for c in range(5):
            m.write(places + 8 * c, struct.pack("<HHHH", 100 * c, 424, 99, 55))
        m.write(frame, struct.pack("<BxH", 0, 5) + b"".join(struct.pack("<I", places + 8 * c) for c in range(5)))
        total += control("cFrame", "", 1, 0, 0, 0, 0, value=0, data=frame)
        return total

    rhythm_labels = [("Rhythm", "Straight"), ("Length", "32"), ("Step", "32"), ("Level", "100%"),
                     ("Instr", "MIDI 16"), ("More", ""), ("Cancel", ""), ("Fill", "")]
    arp_labels = [("Chord", "8/8"), ("Order", "Converge"), ("Start", "C#4"), ("Add", ""), ("Delete", ""),
                  ("More", ""), ("Cancel", ""), ("Fill", "")]
    ce_rhythm, ce_arp = ce_bytes(rhythm_labels), ce_bytes(arp_labels)

    # cList::update asks Tracker::getInstance()->getPlatform()->getTimer()->millis(): an object whose
    # every virtual returns itself stands in for all three
    anything = m.alloc(16, 4)
    vt = m.alloc(4 * 64, 4)
    back = m.add_stub(lambda mm: anything)
    for i in range(64):
        m.w32(vt + 4 * i, back)
    m.w32(anything, vt)
    m.stub_function(m.addr("_ZN7Tracker11getInstanceEv"), lambda mm: anything)

    def lists_bytes(addrs: list[int]) -> int:
        """Fill's lists as showPage sets them, drawn by CE's cList (7 rows under the chord row)"""
        total = 0
        for i, a in enumerate(addrs):
            for stage_total in [control("cList", "", 1, 100 * (i + 1) + 1, 198, 97, 224, data=a)]:
                total += stage_total
        return total
    arp_l, chords_l = lists_bytes(arp_lists), lists_bytes(chords_lists)
    # every list showPage has filled so far is counted, shown or not: an upper bound
    print(f"  Fill's lists on the chord pages: Chord Arp {len(arp_lists)} lists {arp_l} B, "
          f"Chords {len(chords_lists)} lists {chords_l} B")
    print(f"  CE's controls beside it: Rhythm page {ce_rhythm} B, Chord Arp page {ce_arp} B (upper bounds)")
    check(steps + ce_rhythm < FRAME_LIMIT, f"(n) the Rhythm page fits one frame: {steps} + {ce_rhythm} = "
          f"{steps + ce_rhythm} of {FRAME_LIMIT} B")
    for name, row, lst in (("Chord Arp", chords, arp_l), ("Chords", chords_page, chords_l)):
        total = row + ce_arp + lst
        check(total < FRAME_LIMIT, f"(n) the {name} page fits one frame: chord row {row} + CE's controls "
              f"{ce_arp} + lists {lst} = {total} of {FRAME_LIMIT} B")
    u.button(6)


def main() -> int:
    for a in sys.argv[1:]:
        test_micromove_off(Path(a))
        test_ui(Path(a))
        test_library(Path(a))
        test_buttons(Path(a))
        test_display(Path(a))
    print(f"{failures} failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The Visualizer mod's mockups (docs/mods/visualizer.md): Config -> Project Settings -> Mods with the
Visualizer line, Off and On; page 3 of the Pattern screen's bottom bar with the Visual button, On and Off
(Shift + Pattern shows nothing else on the screen); and the 48 pads themselves while a pattern plays.

The pads aren't on the screen, so their pictures are the pad grid on its own: 12 x 4 pads, each lit to the
brightness the firmware would send. The levels come from the smoke model below, which is the plan's
algorithm (docs/mt/VISUALIZER_PORT_PLAN.md, section 3) written in Python; the firmware's host test checks
its own frames against this model. A level goes to the LED driver through CE's gamma32 table
(platforms/imx/3rdparty/Leds/LedsDriver.h), and a pad is drawn with the light that duty gives.

The labels "Visualizer", "Visual", "On" and "Off" and the description are the firmware's own strings
(configMenu.cpp, fPatternEdit.cpp, core/mods/visualizer.cpp), which
tools/docs/check_mockups.py checks.

    python tools/docs/mockups_visualizer.py
"""
from __future__ import annotations

import math
import sys
import textwrap
from pathlib import Path

from mockups_humanize import example
from mockups_synths import write
from patternscreen import page3, pattern_screen
from svgscreen import COL, GREEN, GREY_77, Screen

# --- the smoke model (the plan's section 3) ---------------------------------------------------------------

PAD_COLS, PAD_ROWS, PADS = 12, 4, 48
GAMMA32 = [0, 1, 2, 4, 6, 10, 13, 18, 22, 28, 33, 39, 46, 53, 61, 69, 78, 86, 96, 106, 116, 126, 138, 149, 161,
           173, 186, 199, 212, 226, 240, 255]
FRAME_S = 0.040             # a frame every 40 ms
SMOKE_SHARE = 0.75          # the smoke's brightest is 3/4 of the pads' brightness setting
HAZE = 0.05                 # the thinnest smoke still glows a little
FOLLOW_S = 5.0              # a parameter follows its target with this time constant
RELAX_S = 40.0              # a target goes back to the project's own value with this one
ENERGY_S = 8.0              # how long the steps' energy takes to die away
FADE_IN_S = 1.5

# name: (lowest, highest, the seed picks the project's own value between these two)
RANGES = {
    "scale": (0.18, 0.55, 0.24, 0.38),     # noise cells per pad: low = big billows, high = fine smoke
    "warp": (0.30, 2.50, 0.80, 1.50),      # how far the smoke is bent into itself: the swirl
    "density": (0.20, 0.85, 0.40, 0.58),   # how much of the grid is lit
    "soft": (0.20, 0.80, 0.50, 0.65),      # the edge: high = soft fog, low = thin sharp wisps
    "speed": (0.02, 0.25, 0.04, 0.07),     # noise cells per second the wind moves the smoke
    "boil": (0.01, 0.12, 0.02, 0.035),     # how fast the smoke churns in place
}


def fnv1a(data: bytes) -> int:
    h = 0x811C9DC5
    for b in data:
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h


class Rng:
    """xorshift32, seeded from the project's name"""

    def __init__(self, seed: int):
        self.s = seed or 0x9E3779B9

    def next(self) -> int:
        s = self.s
        s ^= (s << 13) & 0xFFFFFFFF
        s ^= s >> 17
        s ^= (s << 5) & 0xFFFFFFFF
        self.s = s
        return s

    def unit(self) -> float:
        return (self.next() >> 8) / float(1 << 24)


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


class Smoke:
    def __init__(self, project_name: str):
        rng = Rng(fnv1a(project_name.encode()))
        self.lattice = [rng.next() & 0xFF for _ in range(256)]          # 16 x 16, wraps
        self.o1 = (rng.unit() * 16.0, rng.unit() * 16.0)               # where the two warp fields sit
        self.o2 = (rng.unit() * 16.0, rng.unit() * 16.0)
        self.base = {k: lo + (hi - lo) * rng.unit() for k, (_, _, lo, hi) in RANGES.items()}
        self.base_angle = rng.unit() * 2.0 * math.pi
        self.cur = dict(self.base)
        self.tgt = dict(self.base)
        self.angle = self.angle_tgt = self.base_angle
        self.drift = [0.0, 0.0]     # accumulated: a change of speed never makes the smoke jump
        self.churn = 0.0            # the same for boil
        self.energy = 0.0
        self.gain = 0.0             # the fade in
        self.sent = [0] * PADS

    # inputs: one call per step a track moves to that has a note or an FX
    def step(self, pos: int, length: int, note: int | None, fx1: int | None, fx2: int | None) -> None:
        self.energy += 0.12
        self.angle_tgt = self.base_angle + 0.6 * math.sin(2.0 * math.pi * pos / max(1, length))
        if note is not None:
            want = 0.18 + (0.55 - 0.18) * min(1.0, max(0.0, (note - 24) / 72.0))     # C1 .. C7
            self.tgt["scale"] += (want - self.tgt["scale"]) * 0.08
        if fx1 is not None:
            want = 0.30 + 2.20 * min(fx1, 100) / 100.0
            self.tgt["warp"] += (want - self.tgt["warp"]) * 0.10
        if fx2 is not None:
            want = 0.80 - 0.60 * min(fx2, 100) / 100.0
            self.tgt["soft"] += (want - self.tgt["soft"]) * 0.10

    def advance(self, dt: float) -> None:
        dt = min(dt, 0.1)
        self.energy -= self.energy * dt / ENERGY_S
        e = self.energy / (1.0 + self.energy)                           # 0 .. 1
        for k in self.tgt:
            self.tgt[k] += (self.base[k] - self.tgt[k]) * dt / RELAX_S
        self.tgt["density"] += (self.base["density"] + 0.25 * e - self.tgt["density"]) * dt / RELAX_S * 4.0
        self.tgt["speed"] = self.base["speed"] * (1.0 + 2.0 * e)
        self.tgt["boil"] = self.base["boil"] * (1.0 + 2.0 * e)
        for k in self.cur:
            lo, hi, _, _ = RANGES[k]
            self.tgt[k] = min(hi, max(lo, self.tgt[k]))
            self.cur[k] += (self.tgt[k] - self.cur[k]) * dt / FOLLOW_S
        self.angle_tgt += (self.base_angle - self.angle_tgt) * dt / RELAX_S
        self.angle += (self.angle_tgt - self.angle) * dt / FOLLOW_S
        self.drift[0] += math.cos(self.angle) * self.cur["speed"] * dt
        self.drift[1] += math.sin(self.angle) * self.cur["speed"] * dt
        self.churn += self.cur["boil"] * dt
        self.gain = min(1.0, self.gain + dt / FADE_IN_S)

    def noise(self, x: float, y: float) -> float:
        xi, yi = math.floor(x), math.floor(y)
        fx, fy = x - xi, y - yi
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        lat = self.lattice

        def at(i, j):
            return lat[((j & 15) << 4) | (i & 15)]

        a = at(xi, yi) + (at(xi + 1, yi) - at(xi, yi)) * fx
        b = at(xi, yi + 1) + (at(xi + 1, yi + 1) - at(xi, yi + 1)) * fx
        return (a + (b - a) * fy) / 255.0

    def fbm(self, x: float, y: float) -> float:
        return 0.65 * self.noise(x, y) + 0.35 * self.noise(2.03 * x + 5.2, 2.03 * y + 1.3)

    def frame(self, top: int) -> list[int]:
        c = self.cur
        lo = 0.78 - 0.5 * c["density"] - c["soft"] / 2.0
        smoke_top = top * SMOKE_SHARE
        out = []
        for p in range(PADS):
            x, y = (p % PAD_COLS) * c["scale"], (p // PAD_COLS) * c["scale"]
            q1 = self.fbm(x + self.o1[0] + self.churn, y + self.o1[1])
            q2 = self.fbm(x + self.o2[0], y + self.o2[1] - self.churn)
            v = self.fbm(x + c["warp"] * 2.0 * (q1 - 0.5) + self.drift[0],
                         y + c["warp"] * 2.0 * (q2 - 0.5) + self.drift[1])
            lit = HAZE + (1.0 - HAZE) * smoothstep(lo, lo + c["soft"], v)
            want = int(lit * self.gain * smoke_top + 0.5)
            prev = self.sent[p]
            level = prev + max(-1, min(1, want - prev))                  # at most one level a frame
            self.sent[p] = level
            out.append(level)
        return out


def run(smoke: Smoke, seconds: float, top: int, pattern=None, tempo: float = 120.0, step_div: int = 4) -> list[int]:
    """Plays `pattern` (track -> {step: (note, fx1, fx2)}, length 16) for `seconds`, a frame every 40 ms."""
    step_s = 60.0 / tempo / step_div
    t, next_step, pos, levels = 0.0, 0.0, 0, [0] * PADS
    while t < seconds:
        while pattern is not None and next_step <= t:
            for steps in pattern.values():
                if pos in steps:
                    smoke.step(pos, 16, *steps[pos])
            pos = (pos + 1) % 16
            next_step += step_s
        smoke.advance(FRAME_S)
        levels = smoke.frame(top)
        t += FRAME_S
    return levels


# the example patterns: what plays while the pictures are taken
SIMPLE = {0: {0: (48, None, None), 4: (48, None, None), 8: (48, None, None), 12: (48, None, None)}}
BUSY = {
    0: {s: (84, 90, None) for s in range(0, 16, 2)},
    1: {s: (91, None, 95) for s in range(1, 16, 2)},
    2: {s: (79, 70, 80) for s in (0, 3, 6, 10, 12)},
}

# --- the pictures -----------------------------------------------------------------------------------------

PAD_W, PAD_GAP = 56, 8
GRID_X = (800 - (PAD_COLS * PAD_W + (PAD_COLS - 1) * PAD_GAP)) / 2
GRID_Y = (480 - (PAD_ROWS * PAD_W + (PAD_ROWS - 1) * PAD_GAP)) / 2


def pads_screen(title: str, levels: list[int], pressed: tuple[int, ...] = ()) -> Screen:
    """The pad grid: each pad's light is its level's gamma32 duty, as the eye sees it (duty ^ 1/2.2)."""
    s = Screen(title)
    s.rect(0, 0, 800, 480, "#000000")
    for p in range(PADS):
        x = GRID_X + (p % PAD_COLS) * (PAD_W + PAD_GAP)
        y = GRID_Y + (p // PAD_COLS) * (PAD_W + PAD_GAP)
        s.parts.append(f'<rect x="{x:g}" y="{y:g}" width="{PAD_W}" height="{PAD_W}" rx="6" fill="#1C1C1C" '
                       'stroke="#2A2A2A" stroke-width="1"/>')
        light = (GAMMA32[levels[p]] / 255.0) ** (1 / 2.2)
        if light > 0:
            s.parts.append(f'<rect x="{x:g}" y="{y:g}" width="{PAD_W}" height="{PAD_W}" rx="6" fill="#FFFFFF" '
                           f'fill-opacity="{light:.3f}"/>')
    for p in pressed:
        x = GRID_X + (p % PAD_COLS) * (PAD_W + PAD_GAP)
        y = GRID_Y + (p // PAD_COLS) * (PAD_W + PAD_GAP)
        s.mark(x, y, PAD_W, PAD_W)
    return s


BASE = ["Project Settings", "General", "MIDI", "USB", "Metronome", "Firmware", "Mods", "Info"]
MODS = ["Color Song", "Copy to New", "Global Swing", "Humanize", "Legato", "Master FX", "Resample", "Slice Loop",
        "Song Loop", "Synth FX", "Synths", "Track Length", "Visualizer", "Defaults"]
VISUALIZER = MODS.index("Visualizer")
# configMenu.cpp, projectVisualizerDesc (the plan's text)
DESC = ("Visualizer for this project: while a pattern plays, the pads show slow drifting smoke. Shift + "
        "Pattern or the Visual button on the Pattern screen turns it on or off. It is off when the project opens. ")


def mods_screen(title: str, value: str) -> Screen:
    values = ["Off", "Off", "Off", "Off", "Off", "On", "Off", "Off", "Off", "On", "On", "Off", value, ""]
    s = Screen(title)
    s.title_bar("Config")
    s.new_list(1, 29, COL * 2 - 3, 394, BASE, selected=0)
    boxes = s.new_list(COL * 2 + 1, 29, COL * 4 - 3, 394, MODS, values=values, selected=VISUALIZER)
    s.frame(COL * 2 + 1, 31, COL * 4 - 3, 391)
    s.cover(COL * 6 + 1, 29, COL * 2 - 2, 394)
    lines = textwrap.wrap(DESC, 22)
    for i, line in enumerate(lines):
        s.text(COL * 6 + 12, 50 + 22 * i, line, 5, "#AAAAAA", kind="val")
    s.bottom_bar(0b11000100)
    s.button(0, "Project Settings", x=COL)
    s.arrow(COL / 2 - 30, 444, up=True)
    s.arrow(COL * 1.5 + 30, 444, up=False)
    s.button(3, "Mods", x=COL * 4)
    s.arrow(COL * 2.5, 444, up=True)
    s.arrow(COL * 5.5, 444, up=False)
    s.button(6, "Back", color=GREY_77)
    s.button(7, "Enter", color=GREY_77)
    x, y, w, h = boxes[VISUALIZER]
    s.mark(x, y, w, h)
    s.mark(COL * 6 + 2, 30, COL * 2 - 4, 22 * len(lines) + 20)
    return s


def button_screen(title: str, state: str) -> Screen:
    """Page 3 with Humanize, Copy to New, Track Length and Visualizer on: Visual takes the fourth free
    button (column 5). Edit mode off, as while the smoke shows: the press-only buttons are greyed out."""
    s = pattern_screen(title, example(False), cursor_step=8, cursor_track=0, column=0,
                       right_label="1. Kick.wav", right_kind="demo", cursor_color=GREEN, state="play")
    page3(s, edit_mode=False)
    s.button(5, "Visual", state, 1, color2=GREY_77, kind2="val")
    cx = COL * 5 + COL / 2
    s.line(cx - 40, 474, cx + 40, 474, GREEN, 0.5)
    s.mark(COL * 5 + 3, 428, COL - 6, 48)
    return s


def reference() -> None:
    """core/mods/tests/visualizer_reference.inc: the model's frames for the host test, which plays the
    same patterns through the firmware's model. Regenerate after any change to the model."""
    cases = [("Demo", "SIMPLE", 3.0, 3), ("Night Drive", "SIMPLE", 3.0, 75), ("Demo", "BUSY", 60.0, 25)]
    lines = ["// Generated by tools/docs/mockups_visualizer.py --reference. Do not edit.", ""]
    for n, (name, pattern, seconds, every) in enumerate(cases):
        smoke = Smoke(name)
        lines.append(f"static const RefBase kRefBase{n} = {{ {', '.join(f'{smoke.base[k]:.7f}f' for k in RANGES)}, "
                     f"{smoke.base_angle:.7f}f, {{ {', '.join(str(b) for b in smoke.lattice[:8])} }} }};")
        frames, t, next_step, pos, step_s = [], 0.0, 0.0, 0, 60.0 / 120.0 / 4
        pat = globals()[pattern]
        count = 0
        while t < seconds:
            while next_step <= t:
                for steps in pat.values():
                    if pos in steps:
                        smoke.step(pos, 16, *steps[pos])
                pos = (pos + 1) % 16
                next_step += step_s
            smoke.advance(FRAME_S)
            levels = smoke.frame(31)
            t += FRAME_S
            count += 1
            if count % every == 0:
                frames.append(levels)
        lines.append(f"static const uint8_t kRefFrames{n}[{len(frames)}][48] = {{")
        lines += ["    { " + ", ".join(str(v) for v in f) + " }," for f in frames]
        lines.append("};")
        lines.append(f'static const RefCase kRef{n} = {{ "{name}", {pattern.lower()}Pattern, {seconds:.1f}, {every}, '
                     f"{len(frames)}, &kRefBase{n}, kRefFrames{n} }};")
        lines.append("")
    out = Path(__file__).resolve().parents[2] / "core" / "mods" / "tests" / "visualizer_reference.inc"
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("wrote", out)


def main() -> None:
    if "--reference" in sys.argv:
        reference()
        return
    write("visualizer-off.svg", mods_screen("Visualizer: Off", "Off"),
          "Config, Project Settings, Mods: the Visualizer line Off, selected, with its description")
    write("visualizer-on.svg", mods_screen("Visualizer: On", "On"),
          "Config, Project Settings, Mods: the Visualizer line On, selected, with its description")
    write("visualizer-button-on.svg", button_screen("Visualizer: the Visual button, On", "On"),
          "The Pattern screen while playing; page 3 of the bottom bar with the Visual button, showing On")
    write("visualizer-button-off.svg", button_screen("Visualizer: the Visual button, Off", "Off"),
          "The same with the Visual button showing Off")

    top = 31        # Config's pads brightness at its default (PADS_LIGHT_FRONT_DEFAULT)
    start = run(Smoke("Demo"), 3.0, top, SIMPLE)
    write("visualizer-pads-start.svg", pads_screen("Visualizer: the pads, 3 seconds after Play", start),
          "The 48 pads 3 seconds after Play in a project named Demo: the project's own smoke")
    other = run(Smoke("Night Drive"), 3.0, top, SIMPLE)
    write("visualizer-pads-other.svg", pads_screen("Visualizer: another project's smoke", other),
          "The same moment in a project named Night Drive, with the same pattern: a different smoke")
    busy = run(Smoke("Demo"), 60.0, top, BUSY)
    write("visualizer-pads-busy.svg", pads_screen("Visualizer: the pads after a minute of a busy pattern", busy),
          "The Demo project after a minute of high notes with high FX 1 and FX 2 values: finer, more swirled "
          "smoke with sharper edges, moving faster")
    pressed = list(start)
    pressed[17] = top   # CE's front layer: a pressed pad at the pads brightness, over the smoke
    write("visualizer-pads-press.svg", pads_screen("Visualizer: a pad pressed", pressed, pressed=(17,)),
          "The smoke from the first picture with one pad held: it lights fully, as in CE")


if __name__ == "__main__":
    main()

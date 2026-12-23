# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""CE's themes read from core/source/Themes.cpp, and the theme role each part of TR T0T's drawing takes
(core/mods/trtotCe.cpp: panelColor, cellColor and the rest). For the mockups and test_trtot_screen.py."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read_theme(name: str) -> dict:
    src = (ROOT / "core/source/Themes.cpp").read_text(encoding="utf-8", errors="replace")
    src = re.sub(r"//[^\n]*", "", src)
    consts = {n: v for n, v in re.findall(r"constexpr uint32_t (\w+) = (\w+);", src)}

    def value(word: str) -> str:
        while word in consts:
            word = consts[word]
        return f"#{int(word, 16):06X}" if word.lower().startswith("0x") else word

    body = re.search(r"constexpr Theme " + name + r"\s*=\s*\{(.*?)\n\};", src, re.S).group(1)
    theme: dict = {}
    for role, many, one in re.findall(r"\.(\w+)\s*=\s*(?:\{([^}]*)\}|(\w+))", body):
        theme[role] = [value(w) for w in re.findall(r"\w+", many)] if many else value(one)
    return theme


ORIGINAL, MONOCHROME, ANNIVERSARY = (read_theme(n) for n in ("themeDefault", "themeWhiteout", "themeAnniversary"))


def mix(a: str, b: str) -> str:
    """Half of each, as CE dims a color (tracker.cpp, dimFx1Color)"""
    return "#" + "".join(f"{(int(a[i:i + 2], 16) + int(b[i:i + 2], 16)) // 2:02X}" for i in (1, 3, 5))


def channels(c: str) -> list[int]:
    return [int(c[i:i + 2], 16) for i in (1, 3, 5)]


def brightness(c: str) -> int:
    r, g, b = channels(c)
    return r * 2 + g * 5 + b


def tenth(a: str, b: str) -> str:
    """A tenth of the way from a to b, rounded towards a as the firmware's division does (lineColor)"""
    return "#" + "".join(f"{x + int((y - x) / 10):02X}" for x, y in zip(channels(a), channels(b)))


def far(a: str, b: str) -> bool:
    """Colors that can be told apart as an accent and a hit (accentColor)"""
    return sum(abs(x - y) for x, y in zip(channels(a), channels(b))) > 130


class Roles:
    """The theme role each part of TR T0T's own drawing takes"""
    def __init__(self, t: dict):
        self.panel = t["activeBarColors"][4]              # as Arp Fill's panels
        self.gap = t["patternFillBgLabelColors"][1]       # between CE's columns
        self.cell, self.beat = t["patternTrackerColors"][11], t["patternTrackerColors"][12]  # every other 4 steps
        self.text = t["activeLabelsColors"][3]        # a label's value; small is its name
        self.small = t["activeLabelsColors"][0]
        self.number = t["patternTrackerColors"][16]       # the pattern's row numbers
        self.off = mix(self.small, self.panel)            # dimmed as CE dims
        self.hit = t["activeBarColors"][0]
        # past the row's length: a label's background, or its text when it's off if that's brighter
        self.repeat = max(t["activeLabelsColors"][1], t["inactiveLabelsColors"][0], key=brightness)
        self.yellow, self.red = t["yellow"], t["red"]
        self.line = tenth(self.panel, self.text)          # the Kit page's row
        self.accent = self.yellow if far(self.yellow, self.hit) else self.text  # an accent's bar
        self.hint = t["topBarLabelColors"][0]
        self.thumb, self.track = t["activeListColors"][2], t["activeListColors"][6]

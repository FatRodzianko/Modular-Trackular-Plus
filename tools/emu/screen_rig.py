# Modular-Trackular mods. SPDX-License-Identifier: MIT
"""The screen as the unit draws it, from the boot rig: CE's own display code builds each control's list
(cDisplay::buildControl, displayList's MCU capture) and puts the frame together (composeFrame), and
this reads the frame it sends (cDisplay::showFrame) and draws it.

Other rigs stub the API_* calls and count bytes, or catch setControlText2 and the like: they show what
a mod asks CE to draw, not what CE draws. Arp Fill 1.0 passed them with half its screen missing on the
unit (docs/mt/PAST_FAILURES.md). Here a control that isn't in the frame, a second line cLabel leaves
out, or a handle that points at another control shows as it does on the screen.

    python tools/emu/screen_rig.py <firmware.axf> <out.png>      boots, and draws the first Pattern screen

What it draws: the FT81x display list words the firmware writes (rectangles, points, lines, scissor,
colour and alpha, saved contexts) and text, from the firmware's own fonts (the glyphs loadFont sends
with writeFontRAMG). Not drawn: other bitmaps (icons, images) are grey boxes, gradients their first
colour, and stencil and edge strips are left out. It is a check of what is on the screen and where,
not of its exact pixels.
"""
from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from boot_rig import BootRig  # noqa: E402
from vtables import slots  # noqa: E402

W, H = 800, 480
RAM_G = 1 << 20
FONT_COUNT = 5                    # displayFontCount
FONT_SIZE = 280                   # sizeof(strFont): data[256], size, handle, address, source, width, height, ...


class ScreenRig(BootRig):
    """BootRig whose display driver keeps the font glyphs, and which keeps every frame CE shows."""

    def _fake_platform(self):
        super()._fake_platform()
        m = self.m
        self.ram_g = bytearray(RAM_G)
        self.frames: list[list[int]] = []
        vtable = m.r32(self.display_driver)
        stubs = {"writeFontRAMG": self._write_ram_g, "readDataRAMG": self._read_ram_g}
        for slot in slots(m.elf, "DisplayDriverImpl"):
            if slot.method in stubs:
                m.w32(vtable + 4 * slot.index, m.add_stub(stubs[slot.method]))
        self.frame_words = next(s for n, s in self.syms.items() if "frameWords" in n and s.size >= 4096)
        self.watch(m.addr("_ZN8cDisplay9showFrameEmm"), self._shown)

    def _write_ram_g(self, mm):
        data, size, at = mm.arg(1), mm.arg(2), mm.arg(3)
        if at + size <= RAM_G:
            self.ram_g[at:at + size] = bytes(mm.read(data, size))
        return 0

    def _read_ram_g(self, mm):
        out, size, at = mm.arg(1), mm.arg(2), mm.arg(3)
        if at + size <= RAM_G:
            mm.write(out, bytes(self.ram_g[at:at + size]))
        return 0

    def _shown(self, mm):
        count = mm.arg(1)
        if 0 < count <= self.frame_words.size // 4:
            self.frames.append(list(struct.unpack(f"<{count}I", mm.read(self.frame_words.addr, 4 * count))))

    def fonts(self) -> dict[int, dict]:
        """Each font's bitmap handle as bindFonts sets it, and its widths."""
        m = self.m
        base = m.addr("fonts")
        out = {}
        for i in range(FONT_COUNT):
            a = base + FONT_SIZE * i
            data = bytes(m.read(a, 256))
            _size, handle, address, source, width, height, fmt, stride = struct.unpack(
                "<IhxxIiHHBxH", m.read(a + 256, 24))
            first = next((c for c in range(127) if data[c]), 127)
            out[handle] = {"source": source - first * stride * height, "format": fmt, "stride": stride,
                           "width": width, "height": height, "widths": data[:128]}
        return out

    def shoot(self, loops: int = 6) -> "Frame":
        """The last frame CE showed after a few main loops (each loop builds what's queued and shows it)."""
        for _ in range(loops):
            self.loop()
            self.interrupt()
        if not self.frames:
            raise RuntimeError("no frame shown")
        return Frame(self.frames[-1], self.fonts(), self.ram_g)


def signed(v: int, bits: int) -> int:
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


class Frame:
    """One frame's display list, drawn into an RGB image, and the texts in it."""

    def __init__(self, words: list[int], fonts: dict[int, dict], ram_g: bytes):
        self.words = words
        self.fonts = fonts
        self.ram_g = ram_g
        self.pixels = bytearray(W * H * 3)
        self.texts: list[tuple[int, int, int, str, int]] = []   # x, y, font handle, text, colour
        self._draw()

    # -- drawing ------------------------------------------------------------------------------------
    def _fill(self, x0, y0, x1, y1, rgb, alpha=255):
        """x1 and y1 exclusive, clipped to the scissor"""
        sx0, sy0, sx1, sy1 = self.scissor
        x0, y0, x1, y1 = max(x0, sx0, 0), max(y0, sy0, 0), min(x1, sx1, W), min(y1, sy1, H)
        if x0 >= x1 or y0 >= y1 or not self.mask:
            return
        r, g, b = (rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255
        if alpha >= 255:
            row = bytes((r, g, b)) * (x1 - x0)
            for y in range(y0, y1):
                o = (y * W + x0) * 3
                self.pixels[o:o + len(row)] = row
            return
        for y in range(y0, y1):
            for x in range(x0, x1):
                self._blend(x, y, r, g, b, alpha)

    def _blend(self, x, y, r, g, b, alpha):
        o = (y * W + x) * 3
        p = self.pixels
        p[o] = (r * alpha + p[o] * (255 - alpha)) // 255
        p[o + 1] = (g * alpha + p[o + 1] * (255 - alpha)) // 255
        p[o + 2] = (b * alpha + p[o + 2] * (255 - alpha)) // 255

    def _glyph(self, x, y, handle, cell, rgb, alpha):
        f = self.bitmaps.get(handle)
        if f is None:
            return
        if f.get("widths") is None or f["format"] != 2:      # not a font: a grey box where it goes
            self._fill(x, y, x + f["width"], y + f["height"], 0x606060, 128)
            return
        r, g, b = (rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255
        stride, height = f["stride"], f["height"]
        at = f["source"] + cell * stride * height
        if at < 0 or at + stride * height > len(self.ram_g):
            return
        sx0, sy0, sx1, sy1 = self.scissor
        for row in range(height):
            py = y + row
            if not (max(sy0, 0) <= py < min(sy1, H)):
                continue
            line = self.ram_g[at + row * stride: at + (row + 1) * stride]
            for col in range(min(f["width"], stride * 2)):
                px = x + col
                if not (max(sx0, 0) <= px < min(sx1, W)):
                    continue
                v = (line[col // 2] >> (4 if col % 2 == 0 else 0)) & 15
                if v:
                    self._blend(px, py, r, g, b, v * 17 * alpha // 255)

    def _draw(self):
        self.scissor = (0, 0, W, H)
        self.mask = True
        state = {"rgb": 0xFFFFFF, "alpha": 255, "line": 16, "point": 16, "handle": 0, "cell": 0, "frac": 4,
                 "tx": 0, "ty": 0, "scissor": self.scissor, "mask": True}
        stack = []
        self.bitmaps = {h: dict(f) for h, f in self.fonts.items()}
        prim = 0
        verts: list[tuple[float, float]] = []
        run: list = []          # the glyphs of one text: x, y, handle, character, colour

        def end_run():
            if run:
                x, y, h, _, rgb = run[0]
                self.texts.append((x, y, h, "".join(c for *_, c, _ in run), rgb))
                run.clear()

        def vertex(x, y, handle=None, cell=None):
            nonlocal verts
            if prim == 1:           # BITMAPS
                h = state["handle"] if handle is None else handle
                c = state["cell"] if cell is None else cell
                ix, iy = int(x), int(y)
                self._glyph(ix, iy, h, c, state["rgb"], state["alpha"])
                if h in self.fonts and 32 <= c < 127:
                    if run and (run[-1][2] != h or abs(run[-1][1] - iy) > 1 or ix < run[-1][0]):
                        end_run()
                    run.append((ix, iy, h, chr(c), state["rgb"]))
                return
            if prim == 2:           # POINTS
                rad = state["point"] / 16
                self._fill(int(x - rad), int(y - rad), int(x + rad) + 1, int(y + rad) + 1, state["rgb"],
                           state["alpha"])
                return
            verts.append((x, y))
            if prim == 9 and len(verts) == 2:     # RECTS: the corners, widened by the line width past 1 px
                (ax, ay), (bx, by) = verts
                grow = max(0.0, state["line"] / 16 - 1)
                self._fill(int(min(ax, bx) - grow), int(min(ay, by) - grow), int(max(ax, bx) + grow) + 1,
                           int(max(ay, by) + grow) + 1, state["rgb"], state["alpha"])
                verts = []
            elif prim == 3 and len(verts) == 2:   # LINES: as thin rectangles along the axis they follow
                (ax, ay), (bx, by) = verts
                half = max(0.5, state["line"] / 16)
                if abs(ax - bx) >= abs(ay - by):
                    self._fill(int(min(ax, bx)), int((ay + by) / 2 - half + 0.5), int(max(ax, bx)) + 1,
                               int((ay + by) / 2 + half + 0.5), state["rgb"], state["alpha"])
                else:
                    self._fill(int((ax + bx) / 2 - half + 0.5), int(min(ay, by)),
                               int((ax + bx) / 2 + half + 0.5), int(max(ay, by)) + 1, state["rgb"], state["alpha"])
                verts = []
            elif prim == 4 and len(verts) == 2:   # LINE_STRIP
                last = verts[-1]
                prim_save = prim
                prim_line(verts[0], last)
                verts = [last]
                _ = prim_save

        def prim_line(a, b):
            nonlocal prim, verts
            saved = prim, verts
            prim, verts = 3, [a]
            vertex(*b)
            prim, verts = saved

        for w in self.words:
            top = w >> 30
            if top == 1:            # VERTEX2F
                scale = 1 << state["frac"]
                x = signed((w >> 15) & 0x7FFF, 15) / scale + state["tx"] / 16
                y = signed(w & 0x7FFF, 15) / scale + state["ty"] / 16
                vertex(x, y)
                continue
            if top == 2:            # VERTEX2II
                vertex(((w >> 21) & 511) + state["tx"] / 16, ((w >> 12) & 511) + state["ty"] / 16,
                       (w >> 7) & 31, w & 127)
                continue
            op, arg = w >> 24, w & 0xFFFFFF
            if op == 0x00:          # DISPLAY
                break
            elif op == 0x01:        # BITMAP_SOURCE
                self.bitmaps.setdefault(state["handle"], {})
                self.bitmaps[state["handle"]] = {"source": arg & 0x3FFFFF, "format": 0, "stride": 0,
                                                 "width": 0, "height": 0, "widths": None}
            elif op == 0x02:        # CLEAR_COLOR_RGB
                state["clear"] = arg
            elif op == 0x26:        # CLEAR
                if arg & 4:
                    self._fill(0, 0, W, H, state.get("clear", 0))
            elif op == 0x04:        # COLOR_RGB
                end_run()
                state["rgb"] = arg
            elif op == 0x10:        # COLOR_A
                state["alpha"] = arg & 255
            elif op == 0x05:        # BITMAP_HANDLE
                state["handle"] = arg & 31
            elif op == 0x06:        # CELL
                state["cell"] = arg & 127
            elif op == 0x07:        # BITMAP_LAYOUT
                b = self.bitmaps.setdefault(state["handle"], {"source": 0, "widths": None})
                b.update(format=(arg >> 19) & 31, stride=(arg >> 9) & 1023, height=arg & 511)
            elif op == 0x08:        # BITMAP_SIZE
                b = self.bitmaps.setdefault(state["handle"], {"source": 0, "widths": None, "format": 0,
                                                              "stride": 0, "height": 0})
                b.update(width=((arg >> 9) & 511) or 512, height=(arg & 511) or 512)
            elif op == 0x0D:        # POINT_SIZE
                state["point"] = arg & 0x1FFF
            elif op == 0x0E:        # LINE_WIDTH
                state["line"] = arg & 0xFFF
            elif op == 0x1B:        # SCISSOR_XY
                x, y = (arg >> 11) & 2047, arg & 2047
                _, _, x1, y1 = state["scissor"]
                w0, h0 = x1 - state["scissor"][0], y1 - state["scissor"][1]
                state["scissor"] = (x, y, x + w0, y + h0)
                self.scissor = state["scissor"]
            elif op == 0x1C:        # SCISSOR_SIZE
                x, y = state["scissor"][:2]
                state["scissor"] = (x, y, x + ((arg >> 12) & 4095), y + (arg & 4095))
                self.scissor = state["scissor"]
            elif op == 0x1F:        # BEGIN
                end_run()
                prim = arg & 15
                verts = []
            elif op == 0x21:        # END
                end_run()
                prim = 0
                verts = []
            elif op == 0x20:        # COLOR_MASK: drawn only when red, green or blue is written
                state["mask"] = bool(arg & 14)
                self.mask = state["mask"]
            elif op == 0x22:        # SAVE_CONTEXT
                stack.append(dict(state))
            elif op == 0x23:        # RESTORE_CONTEXT
                end_run()
                if stack:
                    state = stack.pop()
                self.scissor, self.mask = state["scissor"], state["mask"]
            elif op == 0x27:        # VERTEX_FORMAT
                state["frac"] = arg & 7
            elif op == 0x2B:        # VERTEX_TRANSLATE_X
                state["tx"] = signed(arg & 0x1FFFF, 17)
            elif op == 0x2C:        # VERTEX_TRANSLATE_Y
                state["ty"] = signed(arg & 0x1FFFF, 17)
        end_run()

    # -- reading it ---------------------------------------------------------------------------------
    def strings(self) -> list[str]:
        return [t for _, _, _, t, _ in self.texts]

    def find(self, text: str, region: tuple[int, int, int, int] | None = None) -> list[tuple]:
        """The texts that are text, or contain it, inside region (x0, y0, x1, y1) if given."""
        out = []
        for t in self.texts:
            x, y, _, s, _ = t
            if text in s and (region is None or (region[0] <= x < region[2] and region[1] <= y < region[3])):
                out.append(t)
        return out

    def pixel(self, x: int, y: int) -> int:
        o = (y * W + x) * 3
        return (self.pixels[o] << 16) | (self.pixels[o + 1] << 8) | self.pixels[o + 2]

    def count_color(self, rgb: int, region=(0, 0, W, H)) -> int:
        want = bytes(((rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255))
        n = 0
        for y in range(region[1], region[3]):
            row = self.pixels[(y * W + region[0]) * 3:(y * W + region[2]) * 3]
            n += sum(1 for i in range(0, len(row), 3) if row[i:i + 3] == want)
        return n

    def png(self) -> bytes:
        raw = b"".join(b"\0" + bytes(self.pixels[y * W * 3:(y + 1) * W * 3]) for y in range(H))

        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
                chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.png())


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    r = ScreenRig(sys.argv[1])
    r.boot()
    for _ in range(3000):
        r.loop()
        r.interrupt()
        if len(r.frames) > 5:
            break
    f = r.shoot()
    f.save(Path(sys.argv[2]))
    print(f"{len(r.frames)} frames; texts: {f.strings()[:40]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

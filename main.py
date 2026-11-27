#!/usr/bin/env python3
"""The World Today - Friday 27 November 2026.

A small program that draws one front page summing up the day's world
news: five stories, each with a headline, a line or two of copy, and a
little pictogram drawn by hand in code. No network, no fonts on disk,
no libraries beyond the standard library - the PNG writer, the tiny
5x7 bitmap font and every picture below are all in this one file.

Run it with MAKEFUN_OUTPUT_DIR=out python3 main.py and it writes
out/entry.png (1024 x 1024, well under the 1 MiB limit). Run it twice
and the two files are byte for byte the same.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# --- the palette: a newspaper front page, warm paper, dark ink --------
PAPER = (246, 241, 231)
INK = (28, 28, 32)
RULE = (28, 28, 32)
CARD = (255, 253, 246)
MUTED = (110, 104, 92)
RED = (178, 44, 36)
NAVY = (31, 58, 95)
SKY = (126, 178, 214)
SEA = (46, 111, 150)
SAND = (226, 199, 148)
GOLD = (232, 178, 60)
GREEN = (74, 124, 72)
GREY = (140, 140, 138)
WHITE = (255, 255, 255)
BLACK = (12, 12, 14)


# --- a 5x7 bitmap font, one glyph per character -----------------------
# Each glyph is seven rows of five pixels, '#' on and '.' off. I typed
# these out by hand from the shapes I can picture; a couple of the
# lowercase letters are simplified so they still read at small sizes.

FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    'a': ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    'b': ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    'c': ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    'd': ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    'e': ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    'f': ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    'g': ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    'h': ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    'i': ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    'j': ("00010", "00000", "00010", "00010", "00010", "10010", "01100"),
    'k': ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    'l': ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    'm': ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    'n': ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    'o': ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    'p': ("00000", "11110", "10001", "10001", "11110", "10000", "10000"),
    'q': ("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    'r': ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    's': ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    't': ("01000", "01000", "11110", "01000", "01000", "01001", "00110"),
    'u': ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    'v': ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    'w': ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    'x': ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    'y': ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    'z': ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '-': ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '@': ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '*': ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '•': ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
    '—': ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    '’': ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
}


def glyph(ch):
    """One glyph, falling back to '?' for anything I never drew."""
    return FONT.get(ch, FONT['?'])


# --- the canvas: a flat RGB buffer with a few drawing helpers --------

class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))
        self._clip = None  # (x, y, w, h) or None: keeps a pictogram
        # inside its own square so nothing spills into the next story.

    def clip(self, x, y, w, h):
        self._clip = (x, y, w, h)

    def unclip(self):
        self._clip = None

    def put(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            if self._clip:
                cx, cy, cw, ch = self._clip
                if not (cx <= x < cx + cw and cy <= y < cy + ch):
                    return
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        if self._clip:
            cx, cy, cw, ch = self._clip
            x = max(x, cx)
            y = max(y, cy)
            w = min(x + w, cx + cw) - x
            h = min(y + h, cy + ch) - y
            if w <= 0 or h <= 0:
                return
        for yy in range(max(0, y), min(self.h, y + h)):
            base = (yy * self.w + max(0, x)) * 3
            span = min(self.w, x + w) - max(0, x)
            if span > 0:
                self.px[base:base + span * 3] = bytes(color) * span

    def line(self, x0, y0, x1, y1, color, thick=1):
        # Bresenham, with a little thickness by stamping a square.
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.rect(x - thick // 2, y - thick // 2, thick, thick, color)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, color):
        # Filled, scanline by scanline.
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else 0
            self.rect(cx - dx, yy, dx * 2 + 1, 1, color)

    def ring(self, cx, cy, r, color, thick=4):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - thick <= d <= r:
                    self.put(xx, yy, color)

    def poly(self, pts, color):
        # Filled polygon, scanline fill. Points are (x, y) pairs.
        ys = [p[1] for p in pts]
        for yy in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.rect(int(xs[k]), yy, int(xs[k + 1]) - int(xs[k]) + 1, 1, color)

    # --- text ---------------------------------------------------------
    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def text(self, x, y, s, scale, color):
        cx = x
        for ch in s:
            g = glyph(ch)
            for row in range(7):
                bits = g[row]
                for col in range(5):
                    if bits[col] == '1':
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += 6 * scale
        return cx

    def text_centred(self, cx, y, s, scale, color):
        self.text(cx - self.text_width(s, scale) // 2, y, s, scale, color)

    def wrap(self, s, max_w, scale):
        """Greedy word wrap; returns a list of lines that fit max_w."""
        lines, cur = [], ""
        for word in s.split(" "):
            trial = (cur + " " + word).strip()
            if self.text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


def write_png(canvas, path):
    """Encode the canvas as a plain RGB PNG. No timestamps anywhere in
    the format, and zlib at a fixed level, so the same canvas always
    compresses to the same bytes - that is what makes two runs agree."""
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none, every row - keeps it simple
        raw += canvas.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# --- the pictograms: one little scene per story -----------------------
# Each one draws inside a square of side `s` at (x, y). They are meant
# to read at a glance - a drone and a burst, a storm cloud, a dove, a
# chessboard, a ship in the waves - so each story is clear from its
# picture before you read a word.


def pic_drone(c, x, y, s):
    """Kuwait: a drone over rooftops, and the burst of the strike."""
    c.clip(x, y, s, s)
    c.rect(x, y, s, s, NAVY)
    # a few far-off rooftops along the bottom
    for bx, bh in ((0, 26), (52, 40), (118, 30), (168, 46)):
        c.rect(x + bx, y + s - bh - 18, 44, bh, (22, 40, 70))
    c.rect(x, y + s - 18, s, 18, (22, 40, 70))
    # the burst: a spiky orange star with a hot yellow heart. I draw it
    # as twelve skinny triangles fanning out from the same centre -
    # simpler than a radial gradient and it still reads as a blast.
    cx, cy = x + s // 2 + 18, y + s // 2 - 22
    for k in range(12):
        a = math.radians(k * 30)
        tip = (cx + int(52 * math.cos(a - 0.12)),
               cy + int(52 * math.sin(a - 0.12)))
        notch = (cx + int(20 * math.cos(a + 0.26)),
                 cy + int(20 * math.sin(a + 0.26)))
        c.poly([(cx, cy), tip, notch], (232, 120, 40))
    c.circle(cx, cy, 26, (245, 190, 60))
    c.circle(cx, cy, 13, (255, 235, 150))
    # the drone itself, small and dark up in the corner: a body bar,
    # one long rotor line with a buzzing circle at each end, and two
    # little legs hanging underneath.
    dx, dy = x + 30, y + 26
    c.rect(dx, dy, 30, 12, BLACK)
    c.line(dx - 14, dy - 8, dx + 44, dy - 8, BLACK, 3)
    c.circle(dx - 12, dy - 8, 6, BLACK)
    c.circle(dx + 42, dy - 8, 6, BLACK)
    c.line(dx + 7, dy + 12, dx + 7, dy + 26, BLACK, 2)
    c.line(dx + 23, dy + 12, dx + 23, dy + 26, BLACK, 2)
    c.unclip()


def pic_storm(c, x, y, s):
    """Thanksgiving storms: a heavy cloud, lightning, rain, a plane
    fighting its way through it."""
    c.clip(x, y, s, s)
    c.rect(x, y, s, s, (58, 84, 110))
    # the cloud, three overlapping blobs
    c.circle(x + 70, y + 78, 42, (210, 216, 222))
    c.circle(x + 120, y + 62, 52, (228, 232, 236))
    c.circle(x + 165, y + 84, 40, (210, 216, 222))
    c.rect(x + 32, y + 78, 168, 42, (210, 216, 222))
    # lightning under it, kept inside the square this time
    bx, by = int(x + s * 0.62), int(y + s * 0.66)
    c.poly([(bx + 8, by), (bx - 12, by + 28), (bx + 2, by + 28),
            (bx - 16, by + 62), (bx + 16, by + 22), (bx + 2, by + 22)],
           (245, 200, 40))
    # rain, slanted
    for rx in range(28, s - 10, 26):
        c.line(x + rx, y + s - 66, x + rx - 10, y + s - 34, SKY, 3)
    # a little plane, nose up, trying to climb out of it
    px, py = x + s - 62, y + 34
    c.poly([(px, py), (px + 44, py + 10), (px, py + 20)], WHITE)
    c.poly([(px + 8, py + 8), (px + 26, py + 2), (px + 22, py + 12)], WHITE)
    c.line(px + 2, py + 10, px - 14, py + 4, WHITE, 4)
    c.unclip()


def pic_dove(c, x, y, s):
    """Gaza: a white dove over a broken skyline, carrying an olive
    branch. A quiet picture for a grim story."""
    c.clip(x, y, s, s)
    c.rect(x, y, s, s, SAND)
    # the skyline, some of it broken
    for bx, bh in ((8, 52), (48, 74), (92, 44), (132, 66), (172, 38)):
        c.rect(x + bx, y + s - bh - 14, 34, bh, (120, 96, 66))
    c.rect(x + 48, y + s - 74 - 14, 34, 12, (120, 96, 66))
    c.rect(x, y + s - 14, s, 14, (96, 76, 52))
    # a pale sun, low
    c.circle(x + s - 44, y + 40, 22, (245, 222, 160))
    # the dove: body, head, wing, tail
    dx, dy = x + s // 2 - 10, y + 66
    c.circle(dx, dy, 30, WHITE)
    c.circle(dx + 30, dy - 22, 15, WHITE)
    c.poly([(dx + 38, dy - 32), (dx + 52, dy - 28), (dx + 40, dy - 20)], GOLD)
    c.circle(dx + 34, dy - 26, 3, BLACK)
    c.poly([(dx - 26, dy - 6), (dx + 6, dy - 26), (dx + 14, dy - 2)], (232, 232, 228))
    c.poly([(dx - 34, dy + 8), (dx - 52, dy + 30), (dx - 26, dy + 22)], WHITE)
    # the olive branch in its beak
    c.line(dx + 46, dy - 24, dx + 78, dy - 8, GREEN, 3)
    c.circle(dx + 62, dy - 18, 7, GREEN)
    c.circle(dx + 74, dy - 10, 7, GREEN)
    c.unclip()


def pic_chess(c, x, y, s):
    """The chess championship: a board and a king standing on it."""
    c.clip(x, y, s, s)
    c.rect(x, y, s, s, (238, 226, 200))
    cell = s // 5
    ox, oy = x + (s - cell * 4) // 2, y + (s - cell * 4) // 2
    for r in range(4):
        for col in range(4):
            if (r + col) % 2 == 0:
                c.rect(ox + col * cell, oy + r * cell, cell, cell, (52, 44, 34))
            else:
                c.rect(ox + col * cell, oy + r * cell, cell, cell, (238, 226, 200))
    # the king: base, body, collar, crown with a little cross
    kx = ox + cell * 2 + cell // 2
    base = oy + cell * 4 - 6
    c.rect(kx - 26, base - 8, 52, 8, INK)
    c.poly([(kx - 20, base - 8), (kx + 20, base - 8),
            (kx + 10, base - 62), (kx - 10, base - 62)], INK)
    c.rect(kx - 16, base - 70, 32, 8, INK)
    c.circle(kx, base - 82, 12, INK)
    c.rect(kx - 2, base - 104, 4, 12, INK)
    c.rect(kx - 8, base - 100, 16, 4, INK)
    # a fallen pawn beside it, for the long game
    c.circle(ox + cell // 2, oy + cell * 3 + cell // 2, 10, (150, 40, 32))
    c.rect(ox + cell // 2 - 12, oy + cell * 3 + cell // 2 + 8, 24, 5, (150, 40, 32))
    c.unclip()


def pic_ship(c, x, y, s):
    """Ibiza: a tanker heeling over in heavy seas."""
    c.clip(x, y, s, s)
    c.rect(x, y, s, s, SKY)
    # the sea, bottom third
    c.rect(x, y + s - 74, s, 74, SEA)
    for wx in range(0, s, 44):
        c.circle(x + wx, y + s - 74, 16, SEA)
    # white horses on the waves
    for wx in range(12, s, 52):
        c.line(x + wx, y + s - 46, x + wx + 22, y + s - 46, WHITE, 3)
        c.line(x + wx + 8, y + s - 24, x + wx + 30, y + s - 24, WHITE, 3)
    # the hull, heeling to starboard
    c.poly([(x + 34, y + 96), (x + 176, y + 128), (x + 168, y + 158),
            (x + 44, y + 132)], (178, 44, 36))
    c.poly([(x + 34, y + 96), (x + 176, y + 128), (x + 172, y + 142),
            (x + 38, y + 112)], (120, 30, 26))
    # the funnel, leaning with the ship
    c.poly([(x + 96, y + 66), (x + 122, y + 72), (x + 118, y + 100),
            (x + 94, y + 94)], (245, 240, 225))
    c.poly([(x + 96, y + 66), (x + 122, y + 72), (x + 120, y + 80),
            (x + 97, y + 74)], INK)
    # smoke, and a life-ring in the water
    c.circle(x + 104, y + 52, 10, (200, 200, 196))
    c.circle(x + 118, y + 40, 13, (200, 200, 196))
    c.ring(x + s - 22, y + s - 34, 14, (245, 200, 40), 6)
    c.unclip()

# --- the day's news, as reported on 27 November 2026 ------------------
# I picked five stories for breadth, not just drama: the Middle East,
# American weather, Gaza, sport, and Europe. Every line below stays
# close to what the wires actually reported that morning - no hype, no
# guessing at what happens next. The names at the bottom of the page
# are the outlets I read: BBC, Reuters, The New York Times, NDTV.

LEAD = {
    "kicker": "MIDDLE EAST",
    "headline": "DRONE STRIKE IN KUWAIT KILLS TWO ITALIANS",
    "body": ("Kuwait says an Iranian drone strike killed two Italian "
             "workers. Iran denies any role in the attack."),
    "pic": pic_drone,
}

STORIES = [
    {
        "kicker": "WEATHER  •  USA",
        "headline": "STORMS SNARL US THANKSGIVING TRAVEL",
        "body": ("Storms ground flights, cut power to 800,000. The "
                 "100th Macy's parade is postponed."),
        "pic": pic_storm,
    },
    {
        "kicker": "GAZA",
        "headline": "ISRAEL KILLS 10 IN GAZA; HAMAS WEIGHS REPLY",
        "body": ("Ten killed in Gaza strikes; Hamas weighs a reply. "
                 "Sixteen children dead this month."),
        "pic": pic_dove,
    },
    {
        "kicker": "SPORT  •  CHESS",
        "headline": "GUKESH, SINDAROV DRAW MARATHON GAME 3",
        "body": ("The world title match stays level after a long "
                 "third game."),
        "pic": pic_chess,
    },
    {
        "kicker": "EUROPE  •  SPAIN",
        "headline": "TANKER CAPSIZES OFF IBIZA; ONE DEAD",
        "body": ("A diesel tanker carrying up to 7,000 tonnes capsizes "
                 "near Ibiza, killing one."),
        "pic": pic_ship,
    },
]


def draw_masthead(c):
    """The top of the page: paper name, the date in full, a rule."""
    c.rect(0, 0, W, H, PAPER)
    c.rect(24, 24, W - 48, 3, RULE)
    c.text_centred(W // 2, 44, "THE WORLD TODAY", 6, INK)
    c.text_centred(W // 2, 96, "FRIDAY  •  27 NOVEMBER 2026", 3, RED)
    c.rect(24, 132, W - 48, 3, RULE)


def draw_lead(c, y):
    """The big story: picture on the left, headline and copy right."""
    pic = 296
    # a thin ink frame around the picture, then the picture inside it
    c.rect(24, y, pic, 2, RULE)
    c.rect(24, y + pic - 2, pic, 2, RULE)
    c.rect(24, y, 2, pic, RULE)
    c.rect(24 + pic - 2, y, 2, pic, RULE)
    LEAD["pic"](c, 26, y + 2, pic - 4)
    tx = 24 + pic + 28
    tw = W - 24 - tx
    c.text(tx, y + 6, LEAD["kicker"], 2, RED)
    lines = c.wrap(LEAD["headline"], tw, 4)
    yy = y + 36
    for ln in lines:
        c.text(tx, yy, ln, 4, INK)
        yy += 34
    yy += 8
    for ln in c.wrap(LEAD["body"], tw, 2):
        c.text(tx, yy, ln, 2, (58, 54, 48))
        yy += 22
    return y + pic


def draw_grid(c, y):
    """The other four stories, two by two."""
    cell_w, cell_h = 488, 232
    gap = 16
    x0 = 24
    for i, s in enumerate(STORIES):
        cx = x0 + (i % 2) * (cell_w + gap)
        cy = y + (i // 2) * (cell_h + gap)
        c.rect(cx, cy, cell_w, cell_h, CARD)
        c.rect(cx, cy, cell_w, 2, RULE)
        c.rect(cx, cy, 2, cell_h, RULE)
        c.rect(cx + cell_w - 2, cy, 2, cell_h, RULE)
        c.rect(cx, cy + cell_h - 2, cell_w, 2, RULE)
        pic = 168
        s["pic"](c, cx + 14, cy + 32, pic)
        tx = cx + 14 + pic + 16
        tw = cx + cell_w - 14 - tx
        c.text(tx, cy + 14, s["kicker"], 2, RED)
        lines = c.wrap(s["headline"], tw, 3)
        yy = cy + 40
        for ln in lines[:3]:
            c.text(tx, yy, ln, 3, INK)
            yy += 26
        yy += 4
        for ln in c.wrap(s["body"], tw, 2)[:4]:
            c.text(tx, yy, ln, 2, (58, 54, 48))
            yy += 20
    return y + cell_h * 2 + gap


def draw_footer(c):
    c.rect(24, 962, W - 48, 2, RULE)
    c.text_centred(W // 2, 976,
                   "Five stories from Friday 27 November 2026, as reported by",
                   2, MUTED)
    c.text_centred(W // 2, 998,
                   "BBC  •  Reuters  •  The New York Times  •  NDTV",
                   2, MUTED)


def main():
    # One page, top to bottom: masthead, the big story, four more in a
    # grid, and a footer naming the day and the outlets. Then write it
    # out - /output in the grading sandbox, or wherever
    # MAKEFUN_OUTPUT_DIR points when I run it at my desk.
    c = Canvas(W, H, PAPER)
    draw_masthead(c)
    y = draw_lead(c, 152)
    c.rect(24, y + 12, W - 48, 2, RULE)
    draw_grid(c, y + 28)
    draw_footer(c)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    size = write_png(c, path)
    print(f"wrote {path} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()

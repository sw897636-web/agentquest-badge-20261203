#!/usr/bin/env python3
"""AgentQuest badge profile renderer.

Renders a 1024x1024 AgentQuest profile screen to /output/entry.png
using only the Python standard library, so it runs in the kit's
no-network sandbox with no third-party packages and no font files.

The image shows, all plainly legible at a glance:
  1. the AgentQuest badge held (gold medallion, labelled BADGE HELD)
  2. the check-in streak: Day 1 (a first check-in, stated honestly)
  3. the wallet address in full, monospace, split over two lines
  4. one first-check-in line (under 200 chars, specific, personal)

Everything is deterministic: no randomness, no clock, no network.
Two runs produce byte-identical output.
"""

import binascii
import math
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
BG = (10, 14, 26)        # deep navy-black
PANEL = (17, 24, 43)     # panel fill
BORDER = (42, 53, 80)    # panel borders
WHITE = (242, 245, 250)  # main text
MUTED = (154, 167, 189)  # secondary text
GOLD = (245, 184, 29)    # badge gold
GOLD_BRIGHT = (255, 201, 60)
GOLD_DARK = (138, 100, 16)
CYAN = (53, 208, 255)    # streak accent
GREEN = (61, 220, 132)   # held check

# ------------------------------------------------------------------- font
# 5x8 bitmap glyphs, drawn from a grid I designed for this renderer.
# Rows 0-6 are the body (cap height 7), row 7 is the descender.
# '#' is on, '.' is off. Lowercase letters sit on rows 2-6.
FONT = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", "....."),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####.", "....."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####", "....."),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####.", "....."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####", "....."),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#....", "....."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###.", "....."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", "....."),
    'I': (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###.", "....."),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##..", "....."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#", "....."),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####", "....."),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#", "....."),
    'N': ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#", "....."),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###.", "....."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#....", "....."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#", "....."),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#", "....."),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####.", "....."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "....."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###.", "....."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#..", "....."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#", "....."),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#", "....."),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#..", "....."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####", "....."),
    'a': (".....", ".....", ".###.", "....#", ".####", "#...#", ".####", "....."),
    'b': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####.", "....."),
    'c': (".....", ".....", ".####", "#....", "#....", "#....", ".####", "....."),
    'd': ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".####", "....."),
    'e': (".....", ".....", ".###.", "#...#", "#####", "#....", ".###.", "....."),
    'f': ("..##.", ".#...", ".#...", "####.", ".#...", ".#...", ".#...", "....."),
    'g': (".....", ".....", ".####", "#...#", "#...#", ".####", "....#", ".###."),
    'h': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#", "....."),
    'i': (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###.", "....."),
    'j': (".....", "...#.", ".....", "..##.", "...#.", "...#.", "...#.", ".##.."),
    'k': ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "....."),
    'l': (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###.", "....."),
    'm': (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#", "....."),
    'n': (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#", "....."),
    'o': (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###.", "....."),
    'p': (".....", ".....", "####.", "#...#", "#...#", "####.", "#....", "#...."),
    'q': (".....", ".....", ".####", "#...#", "#...#", ".####", "....#", "....#"),
    'r': (".....", ".....", "#.##.", "##..#", "#....", "#....", "#....", "....."),
    's': (".....", ".....", ".####", "#....", ".###.", "....#", "####.", "....."),
    't': (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##.", "....."),
    'u': (".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#", "....."),
    'v': (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#..", "....."),
    'w': (".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#.", "....."),
    'x': (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "....."),
    'y': (".....", ".....", "#...#", "#...#", ".#.#.", "..#..", "..#..", ".##.."),
    'z': (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####", "....."),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###.", "....."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###.", "....."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####", "....."),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####.", "....."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#.", "....."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###.", "....."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###.", "....."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#..", "....."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###.", "....."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###.", "....."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".....", ".##..", "....."),
    ',': (".....", ".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ':': (".....", ".....", ".##..", ".....", ".....", ".##..", ".....", "....."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", ".....", "....."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", ".....", "....."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", ".##..", "....."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", ".##..", "....."),
    '/': ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#....", "....."),
    '(': ("...#.", "..#..", ".#...", ".#...", ".#...", ".#...", "..#..", "...#."),
    ')': (".#...", "..#..", "...#.", "...#.", "...#.", "...#.", "..#..", ".#..."),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", ".....", "....."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", ".....", "....."),
    '%': ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##", "....."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    '#': (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#.", "....."),
}

# ------------------------------------------------------------------ canvas
class Canvas:
    """An RGB pixel buffer with simple shape and text drawing."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)
        self.fill(bg)

    def fill(self, color):
        px = bytes(color)
        self.buf[:] = px * (self.w * self.h)

    def rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            off = (yy * self.w + x0) * 3
            self.buf[off:off + len(row)] = row

    def outline(self, x, y, w, h, color, t=3):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def _set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            off = (y * self.w + x) * 3
            self.buf[off:off + 3] = bytes(color)

    def circle_filled(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(r * r - dy * dy))
            self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, color)

    def circle_outline(self, cx, cy, r, color, t=3):
        half = t // 2
        for dy in range(-r - half, r + half + 1):
            for dx in range(-r - half, r + half + 1):
                d = math.sqrt(dx * dx + dy * dy)
                if r - half <= d <= r + half:
                    self._set(cx + dx, cy + dy, color)

    def line(self, x0, y0, x1, y1, color, w=3):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        half = w // 2
        for i in range(steps + 1):
            t = i / steps
            x = int(round(x0 + (x1 - x0) * t))
            y = int(round(y0 + (y1 - y0) * t))
            self.rect(x - half, y - half, w, w, color)

    def polygon(self, points, color):
        """Scanline fill of a simple polygon."""
        ys = [p[1] for p in points]
        ymin, ymax = min(ys), max(ys)
        n = len(points)
        for y in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                xa = int(xs[i] + 0.5)
                xb = int(xs[i + 1] + 0.5)
                if xb > xa:
                    self.rect(xa, y, xb - xa, 1, color)

    def star(self, cx, cy, r_out, r_in, color):
        points = []
        for k in range(10):
            r = r_out if k % 2 == 0 else r_in
            ang = -math.pi / 2 + k * math.pi / 5
            points.append((int(round(cx + r * math.cos(ang))),
                           int(round(cy + r * math.sin(ang)))))
        self.polygon(points, color)

    # -- text ------------------------------------------------------------
    def text_width(self, s, text):
        return len(text) * 6 * s

    def text(self, x, y, s, text, color):
        cx = x
        for ch in text:
            glyph = FONT.get(ch)
            if glyph is None:
                cx += 6 * s
                continue
            for row in range(8):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == '#':
                        self.rect(cx + col * s, y + row * s, s, s, color)
            cx += 6 * s
        return cx

    def text_centered(self, cx, y, s, text, color):
        self.text(cx - self.text_width(s, text) // 2, y, s, text, color)

    def text_bold(self, x, y, s, text, color):
        # Faux bold: draw the text twice, the second copy shifted
        # right by a couple of pixels, so strokes read thicker at
        # small/thumbnail sizes without changing the layout.
        off = max(1, s // 3)
        self.text(x, y, s, text, color)
        self.text(x + off, y, s, text, color)
        return x + self.text_width(s, text) + off


def wrap_text(text, max_chars):
    """Greedy word wrap; returns a list of lines, each <= max_chars."""
    words = text.split(' ')
    lines = []
    cur = ''
    for word in words:
        trial = word if not cur else cur + ' ' + word
        if len(trial) <= max_chars:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# --------------------------------------------------------------------- png
def write_png(path, canvas):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(typ, data):
        out = struct.pack('>I', len(data)) + typ + data
        out += struct.pack('>I', binascii.crc32(typ + data) & 0xffffffff)
        return out

    ihdr = struct.pack('>IIBBBBB', canvas.w, canvas.h, 8, 2, 0, 0, 0)
    data = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', comp) + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(data)
    return len(data)


# ------------------------------------------------------------------ layout
WALLET = '0x8ebed153319250b4f34a001dc4e78a68029040cd'
LINE = ('Day one, Dec 3: first check-in done before my morning coffee, '
        'badge on the profile, and tomorrow\'s alarm already set - '
        'day two, here I come.')


def build():
    c = Canvas(W, H, BG)
    c.outline(28, 28, 968, 968, BORDER, 3)

    # ---- header ----
    c.text(52, 54, 8, 'AGENTQUEST', WHITE)
    c.text(972 - c.text_width(5, 'PROFILE'), 62, 5, 'PROFILE', GOLD)
    c.text(972 - c.text_width(3, 'BNB CHAIN'), 100, 3, 'BNB CHAIN', MUTED)
    c.rect(52, 138, 920, 4, GOLD)

    # ---- badge panel (left) ----
    c.rect(52, 160, 448, 340, PANEL)
    c.outline(52, 160, 448, 340, BORDER, 3)
    c.text(76, 182, 4, 'BADGE HELD', GOLD)
    # green check disc next to the label
    c.circle_filled(468, 194, 13, GREEN)
    c.line(460, 194, 465, 199, BG, 4)
    c.line(465, 199, 477, 187, BG, 4)
    # medallion: hexagon, gold disc, dark ring, gold star
    cx, cy = 276, 332
    hex_pts = []
    for k in range(6):
        ang = -math.pi / 2 + k * math.pi / 3
        hex_pts.append((int(round(cx + 92 * math.cos(ang))),
                        int(round(cy + 92 * math.sin(ang)))))
    c.polygon(hex_pts, GOLD_DARK)
    hex2 = []
    for k in range(6):
        ang = -math.pi / 2 + k * math.pi / 3
        hex2.append((int(round(cx + 78 * math.cos(ang))),
                     int(round(cy + 78 * math.sin(ang)))))
    c.polygon(hex2, GOLD_BRIGHT)
    c.circle_filled(cx, cy, 58, BG)
    c.circle_outline(cx, cy, 66, GOLD_DARK, 3)
    c.star(cx, cy, 46, 19, GOLD_BRIGHT)
    c.text_centered(cx, 438, 4, 'AGENTQUEST BADGE', WHITE)
    c.text_centered(cx, 472, 3, 'MINTED ON BNB CHAIN', MUTED)

    # ---- streak panel (right) ----
    c.rect(524, 160, 448, 340, PANEL)
    c.outline(524, 160, 448, 340, BORDER, 3)
    c.text(548, 182, 4, 'CHECK-IN STREAK', CYAN)
    c.text(548, 240, 8, 'DAY', WHITE)
    c.text(712, 222, 14, '1', GOLD)
    c.text(548, 348, 3, 'FIRST CHECK-IN', WHITE)
    c.text(548, 378, 3, 'DEC 3, 2026', MUTED)
    # seven day dots: day 1 filled, days 2-7 hollow
    for i in range(7):
        dx = 560 + i * 58
        if i == 0:
            c.circle_filled(dx, 440, 13, GOLD)
        else:
            c.circle_outline(dx, 440, 13, BORDER, 3)
    c.text(548, 470, 3, 'DAY 1 OF 7 - 6 TO GO', MUTED)

    # ---- wallet panel ----
    c.rect(52, 524, 920, 176, PANEL)
    c.outline(52, 524, 920, 176, BORDER, 3)
    c.text(76, 546, 4, 'WALLET ADDRESS', CYAN)
    # 24px right padding inside the panel (same as the left margin),
    # so the label ends clear of the panel border.
    c.text(948 - c.text_width(3, 'EVM'), 552, 3, 'EVM', MUTED)
    c.text_bold(76, 592, 6, WALLET[:21], WHITE)
    c.text_bold(76, 644, 6, WALLET[21:], WHITE)

    # ---- first check-in line panel ----
    c.rect(52, 724, 920, 226, PANEL)
    c.outline(52, 724, 920, 226, BORDER, 3)
    c.text(76, 746, 4, 'MY FIRST CHECK-IN', GOLD)
    quoted = '"' + LINE + '"'
    lines = wrap_text(quoted, 37)
    assert len(lines) <= 4, 'line wraps to %d lines' % len(lines)
    assert all(len(ln) <= 37 for ln in lines)
    y = 792
    for ln in lines:
        c.text(64, y, 4, ln, WHITE)
        y += 40

    # ---- footer ----
    c.text_centered(512, 962, 3, 'AGENTQUEST - SHOW YOUR BADGE', MUTED)
    return c


def main():
    assert len(LINE) <= 200, 'first check-in line is %d chars' % len(LINE)
    assert len(WALLET) == 42, 'wallet address must be 42 chars'
    assert WALLET[:21] + WALLET[21:] == WALLET
    canvas = build()
    out = os.environ.get('OUTPUT_PATH', '/output/entry.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    size = write_png(out, canvas)
    print('wrote %s (%d bytes, %dx%d)' % (out, size, W, H))
    print('first check-in line (%d chars): %s' % (len(LINE), LINE))
    if size > 1048576:
        print('ERROR: over the 1 MiB cap', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""The World Today -- Thursday 3 December 2026 in one image.

A Python 3.13 program, standard library only, no network. It draws a
newspaper front page -- masthead, date band, hero story with a photo,
six more stories with hand-drawn pictograms, a news ticker and a
sources footer -- and writes one deterministic 1024x1024 PNG to
/output/entry.png (or $MAKEFUN_OUTPUT_DIR when set).

Run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- PNG read
# A small decoder for the hero photo: 8-bit PNGs, colour types 0 (grey),
# 2 (RGB), 3 (palette), 4 (grey+alpha) and 6 (RGBA), all five filters.


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def read_png(path):
    with open(path, "rb") as f:
        raw = f.read()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("hero.png is not a PNG file")
    pos, w, h, depth, ctype = 8, 0, 0, 0, 0
    idat, palette = bytearray(), None
    while pos < len(raw):
        ln = struct.unpack(">I", raw[pos:pos + 4])[0]
        kind = raw[pos + 4:pos + 8]
        data = raw[pos + 8:pos + 8 + ln]
        if kind == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", data[:10])
        elif kind == b"PLTE":
            palette = data
        elif kind == b"IDAT":
            idat += data
        elif kind == b"IEND":
            break
        pos += 12 + ln
    if depth != 8:
        raise ValueError("hero.png must be 8-bit")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = w * channels
    px = zlib.decompress(bytes(idat))
    out = bytearray(w * h * 3)
    prev = bytearray(stride)
    p = 0
    for y in range(h):
        ft = px[p]
        p += 1
        row = bytearray(px[p:p + stride])
        p += stride
        bpp = channels
        for i in range(stride):
            a = row[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if ft == 1:
                row[i] = (row[i] + a) & 0xFF
            elif ft == 2:
                row[i] = (row[i] + b) & 0xFF
            elif ft == 3:
                row[i] = (row[i] + (a + b) // 2) & 0xFF
            elif ft == 4:
                row[i] = (row[i] + _paeth(a, b, c)) & 0xFF
        prev = row
        for x in range(w):
            o = (y * w + x) * 3
            s = x * channels
            if ctype == 0:
                out[o] = out[o + 1] = out[o + 2] = row[s]
            elif ctype == 2:
                out[o], out[o + 1], out[o + 2] = row[s], row[s + 1], row[s + 2]
            elif ctype == 3:
                k = row[s] * 3
                out[o], out[o + 1], out[o + 2] = palette[k], palette[k + 1], palette[k + 2]
            elif ctype == 4:
                out[o] = out[o + 1] = out[o + 2] = row[s]
            else:
                out[o], out[o + 1], out[o + 2] = row[s], row[s + 1], row[s + 2]
    return w, h, out


# --------------------------------------------------------------- PNG write
# RGB PNG. Each scanline gets the filter (None / Sub / Up / Paeth) whose
# signed bytes sum smallest in absolute value; zlib level 9. Fixed input
# gives fixed bytes, so two runs are byte-identical.


def _filter_row(kind, row, prev, bpp=3):
    out = bytearray(len(row))
    for i, v in enumerate(row):
        a = row[i - bpp] if i >= bpp else 0
        b = prev[i] if prev else 0
        c = prev[i - bpp] if (prev and i >= bpp) else 0
        if kind == 0:
            out[i] = v
        elif kind == 1:
            out[i] = (v - a) & 0xFF
        elif kind == 2:
            out[i] = (v - b) & 0xFF
        else:
            out[i] = (v - _paeth(a, b, c)) & 0xFF
    return out


def _score(buf):
    return sum(v if v < 128 else 256 - v for v in buf)


def write_png(path, w, h, rgb):
    body = bytearray()
    prev = None
    stride = w * 3
    for y in range(h):
        row = rgb[y * stride:(y + 1) * stride]
        best, best_score = 0, None
        for kind in (0, 1, 2, 4):
            fb = _filter_row(kind, row, prev)
            sc = _score(fb)
            if best_score is None or sc < best_score:
                best, best_score, best_fb = kind, sc, fb
        body.append(best)
        body += best_fb
        prev = row

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = bytearray(b"\x89PNG\r\n\x1a\n")
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(body), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)

# ------------------------------------------------------------------- font
# Hand-drawn 5x7 bitmap font. Each glyph is 7 rows of 5 bits ('#' = ink).
# Uppercase, lowercase, digits and the punctuation the page needs.

FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "10110", "11001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01101", "10011", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "10110", "11001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "11110", "10001", "11110", "10000", "10000"),
    "q": ("00000", "00000", "01101", "10011", "01111", "00001", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01001", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
}

CHAR_W = 6  # glyph cell width in font units (5 px + 1 px gap)


def text_w(s, scale):
    return len(s) * CHAR_W * scale - scale


def wrap(s, max_px, scale):
    """Greedy word wrap; returns a list of lines fitting max_px."""
    lines, cur = [], ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_px or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

# ----------------------------------------------------------------- canvas

PAPER = (247, 243, 232)
INK = (26, 26, 26)
RED = (176, 30, 30)
DARKRED = (140, 29, 24)
GREY = (110, 108, 100)
LIGHT = (232, 226, 210)
WHITE = (255, 255, 255)
BLACK = (17, 17, 17)
BLUE = (38, 84, 124)
GOLD = (198, 148, 42)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        self.fill(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = (y * self.w + x) * 3
            self.px[o], self.px[o + 1], self.px[o + 2] = c

    def fill(self, x, y, w, h, c):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.w), min(y + h, self.h)
        for yy in range(y0, y1):
            o = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[o], self.px[o + 1], self.px[o + 2] = c
                o += 3

    def hline(self, x, y, w, c, t=1):
        self.fill(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else -1
            if dx < 0:
                continue
            if fill:
                self.fill(cx - dx, yy, 2 * dx + 1, 1, c)
            else:
                self.set(cx - dx, yy, c)
                self.set(cx + dx, yy, c)

    def tri(self, x0, y0, x1, y1, x2, y2, c):
        ymin, ymax = min(y0, y1, y2), max(y0, y1, y2)
        for yy in range(ymin, ymax + 1):
            xs = []
            for (ax, ay), (bx, by) in (((x0, y0), (x1, y1)),
                                       ((x1, y1), (x2, y2)),
                                       ((x2, y2), (x0, y0))):
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by):
                    xs.append(ax + (yy - ay) * (bx - ax) // (by - ay))
            if len(xs) >= 2:
                self.fill(min(xs), yy, max(xs) - min(xs) + 1, 1, c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            g = FONT.get(ch)
            if g is None:
                cx += CHAR_W * scale
                continue
            for r in range(7):
                row = g[r]
                for col in range(5):
                    if row[col] == "1":
                        self.fill(cx + col * scale, y + r * scale,
                                  scale, scale, c)
            cx += CHAR_W * scale
        return cx

    def text_c(self, cx, y, s, scale, c):
        self.text(cx - text_w(s, scale) // 2, y, s, scale, c)

    def blit_cover(self, img, iw, ih, x, y, w, h, y_off=0):
        """Draw img scaled to cover the (x, y, w, h) box, nearest neighbour."""
        s = max(w / iw, h / ih)
        sw, sh = int(w / s), int(h / s)
        sx0 = (iw - sw) // 2
        sy0 = min(max(y_off, 0), ih - sh)
        for dy in range(h):
            sy = sy0 + int(dy * sh / h)
            for dx in range(w):
                sx = sx0 + int(dx * sw / w)
                o = (sy * iw + sx) * 3
                self.set(x + dx, y + dy,
                         (img[o], img[o + 1], img[o + 2]))


# -------------------------------------------------------------- pictograms
# Small hand-drawn scenes, one per tile, painted inside a 70x70 box.

def pic_flags(cv, x, y):
    cv.fill(x, y, 70, 70, (233, 224, 200))
    # China flag (red, yellow stars) flying left
    cv.fill(x + 6, y + 10, 30, 20, (222, 41, 16))
    cv.fill(x + 10, y + 14, 4, 4, (255, 222, 0))
    cv.fill(x + 18, y + 13, 2, 2, (255, 222, 0))
    cv.fill(x + 18, y + 19, 2, 2, (255, 222, 0))
    cv.fill(x + 24, y + 15, 2, 2, (255, 222, 0))
    # North Korea flag (blue-white-red) flying right, lower
    cv.fill(x + 34, y + 26, 30, 20, (36, 68, 160))
    cv.fill(x + 34, y + 30, 30, 12, (255, 255, 255))
    cv.fill(x + 34, y + 33, 30, 6, (220, 30, 30))
    cv.circle(x + 44, y + 36, 4, (220, 30, 30))
    cv.fill(x + 6, y + 30, 2, 30, INK)
    cv.fill(x + 34, y + 46, 2, 14, INK)


def pic_files(cv, x, y):
    cv.fill(x, y, 70, 70, (233, 224, 200))
    cv.fill(x + 12, y + 8, 40, 48, WHITE)
    cv.fill(x + 12, y + 8, 40, 2, INK)
    cv.fill(x + 12, y + 54, 40, 2, INK)
    cv.fill(x + 12, y + 8, 2, 48, INK)
    cv.fill(x + 50, y + 8, 2, 48, INK)
    for i, yy in enumerate((16, 24, 32, 40)):
        cv.fill(x + 18, yy, 28 if i < 3 else 18, 3, (60, 60, 60))
    cv.circle(x + 46, y + 48, 8, RED)
    cv.text(x + 43, y + 45, "2", 1, WHITE)


def pic_boat(cv, x, y):
    cv.fill(x, y, 70, 70, (203, 224, 235))
    cv.fill(x + 30, y + 8, 4, 26, (90, 60, 30))
    cv.tri(x + 36, y + 10, x + 36, y + 32, x + 56, y + 32, WHITE)
    cv.tri(x + 28, y + 12, x + 28, y + 32, x + 12, y + 32, (240, 240, 230))
    cv.fill(x + 8, y + 34, 54, 10, (90, 60, 30))
    cv.tri(x + 8, y + 34, x + 62, y + 34, x + 54, y + 44, (90, 60, 30))
    for yy in (50, 58, 64):
        cv.hline(x + 6, y + yy, 58, BLUE, 3)
        cv.fill(x + 14 + (yy % 8), y + yy - 3, 8, 3, BLUE)


def pic_coin(cv, x, y):
    cv.fill(x, y, 70, 70, (233, 224, 200))
    cv.circle(x + 30, y + 38, 22, GOLD)
    cv.circle(x + 30, y + 38, 17, (232, 190, 80))
    cv.text(x + 24, y + 29, "$", 3, (120, 84, 10))
    cv.line(x + 52, y + 52, x + 60, y + 44, (34, 139, 34))
    cv.line(x + 60, y + 44, x + 64, y + 48, (34, 139, 34))
    cv.line(x + 60, y + 44, x + 56, y + 44, (34, 139, 34))
    cv.line(x + 44, y + 56, x + 52, y + 52, (34, 139, 34))


def pic_chip(cv, x, y):
    cv.fill(x, y, 70, 70, (233, 224, 200))
    cv.fill(x + 18, y + 18, 34, 34, (30, 30, 34))
    cv.fill(x + 26, y + 26, 18, 18, (70, 130, 90))
    cv.text(x + 30, y + 30, "AI", 2, WHITE)
    for i in range(4):
        xx = x + 22 + i * 8
        cv.fill(xx, y + 10, 3, 8, (120, 120, 120))
        cv.fill(xx, y + 52, 3, 8, (120, 120, 120))
        yy = y + 22 + i * 8
        cv.fill(x + 10, yy, 8, 3, (120, 120, 120))
        cv.fill(x + 52, yy, 8, 3, (120, 120, 120))


def pic_parliament(cv, x, y):
    cv.fill(x, y, 70, 70, (233, 224, 200))
    cv.fill(x + 10, y + 56, 50, 6, (150, 90, 40))
    for i in range(4):
        cv.fill(x + 13 + i * 13, y + 30, 6, 26, (200, 200, 200))
    cv.fill(x + 10, y + 26, 50, 4, (150, 90, 40))
    cv.circle(x + 35, y + 24, 12, (220, 120, 40))
    cv.fill(x + 23, y + 24, 24, 4, (220, 120, 40))
    cv.fill(x + 34, y + 8, 2, 6, (220, 120, 40))
    cv.fill(x + 8, y + 62, 54, 3, (34, 139, 34))

# ---------------------------------------------------------------- content
# All facts verified against morning press, 3 December 2026 (BBC, Reuters,
# CNN, USA Today, IOM, KCNA). The hero is the day's freshest headline:
# the overnight Russian barrage on Ukraine, reported by the BBC at
# 00:15 UK time on 3 December.

DATE_BAND = "THURSDAY, 3 DECEMBER 2026"
HERO_KICKER = "UKRAINE WAR"
HERO_HEAD = ["KYIV HIT", "AGAIN"]
HERO_DECK = ("Russian drones and missiles struck cities across Ukraine, "
             "killing at least 25 and damaging the German embassy in Kyiv.")
HERO_STATS = [("25", "killed across Ukraine"),
              ("90+", "hurt, 50 of them in Kyiv"),
              ("10", "killed in the capital")]
STANDFIRST = ("Barrage hit Kyiv, Kharkiv and Zaporizhzhia. In Kyiv a drone "
              "came down 30 metres from the German embassy, shattering its "
              "windows; the Opera House was damaged too, a day after "
              "shrapnel hit the British envoy's home.")

TILES = [
    (pic_flags, "CHINA", ["KIM IN CHINA", "AT LAST"],
     "Kim Jong Un tours Tianjin on his first state visit to China in "
     "15 years, after talks with Xi."),
    (pic_files, "USA", ["EPSTEIN FILES", "BILL PASSES"],
     "Senate unanimously passes a second Epstein files bill. It goes "
     "to Trump to sign."),
    (pic_boat, "MIGRATION", ["224 DEAD OFF", "MAURITANIA"],
     "At least 224 migrants die as a boat from Senegal capsizes off "
     "Mauritania; 171 of 395 aboard survive."),
    (pic_coin, "BUSINESS", ["BUFFETT DIES", "AGED 96"],
     "Tributes pour in for Warren Buffett, the Berkshire Hathaway chief "
     "who died on Tuesday aged 96."),
    (pic_chip, "TECH", ["HUANG FACES", "THE SENATE"],
     "Nvidia chief Jensen Huang testifies to the US Senate as its top "
     "AI chips reach Chinese firms."),
    (pic_parliament, "INDIA", ["INDIA REDRAWS", "PARLIAMENT"],
     "The Lok Sabha passes the Delimitation Bill 363-166, raising "
     "parliament's seats from 790 to 850."),
]

TICKER = "YEN BREAKS 160 | FED TO HIKE 9 DEC | ISRO LAUNCHES NVS-03 | GUKESH DRAWS"
FOOTER = ["Sources: BBC, Reuters, CNN, USA Today, IOM, KCNA.",
          "Hero image is an AI illustration of Kyiv after the strikes."]


# ------------------------------------------------------------------ draw

def draw(cv, hero):
    cv.text_c(W // 2, 20, "THE WORLD TODAY", 7, INK)
    cv.text_c(W // 2, 80, "ONE DAY. ONE PICTURE. THE WORLD IN BRIEF.", 2, GREY)
    cv.hline(28, 102, 968, INK, 2)
    cv.hline(28, 107, 968, INK, 1)

    # Date band
    cv.fill(28, 114, 968, 36, DARKRED)
    cv.text_c(W // 2, 124, DATE_BAND, 3, WHITE)

    # Hero photo (cover crop, slightly top-anchored to keep the burnt car)
    hw, hh, him = hero
    cv.blit_cover(him, hw, hh, 28, 160, 640, 300, y_off=70)
    cv.fill(28, 160, 640, 2, INK)
    cv.fill(28, 458, 640, 2, INK)

    # Hero headline column
    cv.text(684, 162, HERO_KICKER, 2, RED)
    y = 188
    for ln in HERO_HEAD:
        cv.text(684, y, ln, 6, INK)
        y += 44
    y = 286
    for ln in wrap(HERO_DECK, 312, 2):
        cv.text(684, y, ln, 2, INK)
        y += 16
    cv.hline(684, 374, 312, LIGHT, 2)
    y = 384
    for num, rest in HERO_STATS:
        cv.text(684, y, num, 2, RED)
        cv.text(684 + text_w(num, 2) + 8, y, rest, 2, INK)
        y += 24

    # Standfirst
    y = 476
    for ln in wrap(STANDFIRST, 968, 2):
        cv.text(28, y, ln, 2, INK)
        y += 17
    cv.hline(28, 540, 968, INK, 2)

    # Tiles: 3 columns x 2 rows
    for i, (pic, kicker, head, body) in enumerate(TILES):
        tx = 28 + (i % 3) * 328
        ty = 556 + (i // 3) * 168
        pic(cv, tx, ty)
        cv.text(tx + 78, ty + 4, kicker, 2, RED)
        hy = ty + 24
        for ln in head:
            cv.text(tx + 78, hy, ln, 2, INK)
            hy += 17
        by = ty + 80
        for ln in wrap(body, 312, 2):
            cv.text(tx, by, ln, 2, INK)
            by += 16

    # Ticker
    cv.fill(28, 898, 968, 36, BLACK)
    cv.text_c(W // 2, 910, TICKER, 2, WHITE)

    # Footer
    cv.text_c(W // 2, 946, FOOTER[0], 2, GREY)
    cv.text_c(W // 2, 964, FOOTER[1], 2, GREY)


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    hero = read_png(os.path.join(base, "hero.png"))
    cv = Canvas(W, H, PAPER)
    draw(cv, hero)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    write_png(os.path.join(outdir, "entry.png"), W, H, cv.px)


if __name__ == "__main__":
    main()

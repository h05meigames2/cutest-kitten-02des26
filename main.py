"""Cutest Kitten Picture Showdown - entry generator (Python stdlib only).

Draws a ginger kitten peeking out of a woven basket, 1024x1024 PNG.
No third-party libraries, no external files, no fonts, no network.
Everything is painted pixel by pixel onto an RGB framebuffer and
encoded to PNG by hand (zlib + struct).

Scene: ginger kitten peeking from a woven basket, front paws on the
rim, one paw waving, big shiny eyes, pink nose, blushing cheeks, a
small butterfly near one ear, a ball of yarn at the basket's foot,
and a small speech bubble holding a heart (no text - no font files).
Warm morning light, soft colours, 1024x1024 canvas.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---- palette ---------------------------------------------------------
SKY_TOP = (255, 233, 201)
SKY_BOT = (255, 246, 227)
FLOOR_TOP = (232, 195, 154)
FLOOR_BOT = (211, 165, 106)
SUN = (255, 214, 140)
CLOUD = (255, 255, 255)
BASKET_LIGHT = (176, 122, 69)
BASKET_DARK = (138, 90, 46)
BASKET_RIM = (138, 90, 46)
BASKET_OPEN = (94, 58, 28)
BASKET_WEAVE = (154, 101, 53)
FUR = (242, 166, 90)
FUR_DARK = (217, 126, 43)
CREAM = (252, 227, 192)
PINK_EAR = (242, 160, 168)
NOSE = (242, 140, 160)
BLUSH = (242, 160, 168)
EYE_IRIS = (240, 161, 60)
EYE_LINE = (138, 90, 46)
PUPIL = (58, 36, 16)
YARN = (232, 106, 146)
YARN_DARK = (201, 79, 120)
BUTTERFLY = (255, 158, 125)
BUTTERFLY_LT = (255, 184, 158)
HEART = (232, 93, 117)
WHISKER = (255, 243, 220)


class Canvas:
    """Simple RGB framebuffer with shape helpers."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def blend_px(self, x, y, r, g, b, a):
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        if a <= 0.0:
            return
        if a >= 1.0:
            i = (y * self.w + x) * 3
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b
            return
        i = (y * self.w + x) * 3
        p = self.px
        ia = 1.0 - a
        p[i] = int(p[i] * ia + r * a)
        p[i + 1] = int(p[i + 1] * ia + g * a)
        p[i + 2] = int(p[i + 2] * ia + b * a)

    def hline(self, x0, x1, y, r, g, b):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes((r, g, b)) * n

    def hline_blend(self, x0, x1, y, r, g, b, a):
        if y < 0 or y >= self.h or a <= 0.0:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        p = self.px
        ia = 1.0 - a
        base = y * self.w
        for x in range(x0, x1 + 1):
            i = (base + x) * 3
            p[i] = int(p[i] * ia + r * a)
            p[i + 1] = int(p[i + 1] * ia + g * a)
            p[i + 2] = int(p[i + 2] * ia + b * a)

    def vgrad(self, y0, y1, top, bottom):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            t = (y - y0) / max(1, (y1 - y0))
            r = int(top[0] + (bottom[0] - top[0]) * t)
            g = int(top[1] + (bottom[1] - top[1]) * t)
            b = int(top[2] + (bottom[2] - top[2]) * t)
            self.hline(0, self.w - 1, y, r, g, b)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        """Filled ellipse with a 1px feathered edge."""
        r, g, b = color
        y0 = max(0, int(math.floor(cy - ry)))
        y1 = min(self.h - 1, int(math.ceil(cy + ry)))
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if t <= -1.0 or t >= 1.0:
                continue
            half = rx * math.sqrt(1.0 - t * t)
            xl = cx - half
            xr = cx + half
            xi0 = int(math.ceil(xl))
            xi1 = int(math.floor(xr))
            if xi1 >= xi0:
                if alpha >= 1.0:
                    self.hline(xi0, xi1, y, r, g, b)
                else:
                    self.hline_blend(xi0, xi1, y, r, g, b, alpha)
            al = (xi0 - xl) * alpha
            if 0.0 < al < 1.0:
                self.blend_px(xi0 - 1, y, r, g, b, al)
            ar = (xr - xi1) * alpha
            if 0.0 < ar < 1.0:
                self.blend_px(xi1 + 1, y, r, g, b, ar)

    def circle(self, cx, cy, rad, color, alpha=1.0):
        self.ellipse(cx, cy, rad, rad, color, alpha)

    def polygon(self, pts, color):
        r, g, b = color
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, yp0 = pts[i]
                x1, yp1 = pts[(i + 1) % n]
                if (yp0 <= y < yp1) or (yp1 <= y < yp0):
                    t = (y - yp0) / (yp1 - yp0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.hline(int(math.ceil(xs[k])), int(math.floor(xs[k + 1])), y, r, g, b)

    def thick_line(self, x0, y0, x1, y1, color, width=3):
        dx = x1 - x0
        dy = y1 - y0
        steps = int(max(abs(dx), abs(dy))) + 1
        rad = width / 2.0
        for s in range(steps + 1):
            t = s / steps
            self.ellipse(int(x0 + dx * t), int(y0 + dy * t), rad, rad, color)

    def curve(self, p0, p1, p2, color, width=3, steps=24):
        pts = []
        for s in range(steps + 1):
            t = s / steps
            mt = 1.0 - t
            x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
            y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
            pts.append((x, y))
        for a, b in zip(pts, pts[1:]):
            self.thick_line(a[0], a[1], b[0], b[1], color, width)

    def heart(self, cx, cy, s, color):
        """Heart centred near (cx, cy), size s (half-width)."""
        r = s * 0.52
        self.circle(cx - r * 0.85, cy - r * 0.25, r, color)
        self.circle(cx + r * 0.85, cy - r * 0.25, r, color)
        self.polygon([
            (cx - r * 1.75, cy - r * 0.05),
            (cx + r * 1.75, cy - r * 0.05),
            (cx, cy + r * 1.9),
        ], color)


def draw_background(cv):
    cv.vgrad(0, 779, SKY_TOP, SKY_BOT)
    cv.vgrad(780, 1023, FLOOR_TOP, FLOOR_BOT)
    # warm morning sun glow, top-left (concentric soft discs)
    for rad, a in ((280, 0.10), (220, 0.13), (160, 0.17), (100, 0.21)):
        cv.circle(170, 140, rad, SUN, alpha=a)
    # soft clouds
    for cx, cy, rx, ry in ((760, 120, 120, 34), (850, 172, 92, 26),
                           (300, 92, 100, 28), (700, 90, 70, 22)):
        cv.ellipse(cx, cy, rx, ry, CLOUD, alpha=0.55)
        cv.ellipse(cx - 40, cy + 10, rx * 0.6, ry * 0.7, CLOUD, alpha=0.55)
    # tiny floating light motes (fixed positions -> deterministic)
    for cx, cy, rad in ((120, 420, 4), (240, 300, 3), (880, 320, 4),
                        (930, 480, 3), (90, 620, 3), (860, 600, 4),
                        (330, 180, 3), (620, 130, 3)):
        cv.circle(cx, cy, rad, (255, 250, 230), alpha=0.5)


def draw_yarn(cv):
    # loose strand first (goes under the ball, toward the basket)
    cv.curve((320, 905), (390, 940), (470, 908), YARN, width=5)
    # ball
    cv.circle(258, 872, 74, YARN)
    cv.ellipse(278, 892, 52, 44, YARN_DARK, alpha=0.28)
    # yarn wraps (curved strands across the ball)
    cv.curve((196, 838), (258, 812), (320, 842), YARN_DARK, width=4)
    cv.curve((192, 872), (258, 852), (324, 876), YARN_DARK, width=4)
    cv.curve((200, 906), (260, 884), (318, 908), YARN_DARK, width=4)
    cv.curve((228, 812), (250, 872), (232, 930), YARN_DARK, width=4)
    cv.curve((292, 812), (272, 872), (290, 930), YARN_DARK, width=4)
    # highlight
    cv.ellipse(232, 844, 18, 12, (255, 255, 255), alpha=0.45)


def draw_basket(cv):
    # soft shadow under the basket
    cv.ellipse(512, 902, 330, 34, (120, 80, 40), alpha=0.18)
    # body (trapezoid, slightly narrower at the bottom)
    cv.polygon([(216, 648), (808, 648), (760, 868),
                (700, 892), (324, 892), (264, 868)], BASKET_LIGHT)
    # weave: horizontal bands
    for y in range(690, 870, 42):
        xl = 216 + (y - 648) * (48.0 / 220.0)
        xr = 808 - (y - 648) * (48.0 / 220.0)
        cv.thick_line(xl, y, xr, y, BASKET_DARK, width=5)
        cv.thick_line(xl, y + 7, xr, y + 7, (210, 154, 95), width=2)
    # weave: vertical strands
    for x in range(280, 745, 44):
        if x < 324:
            yb = 868 + (x - 264) * 0.4
        elif x > 700:
            yb = 868 + (760 - x) * 0.4
        else:
            yb = 892
        cv.thick_line(x, 652, x, yb, BASKET_WEAVE, width=6)
    # rim: outer ring, then dark opening
    cv.ellipse(512, 648, 300, 88, BASKET_RIM)
    cv.ellipse(512, 648, 272, 70, BASKET_OPEN)
    # sheen on the front rim
    cv.ellipse(400, 702, 90, 12, (192, 138, 82), alpha=0.5)


def draw_kitten(cv):
    # ---- ears (behind the head) ----
    cv.polygon([(392, 400), (348, 268), (470, 330)], FUR)
    cv.polygon([(632, 400), (676, 268), (554, 330)], FUR)
    cv.polygon([(398, 378), (368, 300), (448, 340)], PINK_EAR)
    cv.polygon([(626, 378), (656, 300), (576, 340)], PINK_EAR)
    # ---- head ----
    cv.ellipse(512, 470, 172, 152, FUR)
    # forehead stripes
    cv.thick_line(470, 338, 465, 386, FUR_DARK, width=10)
    cv.thick_line(512, 330, 512, 382, FUR_DARK, width=10)
    cv.thick_line(554, 338, 559, 386, FUR_DARK, width=10)
    # cheek stripes
    cv.thick_line(352, 470, 382, 478, FUR_DARK, width=7)
    cv.thick_line(672, 470, 642, 478, FUR_DARK, width=7)
    cv.thick_line(356, 500, 384, 506, FUR_DARK, width=7)
    cv.thick_line(668, 500, 640, 506, FUR_DARK, width=7)
    # cream muzzle
    cv.ellipse(512, 545, 78, 52, CREAM)
    # ---- eyes: big, shiny ----
    for cx in (448, 576):
        cv.circle(cx, 462, 39, EYE_LINE)
        cv.circle(cx, 462, 35, EYE_IRIS)
        cv.ellipse(cx, 464, 12, 22, PUPIL)
        cv.circle(cx - 12, 448, 10, (255, 255, 255))
        cv.circle(cx + 9, 474, 4, (255, 255, 255))
    # ---- nose, mouth, blush ----
    cv.polygon([(498, 540), (526, 540), (512, 558)], NOSE)
    cv.circle(506, 546, 3, (255, 255, 255))
    cv.curve((512, 558), (500, 572), (486, 566), EYE_LINE, width=3)
    cv.curve((512, 558), (524, 572), (538, 566), EYE_LINE, width=3)
    cv.ellipse(405, 530, 30, 18, BLUSH, alpha=0.55)
    cv.ellipse(619, 530, 30, 18, BLUSH, alpha=0.55)
    # ---- whiskers ----
    for x0, y0, x1, y1 in ((400, 545, 298, 528), (400, 560, 302, 566),
                          (405, 575, 312, 602)):
        cv.thick_line(x0, y0, x1, y1, WHISKER, width=3)
    for x0, y0, x1, y1 in ((624, 545, 726, 528), (624, 560, 722, 566),
                          (619, 575, 712, 602)):
        cv.thick_line(x0, y0, x1, y1, WHISKER, width=3)
    # ---- waving paw (raised, right side) ----
    cv.thick_line(672, 622, 700, 576, FUR, width=34)
    cv.ellipse(712, 540, 44, 54, FUR)
    cv.ellipse(712, 540, 30, 40, CREAM, alpha=0.9)
    for dx in (-18, 0, 18):
        cv.thick_line(712 + dx, 496, 712 + dx, 516, FUR_DARK, width=4)
    # ---- front paws resting on the rim ----
    for cx in (415, 610):
        cv.ellipse(cx, 662, 52, 34, FUR)
        cv.ellipse(cx, 668, 36, 20, CREAM, alpha=0.9)
        for dx in (-16, 0, 16):
            cv.thick_line(cx + dx, 640, cx + dx, 656, FUR_DARK, width=4)


def draw_butterfly(cv):
    # wings
    cv.ellipse(684, 320, 24, 30, BUTTERFLY)
    cv.ellipse(716, 320, 24, 30, BUTTERFLY)
    cv.ellipse(688, 348, 16, 18, BUTTERFLY_LT)
    cv.ellipse(712, 348, 16, 18, BUTTERFLY_LT)
    # wing dots
    cv.circle(682, 314, 5, (255, 255, 255), alpha=0.8)
    cv.circle(718, 314, 5, (255, 255, 255), alpha=0.8)
    # body + antennae
    cv.ellipse(700, 335, 6, 16, (90, 58, 30))
    cv.thick_line(698, 320, 688, 300, (90, 58, 30), width=2)
    cv.thick_line(702, 320, 712, 300, (90, 58, 30), width=2)


def draw_bubble(cv):
    # tail first, then the bubble body over its base
    cv.polygon([(770, 235), (735, 302), (802, 246)], (232, 217, 190))
    cv.ellipse(815, 175, 110, 83, (232, 217, 190))
    cv.ellipse(815, 175, 102, 75, (255, 255, 255))
    cv.heart(815, 178, 52, HEART)
    cv.circle(795, 158, 7, (255, 255, 255), alpha=0.7)
    # two tiny floating hearts drifting from the bubble
    cv.heart(688, 128, 16, HEART)
    cv.heart(730, 96, 11, (242, 140, 160))


def draw_scene(cv):
    draw_background(cv)
    draw_yarn(cv)
    draw_basket(cv)
    draw_kitten(cv)
    draw_butterfly(cv)
    draw_bubble(cv)


def write_png(path, px, w, h):
    """Encode raw RGB rows as a PNG (filter 0 per row, zlib level 6)."""
    raw = bytearray()
    row_len = w * 3
    for y in range(h):
        raw.append(0)
        raw += px[y * row_len:(y + 1) * row_len]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)


def main():
    cv = Canvas(W, H)
    draw_scene(cv)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    write_png(path, cv.px, W, H)


if __name__ == "__main__":
    main()

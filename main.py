#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — entry program.

Draws one endearing kitten picture entirely in code (Pillow) and writes it
to <output>/entry.png (1024x1024 PNG, well under the 1 MiB gate).

Scene: a tiny ginger kitten peeking out of a woven basket, front paws on
the rim, one paw waving hello, a little butterfly hovering by its ear and
a ball of yarn at the basket's foot. Warm morning light, soft colours.

Fully deterministic: a fixed seed drives every speckle, so repeated runs
produce a byte-identical image. No network, no external files, no input
images — everything on the canvas is drawn by this file.

Output directory: $MAKEFUN_OUTPUT_DIR when set, otherwise /output.
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
SEED = 20261202

# Palette — warm, soft, sunlit.
CREAM_TOP = (255, 247, 234)
PEACH_BOTTOM = (255, 223, 184)
SUN_GLOW = (255, 214, 130)
RUG = (247, 217, 196)
RUG_RING = (232, 184, 158)
WICKER = (192, 138, 78)
WICKER_DARK = (160, 106, 52)
WICKER_LIGHT = (214, 164, 104)
BLANKET = (255, 244, 224)
FUR = (255, 192, 107)
FUR_LIGHT = (255, 216, 158)
FUR_DARK = (238, 164, 82)
FUR_SHADOW = (226, 146, 66)
PINK_INNER = (255, 170, 178)
PINK_NOSE = (244, 130, 140)
BLUSH = (255, 150, 150)
EYE_IRIS = (176, 112, 44)
EYE_IRIS_LIGHT = (222, 158, 74)
BROWN = (96, 62, 38)
DARK = (58, 38, 26)
WHISKER = (214, 178, 140)
BUTTERFLY_A = (196, 160, 232)
BUTTERFLY_B = (255, 178, 205)
YARN = (232, 120, 130)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rounded_polygon(draw, points, radius, fill):
    """Draw a polygon with softly rounded corners (approx: circles at joints)."""
    draw.polygon(points, fill=fill)
    for x, y in points:
        draw.ellipse([x - radius, y - radius, x + radius, y + radius], fill=fill)


def star(draw, cx, cy, r, fill, alpha=255):
    """A tiny four-point sparkle star."""
    pts = [
        (cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
        (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
        (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
        (cx - r, cy), (cx - r * 0.28, cy - r * 0.28),
    ]
    draw.polygon(pts, fill=fill + (alpha,))


def arc_line(draw, cx, cy, rx, ry, start, end, fill, width=4, steps=40):
    """An elliptical arc drawn as a polyline (Pillow arcs are outline-only)."""
    pts = []
    for i in range(steps + 1):
        a = math.radians(start + (end - start) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    draw.line(pts, fill=fill, width=width, joint="curve")


def draw_background(img, rng):
    d = ImageDraw.Draw(img, "RGBA")
    # Vertical gradient, cream to peach.
    for y in range(H):
        d.line([(0, y), (W, y)], fill=lerp(CREAM_TOP, PEACH_BOTTOM, y / H))
    # Warm sun glow, upper right.
    for r in range(420, 0, -12):
        a = int(26 * (1 - r / 420))
        d.ellipse([770 - r, 150 - r, 770 + r, 150 + r], fill=SUN_GLOW + (a,))
    # Soft pastel bokeh dots, deterministic positions.
    bokeh = [(255, 190, 150), (255, 220, 170), (200, 220, 255), (255, 200, 220)]
    for _ in range(14):
        x = rng.randint(40, 984)
        y = rng.randint(40, 700)
        r = rng.randint(10, 42)
        c = bokeh[rng.randrange(len(bokeh))]
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (26,))
    # Gentle floor shadow under the basket.
    d.ellipse([230, 900, 794, 990], fill=(190, 130, 90, 60))


def draw_rug(d):
    d.ellipse([110, 838, 914, 1010], fill=RUG)
    d.ellipse([150, 862, 874, 986], outline=RUG_RING, width=6)
    d.ellipse([190, 886, 834, 962], outline=RUG_RING, width=3)


def draw_yarn_ball(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=YARN)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(198, 88, 98), width=3)
    for k in range(5):
        arc_line(d, cx, cy - 8 + k * 8, r - 4, r * 0.55, 200, 340,
                 fill=(198, 88, 98), width=3)
    # Loose thread curling away from the ball.
    arc_line(d, cx + r - 6, cy + r - 10, 46, 26, 300, 90,
             fill=(198, 88, 98), width=3)


def draw_tail(d):
    # Tail curling up on the right side of the basket, fully visible:
    # a thick quadratic-bezier band with stripes and a fluffy tip.
    p0 = (828, 905)
    p1 = (965, 895)
    p2 = (925, 735)

    def bez(t):
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        return (x, y)

    pts = [bez(i / 24) for i in range(25)]
    d.line(pts, fill=FUR_DARK, width=54, joint="curve")
    d.line(pts, fill=FUR, width=42, joint="curve")
    for t in (0.35, 0.55, 0.75):
        x, y = bez(t)
        d.line([(x - 16, y - 14), (x + 16, y + 14)], fill=FUR_DARK, width=6)
    d.ellipse([p2[0] - 24, p2[1] - 24, p2[0] + 24, p2[1] + 24],
              fill=FUR_LIGHT)


def draw_basket(d):
    # Body: wide trapezoid with a softly rounded bottom.
    body = [(212, 700), (812, 700), (772, 950), (252, 950)]
    rounded_polygon(d, body, 26, WICKER)
    # Horizontal weave bands.
    for y in (752, 806, 860, 912):
        d.line([(222, y), (802, y)], fill=WICKER_DARK, width=5)
    # Vertical weave strands, slightly wavy.
    for x in range(260, 780, 52):
        pts = [(x, 706), (x - 8, 800), (x + 6, 880), (x - 4, 944)]
        d.line(pts, fill=WICKER_LIGHT, width=7, joint="curve")
    # Rim: thick rounded band across the top.
    d.rounded_rectangle([196, 672, 828, 726], radius=26, fill=WICKER_DARK)
    d.rounded_rectangle([208, 680, 816, 716], radius=20, fill=WICKER_LIGHT)
    d.line([(208, 698), (816, 698)], fill=WICKER_DARK, width=3)


def draw_blanket(d):
    # Cream blanket draped over the basket's left rim, kitten tucked in it.
    pts = [(230, 700), (300, 640), (420, 668), (470, 700), (470, 730),
           (330, 730), (240, 726)]
    d.polygon(pts, fill=BLANKET)
    d.line([(300, 640), (420, 668)], fill=(232, 205, 178), width=4)


def draw_ear(d, tip, base_left, base_right):
    # Outer ear: a tall triangle whose base hides behind the head circle,
    # so the ear clearly rises above the head.
    d.polygon([tip, base_left, base_right], fill=FUR)
    d.ellipse([tip[0] - 30, tip[1] - 10, tip[0] + 30, tip[1] + 50],
              fill=FUR)
    # Inner ear, pink, inset toward the triangle's centre.
    cx = (tip[0] + base_left[0] + base_right[0]) / 3
    cy = (tip[1] + base_left[1] + base_right[1]) / 3

    def inset(p, f=0.45):
        return (p[0] + (cx - p[0]) * f, p[1] + (cy - p[1]) * f)

    d.polygon([inset(tip, 0.30), inset(base_left), inset(base_right)],
              fill=PINK_INNER)


def draw_eye(d, cx, cy, rx=52, ry=62):
    # Big glossy eye: white, amber iris, black pupil, two sparkles.
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(255, 255, 255))
    d.ellipse([cx - 38, cy - 44, cx + 38, cy + 44], fill=EYE_IRIS)
    d.ellipse([cx - 30, cy - 36, cx + 30, cy + 36], fill=EYE_IRIS_LIGHT)
    d.ellipse([cx - 19, cy - 26, cx + 19, cy + 26], fill=(46, 28, 16))
    # Sparkles: one big, one small, upper-left of the pupil.
    d.ellipse([cx - 26, cy - 40, cx - 2, cy - 16], fill=(255, 255, 255))
    d.ellipse([cx + 8, cy - 14, cx + 20, cy - 2], fill=(255, 255, 255))
    # Upper lid line gives the eye its gentle, sleepy-cute curve.
    arc_line(d, cx, cy - 6, rx + 4, ry + 4, 200, 340, fill=FUR_DARK, width=5)


def draw_kitten(d, rng):
    cx, cy, r = 512, 470, 205
    # Ears first (behind the head circle).
    draw_ear(d, (318, 178), (278, 400), (448, 348))
    draw_ear(d, (706, 178), (576, 348), (746, 400))
    # Head: big round face with fluffy cheek tufts.
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=FUR)
    for (tx, ty) in [(318, 520), (306, 580), (706, 520), (718, 580)]:
        d.ellipse([tx - 26, ty - 30, tx + 26, ty + 30], fill=FUR)
    # Forehead stripes — soft, short, slightly curved.
    for dx, tilt in ((-58, -18), (0, 0), (58, 18)):
        arc_line(d, cx + dx, 330, 26, 42, 250 + tilt, 290 + tilt,
                 fill=FUR_DARK, width=9)
    # Lighter muzzle patch.
    d.ellipse([cx - 118, cy + 58, cx + 118, cy + 168], fill=FUR_LIGHT)
    # Blush.
    d.ellipse([cx - 168, cy + 66, cx - 96, cy + 112], fill=BLUSH + (110,))
    d.ellipse([cx + 96, cy + 66, cx + 168, cy + 112], fill=BLUSH + (110,))
    # Eyes — huge, bright, looking slightly up at the viewer.
    draw_eye(d, cx - 88, cy - 8)
    draw_eye(d, cx + 88, cy - 8)
    # Raised happy eyebrow arcs.
    arc_line(d, cx - 88, cy - 92, 52, 30, 200, 340, fill=FUR_DARK, width=5)
    arc_line(d, cx + 88, cy - 92, 52, 30, 200, 340, fill=FUR_DARK, width=5)
    # Nose: little pink triangle, rounded.
    d.polygon([(cx - 26, cy + 62), (cx + 26, cy + 62), (cx, cy + 92)],
              fill=PINK_NOSE)
    d.ellipse([cx - 26, cy + 56, cx + 26, cy + 80], fill=PINK_NOSE)
    # Mouth: tiny "w" under the nose.
    arc_line(d, cx - 15, cy + 96, 16, 14, 0, 180, fill=BROWN, width=4)
    arc_line(d, cx + 15, cy + 96, 16, 14, 0, 180, fill=BROWN, width=4)
    d.line([(cx, cy + 92), (cx, cy + 100)], fill=BROWN, width=4)
    # Whiskers: three fine curves per cheek.
    for side in (-1, 1):
        for k, (dy, bend) in enumerate(((6, 12), (26, 4), (46, -6))):
            x0 = cx + side * 108
            y0 = cy + 66 + dy
            pts = [(x0, y0),
                   (x0 + side * 55, y0 - bend),
                   (x0 + side * 112, y0 - bend * 2 + 6)]
            d.line(pts, fill=WHISKER, width=3, joint="curve")
    # Fur speckles along the head's edge — deterministic, subtle.
    for _ in range(240):
        a = rng.uniform(0, 2 * math.pi)
        rr = r - rng.uniform(2, 16)
        x = cx + rr * math.cos(a)
        y = cy + rr * math.sin(a)
        c = FUR_DARK if rng.random() < 0.5 else FUR_LIGHT
        d.line([(x, y), (x + rng.uniform(-7, 7), y + rng.uniform(-7, 7))],
               fill=c, width=2)


def draw_paws(d):
    # Two front paws resting on the basket rim, one raised in a wave.
    for (px, py) in ((392, 712), (620, 712)):
        d.ellipse([px - 52, py - 30, px + 52, py + 34], fill=FUR_LIGHT)
        d.ellipse([px - 52, py - 30, px + 52, py + 34],
                  outline=FUR_DARK, width=3)
        for dx in (-18, 0, 18):
            d.line([(px + dx, py + 8), (px + dx, py + 28)], fill=FUR_DARK,
                   width=3)
    # Raised waving paw, upper right of the rim, with a tiny pink pad.
    d.ellipse([672, 566, 768, 650], fill=FUR_LIGHT)
    d.ellipse([672, 566, 768, 650], outline=FUR_DARK, width=3)
    d.ellipse([700, 596, 740, 634], fill=PINK_INNER)
    for dx in (-16, 0, 16):
        d.line([(720 + dx, 572), (720 + dx, 592)], fill=FUR_DARK, width=3)


def draw_butterfly(d):
    cx, cy = 792, 296
    # Wings: two soft lavender-pink ellipses, slightly tilted.
    d.ellipse([cx - 52, cy - 34, cx - 4, cy + 10], fill=BUTTERFLY_A)
    d.ellipse([cx + 4, cy - 34, cx + 52, cy + 10], fill=BUTTERFLY_A)
    d.ellipse([cx - 40, cy + 6, cx - 4, cy + 34], fill=BUTTERFLY_B)
    d.ellipse([cx + 4, cy + 6, cx + 40, cy + 34], fill=BUTTERFLY_B)
    d.ellipse([cx - 5, cy - 26, cx + 5, cy + 30], fill=(90, 70, 110))
    arc_line(d, cx - 4, cy - 34, 12, 16, 200, 330, fill=(90, 70, 110),
             width=3)
    arc_line(d, cx + 4, cy - 34, 12, 16, 210, 340, fill=(90, 70, 110),
             width=3)
    # Dotted flight trail behind it.
    for (x, y, rr) in ((742, 262, 5), (716, 240, 4), (694, 214, 3)):
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 255, 255))


def draw_speech_bubble(d, font):
    # Small "meow!" bubble, top-left, tail pointing at the kitten.
    x0, y0, x1, y1 = 84, 100, 300, 196
    d.rounded_rectangle([x0, y0, x1, y1], radius=34, fill=(255, 255, 255))
    d.rounded_rectangle([x0, y0, x1, y1], radius=34,
                        outline=(232, 200, 170), width=4)
    d.polygon([(218, y1 - 6), (262, y1 - 6), (238, y1 + 34)],
              fill=(255, 255, 255))
    d.line([(222, y1 - 4), (238, y1 + 30)], fill=(232, 200, 170), width=4)
    text = "meow!"
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((x0 + x1 - tw) / 2 - bbox[0], (y0 + y1 - th) / 2 - bbox[1]),
           text, font=font, fill=BROWN)


def draw_sparkles(d):
    for (x, y, r) in ((180, 330, 14), (880, 470, 12), (860, 620, 10),
                      (150, 620, 10), (700, 130, 11)):
        star(d, x, y, r, (255, 240, 180), alpha=200)


def load_font(size):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def main():
    rng = random.Random(SEED)
    img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    draw_background(img, rng)

    d = ImageDraw.Draw(img, "RGBA")
    draw_rug(d)
    draw_yarn_ball(d, 268, 916, 46)
    draw_tail(d)
    draw_basket(d)
    draw_blanket(d)
    draw_kitten(d, rng)
    draw_paws(d)
    draw_butterfly(d)
    draw_sparkles(d)
    draw_speech_bubble(d, load_font(52))
    # Soft finished frame.
    d.rounded_rectangle([14, 14, W - 14, H - 14], radius=36,
                        outline=(255, 255, 255, 180), width=10)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = os.path.join(os.getcwd(), "output")
        os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    img.convert("RGB").save(out_path, format="PNG", optimize=True)
    size = os.path.getsize(out_path)
    print(f"Wrote {out_path} ({W}x{H}, {size} bytes)")
    if size > 1_048_576:
        print("WARNING: over the 1 MiB gate", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

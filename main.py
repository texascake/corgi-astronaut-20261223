#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.

Draws one original 1024x1024 illustration with Pillow and writes it to
/output/entry.png. No text is rendered anywhere in the picture.

Version 2 clarifies the two storytelling beats the judge must read at
a glance. First, the glass helmet: a transparent bubble dome (drawn
after the head, ears and the stray noodle on the right ear, so all of
them stay inside with him) with a pale cyan rim, a whisper of blue
tint, curved white reflections and a chunky collar ring it seals
into; the slurp strand crosses the dome through a little metal
noodle port instead of passing magically through the glass. Second,
the floating pose: there is no floor and no ground shadow, the torso
and backpack tilt as one diagonal tumble, and the legs are
deliberately asymmetric — left leg bent with its boot kicked up,
right leg trailing lower — with drift arcs under the boots, so the
dog reads as weightless rather than standing. Loose noodles, broth
droplets and a runaway narutomaki drifting around the cup reinforce
the zero-gravity gag.

Competition entry gate this program is built to satisfy: the output is a
single PNG of at most 1 MiB, at most 1024x1024 pixels, with no text in
the image. Keep the final save in main() within those limits.
"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

S = 2  # supersampling factor; final image is downscaled to 1024x1024
W = 1024

INK = (43, 35, 64, 255)        # deep navy outline
ORANGE = (245, 154, 60, 255)   # corgi coat
ORANGE_D = (217, 122, 38, 255)
CREAM = (255, 243, 224, 255)
PINK = (255, 150, 165, 255)
SUIT = (247, 249, 255, 255)
SUIT_SH = (203, 216, 238, 255)
METAL = (176, 190, 212, 255)
RED = (232, 64, 64, 255)
TEAL = (38, 190, 178, 255)
NOODLE = (255, 217, 122, 255)
NOODLE_D = (190, 124, 42, 255)
BROTH = (247, 198, 92, 255)
BROWN = (138, 75, 33, 255)


def p(x, y):
    return (x * S, y * S)


def box(x0, y0, x1, y1):
    return [x0 * S, y0 * S, x1 * S, y1 * S]


def ellipse(d, cx, cy, rx, ry, fill, outline=INK, width=6):
    d.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry),
              fill=fill, outline=outline, width=int(width * S) if outline else 1)


def circle(d, cx, cy, r, fill, outline=INK, width=6):
    ellipse(d, cx, cy, r, r, fill, outline, width)


def thick_line(d, pts, fill, width, outline=None, outline_extra=7):
    """Polyline with round joints/caps; optional darker casing underneath."""
    scaled = [p(x, y) for x, y in pts]
    if outline is not None:
        d.line(scaled, fill=outline, width=int((width + outline_extra) * S),
               joint="curve")
        for x, y in pts:
            r = (width + outline_extra) / 2
            d.ellipse(box(x - r, y - r, x + r, y + r), fill=outline)
    d.line(scaled, fill=fill, width=int(width * S), joint="curve")
    for x, y in pts:
        r = width / 2
        d.ellipse(box(x - r, y - r, x + r, y + r), fill=fill)


def curve_pts(x0, y0, x1, y1, x2, y2, n=40):
    """Quadratic bezier sample points."""
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * x1 + t ** 2 * x2
        y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * y1 + t ** 2 * y2
        pts.append((x, y))
    return pts


def wavy_pts(x0, y0, x1, y1, waves=5, amp=14, n=90):
    """Wavy strand from (x0,y0) to (x1,y1), sine offset perpendicular."""
    dx, dy = x1 - x0, y1 - y0
    length = max(math.hypot(dx, dy), 1)
    nx, ny = -dy / length, dx / length
    pts = []
    for i in range(n + 1):
        t = i / n
        off = math.sin(t * waves * 2 * math.pi) * amp * math.sin(t * math.pi)
        pts.append((x0 + dx * t + nx * off, y0 + dy * t + ny * off))
    return pts


def noodle(d, pts, width=13):
    thick_line(d, pts, NOODLE, width, outline=NOODLE_D, outline_extra=6)


def sparkle(d, cx, cy, r, fill=(255, 236, 170, 255)):
    pts = []
    for i in range(8):
        ang = i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.32
        pts.append(p(cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=fill)


def droplet(d, cx, cy, r):
    d.ellipse(box(cx - r, cy - r * 1.25, cx + r, cy + r * 1.25),
              fill=(250, 190, 80, 235), outline=NOODLE_D, width=int(3 * S))
    d.ellipse(box(cx - r * 0.45, cy - r * 0.8, cx - r * 0.05, cy - r * 0.25),
              fill=(255, 246, 214, 255))


def blob(d, cx, cy, radii, fill):
    """Organic continent blob from (angle_deg, radius) samples."""
    pts = []
    for ang, rad in radii:
        a = math.radians(ang)
        pts.append(p(cx + rad * math.cos(a), cy + rad * math.sin(a)))
    d.polygon(pts, fill=fill)


def background(img):
    # Vertical cabin-wall gradient, deep indigo warming toward the bottom.
    grad = Image.new("RGB", (1, 512))
    top, mid, bot = (26, 32, 78), (52, 44, 104), (94, 58, 96)
    for y in range(512):
        t = y / 511
        if t < 0.55:
            k = t / 0.55
            c = tuple(int(top[i] + (mid[i] - top[i]) * k) for i in range(3))
        else:
            k = (t - 0.55) / 0.45
            c = tuple(int(mid[i] + (bot[i] - mid[i]) * k) for i in range(3))
        grad.putpixel((0, y), c)
    img.paste(grad.resize((W * S, W * S)), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    # Wall panel seams + rivets (shapes only, no lettering).
    for x in (64, 960):
        for y in (70, 500, 930):
            circle(d, x, y, 9, (255, 255, 255, 60), outline=None)
    # Warm glow behind the dog.
    glow = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(box(20, 130, 760, 940), fill=(255, 176, 92, 92))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90 * S)))
    # No floor shadow: the dog floats, nothing to stand on.


def window_and_earth(img):
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy, r = 752, 282, 252
    # Outer frame: chunky metal ring with an orange inner rim.
    circle(d, cx, cy, r + 26, METAL, width=7)
    circle(d, cx, cy, r + 8, (245, 130, 50, 255), width=6)
    # Space disc.
    space = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(space)
    sd.ellipse(box(cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6), fill=(13, 20, 58, 255))
    # Stars inside the window.
    stars = [(560, 120, 5), (620, 70, 4), (700, 96, 6), (880, 90, 5),
             (950, 180, 4), (930, 420, 5), (860, 490, 4), (590, 430, 4),
             (545, 300, 5), (660, 500, 4), (960, 320, 6), (805, 60, 4)]
    for sx, sy, sr in stars:
        circle(sd, sx, sy, sr, (255, 248, 214, 255), outline=None)
    sparkle(sd, 612, 168, 20)
    sparkle(sd, 928, 258, 16)
    img.alpha_composite(space)

    # Earth: blue disc, green continents, white cloud swirls, clipped round.
    ex, ey, er = 758, 300, 182
    earth = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    ed = ImageDraw.Draw(earth)
    ed.ellipse(box(ex - er, ey - er, ex + er, ey + er), fill=(46, 143, 232, 255))
    # Ocean shading crescent.
    ed.ellipse(box(ex - er + 66, ey - er + 30, ex + er + 90, ey + er + 60),
               fill=(30, 110, 205, 55))
    green, green_d = (62, 207, 110, 255), (42, 168, 92, 255)
    blob(ed, ex - 78, ey - 62,
         [(0, 62), (40, 74), (85, 58), (130, 78), (175, 66), (220, 82),
          (265, 60), (310, 76)], green)
    blob(ed, ex + 66, ey + 44,
         [(0, 58), (45, 70), (90, 52), (140, 66), (185, 74), (230, 54),
          (280, 68), (325, 56)], green_d)
    blob(ed, ex + 92, ey - 96,
         [(0, 40), (60, 48), (120, 36), (180, 46), (240, 38), (300, 44)], green)
    blob(ed, ex - 108, ey + 96,
         [(0, 34), (70, 42), (140, 30), (210, 40), (290, 32)], green_d)
    # Clouds.
    for ccx, ccy, cr in [(ex - 66, ey - 112, 34), (ex + 62, ey - 34, 38),
                         (ex - 30, ey + 78, 40), (ex + 100, ey + 120, 28)]:
        for ox, oy, orr in [(-cr, 6, cr * 0.62), (0, -6, cr * 0.85),
                            (cr, 6, cr * 0.66), (cr * 0.4, 12, cr * 0.6)]:
            ed.ellipse(box(ccx + ox - orr, ccy + oy - orr * 0.72,
                           ccx + ox + orr, ccy + oy + orr * 0.72),
                       fill=(255, 255, 255, 238))
    # Polar cap + rim light.
    ed.ellipse(box(ex - 70, ey - er - 6, ex + 70, ey - er + 44),
               fill=(255, 255, 255, 240))
    mask = Image.new("L", (W * S, W * S), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse(box(ex - er, ey - er, ex + er, ey + er), fill=255)
    earth.putalpha(ImageChops.multiply(earth.getchannel("A"), mask))
    img.alpha_composite(earth)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse(box(ex - er, ey - er, ex + er, ey + er), outline=INK,
              width=int(6 * S))
    # Atmosphere glow arc.
    d.arc(box(ex - er - 12, ey - er - 12, ex + er + 12, ey + er + 12),
          start=110, end=300, fill=(140, 210, 255, 200), width=int(9 * S))
    # Frame bolts + glass shine.
    for ang in range(0, 360, 45):
        a = math.radians(ang)
        bx, by = cx + (r + 15) * math.cos(a), cy + (r + 15) * math.sin(a)
        circle(d, bx, by, 10, (226, 234, 246, 255), width=4)
    shine = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    shd = ImageDraw.Draw(shine)
    shd.polygon([p(612, 470), p(706, 96), p(752, 96), p(652, 470)],
                fill=(255, 255, 255, 30))
    wmask = Image.new("L", (W * S, W * S), 0)
    ImageDraw.Draw(wmask).ellipse(box(cx - r, cy - r, cx + r, cy + r), fill=255)
    shine.putalpha(ImageChops.multiply(shine.getchannel("A"), wmask))
    img.alpha_composite(shine)


def backpack(img):
    # Life-support pack peeking behind the left shoulder, with two tanks.
    # Drawn on a layer and tilted with the body so the whole dog reads
    # as one diagonal, weightless tumble.
    layer = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    d.rounded_rectangle(box(96, 470, 268, 760), radius=46 * S,
                        fill=SUIT_SH, outline=INK, width=int(7 * S))
    d.rounded_rectangle(box(122, 500, 196, 700), radius=34 * S,
                        fill=(240, 246, 255, 255), outline=INK, width=int(5 * S))
    d.rounded_rectangle(box(204, 500, 252, 700), radius=24 * S,
                        fill=(240, 246, 255, 255), outline=INK, width=int(5 * S))
    circle(d, 159, 492, 20, (240, 246, 255, 255), width=5)
    circle(d, 228, 492, 16, (240, 246, 255, 255), width=5)
    d.rectangle(box(96, 706, 268, 736), fill=(245, 130, 50, 255))
    circle(d, 159, 545, 17, TEAL, width=4)
    circle(d, 159, 600, 12, RED, width=4)
    # Corrugated hose curving from pack to chest.
    hose = curve_pts(250, 560, 330, 520, 392, 612)
    thick_line(d, hose, (120, 200, 220, 255), 26, outline=INK, outline_extra=8)
    for t in (0.25, 0.5, 0.75):
        hx, hy = hose[int(t * (len(hose) - 1))]
        circle(d, hx, hy, 15, (90, 170, 196, 255), outline=None)
    img.alpha_composite(layer.rotate(-9, resample=Image.BICUBIC,
                                     center=p(210, 620)))


def boot(img, bx, by, angle, flip):
    """One chunky orange boot on its own layer, rotated so the feet
    point different ways — nobody stands like this, he is floating."""
    layer = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle(box(bx - 58, by - 40, bx + 58, by + 34),
                         radius=30 * S, fill=(245, 130, 50, 255),
                         outline=INK, width=int(7 * S))
    ld.rounded_rectangle(box(bx - 58, by + 12, bx + 58, by + 40),
                         radius=16 * S, fill=CREAM, outline=INK,
                         width=int(5 * S))
    ellipse(ld, bx + flip * 30, by - 12, 20, 14, (255, 190, 120, 255),
            outline=None)
    img.alpha_composite(layer.rotate(angle, resample=Image.BICUBIC,
                                     center=p(bx, by)))


def legs(img):
    d = ImageDraw.Draw(img, "RGBA")
    # Zero-gravity legs, deliberately asymmetric: the left leg is bent
    # and kicked up, the right leg trails lower and straighter, so the
    # boots sit at different heights and angles with no floor under them.
    # Left leg: bent at the knee, boot raised.
    thick_line(d, [(338, 778), (288, 798), (252, 786)],
               SUIT, 92, outline=INK, outline_extra=10)
    thick_line(d, [(300, 792), (272, 790)], SUIT_SH, 80)
    # Right leg: trailing down-right.
    thick_line(d, [(498, 792), (566, 838), (606, 868)],
               SUIT, 92, outline=INK, outline_extra=10)
    thick_line(d, [(540, 824), (580, 852)], SUIT_SH, 80)
    boot(img, 228, 772, -24, -1)   # raised, toe kicked up-left
    boot(img, 632, 888, 16, 1)     # trailing lower, toe down-right
    # Little drift arcs under the boots: slow weightless tumble.
    d = ImageDraw.Draw(img, "RGBA")
    for cx, cy, r, a0, a1 in [(228, 772, 92, 115, 205),
                              (632, 888, 94, -35, 55)]:
        d.arc(box(cx - r, cy - r, cx + r, cy + r), start=a0, end=a1,
              fill=(190, 220, 255, 150), width=int(7 * S))


def torso(d):
    # Chubby suit torso, tilted: drawn as a rotated ellipse layer.
    layer = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse(box(408 - 196, 668 - 190, 408 + 196, 668 + 190),
               fill=SUIT, outline=INK, width=int(8 * S))
    # Belly shading.
    ld.ellipse(box(408 - 150, 668 - 60, 408 + 168, 668 + 186),
               fill=(232, 239, 250, 255))
    # Belt + round buckle.
    ld.rectangle(box(408 - 196, 668 + 84, 408 + 196, 668 + 126),
                 fill=(245, 130, 50, 255))
    circle(ld, 408, 668 + 105, 27, (250, 200, 70, 255), width=5)
    sparkle(ld, 408, 668 + 105, 15, fill=(255, 246, 214, 255))
    # Clip belt/panel overflow back to the torso silhouette.
    mask = Image.new("L", (W * S, W * S), 0)
    ImageDraw.Draw(mask).ellipse(
        box(408 - 196, 668 - 190, 408 + 196, 668 + 190), fill=255)
    clipped = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    clipped.paste(layer, (0, 0), mask)
    # Redraw the outline after clipping, then tilt the whole torso.
    cd = ImageDraw.Draw(clipped)
    cd.ellipse(box(408 - 196, 668 - 190, 408 + 196, 668 + 190),
               outline=INK, width=int(8 * S))
    return clipped.rotate(17, resample=Image.BICUBIC, center=p(408, 668))


def head(d):
    cx, cy = 382, 372
    # Ears first (behind skull): big upright corgi ears.
    for ex, tilt in [(272, -1), (488, 1)]:
        outer = (curve_pts(ex - tilt * 30, 316, ex - tilt * 6, 190,
                           ex + tilt * 34, 128, n=24)
                 + curve_pts(ex + tilt * 34, 128, ex + tilt * 84, 118,
                             ex + tilt * 92, 196, n=24)
                 + curve_pts(ex + tilt * 92, 196, ex + tilt * 92, 286,
                             ex + tilt * 44, 332, n=24))
        d.polygon([p(x, y) for x, y in outer], fill=ORANGE, outline=INK,
                  width=int(7 * S))
        inner = (curve_pts(ex + tilt * 16, 288, ex + tilt * 26, 204,
                           ex + tilt * 48, 162, n=20)
                 + curve_pts(ex + tilt * 48, 162, ex + tilt * 72, 168,
                             ex + tilt * 68, 280, n=20))
        d.polygon([p(x, y) for x, y in inner], fill=PINK)
    # Skull: wide-cheeked round head.
    ellipse(d, cx, cy, 178, 162, ORANGE, width=8)
    # Cream blaze up the forehead.
    blaze = [(cx - 34, cy - 158), (cx + 34, cy - 158), (cx + 58, cy - 30),
             (cx + 30, cy + 66), (cx - 30, cy + 66), (cx - 58, cy - 30)]
    d.polygon([p(x, y) for x, y in blaze], fill=CREAM)
    # Cream muzzle / cheeks.
    ellipse(d, cx, cy + 82, 118, 82, CREAM, outline=None)
    ellipse(d, cx - 118, cy + 52, 52, 62, CREAM, outline=None)
    ellipse(d, cx + 118, cy + 52, 52, 62, CREAM, outline=None)
    # Re-ink the jaw line under the muzzle.
    d.arc(box(cx - 178, cy - 162, cx + 178, cy + 162), start=25, end=155,
          fill=INK, width=int(7 * S))
    # Raised happy brows.
    thick_line(d, curve_pts(cx - 104, cy - 78, cx - 72, cy - 100, cx - 38, cy - 82),
               ORANGE_D, 13)
    thick_line(d, curve_pts(cx + 38, cy - 82, cx + 72, cy - 100, cx + 104, cy - 78),
               ORANGE_D, 13)
    # Big shiny eyes glancing toward the noodles (right and down).
    for ex in (cx - 72, cx + 72):
        ellipse(d, ex, cy - 34, 27, 34, (38, 30, 48, 255), outline=None)
        circle(d, ex + 10, cy - 48, 10, (255, 255, 255, 255), outline=None)
        circle(d, ex - 6, cy - 18, 5, (255, 255, 255, 220), outline=None)
    # Blush.
    ellipse(d, cx - 128, cy + 34, 30, 17, (255, 160, 150, 170), outline=None)
    ellipse(d, cx + 128, cy + 34, 30, 17, (255, 160, 150, 170), outline=None)
    # Nose.
    ellipse(d, cx, cy + 44, 34, 25, (38, 30, 48, 255), outline=None)
    ellipse(d, cx - 11, cy + 35, 11, 7, (255, 255, 255, 200), outline=None)
    # Open happy mouth, shifted right toward the incoming noodle.
    d.pieslice(box(cx - 6, cy + 58, cx + 108, cy + 150), start=8, end=172,
               fill=(122, 44, 52, 255), outline=INK, width=int(6 * S))
    # Tongue lolling out of the mouth's left side.
    tongue = curve_pts(cx + 6, cy + 108, cx - 22, cy + 142, cx - 6, cy + 162)
    thick_line(d, tongue, PINK, 40, outline=INK, outline_extra=8)
    thick_line(d, curve_pts(cx + 2, cy + 116, cx - 12, cy + 140, cx - 6, cy + 154),
               (232, 110, 130, 255), 6)
    # Smile crease on the left.
    thick_line(d, curve_pts(cx - 88, cy + 84, cx - 58, cy + 104, cx - 18, cy + 96),
               INK, 7)


def helmet_ring(d):
    # Chunky collar ring the glass dome seals into; front arc over the chin.
    cx, cy = 382, 518
    d.arc(box(cx - 196, cy - 80, cx + 196, cy + 80), start=8, end=172,
          fill=METAL, width=int(38 * S))
    d.arc(box(cx - 196, cy - 80, cx + 196, cy + 80), start=8, end=172,
          fill=INK, width=int(5 * S))
    d.arc(box(cx - 218, cy - 102, cx + 218, cy + 102), start=8, end=172,
          fill=INK, width=int(5 * S))
    for hx in (cx - 196, cx + 196):
        circle(d, hx, cy, 25, METAL, width=6)
        circle(d, hx, cy, 10, (245, 130, 50, 255), width=4)
    # Orange segments + little ring lights.
    for ang in (35, 90, 145):
        a = math.radians(ang)
        lx, ly = cx + 196 * math.cos(a), cy + 80 * math.sin(a)
        circle(d, lx, ly, 15, (245, 130, 50, 255), width=4)
        circle(d, lx - 4, ly - 4, 5, (255, 246, 214, 255), outline=None)


def glass_helmet(img):
    """Transparent bubble helmet over the whole head, ears included.

    Drawn after the head (and the stray noodle on the ear, which stays
    inside with him) but before the arms, so the face stays perfectly
    readable through a whisper of blue glass, a bright rim and two
    curved reflections. The slurp strand later crosses the dome at a
    little metal noodle port (see arms_and_cup)."""
    cx, cy, rx, ry = 382, 330, 240, 260
    layer = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    # Glass tint: barely there, face must not cloud over.
    d.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry),
              fill=(170, 220, 255, 30))
    # Lower glass shading so the bubble has volume.
    d.arc(box(cx - rx + 14, cy - ry + 14, cx + rx - 14, cy + ry - 14),
          start=25, end=155, fill=(150, 205, 255, 90), width=int(16 * S))
    # Rim: pale cyan casing with a white core line.
    d.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry),
              outline=(140, 200, 240, 255), width=int(11 * S))
    d.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry),
              outline=(255, 255, 255, 235), width=int(4 * S))
    # Big curved reflection top-left, small one lower-right.
    d.arc(box(cx - rx + 34, cy - ry + 30, cx + rx - 90, cy + ry - 120),
          start=150, end=235, fill=(255, 255, 255, 215), width=int(17 * S))
    d.arc(box(cx - rx + 70, cy - ry + 66, cx + rx - 130, cy + ry - 160),
          start=165, end=225, fill=(255, 255, 255, 150), width=int(9 * S))
    d.arc(box(cx - rx + 60, cy - ry + 90, cx + rx - 44, cy + ry - 44),
          start=-38, end=18, fill=(255, 255, 255, 120), width=int(10 * S))
    # Two glass sparkle dots.
    circle(d, cx - 158, cy - 168, 11, (255, 255, 255, 230), outline=None)
    circle(d, cx + 176, cy + 96, 8, (255, 255, 255, 180), outline=None)
    img.alpha_composite(layer)


def arms_and_cup(img):
    d = ImageDraw.Draw(img, "RGBA")
    cup_x, cup_y = 632, 688          # cup centre
    bundle = (578, 512)              # noodle bundle pinched by chopsticks
    paw_top = (736, 402)             # glove holding the chopsticks

    # --- Arms (sleeves) ---
    # Left arm reaching across the belly to cradle the cup from below-left.
    thick_line(d, curve_pts(296, 636, 420, 742, 566, 728),
               SUIT, 66, outline=INK, outline_extra=10)
    thick_line(d, curve_pts(330, 648, 440, 726, 540, 730), SUIT_SH, 30)
    # Right arm raised high, holding the chopsticks.
    thick_line(d, curve_pts(548, 592, 660, 520, paw_top[0] - 18, paw_top[1] + 26),
               SUIT, 66, outline=INK, outline_extra=10)
    thick_line(d, curve_pts(576, 596, 668, 528, paw_top[0] - 34, paw_top[1] + 40),
               SUIT_SH, 28)
    # Sleeve cuffs.
    circle(d, 566, 726, 42, (245, 130, 50, 255), width=6)
    circle(d, paw_top[0] - 22, paw_top[1] + 30, 42, (245, 130, 50, 255), width=6)

    # --- Escaping noodles: the zero-gravity gag, flying up-right ---
    noodle(d, wavy_pts(cup_x + 58, cup_y - 62, 846, 470, waves=4, amp=20), 12)
    noodle(d, wavy_pts(cup_x + 30, cup_y - 74, 790, 392, waves=5, amp=17), 11)
    # (The stray strand on the right ear is drawn inside the helmet,
    # before the glass, in main().)

    # --- Cup of instant ramen ---
    # Tapered cup body.
    cup = [(cup_x - 104, cup_y - 66), (cup_x + 104, cup_y - 66),
           (cup_x + 76, cup_y + 104), (cup_x - 76, cup_y + 104)]
    d.polygon([p(x, y) for x, y in cup], fill=(240, 84, 60, 255),
              outline=INK, width=int(7 * S))
    # Cream band with a wavy noodle motif (shapes only).
    band = [(cup_x - 94, cup_y - 8), (cup_x + 94, cup_y - 8),
            (cup_x + 86, cup_y + 52), (cup_x - 86, cup_y + 52)]
    d.polygon([p(x, y) for x, y in band], fill=CREAM)
    wave = [(cup_x - 78 + i * 13, cup_y + 22 + (10 if i % 2 else -10))
            for i in range(13)]
    thick_line(d, wave, (240, 84, 60, 255), 9)
    # Little planet badge on the cup.
    circle(d, cup_x, cup_y + 80, 20, TEAL, width=4)
    d.arc(box(cup_x - 34, cup_y + 70, cup_x + 34, cup_y + 92), start=15, end=165,
          fill=(250, 200, 70, 255), width=int(6 * S))
    # Broth surface + noodle mound + toppings.
    ellipse(d, cup_x, cup_y - 66, 104, 34, BROTH, width=7)
    ellipse(d, cup_x - 26, cup_y - 80, 62, 26, NOODLE, outline=NOODLE_D, width=4)
    ellipse(d, cup_x + 40, cup_y - 76, 48, 22, NOODLE, outline=NOODLE_D, width=4)
    for nx, ny in [(cup_x - 58, cup_y - 84), (cup_x - 6, cup_y - 94),
                   (cup_x + 44, cup_y - 86)]:
        noodle(d, wavy_pts(nx - 26, ny, nx + 26, ny + 4, waves=2, amp=7), 9)
    # Egg half + narutomaki swirl + spring onion dots.
    ellipse(d, cup_x + 66, cup_y - 72, 26, 18, (255, 252, 244, 255),
            outline=INK, width=4)
    circle(d, cup_x + 66, cup_y - 74, 10, (250, 170, 50, 255), outline=None)
    circle(d, cup_x - 74, cup_y - 70, 17, (255, 252, 244, 255), width=4)
    d.arc(box(cup_x - 84, cup_y - 80, cup_x - 64, cup_y - 60), start=0, end=300,
          fill=PINK, width=int(6 * S))
    for gx, gy in [(cup_x - 30, cup_y - 66), (cup_x + 14, cup_y - 60),
                   (cup_x + 88, cup_y - 58)]:
        circle(d, gx, gy, 7, (62, 190, 100, 255), outline=None)

    # --- Noodles lifted from cup to bundle, and the slurp strand ---
    for off in (-30, 0, 30):
        noodle(d, wavy_pts(cup_x + off - 24, cup_y - 88,
                           bundle[0] + off, bundle[1] + 18,
                           waves=2, amp=13), 12)
    # One strand stretching from the bundle into the mouth (the slurp).
    noodle(d, wavy_pts(bundle[0] - 8, bundle[1] - 6, 474, 500,
                       waves=3, amp=13), 12)
    # The strand enters the helmet through a little metal noodle port
    # set into the glass, right where it crosses the dome.
    circle(d, 562, 502, 21, METAL, width=6)
    circle(d, 562, 502, 11, (90, 60, 40, 255), outline=None)
    noodle(d, wavy_pts(572, 500, 546, 504, waves=1, amp=5), 10)

    # --- Chopsticks: two clear sticks from bundle to the raised glove ---
    for dx, dy in [(-11, -14), (11, 14)]:
        thick_line(d, [(bundle[0] + dx, bundle[1] + dy),
                       (paw_top[0] + 52 + dx, paw_top[1] - 52 + dy)],
                   BROWN, 15, outline=INK, outline_extra=6)
        thick_line(d, [(bundle[0] + dx, bundle[1] + dy),
                       (paw_top[0] + 52 + dx, paw_top[1] - 52 + dy)],
                   (196, 124, 64, 255), 6)

    # Mission patch on the cup-arm sleeve: planet + ring, shapes only.
    circle(d, 338, 676, 25, (46, 120, 220, 255), width=5)
    d.arc(box(305, 663, 371, 691), start=15, end=165,
          fill=(250, 200, 70, 255), width=int(7 * S))
    circle(d, 329, 668, 8, (62, 207, 110, 255), outline=None)
    circle(d, 349, 685, 6, (62, 207, 110, 255), outline=None)

    # --- Gloves ---
    # Cup glove wrapping the cup's lower-left edge.
    ellipse(d, 566, 726, 46, 40, SUIT, width=7)
    for fx, fy in [(540, 700), (566, 692), (592, 700)]:
        ellipse(d, fx, fy, 15, 20, SUIT, width=5)
    ellipse(d, 566, 734, 20, 14, PINK, outline=None)  # paw pad
    # Chopstick glove gripping the stick ends.
    ellipse(d, paw_top[0], paw_top[1], 48, 44, SUIT, width=7)
    for fx, fy in [(paw_top[0] - 34, paw_top[1] - 26),
                   (paw_top[0] - 6, paw_top[1] - 40),
                   (paw_top[0] + 24, paw_top[1] - 32)]:
        ellipse(d, fx, fy, 16, 21, SUIT, width=5)
    ellipse(d, paw_top[0] + 6, paw_top[1] + 12, 21, 15, PINK, outline=None)


def floating_bits(d):
    # Broth droplets drifting around the cup and mouth.
    for cx, cy, r in [(516, 580, 15), (742, 588, 13), (800, 664, 16),
                      (452, 556, 11), (700, 768, 12), (852, 560, 10)]:
        droplet(d, cx, cy, r)
    # A runaway narutomaki floating free, clear of the helmet dome.
    circle(d, 92, 318, 28, (255, 252, 244, 255), width=6)
    d.arc(box(75, 301, 109, 335), start=0, end=320, fill=PINK,
          width=int(9 * S))
    circle(d, 92, 318, 7, PINK, outline=None)
    noodle(d, wavy_pts(820, 760, 916, 712, waves=3, amp=14), 11)
    # A loose noodle curl top-left.
    noodle(d, wavy_pts(96, 196, 216, 140, waves=3, amp=16), 11)
    # Sparkles + tiny stars in the cabin air.
    for cx, cy, r in [(140, 120, 22), (902, 860, 24), (120, 820, 18),
                      (856, 120, 0), (640, 140, 16)]:
        if r:
            sparkle(d, cx, cy, r)
    for cx, cy in [(220, 90), (470, 96), (950, 620), (80, 560), (930, 940)]:
        circle(d, cx, cy, 5, (255, 248, 214, 230), outline=None)


def main():
    img = Image.new("RGBA", (W * S, W * S), (26, 32, 78, 255))
    background(img)
    window_and_earth(img)
    backpack(img)
    legs(img)
    d = ImageDraw.Draw(img, "RGBA")
    img.alpha_composite(torso(d))
    d = ImageDraw.Draw(img, "RGBA")
    # (mission patch is drawn on the raised sleeve in arms_and_cup)
    head(d)
    # A stray noodle strand draped over the right ear, inside the helmet.
    noodle(d, wavy_pts(536, 152, 590, 264, waves=3, amp=15), 11)
    glass_helmet(img)
    d = ImageDraw.Draw(img, "RGBA")
    helmet_ring(d)
    arms_and_cup(img)
    d = ImageDraw.Draw(img, "RGBA")
    floating_bits(d)

    out = img.convert("RGB").resize((W, W), Image.LANCZOS)
    os.makedirs("/output", exist_ok=True)
    out.save("/output/entry.png", optimize=True)
    print("wrote /output/entry.png", out.size)


if __name__ == "__main__":
    main()

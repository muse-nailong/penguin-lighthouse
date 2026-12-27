#!/usr/bin/env python3
"""A penguin working the night shift at a little lighthouse.

Pure standard library: the scene is rasterised by hand into an RGB buffer
and written out as a PNG with zlib + struct. No text anywhere.
"""
import math
import os
import random
import struct
import zlib

SIZE = 1024
assert SIZE <= 1024

W = H = SIZE
buf = bytearray(W * H * 3)


def span(y, x1, x2, color):
    if y < 0 or y >= H:
        return
    x1 = max(0, int(x1)); x2 = min(W - 1, int(x2))
    if x2 < x1:
        return
    i = (y * W + x1) * 3
    n = x2 - x1 + 1
    buf[i:i + n * 3] = bytes(color) * n


def rect(x1, y1, x2, y2, color):
    for y in range(int(y1), int(y2) + 1):
        span(y, x1, x2, color)


def ellipse(cx, cy, rx, ry, color):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def rrect(x1, y1, x2, y2, r, color):
    rect(x1 + r, y1, x2 - r, y2, color)
    rect(x1, y1 + r, x2, y2 - r, color)
    for cx, cy in ((x1 + r, y1 + r), (x2 - r, y1 + r),
                   (x1 + r, y2 - r), (x2 - r, y2 - r)):
        circle(cx, cy, r, color)


def polygon(points, color):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], color)


def thick_line(p1, p2, width, color):
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(1, int(dist / max(2, width / 3)))
    for i in range(steps + 1):
        t = i / steps
        circle(p1[0] + (p2[0] - p1[0]) * t,
               p1[1] + (p2[1] - p1[1]) * t, width / 2, color)


def polyline(points, width, color):
    for a, b in zip(points, points[1:]):
        thick_line(a, b, width, color)


def bezier(p0, p1, p2, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def arc(cx, cy, rx, ry, a1, a2, width, color, n=36):
    pts = [(cx + rx * math.cos(a1 + (a2 - a1) * i / n),
            cy + ry * math.sin(a1 + (a2 - a1) * i / n)) for i in range(n + 1)]
    polyline(pts, width, color)


def blend_span(y, x1, x2, color, alpha):
    """Alpha-blend a horizontal span over whatever is already drawn."""
    if y < 0 or y >= H:
        return
    x1 = max(0, int(x1)); x2 = min(W - 1, int(x2))
    for x in range(x1, x2 + 1):
        i = (y * W + x) * 3
        for k in range(3):
            buf[i + k] = int(buf[i + k] * (1 - alpha) + color[k] * alpha)


def ellipse_alpha(cx, cy, rx, ry, color, alpha):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        blend_span(y, cx - dx, cx + dx, color, alpha)


def polygon_alpha(points, color, alpha):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            blend_span(y, xs[i], xs[i + 1], color, alpha)


# ---- palette -------------------------------------------------------------
INK = (24, 28, 52)
CREAM = (255, 243, 214)
RED = (226, 64, 62)
RED_DARK = (176, 42, 50)
ORANGE = (248, 148, 42)
WARM = (255, 196, 84)

# ---- night sky ------------------------------------------------------------
for y in range(0, 684):
    t = y / 684
    if t < 0.62:
        s = t / 0.62
        color = (int(7 + 24 * s), int(13 + 34 * s), int(46 + 58 * s))
    else:
        s = (t - 0.62) / 0.38
        color = (int(31 + 58 * s), int(47 + 38 * s), int(104 + 22 * s))
    span(y, 0, W - 1, color)

rng = random.Random(7)
for _ in range(210):
    x = rng.randrange(6, W - 6)
    y = rng.randrange(6, 640)
    if (x - 872) ** 2 + (y - 138) ** 2 < 95 ** 2:
        continue
    r = rng.choice((1, 1, 2, 2, 3))
    bright = rng.choice(((255, 246, 214), (214, 228, 255), (255, 255, 255)))
    circle(x, y, r, bright)
    if r == 3:  # sparkle cross on the biggest stars
        thick_line((x - 9, y), (x + 9, y), 2, bright)
        thick_line((x, y - 9), (x, y + 9), 2, bright)

# sleepy full moon, top right
for r in range(128, 58, -10):
    ellipse_alpha(872, 138, r, r, (255, 238, 190), 0.055)
circle(872, 138, 58, (255, 240, 196))
circle(850, 112, 11, (238, 218, 168))
circle(902, 168, 8, (238, 218, 168))
circle(892, 102, 6, (238, 218, 168))
arc(848, 142, 13, 9, 0.15 * math.pi, 0.85 * math.pi, 5, (150, 122, 84))
arc(896, 142, 13, 9, 0.15 * math.pi, 0.85 * math.pi, 5, (150, 122, 84))
arc(872, 162, 10, 8, 0.1 * math.pi, 0.9 * math.pi, 4, (150, 122, 84))
ellipse(832, 160, 11, 7, (250, 196, 160))
ellipse(912, 160, 11, 7, (250, 196, 160))

# drifting clouds (kept clear of the lamp and moon)
for cx, cy, s in ((150, 116, 1.0), (612, 84, 0.8), (128, 300, 0.72),
                  (690, 252, 0.62), (470, 140, 0.55)):
    for dx, dy, rx, ry in ((-70, 8, 66, 26), (0, -8, 84, 34), (72, 10, 62, 24)):
        ellipse_alpha(cx + dx * s, cy + dy * s, rx * s, ry * s,
                      (96, 104, 168), 0.34)

# ---- sea ------------------------------------------------------------------
for y in range(676, H):
    t = (y - 676) / (H - 676)
    span(y, 0, W - 1, (int(24 - 14 * t), int(70 - 34 * t), int(112 - 38 * t)))
rect(0, 674, W - 1, 678, (150, 170, 205))

def wave_row(y, x0, x1, step, color, width=5):
    x = x0
    while x < x1:
        arc(x, y, 34, 11, math.pi * 1.08, math.pi * 1.92, width, color)
        x += step

for y, x0, step, col in ((712, 660, 118, (86, 138, 178)),
                         (756, 40, 132, (72, 122, 168)),
                         (812, 700, 126, (64, 112, 160)),
                         (886, 30, 140, (56, 102, 150)),
                         (952, 90, 150, (48, 94, 142))):
    wave_row(y, x0, W - 30, step, col)
# moonlight glitter path
for i in range(26):
    y = 696 + i * 12
    wdt = 16 + (i % 5) * 9
    x = 872 + rng.randint(-46, 46)
    rect(x - wdt // 2, y, x + wdt // 2, y + 4, (214, 206, 164))

# ---- the light beam, sweeping down to the little boat ---------------------
polygon_alpha([(368, 244), (368, 314), (956, 884), (852, 612)],
              (255, 214, 120), 0.15)
polygon_alpha([(368, 258), (368, 302), (922, 848), (856, 646)],
              (255, 222, 140), 0.18)
polygon_alpha([(368, 270), (368, 292), (884, 806), (858, 682)],
              (255, 232, 168), 0.20)
polygon_alpha([(368, 252), (368, 308), (0, 392), (0, 168)],
              (255, 214, 120), 0.07)   # faint counter-beam
for s in range(10, 0, -1):  # soft layered glows, no hard ring edges
    ellipse_alpha(792, 744, 120 + 11 * s, 84 + 8 * s, (255, 214, 130), 0.045)
    ellipse_alpha(368, 280, 92 + 13 * s, 74 + 10 * s, (255, 208, 116), 0.045)

# ---- rocky little island --------------------------------------------------
polygon([(28, 902), (104, 788), (214, 722), (452, 708), (584, 764),
         (648, 884), (566, 952), (128, 952)], (54, 62, 90))
polygon([(104, 788), (214, 722), (330, 714), (286, 828), (150, 884)],
        (72, 82, 112))
polygon([(452, 708), (584, 764), (648, 884), (520, 906), (470, 800)],
        (44, 52, 78))
polygon([(286, 828), (470, 800), (520, 906), (330, 938), (200, 900)],
        (62, 70, 100))
for x, y, r in ((180, 806, 16), (520, 842, 20), (396, 884, 14), (120, 884, 12)):
    ellipse(x, y, r, r * 0.62, (88, 98, 128))
# foam lapping the rocks
for cx, cy, rx in ((120, 934, 92), (330, 954, 120), (560, 938, 96)):
    arc(cx, cy, rx, 20, math.pi * 1.05, math.pi * 1.95, 7, (205, 228, 240))
    arc(cx, cy + 16, rx * 0.7, 14, math.pi * 1.1, math.pi * 1.9, 5,
        (150, 190, 216))
# tufts of sea grass and a path of stepping stones to the door
for x, y in ((158, 768), (540, 768), (128, 836)):
    for dx in (-12, 0, 12):
        polyline(bezier((x, y), (x + dx, y - 26), (x + dx * 1.8, y - 40)),
                 6, (52, 148, 128))
for x, y, rx in ((368, 812, 44), (352, 848, 52), (376, 888, 60)):
    ellipse(x, y, rx, 13, (104, 112, 140))
# a lantern post keeping the path company
thick_line((204, 812), (204, 722), 9, INK)
thick_line((204, 722), (236, 722), 8, INK)
for r in range(52, 20, -8):
    ellipse_alpha(242, 754, r, r, (255, 205, 110), 0.07)
rrect(226, 728, 258, 768, 8, INK)
rrect(232, 734, 252, 762, 6, WARM)
circle(242, 748, 7, (255, 244, 200))

# ---- lighthouse tower: red and white stripes ------------------------------
TOWER_CX, TOWER_TOP, TOWER_BASE = 368, 356, 792
def tower_half(y):
    t = (y - TOWER_TOP) / (TOWER_BASE - TOWER_TOP)
    return 66 + 40 * t

band_h = (TOWER_BASE - TOWER_TOP) / 6
for i in range(6):
    y1 = TOWER_TOP + i * band_h
    y2 = y1 + band_h
    color = CREAM if i % 2 == 0 else RED
    polygon([(TOWER_CX - tower_half(y1), y1), (TOWER_CX + tower_half(y1), y1),
             (TOWER_CX + tower_half(y2), y2), (TOWER_CX - tower_half(y2), y2)],
            color)
# shading: cool shadow on the right, lamplight kiss on the left
polygon_alpha([(TOWER_CX + 26, TOWER_TOP), (TOWER_CX + 66, TOWER_TOP),
               (TOWER_CX + 106, TOWER_BASE), (TOWER_CX + 44, TOWER_BASE)],
              (30, 36, 84), 0.20)
polygon_alpha([(TOWER_CX - 66, TOWER_TOP), (TOWER_CX - 38, TOWER_TOP),
               (TOWER_CX - 62, TOWER_BASE), (TOWER_CX - 106, TOWER_BASE)],
              (255, 226, 170), 0.20)
thick_line((TOWER_CX - 66, TOWER_TOP), (TOWER_CX - 106, TOWER_BASE), 7, INK)
thick_line((TOWER_CX + 66, TOWER_TOP), (TOWER_CX + 106, TOWER_BASE), 7, INK)

def tower_window(cy):
    ellipse_alpha(TOWER_CX, cy, 58, 66, (255, 205, 110), 0.28)
    circle(TOWER_CX, cy - 22, 27, INK)
    rrect(TOWER_CX - 27, cy - 22, TOWER_CX + 27, cy + 34, 8, INK)
    circle(TOWER_CX, cy - 22, 20, WARM)
    rrect(TOWER_CX - 20, cy - 22, TOWER_CX + 20, cy + 27, 6, WARM)
    circle(TOWER_CX - 7, cy - 26, 8, (255, 240, 190))
    rect(TOWER_CX - 3, cy - 42, TOWER_CX + 3, cy + 27, INK)
    rect(TOWER_CX - 20, cy - 2, TOWER_CX + 20, cy + 4, INK)
    rrect(TOWER_CX - 34, cy + 34, TOWER_CX + 34, cy + 44, 5, INK)

tower_window(478)
tower_window(612)

# arched door with a warm peephole of light
circle(TOWER_CX, 700, 40, INK)
rrect(TOWER_CX - 40, 700, TOWER_CX + 40, 792, 8, INK)
circle(TOWER_CX, 700, 32, (34, 96, 110))
rrect(TOWER_CX - 32, 700, TOWER_CX + 32, 792, 6, (34, 96, 110))
circle(TOWER_CX, 692, 13, WARM)
circle(TOWER_CX, 692, 13, WARM)
arc(TOWER_CX, 692, 13, 13, 0, 2 * math.pi, 5, INK)
circle(TOWER_CX + 20, 744, 6, (250, 200, 90))
rrect(TOWER_CX - 52, 788, TOWER_CX + 52, 804, 6, (88, 96, 124))

# ---- gallery balcony (wide enough for the keeper) -------------------------
polygon([(TOWER_CX - 66, 356), (TOWER_CX + 66, 356), (560, 356), (470, 402)],
        (44, 52, 78))  # corbel under the penguin's end of the balcony
for x in range(244, 608, 36):  # railing posts, behind lamp and keeper
    rect(x, 298, x + 6, 342, INK)
thick_line((238, 300), (606, 300), 8, INK)
thick_line((238, 322), (606, 322), 5, INK)
rrect(228, 338, 616, 366, 12, (52, 60, 92))
rect(228, 338, 616, 348, (86, 96, 134))

# ---- lamp room ------------------------------------------------------------
rrect(288, 320, 448, 344, 8, INK)
rrect(300, 230, 436, 326, 10, INK)
rrect(310, 240, 426, 318, 8, WARM)
ellipse(368, 280, 46, 38, (255, 238, 180))
circle(368, 280, 24, (255, 252, 226))
for x in (339, 368, 397):
    rect(x - 4, 240, x + 4, 318, INK)
rect(310, 274, 426, 282, INK)
polygon([(272, 242), (464, 242), (368, 156)], RED_DARK)
polygon([(272, 242), (368, 156), (368, 242)], RED)
thick_line((272, 242), (464, 242), 10, INK)
thick_line((368, 156), (368, 122), 7, INK)
circle(368, 116, 11, (250, 200, 90))
polygon([(368, 124), (424, 136), (368, 150)], (64, 178, 168))  # little flag

# ---- the keeper: a penguin on the night shift -----------------------------
PX = 522
# scarf tail fluttering behind, to the left
polygon([(PX - 38, 238), (PX - 118, 262), (PX - 128, 306), (PX - 44, 282)],
        RED)
polygon([(PX - 74, 250), (PX - 86, 292), (PX - 66, 296), (PX - 56, 256)],
        CREAM)
for dx in (-124, -110, -96):
    thick_line((PX + dx + 8, 300), (PX + dx, 322), 5, RED_DARK)
# raised flipper, waving the boat safely in
polyline(bezier((PX + 54, 262), (PX + 104, 232), (PX + 112, 178)), 34, INK)
ellipse(PX + 114, 168, 17, 26, INK)
# body and belly
ellipse(PX, 250, 72, 98, INK)
ellipse(PX - 26, 212, 30, 62, (52, 62, 96))       # rim light
ellipse(PX, 282, 47, 66, CREAM)
# face patch, wide-awake eyes with heavy lids, beak, blush
ellipse(PX, 192, 50, 44, (255, 250, 238))
for dx in (-22, 22):
    circle(PX + dx, 190, 11, INK)
    circle(PX + dx - 4, 186, 4, (255, 255, 255))
    arc(PX + dx, 182, 15, 11, math.pi * 1.05, math.pi * 1.95, 6, INK)
thick_line((PX - 38, 166), (PX - 12, 160), 6, INK)   # determined brows
thick_line((PX + 38, 166), (PX + 12, 160), 6, INK)
polygon([(PX - 17, 206), (PX + 17, 206), (PX, 226)], ORANGE)
polygon([(PX - 17, 206), (PX + 17, 206), (PX, 216)], (255, 176, 84))
ellipse(PX - 44, 214, 14, 9, (250, 150, 150))
ellipse(PX + 44, 214, 14, 9, (250, 150, 150))
for dx, lean in ((-14, -16), (0, 0), (14, 16)):      # head tuft
    polyline(bezier((PX + dx, 154), (PX + dx + lean, 132),
                    (PX + dx + lean * 1.7, 124)), 7, INK)
# striped scarf around the neck
ellipse(PX, 240, 56, 20, RED)
ellipse(PX, 234, 56, 17, (240, 84, 78))
arc(PX, 238, 52, 15, math.pi * 0.08, math.pi * 0.92, 6, CREAM)
for dx in (-30, 0, 30):
    circle(PX + dx, 232, 4, CREAM)
# mug of hot cocoa, held close with the other flipper
polyline(bezier((PX - 60, 272), (PX - 66, 306), (PX - 34, 316)), 30, INK)
arc(PX + 2, 302, 20, 17, -math.pi * 0.45, math.pi * 0.55, 9, (38, 140, 150))
rrect(PX - 58, 282, PX - 2, 330, 10, (46, 160, 170))
ellipse(PX - 30, 284, 28, 9, (110, 66, 40))
circle(PX - 40, 280, 8, (255, 250, 240))
circle(PX - 22, 278, 7, (255, 250, 240))
ellipse(PX - 30, 308, 13, 10, (255, 240, 200))        # mug motif: a moon
circle(PX - 24, 304, 9, (46, 160, 170))
for cx, phase in ((PX - 42, 0.0), (PX - 18, 1.8)):   # steam curls
    pts = [(cx + 7 * math.sin((278 - y) / 10 + phase), y)
           for y in range(270, 250, -4)]
    polyline(pts, 5, (255, 248, 230))
ellipse(PX - 52, 314, 15, 20, INK)                   # flipper tip on the mug
# orange feet planted on the balcony
for dx in (-30, 30):
    ellipse(PX + dx, 348, 29, 11, ORANGE)
    for toe in (-12, 0, 12):
        thick_line((PX + dx + toe, 342), (PX + dx + toe, 354), 3,
                   (214, 112, 30))

# ---- the sleepy little boat, caught in the beam ---------------------------
# droopy sail and a nightcap on the mast
thick_line((790, 712), (790, 556), 10, (104, 66, 40))
polygon([(800, 572), (800, 702), (892, 702)], (255, 240, 210))
polygon([(800, 572), (800, 702), (846, 702)], (240, 220, 182))
polygon([(780, 584), (780, 702), (712, 702)], (250, 228, 196))
thick_line((790, 556), (892, 702), 4, (120, 90, 70))
polygon([(790, 540), (852, 566), (838, 596), (786, 576)], (74, 104, 196))
polygon([(790, 540), (852, 566), (820, 578), (786, 560)], (96, 128, 220))
circle(846, 592, 14, CREAM)                          # nightcap pompom
rrect(766, 552, 816, 574, 9, (54, 80, 164))
# cabin with one warm round window
rrect(716, 700, 864, 796, 14, CREAM)
rrect(704, 684, 876, 712, 12, RED_DARK)
circle(790, 748, 30, INK)
circle(790, 748, 23, WARM)
circle(782, 740, 8, (255, 242, 196))
rect(786, 725, 794, 771, INK)
# striped blanket draped over the cabin side
polygon([(716, 724), (762, 724), (756, 800), (712, 796)], (96, 168, 196))
polygon([(716, 748), (760, 748), (758, 770), (714, 768)], (255, 240, 210))
# hull with a very sleepy face
polygon([(636, 788), (944, 788), (888, 868), (696, 868)], (196, 76, 62))
polygon([(636, 788), (944, 788), (928, 820), (654, 820)], (224, 102, 80))
rect(676, 848, 908, 868, (150, 52, 48))
arc(738, 830, 17, 11, math.pi * 1.08, math.pi * 1.92, 6, INK)  # closed eyes
arc(842, 830, 17, 11, math.pi * 1.08, math.pi * 1.92, 6, INK)
arc(790, 842, 11, 9, math.pi * 0.12, math.pi * 0.88, 5, INK)   # tiny yawn
ellipse(706, 844, 15, 9, (246, 140, 128))
ellipse(874, 844, 15, 9, (246, 140, 128))
# bow lantern
thick_line((924, 788), (940, 742), 7, INK)
ellipse_alpha(944, 726, 40, 40, (255, 205, 110), 0.32)
rrect(930, 706, 958, 742, 8, INK)
rrect(936, 712, 952, 736, 6, WARM)
# wake and reflection
for cx, cy, rx in ((700, 884, 86), (884, 884, 86), (792, 906, 130)):
    arc(cx, cy, rx, 18, math.pi * 1.06, math.pi * 1.94, 7, (205, 228, 240))
for i in range(7):
    y = 888 + i * 15
    rect(792 - 44 + (i % 3) * 16, y, 792 + 44 - (i % 2) * 20, y + 5,
         (196, 150, 96))

# ---- a gull asleep on a buoy, foreground left -----------------------------
ellipse_alpha(140, 936, 96, 26, (10, 30, 62), 0.35)
polygon([(92, 918), (188, 918), (168, 972), (112, 972)], RED)
polygon([(92, 918), (188, 918), (180, 942), (100, 942)], CREAM)
thick_line((140, 918), (140, 884), 8, INK)
circle(140, 878, 9, WARM)
ellipse(140, 884, 46, 27, (246, 248, 252))            # gull body
ellipse(172, 866, 22, 19, (246, 248, 252))           # head tucked down
polygon([(188, 868), (214, 876), (188, 882)], ORANGE)
arc(172, 864, 9, 7, math.pi * 1.08, math.pi * 1.92, 4, INK)
arc(132, 886, 30, 17, math.pi * 0.15, math.pi * 0.95, 6, (196, 208, 226))
arc(140, 984, 92, 18, math.pi * 1.06, math.pi * 1.94, 7, (180, 212, 232))

# a fish mid-leap, startled by the light
polyline(bezier((586, 884), (620, 824), (664, 884)), 4, (150, 190, 216))
ellipse(626, 838, 30, 15, (110, 196, 206))
polygon([(598, 838), (574, 820), (578, 856)], (84, 168, 184))
circle(642, 834, 5, INK)
ellipse(634, 846, 10, 6, (180, 232, 236))
for x, y in ((600, 890), (626, 898), (654, 890)):
    circle(x, y, 5, (205, 228, 240))

# foreground wave crests along the bottom edge
wave_row(1006, 60, W - 30, 170, (70, 124, 170), width=7)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    assert len(png) < 1024 * 1024, len(png)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print(path, len(png))


if __name__ == "__main__":
    write_png("/output/entry.png")

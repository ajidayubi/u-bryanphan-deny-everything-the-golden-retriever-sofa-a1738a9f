#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded sofa cushion, and
the calm face of a dog who is certain nothing happened.

Pure standard library. The cartoon is drawn with a small scanline
rasterizer at twice the final size, box-downsampled to 1024x1024 for
clean editorial edges, and written as a PNG with zlib. No Pillow, no
fonts, no assets: the lettering is a hand-drawn stroke alphabet.
"""
import math
import os
import random
import struct
import zlib

SS = 2                      # supersample factor
SIZE = 1024
W = SIZE * SS
H = SIZE * SS

INK = (38, 44, 52)
WALL = (243, 226, 196)
WALL_SHADE = (233, 211, 176)
FLOOR = (188, 128, 84)
FLOOR_DARK = (168, 110, 70)
RUG = (166, 64, 55)
RUG_DARK = (143, 52, 46)
SOFA = (35, 109, 107)
SOFA_LIGHT = (52, 133, 129)
SOFA_DARK = (24, 82, 82)
SOFA_DEEP = (17, 62, 64)
CUSHION_IN = (238, 220, 188)
FLUFF = (255, 253, 248)
FLUFF_SHADE = (214, 224, 232)
FLUFF_LINE = (168, 182, 196)
GOLD = (232, 164, 76)
GOLD_LIGHT = (246, 193, 110)
GOLD_DARK = (196, 122, 46)
GOLD_DEEP = (163, 94, 34)
CREAM = (252, 231, 196)
NOSE = (43, 36, 38)
PINK = (238, 150, 150)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(W - 1, int(round(x1)))
        if x1 < x0:
            return
        start = (y * W + x0) * 3
        self.px[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS - 1, color)

    def poly(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        y_lo = max(0, int(math.floor(min(ys))))
        y_hi = min(H - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y_lo, y_hi + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], color)

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0):
        if rot:
            pts = []
            cr, sr = math.cos(rot), math.sin(rot)
            for i in range(56):
                a = 2 * math.pi * i / 56
                ex, ey = rx * math.cos(a), ry * math.sin(a)
                pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
            self.poly(pts, color)
            return
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(yy, (cx - dx) * SS, (cx + dx) * SS, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def line(self, points, color, width):
        r = width / 2.0
        for i in range(len(points) - 1):
            x1, y1 = points[i]
            x2, y2 = points[i + 1]
            dist = math.hypot(x2 - x1, y2 - y1)
            steps = max(1, int(dist / max(1.0, r * 0.55)))
            for s in range(steps + 1):
                t = s / steps
                self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color)

    def arc(self, cx, cy, rx, ry, a0, a1, color, width):
        pts = []
        steps = max(8, int(abs(a1 - a0) * 28))
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.line(pts, color, width)


def smooth_closed(points, samples=7):
    """Catmull-Rom through control points, closed loop."""
    out = []
    n = len(points)
    for i in range(n):
        p0 = points[(i - 1) % n]
        p1 = points[i]
        p2 = points[(i + 1) % n]
        p3 = points[(i + 2) % n]
        for s in range(samples):
            t = s / samples
            t2, t3 = t * t, t * t * t
            out.append((
                0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)))
    return out


def shape(cv, points, color, outline=INK, width=6):
    pts = smooth_closed(points)
    cv.poly(pts, color)
    if outline:
        cv.line(pts + [pts[0]], outline, width)
    return pts


def blob(cv, cx, cy, rx, ry, color, outline=INK, width=6, wobble=0.0, seed=1):
    rng = random.Random(seed)
    pts = []
    for i in range(14):
        a = 2 * math.pi * i / 14
        k = 1 + wobble * rng.uniform(-1, 1)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return shape(cv, pts, color, outline, width)


def puff(cv, cx, cy, r, seed=1, outline=True):
    """One cloud of cushion stuffing: scalloped outline, white body,
    a couple of pale-blue inner curves so it reads as soft fluff."""
    rng = random.Random(seed)
    lobes = []
    for i in range(7):
        a = 2 * math.pi * i / 7 + rng.uniform(-0.2, 0.2)
        lobes.append((cx + r * 0.52 * math.cos(a),
                      cy + r * 0.42 * math.sin(a),
                      r * rng.uniform(0.42, 0.58)))
    lobes.append((cx, cy, r * 0.62))
    if outline:
        for x, y, rr in lobes:
            cv.circle(x, y, rr + 3.2, INK)
    for x, y, rr in lobes:
        cv.circle(x, y, rr, FLUFF)
    cv.arc(cx - r * 0.34, cy - r * 0.05, r * 0.26, r * 0.2,
           math.radians(110), math.radians(250), FLUFF_LINE, 3.4)
    cv.arc(cx + r * 0.38, cy + r * 0.22, r * 0.24, r * 0.18,
           math.radians(-40), math.radians(90), FLUFF_LINE, 3.2)


def drift(cv, cx, cy, width, seed=1, rows=2):
    """A banked drift of fluff, wider than tall."""
    rng = random.Random(seed)
    for row in range(rows):
        n = 5 - row
        for i in range(n):
            t = i / max(1, n - 1)
            x = cx - width / 2 + width * t + rng.uniform(-14, 14)
            y = cy - row * width * 0.085 + rng.uniform(-6, 6)
            puff(cv, x, y, width * rng.uniform(0.085, 0.115),
                 seed=seed * 31 + row * 7 + i)


# --- hand-drawn stroke lettering -------------------------------------
# Each glyph: strokes in a box roughly 0..0.62 wide, 0..1 tall
# (y grows downward; cap height 0, x-height 0.34, baseline 1).
def _oval(cx, cy, rx, ry):
    return [(cx + rx * math.cos(2 * math.pi * i / 18),
             cy + ry * math.sin(2 * math.pi * i / 18)) for i in range(19)]


GLYPHS = {
    "I": [[(0.08, 0.02), (0.54, 0.02)], [(0.31, 0.02), (0.31, 0.98)],
          [(0.08, 0.98), (0.54, 0.98)]],
    "t": [[(0.30, 0.10), (0.30, 0.86), (0.40, 0.98), (0.54, 0.96)],
          [(0.08, 0.40), (0.52, 0.40)]],
    "w": [[(0.02, 0.36), (0.14, 0.98), (0.30, 0.55), (0.46, 0.98),
           (0.60, 0.36)]],
    "a": [_oval(0.27, 0.68, 0.25, 0.31),
          [(0.52, 0.38), (0.52, 0.98)]],
    "s": [[(0.52, 0.48), (0.38, 0.36), (0.18, 0.40), (0.12, 0.56),
           (0.26, 0.68), (0.46, 0.74), (0.52, 0.86), (0.38, 0.99),
           (0.14, 0.96), (0.06, 0.86)]],
    "l": [[(0.28, 0.04), (0.28, 0.98)]],
    "i": [[(0.28, 0.38), (0.28, 0.98)], [(0.28, 0.14), (0.29, 0.15)]],
    "k": [[(0.14, 0.04), (0.14, 0.98)],
          [(0.54, 0.38), (0.20, 0.68)], [(0.30, 0.60), (0.56, 0.98)]],
    "e": [[(0.06, 0.66), (0.54, 0.64)],
          [(0.54, 0.64), (0.48, 0.44), (0.28, 0.36), (0.10, 0.48),
           (0.06, 0.72), (0.16, 0.92), (0.36, 0.99), (0.54, 0.90)]],
    "h": [[(0.12, 0.04), (0.12, 0.98)],
          [(0.12, 0.62), (0.24, 0.42), (0.44, 0.38), (0.54, 0.52),
           (0.54, 0.98)]],
    "n": [[(0.10, 0.98), (0.10, 0.38)],
          [(0.10, 0.62), (0.22, 0.42), (0.42, 0.38), (0.52, 0.52),
           (0.52, 0.98)]],
    "g": [_oval(0.28, 0.66, 0.26, 0.30),
          [(0.54, 0.38), (0.54, 1.08), (0.42, 1.24), (0.16, 1.22),
           (0.06, 1.10)]],
    "o": [_oval(0.30, 0.68, 0.27, 0.31)],
    "r": [[(0.12, 0.98), (0.12, 0.38)],
          [(0.12, 0.62), (0.26, 0.42), (0.46, 0.40), (0.54, 0.52)]],
    ".": [[(0.16, 0.96), (0.17, 0.97)]],
    " ": [],
}


def text_width(text, size):
    return len(text) * size * 0.66


def draw_text(cv, text, cx, y_top, size, color=INK, width=6.5):
    x = cx - text_width(text, size) / 2
    for ch in text:
        for stroke in GLYPHS[ch]:
            pts = [(x + gx * size, y_top + gy * size) for gx, gy in stroke]
            if len(pts) == 1:
                cv.circle(pts[0][0], pts[0][1], width * 0.62, color)
            else:
                cv.line(pts, color, width)
        x += size * 0.66


def room(cv):
    cv.rect(0, 0, SIZE, 768, WALL)
    cv.rect(0, 768, SIZE, SIZE - 768, FLOOR)
    # wallpaper dots, kept faint so the dog owns the frame
    for row in range(6):
        for col in range(9):
            x = 70 + col * 112 + (56 if row % 2 else 0)
            y = 64 + row * 118
            cv.circle(x, y, 5, WALL_SHADE)
    # floorboards
    for i, y in enumerate(range(806, 1024, 44)):
        cv.line([(0, y), (SIZE, y - 10)], FLOOR_DARK, 4)
    for x in range(90, 1024, 190):
        cv.line([(x, 768), (x - 46, 1024)], FLOOR_DARK, 3.4)
    cv.rect(0, 748, SIZE, 22, (250, 240, 220))
    cv.line([(0, 748), (SIZE, 748)], INK, 5)
    cv.line([(0, 770), (SIZE, 770)], INK, 5)
    # rug under the sofa
    cv.ellipse(512, 918, 452, 96, RUG)
    cv.ellipse(512, 918, 452, 96, RUG)  # keep flat colour solid
    for rx, ry in ((452, 96), (392, 78), (322, 58)):
        cv.arc(512, 918, rx, ry, 0, 2 * math.pi, RUG_DARK, 5)
    # crooked picture frame, knocked askew by the blast
    frame = [(96, 96), (300, 128), (278, 300), (76, 268)]
    cv.poly(frame, (122, 84, 52))
    cv.line(frame + [frame[0]], INK, 7)
    inner = [(118, 122), (278, 148), (260, 276), (100, 250)]
    cv.poly(inner, (196, 222, 214))
    cv.line(inner + [inner[0]], INK, 4)
    cv.circle(238, 178, 24, (244, 196, 92))          # little sun
    cv.poly([(104, 246), (168, 186), (222, 238), (260, 272), (104, 250)],
            (96, 150, 104))                          # hills


def sofa(cv):
    # legs
    for x in (150, 838):
        shape(cv, [(x, 792), (x + 34, 792), (x + 28, 862), (x + 6, 862)],
              (96, 62, 40), INK, 6)
    # back
    shape(cv, [(128, 352), (210, 300), (814, 300), (896, 352),
               (896, 640), (128, 640)], SOFA, INK, 8)
    # back cushions: the two survivors, slightly slumped
    shape(cv, [(168, 372), (196, 336), (392, 336), (414, 372),
               (406, 596), (180, 596)], SOFA_LIGHT, INK, 6)
    shape(cv, [(612, 372), (634, 336), (830, 336), (858, 372),
               (846, 596), (620, 596)], SOFA_LIGHT, INK, 6)
    for cx in (292, 734):
        cv.circle(cx, 466, 11, SOFA_DARK)
        cv.circle(cx, 466, 11, SOFA_DARK)
        cv.arc(cx, 466, 52, 66, math.radians(200), math.radians(340),
               SOFA, 5)
    # the middle back cushion: burst open, stuffing spilling out
    shape(cv, [(420, 360), (452, 330), (574, 330), (606, 360),
               (598, 470), (556, 420), (512, 486), (466, 416),
               (428, 472)], SOFA_DARK, INK, 6)
    drift(cv, 512, 452, 210, seed=41, rows=2)
    # seat base
    shape(cv, [(120, 612), (904, 612), (920, 796), (104, 796)],
          SOFA_DARK, INK, 8)
    cv.line([(140, 752), (884, 752)], SOFA_DEEP, 6)
    # surviving seat cushions left and right of the crater
    shape(cv, [(158, 606), (398, 606), (412, 692), (146, 692)],
          SOFA_LIGHT, INK, 6)
    shape(cv, [(626, 606), (866, 606), (878, 692), (612, 692)],
          SOFA_LIGHT, INK, 6)
    # arms, big and round, with fluff settled on top
    shape(cv, [(96, 470), (150, 424), (232, 424), (258, 470),
               (252, 800), (112, 800)], SOFA, INK, 8)
    shape(cv, [(766, 470), (792, 424), (874, 424), (928, 470),
               (912, 800), (772, 800)], SOFA, INK, 8)
    cv.arc(178, 560, 52, 104, math.radians(95), math.radians(265),
           SOFA_LIGHT, 7)
    cv.arc(846, 560, 52, 104, math.radians(-85), math.radians(85),
           SOFA_LIGHT, 7)
    # rolled arm tops, lighter, so the arms read as arms
    cv.ellipse(178, 452, 72, 34, SOFA_LIGHT)
    cv.arc(178, 452, 72, 34, math.radians(5), math.radians(175), INK, 6)
    cv.ellipse(846, 452, 72, 34, SOFA_LIGHT)
    cv.arc(846, 452, 72, 34, math.radians(5), math.radians(175), INK, 6)
    puff(cv, 182, 428, 44, seed=7)
    puff(cv, 848, 424, 50, seed=8)
    puff(cv, 262, 640, 40, seed=9)
    puff(cv, 768, 648, 42, seed=10)


def torn_cushion(cv):
    """The exploded centre cushion: peeled fabric flaps, dashed seam,
    one escaped spring. Drawn around where the dog will sit."""
    # left flap, curled back
    shape(cv, [(330, 668), (398, 596), (452, 622), (420, 676),
               (452, 716), (384, 736), (332, 716)], SOFA, INK, 7)
    shape(cv, [(356, 668), (404, 622), (430, 640), (402, 682),
               (424, 706), (378, 714), (352, 698)], CUSHION_IN, INK, 5)
    # right flap
    shape(cv, [(694, 668), (626, 596), (572, 622), (604, 676),
               (572, 716), (640, 736), (692, 716)], SOFA, INK, 7)
    shape(cv, [(668, 668), (620, 622), (594, 640), (622, 682),
               (600, 706), (646, 714), (672, 698)], CUSHION_IN, INK, 5)
    # dashed stitching along the burst seams
    for i in range(6):
        t = i / 5
        x = 356 + 76 * t
        y = 650 - 26 * math.sin(t * math.pi)
        cv.line([(x, y), (x + 13, y - 4)], (250, 240, 214), 5)
        x2 = 668 - 76 * t
        cv.line([(x2, y), (x2 - 13, y - 4)], (250, 240, 214), 5)
    # an escaped spring, boinging out on the left
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((318 - 66 * t + 17 * math.sin(t * math.pi * 7),
                    636 - 92 * t))
    cv.line(pts, (120, 128, 140), 6)
    cv.circle(252, 540, 10, (120, 128, 140))
    cv.circle(252, 540, 10, INK)
    cv.circle(252, 540, 5, (190, 198, 208))


def dog(cv):
    # tail, curled up on the right with a plume of fluff on the tip
    shape(cv, [(648, 742), (748, 716), (792, 626), (758, 560),
               (706, 596), (724, 668), (664, 696)], GOLD_DARK, INK, 7)
    puff(cv, 758, 566, 40, seed=21)
    # haunches splayed either side, planted in the wreckage
    blob(cv, 356, 748, 104, 88, GOLD, INK, 7, wobble=0.05, seed=3)
    blob(cv, 668, 748, 104, 88, GOLD, INK, 7, wobble=0.05, seed=4)
    # body: proud, upright, chest out
    shape(cv, [(388, 520), (444, 442), (580, 442), (636, 520),
               (664, 700), (620, 816), (404, 816), (360, 700)],
          GOLD, INK, 8)
    # cream chest bib with a zigzag fur edge
    chest = [(512, 492), (566, 548), (548, 612), (574, 664),
             (540, 726), (512, 776), (484, 726), (450, 664),
             (476, 612), (458, 548)]
    cv.poly(smooth_closed(chest, 4), CREAM)
    # shoulder shading and fur strokes
    cv.arc(428, 640, 44, 118, math.radians(100), math.radians(250),
           GOLD_DARK, 6)
    cv.arc(596, 640, 44, 118, math.radians(-70), math.radians(80),
           GOLD_DARK, 6)
    rng = random.Random(99)
    for _ in range(26):
        x = rng.uniform(404, 620)
        y = rng.uniform(540, 780)
        if abs(x - 512) < 58 and y < 760:
            continue
        cv.line([(x, y), (x + rng.uniform(-6, 6), y + 22)], GOLD_DARK, 3.6)
    # front legs: straight, formal, paws together like a statue
    for cx in (452, 572):
        shape(cv, [(cx - 34, 648), (cx + 34, 648), (cx + 30, 836),
                   (cx - 30, 836)], GOLD_LIGHT, INK, 7)
        cv.ellipse(cx, 844, 46, 26, GOLD_LIGHT)
        cv.arc(cx, 844, 46, 26, math.radians(8), math.radians(172),
               INK, 6)
        for dx in (-18, 0, 18):
            cv.line([(cx + dx, 826), (cx + dx, 850)], GOLD_DEEP, 4.5)
    # hind paws poking out of the fluff at the sides
    for cx, flip in ((322, -1), (702, 1)):
        cv.ellipse(cx, 834, 58, 28, GOLD_LIGHT, rot=flip * 0.16)
        cv.arc(cx, 834, 58, 28, math.radians(10), math.radians(170),
               INK, 6)
        for dx in (-26, 0, 26):
            cv.line([(cx + dx, 818), (cx + dx, 842)], GOLD_DEEP, 4.5)

    # --- head: chin up, gaze elsewhere, conscience clear ---
    # ears first: broad, wavy, ending at the jaw like a retriever's
    shape(cv, [(414, 256), (336, 296), (320, 414), (346, 496),
               (398, 504), (436, 452), (446, 340)],
          GOLD_DARK, INK, 7)
    shape(cv, [(610, 256), (688, 296), (704, 414), (678, 496),
               (626, 504), (588, 452), (578, 340)],
          GOLD_DARK, INK, 7)
    for base_x, flip in ((382, -1), (642, 1)):
        for i in range(5):
            x = base_x + flip * i * 10
            cv.line([(x, 330 + i * 8), (x + flip * 8, 472)], GOLD_DEEP, 4)
    # skull: broad and blocky, held high
    blob(cv, 512, 352, 158, 134, GOLD, INK, 8, wobble=0.03, seed=5)
    # forehead highlight and cheek ruffs
    cv.arc(512, 300, 104, 76, math.radians(205), math.radians(335),
           GOLD_LIGHT, 9)
    for cx, flip in ((392, -1), (632, 1)):
        for i in range(3):
            cv.line([(cx, 420 + i * 26),
                     (cx + flip * 30, 446 + i * 26)], GOLD_DARK, 5)
    # muzzle, cream, held high
    blob(cv, 512, 436, 86, 62, CREAM, INK, 6, wobble=0.02, seed=6)
    # nose
    blob(cv, 512, 398, 40, 27, NOSE, INK, 5, wobble=0.03, seed=7)
    cv.ellipse(496, 388, 13, 7, (120, 112, 116), rot=-0.4)
    # the mouth: one flat, unimpressed line, tiny smirk at the end
    cv.line([(512, 424), (512, 452)], INK, 5.5)
    cv.line([(452, 458), (540, 456), (566, 446)], INK, 6.5)
    # whisker dots
    for dx in (-44, -28, 28, 44):
        cv.circle(512 + dx, 438, 3.4, GOLD_DEEP)
    # eyes: whites with pupils slid hard to the left, looking at
    # absolutely nothing in particular
    for cx in (452, 572):
        cv.ellipse(cx, 342, 30, 34, WHITE)
        cv.arc(cx, 342, 30, 34, 0, 2 * math.pi, INK, 5.5)
        cv.circle(cx - 19, 334, 13, NOSE)
        cv.circle(cx - 23, 329, 4.4, WHITE)
        # heavy upper lid: serene, unbothered
        cv.arc(cx, 328, 31, 30, math.radians(195), math.radians(345),
               INK, 9)
    # one brow raised in innocence, the other flat with contempt
    cv.arc(452, 292, 42, 22, math.radians(200), math.radians(330),
           GOLD_DEEP, 9)
    cv.line([(534, 302), (610, 294)], GOLD_DEEP, 9)
    # blush of pure innocence
    cv.ellipse(404, 420, 26, 14, PINK, rot=0.25)
    cv.ellipse(620, 420, 26, 14, PINK, rot=-0.25)
    # a tuft of stuffing worn like a hat, unacknowledged
    puff(cv, 438, 238, 46, seed=33)
    puff(cv, 668, 392, 28, seed=34)
    # and one piece stuck to the nose. What piece?
    puff(cv, 548, 386, 22, seed=35)


def torn_flaps_front(cv):
    """Peeled-back cushion fabric either side of the dog, drawn in
    front of the seat so the burst seam reads at a glance."""
    # jagged, unsmoothed: ripped fabric, not a rounded blob
    for pts in (
            [(246, 724), (292, 626), (330, 668), (368, 620), (380, 690),
             (344, 712), (386, 748), (310, 764), (262, 748)],
            [(778, 724), (732, 626), (694, 668), (656, 620), (644, 690),
             (680, 712), (638, 748), (714, 764), (762, 748)]):
        cv.poly(pts, SOFA)
        cv.line(pts + [pts[0]], INK, 7)
    for pts in (
            [(276, 714), (306, 656), (330, 686), (356, 652), (358, 694),
             (330, 712), (356, 734), (308, 740)],
            [(748, 714), (718, 656), (694, 686), (668, 652), (666, 694),
             (694, 712), (668, 734), (716, 740)]):
        cv.poly(pts, CUSHION_IN)
        cv.line(pts + [pts[0]], INK, 4.5)
    for i in range(5):
        t = i / 4
        cv.line([(292 + 52 * t, 676 - 18 * t),
                 (304 + 52 * t, 668 - 18 * t)], (250, 240, 214), 5)
        cv.line([(732 - 52 * t, 676 - 18 * t),
                 (720 - 52 * t, 668 - 18 * t)], (250, 240, 214), 5)


def paws_on_fluff(cv):
    """Front paws planted formally on top of the stuffing."""
    for cx in (452, 572):
        cv.ellipse(cx, 848, 48, 34, GOLD_LIGHT)
        cv.arc(cx, 848, 48, 34, math.radians(4), math.radians(176),
               INK, 6)
        for dx in (-22, 0, 22):
            cv.arc(cx + dx, 856, 11, 13, math.radians(200),
                   math.radians(340), GOLD_DEEP, 4.5)
        puff(cv, cx - 34, 876, 24, seed=cx)
    for cx in (308, 716):
        cv.ellipse(cx, 852, 54, 32, GOLD_LIGHT)
        cv.arc(cx, 852, 54, 32, math.radians(6), math.radians(174),
               INK, 6)
        for dx in (-26, 0, 26):
            cv.arc(cx + dx, 860, 12, 13, math.radians(200),
                   math.radians(340), GOLD_DEEP, 4.5)
        puff(cv, cx + 38, 878, 24, seed=cx + 5)


def fluff_everywhere(cv):
    torn_flaps_front(cv)
    # the crater the dog is enthroned in: a banked ring at its base,
    # low enough that legs, paws and the torn flaps stay visible
    drift(cv, 512, 856, 560, seed=51, rows=2)
    drift(cv, 252, 824, 240, seed=52, rows=1)
    drift(cv, 776, 828, 240, seed=53, rows=1)
    puff(cv, 352, 796, 40, seed=59)
    puff(cv, 676, 792, 42, seed=60)
    # spilled across the rug and floor, with rug showing between
    drift(cv, 268, 940, 300, seed=54, rows=1)
    drift(cv, 748, 944, 310, seed=55, rows=1)
    puff(cv, 512, 958, 40, seed=56)
    puff(cv, 118, 908, 34, seed=57)
    puff(cv, 910, 900, 38, seed=58)
    paws_on_fluff(cv)
    # one torn scrap of cushion fabric on the rug, still leaking fluff
    shape(cv, [(150, 952), (214, 928), (248, 962), (196, 986),
               (152, 978)], SOFA, INK, 6)
    puff(cv, 206, 946, 26, seed=61)
    # airborne: still settling, with little motion arcs
    airborne = [(150, 356, 32), (352, 150, 28), (452, 92, 24),
                (896, 392, 30), (128, 552, 27), (904, 586, 25),
                (262, 470, 24), (770, 500, 26)]
    for i, (x, y, r) in enumerate(airborne):
        cv.arc(x - r - 16, y + 6, 20, 30, math.radians(-60),
               math.radians(70), FLUFF_LINE, 4.5)
        puff(cv, x, y, r, seed=70 + i)
    # loose wisps drifting down
    rng = random.Random(1234)
    for _ in range(22):
        x = rng.uniform(60, 964)
        y = rng.uniform(70, 940)
        if 360 < x < 664 and 210 < y < 880:
            continue
        r = rng.uniform(5, 11)
        cv.circle(x, y, r + 2.4, INK)
        cv.circle(x, y, r, FLUFF)


def speech(cv):
    # bubble top-right, tail pointing back at the accused
    bubble = [(586, 72), (668, 42), (918, 42), (978, 86), (978, 192),
              (918, 232), (664, 232), (592, 196)]
    shape(cv, bubble, WHITE, INK, 7)
    cv.poly([(646, 220), (614, 424), (716, 234)], WHITE)
    cv.line([(646, 220), (614, 424)], INK, 6)
    cv.line([(614, 424), (716, 234)], INK, 6)
    draw_text(cv, "It was like that", 782, 78, 36)
    draw_text(cv, "when I got here.", 782, 146, 36)


def border(cv):
    pts = [(26, 26), (998, 26), (998, 998), (26, 998)]
    cv.line(pts + [pts[0]], INK, 10)


def render():
    cv = Canvas()
    room(cv)
    sofa(cv)
    torn_cushion(cv)
    dog(cv)
    fluff_everywhere(cv)
    speech(cv)
    border(cv)
    return cv


def downsample(cv):
    """2x2 box average from the supersampled buffer to 1024x1024."""
    src = cv.px
    out = bytearray(SIZE * SIZE * 3)
    row = W * 3
    for y in range(SIZE):
        top = (2 * y) * row
        bot = top + row
        dst = y * SIZE * 3
        for x in range(SIZE):
            s = top + x * 6
            d = dst + x * 3
            out[d] = (src[s] + src[s + 3] + src[s + row]
                      + src[s + row + 3] + 2) >> 2
            out[d + 1] = (src[s + 1] + src[s + 4] + src[s + row + 1]
                          + src[s + row + 4] + 2) >> 2
            out[d + 2] = (src[s + 2] + src[s + 5] + src[s + row + 2]
                          + src[s + row + 5] + 2) >> 2
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, downsample(render()))
    assert 0 < size <= 1048576, size
    print(f"wrote {path}: {SIZE}x{SIZE} PNG, {size} bytes")


if __name__ == "__main__":
    main()

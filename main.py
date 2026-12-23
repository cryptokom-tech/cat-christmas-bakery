"""Cat Secretly Running a Christmas Bakery -- make.fun picture entry.

Draws one original picture with pure Python stdlib (no PIL, no numpy, no
network) and writes it to /output/entry.png (1024x1024, ~42 KB).

The gag: an orange tabby in a chef hat and apron is caught running the
Christmas bakery while the humans are out -- one paw on the rolling pin,
the other pressed to its lips in a "shh", flour on its whiskers -- under
a pinned note that reads "GONE 5 MIN / DO NOT LET / THE CAT BAKE!".
Behind it: a glowing oven, a snowy night window, a wreath, string lights,
gingerbread men, mince pies and a garland.

Run: python3 -P -s main.py   (grader: Python 3.13; tested on 3.12)
"""
import math, os, struct, zlib

W = H = 1024

# ---------- palette ----------
WALL_T   = (96, 44, 30)     # warm terracotta wall, top
WALL_B   = (228, 178, 128)  # warm wall near counter
WOOD     = (146, 96, 52)    # counter top / beams
WOOD_D   = (112, 70, 36)    # counter front / dark wood
WOOD_L   = (178, 128, 76)   # light wood
FLOOR    = (170, 118, 66)
FLOOR_D  = (140, 94, 50)
FUR      = (232, 134, 46)   # orange tabby
FUR_D    = (198, 100, 26)
BELLY    = (250, 222, 172)
CREAM    = (250, 238, 205)
PINK     = (244, 150, 150)
DARK     = (58, 38, 24)
GOLD     = (245, 197, 66)
WHITE    = (255, 255, 255)
SNOW     = (235, 242, 252)
NIGHT    = (28, 42, 88)
GREEN    = (46, 110, 58)
GREEN_D  = (30, 80, 40)
RED      = (196, 44, 36)
RED_D    = (150, 30, 26)
OVEN     = (64, 52, 46)
OVEN_D   = (44, 36, 32)
GLOW     = (255, 150, 40)
GLOW_L   = (255, 205, 110)
GINGER   = (164, 102, 48)
ICING    = (255, 250, 235)
DOUGH    = (242, 222, 180)
FLOUR    = (250, 248, 240)
APRON    = (240, 244, 248)
APRON_B  = (70, 110, 160)
HOLLY    = (200, 40, 32)


class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def hline(self, x0, x1, y, c):
        y = int(y)
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0)); x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0), int(y1) + 1):
            self.hline(x0, x1, y, c)

    def vgrad(self, y0, y1, c0, c1):
        for y in range(int(y0), int(y1) + 1):
            t = (y - y0) / max(1.0, (y1 - y0))
            c = tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))
            self.hline(0, self.w - 1, y, c)

    def circle(self, cx, cy, r, c):
        r = int(r)
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.hline(cx - dx, cx + dx, cy + dy, c)

    def ellipse(self, cx, cy, rx, ry, c):
        rx, ry = int(rx), int(ry)
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            if t <= 0:
                continue
            dx = int(rx * math.sqrt(t))
            self.hline(cx - dx, cx + dx, cy + dy, c)

    def ring(self, cx, cy, r, th, c):
        r = int(r)
        for dy in range(-r, r + 1):
            outer = int(math.sqrt(max(0, r * r - dy * dy)))
            ri = r - th
            inner = int(math.sqrt(max(0, ri * ri - dy * dy))) if abs(dy) < ri else 0
            self.hline(cx - outer, cx - inner, cy + dy, c)
            self.hline(cx + inner, cx + outer, cy + dy, c)

    def ering(self, cx, cy, rx, ry, th, c):
        rx, ry = int(rx), int(ry)
        for dy in range(-ry, ry + 1):
            t = 1.0 - (dy * dy) / float(ry * ry)
            if t <= 0:
                continue
            outer = int(rx * math.sqrt(t))
            rxi, ryi = rx - th, ry - th
            if abs(dy) < ryi:
                ti = 1.0 - (dy * dy) / float(ryi * ryi)
                inner = int(rxi * math.sqrt(max(0.0, ti)))
            else:
                inner = 0
            self.hline(cx - outer, cx - inner, cy + dy, c)
            self.hline(cx + inner, cx + outer, cy + dy, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        ymin, ymax = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(xs[i], xs[i + 1], y, c)

    def thick_line(self, x0, y0, x1, y1, w, c):
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        steps = max(1, int(dist / max(1.0, w * 0.4)))
        r = w / 2.0
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + dx * t, y0 + dy * t, r, c)

    def arc(self, cx, cy, r, a0, a1, w, c):
        steps = max(4, int(abs(a1 - a0) * r / max(1.0, w * 0.5)))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], p[0], p[1], w, c)
            prev = p

    def rrect(self, x0, y0, x1, y1, r, c):
        r = min(int(r), (int(x1) - int(x0)) // 2, (int(y1) - int(y0)) // 2)
        self.rect(x0 + r, y0, x1 - r, y1, c)
        self.rect(x0, y0 + r, x1, y1 - r, c)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, c)

    def glow(self, cx, cy, r, c0, c1, steps=5):
        """Soft radial glow: layered ellipses, c0 centre -> c1 edge."""
        for i in range(steps, 0, -1):
            t = i / steps
            c = tuple(int(c1[k] + (c0[k] - c1[k]) * (1 - t)) for k in range(3))
            self.ellipse(cx, cy, r * t, r * t * 0.8, c)

    def star(self, cx, cy, r, c):
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        self.poly(pts, c)

    def flake(self, cx, cy, r, c):
        for k in range(6):
            a = k * math.pi / 3
            self.thick_line(cx - r * math.cos(a), cy - r * math.sin(a),
                            cx + r * math.cos(a), cy + r * math.sin(a), 3, c)
        self.circle(cx, cy, max(2, r // 4), c)


def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


# ---------- 5x7 bitmap font (hand-designed capitals + digits) ----------
def _g(*rows):
    return rows

FONT = {
    'A': _g(".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': _g("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': _g(".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': _g("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': _g("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': _g("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': _g(".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': _g("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': _g(".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'J': _g("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': _g("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': _g("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': _g("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': _g("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    'O': _g(".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': _g("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': _g(".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': _g("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': _g(".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': _g("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': _g("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': _g("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': _g("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': _g("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    'Y': _g("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': _g("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': _g(".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    '1': _g("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': _g(".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': _g("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': _g("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': _g("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': _g(".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': _g("#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."),
    '8': _g(".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': _g(".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    '-': _g(".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '!': _g("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '.': _g(".....", ".....", ".....", ".....", ".....", ".....", "..#.."),
    ':': _g(".....", "..#..", ".....", ".....", ".....", "..#..", "....."),
    "'": _g("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
    ' ': _g(".....", ".....", ".....", ".....", ".....", ".....", "....."),
}


def text_w(s, sc):
    return len(s) * 6 * sc - sc


def draw_text(cv, x, y, s, sc, color):
    """Draw string s with top-left at (x,y); sc = pixel scale."""
    cx = x
    for ch in s.upper():
        g = FONT.get(ch, FONT[' '])
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == '#':
                    cv.rect(cx + c * sc, y + r * sc,
                            cx + c * sc + sc - 1, y + r * sc + sc - 1, color)
        cx += 6 * sc


def text_center(cv, cx, y, s, sc, color):
    draw_text(cv, cx - text_w(s, sc) // 2, y, s, sc, color)


# ---------- bakery helpers ----------
def bakery_room(cv, counter_y=700):
    cv.vgrad(0, counter_y, WALL_T, WALL_B)
    cv.rect(0, counter_y, W, H, FLOOR)
    for y in (790, 870, 950):
        cv.hline(0, W, y, FLOOR_D)
    # wooden beam across the top
    cv.rect(0, 0, W, 46, WOOD_D)
    cv.rect(0, 46, W, 54, WOOD)
    # baseboard
    cv.rect(0, counter_y - 14, W, counter_y, (200, 160, 105))


def string_lights(cv, y0=70, sag=55):
    """Draped lights across the top, below the beam."""
    n = 15
    xs = [i * (W // (n - 1)) for i in range(n)]
    cols = [RED, GOLD, (80, 180, 90), (90, 140, 240), (240, 120, 180)]
    pts = []
    for x in xs:
        t = x / W
        y = y0 + sag * 4 * t * (1 - t)
        pts.append((x, y))
    for i in range(len(pts) - 1):
        cv.thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 4, DARK)
    for i, (x, y) in enumerate(pts):
        c = cols[i % len(cols)]
        cv.glow(x, y + 14, 26, c, WALL_B, steps=3)
        cv.circle(x, y + 14, 9, c)
        cv.circle(x - 3, y + 11, 3, WHITE)


def snowy_window(cv, x0=70, y0=110, x1=330, y1=380):
    cv.rect(x0 - 12, y0 - 12, x1 + 12, y1 + 12, WOOD_D)
    cv.rect(x0, y0, x1, y1, NIGHT)
    # moon + stars
    cv.circle(x1 - 55, y0 + 55, 26, (250, 240, 200))
    cv.circle(x1 - 64, y0 + 48, 22, NIGHT)
    for sx, sy in ((x0 + 45, y0 + 45), (x0 + 120, y0 + 90), (x0 + 200, y0 + 40),
                   (x0 + 70, y0 + 150), (x0 + 180, y0 + 140)):
        cv.star(sx, sy, 6, (255, 245, 200))
    # snowy rooftops at the bottom of the window
    cv.poly([(x0, y1), (x0, y1 - 55), (x0 + 70, y1 - 90), (x0 + 130, y1 - 50),
             (x0 + 190, y1 - 95), (x1, y1 - 45), (x1, y1)], SNOW)
    # falling snowflakes
    for fx, fy, fr in ((x0 + 60, y0 + 200, 7), (x0 + 150, y0 + 120, 6),
                       (x0 + 220, y0 + 210, 8), (x0 + 110, y0 + 260, 5),
                       (x0 + 200, y0 + 60, 5), (x0 + 40, y0 + 90, 6)):
        cv.flake(fx, fy, fr, WHITE)
    # frame cross + sill
    cv.rect((x0 + x1) // 2 - 7, y0, (x0 + x1) // 2 + 7, y1, WOOD_D)
    cv.rect(x0, (y0 + y1) // 2 - 7, x1, (y0 + y1) // 2 + 7, WOOD_D)
    cv.rect(x0 - 22, y1, x1 + 22, y1 + 18, WOOD)
    cv.ellipse((x0 + x1) // 2, y1 + 6, 120, 10, SNOW)
    # frost corners
    cv.ellipse(x0 + 18, y0 + 18, 30, 16, (220, 235, 250))
    cv.ellipse(x1 - 18, y0 + 18, 30, 16, (220, 235, 250))


def wreath(cv, cx, cy, r=95):
    cv.glow(cx, cy, r + 40, (120, 60, 40), WALL_B, steps=4)
    for i in range(26):
        a = i * math.pi * 2 / 26
        lx, ly = cx + int((r - 8) * math.cos(a)), cy + int((r - 8) * math.sin(a))
        cv.circle(lx, ly, 26, GREEN if i % 2 == 0 else GREEN_D)
    cv.ring(cx, cy, r - 30, 26, GREEN_D)
    for i in range(12):
        a = i * math.pi * 2 / 12 + 0.3
        bx, by = cx + int(r * math.cos(a)), cy + int(r * math.sin(a))
        cv.circle(bx, by, 10, HOLLY)
        cv.circle(bx - 3, by - 3, 3, (255, 120, 110))
    # red bow at the bottom
    cv.poly([(cx - 52, cy + r - 18), (cx, cy + r - 55), (cx + 52, cy + r - 18),
             (cx, cy + r + 12)], RED)
    cv.circle(cx, cy + r - 20, 14, RED_D)


def oven(cv, x0=710, y0=420, x1=1000, y1=700):
    # warm glow behind the oven
    cv.glow((x0 + x1) // 2, (y0 + y1) // 2, 260, (255, 170, 70), WALL_B, steps=5)
    # chimney pipe up to the beam
    cv.rect(x0 + 90, 54, x0 + 150, y0, OVEN_D)
    cv.rect(x0 + 78, 54, x0 + 162, 78, OVEN)
    # body
    cv.rrect(x0, y0, x1, y1, 18, OVEN)
    cv.rrect(x0 + 12, y0 + 12, x1 - 12, y1 - 12, 12, (78, 64, 56))
    # oven door window: fire inside
    wx0, wy0, wx1, wy1 = x0 + 55, y0 + 90, x1 - 55, y0 + 210
    cv.rrect(wx0, wy0, wx1, wy1, 10, OVEN_D)
    cv.rect(wx0 + 8, wy0 + 8, wx1 - 8, wy1 - 8, (255, 120, 30))
    # flat fire bed at the bottom of the window
    cv.ellipse((wx0 + wx1) // 2, wy1 - 14, 92, 22, (255, 170, 50))
    cv.ellipse((wx0 + wx1) // 2, wy1 - 8, 70, 14, GLOW_L)
    # flame tongues: teardrops, not triangles
    for fx, fh in ((wx0 + 35, 72), (wx0 + 90, 92), (wx0 + 145, 66)):
        cv.ellipse(fx + 18, wy1 - 22 - fh // 2, 20, fh // 2, (255, 90, 20))
        cv.poly([(fx, wy1 - 22), (fx + 18, wy1 - 22 - fh),
                 (fx + 36, wy1 - 22)], (255, 90, 20))
        cv.ellipse(fx + 18, wy1 - 22 - fh // 3, 10, fh // 4, GLOW_L)
    # door handle + knobs
    cv.rrect(x0 + 40, y0 + 52, x1 - 40, y0 + 74, 10, (200, 190, 170))
    for kx in (x0 + 70, x0 + 140, x1 - 140, x1 - 70):
        cv.circle(kx, y1 - 55, 16, (200, 190, 170))
        cv.circle(kx, y1 - 55, 7, OVEN_D)
    # legs
    cv.rect(x0 + 30, y1, x0 + 70, y1 + 22, OVEN_D)
    cv.rect(x1 - 70, y1, x1 - 30, y1 + 22, OVEN_D)


def counter(cv, y0=700, y1=920):
    cv.rect(0, y0, W, y0 + 26, WOOD_L)
    cv.rect(0, y0 + 26, W, y1, WOOD_D)
    # plank lines on the front
    for x in range(90, W, 110):
        for y in range(y0 + 30, y1):
            cv.set(x, y, (96, 60, 30))
    # garland along the front edge
    for i in range(9):
        gx = 55 + i * 112
        cv.arc(gx + 56, y0 + 34, 56, math.radians(10), math.radians(170), 14, GREEN)
        cv.circle(gx + 56, y0 + 78, 9, HOLLY)
        cv.circle(gx + 8, y0 + 40, 7, GOLD)
        cv.circle(gx + 104, y0 + 40, 7, GOLD)


def flour_puff(cv, x, y, r=26):
    cv.circle(x, y, r, FLOUR)
    cv.circle(x - r // 2, y + 6, r // 2, FLOUR)
    cv.circle(x + r // 2, y + 4, r // 2, FLOUR)
    cv.circle(x, y - r // 2, r // 3, WHITE)


def dough(cv, x, y, rx=95, ry=34):
    cv.ellipse(x, y, rx, ry, DOUGH)
    cv.ellipse(x - 18, y - 8, rx - 30, ry - 12, (248, 232, 198))
    cv.ellipse(x + 30, y - 4, 26, 10, FLOUR)


def rolling_pin(cv, x0, y0, x1, y1):
    cv.thick_line(x0, y0, x1, y1, 26, (196, 148, 92))
    cv.thick_line(x0, y0, x1, y1, 14, (214, 168, 108))
    cv.circle(x0, y0, 12, WOOD_D)
    cv.circle(x1, y1, 12, WOOD_D)


def mixing_bowl(cv, x, y, r=62):
    cv.ellipse(x, y, r, int(r * 0.62), (210, 60, 50))
    cv.ellipse(x, y - 6, r - 6, int(r * 0.5), (232, 80, 66))
    cv.ellipse(x, y - 8, r - 16, int(r * 0.38), (250, 225, 190))  # batter
    cv.ring(x, y, r, 8, (170, 40, 32))


def mince_pie(cv, x, y, r=26):
    cv.ellipse(x, y, r, r // 2 + 6, (196, 140, 60))
    cv.ellipse(x, y - 4, r - 4, r // 2, (222, 168, 88))
    cv.thick_line(x - r + 6, y - 2, x + r - 6, y - 10, 5, (150, 100, 40))
    cv.thick_line(x - r + 6, y - 10, x + r - 6, y - 2, 5, (150, 100, 40))
    cv.circle(x, y - 12, 5, HOLLY)


def pie_tray(cv, x0, y0, x1, y1, n=6):
    cv.rrect(x0, y0, x1, y1, 10, (120, 120, 125))
    cv.rrect(x0 + 6, y0 + 6, x1 - 6, y1 - 6, 8, (150, 150, 155))
    step = (x1 - x0 - 40) / max(1, n - 1)
    for i in range(n):
        mince_pie(cv, int(x0 + 28 + i * step), (y0 + y1) // 2 + 4, 24)


def gingerbread(cv, x, y, s=1.0, face=True):
    """Standing gingerbread man, y = feet."""
    # legs
    cv.thick_line(x - 12 * s, y - 52 * s, x - 22 * s, y - 6 * s, 20 * s, GINGER)
    cv.thick_line(x + 12 * s, y - 52 * s, x + 22 * s, y - 6 * s, 20 * s, GINGER)
    # arms
    cv.thick_line(x - 8 * s, y - 88 * s, x - 48 * s, y - 62 * s, 18 * s, GINGER)
    cv.thick_line(x + 8 * s, y - 88 * s, x + 48 * s, y - 62 * s, 18 * s, GINGER)
    # body + head
    cv.ellipse(x, y - 78 * s, 30 * s, 34 * s, GINGER)
    cv.circle(x, y - 128 * s, 30 * s, GINGER)
    # icing
    cv.ering(x, y - 128 * s, 24 * s, 24 * s, 5, ICING)
    for dx, dy in ((-20, -58), (20, -58), (0, -78), (-8, -40), (8, -40)):
        cv.circle(x + dx * s, y + dy * s, 4 * s, ICING)
    cv.circle(x - 26 * s, y - 108 * s, 5 * s, HOLLY)
    cv.circle(x + 26 * s, y - 108 * s, 5 * s, HOLLY)
    if face:
        cv.circle(x - 10 * s, y - 134 * s, 3.5 * s, DARK)
        cv.circle(x + 10 * s, y - 134 * s, 3.5 * s, DARK)
        cv.arc(x, y - 126 * s, 12 * s, math.radians(20), math.radians(160), 4 * s, DARK)


def flour_sack(cv, x, y, w=110, h=130):
    cv.poly([(x - w // 2, y), (x - w // 2 + 12, y - h), (x + w // 2 - 12, y - h),
             (x + w // 2, y)], (232, 220, 190))
    cv.poly([(x - w // 2 + 12, y - h), (x - 8, y - h - 26), (x + 8, y - h - 26),
             (x + w // 2 - 12, y - h)], (220, 206, 172))
    cv.thick_line(x - 14, y - h - 8, x + 14, y - h - 8, 10, (180, 160, 130))
    draw_text(cv, x - text_w("FLOUR", 3) // 2, y - h + 34, "FLOUR", 3, (120, 90, 50))


def note(cv, x0, y0, lines, sc=3, pin=True):
    """Pinned paper note with hand-lettered lines."""
    w = max(text_w(ln, sc) for ln in lines) + 44
    h = len(lines) * (7 * sc + 12) + 30
    x1, y1 = x0 + w, y0 + h
    # shadow + paper
    cv.rrect(x0 + 8, y0 + 8, x1 + 8, y1 + 8, 6, (120, 90, 60))
    cv.rrect(x0, y0, x1, y1, 6, (252, 244, 214))
    cv.ering((x0 + x1) // 2, (y0 + y1) // 2, (w // 2) - 4, (h // 2) - 4, 2,
             (220, 200, 160))
    y = y0 + 16
    for ln in lines:
        text_center(cv, (x0 + x1) // 2, y, ln, sc, (90, 40, 26))
        y += 7 * sc + 12
    if pin:
        cv.circle((x0 + x1) // 2, y0 + 6, 9, RED)
        cv.circle((x0 + x1) // 2 - 2, y0 + 3, 3, (255, 140, 130))
    return x1, y1


def pawprint(cv, cx, cy, s, c):
    cv.ellipse(cx, cy + 6 * s, 13 * s, 10 * s, c)
    for dx in (-14, 0, 14):
        cv.circle(cx + dx * s, cy - 8 * s, 5 * s, c)


# ---------- the baker cat ----------
def baker_cat(cv, cx, cy, s=1.0, glance=-1):
    """Cat standing behind the counter. cx,cy = head centre. s = scale.
    glance: -1 looks left (toward the door), +1 right. Draws body + head;
    the counter is painted over its lower half, arms are drawn after it."""
    # body behind the counter (chest + apron show above counter top)
    cv.ellipse(cx, cy + 210 * s, 165 * s, 150 * s, FUR)
    # apron: trapezoid bib, narrow at the neck, wide at the counter
    cv.poly([(cx - 68 * s, cy + 148 * s), (cx + 68 * s, cy + 148 * s),
             (cx + 112 * s, cy + 300 * s), (cx - 112 * s, cy + 300 * s)], APRON)
    for dx in (-45, 45):
        cv.circle(cx + dx * s, cy + 245 * s, 9 * s, APRON_B)
    cv.thick_line(cx - 62 * s, cy + 150 * s, cx - 92 * s, cy + 108 * s, 10 * s, APRON_B)
    cv.thick_line(cx + 62 * s, cy + 150 * s, cx + 92 * s, cy + 108 * s, 10 * s, APRON_B)
    # back stripes
    for dx, dy in ((-95, 150), (-70, 190), (-110, 230)):
        cv.thick_line(cx + dx * s, cy + dy * s, cx + (dx + 50) * s,
                      cy + (dy + 10) * s, 11 * s, FUR_D)
    # tail curling up behind the body, right side
    pts = []
    for i in range(21):
        t = i / 20.0
        x = cx + 165 * s - t * 30 * s + math.sin(t * math.pi) * 55 * s
        y = cy + 300 * s - t * 150 * s
        pts.append((x, y))
    for i in range(len(pts) - 1):
        cv.thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 30 * s, FUR)
    cv.circle(pts[-1][0], pts[-1][1], 15 * s, FUR_D)
    # ears
    hx, hy, hr = cx, cy, 118 * s
    cv.poly([(hx - 96 * s, hy - 78 * s), (hx - 62 * s, hy - 158 * s),
             (hx - 22 * s, hy - 88 * s)], FUR)
    cv.poly([(hx + 22 * s, hy - 88 * s), (hx + 62 * s, hy - 158 * s),
             (hx + 96 * s, hy - 78 * s)], FUR)
    cv.poly([(hx - 82 * s, hy - 88 * s), (hx - 62 * s, hy - 128 * s),
             (hx - 38 * s, hy - 84 * s)], PINK)
    cv.poly([(hx + 38 * s, hy - 84 * s), (hx + 62 * s, hy - 128 * s),
             (hx + 82 * s, hy - 88 * s)], PINK)
    # head
    cv.circle(hx, hy, hr, FUR)
    # forehead stripes
    for dx in (-44, 0, 44):
        cv.thick_line(hx + dx * s - 12 * s, hy - 104 * s, hx + dx * s + 12 * s,
                      hy - 96 * s, 10 * s, FUR_D)
    # muzzle
    cv.ellipse(hx, hy + 52 * s, 68 * s, 44 * s, BELLY)
    cv.poly([(hx - 16 * s, hy + 32 * s), (hx + 16 * s, hy + 32 * s),
             (hx, hy + 52 * s)], PINK)
    cv.arc(hx, hy + 52 * s, 22 * s, math.radians(20), math.radians(160), 6 * s, DARK)
    # wide caught-in-the-act eyes, pupils glancing sideways
    for ex in (-52, 52):
        cv.ellipse(hx + ex * s, hy - 12 * s, 26 * s, 32 * s, WHITE)
        cv.circle(hx + (ex + glance * 12) * s, hy - 8 * s, 12 * s, DARK)
        cv.circle(hx + (ex + glance * 12 - 4) * s, hy - 12 * s, 4 * s, WHITE)
    # raised brows = caught!
    cv.thick_line(hx - 76 * s, hy - 62 * s, hx - 30 * s, hy - 72 * s, 7 * s, DARK)
    cv.thick_line(hx + 30 * s, hy - 72 * s, hx + 76 * s, hy - 62 * s, 7 * s, DARK)
    # flour smudge on cheek + dusted whiskers
    cv.ellipse(hx - 88 * s, hy + 42 * s, 26 * s, 14 * s, FLOUR)
    cv.circle(hx - 70 * s, hy + 30 * s, 8 * s, FLOUR)
    for dy, ang in ((-4, -8), (8, 0), (18, 8)):
        cv.thick_line(hx - 66 * s, hy + (52 + dy) * s, hx - 140 * s,
                      hy + (52 + dy + ang) * s, 4 * s, DARK)
        cv.thick_line(hx + 66 * s, hy + (52 + dy) * s, hx + 140 * s,
                      hy + (52 + dy + ang) * s, 4 * s, DARK)
    # chef hat: band + puffy top
    cv.ellipse(hx, hy - 108 * s, 108 * s, 34 * s, WHITE)
    cv.ellipse(hx - 52 * s, hy - 158 * s, 52 * s, 48 * s, WHITE)
    cv.ellipse(hx + 52 * s, hy - 158 * s, 52 * s, 48 * s, WHITE)
    cv.ellipse(hx, hy - 178 * s, 58 * s, 52 * s, WHITE)
    cv.ellipse(hx - 30 * s, hy - 150 * s, 26 * s, 22 * s, (238, 240, 245))
    cv.ellipse(hx + 30 * s, hy - 150 * s, 26 * s, 22 * s, (238, 240, 245))
    cv.thick_line(hx - 100 * s, hy - 108 * s, hx + 100 * s, hy - 108 * s, 6 * s,
                  (210, 214, 220))
    # flour dust on the hat
    cv.circle(hx - 40 * s, hy - 175 * s, 10 * s, FLOUR)
    cv.circle(hx + 55 * s, hy - 160 * s, 7 * s, FLOUR)
    # ear tips poking out beside the hat
    cv.poly([(hx - 132 * s, hy - 118 * s), (hx - 108 * s, hy - 186 * s),
             (hx - 66 * s, hy - 118 * s)], FUR)
    cv.poly([(hx + 66 * s, hy - 118 * s), (hx + 108 * s, hy - 186 * s),
             (hx + 132 * s, hy - 118 * s)], FUR)
    cv.poly([(hx - 118 * s, hy - 126 * s), (hx - 106 * s, hy - 164 * s),
             (hx - 84 * s, hy - 122 * s)], PINK)
    cv.poly([(hx + 84 * s, hy - 122 * s), (hx + 106 * s, hy - 164 * s),
             (hx + 118 * s, hy - 126 * s)], PINK)
    return cx, cy


def baker_paws(cv, cx, cy, s=1.0):
    """Arms drawn OVER the counter: left paw on the rolling pin, right
    paw raised to the mouth in a 'shh'. cx,cy = head centre, as baker_cat."""
    # left arm from the shoulder down to the dough (left of the cat)
    cv.thick_line(cx - 118 * s, cy + 185 * s, cx - 195 * s, cy + 235 * s, 42 * s, FUR)
    cv.circle(cx - 200 * s, cy + 238 * s, 28 * s, BELLY)
    # right arm up to the mouth
    cv.thick_line(cx + 118 * s, cy + 185 * s, cx + 148 * s, cy + 108 * s, 42 * s, FUR)
    cv.circle(cx + 150 * s, cy + 98 * s, 29 * s, BELLY)
    # one finger pressed to the lips
    cv.ellipse(cx + 136 * s, cy + 64 * s, 11 * s, 25 * s, BELLY)
    cv.thick_line(cx + 136 * s, cy + 42 * s, cx + 136 * s, cy + 82 * s, 5 * s, FUR_D)


# ---------- the scene ----------
def main():
    cv = Canvas()
    bakery_room(cv)
    string_lights(cv)
    snowy_window(cv, y1=360)
    # the human's note, pinned centre-top
    note(cv, 392, 100, ["GONE 5 MIN", "DO NOT LET", "THE CAT BAKE!"], sc=3)
    # shelf under the window with bakes (clear of the panes)
    cv.rect(60, 420, 345, 438, WOOD)
    cv.rect(72, 438, 88, 490, WOOD_D)
    cv.rect(315, 438, 331, 490, WOOD_D)
    # jars on the shelf
    for jx, jc in ((105, (220, 90, 60)), (165, (200, 60, 50)), (225, (240, 200, 120))):
        cv.rrect(jx, 350, jx + 44, 420, 8, (200, 225, 235))
        cv.rect(jx, 342, jx + 44, 356, WOOD_D)
        cv.ellipse(jx + 22, 402, 16, 10, jc)
    # bread loaves on the shelf
    cv.ellipse(295, 406, 34, 16, (190, 130, 60))
    cv.ellipse(295, 398, 34, 12, (214, 158, 84))
    # oven, right, then the wreath hanging in front of its chimney
    oven(cv)
    wreath(cv, 862, 205)
    # tray of gingerbread men on the oven top
    cv.rrect(730, 392, 985, 420, 8, (120, 120, 125))
    gingerbread(cv, 780, 392, s=0.55)
    gingerbread(cv, 855, 392, s=0.55)
    gingerbread(cv, 930, 392, s=0.55)
    # the cat, centre, body+head (counter drawn over its lower half)
    baker_cat(cv, 512, 462, s=0.88, glance=-1)
    # counter + garland (occludes the cat's lower body: cat stands behind it)
    counter(cv)
    # flour sack, left end of counter
    flour_sack(cv, 115, 700, w=120, h=120)
    # little gingerbread helper standing on the counter, left
    gingerbread(cv, 225, 700, s=0.6)
    # dough + rolling pin, centre-left of counter
    dough(cv, 350, 686, rx=100, ry=34)
    rolling_pin(cv, 270, 664, 435, 690)
    # mixing bowl, centre-right
    mixing_bowl(cv, 700, 668, r=58)
    # tray of mince pies on the counter
    pie_tray(cv, 770, 664, 995, 706, n=4)
    # paws over the counter: left on the rolling pin, right doing "shh"
    baker_paws(cv, 512, 462, s=0.88)
    # flour puffs where the cat works
    flour_puff(cv, 270, 700, 22)
    flour_puff(cv, 440, 706, 18)
    flour_puff(cv, 610, 704, 16)
    # floor: fallen cookie + flour pawprints leading off
    cv.circle(180, 960, 26, (190, 130, 60))
    cv.circle(180, 952, 20, (214, 158, 84))
    for _ in range(5):
        cv.circle(180, 960, 4, (150, 100, 40))
    pawprint(cv, 300, 968, 1.0, FLOUR)
    pawprint(cv, 380, 990, 0.95, FLOUR)
    pawprint(cv, 455, 962, 0.9, FLOUR)

    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        write_png(cv, out)
    except OSError:
        out = "./output/entry.png"
        os.makedirs("./output", exist_ok=True)
        write_png(cv, out)
    print("wrote %s (%d bytes, %dx%d)" % (out, os.path.getsize(out), W, H))


if __name__ == "__main__":
    main()

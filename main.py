#!/usr/bin/env python3
"""Corgi astronaut slurping ramen in zero gravity.

Square 1024x1024 PNG to /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).
Pure standard library: a small 2x-supersampled rasteriser (no PIL in grader).
Scene: a corgi in a white-and-orange spacesuit and clear bubble helmet
floats tilted inside a space station, short legs paddling, lifting a
tangle of wavy noodles with chopsticks from a floating ramen cup to its
mouth; a big round porthole behind shows Earth, the Moon and stars, and
broth droplets, an egg and a narutomaki drift weightlessly around it.
"""
import math
import os
import struct
import zlib

S = 2
W = H = 1024
buf = bytearray(W * S * H * S * 3)


def put(x, y, c):
    if 0 <= x < W * S and 0 <= y < H * S:
        i = (y * W * S + x) * 3
        buf[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    x0, x1 = int(x0 * S), int(x1 * S)
    if x1 <= x0:
        return
    row = bytes(c) * (x1 - x0)
    for y in range(int(y0 * S), int(y1 * S)):
        if 0 <= y < H * S:
            a = (y * W * S + max(x0, 0)) * 3
            buf[a:a + len(row)] = row


def vgrad(x0, y0, x1, y1, top, bot):
    steps = max(1, int(y1 - y0))
    for i in range(steps):
        t = i / steps
        c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
        rect(x0, y0 + i, x1, y0 + i + 1, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        dy = (y / S - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        rect(cx - dx, y / S, cx + dx, y / S + 1 / S, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def polygon(pts, c):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys) * S), int(max(ys) * S) + 1):
        yy = y / S
        nodes = []
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(x0 + (yy - y0) / (y1 - y0) * (x1 - x0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], yy, nodes[i + 1], yy + 1 / S, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def line(x0, y0, x1, y1, thick, c):
    steps = max(int(math.hypot(x1 - x0, y1 - y0)), 1) * 2
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick / 2, c)


def curve(p0, p1, p2, thick, c):
    steps = 90
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        line(prev[0], prev[1], x, y, thick, c)
        prev = (x, y)


def arc(cx, cy, r, a0, a1, thick, c, ry=None):
    ry = r if ry is None else ry
    steps = 110
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], thick, c)
        prev = p


def sparkle(cx, cy, r, c):
    polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
             (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
             (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
             (cx - r * 0.28, cy - r * 0.28)], c)


def draw():
    # ---- station interior ----
    vgrad(0, 0, 1024, 1024, (44, 52, 96), (24, 28, 62))
    for x in range(0, 1025, 170):                      # wall panels
        line(x, 0, x, 1024, 3, (56, 66, 114))
    for y in range(0, 1025, 170):
        line(0, y, 1024, y, 3, (56, 66, 114))
    for x, y in ((60, 60), (964, 60), (60, 964), (964, 964), (60, 512), (964, 512)):
        circle(x, y, 10, (110, 124, 168))              # rivets
        circle(x - 3, y - 3, 4, (190, 204, 236))
    # ceiling light strip
    rrect(300, 26, 724, 58, 16, (70, 84, 132))
    rrect(322, 36, 702, 50, 7, (210, 236, 255))

    # ---- big round porthole with Earth ----
    pcx, pcy, pr = 700, 330, 272
    circle(pcx, pcy, pr + 34, (96, 110, 150))
    circle(pcx, pcy, pr + 18, (150, 166, 200))
    circle(pcx, pcy, pr, (10, 16, 44))
    for i in range(46):                                # stars in the window
        sx = pcx - pr + 24 + (i * 197) % (2 * pr - 48)
        sy = pcy - pr + 24 + (i * 149) % (2 * pr - 48)
        if math.hypot(sx - pcx, sy - pcy) < pr - 18:
            circle(sx, sy, 3 if i % 3 else 5, (240, 246, 255))
    # Earth, lower half of the window
    ecx, ecy, er = 700, 512, 252
    circle(ecx, ecy, er, (62, 140, 220))
    circle(ecx - 60, ecy - 90, er - 40, (84, 164, 236))   # lit side
    for cx, cy, rx, ry in ((596, 470, 86, 46), (700, 420, 70, 36),
                           (800, 486, 92, 50), (648, 548, 76, 40),
                           (782, 580, 66, 34)):           # continents
        ellipse(cx, cy, rx, ry, (96, 196, 120))
        ellipse(cx - rx // 3, cy - ry // 3, rx // 2, ry // 2, (126, 214, 140))
    for cx, cy, rx in ((560, 430, 90), (730, 392, 110), (850, 440, 84),
                       (620, 520, 120), (800, 540, 100), (700, 612, 130)):
        ellipse(cx, cy, rx, 12, (232, 246, 255))          # cloud bands
    arc(ecx, ecy, er - 4, 195, 345, 10, (170, 224, 255))  # atmosphere rim
    # Moon, top left of the window
    circle(872, 172, 38, (232, 234, 240))
    for mx, my, mr in ((858, 160, 9), (884, 184, 7), (872, 146, 6)):
        circle(mx, my, mr, (196, 200, 212))
    circle(894, 156, 33, (10, 16, 44))                    # crescent shadow
    # re-clip anything that spilled past the glass with the rim ring
    arc(pcx, pcy, pr + 8, 0, 360, 20, (150, 166, 200))
    arc(pcx, pcy, pr - 2, 0, 360, 7, (96, 110, 150))
    for i in range(12):                                   # bolts
        a = math.radians(i * 30 + 15)
        bx, by = pcx + (pr + 26) * math.cos(a), pcy + (pr + 26) * math.sin(a)
        circle(bx, by, 9, (84, 98, 138))
        circle(bx - 3, by - 3, 3, (200, 214, 242))
    arc(pcx, pcy, pr - 46, 205, 285, 16, (200, 226, 252))  # glass glint

    # small side window + control panel, left wall
    rrect(44, 120, 238, 314, 22, (96, 110, 150))
    rrect(62, 138, 220, 296, 16, (12, 20, 52))
    for sx, sy in ((96, 180), (150, 156), (188, 210), (112, 248), (176, 268)):
        circle(sx, sy, 4, (240, 246, 255))
    sparkle(150, 216, 20, (255, 236, 170))
    rrect(44, 760, 262, 946, 18, (70, 84, 132))
    rrect(64, 782, 242, 862, 10, (26, 60, 70))
    for i, bh in enumerate((26, 44, 34, 58, 40)):         # graph bars
        rect(84 + i * 32, 852 - bh, 106 + i * 32, 852, (110, 230, 190))
    for i, bc in enumerate(((240, 110, 100), (250, 200, 90), (120, 220, 150))):
        circle(92 + i * 58, 902, 17, bc)
        circle(86 + i * 58, 896, 6, (255, 255, 255))

    suit = (246, 248, 252)
    suit_sh = (206, 216, 234)
    orange = (244, 132, 52)
    orange_d = (214, 104, 36)
    fur = (232, 150, 78)
    fur_d = (198, 116, 52)
    cream = (255, 246, 232)

    # tether snaking away to the wall
    curve((300, 700), (150, 790), (196, 920), 13, (240, 196, 80))
    curve((196, 920), (230, 990), (330, 976), 13, (240, 196, 80))

    # ---- backpack ----
    rrect(150, 470, 330, 740, 34, suit_sh)
    rrect(172, 496, 308, 600, 22, suit)
    rect(172, 624, 308, 652, orange)
    circle(240, 548, 30, (120, 200, 230))
    circle(240, 548, 30, (120, 200, 230))
    arc(240, 548, 30, 0, 360, 8, (96, 110, 150))
    line(240, 548, 262, 528, 7, (220, 70, 60))
    for bx in (196, 240, 284):
        circle(bx, 700, 13, (120, 140, 180))

    # ---- body, floating tilted (drawn upright, limbs askew) ----
    ellipse(452, 640, 196, 176, suit)
    ellipse(452, 676, 196, 140, suit_sh)
    ellipse(452, 628, 190, 168, suit)
    arc(452, 640, 196, 24, 156, 26, orange, ry=176)       # waist stripe
    # chest control pack
    rrect(382, 586, 522, 706, 20, suit_sh)
    rrect(396, 600, 508, 692, 14, (52, 64, 96))
    circle(428, 630, 16, (240, 110, 100))
    circle(476, 630, 16, (120, 220, 150))
    rrect(410, 660, 494, 680, 8, (140, 220, 240))
    # mission patch: tiny ramen bowl
    circle(548, 560, 34, orange)
    circle(548, 560, 27, cream)
    arc(548, 556, 17, 0, 180, 8, (220, 70, 60))
    curve((538, 544), (534, 532), (540, 522), 5, fur_d)
    curve((556, 544), (552, 532), (558, 522), 5, fur_d)

    # ---- short legs paddling in zero-g ----
    line(352, 768, 292, 862, 74, suit)                    # left leg kicked down
    ellipse(282, 884, 52, 40, orange)                     # boot
    ellipse(282, 884, 52, 40, orange)
    rect(238, 896, 326, 916, orange_d)
    line(556, 768, 640, 838, 74, suit)                    # right leg bent up
    ellipse(664, 842, 52, 40, orange)
    rect(620, 854, 708, 874, orange_d)
    arc(352, 768, 40, 0, 360, 12, orange, ry=30)
    arc(556, 768, 40, 0, 360, 12, orange, ry=30)
    # stubby tail nub poking out of the suit
    circle(272, 660, 34, fur)
    circle(262, 648, 16, cream)

    # ---- left arm waving for balance ----
    line(300, 580, 196, 470, 66, suit)
    arc(300, 580, 36, 0, 360, 12, orange, ry=28)
    circle(182, 452, 44, suit)                            # glove
    for dx, dy in ((-30, -26), (0, -38), (30, -26)):
        circle(182 + dx, 452 + dy, 17, suit)
    ellipse(182, 462, 20, 15, (246, 190, 180))            # paw pad through glove

    # ---- head inside the bubble helmet ----
    # ears first (they poke up inside the glass)
    polygon([(330, 356), (296, 176), (442, 262)], fur)
    polygon([(574, 356), (608, 176), (462, 262)], fur)
    polygon([(342, 326), (326, 222), (414, 274)], (250, 196, 190))
    polygon([(562, 326), (578, 222), (490, 274)], (250, 196, 190))
    ellipse(452, 400, 168, 146, fur)
    ellipse(452, 392, 62, 140, cream)                     # white face blaze
    ellipse(452, 466, 104, 74, cream)                     # muzzle
    ellipse(340, 470, 34, 20, (250, 190, 170))             # blush
    ellipse(564, 470, 34, 20, (250, 190, 170))
    # blissful closed eyes (happy arcs)
    arc(372, 404, 34, 195, 345, 11, (70, 46, 32), ry=26)
    arc(532, 404, 34, 195, 345, 11, (70, 46, 32), ry=26)
    # nose + open slurping mouth
    ellipse(452, 452, 30, 21, (52, 40, 40))
    ellipse(441, 444, 10, 6, (150, 140, 140))
    ellipse(452, 512, 42, 34, (128, 56, 56))              # open mouth
    ellipse(452, 528, 30, 17, (240, 130, 140))            # tongue
    # helmet glass: pale ring + glints (drawn over the head edges)
    arc(452, 386, 216, 0, 360, 15, (196, 228, 248), ry=206)
    arc(452, 386, 202, 0, 360, 5, (240, 250, 255), ry=192)
    arc(452, 386, 186, 196, 262, 17, (255, 255, 255), ry=176)
    arc(452, 386, 186, 286, 312, 10, (255, 255, 255), ry=176)
    # helmet collar ring
    arc(452, 560, 168, 12, 168, 30, orange, ry=74)
    arc(452, 560, 168, 12, 168, 10, orange_d, ry=74)
    # headset mic
    curve((612, 452), (586, 516), (520, 528), 9, (70, 84, 120))
    circle(514, 528, 13, (70, 84, 120))

    # ---- floating ramen cup, lower right of the corgi ----
    cup_x, cup_y = 742, 724
    ellipse(cup_x, cup_y + 118, 128, 30, (30, 36, 78))    # soft shadow blob
    polygon([(cup_x - 118, cup_y), (cup_x + 118, cup_y),
             (cup_x + 88, cup_y + 142), (cup_x - 88, cup_y + 142)],
            (250, 248, 244))
    polygon([(cup_x - 104, cup_y + 52), (cup_x + 104, cup_y + 52),
             (cup_x + 94, cup_y + 104), (cup_x - 94, cup_y + 104)],
            (220, 70, 60))
    circle(cup_x, cup_y + 78, 26, cream)                  # logo disc
    arc(cup_x, cup_y + 74, 15, 0, 180, 7, (220, 70, 60))
    ellipse(cup_x, cup_y, 122, 36, (252, 250, 246))       # rim
    ellipse(cup_x, cup_y, 106, 28, (246, 196, 110))      # broth
    for i in range(7):                                    # noodle swirls in cup
        nx = cup_x - 78 + i * 26
        arc(nx, cup_y - 2, 15, 180, 360, 7, (252, 224, 150), ry=9)
    circle(cup_x - 58, cup_y - 6, 17, cream)              # egg half
    circle(cup_x - 58, cup_y - 6, 9, (250, 180, 60))
    circle(cup_x + 62, cup_y + 2, 16, cream)              # narutomaki
    arc(cup_x + 62, cup_y + 2, 9, 0, 300, 6, (246, 140, 170))
    for gx, gy in ((cup_x - 20, cup_y - 12), (cup_x + 24, cup_y + 8),
                   (cup_x + 88, cup_y - 10)):
        circle(gx, gy, 7, (110, 200, 110))                # spring onion

    # ---- right arm + chopsticks lifting noodles to the mouth ----
    line(596, 596, 700, 540, 66, suit)
    arc(596, 596, 36, 0, 360, 12, orange, ry=28)
    circle(712, 532, 42, suit)                            # glove
    for dx, dy in ((-26, -24), (4, -34), (30, -18)):
        circle(712 + dx, 532 + dy, 16, suit)
    noodle = (252, 224, 150)
    noodle_d = (238, 196, 108)
    # wavy noodle strands: from cup, up to chopstick tips, into the mouth
    for k, off in enumerate((-26, -9, 9, 26)):
        c = noodle if k % 2 == 0 else noodle_d
        # cup -> chopsticks (long floating S-curves)
        prev = (cup_x + off, cup_y - 14)
        for i in range(1, 41):
            t = i / 40
            x = (cup_x + off) + (668 + off * 0.5 - cup_x - off) * t \
                + 26 * math.sin(t * math.pi * 3 + k)
            y = (cup_y - 14) + (496 - cup_y + 14) * t
            line(prev[0], prev[1], x, y, 9, c)
            prev = (x, y)
        # chopsticks -> mouth
        prev = (668 + off * 0.5, 496)
        for i in range(1, 31):
            t = i / 30
            x = (668 + off * 0.5) + (470 + off * 0.35 - 668 - off * 0.5) * t
            y = 496 + (500 - 496) * t + 20 * math.sin(t * math.pi * 2 + k * 1.4)
            line(prev[0], prev[1], x, y, 9, c)
            prev = (x, y)
    # a loose noodle loop drifting free
    arc(872, 540, 44, 0, 330, 9, noodle, ry=34)
    arc(872, 540, 28, 40, 360, 8, noodle_d, ry=21)
    # chopsticks (over the noodles, tips pinching the bundle)
    line(760, 430, 664, 500, 11, (150, 96, 54))
    line(786, 466, 676, 512, 11, (128, 80, 44))
    line(760, 430, 748, 442, 13, (220, 70, 60))
    line(786, 466, 774, 476, 13, (220, 70, 60))

    # ---- weightless extras: broth orbs, egg, narutomaki, spoon ----
    for ox, oy, orr in ((640, 640, 17), (596, 700, 12), (880, 660, 14),
                        (908, 760, 10), (660, 812, 11), (560, 330, 10)):
        circle(ox, oy, orr, (246, 196, 110))
        circle(ox - orr // 3, oy - orr // 3, max(3, orr // 3), (255, 240, 200))
    circle(884, 330, 30, cream)                           # floating egg
    circle(884, 330, 16, (250, 180, 60))
    circle(878, 322, 6, (255, 226, 150))
    circle(596, 168, 26, cream)                           # floating narutomaki
    arc(596, 168, 15, 0, 320, 8, (246, 140, 170))
    line(150, 640, 216, 584, 10, (196, 204, 214))         # drifting spoon
    ellipse(140, 650, 26, 17, (214, 222, 232))
    ellipse(140, 650, 16, 10, (246, 196, 110))
    # steam puffs curling off the cup (they still rise, sort of)
    for sx in (700, 786):
        curve((sx, 656), (sx - 24, 612), (sx + 2, 570), 9, (226, 238, 252))
    sparkle(268, 300, 24, (255, 236, 170))
    sparkle(918, 902, 28, (255, 236, 170))
    sparkle(120, 430, 18, (200, 226, 255))
    sparkle(856, 120, 20, (200, 226, 255))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * W * S + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            raw += bytes((r // 4, g // 4, b // 4))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        size = write_png(os.path.join(out_dir, "entry.png"))
    except OSError:
        size = write_png("entry.png")
        out_dir = "."
    print("entry.png %dx%d %d bytes in %s" % (W, H, size, out_dir))


if __name__ == "__main__":
    main()

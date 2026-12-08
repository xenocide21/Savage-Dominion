"""Stage art: THE CALDERA, a basalt shelf over a lava sea under an erupting volcano.
Drawn procedurally, original art.

draw(w, h, floor_top, feet_y) -> far image, far palette, near image, near palette,
floor palette, palette animations.  As stage_pit: palette-index images (0 is
transparent), the far layer repeats every 256 px and the near layer every 128 px.

Palette animations: [(first CGRAM colour, ticks per step, [frame colours ...])].  The
far layer is BG palette 2 (CGRAM 32-47), the near layer 3 (48-63), the floor 4 (64-79).
The lava (far 10-13) is drawn as bands in colour order along its flow, so rotating the
four colours makes it run; the crater (far 14) and the floor's cracks (floor 8-11)
breathe; the brazier's fire (near 8-11) flickers.
"""
import math, random
from PIL import Image, ImageDraw

LAVA = [(110, 14, 8), (190, 44, 10), (248, 116, 18), (255, 206, 84)]

FAR_PAL = [(0, 0, 0),
    (8, 3, 6), (22, 6, 10), (44, 10, 12), (74, 18, 14),               # 1-4 sky: black-red to the horizon glow
    (20, 15, 18), (38, 28, 30),                                        # 5-6 smoke dark / lit
    (14, 9, 12), (26, 16, 18),                                         # 7 volcano body, 8 ridges
    (124, 42, 20)] + LAVA + [(255, 150, 40),                           # 9 rim glow, 10-13 lava, 14 crater
    (58, 24, 20)]                                                      # 15 ridge tops, lit from below

NEAR_PAL = [(0, 0, 0),
    (10, 6, 8), (32, 26, 30), (52, 44, 48), (82, 70, 72),              # 1 ink, 2-4 basalt dark / mid / light
    (156, 62, 28),                                                     # 5 glow on the rock
    (40, 34, 38), (92, 84, 88),                                        # 6-7 iron
    (150, 32, 10), (226, 84, 12), (255, 164, 32), (255, 232, 124),     # 8-11 fire
    (255, 120, 40), (24, 18, 22), (0, 0, 0), (0, 0, 0)]                # 12 ember, 13 soot

FLOOR_PAL = [(0, 0, 0),
    (12, 8, 10), (28, 22, 26), (38, 30, 34), (48, 38, 42), (58, 46, 50),   # 1 seam, 2-5 basalt far -> near
    (70, 56, 58), (84, 68, 68),                                            # 6-7 grit
    (96, 20, 10), (172, 52, 12), (240, 122, 22), (255, 204, 84),           # 8-11 crack glow
    (30, 22, 24), (112, 42, 24), (0, 0, 0), (0, 0, 0)]                     # 12 scorch, 13 crack rim

def _anims():
    far = []
    for f in range(8):
        cols = [LAVA[(i - f) % 4] for i in range(4)]                       # (lava runs toward the lower index)
        k = 0.78 + 0.22 * math.sin(f / 8 * 2 * math.pi)
        cols.append(tuple(min(255, int(c * k)) for c in (255, 150, 40)))
        far.append(cols)
    flick = [(0, 1.0), (1, 0.9), (2, 1.05), (3, 0.85), (1, 1.0), (2, 0.95)]
    fire = [[tuple(min(255, int(c * k)) for c in NEAR_PAL[8 + (i + s) % 4]) for i in range(4)] for s, k in flick]
    cracks = []
    for f in range(8):
        k = 0.7 + 0.32 * (0.5 + 0.5 * math.sin(f / 8 * 2 * math.pi))
        cracks.append([tuple(min(255, int(c * k)) for c in FLOOR_PAL[8 + i]) for i in range(4)])
    return [(32 + 10, 5, far), (48 + 8, 4, fire), (64 + 8, 7, cracks)]

def draw(w, h, floor_top, feet_y):
    rr = random.Random(11)
    # ================= far (256 px repeat): sky, smoke, the volcano, ridges, the lava sea
    far = Image.new("P", (256, h), 0)
    d = ImageDraw.Draw(far)
    bands = [(0, 1), (34, 2), (70, 3), (100, 4)]
    for (y0, c), (y1, _) in zip(bands, bands[1:] + [(floor_top + 8, 0)]):
        d.rectangle([0, y0, 255, y1 - 1], fill=c)
        if y0:                                                  # a dithered seam between bands
            for x in range(0, 256, 2):
                far.putpixel((x + (y0 // 2) % 2, y0), c - 1); far.putpixel((x + 1 - (y0 // 2) % 2, y0 + 2), c - 1)
    # smoke: a plume leaning off the crater, and two low banks
    cx, top = 170, 54
    for i in range(14):
        t = i / 13
        x = cx + int(-60 * t + 8 * math.sin(t * 7)); y = top - 6 - int(48 * t); r = 6 + int(14 * t)
        d.ellipse([x - r, y - r // 2, x + r, y + r // 2], fill=5)
        d.ellipse([x - r + 3, y - r // 2, x + r - 6, y - r // 2 + 3], fill=6)
    for y, x0 in ((30, 20), (44, 200)):
        for k in range(5):
            d.ellipse([x0 + k * 14 - 12, y - 4, x0 + k * 14 + 12, y + 5], fill=5)
    # the volcano: a broken cone, lit from below, lava running from the crater
    cone = [(cx - 92, 132), (cx - 50, 92), (cx - 18, top + 4), (cx - 8, top), (cx + 10, top + 2), (cx + 20, top + 6),
            (cx + 54, 96), (cx + 96, 132)]
    d.polygon(cone, fill=7)
    for (x0, y0), (x1, y1) in zip(cone, cone[1:]):
        d.line([(x0, y0 + 1), (x1, y1 + 1)], fill=9 if y0 > 80 or y1 > 80 else 8)
    d.polygon([(cx - 12, top + 3), (cx - 6, top - 2), (cx + 8, top - 2), (cx + 14, top + 3)], fill=14)
    d.line([(cx - 9, top + 2), (cx + 11, top + 2)], fill=13)
    for k, (fx, fy) in enumerate(((cx - 4, top - 6), (cx + 3, top - 9), (cx + 8, top - 5), (cx - 1, top - 12), (cx + 6, top - 14))):
        far.putpixel((fx, fy), 13 if k % 2 else 12); far.putpixel((fx, fy + 1), 11)   # spatter thrown up
    for sx, drift in ((-4, -0.55), (6, 0.48), (1, 0.08)):
        x, y = cx + sx, top + 4
        dist = 0
        while y < 132:
            x += drift + 0.6 * math.sin(y / 5.0 + sx); y += 1; dist += 1
            c = 10 + (3 - (dist // 3) % 4)                      # colour order down the flow
            for k in (-1, 0, 1, 2) if dist > 20 else (-1, 0, 1):
                xx = int(x) + k
                if 0 <= xx < 256 and far.getpixel((xx, y)) == 7: far.putpixel((xx, y), c)
    # ridges in silhouette, lit along their tops
    pts = [(0, 122)]
    x = 0
    while x < 256:
        x += rr.randrange(10, 22); pts.append((min(256, x), rr.randrange(104, 126)))
    pts[-1] = (256, 122)
    d.polygon(pts + [(256, floor_top + 8), (0, floor_top + 8)], fill=8)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d.line([(x0, y0), (x1, y1)], fill=15)
    # the lava sea: rolling bands, brighter crests (repeats every 16 px: few tiles)
    for y in range(128, floor_top + 8):
        for x in range(256):
            if far.getpixel((x, y)) not in (8, 15) or y >= 134:
                wv = int(2 * math.sin((x % 16) / 16 * 2 * math.pi + y * 0.9))
                far.putpixel((x, y), 10 + (3 - ((x // 4 + y + wv) % 4)) if y >= 134 else far.getpixel((x, y)))
    far_full = Image.new("P", (w, h), 0)
    far_full.paste(far, (0, 0)); far_full.paste(far, (256, 0))

    # ================= near (128 px repeat): a basalt column with a fire brazier, the shelf's lip, the floor
    near = Image.new("P", (128, h), 0)
    d = ImageDraw.Draw(near)
    c0, c1, ctop = 8, 26, floor_top - 62
    d.rectangle([c0, ctop, c1, floor_top - 1], fill=3, outline=1)
    d.rectangle([c0 + 1, ctop + 1, c0 + 5, floor_top - 2], fill=2)             # facets: shadow, light
    d.rectangle([c1 - 5, ctop + 1, c1 - 2, floor_top - 2], fill=4)
    for y in range(ctop + 9, floor_top - 4, 13):                                # cracked joints
        d.line([(c0 + 1, y), (c1 - 1, y + 1)], fill=1)
    d.line([(c1 - 1, ctop + 20), (c1 - 1, floor_top - 4)], fill=5)              # lit by the lava
    # the brazier: an iron bowl on the column, fire licking up out of it
    by = ctop - 2
    d.polygon([(c0 - 4, by - 7), (c1 + 4, by - 7), (c1, by), (c0, by)], fill=6, outline=1)
    d.line([(c0 - 3, by - 6), (c1 + 3, by - 6)], fill=7)
    flame = [(c0 - 2, by - 8), (c0 + 2, by - 18), (c0 + 6, by - 13), (c0 + 9, by - 26), (c0 + 13, by - 15),
             (c0 + 16, by - 22), (c1 + 2, by - 8)]
    d.polygon(flame, fill=8)
    d.polygon([(c0 + 1, by - 8), (c0 + 5, by - 15), (c0 + 9, by - 21), (c0 + 13, by - 13), (c1 - 1, by - 8)], fill=9)
    d.polygon([(c0 + 4, by - 8), (c0 + 9, by - 16), (c0 + 14, by - 8)], fill=10)
    d.polygon([(c0 + 7, by - 8), (c0 + 9, by - 12), (c0 + 11, by - 8)], fill=11)
    for ex, ey in ((c0 + 4, by - 32), (c0 + 14, by - 38), (c0 + 9, by - 46)):  # embers
        near.putpixel((ex, ey), 12)
    # the shelf's lip: broken rock, glowing where the lava light catches it
    for x in range(128):
        t = 3 + int(2 * math.sin(x / 7.0) + (x * 13 % 7 == 0))
        d.line([(x, floor_top - t), (x, floor_top - 1)], fill=2)
        near.putpixel((x, floor_top - t), 5 if (x // 5) % 3 else 4)
    d.line([(0, floor_top - 1), (127, floor_top - 1)], fill=1)
    # floor: basalt slabs deepening toward the camera, glowing cracks, scorch, grit
    edges, y, step = [floor_top], floor_top, 4.0
    while y < h:
        y += int(step); step *= 1.55; edges.append(min(y, h))
    for i, (y0, y1) in enumerate(zip(edges, edges[1:])):
        c = min(5, 2 + i)
        d.rectangle([0, y0, 127, y1 - 1], fill=c)
        d.line([(0, y0), (127, y0)], fill=1)
        for x in ((30 + i * 41) % 128,):
            d.line([(x, y0), (x, y1 - 1)], fill=1)
        for _ in range(20 + i * 8):
            x, gy = rr.randrange(128), rr.randrange(y0 + 1, max(y0 + 2, y1))
            if gy < h: near.putpixel((x, gy), min(7, c + rr.choice((-1, 1, 1, 2))))
    # scorch marks
    for cx_, cy_, rx, ry in ((92, feet_y + 10, 14, 3),):
        for _ in range(60):
            px_, py_ = cx_ + rr.randrange(-rx, rx + 1), cy_ + rr.randrange(-ry, ry + 1)
            if ((px_ - cx_) / rx) ** 2 + ((py_ - cy_) / ry) ** 2 <= 1: near.putpixel((px_ % 128, py_), 12)
    # cracks: jagged runs, the lava glowing deep in them
    def crack(x, y, n, dx):
        pts = [(x, y)]
        for _ in range(n):
            x += dx + rr.choice((-1, 0, 0, 1)); y += rr.choice((0, 0, 1, -1))
            y = max(floor_top + 2, min(h - 2, y)); pts.append((x, y))
        for k, (px_, py_) in enumerate(pts):
            px_ %= 128
            glow = 8 + min(3, (k * 7 // max(1, n)) % 4 if k < n // 2 else (n - k) * 7 // max(1, n) % 4)
            near.putpixel((px_, py_), glow)
            if py_ + 1 < h: near.putpixel((px_, py_ + 1), 13)
            if py_ - 1 > floor_top: near.putpixel((px_, py_ - 1), 8)
    crack(10, feet_y + 6, 40, 2)
    crack(70, feet_y + 22, 34, 2)
    crack(60, floor_top + 6, 22, 2)
    crack(100, feet_y - 6, 18, 1)
    near_full = Image.new("P", (w, h), 0)
    for x in range(0, w, 128):
        near_full.paste(near, (x, 0))
    _preview(far_full, near_full, floor_top)
    return far_full, FAR_PAL, near_full, NEAR_PAL, FLOOR_PAL, _anims()

def _preview(far, near, floor_top):
    import os
    out = Image.new("RGB", (256, 224))
    for y in range(224):
        for x in range(256):
            n = near.getpixel((x + 128, y + 1))
            if n: c = (FLOOR_PAL if y + 1 >= floor_top else NEAR_PAL)[n]
            else: c = FAR_PAL[far.getpixel((x + 128, y + 1))]
            out.putpixel((x, y), c)
    out.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "preview", "stage_caldera.png"))

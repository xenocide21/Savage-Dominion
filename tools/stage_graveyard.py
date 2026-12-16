"""Stage art: THE GRAVEYARD, an old cemetery on a hill at night, under a full moon, in the rain.
Drawn procedurally, original art.

draw(w, h, floor_top, feet_y) -> far image, far palette, near image, near palette,
floor palette, palette animations (as stage_cathedral).

Far (BG palette 2, CGRAM 32-47): a storm sky with the full moon breaking through the clouds,
far hills with a chapel and dead trees in silhouette, a pillared mausoleum with an iron gate,
rows of leaning headstones, a low bank of fog over the graves, rain falling through it all.
Near (palette 3): a tall stone cross on a plinth and an iron lamp post with a lantern.
Floor (palette 4): a muddy path through wet grass, gravel, dead leaves, puddles, and an open
grave in the foreground.

Palette animations (3 channels):
  far 1-14   one channel: the rain (5-8, colour order down each streak, rotating so it falls),
             the fog (14 and 3) breathing slowly, and the lightning (every colour flares white,
             twice, then fades): 96 frames x 3 ticks, about 5 s
  near 8-11  the lantern flame flickers
  floor 8-11 the puddles catch the lightning
"""
import math, random
from PIL import Image, ImageDraw

FAR_PAL = [(0, 0, 0),
    (12, 12, 28), (30, 32, 58), (50, 54, 80), (96, 102, 128),          # 1-2 sky, 3 cloud, 4 cloud lit by the moon
    (18, 18, 34), (40, 46, 70), (76, 86, 114), (124, 136, 164),       # 5-8 rain: off, dim, mid, bright
    (232, 232, 212), (168, 172, 166),                                 # 9-10 the moon / its seas
    (9, 9, 18),                                                       # 11 far hills, chapel, trees (silhouette)
    (50, 52, 64), (104, 106, 116),                                    # 12-13 stone dark / moonlit
    (60, 66, 86),                                                     # 14 fog
    (7, 7, 14)]                                                       # 15 deepest shadow, the tomb's door

NEAR_PAL = [(0, 0, 0),
    (8, 8, 14), (40, 40, 50), (64, 64, 74), (100, 100, 108),          # 1 ink, 2-4 stone
    (30, 30, 36), (66, 62, 64),                                       # 5-6 iron dark / light
    (36, 52, 34),                                                     # 7 moss and lichen
    (170, 70, 20), (240, 140, 40), (255, 210, 100), (255, 246, 200),  # 8-11 the lantern flame
    (112, 84, 56), (196, 150, 70), (0, 0, 0), (0, 0, 0)]              # 12 lamplight on stone, 13 the lantern glass

FLOOR_PAL = [(0, 0, 0),
    (8, 8, 12), (34, 28, 26), (50, 42, 36),                           # 1 dark / seam, 2-3 mud
    (24, 36, 26), (40, 56, 38),                                       # 4-5 wet grass dark / light
    (78, 76, 80),                                                     # 6 gravel
    (92, 58, 30),                                                     # 7 dead leaves
    (22, 26, 42), (38, 44, 70), (62, 70, 102), (96, 106, 140),        # 8-11 puddle
    (90, 16, 22), (28, 20, 16), (0, 0, 0), (0, 0, 0)]                 # 12 old blood, 13 grave earth

FRAMES, TICKS = 96, 3

def _flash(f):
    """lightning brightness 0..1 at frame f: a double strike, then a fade"""
    return {58: 1.0, 59: 0.5, 60: 0.12, 62: 0.85, 63: 0.66, 64: 0.46, 65: 0.32, 66: 0.2, 67: 0.11,
            68: 0.05, 69: 0.02}.get(f, 0.0)

def _lit(c, k, white=(236, 240, 255)):
    return tuple(min(255, int(a + (b - a) * k)) for a, b in zip(c, white))

def _anims():
    far = []
    for f in range(FRAMES):
        k = _flash(f)
        breath = 0.5 + 0.5 * math.sin(f / FRAMES * 2 * math.pi)       # the fog swells and thins
        cols = []
        for i in range(1, 15):
            c = FAR_PAL[i]
            if 5 <= i <= 8: c = FAR_PAL[5 + (i - 5 - f) % 4]
            if i == 14: c = tuple(int(a + (b - a) * breath * 0.35) for a, b in zip(FAR_PAL[14], (96, 104, 124)))
            g = 0.7 if i <= 8 else 0.25 if i in (9, 10) else 0.5 if i == 14 else 0.35
            cols.append(_lit(c, k * g))
        far.append(cols)
    flick = [(0, 1.0), (1, 0.9), (0, 1.05), (2, 0.84), (1, 0.97), (3, 0.88), (0, 1.0), (2, 0.93)]
    fire = [[tuple(min(255, int(c * kk)) for c in NEAR_PAL[8 + (i + s) % 4]) for i in range(4)] for s, kk in flick]
    pud = [[_lit(FLOOR_PAL[8 + i], _flash(f) * 0.8) for i in range(4)] for f in range(FRAMES)]
    return [(32 + 1, TICKS, far), (48 + 8, 5, fire), (64 + 8, TICKS, pud)]

def _headstone(d, img, x, base, kind, w, hgt, lean, rr):
    """a grave marker standing on the line `base`, leaning by `lean` px at the top"""
    def col(xx, yy, c):
        if 0 <= yy < img.height: img.putpixel((xx % 256, yy), c)
    for t in range(hgt):
        y = base - t
        sh = int(round(lean * t / hgt))
        if kind == "round" and t > hgt - w // 2:
            r = w / 2; dy = t - (hgt - w / 2)
            half = int(math.sqrt(max(0, r * r - dy * dy)))
        elif kind == "cross":
            half = w // 2 if hgt * 0.55 < t < hgt * 0.7 else max(1, w // 5)
        elif kind == "obelisk":
            half = max(1, int(w / 2 * (1 - t / hgt * 0.6))) if t < hgt - 3 else max(0, hgt - t - 1)
        else:
            half = w // 2
        cx_ = x + sh
        for xx in range(cx_ - half, cx_ + half + 1):
            col(xx, y, 13 if xx < cx_ else 12)
        if half: col(cx_ + half + 1, y, 15)
    for xx in range(x - w // 2 - 1, x + w // 2 + 3):                  # its shadow on the ground
        col(xx, base + 1, 15)

def draw(w, h, floor_top, feet_y):
    rr = random.Random(31)
    # ================= far (256 px repeat)
    far = Image.new("P", (256, h), 0)
    d = ImageDraw.Draw(far)
    d.rectangle([0, 0, 255, 55], fill=1)
    d.rectangle([0, 56, 255, floor_top + 7], fill=2)
    for x in range(0, 256, 2):
        far.putpixel((x + 1, 55), 2); far.putpixel((x, 57), 1)
    # the moon, and clouds drifting across it (one bank repeated every 128 px saves tiles)
    mx, my, mr = 186, 30, 15
    for y in range(my - mr - 1, my + mr + 2):
        for x in range(mx - mr - 1, mx + mr + 2):
            q = math.hypot(x - mx, y - my)
            if q <= mr: far.putpixel((x, y), 9)
    for cx_, cy_, r in ((180, 26, 4), (192, 36, 5), (184, 38, 2), (195, 23, 2)):
        d.ellipse([cx_ - r, cy_ - r, cx_ + r, cy_ + r], fill=10)
    for k in range(5):                                                 # long thin banks, lit along the top
        cx_, cy_ = 20 + k * 52, 52 + (k % 2) * 4
        d.ellipse([cx_ - 26, cy_ - 3, cx_ + 26, cy_ + 3], fill=3)
        d.line([(cx_ - 18, cy_ - 3), (cx_ + 18, cy_ - 3)], fill=4)
    for k in range(4):                                                 # a thin bar across the moon, lit
        cx_ = 170 + k * 9
        d.ellipse([cx_ - 9, 31, cx_ + 9, 35], fill=3)
        d.line([(cx_ - 7, 31), (cx_ + 7, 31)], fill=4)
    for k in range(3):
        cx_ = 30 + k * 40
        d.ellipse([cx_ - 18, 10 + k * 3, cx_ + 18, 16 + k * 3], fill=3)
        d.line([(cx_ - 12, 10 + k * 3), (cx_ + 12, 10 + k * 3)], fill=4)
    # the far hills, a chapel with its spire, dead trees: all silhouette
    hill = [96 + int(8 * math.sin(x / 40.0) + 4 * math.sin(x / 17.0 + 2)) for x in range(256)]
    for x in range(256):
        d.line([(x, hill[x]), (x, floor_top + 7)], fill=11)
    cx_ = 46                                                           # the chapel
    base = hill[cx_] + 2
    d.rectangle([cx_ - 12, base - 14, cx_ + 10, base], fill=11)
    d.polygon([(cx_ - 14, base - 14), (cx_ - 1, base - 22), (cx_ + 12, base - 14)], fill=11)
    d.rectangle([cx_ + 4, base - 30, cx_ + 9, base - 14], fill=11)
    d.polygon([(cx_ + 3, base - 30), (cx_ + 6, base - 44), (cx_ + 10, base - 30)], fill=11)
    d.line([(cx_ + 6, base - 44), (cx_ + 6, base - 49)], fill=11); d.line([(cx_ + 4, base - 47), (cx_ + 8, base - 47)], fill=11)
    far.putpixel((cx_ - 5, base - 7), 4); far.putpixel((cx_ - 5, base - 8), 4)   # a lit window
    def tree(x, y, hgt, spread):
        d.line([(x, y), (x, y - hgt)], fill=11); d.line([(x + 1, y), (x + 1, y - hgt + 3)], fill=11)
        for k in range(5):
            by = y - hgt + 4 + k * (hgt // 6)
            dx = spread * (1 if k % 2 else -1) * (1 - k * 0.12)
            d.line([(x, by), (x + dx, by - abs(dx) * 0.6)], fill=11)
            d.line([(x + dx * 0.6, by - abs(dx) * 0.36), (x + dx * 0.8, by - abs(dx) * 0.9)], fill=11)
    tree(108, hill[108] + 2, 30, 12); tree(236, hill[236] + 2, 24, 9); tree(150, hill[150] + 2, 18, 7)
    # the cemetery's back wall, low and broken
    wall_top = 128
    for x in range(256):
        t = wall_top + (2 if (x // 23) % 3 == 0 else 0) + (5 if 140 < x < 150 else 0)
        d.line([(x, t), (x, floor_top + 7)], fill=12)
        far.putpixel((x, t), 13)
    for y in range(wall_top + 6, floor_top + 7, 6):
        for x in range(256):
            if far.getpixel((x, y)) == 12: far.putpixel((x, y), 15 if x % 2 else 12)
    # the mausoleum: steps, two columns, a pediment, a dark door behind an iron gate
    mcx, mb = 200, 146
    d.rectangle([mcx - 26, mb - 4, mcx + 26, mb], fill=13)
    d.rectangle([mcx - 30, mb, mcx + 30, mb + 4], fill=12); d.line([(mcx - 30, mb), (mcx + 30, mb)], fill=13)
    d.rectangle([mcx - 22, mb - 44, mcx + 22, mb - 4], fill=12)
    d.polygon([(mcx - 27, mb - 44), (mcx, mb - 58), (mcx + 27, mb - 44)], fill=13)
    d.polygon([(mcx - 21, mb - 45), (mcx, mb - 55), (mcx + 21, mb - 45)], fill=12)
    d.line([(mcx - 27, mb - 44), (mcx + 27, mb - 44)], fill=15)
    d.line([(mcx - 27, mb - 45), (mcx, mb - 58)], fill=13)
    for px_ in (mcx - 17, mcx + 13):
        d.rectangle([px_, mb - 42, px_ + 4, mb - 5], fill=13)
        d.line([(px_ + 4, mb - 42), (px_ + 4, mb - 5)], fill=15)
        d.rectangle([px_ - 1, mb - 43, px_ + 5, mb - 41], fill=13)
    d.rectangle([mcx - 8, mb - 32, mcx + 8, mb - 4], fill=15)
    d.polygon([(mcx - 8, mb - 32), (mcx, mb - 38), (mcx + 8, mb - 32)], fill=15)
    for gx in range(mcx - 7, mcx + 8, 3):                              # the gate's bars
        d.line([(gx, mb - 33 + (2 if abs(gx - mcx) > 4 else 0)), (gx, mb - 4)], fill=12)
    d.line([(mcx - 8, mb - 20), (mcx + 8, mb - 20)], fill=12)
    far.putpixel((mcx, mb - 51), 15); far.putpixel((mcx - 1, mb - 50), 15); far.putpixel((mcx + 1, mb - 50), 15)
    # rows of headstones, leaning every which way
    kinds = ("round", "round", "cross", "slab", "round", "obelisk", "slab", "cross")
    for row, (base, n, sz) in enumerate(((141, 8, 1.1), (151, 7, 1.45))):
        for k in range(n):
            x = int((k + 0.5 + rr.uniform(-0.25, 0.25)) * 256 / n) + row * 13
            if abs((x % 256) - mcx) < 36 and row == 0: continue
            kind = kinds[rr.randrange(len(kinds))]
            hgt = int(rr.randrange(10, 16) * sz * (1.6 if kind == "obelisk" else 1.0))
            _headstone(d, far, x, base, kind, int(rr.randrange(6, 10) * sz) | 1, hgt, rr.choice((-3, -2, -1, 0, 1, 2, 3)), rr)
    # the fog: a low bank over the graves, thicker at the ground, dithered into the stones
    BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    for y in range(144, floor_top + 8):
        dens = (y - 144) / (floor_top + 8 - 144) * 0.6
        for x in range(256):
            if BAYER[y % 4][x % 4] / 16.0 < dens and far.getpixel((x, y)) != 0:
                far.putpixel((x, y), 14)
    # rain over the sky
    for y in range(0, 128):
        for x in range(256):
            if (x + (y // 4)) % 8 == 0 and far.getpixel((x, y)) in (1, 2):
                far.putpixel((x, y), 5 + (3 - (y % 4)))
    far_full = Image.new("P", (w, h), 0)
    far_full.paste(far, (0, 0)); far_full.paste(far, (256, 0))

    # ================= near (128 px repeat): a stone cross on a plinth, an iron lamp post
    near = Image.new("P", (128, h), 0)
    d = ImageDraw.Draw(near)
    cx_, base = 22, floor_top - 1
    d.rectangle([cx_ - 12, base - 14, cx_ + 12, base], fill=3, outline=1)      # the plinth
    d.line([(cx_ - 11, base - 13), (cx_ + 11, base - 13)], fill=4)
    d.rectangle([cx_ - 9, base - 22, cx_ + 9, base - 14], fill=2, outline=1)
    d.line([(cx_ - 8, base - 21), (cx_ + 8, base - 21)], fill=3)
    for t in range(base - 22, base - 96, -1):                          # the shaft, tapering
        half = 4 if t > base - 70 else 3
        d.line([(cx_ - half, t), (cx_ + half, t)], fill=3)
        near.putpixel((cx_ - half, t), 4); near.putpixel((cx_ + half, t), 1)
        near.putpixel((cx_ + half - 1, t), 2)
    for t in range(base - 84, base - 76):                              # the arms
        d.line([(cx_ - 16, t), (cx_ + 16, t)], fill=3)
    d.line([(cx_ - 16, base - 84), (cx_ + 16, base - 84)], fill=4)
    d.line([(cx_ - 16, base - 76), (cx_ + 16, base - 76)], fill=1)
    d.line([(cx_ - 17, base - 84), (cx_ - 17, base - 76)], fill=1); d.line([(cx_ + 17, base - 84), (cx_ + 17, base - 76)], fill=1)
    d.ellipse([cx_ - 9, base - 89, cx_ + 9, base - 71], outline=2)     # the ring of a celtic cross
    d.line([(cx_, base - 96), (cx_, base - 97)], fill=1)
    d.line([(cx_ - 3, base - 97), (cx_ + 3, base - 97)], fill=1)
    for _ in range(26):                                                # moss and lichen
        mx_, my_ = cx_ + rr.randrange(-11, 12), base - rr.randrange(0, 30)
        if near.getpixel((mx_, my_)) in (2, 3): near.putpixel((mx_, my_), 7)
    for t in range(base - 70, base - 22):                              # lamplight on its near face
        if t % 2: near.putpixel((cx_ + 3, t), 12)
    # the lamp post: a fluted iron pole, a bracket, a hanging lantern
    lx, lb = 86, floor_top - 1
    d.rectangle([lx - 4, lb - 6, lx + 4, lb], fill=5, outline=1)
    d.line([(lx - 1, lb - 6), (lx - 1, lb - 92)], fill=5); d.line([(lx, lb - 6), (lx, lb - 92)], fill=6)
    d.line([(lx + 1, lb - 6), (lx + 1, lb - 92)], fill=5)
    d.ellipse([lx - 3, lb - 96, lx + 3, lb - 90], fill=5, outline=1)
    d.line([(lx, lb - 86), (lx + 14, lb - 86)], fill=5); d.line([(lx + 2, lb - 80), (lx + 10, lb - 86)], fill=5)
    d.line([(lx + 13, lb - 86), (lx + 13, lb - 82)], fill=5)
    ly = lb - 80                                                       # the lantern
    d.polygon([(lx + 8, ly), (lx + 13, ly - 4), (lx + 18, ly)], fill=5, outline=1)
    d.rectangle([lx + 9, ly + 1, lx + 17, ly + 13], fill=13, outline=1)
    d.line([(lx + 13, ly + 1), (lx + 13, ly + 13)], fill=5)
    d.rectangle([lx + 8, ly + 14, lx + 18, ly + 15], fill=5)
    d.polygon([(lx + 11, ly + 12), (lx + 13, ly + 3), (lx + 15, ly + 12)], fill=8)
    d.polygon([(lx + 12, ly + 12), (lx + 13, ly + 6), (lx + 14, ly + 12)], fill=9)
    near.putpixel((lx + 13, ly + 10), 11); near.putpixel((lx + 13, ly + 9), 10)
    # floor: a muddy path through wet grass, rows deepening toward the camera
    edges, y, step = [floor_top], floor_top, 4.0
    while y < h:
        y += int(step); step *= 1.5; edges.append(min(y, h))
    path_l, path_r = 30, 98                                            # (the path runs across the repeat)
    for i, (y0, y1) in enumerate(zip(edges, edges[1:])):
        for yy in range(y0, y1):
            for x in range(128):
                wob = int(3 * math.sin(x * math.pi / 16 + yy * 0.08))
                on_path = yy < feet_y + 16 and yy > floor_top + 6
                if on_path:
                    c = 3 if math.sin(x * math.pi / 8 + yy / 2.1) + math.sin(x * math.pi / 32 - yy / 3.7) > 0.3 else 2
                else:
                    c = 5 if ((x + wob) // 6 + yy) % 3 == 0 else 4
                near.putpixel((x, yy), c)
        for _ in range(12 + i * 8):                                    # gravel, leaves
            gx, gy = rr.randrange(128), rr.randrange(y0, max(y0 + 1, y1))
            if gy < h: near.putpixel((gx, gy), 6 if rr.random() < 0.6 else 7)
    for x in range(128):                                               # the path's edges, ragged
        e1 = floor_top + 6 + int(2 * math.sin(x * math.pi / 16))
        e2 = feet_y + 16 + int(3 * math.sin(x * math.pi / 32 + 1))
        near.putpixel((x, e1), 1); near.putpixel((x, min(h - 1, e2)), 1)
        for yy in range(e2 + 1, min(h, e2 + 4)):
            if (x + yy) % 3 == 0: near.putpixel((x, yy), 5)
        for k in range(3):                                             # blades of grass at the far edge
            if (x * 5 + k) % 7 == 0: near.putpixel((x, e1 - 1 - k), 5 if k < 2 else 4)
    def puddle(cx_, cy_, rx_, ry_):
        for yy in range(cy_ - ry_, cy_ + ry_ + 1):
            for xx in range(cx_ - rx_, cx_ + rx_ + 1):
                q = ((xx - cx_) / rx_) ** 2 + ((yy - cy_) / ry_) ** 2
                if q <= 1 and floor_top < yy < h:
                    near.putpixel((xx % 128, yy), 8 + min(3, int((1 - q) * 3.2 + ((xx + yy) % 2) * 0.6)))
    puddle(46, feet_y + 6, 16, 3); puddle(108, feet_y - 10, 9, 2); puddle(76, floor_top + 10, 7, 1)
    # the open grave in the foreground: a black pit, its earth heaped beside it
    gx0, gy0 = 60, feet_y + 22
    for yy in range(gy0, min(h, gy0 + 9)):
        for xx in range(gx0, gx0 + 40):
            near.putpixel((xx, yy), 1)
        near.putpixel((gx0, yy), 13); near.putpixel((gx0 + 39, yy), 13)
    for xx in range(gx0, gx0 + 40): near.putpixel((xx, gy0), 13); near.putpixel((xx, gy0 + 1), 13 if xx % 2 else 1)
    for yy in range(gy0 - 6, gy0 + 12):                                # the heap of earth
        for xx in range(gx0 + 44, gx0 + 66):
            q = ((xx - gx0 - 55) / 11) ** 2 + ((yy - gy0 - 6) / 8) ** 2
            if q <= 1 and yy < h: near.putpixel((xx % 128, yy), 13 if (xx + yy) % 3 else 3)
    for yy in range(feet_y + 4, feet_y + 12):                          # an old stain on the path
        for xx in range(6, 30):
            q = ((xx - 18) / 12) ** 2 + ((yy - feet_y - 8) / 3.5) ** 2
            if q <= 1 and (q < 0.6 or (xx + yy) % 2): near.putpixel((xx, yy), 12)
    near_full = Image.new("P", (w, h), 0)
    for x in range(0, w, 128):
        near_full.paste(near, (x, 0))
    _preview(far_full, near_full, floor_top)
    return far_full, FAR_PAL, near_full, NEAR_PAL, FLOOR_PAL, _anims()

def _preview(far, near, floor_top, flash=0.0):
    import os
    out = Image.new("RGB", (256, 224))
    for y in range(224):
        for x in range(256):
            n = near.getpixel((x + 128, y + 1))
            if n: c = (FLOOR_PAL if y + 1 >= floor_top else NEAR_PAL)[n]
            else: c = FAR_PAL[far.getpixel((x + 128, y + 1))]
            out.putpixel((x, y), c)
    out.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "preview", "stage_graveyard.png"))

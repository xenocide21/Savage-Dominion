"""Stage art: THE THRONE OF ETERNITY, the Sovereign's Great Hall (hidden: not in the arena
select; the tournament's last fight, against The Sovereign, is always here).  Drawn
procedurally, original art.

draw(w, h, floor_top, feet_y) -> far image, far palette, near image, near palette,
floor palette, palette animations.

The hall is seen from the side, the throne at its far end: on its raised platform at the
far edge of the floor, dead centre (world x = 0), so it stands behind the fighters in every
fight, and in the introduction The Sovereign sits on it (src/throne.s).  The layers are
symmetrical about the centre and laid out for the whole camera range (far: x 69..443 of
512 seen, near: 22..490), not repeated.

Far (BG palette 2, CGRAM 32-47): the hall's back wall of black marble under gothic vaults
ribbed in gold; four tall stained-glass windows (the Emperor's victories: a crowned figure
over kneeling armies, in crimson, violet, gold and blue) and a great rose window above the
throne; statues of past emperors in niches between them; black marble pillars.
Near (palette 3): the throne - a towering black-and-gold seat, its back crowned with gold
spikes, a crimson panel, an otherworldly field around the platform - on three steps; four
gold braziers burning along the far edge of the floor.
Floor (palette 4): polished black marble with gold inlay, the long crimson carpet running
from the camera to the throne, gold-trimmed; the braziers' light on the stone.

Palette animations (3 channels):
  far 8-11   the light through the glass breathing; 12 the glass's cracks (hidden: the lead's
             colour) and 14 the dimensional energy (hidden: the wall's shadow) are set by
             the introduction's surge, not here (src/throne.s writes them)
  near 8-11  the brazier flames
  floor 10-11 their light on the marble
"""
import math, random
from PIL import Image, ImageDraw

FAR_PAL = [(0, 0, 0),
    (8, 6, 14), (22, 18, 30), (40, 34, 52), (70, 62, 88),             # 1 deep shadow, 2-4 black marble: dark, mid, sheen
    (110, 78, 22), (190, 146, 46), (250, 214, 110),                   # 5-7 gold: dark, mid, bright
    (168, 22, 40), (112, 40, 172), (232, 172, 44), (32, 52, 166),     # 8-11 glass: crimson, violet, gold, blue
    (16, 10, 24),                                                     # 12 the glass's cracks (= the lead until the surge)
    (92, 88, 104),                                                    # 13 statue stone
    (22, 18, 30),                                                     # 14 dimensional energy (= the wall until the surge)
    (16, 10, 24)]                                                     # 15 lead came

NEAR_PAL = [(0, 0, 0),
    (6, 4, 10), (24, 20, 32), (44, 38, 58), (78, 70, 96),             # 1 ink, 2-4 black marble / lacquer
    (116, 82, 24), (196, 150, 48), (252, 218, 118),                   # 5-7 gold
    (170, 60, 16), (240, 130, 34), (255, 204, 90), (255, 244, 196),   # 8-11 brazier flames
    (128, 14, 30), (40, 14, 44),                                      # 12 crimson velvet, 13 the field (dim until the surge)
    (120, 76, 40), (0, 0, 0)]                                         # 14 firelight on marble

FLOOR_PAL = [(0, 0, 0),
    (6, 4, 10), (18, 14, 24), (30, 26, 40), (52, 46, 66),             # 1 seam, 2-3 black marble, 4 its vein
    (120, 86, 26), (200, 156, 52),                                    # 5-6 gold inlay
    (86, 8, 20), (140, 16, 32), (210, 160, 60),                       # 7-8 carpet, 9 its gold trim
    (92, 56, 26), (150, 96, 40),                                      # 10-11 brazier light on the marble
    (90, 16, 22), (60, 20, 70), (0, 0, 0), (0, 0, 0)]                 # 12 old blood, 13 violet glow

FRAMES, TICKS = 64, 4
CX = 256                       # the hall's centre in both layers (world x = 0 at camX = 0)
PLAT_TOP = 128                 # the throne platform's top (screen line, at the floor's far edge)

def _anims():
    far = []
    for f in range(FRAMES):
        k = 0.88 + 0.12 * math.sin(f / FRAMES * 2 * math.pi)
        cols = [tuple(min(255, int(c * k)) for c in FAR_PAL[8 + i]) for i in range(4)]
        far.append(cols)
    flick = [(0, 1.0), (1, 0.9), (0, 1.05), (2, 0.85), (1, 0.97), (3, 0.9), (0, 1.0), (2, 0.94)]
    fire = [[tuple(min(255, int(c * kk)) for c in NEAR_PAL[8 + (i + s) % 4]) for i in range(4)] for s, kk in flick]
    glow = [[tuple(min(255, int(c * kk)) for c in FLOOR_PAL[10 + i]) for i in range(2)] for _, kk in flick]
    return [(32 + 8, TICKS, far), (48 + 8, 5, fire), (64 + 10, 5, glow)]

def _sym(img, x0, x1):
    """mirror the left half [x0, CX) onto the right [CX, x1)"""
    for y in range(img.height):
        for x in range(x0, CX):
            img.putpixel((2 * CX - 1 - x, y), img.getpixel((x, y)))

def _window(img, d, cx_, top, bot, hw, scene):
    """a tall lancet window of stained glass: lead came, a pointed head, a scene in the glass"""
    px = img.load()
    for y in range(top, bot + 1):
        if y < top + hw * 2:
            t = (y - top) / (hw * 2.0)
            half = int(hw * math.sqrt(max(0.0, 1 - (1 - t) ** 2)))
        else:
            half = hw
        for x in range(cx_ - half - 2, cx_ + half + 3):
            if abs(x - cx_) > half: px[x, y] = 6 if abs(x - cx_) == half + 1 else 5   # its gold frame
            else:
                # glass: a field of the scene's colour, quarried by the lead every 6 px
                c = scene(x - cx_, y - top)
                if (x - cx_ + hw) % 6 == 0 or (y - top) % 9 == 0: c = 15
                px[x, y] = c
    # cracks, hidden in the lead's colour until the surge reveals them
    rr = random.Random(top)                                 # (the same cracks in every window: they pack)
    for _ in range(3):
        x, y = cx_ + rr.randrange(-hw + 1, hw), top + rr.randrange(hw * 2, bot - top - 4)
        for _ in range(14):
            if abs(x - cx_) <= hw - 1 and top + hw * 2 <= y < bot and px[x, y] != 15: px[x, y] = 12
            x += rr.choice((-1, 0, 1)); y += rr.choice((1, 1, 0, -1))
    for x in range(cx_ - hw - 2, cx_ + hw + 3): px[x, bot + 1] = 6; px[x, bot + 2] = 5

def _victory(dx, dy):
    """a window's scene: a crowned figure in violet over a field of kneeling crimson, a gold sky"""
    if dy < 18: return 10 if (dx + dy) % 5 else 7           # the gold sky (a glint now and then)
    if abs(dx) <= 2 and 20 <= dy < 46: return 9 if dy > 24 else 10   # the Emperor: crown, robe
    if abs(dx) <= 4 and 28 <= dy < 36: return 9             # (his arms out)
    if dy >= 48: return 8 if (dx + dy // 3) % 4 else 11     # the kneeling armies
    return 11                                               # the blue of the field

def draw(w, h, floor_top, feet_y):
    rr = random.Random(77)
    # ================= far: the back wall (left half drawn, mirrored)
    far = Image.new("P", (w, h), 2)
    d = ImageDraw.Draw(far)
    # marble veining in the wall, periodic so it packs
    for y in range(0, floor_top + 8):
        for x in range(0, w):
            v = math.sin(x * math.pi / 16 + y * math.pi / 8) + math.sin(y * math.pi / 16 - x * math.pi / 32)
            if v > 1.55: far.putpixel((x, y), 3)
    # the vaults: pointed arches springing from the pillars, ribbed in gold
    for k in range(-4, 5):
        ax = CX + k * 64
        for x in range(ax - 32, ax + 33):
            t = abs(x - ax) / 32.0
            yv = int(6 + 26 * (t ** 1.6))
            for y in range(0, yv): far.putpixel((x % w, y), 1)
            far.putpixel((x % w, yv), 6); far.putpixel((x % w, yv + 1), 5)
    # pillars between the bays: black marble shafts with gold capitals and bases
    for k in range(-4, 5):
        px_ = CX + k * 64 - 32
        if not (0 <= px_ - 8 and px_ + 8 < w): continue
        d.rectangle([px_ - 6, 30, px_ + 6, floor_top + 7], fill=2)
        d.line([(px_ - 5, 30), (px_ - 5, floor_top + 7)], fill=4)
        d.line([(px_ - 2, 30), (px_ - 2, floor_top + 7)], fill=3)
        d.line([(px_ + 5, 30), (px_ + 5, floor_top + 7)], fill=1)
        d.rectangle([px_ - 8, 30, px_ + 8, 35], fill=6); d.line([(px_ - 8, 35), (px_ + 8, 35)], fill=5)
        d.line([(px_ - 8, 30), (px_ + 8, 30)], fill=7)
        d.rectangle([px_ - 8, floor_top - 2, px_ + 8, floor_top + 7], fill=5); d.line([(px_ - 8, floor_top - 2), (px_ + 8, floor_top - 2)], fill=6)
    # windows in the odd bays (two each side), statues of past emperors in the even ones
    for k in (-3, -1, 1, 3):
        _window(far, d, CX + k * 64, 44, 118, 9, _victory)
    for k in (-4, -2, 2, 4):
        sx = CX + k * 64
        d.rectangle([sx - 13, 52, sx + 13, 126], fill=1)               # the niche
        d.pieslice([sx - 13, 40, sx + 13, 64], 180, 360, fill=1)
        d.arc([sx - 14, 39, sx + 14, 65], 180, 360, fill=6)
        # the statue: a robed, crowned emperor, a sword point-down before him
        d.rectangle([sx - 10, 118, sx + 10, 126], fill=13); d.line([(sx - 10, 118), (sx + 10, 118)], fill=4)
        d.polygon([(sx - 7, 117), (sx - 5, 74), (sx + 5, 74), (sx + 7, 117)], fill=13)
        d.line([(sx + 5, 74), (sx + 7, 117)], fill=3)
        d.ellipse([sx - 4, 62, sx + 4, 73], fill=13)
        for t in (-3, 0, 3): d.line([(sx + t, 62), (sx + t, 58)], fill=6)
        d.line([(sx - 3, 62), (sx + 3, 62)], fill=6)
        d.line([(sx, 84), (sx, 112)], fill=4); d.line([(sx - 4, 84), (sx + 4, 84)], fill=6)
        d.line([(sx - 6, 80), (sx - 1, 86)], fill=3); d.line([(sx + 6, 80), (sx + 1, 86)], fill=3)
    # the great rose window above the throne
    rx, ry, R = CX, 52, 26
    for y in range(ry - R - 3, ry + R + 4):
        for x in range(rx - R - 3, rx + R + 4):
            q = math.hypot(x - rx + 0.5, y - ry + 0.5)
            if R < q <= R + 3: far.putpixel((x, y), 6 if q < R + 2 else 5)
            elif q <= R:
                a = math.atan2(y - ry, x - rx + 0.5)
                sp = (a + math.pi) / (2 * math.pi) * 16
                if abs(sp % 1 - 0.5) > 0.44 or abs(q - 8) < 0.7 or abs(q - 17) < 0.7: c = 15
                elif q < 8: c = 10
                elif q < 17: c = (9, 8)[int(sp) % 2]
                else: c = (11, 9, 8, 9)[int(sp) % 4]
                far.putpixel((x, y), c)
    for _ in range(4):                                                  # its hidden cracks
        x, y = rx + rr.randrange(-14, 15), ry + rr.randrange(-14, 15)
        for _ in range(18):
            if math.hypot(x - rx, y - ry) < R and far.getpixel((x, y)) != 15: far.putpixel((x, y), 12)
            x += rr.choice((-1, 0, 1)); y += rr.choice((-1, 0, 1))
    # dimensional energy, hidden in the wall's colour: rivers of it down the wall and up the
    # vault ribs (the surge lights them)
    for k in range(-3, 4):
        x = CX + k * 64 + 20
        y = 40
        while y < floor_top + 6:
            x += math.sin(y / 6.0) * 1.2
            for dx in (0, 1):
                xi = int(x) + dx
                if 0 <= xi < w and far.getpixel((xi, y)) in (2, 3): far.putpixel((xi, y), 14)
            y += 1
    # the wall's foot in shadow
    for y in range(floor_top - 6, floor_top + 8):
        for x in range(w):
            if far.getpixel((x, y)) in (2, 3, 14): far.putpixel((x, y), 1 if (x + y) % 2 else 2)

    # ================= near: the throne on its platform, the braziers; the floor below
    near = Image.new("P", (w, h), 0)
    d = ImageDraw.Draw(near)
    # the platform: three steps up to the throne
    for i, (y0, hw) in enumerate(((floor_top - 8, 70), (floor_top - 16, 56), (PLAT_TOP, 44))):
        y1 = floor_top - 1 if i == 0 else (floor_top - 9 if i == 1 else floor_top - 17)
        d.rectangle([CX - hw, y0, CX + hw - 1, y1], fill=2)
        d.line([(CX - hw, y0), (CX + hw - 1, y0)], fill=6)
        d.line([(CX - hw, y0 + 1), (CX + hw - 1, y0 + 1)], fill=5)
        d.line([(CX - hw, y0), (CX - hw, y1)], fill=4)
        d.line([(CX + hw - 1, y0), (CX + hw - 1, y1)], fill=1)
        for x in range(CX - hw + 1, CX + hw - 1):                       # the carpet runs up the steps
            if abs(x - CX + 0.5) < 9 - i:
                for y in range(y0 + 1, y1 + 1): near.putpixel((x, y), 12)
    # the throne: back, crest, armrests, seat
    bt, st = 54, PLAT_TOP - 14                                          # top of the back, the seat's front
    d.rectangle([CX - 15, bt + 8, CX + 14, PLAT_TOP - 1], fill=2)       # the back
    d.line([(CX - 15, bt + 8), (CX - 15, PLAT_TOP - 1)], fill=6); d.line([(CX + 14, bt + 8), (CX + 14, PLAT_TOP - 1)], fill=6)
    d.rectangle([CX - 10, bt + 14, CX + 9, st - 6], fill=12)            # the crimson panel
    d.line([(CX - 10, bt + 14), (CX + 9, bt + 14)], fill=6); d.line([(CX - 10, st - 6), (CX + 9, st - 6)], fill=6)
    for y in range(bt + 16, st - 6, 4):                                 # (its tufting)
        near.putpixel((CX - 5, y), 1); near.putpixel((CX + 4, y + 2), 1)
    for k in range(-3, 4):                                              # the crest: a crown of gold spikes
        sx = CX + k * 5
        top = bt - (12 if k == 0 else 8 if abs(k) == 1 else 5 if abs(k) == 2 else 2)
        d.polygon([(sx - 2, bt + 8), (sx, top), (sx + 2, bt + 8)], fill=6)
        near.putpixel((sx, top), 7); near.putpixel((sx, top + 1), 7)
    d.rectangle([CX - 15, bt + 6, CX + 14, bt + 9], fill=5); d.line([(CX - 15, bt + 6), (CX + 14, bt + 6)], fill=7)
    near.putpixel((CX, bt - 2), 12); near.putpixel((CX - 1, bt - 1), 12); near.putpixel((CX, bt - 1), 7)   # a stone in it
    for sgn in (-1, 1):                                                  # the armrests: lion-headed, gold-capped
        ax = CX + sgn * 20
        d.rectangle([ax - 4, st - 4, ax + 3, PLAT_TOP - 1], fill=2)
        d.line([(ax - 4, st - 4), (ax + 3, st - 4)], fill=6)
        d.rectangle([ax - 5, st - 7, ax + 4, st - 4], fill=6); near.putpixel((ax + sgn * 4, st - 6), 1)
        d.line([(ax - 4 if sgn < 0 else ax + 3, st - 3), (ax - 4 if sgn < 0 else ax + 3, PLAT_TOP - 1)], fill=4 if sgn < 0 else 1)
    d.rectangle([CX - 15, st, CX + 14, st + 3], fill=12); d.line([(CX - 15, st), (CX + 14, st)], fill=6)   # the seat
    d.rectangle([CX - 15, st + 4, CX + 14, PLAT_TOP - 1], fill=1)
    # the field: a faint ring of dim violet around the platform (the surge lights it)
    for a in range(0, 360, 3):
        r = math.radians(a)
        x = CX + int(62 * math.cos(r)); y = PLAT_TOP - 10 + int(36 * math.sin(r))
        if y < floor_top - 2 and near.getpixel((x, y)) == 0 and a % 9 == 0: near.putpixel((x, y), 13)
    # braziers: tall gold tripods with fire bowls, two each side
    for bx in (CX - 152, CX - 104, CX + 104, CX + 152):
        by = floor_top - 1
        d.polygon([(bx - 7, by), (bx, by - 10), (bx + 7, by)], fill=5)
        d.line([(bx, by - 10), (bx, by - 34)], fill=6); d.line([(bx + 1, by - 10), (bx + 1, by - 34)], fill=5)
        d.line([(bx - 6, by), (bx - 1, by - 8)], fill=6); d.line([(bx + 6, by), (bx + 2, by - 8)], fill=5)
        d.pieslice([bx - 9, by - 44, bx + 10, by - 30], 0, 180, fill=5)
        d.line([(bx - 9, by - 37), (bx + 10, by - 37)], fill=7)
        for t in range(-7, 9):                                           # the fire
            hgt = int(10 + 6 * math.cos(t / 3.0) + (3 if t % 4 == 0 else 0))
            for y in range(hgt):
                c = 8 if y > hgt * 0.6 else 9 if y > hgt * 0.3 else 10 if y > 2 else 11
                if abs(t) > 6 and y > hgt * 0.5: continue
                near.putpixel((bx + t, by - 38 - y), c if (t + y) % 5 else 9)
        for y in range(by - 30, by):                                     # its light on the throne's steps
            if y % 3 == 0: near.putpixel((bx + (11 if bx < CX else -11), y), 14)
    # ---------------- floor: polished black marble, gold inlay, the crimson carpet
    edges, y, step = [floor_top], floor_top, 4.0
    while y < h:
        y += int(step); step *= 1.5; edges.append(min(y, h))
    kf = lambda yy: (yy + 1 - 124) / float(feet_y - 124)                # perspective factor (1.0 at the feet)
    for i, (y0, y1) in enumerate(zip(edges, edges[1:])):
        for yy in range(y0, y1):
            for x in range(w):
                c = 3 if ((x // 32) + i) % 2 else 2
                if math.sin(x * math.pi / 8 + yy / 3.0) + math.sin(x * math.pi / 32 - yy / 5.0) > 1.4: c = 4
                near.putpixel((x, yy), c)
        for x in range(w): near.putpixel((x, y0), 5 if x % 2 else 6)  # gold inlay between the courses
        for x in range(0, w, 32):
            for yy in range(y0, y1): near.putpixel((x, yy), 5)
    for yy in range(floor_top, h):                                       # the carpet, narrowing to the throne
        half = 20 * kf(yy) + 6 * (1 - kf(yy))
        for x in range(int(CX - half - 3), int(CX + half + 3)):
            dx = abs(x - CX + 0.5)
            if dx <= half - 2: near.putpixel((x, yy), 8 if (yy // 3 + x // 6) % 5 else 7)
            elif dx <= half: near.putpixel((x, yy), 9)
            elif dx <= half + 1: near.putpixel((x, yy), 1)
    for bx in (CX - 152, CX - 104, CX + 104, CX + 152):                  # the braziers' light on the marble
        for yy in range(floor_top + 1, floor_top + 20):
            spread = int((yy - floor_top) * 1.4) + 4
            for x in range(bx - spread, bx + spread + 1):
                if (x + yy) % 3 == 0 and near.getpixel((x, yy)) in (2, 3, 4):
                    near.putpixel((x, yy), 10 if yy - floor_top < 10 else 11 if (x + yy) % 2 else 10)
    for yy in range(feet_y + 8, feet_y + 16):                            # an old stain off the carpet
        for xx in range(CX + 60, CX + 92):
            q = ((xx - CX - 76) / 16) ** 2 + ((yy - feet_y - 12) / 3.6) ** 2
            if q <= 1 and (q < 0.6 or (xx + yy) % 2): near.putpixel((xx, yy), 12)
    _preview(far, near, floor_top)
    return far, FAR_PAL, near, NEAR_PAL, FLOOR_PAL, _anims()

def _preview(far, near, floor_top):
    import os
    out = Image.new("RGB", (256, 224))
    for y in range(224):
        for x in range(256):
            n = near.getpixel((x + 128, y + 1))
            if n: c = (FLOOR_PAL if y + 1 >= floor_top else NEAR_PAL)[n]
            else: c = FAR_PAL[far.getpixel((x + 128, y + 1))]
            out.putpixel((x, y), c)
    out.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "preview", "stage_throne.png"))

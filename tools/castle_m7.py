#!/usr/bin/env python3
"""THE THRONE OF ETERNITY, outside: the Emperor's castle as a Mode 7 plane (src/throne.s).

One 1024 x 1024 Mode 7 map, in world units (hu: the fighters' own):
  map y 0 .. FACADE_B  the castle's front, standing up (seen head on; scaled with the
                        camera's distance, in the lines above the facade's foot)
  map y FACADE_B ..    the ground in front of it (seen in perspective, line by line: the
                        HDMA tables of throne.s, from FLOOR_A / FLOOR_Z here), the great
                        stair and the crimson carpet running from the camera to the doors
x 512 is the castle's axis (the fighter walks up it, world z = 0).  Outside the map the
backdrop shows: the storm sky (COLDATA per line: SKY_TAB).

The castle: black stone, gold ornament; a central keep with the great doors at the top of
a flight of steps, two towers with spired roofs, lower curtain walls with battlements;
gothic windows burning violet and gold; crimson banners; two colossal statues of emperors
flanking the stair; two imperial guards with halberds either side of the doors.

The doors and the guards change in the map itself (patches of map rows, written in the
NMI): DOOR_STAGES (shut, opening, opening, open: the dark hall beyond with a glow of fire)
and GUARD_STAGES (at their posts, stepping aside, aside).

Colours: CGRAM 32-79 only (the arena's palettes, which loadStage restores afterwards), so
BG palette 0 (the HUD) and the OBJ palettes are untouched.  Tiles: at most 256 (8bpp),
tile 0 empty (the sky shows through).
"""
import math, os, random
from PIL import Image, ImageDraw

W = H = 1024
FACADE_B = 560                  # the facade's foot (map y)
CX = 512
CGBASE = 32                     # the first CGRAM entry used
F, CAMH2 = 259, 80              # the fighters' focal length (px) and camera height (hu)

PAL = [None,
    (10, 9, 16), (20, 18, 28), (32, 29, 42), (46, 42, 58), (64, 60, 78), (86, 82, 100),   # 1-6 black stone, darkest .. lit
    (96, 66, 20), (160, 118, 36), (222, 178, 70), (255, 228, 140),                        # 7-10 gold
    (90, 10, 24), (140, 18, 36), (196, 40, 52),                                           # 11-13 crimson
    (70, 30, 120), (140, 70, 210), (255, 190, 90), (255, 236, 180),                       # 14-15 window violet, 16-17 window fire
    (36, 30, 26), (60, 46, 34), (90, 68, 46),                                             # 18-20 the doors' wood
    (6, 4, 10), (60, 24, 10), (170, 70, 20),                                              # 21 the hall's dark, 22-23 its fire glow
    (54, 56, 70), (92, 94, 110), (150, 152, 166),                                         # 24-26 steel (guards), statue stone
    (24, 22, 30), (34, 32, 40), (48, 46, 56), (70, 68, 78),                               # 27-30 paving
    (110, 112, 124),                                                                      # 31 statue light
    (28, 24, 46),                                                                         # 32 far mountains
    (20, 14, 30), (40, 24, 60), (80, 40, 120),                                            # 33-35 the field of dimensional light (spare)
]
NCOL = len(PAL) - 1
assert NCOL <= 47

def _rect(d, x0, y0, x1, y1, c):
    d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=c)

def _stone(img, x0, y0, x1, y1, base=3, seed=1, course=16, block=32):
    """a wall of black stone blocks: courses, staggered joints, a lit top edge per course"""
    d = ImageDraw.Draw(img)
    _rect(d, x0, y0, x1, y1, base)
    for y in range(y0 - (y0 % course), y1, course):
        if y >= y0: d.line([(x0, y), (x1 - 1, y)], fill=2)
        if y + 1 >= y0 and y + 1 < y1: d.line([(x0, y + 1), (x1 - 1, y + 1)], fill=base + 1)
        off = (block // 2) if (y // course) % 2 else 0
        for x in range(x0 - (x0 % block) + off, x1, block):
            if x0 <= x < x1:
                d.line([(x, max(y0, y)), (x, min(y1 - 1, y + course - 1))], fill=2)

def _window(d, cx, top, w, h, lit=15):
    """a tall gothic window: a gold frame, a pointed head, burning glass, a mullion"""
    hw = w // 2
    d.rectangle([cx - hw - 3, top + hw, cx + hw + 2, top + h + 2], fill=8)
    d.pieslice([cx - hw - 3, top - 3, cx + hw + 2, top + 2 * hw + 2], 180, 360, fill=8)
    d.rectangle([cx - hw, top + hw, cx + hw - 1, top + h], fill=lit)
    d.pieslice([cx - hw, top, cx + hw - 1, top + 2 * hw], 180, 360, fill=lit)
    d.line([(cx, top + 4), (cx, top + h)], fill=1)
    for y in range(top + hw + 8, top + h, 16): d.line([(cx - hw, y), (cx + hw - 1, y)], fill=1)
    d.rectangle([cx - hw, top + h - 10, cx + hw - 1, top + h], fill=16 if lit == 15 else 14)

def _battlements(d, x0, x1, y, h=16, w=16, c=4):
    for x in range(x0, x1, w * 2):
        d.rectangle([x, y - h, x + w - 1, y], fill=c)
        d.line([(x, y - h), (x + w - 1, y - h)], fill=5)

def _spire(d, cx, base, w, h):
    d.polygon([(cx - w // 2, base), (cx, base - h), (cx + w // 2, base)], fill=2)
    d.polygon([(cx - w // 2, base), (cx, base - h), (cx - w // 8, base)], fill=3)
    d.line([(cx, base - h), (cx, base - h - 24)], fill=8)
    d.ellipse([cx - 4, base - h - 30, cx + 4, base - h - 22], fill=9)

def _figure(d, cx, foot, h, robe, trim, kind):
    """a standing figure, front on: an emperor's statue (kind 's') or a guard ('g')"""
    hw = h // 7
    hd = h // 9
    d.polygon([(cx - hw * 2, foot), (cx - hw, foot - h * 0.62), (cx + hw, foot - h * 0.62), (cx + hw * 2, foot)], fill=robe)
    d.rectangle([cx - hw * 1.3, foot - h * 0.86, cx + hw * 1.3, foot - h * 0.6], fill=robe)   # the chest
    d.ellipse([cx - hd * 0.8, foot - h, cx + hd * 0.8, foot - h + hd * 1.6], fill=robe)       # the head
    d.line([(cx - hw * 2, foot), (cx - hw, foot - h * 0.62)], fill=trim)
    d.line([(cx, foot - h * 0.6), (cx, foot - 2)], fill=trim)
    if kind == "s":                                             # a crown, a sword point-down
        for t in (-1, 0, 1): d.line([(cx + t * hd * 0.6, foot - h - hd * 0.5), (cx + t * hd * 0.6, foot - h + 2)], fill=9)
        d.line([(cx - hd, foot - h + 2), (cx + hd, foot - h + 2)], fill=9)
        d.rectangle([cx - 2, foot - h * 0.55, cx + 2, foot - h * 0.08], fill=26)
        d.line([(cx - hw, foot - h * 0.55), (cx + hw, foot - h * 0.55)], fill=9)
    else:                                                       # a crested helm, a halberd
        d.rectangle([cx - hd, foot - h - hd * 0.4, cx + hd, foot - h + hd * 0.2], fill=26)
        d.polygon([(cx - 2, foot - h - hd * 0.4), (cx, foot - h - hd * 1.5), (cx + 2, foot - h - hd * 0.4)], fill=12)
        hx = cx + hw * 2 + 4
        d.line([(hx, foot), (hx, foot - h * 1.18)], fill=19)
        d.polygon([(hx, foot - h * 1.18), (hx + 10, foot - h * 1.08), (hx, foot - h * 1.0)], fill=26)
        d.polygon([(hx, foot - h * 1.24), (hx + 2, foot - h * 1.18), (hx - 2, foot - h * 1.18)], fill=26)

DOOR_HW, DOOR_TOP = 56, 330     # the doors: half width, top of the arch (map y)
GUARD_X, GUARD_H = 92, 124      # the guards: distance either side of the axis, height
GUARD_STEP = 24                 # ... how far a step aside takes them

def _door(img, stage):
    """the great doors: shut (0) .. open (3): each leaf swings in to its hinge, the dark
    hall behind with a glow of fire low down"""
    d = ImageDraw.Draw(img)
    x0, x1, y0, y1 = CX - DOOR_HW, CX + DOOR_HW, DOOR_TOP, FACADE_B
    # the opening behind: the hall's dark, its far fires
    d.rectangle([x0, y0 + DOOR_HW, x1 - 1, y1 - 1], fill=21)
    d.pieslice([x0, y0, x1 - 1, y0 + 2 * DOOR_HW], 180, 360, fill=21)
    for y in range(y1 - 60, y1):
        for x in range(x0, x1):
            k = (y - (y1 - 60)) / 60.0
            if (x + y) % 3 == 0 and k > 0.3: img.putpixel((x, y), 22 if k < 0.8 else 23)
    leaf = DOOR_HW * (3 - stage) // 3                           # each leaf's visible width
    for side in (-1, 1):
        hx = x0 if side < 0 else x1 - 1                         # its hinge
        if leaf <= 0: continue
        xa, xb = (hx, hx + leaf) if side < 0 else (hx - leaf + 1, hx + 1)
        for y in range(y0, y1):
            for x in range(xa, xb):
                if img.getpixel((x, y)) not in (21, 22, 23): continue
                u = (x - xa) / max(1, leaf)                      # across the leaf
                c = 19 if int(u * 6) % 2 else 18
                if (y - y0) % 40 < 3: c = 8                     # gold bands
                if ((x - xa) % 12 == 6) and (y - y0) % 40 == 20: c = 9   # studs
                img.putpixel((x, y), c)
        edge = xb - 1 if side < 0 else xa
        for y in range(y0, y1):
            if img.getpixel((edge, y)) in (18, 19, 8, 9): img.putpixel((edge, y), 20)
    # the arch's gold frame over all
    d.arc([x0 - 4, y0 - 4, x1 + 3, y0 + 2 * DOOR_HW + 4], 180, 360, fill=9, width=4)
    d.rectangle([x0 - 4, y0 + DOOR_HW, x0 - 1, y1 - 1], fill=8)
    d.rectangle([x1, y0 + DOOR_HW, x1 + 3, y1 - 1], fill=8)

def _guards(img, stage):
    d = ImageDraw.Draw(img)
    for side in (-1, 1):
        gx = CX + side * (GUARD_X + GUARD_STEP * stage)
        _figure(d, gx, FACADE_B - 1, GUARD_H, 24, 25, "g")

# the rectangles the patches cover (map units, tile aligned)
DOOR_RECT = ((CX - DOOR_HW - 8) // 8 * 8, (DOOR_TOP - 8) // 8 * 8, (CX + DOOR_HW + 8 + 7) // 8 * 8, FACADE_B)
GUARD_RECT = ((CX - GUARD_X - 2 * GUARD_STEP - 40) // 8 * 8, (FACADE_B - GUARD_H - 60) // 8 * 8,
              (CX + GUARD_X + 2 * GUARD_STEP + 48 + 7) // 8 * 8, FACADE_B)

def _castle():
    img = Image.new("P", (W, FACADE_B), 0)
    d = ImageDraw.Draw(img)
    # far mountains behind it all (a silhouette band low in the sky)
    for x in range(W):                                          # (periodic: it packs)
        y = int(296 + 16 * math.sin(x * math.pi / 64) + 8 * math.sin(x * math.pi / 16))
        d.line([(x, y), (x, FACADE_B - 1)], fill=32)
    # the curtain walls
    _stone(img, 0, 300, 232, FACADE_B, base=3, seed=2)
    _stone(img, 792, 300, W, FACADE_B, base=3, seed=3)
    _battlements(d, 0, 232, 300); _battlements(d, 792, W, 300)
    for wx in (64, 152, 872, 960): _window(d, wx, 384, 24, 88, lit=14)
    # the towers
    for tx0, tx1 in ((232, 352), (672, 792)):
        _stone(img, tx0, 110, tx1, FACADE_B, base=2, seed=4)
        d.line([(tx0, 110), (tx0, FACADE_B)], fill=4); d.line([(tx1 - 1, 110), (tx1 - 1, FACADE_B)], fill=1)
        _battlements(d, tx0, tx1, 110, h=12, w=12, c=3)
        _spire(d, (tx0 + tx1) // 2, 98, 128, 96)
        for wy in (168, 304): _window(d, (tx0 + tx1) // 2, wy, 28, 80)
        for y in (152, 264, 400): d.rectangle([tx0, y, tx1 - 1, y + 3], fill=8)
    # the keep
    _stone(img, 352, 160, 672, FACADE_B, base=3, seed=5)
    _battlements(d, 352, 672, 160, h=14, w=16, c=4)
    for y in (200, 320): d.rectangle([352, y, 671, y + 3], fill=8); d.line([(352, y), (671, y)], fill=9)
    _spire(d, CX, 146, 80, 110)
    # over the doors: the imperial crest, a great gold crown on a crimson field
    d.rectangle([CX - 48, 216, CX + 47, 296], fill=11)
    d.rectangle([CX - 48, 216, CX + 47, 219], fill=9); d.rectangle([CX - 48, 293, CX + 47, 296], fill=9)
    d.rectangle([CX - 48, 216, CX - 45, 296], fill=9); d.rectangle([CX + 44, 216, CX + 47, 296], fill=9)
    d.rectangle([CX - 30, 264, CX + 29, 279], fill=9)
    for t in range(-2, 3):
        d.polygon([(CX + t * 13 - 6, 266), (CX + t * 13, 236 - (8 if t == 0 else 0)), (CX + t * 13 + 6, 266)], fill=9)
        d.rectangle([CX + t * 13 - 2, 230 - (8 if t == 0 else 0), CX + t * 13 + 1, 233 - (8 if t == 0 else 0)], fill=10)
    d.rectangle([CX - 30, 270, CX + 29, 273], fill=8)
    for wx in (400, 624): _window(d, wx, 216, 26, 80)
    # crimson banners hanging from the keep
    for bx in (384, 640):
        d.rectangle([bx - 14, 210, bx + 13, 420], fill=12)
        d.line([(bx - 14, 210), (bx + 13, 210)], fill=9)
        d.polygon([(bx - 14, 420), (bx, 436), (bx + 13, 420)], fill=12)
        d.line([(bx - 14, 210), (bx - 14, 420)], fill=11); d.line([(bx + 13, 210), (bx + 13, 420)], fill=13)
        for t in (-1, 0, 1): d.line([(bx + t * 5, 250), (bx + t * 5, 240)], fill=9)   # the crown on it
        d.line([(bx - 6, 251), (bx + 6, 251)], fill=9)
    # the doors' portal: a deep gold-framed recess, a crest of a crown above
    d.rectangle([CX - DOOR_HW - 16, DOOR_TOP - 16, CX + DOOR_HW + 15, FACADE_B - 1], fill=2)
    for t in range(-2, 3):
        d.polygon([(CX + t * 10 - 4, DOOR_TOP - 22), (CX + t * 10, DOOR_TOP - 40 - (6 if t == 0 else 0)), (CX + t * 10 + 4, DOOR_TOP - 22)], fill=9)
    d.rectangle([CX - 26, DOOR_TOP - 24, CX + 25, DOOR_TOP - 18], fill=8)
    _door(img, 0)
    # the statues of past emperors, colossal on their pedestals
    for side in (-1, 1):
        sx = CX + side * 192
        d.rectangle([sx - 40, FACADE_B - 60, sx + 39, FACADE_B - 1], fill=4)
        d.line([(sx - 40, FACADE_B - 60), (sx + 39, FACADE_B - 60)], fill=9)
        d.line([(sx - 40, FACADE_B - 56), (sx + 39, FACADE_B - 56)], fill=8)
        _figure(d, sx, FACADE_B - 61, 210, 25, 31, "s")
    _guards(img, 0)
    return img

def _tiles(img, x0=0, y0=0, x1=W, y1=H):
    out = []
    px = img.load()
    for ty in range(y0 // 8, y1 // 8):
        row = []
        for tx in range(x0 // 8, x1 // 8):
            row.append(tuple(px[tx * 8 + x, ty * 8 + y] for y in range(8) for x in range(8)))
        out.append(row)
    return out

TX = 2                          # world units (hu) per Mode 7 texel: the castle at half resolution
MAP_FB = FACADE_B // TX         # the facade's foot in the map (texel row)
MAP_X0 = 512 - W // TX // 2     # the castle's left edge in the map (texel column)
IMPORTANT = {8, 9, 10, 15, 16, 17, 13, 26, 31, 1, 21, 22, 23}

def _half(img):
    """1/2 scale, keeping the thin bright details (gold, lit glass, edges) that a plain
    resample would lose"""
    w, h = img.size
    src = img.load()
    out = Image.new("P", (w // 2, h // 2), 0); o = out.load()
    for y in range(0, h - 1, 2):
        for x in range(0, w - 1, 2):
            q = [src[x, y], src[x + 1, y], src[x, y + 1], src[x + 1, y + 1]]
            imp = [c for c in q if c in IMPORTANT]
            if imp: o[x // 2, y // 2] = max(set(imp), key=imp.count)
            else: o[x // 2, y // 2] = max(set(q), key=q.count)
    return out

def _ground(m):
    """the ground in front (map texels): paving, the stair, the carpet, brazier stands"""
    d = ImageDraw.Draw(m)
    for y in range(MAP_FB, 1024):
        for x in range(1024):
            c = 28 if ((x // 16) + (y // 16)) % 2 else 27
            if x % 16 == 0 or y % 16 == 0: c = 2
            m.putpixel((x, y), c)
    for i in range(6):                                          # the stair: six broad steps
        y0 = MAP_FB + i * 8
        hw = 104 + i * 16
        d.rectangle([512 - hw, y0, 512 + hw - 1, y0 + 7], fill=29 if i % 2 else 30)
        d.line([(512 - hw, y0), (512 + hw - 1, y0)], fill=8)
    for y in range(MAP_FB, 1024):                               # the carpet, gold-edged
        for x in range(512 - 24, 512 + 24):
            c = 12 if (y // 8 + x // 8) % 5 else 11
            if abs(x - 512 + 0.5) > 21: c = 9
            m.putpixel((x, y), c)
    for y in range(MAP_FB + 64, 1024, 64):                      # brazier stands along the way
        for side in (-1, 1):
            bx = 512 + side * 64
            d.ellipse([bx - 6, y - 3, bx + 5, y + 2], fill=8)
            d.ellipse([bx - 3, y - 1, bx + 2, y + 1], fill=16)

def _place(m, fac):
    m.paste(fac, (MAP_X0, 0))

def _rect_t(r):
    """a facade rectangle (hu) -> map texels, 8-aligned"""
    x0, y0, x1, y1 = r
    x0 = (x0 // TX + MAP_X0) // 8 * 8; x1 = (x1 // TX + MAP_X0 + 7) // 8 * 8
    y0 = y0 // TX // 8 * 8; y1 = (y1 // TX + 7) // 8 * 8
    return (x0, y0, x1, y1)

def build():
    m = Image.new("P", (1024, 1024), 0)
    _ground(m)
    base = _castle()
    _place(m, _half(base))
    variants = []
    for st in range(4):                                         # (the guards stand aside by then)
        im = base.copy(); _guards_clear(im); _guards(im, 2); _door(im, st)
        variants.append(("door", st, im, _rect_t(DOOR_RECT)))
    for st in range(3):
        im = base.copy(); _guards_clear(im); _guards(im, st); variants.append(("guard", st, im, _rect_t(GUARD_RECT)))
    cells = _tiles(m)
    pcells = {}
    for kind, st, im, r in variants:
        mm = m.copy(); _place(mm, _half(im))
        pcells[(kind, st)] = (r, _tiles(mm, *r))
    EMPTY = (0,) * 64
    count = {}
    def tally(rows):
        for row in rows:
            for c in row:
                if c != EMPTY: count[c] = count.get(c, 0) + 1
    tally(cells)
    for r, v in pcells.values(): tally(v)
    print("castle: %d unique tiles" % len(count))
    import numpy as np
    lum = np.array([0.0] + [0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2] for c in PAL[1:]])
    keys = list(count)
    T = np.array([[lum[v] for v in c] for c in keys])            # n x 64
    E = lum[0] * np.ones(64)
    alive = np.ones(len(keys), bool)
    weight = np.array([count[c] for c in keys], float)
    target = list(range(len(keys)))                              # merged into (index, or -1: empty)
    D = np.abs(T[:, None, :] - T[None, :, :]).sum(2)              # pairwise
    De = np.abs(T - E).sum(1)
    np.fill_diagonal(D, np.inf)
    while alive.sum() > 255:
        # the cheapest merge overall: cost = distance * the tile's use
        cand = np.where(alive)[0]
        sub = D[np.ix_(cand, cand)]
        best_j = sub.argmin(1)
        cost = sub[np.arange(len(cand)), best_j] * weight[cand]
        cost_e = De[cand] * weight[cand]
        k = int(np.argmin(np.minimum(cost, cost_e)))
        i = cand[k]
        if cost_e[k] <= cost[k]: j = -1
        else: j = cand[best_j[k]]; weight[j] += weight[i]
        alive[i] = False
        for t in range(len(target)):
            if target[t] == i: target[t] = j
        D[i, :] = np.inf; D[:, i] = np.inf
    remap = {}
    for t, c in enumerate(keys):
        r = target[t]
        while r != -1 and not alive[r]: r = target[r]
        remap[c] = EMPTY if r == -1 else keys[r]
    live = {keys[t]: weight[t] for t in range(len(keys)) if alive[t]}
    order = sorted(live, key=lambda c: -live[c])
    idx = {c: i + 1 for i, c in enumerate(order)}
    def tno(c):
        if c == EMPTY: return 0
        r = remap[c]
        return 0 if r == EMPTY else idx[r]
    chr_ = bytearray(64)
    for c in order:
        chr_ += bytes((v + CGBASE - 1) if v else 0 for v in c)
    mp = bytearray(tno(c) for row in cells for c in row)
    patches = {}
    for key, (r, rows) in pcells.items():
        patches[key] = (r, bytes(tno(c) for row in rows for c in row))
    pal = bytearray()
    for c in PAL[1:]:
        v = (c[0] >> 3) | ((c[1] >> 3) << 5) | ((c[2] >> 3) << 10)
        pal += bytes([v & 0xFF, v >> 8])
    # the map as it will show (merged tiles), for a look
    prev = Image.new("P", (1024, 1024), 0); pp = prev.load()
    inv = {i: c for c, i in idx.items()}
    for ty in range(128):
        for tx in range(128):
            t = mp[ty * 128 + tx]
            if not t: continue
            c = inv[t]
            for k in range(64): pp[tx * 8 + k % 8, ty * 8 + k // 8] = c[k]
    return bytes(chr_), bytes(mp), patches, bytes(pal), prev

def _guards_clear(im):
    """the guards' rectangle redrawn without them (the patches draw them where they stand)"""
    ref = _castle_noguards()
    r = GUARD_RECT
    im.paste(ref.crop(r), r[:2])

_NG = None
def _castle_noguards():
    global _NG
    if _NG is None:
        g = _guards
        globals()["_guards"] = lambda img, st: None
        _NG = _castle()
        globals()["_guards"] = g
    return _NG

def tables():
    """per line below the horizon (dy = 1..255): the floor's Mode 7 scale (8.8, texels per
    pixel) and its distance (hu), for the fighters' camera (focal F, height CAMH2)"""
    a, z = bytearray(), bytearray()
    for dy in range(256):
        dy_ = max(dy, 1)
        av = min(0x7FFF, int(round(256.0 * CAMH2 / dy_ / TX)))
        zv = min(4000, int(round(F * CAMH2 / dy_)))
        a += bytes([av & 0xFF, av >> 8]); z += bytes([zv & 0xFF, zv >> 8])
    return bytes(a), bytes(z)

def sky():
    """the storm sky: COLDATA per line added to the black backdrop (HDMA mode 3: CGADSUB
    twice, COLDATA twice - red and green together, then blue)"""
    out = bytearray()
    for y in range(224):
        k = y / 224.0
        rg = int(1 + 4 * k); b = int(4 + 11 * k)
        out += bytes([1, 0x20, 0x20, 0x60 | rg, 0x80 | b])
    out += b"\0"
    return bytes(out)

def preview(prev, path):
    cols = [(14, 16, 34)] + PAL[1:]
    rgb = Image.new("RGB", prev.size)
    rgb.putdata([cols[v] for v in prev.getdata()])
    rgb.save(path)


def split_table():
    """the facade's foot on screen below the horizon, by camera distance d (index d / 4):
    F * CAMH2 / d, clamped to 255"""
    out = bytearray()
    for i in range(512):
        d = max(4, i * 4)
        out.append(min(255, int(round(F * CAMH2 / d))))
    return bytes(out)

def sky_flash():
    out = bytearray()
    for y in range(224):
        out += bytes([1, 0x20, 0x20, 0x60 | 20, 0x80 | 25])     # lightning: the sky flares white-blue
    out += b"\0"
    return bytes(out)

if __name__ == "__main__":
    chr_, mp, patches, pal, prev = build()
    print("tiles", len(chr_) // 64, "patches", {k: (r, len(v)) for k, (r, v) in patches.items()})
    preview(prev.crop((256, 0, 768, 512)), "/tmp/castle.png")

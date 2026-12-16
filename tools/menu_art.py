#!/usr/bin/env python3
"""Menu / splash art for SAVAGE DOMINION.

Builds (into build/):
  logo2.bin        BG3 2bpp tiles of the SAVAGE DOMINION logo (tile LOGO_T0..): original
                   angular lettering with blood running down from it
  logo_map.bin     28 x 6 BG3 map words (palette + tile) for the logo
  scen_tiles.bin   BG2 4bpp tiles: night scenery, blood moon over a ruined skyline (palette 1)
  scen_map.bin     32 x 32 BG2 map
  line_tiles.bin   BG1 4bpp tiles: the roster (up to six) facing the camera (palettes 2-7)
  line_map.bin     32 x 32 BG1 map
  menu_pal.bin     CGRAM 0..143 for the menu display (BG3 text/logo, scenery, fighters)
  menu_sky.bin     HDMA table: backdrop colour per 2 lines (black to blood red)
  menu_obj.bin     OBJ tiles: embers, and the move list's button / d-pad icons
and preview/splash.png.
"""
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "build")
PREV = os.path.join(HERE, "..", "preview")
sys.path.insert(0, HERE)
import fighters as F
import model as Mo

LOGO_T0 = 80                    # first BG3 tile of the logo (font 0-63, bars 64-72)
LOGO_W, LOGO_H = 28, 6          # tiles (the lower rows hold the blood running off the letters)
DARK = (18, 6, 10)

def c5(r, g, b): return ((b >> 3) << 10) | ((g >> 3) << 5) | (r >> 3)
def rgb(c): return ((c & 31) << 3, ((c >> 5) & 31) << 3, ((c >> 10) & 31) << 3)

# BG3 2bpp palettes (colours 1..3 of palettes 0..3, shared with the fight HUD)
BG3PAL = {
    0: [(250, 246, 230), DARK, (255, 214, 90)],      # text
    1: [(250, 90, 70), DARK, (255, 170, 120)],       # P1 bar
    2: [(90, 170, 250), DARK, (170, 220, 255)],      # P2 bar
    3: [(186, 14, 20), DARK, (255, 86, 62)],         # logo blood, selected menu items
}

def snes_rgb(t):  # round-trip through 5-bit
    return rgb(c5(*t))

# ------------------------------------------------------------------ logo
# Original lettering: tall condensed capitals on a 10 x 16 grid, cut with hard angles
# (chamfered corners, a pointed A and V, spiked arm ends), slanted forward.  Each
# glyph is a list of polygons; "-" polygons are holes.
GLYPHS = {
    "S": [[(1, 0), (10, 0), (9, 3.5), (3.6, 3.5), (3.6, 5.4), (9, 6.4), (10, 8), (10, 14), (8, 16), (0, 16), (1, 12.5),
           (6.4, 12.5), (6.4, 10.6), (1, 9.6), (0, 8), (0, 2)]],
    "A": [[(3.2, 0), (6.8, 0), (10, 16), (6.6, 16), (6.0, 12.4), (4.0, 12.4), (3.4, 16), (0, 16)], ("-", [(4.6, 9.4), (5.4, 9.4), (5.0, 5.6)])],
    "V": [[(0, 0), (3.6, 0), (5, 9.6), (6.4, 0), (10, 0), (7, 16), (3, 16)]],
    "G": [[(2, 0), (10, 0), (9, 3.5), (3.6, 3.5), (3.6, 12.5), (6.4, 12.5), (6.4, 10.2), (5, 10.2), (5.6, 7), (10, 7), (10, 16), (2, 16), (0, 14), (0, 2)]],
    "E": [[(0, 0), (10, 0), (9, 3.5), (3.6, 3.5), (3.6, 6.4), (8.4, 6.4), (7.4, 9.6), (3.6, 9.6), (3.6, 12.5), (10, 12.5), (10, 16), (0, 16)]],
    "D": [[(0, 0), (7, 0), (10, 3), (10, 13), (7, 16), (0, 16)], ("-", [(3.6, 3.5), (6, 3.5), (6.4, 5), (6.4, 11), (6, 12.5), (3.6, 12.5)])],
    "O": [[(2, 0), (8, 0), (10, 2), (10, 14), (8, 16), (2, 16), (0, 14), (0, 2)], ("-", [(3.6, 3.5), (6.4, 3.5), (6.4, 12.5), (3.6, 12.5)])],
    "M": [[(0, 0), (3.6, 0), (5, 5.6), (6.4, 0), (10, 0), (10, 16), (7, 16), (7, 7.4), (5, 12), (3, 7.4), (3, 16), (0, 16)]],
    "I": [[(2.6, 0), (7.4, 0), (7.4, 15), (6.4, 16), (2.6, 16), (2.6, 1)]],
    "N": [[(0, 0), (3.6, 0), (6.4, 8.6), (6.4, 0), (10, 0), (10, 16), (6.4, 16), (3.6, 7.4), (3.6, 16), (0, 16)]],
}
GW = {"I": 10, " ": 5}

def logo_mask(S):
    """supersampled letter mask of SAVAGE DOMINION, the column of each letter's bottom"""
    W, H = LOGO_W * 8 * S, LOGO_H * 8 * S
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    txt = "SAVAGE DOMINION"
    U = 1.22 * S                              # px per grid unit (16 units ~ 20 px tall)
    gap, slant = 1.4, 0.20
    total = sum(GW.get(c, 10) + gap for c in txt) - gap
    x = (W - total * U) / 2 - 1.5 * S
    top = 2 * S
    bottoms = []
    for c in txt:
        if c != " ":
            for poly in GLYPHS[c]:
                hole = isinstance(poly, tuple)
                pts = poly[1] if hole else poly
                q = [(x + (px + (16 - py) * slant) * U, top + py * U) for px, py in pts]
                d.polygon(q, fill=0 if hole else 255)
            bottoms.append((x / S, (x + 10 * U) / S))
        x += (GW.get(c, 10) + gap) * U
    return m, top / S + 16 * U / S, bottoms

def make_logo():
    W, H = LOGO_W * 8, LOGO_H * 8
    S = 4
    m, base, letters = logo_mask(S)
    rnd = random.Random(1984)
    d = ImageDraw.Draw(m)
    # blood running off the bottom of the letters: drips of different lengths, some
    # breaking into a falling drop; a few longer runs
    drips = []
    for x0, x1 in letters:
        for _ in range(rnd.choice((1, 2, 2, 3))):
            dx = rnd.uniform(x0 + 1.5, x1 - 1.5)
            ln = rnd.choice((3, 5, 7, 9, 12, 16, 21))
            w = rnd.choice((1.6, 2.0, 2.4))
            drips.append((dx, ln, w))
    for dx, ln, w in drips:
        y0, y1 = base - 1.5, min(H - 3.5, base + ln)
        d.polygon([((dx - w / 2) * S, y0 * S), ((dx + w / 2) * S, y0 * S), ((dx + w * 0.3) * S, y1 * S), ((dx - w * 0.3) * S, y1 * S)], fill=255)
        r = w * 0.75
        d.ellipse([(dx - r) * S, (y1 - r) * S, (dx + r) * S, (y1 + r) * S], fill=255)
        if ln >= 9 and rnd.random() < 0.6 and y1 + 4.5 < H - 2:        # a drop falling free
            yy = y1 + 3.6; rr = r * 0.8
            d.ellipse([(dx - rr) * S, (yy - rr) * S, (dx + rr) * S, (yy + rr * 1.4) * S], fill=255)
    ms = m.resize((W, H), Image.LANCZOS)
    solid = ms.point(lambda v: 255 if v > 100 else 0)
    outline = solid.filter(ImageFilter.MaxFilter(3))
    # colours: blood red body, a bright bevel on the upper edge of each stroke (light from
    # above), dark outline; three claw scratches torn across SAVAGE
    out = Image.new("RGB", (W, H), (0, 0, 0)); alpha = Image.new("L", (W, H), 0)
    px = out.load(); pa = alpha.load(); so = solid.load(); ol = outline.load()
    red, dark, hi = BG3PAL[3]
    scratch = lambda x, y: any(abs((y - 6) - (x - c) * 0.9) < 0.55 for c in (34, 40, 46)) and 4 <= y <= 17
    for y in range(H):
        for x in range(W):
            if so[x, y]:
                above = y > 0 and not so[x, y - 1]
                above2 = y > 1 and not so[x, y - 2]
                c = hi if (above or (above2 and y < base - 1)) else red
                if scratch(x, y): c = dark
                px[x, y] = c; pa[x, y] = 255
            elif ol[x, y]:
                px[x, y] = dark; pa[x, y] = 255
    # -> 2bpp tiles in palette 3
    tiles = []; tmap = []; seen = {}
    cols = [snes_rgb(c) for c in BG3PAL[3]]
    for ty in range(LOGO_H):
        for tx in range(LOGO_W):
            idx = []
            for y in range(8):
                for x in range(8):
                    X, Y = tx * 8 + x, ty * 8 + y
                    if pa[X, Y] == 0: idx.append(0); continue
                    c = px[X, Y]
                    idx.append(1 + min(range(3), key=lambda i: sum((c[j] - cols[i][j]) ** 2 for j in range(3))))
            if not any(idx):
                tmap.append(0); continue
            b = bytearray(16)
            for y in range(8):
                for x in range(8):
                    v = idx[y * 8 + x]
                    if v & 1: b[y * 2] |= 0x80 >> x
                    if v & 2: b[y * 2 + 1] |= 0x80 >> x
            key = bytes(b)
            if key not in seen:
                seen[key] = LOGO_T0 + len(tiles); tiles.append(key)
            tmap.append(seen[key] | (3 << 10) | 0x2000)
    assert LOGO_T0 + len(tiles) <= 256, len(tiles)
    prev = Image.new("RGB", (W, H), (8, 2, 6))
    prev.paste(out, (0, 0), alpha)
    return b"".join(tiles), tmap, prev

# ------------------------------------------------------------------ 4bpp tile helpers
def tile4(idx):
    b = bytearray(32)
    for y in range(8):
        for x in range(8):
            v = idx[y * 8 + x]
            for pl in range(4):
                if v & (1 << pl):
                    b[(pl >> 1) * 16 + y * 2 + (pl & 1)] |= 0x80 >> x
    return bytes(b)

def to_tiles(idximg, palimg, tiles, seen, base=0, flip_ok=True):
    """idximg: 256x256 of colour index (0 transparent); palimg: per-tile palette.
    -> 32x32 map words (tiles deduplicated, with h/v flips)."""
    W, H = idximg.size
    mp = []
    pi = idximg.load()
    for ty in range(H // 8):
        for tx in range(W // 8):
            idx = [pi[tx * 8 + x, ty * 8 + y] for y in range(8) for x in range(8)]
            pal = palimg[ty][tx]
            if not any(idx): mp.append(0); continue
            found = None
            for fl, tr in ((0, idx), (0x4000, [idx[y * 8 + 7 - x] for y in range(8) for x in range(8)]),
                           (0x8000, [idx[(7 - y) * 8 + x] for y in range(8) for x in range(8)]),
                           (0xC000, [idx[(7 - y) * 8 + 7 - x] for y in range(8) for x in range(8)])):
                k = tile4(tr)
                if k in seen: found = seen[k] | fl; break
                if not flip_ok: break
            if found is None:
                k = tile4(idx)
                seen[k] = base + len(tiles); tiles.append(k); found = seen[k]
            mp.append(found | (pal << 10))
    return mp

# ------------------------------------------------------------------ scenery (BG2, palette 1)
SCEN = [  # 15 colours: blood moon / smoke / ruined skyline / steel / brazier fire
    (226, 64, 44), (150, 26, 24), (92, 16, 20),                 # 1-3 moon lit / moon / moon shadow, smoke lit
    (60, 14, 22), (36, 10, 16),                                 # 4-5 smoke / smoke shadow
    (30, 10, 16), (20, 6, 12), (10, 3, 8),                      # 6-8 skyline far / near / darkest
    (96, 84, 88), (66, 56, 62), (42, 34, 40), (24, 18, 24),     # 9-12 steel light..dark
    (255, 96, 24), (255, 214, 96), (150, 132, 128),             # 13-15 fire / fire core / steel highlight
]
CLOUD_Y0, CLOUD_Y1 = 16, 60      # scrolling smoke band (lines)

def make_scenery():
    W, H = 256, 224
    img = Image.new("RGB", (W, H), (0, 0, 0))
    msk = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img); dm = ImageDraw.Draw(msk)
    rnd = random.Random(13)
    # a huge blood moon low behind the fighters, darker on its lower half
    cx, cy, r = 128, 104, 52
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SCEN[1]); dm.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    d.ellipse([cx - r + 8, cy - r + 4, cx + r - 14, cy + r - 18], fill=SCEN[0])
    for _ in range(9):                                            # craters
        a_ = rnd.uniform(0, 6.28); rr = rnd.uniform(4, r - 12); cr = rnd.randint(3, 8)
        x_, y_ = cx + rr * math.cos(a_), cy + rr * math.sin(a_)
        d.ellipse([x_ - cr, y_ - cr * 0.8, x_ + cr, y_ + cr * 0.8], fill=SCEN[2])
    # ruined skyline: broken towers, chimneys, a crane, girders; three layers
    def skyline(base, seed, col, hmin, hmax, wmin, wmax):
        rr = random.Random(seed); x = -4
        while x < W:
            w = rr.randint(wmin, wmax); h = rr.randint(hmin, hmax)
            top = base - h
            pts = [(x, H), (x, top + rr.randint(0, 6)), (x + w // 3, top), (x + w // 2, top + rr.randint(2, 9)),
                   (x + 2 * w // 3, top + rr.randint(0, 4)), (x + w, top + rr.randint(3, 12)), (x + w, H)]
            d.polygon(pts, fill=col); dm.polygon(pts, fill=255)
            if rr.random() < 0.35:                                # chimney / mast
                cw = rr.randint(3, 5); ch = rr.randint(10, 26); cx_ = x + rr.randint(2, max(3, w - 6))
                d.rectangle([cx_, top - ch, cx_ + cw, top + 2], fill=col); dm.rectangle([cx_, top - ch, cx_ + cw, top + 2], fill=255)
            x += w + rr.randint(-2, 3)
    skyline(132, 3, SCEN[5], 10, 34, 14, 30)
    skyline(150, 11, SCEN[6], 8, 26, 10, 22)
    # a crane on the left skyline
    d.line([(36, 150), (36, 70)], fill=SCEN[6], width=3); d.line([(30, 74), (92, 74)], fill=SCEN[6], width=2)
    d.line([(36, 70), (70, 74)], fill=SCEN[6]); d.line([(84, 74), (84, 98)], fill=SCEN[6])
    dm.line([(36, 150), (36, 70)], fill=255, width=3); dm.line([(30, 74), (92, 74)], fill=255, width=2); dm.line([(84, 74), (84, 98)], fill=255)
    skyline(166, 5, SCEN[7], 4, 14, 8, 16)
    # the pit floor: steel plate in perspective and a front lip
    top = 178
    d.polygon([(0, top + 6), (256, top + 6), (256, 224), (0, 224)], fill=SCEN[11])
    dm.polygon([(0, top + 6), (256, top + 6), (256, 224), (0, 224)], fill=255)
    for i in range(9):
        y = top + 6 + int(40 * (i / 8) ** 1.6)
        d.line([(0, y), (255, y)], fill=SCEN[10])
    for i in range(-10, 11):
        d.line([(128 + i * 14, top + 6), (128 + i * 40, 224)], fill=SCEN[10])
    for _ in range(6):                                            # old blood on the floor
        bx = rnd.randint(10, 246); by = rnd.randint(top + 12, 216); bw = rnd.randint(8, 22)
        d.ellipse([bx - bw, by - bw // 4, bx + bw, by + bw // 4], fill=SCEN[2])
    d.rectangle([0, top + 4, 255, top + 6], fill=SCEN[14]); dm.rectangle([0, top + 4, 255, top + 6], fill=255)
    # steel girders with hanging chains and braziers at both sides
    for px in (8, 224):
        d.rectangle([px, 88, px + 23, top + 4], fill=SCEN[10]); dm.rectangle([px, 88, px + 23, top + 4], fill=255)
        d.rectangle([px + 17, 88, px + 23, top + 4], fill=SCEN[11])
        d.rectangle([px + 2, 88, px + 4, top + 4], fill=SCEN[14])
        for yy in range(96, top, 16):                             # cross bracing
            d.line([(px, yy), (px + 23, yy + 14)], fill=SCEN[11]); d.line([(px + 23, yy), (px, yy + 14)], fill=SCEN[11])
        d.rectangle([px - 3, 82, px + 26, 89], fill=SCEN[9]); dm.rectangle([px - 3, 82, px + 26, 89], fill=255)
        for k in range(3):                                        # chain hanging from the beam
            cxk = px + (6 if px < 128 else 18) + (0 if k else 0)
            for yy in range(90, 132, 6):
                d.ellipse([cxk - 1 + 4 * k - 4, yy, cxk + 2 + 4 * k - 4, yy + 4], outline=SCEN[9])
                dm.ellipse([cxk - 1 + 4 * k - 4, yy, cxk + 2 + 4 * k - 4, yy + 4], fill=255)
        d.polygon([(px + 2, 82), (px + 21, 82), (px + 17, 76), (px + 6, 76)], fill=SCEN[11]); dm.polygon([(px + 2, 82), (px + 21, 82), (px + 17, 76), (px + 6, 76)], fill=255)
        d.polygon([(px + 4, 77), (px + 12, 54), (px + 19, 77)], fill=SCEN[12]); dm.polygon([(px + 4, 77), (px + 12, 54), (px + 19, 77)], fill=255)
        d.polygon([(px + 8, 77), (px + 12, 62), (px + 15, 77)], fill=SCEN[13])
    # smoke drifting across the top (tileable across 256 px), in the scrolling band
    cl = Image.new("RGB", (W, H), (0, 0, 0)); cm = Image.new("L", (W, H), 0)
    dc = ImageDraw.Draw(cl); dcm = ImageDraw.Draw(cm)
    for i in range(20):
        cx_ = rnd.randint(0, 255); cy_ = rnd.randint(CLOUD_Y0 + 8, CLOUD_Y1 - 10); w = rnd.randint(30, 70); h = rnd.randint(4, 9)
        for ox in (-256, 0, 256):
            dc.ellipse([cx_ + ox - w // 2, cy_ - h // 2 + 2, cx_ + ox + w // 2, cy_ + h // 2 + 2], fill=SCEN[4])
            dc.ellipse([cx_ + ox - w // 2 + 4, cy_ - h // 2, cx_ + ox + w // 2 - 6, cy_ + h // 2 - 2], fill=SCEN[3])
            dcm.ellipse([cx_ + ox - w // 2, cy_ - h // 2, cx_ + ox + w // 2, cy_ + h // 2 + 2], fill=255)
    cloud = Image.composite(cl, Image.new("RGB", (W, H)), cm)
    base = Image.composite(img, cloud, msk)
    bmask = Image.composite(msk, cm, msk)
    return base, bmask

def quant(img, mask, pal, Hpad=256):
    """RGB + mask -> index image (0 transparent, 1..n nearest palette colour)"""
    W, H = img.size
    out = Image.new("L", (256, Hpad), 0)
    pi = img.load(); pm = mask.load(); po = out.load()
    cache = {}
    for y in range(H):
        for x in range(W):
            if pm[x, y] < 128: continue
            c = pi[x, y]
            if c not in cache:
                cache[c] = 1 + min(range(len(pal)), key=lambda i: sum((c[j] - pal[i][j]) ** 2 for j in range(3)))
            po[x, y] = cache[c]
    return out

# ------------------------------------------------------------------ fighters lineup (BG1, palettes 2-7)
LINE_FEET = 196
LINE_N = min(6, len(F.ROSTER))
def lineup_centres():
    sp = min(42.4, 200 / max(1, LINE_N - 1)) if LINE_N > 1 else 0
    return [int(128 + (i - (LINE_N - 1) / 2) * sp) for i in range(LINE_N)]

def make_lineup():
    W, H = 256, 224
    layers = []
    for ci, ch in enumerate(F.ROSTER[:6]):
        im = Image.new("RGB", (W, H), (0, 0, 0))
        pal = Mo.palette_rgb(ch, F)
        pal = [(255, 0, 255)] + pal[1:]
        bgk = Image.new("RGB", (W, H), (255, 0, 255))
        # presentation pose: their stance, turned 3/4 toward the camera, a touch more upright
        st = dict(ch["stance"]); st["lean"] = st["lean"] * 0.5; st["head"] = 0
        J = F.fk(ch, st)
        th = math.radians(76)
        J = [(x * math.cos(th) + z * math.sin(th), y, -x * math.sin(th) + z * math.cos(th)) for (x, y, z) in J]
        cx = lineup_centres()[ci]
        flip = ci >= LINE_N / 2                 # the right half faces left (toward the centre)
        Mo.render(ch, F, J, pal, scale=1.08, flip=flip, img=bgk, at=(cx, LINE_FEET))
        layers.append(bgk)
    # combine: per pixel the fighter drawn (later fighters on top), per tile one palette
    idx = Image.new("L", (256, 256), 0); pidx = idx.load()
    owner = [[None] * 32 for _ in range(32)]
    cnt = [[[0] * LINE_N for _ in range(32)] for _ in range(32)]
    fpal = [Mo.palette_rgb(ch, F) for ch in F.ROSTER[:6]]
    px = [l.load() for l in layers]
    for y in range(H):
        for x in range(W):
            for ci in range(LINE_N):
                if px[ci][x, y] != (255, 0, 255): cnt[y // 8][x // 8][ci] += 1
    palimg = [[0] * 32 for _ in range(32)]
    for ty in range(28):
        for tx in range(32):
            c = cnt[ty][tx]
            if max(c) == 0: continue
            ci = max(range(LINE_N), key=lambda i: c[i])
            palimg[ty][tx] = 2 + ci
            for y in range(8):
                for x in range(8):
                    X, Y = tx * 8 + x, ty * 8 + y
                    v = px[ci][X, Y]
                    if v == (255, 0, 255): continue
                    k = min(range(1, 16), key=lambda i: sum((v[j] - fpal[ci][i][j]) ** 2 for j in range(3)))
                    pidx[X, Y] = k
    return idx, palimg

# ------------------------------------------------------------------ move list icons
# 8x8 OBJ tiles in OBJ palette 0 (colours 4..15; the embers use 1..3), drawn like a
# SNES pad: round face buttons in their colours with dark letters, grey shoulder
# buttons, and one arm of the black d-pad with its arrow for a direction.
# In movelist.bin an icon is a byte $80 + its index in ICONS.
ICONS = ["Y", "X", "B", "A", "L", "R", "right", "left", "down", "up"]
ICON_T0 = 2                     # OBJ tile of the first icon (the ember is 0, 1, 16, 17)
OBJPAL = {1: (150, 30, 10), 2: (240, 110, 30), 3: (255, 220, 140),      # embers
          4: (26, 22, 28),                                               # outline / letters
          5: (40, 168, 72), 6: (44, 86, 214), 7: (224, 40, 48), 8: (246, 202, 44),   # Y X A B
          9: (250, 250, 250),                                            # shine
          10: (30, 30, 34), 11: (200, 200, 210),                          # d-pad, its arrow
          12: (196, 196, 202), 13: (70, 70, 78)}                         # shoulder, its letter
FACE = {"Y": 5, "X": 6, "A": 7, "B": 8}
LETTERS = {"Y": ["1..1", "1..1", ".11.", ".11.", ".11."], "X": ["1..1", "1..1", ".11.", "1..1", "1..1"],
           "A": [".11.", "1..1", "1111", "1..1", "1..1"], "B": ["111.", "1..1", "111.", "1..1", "111."],
           "L": ["1...", "1...", "1...", "1...", "1111"], "R": ["111.", "1..1", "111.", "1.1.", "1..1"]}
def icon_pixels(name):
    px = [[0] * 8 for _ in range(8)]
    if name in FACE:
        for y in range(8):
            for x in range(8):
                if (x - 3.5) ** 2 + (y - 3.5) ** 2 <= 16.5: px[y][x] = FACE[name]
        for y, row in enumerate(LETTERS[name]):
            for x, c in enumerate(row):
                if c == "1": px[y + 2][x + 2] = 4
    elif name in ("L", "R"):
        for y in range(1, 8):
            for x in range(8):
                if not ((y in (1, 7)) and x in (0, 7)): px[y][x] = 12
        for y, row in enumerate(LETTERS[name]):
            for x, c in enumerate(row):
                if c == "1": px[y + 2][x + 2] = 13
    else:   # the right arm of the d-pad, turned to face its way
        for y in range(8):
            for x in range(8):
                if not (x == 7 and y in (0, 7)): px[y][x] = 10
        for x, (y0, y1) in ((2, (1, 6)), (3, (2, 5)), (4, (3, 4))):
            for y in range(y0, y1 + 1): px[y][x] = 11
        rot = {"right": 0, "down": 1, "left": 2, "up": 3}[name]
        for _ in range(rot):
            px = [[px[7 - x][y] for x in range(8)] for y in range(8)]    # 90 degrees clockwise
    return px

def icon(name): return chr(0x80 + ICONS.index(name))
DIRICON = {"f": icon("right"), "b": icon("left"), "d": icon("down"), "j": icon("up")}
def input_icons(inp):
    """'bY' -> d-pad left + Y"""
    return DIRICON.get(inp[:-1], "") + icon(inp[-1])

ML_ROWS = 26
def movelist_text(ch):
    """one fighter's move list as 26 rows of 32 characters"""
    ms = F.moves_for(ch)
    lab = {m["name"]: m["label"] for m in ms}
    rows = []
    def put(t): rows.append(t[:32].ljust(32))
    title = "%s - %s" % (ch["name"], ch.get("styleName", "").upper())
    put(title.center(32))
    plain_inp0 = {i for m in ms if not m.get("ovr") for i in m["inputs"]}
    nlist = sum(1 for m in ms if m["inputs"] and not m["inputs"][0].startswith("a") and not all(i.startswith("j") for i in m["inputs"])
                and not (m.get("ovr") and all(i in plain_inp0 for i in m["inputs"])))
    tight = nlist > 17                          # a long list: the header and the footers squeeze up
    if not tight: put(" MOVE              INPUT")
    air = []
    plain_inp = {i for m in ms if not m.get("ovr") for i in m["inputs"]}
    ms = [m for m in ms if not (m.get("ovr") and all(i in plain_inp for i in m["inputs"]))]   # (an override's own version of a move: listed once)
    for m in ms:
        if not m["inputs"]: continue            # script-only (Fatality pieces)
        if m["inputs"][0].startswith("a"): continue     # auto-doubles: one line below
        if all(i.startswith("j") for i in m["inputs"]):
            air += [i[-1] for i in m["inputs"]]; continue   # air attacks: one line below
        prim = [i for i in m["inputs"] if ">" not in i]
        chain = [i for i in m["inputs"] if ">" in i]
        inp = ""
        if prim:
            inp = input_icons(prim[0])
        if chain:
            fr, bt = chain[0].split(">")
            c = "%s>%s" % (lab.get(fr, fr).split()[0][:6], icon(bt))
            inp = (inp + " " + c).strip() if len(inp) + len(c) < 13 else (inp or c)
        mark = {0: "", 1: "*", 2: "^", 3: "*"}[m["react"]]
        if m["lvl"] == 9: mark = ""
        if m.get("kind") == F.KIND_LINK: mark = "+"
        put(" " + (m["label"][:16] + mark).ljust(18) + inp)
    if tight:
        put(" AIR " + icon("up") + "".join(icon(b) for b in "YXBA" if b in air) + "  AUTO-DOUBLE " + "".join(icon(b) for b in "YXBA") + " AFTER")
    else:
        if air:
            put(" AIR ATTACKS       " + icon("up") + "".join(icon(b) for b in "YXBA" if b in air))
        put(" AUTO-DOUBLE       " + "".join(icon(b) for b in "YXBA") + " AFTER")
    fin = F.FINISHERS[F.key(ch)]
    code = "".join({"F": icon("right"), "B": icon("left"), "D": icon("down"), "U": icon("up"), "Y": icon("Y"), "X": icon("X"),
                    "Bk": icon("B"), "A": icon("A"), "L": icon("L"), "R": icon("R")}[t] for t in fin["seq"].split())
    while len(rows) < (23 if tight else 21): put("")
    put(" FATALITY: " + fin["title"])
    put("   " + code + "  (ON DIZZY FOE)")
    if tight:
        put("+LINK *DOWN ^LAUNCH %s BREAKER" % icon("L"))
    else:
        put("+LINKER *DOWN ^LAUNCH  %s>%s CHAIN" % (icon("X"), icon("Y")))
        put(" %s BREAKER VS DOUBLES, LINKERS" % icon("L"))
    while len(rows) < ML_ROWS: put("")
    assert len(rows) == ML_ROWS, (ch["name"], len(rows))
    out = bytearray()
    for r in rows:
        for c in r.upper():
            o = ord(c)
            out.append(o if 32 <= o < 96 or 0x80 <= o < 0x80 + len(ICONS) else 32)
    return bytes(out)

def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)
    # logo
    ltiles, lmap, lprev = make_logo()
    open(os.path.join(OUT, "logo2.bin"), "wb").write(ltiles)
    open(os.path.join(OUT, "logo_map.bin"), "wb").write(b"".join(bytes([w & 0xFF, w >> 8]) for w in lmap))
    # scenery
    sc, sm = make_scenery()
    sidx = quant(sc, sm, SCEN)
    stiles = []; sseen = {tile4([0] * 64): 0}; stiles.append(tile4([0] * 64))
    smap = to_tiles(sidx, [[1] * 32 for _ in range(32)], stiles, sseen)
    assert len(stiles) <= 512, len(stiles)
    open(os.path.join(OUT, "scen_tiles.bin"), "wb").write(b"".join(stiles))
    open(os.path.join(OUT, "scen_map.bin"), "wb").write(b"".join(bytes([w & 0xFF, w >> 8]) for w in smap))
    # lineup
    lidx, lpal = make_lineup()
    ftiles = [tile4([0] * 64)]; fseen = {ftiles[0]: 0}
    fmap = to_tiles(lidx, lpal, ftiles, fseen)
    assert len(ftiles) <= 768, len(ftiles)
    open(os.path.join(OUT, "line_tiles.bin"), "wb").write(b"".join(ftiles))
    open(os.path.join(OUT, "line_map.bin"), "wb").write(b"".join(bytes([w & 0xFF, w >> 8]) for w in fmap))
    # palettes
    cg = [0] * 144
    cg[0] = c5(30, 12, 50)
    for p, cols in BG3PAL.items():
        for i, c in enumerate(cols): cg[p * 4 + 1 + i] = c5(*c)
    for i, c in enumerate(SCEN): cg[16 + 1 + i] = c5(*c)
    for ci, ch in enumerate(F.ROSTER[:6]):
        fp = F.palettes(ch)[0]
        for i in range(1, 16): cg[(2 + ci) * 16 + i] = fp[i]
    for i, c in OBJPAL.items(): cg[128 + i] = c5(*c)
    open(os.path.join(OUT, "menu_pal.bin"), "wb").write(b"".join(bytes([c & 0xFF, c >> 8]) for c in cg))
    # sky gradient: HDMA mode 3 to CGADD (CGADD, CGADD, CGDATA, CGDATA), 2 lines per entry
    sky = bytearray(); skyc = []
    for y in range(0, 224, 2):
        t = y / 224
        if t < 0.62:
            k = (t / 0.62) ** 1.6; c = (int(8 + 112 * k), int(2 + 12 * k), int(8 + 10 * k))
        else:
            k = (t - 0.62) / 0.38; c = (int(120 - 100 * k), int(14 - 10 * k), int(18 - 12 * k))
        v = c5(*c); skyc.append(c)
        sky += bytes([2, 0, 0, v & 0xFF, v >> 8])
    sky += bytes([0])
    open(os.path.join(OUT, "menu_sky.bin"), "wb").write(sky)
    # OBJ: ember (16x16, 4bpp, palette 0 of OBJ): small glowing dot
    em = [0] * 256
    for y in range(16):
        for x in range(16):
            r = math.hypot(x - 7.5, y - 7.5)
            em[y * 16 + x] = 3 if r < 1.3 else 2 if r < 2.4 else 1 if r < 3.4 else 0
    obj = bytearray()
    for ty in range(2):
        for tx in range(2):
            obj += tile4([em[(ty * 8 + y) * 16 + tx * 8 + x] for y in range(8) for x in range(8)])
    # OBJ tiles go to name rows: tile 0,1 (row 0) and 16,17 (row 1)
    objv = bytearray(32 * 32)
    objv[0:64] = obj[0:64]; objv[16 * 32:16 * 32 + 64] = obj[64:128]
    for k, nm in enumerate(ICONS):
        t = ICON_T0 + k
        objv[t * 32:t * 32 + 32] = tile4([v for row in icon_pixels(nm) for v in row])
    open(os.path.join(OUT, "menu_obj.bin"), "wb").write(bytes(objv))
    # preview composite
    prev = Image.new("RGB", (256, 224))
    pp = prev.load()
    for y in range(224):
        for x in range(256): pp[x, y] = skyc[y // 2]
    scol = [(0, 0, 0)] + SCEN
    si = sidx.load(); li = lidx.load()
    for y in range(224):
        for x in range(256):
            if si[x, y]: pp[x, y] = scol[si[x, y]]
    fpal = [Mo.palette_rgb(ch, F) for ch in F.ROSTER[:6]]
    for y in range(224):
        for x in range(256):
            if li[x, y]: pp[x, y] = fpal[lpal[y // 8][x // 8] - 2][li[x, y]]
    prev.paste(lprev, (16, 8))
    d = ImageDraw.Draw(prev)
    for ci, ch in enumerate(F.ROSTER[:6]):
        d.text((lineup_centres()[ci] - 14, 84 if ci % 2 == 0 else 74), ch["name"], fill=(250, 246, 230))
    prev.resize((768, 672), Image.NEAREST).save(os.path.join(PREV, "splash.png"))
    with open(os.path.join(OUT, "menu.inc"), "w") as f:
        f.write("LOGO_T0 = %d\nLOGO_NT = %d\nSCEN_NT = %d\nLINE_NT = %d\nCLOUD_Y0 = %d\nCLOUD_Y1 = %d\n" % (
            LOGO_T0, len(ltiles) // 16, len(stiles), len(ftiles), CLOUD_Y0, CLOUD_Y1))
        f.write(".define LINE_X %s\n" % ", ".join(str(c) for c in lineup_centres()))
        f.write("LINE_N = %d\n" % LINE_N)
        f.write("LOGO_H = %d\n" % LOGO_H)
    # move list screens: 26 rows x 32 chars per fighter (ASCII 32..95)
    ml = bytearray()
    for ch in F.ROSTER:
        ml += movelist_text(ch)
    open(os.path.join(OUT, "movelist.bin"), "wb").write(ml)
    # assembly wrapper
    asm = ['; generated by tools/menu_art.py', '.segment "BANK29"',
           '.export line_tiles, scen_tiles', 'line_tiles: .incbin "line_tiles.bin"', 'scen_tiles: .incbin "scen_tiles.bin"',
           '.segment "BANK30"',
           '.export line_map, scen_map, logo2, logo_map, menu_pal, menu_sky, menu_obj, movelists',
           'line_map: .incbin "line_map.bin"', 'scen_map: .incbin "scen_map.bin"', 'logo2: .incbin "logo2.bin"',
           'logo_map: .incbin "logo_map.bin"', 'menu_pal: .incbin "menu_pal.bin"',
           '    .word %s' % ", ".join(str(c5(*c)) for c in [(0, 0, 0), (200, 60, 20), (255, 150, 40), (255, 240, 160)] + [(0, 0, 0)] * 12),
           'menu_sky: .incbin "menu_sky.bin"', 'menu_obj: .incbin "menu_obj.bin"', 'movelists: .incbin "movelist.bin"',
           '.segment "BANK30"', '.export fadeTab', 'fadeTab:']   # (read long: bank 0 is full)
    for lv in range(33):
        row = []
        for v in range(32):
            if lv <= 16: row.append(v * lv // 16)
            else: row.append(v + (31 - v) * (lv - 16) // 16)
        asm.append('    .byte ' + ", ".join(str(x) for x in row))
    open(os.path.join(OUT, "menu_art.s"), "w").write("\n".join(asm) + "\n")
    print("menu art: logo %d tiles, scenery %d tiles, lineup %d tiles" % (len(ltiles) // 16, len(stiles), len(ftiles)))

if __name__ == "__main__":
    main()

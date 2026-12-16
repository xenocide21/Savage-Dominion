#!/usr/bin/env python3
"""Asset generator for Savage Dominion.

Produces ../build/assets.s (+ .bin blobs) with:
  * the side-view stage (stage_pit.py): BG1 / BG2 tiles, maps, palettes, floor scroll factors
  * colour-math HDMA tables (translucent floor shadows, title band)
  * shaded ball sprites (OBJ tiles) in 15 sizes x 2 material halves
  * 2bpp font for the HUD (BG3)
  * sin/cos and reciprocal tables for the 3D projection
All sizes/constants shared with the assembly are written to ../build/consts.inc.
"""
import math, os, random
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "build")
PREV = os.path.join(HERE, "..", "preview")
os.makedirs(OUT, exist_ok=True)
os.makedirs(PREV, exist_ok=True)

# ------------------------------------------------------------------ camera / projection constants
# Side view: the camera looks straight at the fighting plane from CAMDIST away.
HORIZON = 124         # screen line of the horizon
FOCAL = 256           # focal length in pixels
CAMH = 40             # camera height above the floor, world units (= floor texels)
CAMDIST = 330         # hu from the camera to the fighting plane
STAGE_SC = 201        # screen pixels per 256 hu at the fighting plane (scale8 at CAMDIST)
FEET_Y = HORIZON + ((CAMH * 2 * STAGE_SC) >> 8)   # where standing feet meet the floor
FLOORTOP = 152        # screen line of the floor's far edge (a tile boundary)
STAGE_HALF = 300      # walls, hu either side of the stage centre
CAMX_MAX = 200        # the camera stops this far from the centre
MAXSEP = 220          # fighters can't separate further than the screen shows

def c5(r, g, b):
    """8-bit-per-channel rgb -> SNES BGR555 word"""
    return ((b >> 3) << 10) | ((g >> 3) << 5) | (r >> 3)

blobs = []            # (label, bytes, segment)
consts = {}

def blob(label, data, seg=None):
    blobs.append((label, bytes(data), seg))

consts.update(HORIZON=HORIZON, FOCAL=FOCAL, CAMH=CAMH, CAMDIST=CAMDIST, STAGE_SC=STAGE_SC, FEET_Y=FEET_Y,
              FLOORTOP=FLOORTOP, STAGE_HALF=STAGE_HALF, CAMX_MAX=CAMX_MAX, MAXSEP=MAXSEP)

# ------------------------------------------------------------------ 4bpp tile helper
def tiles4(img, w, h):
    """img -> list of 4bpp planar 8x8 tiles (row-major), map entries"""
    out, idx, mp = [], {}, []
    px = img.load()
    for ty in range(h // 8):
        for tx in range(w // 8):
            b = bytearray(32)
            for y in range(8):
                for x in range(8):
                    v = px[tx * 8 + x, ty * 8 + y] & 15
                    for p in range(4):
                        if v >> p & 1:
                            b[(p // 2) * 16 + y * 2 + (p & 1)] |= 0x80 >> x
            k = bytes(b)
            if k not in idx:
                idx[k] = len(out); out.append(k)
            mp.append(idx[k])
    return out, mp

# ------------------------------------------------------------------ stage 1: THE PIT (underground fight club)
# BG2 = far brick wall and crowd (slow parallax); BG1 = lamps, cage barrier and the
# concrete floor.  Both maps are 512 x 256 and repeat every 128 px (BG1) / 256 px (BG2).
# The floor's pseudo-perspective comes from a per-line BG1 scroll table (HDMA).
import stage_pit, stage_caldera, stage_cathedral, stage_lab, stage_foundry, stage_rooftop, stage_graveyard, stage_rooffall, stage_throne
# every arena: (name shown in the arena select, generator).  Arena 0 keeps its data in the
# original banks; arena k >= 1 has its tiles and its maps, palette and palette animations in
# the banks STAGE_BANKS gives it.
STAGES = [("THE PIT", stage_pit), ("THE CALDERA", stage_caldera), ("THE CATHEDRAL", stage_cathedral), ("THE LABORATORY", stage_lab), ("THE FOUNDRY", stage_foundry), ("THE ROOFTOP", stage_rooftop), ("THE GRAVEYARD", stage_graveyard)]
# hidden arenas after them: loaded by the game itself, not offered in the arena select
HIDDEN_STAGES = [("THE DROP", stage_rooffall),         # the Rooftop's stage Fatality (src/inter.s roofSeq)
                 ("THE THRONE OF ETERNITY", stage_throne)]   # The Sovereign's Great Hall (the last fight)
STAGE_BANKS = [(20, 21), (22, 23), (24, 25), (26, 27), (28, 31), (6, 7), (8, 9), (10, 11)]   # (tiles, maps etc.) for arenas 1..8
                                                    # (banks 32-63 are the fighters')

def stage_layer(img, name, pal_of_row, limit, seg_t, seg_m):
    t, m = tiles4(img, 512, 256)
    blank = bytes(32)
    if t[0] != blank:                       # tile 0 stays empty (transparent)
        t = [blank] + t
        m = [i + 1 for i in m]
    assert len(t) <= limit, "%s uses %d tiles (limit %d)" % (name, len(t), limit)
    mp = bytearray(64 * 32 * 2)
    for ty in range(32):
        for tx in range(64):
            e = m[ty * 64 + tx] | (pal_of_row(ty) << 10)
            pos = (ty * 32 + (tx % 32)) + (0 if tx < 32 else 32 * 32)
            mp[pos * 2] = e & 0xFF; mp[pos * 2 + 1] = e >> 8
    blob(name + "_tiles", b"".join(t), seg_t)
    blob(name + "_map", mp, seg_m)
    return len(t)

stage_rows = []
for si, (sname, gen) in enumerate(STAGES + HIDDEN_STAGES):
    r = gen.draw(512, 256, FLOORTOP, FEET_Y)
    far_img_, far_pal_, near_img_, near_pal_, floor_pal_ = r[:5]
    anims = r[5] if len(r) > 5 else []
    sfx_ = "" if si == 0 else "_%d" % si
    tN, tF, sm = (2, 13, 4) if si == 0 else (STAGE_BANKS[si - 1][0], STAGE_BANKS[si - 1][0], STAGE_BANKS[si - 1][1])
    nn = stage_layer(near_img_, "near" + sfx_, lambda ty: 4 if ty * 8 >= FLOORTOP else 3, 512, tN, sm)
    nf = stage_layer(far_img_, "far" + sfx_, lambda ty: 2, 256, tF, sm)
    pal = []
    for p_ in (far_pal_, near_pal_, floor_pal_):
        pal += list(p_) + [(0, 0, 0)] * (16 - len(p_))
    blob("stgpal" + sfx_, b"".join(bytes([c5(*c) & 0xFF, c5(*c) >> 8]) for c in pal), sm)
    an = bytearray([len(anims)])
    for cg, per, frames in anims:
        an += bytes([cg, per, len(frames), len(frames[0])])
        for fr in frames:
            for c in fr: an += bytes([c5(*c) & 0xFF, c5(*c) >> 8])
    blob("stganim" + sfx_, an, sm)
    stage_rows.append((sfx_, nn, nf, sname))
    if si == 0:
        n_near, n_far = nn, nf
        far_pal, near_pal, floor_pal = far_pal_, near_pal_, floor_pal_
consts["NARENA"] = len(STAGES)
consts["ARENA_ROOF"] = [n for n, _ in STAGES].index("THE ROOFTOP")
consts["ARENA_FALL"] = len(STAGES)
consts["ARENA_THRONE"] = len(STAGES) + 1
consts["NEAR_TILES"], consts["FAR_TILES"] = n_near, n_far

# per 2-line floor band: horizontal scroll factor * 128 (1.0 at the feet line)
bands = list(range(FLOORTOP, 224, 2))
floor_k = [max(1, min(255, int(round(128 * (y + 1 - HORIZON) / (FEET_Y - HORIZON))))) for y in bands]
blob("floor_k", bytes(floor_k))
consts["FLOOR_BANDS"] = len(bands)
# CGADSUB + COLDATA (HDMA mode 1): translucent shadows only on the floor lines
def runs(n, a, b):
    out = bytearray()
    while n > 0:
        k = min(127, n); out += bytes([k, a, b]); n -= k
    return out
blob("math_fight", runs(FLOORTOP, 0x00, 0xE0) + runs(1, 0x50, 0xE0) + b"\0")
# Absolute Dominion: the arena's light turns - every line adds a fixed magenta-violet (red and
# blue) to the backgrounds and backdrop (not the fighters, not the HUD); two strengths, pulsed
blob("math_dom1", runs(1, 0x23, 0xA0 | 4) + b"\0")
blob("math_dom2", runs(1, 0x23, 0xA0 | 8) + b"\0")
# BEYOND THE FOURTH WALL: the pink-red mist when the body bursts on the glass - everything but
# the HUD's BG3 gets a fixed red added (green and blue are set once by domNmi); three strengths
for i, r in enumerate((24, 15, 8)):
    blob("math_mist%d" % (i + 1), runs(1, 0x3B, 0x20 | r) + b"\0")
# ... and the blood on the glass: BG3 overlays (tools/splat.py), tiles and maps in BANK16
import splat as _splat
_st, _sm, _sn, _sp = _splat.build()
blob("spl_tiles", _st, 16)
blob("spl_maps", b"".join(_sm), 16)
_sp.save(os.path.join(PREV, "splat.png"))
consts.update(SPL_T0=_splat.SPL_T0, SPL_TB=len(_st), SPL_ROW0=_splat.SPL_ROW0, SPL_MAPB=len(_sm[0]), SPL_NMAP=len(_sm))
# THE THRONE OF ETERNITY, outside: the castle as a Mode 7 plane (tools/castle_m7.py)
import castle_m7 as _m7
_mc, _mm, _mp, _mpal, _mprev = _m7.build()
_m7.preview(_mprev.crop((256, 0, 768, 512)), os.path.join(PREV, "castle_m7.png"))
blob("m7_chr", _mc, 124)
blob("m7_map", _mm, 125)
_fa, _fz = _m7.tables()
blob("m7_floorA", _fa, 126)
blob("m7_floorZ", _fz, 126)
blob("m7_split", _m7.split_table(), 126)
blob("m7_pal", _mpal, 126)
blob("m7_sky", _m7.sky(), 126)
blob("m7_skyL", _m7.sky_flash(), 126)
for (_k, _st), (_r, _d) in _mp.items():
    blob("m7_%s%d" % (_k, _st), _d, 126)
    consts.update({"M7_%s_X" % _k.upper(): _r[0] // 8, "M7_%s_Y" % _k.upper(): _r[1] // 8,
                   "M7_%s_W" % _k.upper(): (_r[2] - _r[0]) // 8, "M7_%s_H" % _k.upper(): (_r[3] - _r[1]) // 8})
consts.update(M7_CHRB=len(_mc), M7_NCOL=len(_mpal) // 2, M7_FB=_m7.MAP_FB)
BAND = 176
blob("math_title", runs(FLOORTOP, 0x00, 0xE0) + runs(BAND - FLOORTOP, 0x50, 0xE0) +
     runs(2, 0x20, 0x60 | 22) + runs(2, 0x20, 0x60 | 9) + runs(1, 0x00, 0xE0) + b"\0")
blob("tm_title", bytes([127, 0x17, BAND - 127, 0x17, 1, 0x14, 0]))

# 2bpp font (5x7 in 8x8), ASCII 32..95, palette 0 entries 1..3 (fill, shadow, highlight)
FONT = {}
def glyph(ch, rows): FONT[ch] = rows
import string
G = {
"0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
"2": ".###.|#...#|....#|...#.|..#..|.#...|#####", "3": ".###.|#...#|....#|..##.|....#|#...#|.###.",
"4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.", "5": "#####|#....|####.|....#|....#|#...#|.###.",
"6": "..##.|.#...|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
"8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|...#.|.##..",
"A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
"C": ".###.|#...#|#....|#....|#....|#...#|.###.", "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
"E": "#####|#....|#....|####.|#....|#....|#####", "F": "#####|#....|#....|####.|#....|#....|#....",
"G": ".###.|#...#|#....|#.###|#...#|#...#|.####", "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
"I": ".###.|..#..|..#..|..#..|..#..|..#..|.###.", "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
"K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "L": "#....|#....|#....|#....|#....|#....|#####",
"M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N": "#...#|#...#|##..#|#.#.#|#..##|#...#|#...#",
"O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P": "####.|#...#|#...#|####.|#....|#....|#....",
"Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
"S": ".####|#....|#....|.###.|....#|....#|####.", "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
"U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
"W": "#...#|#...#|#...#|#.#.#|#.#.#|#.#.#|.#.#.", "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
"Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
"!": "..#..|..#..|..#..|..#..|..#..|.....|..#..", ".": ".....|.....|.....|.....|.....|.....|..#..",
"-": ".....|.....|.....|#####|.....|.....|.....", ":": ".....|..#..|.....|.....|.....|..#..|.....",
"/": "....#|...#.|...#.|..#..|.#...|.#...|#....", "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
"'": "..#..|..#..|.....|.....|.....|.....|.....", "?": ".###.|#...#|....#|...#.|..#..|.....|..#..",
">": "#....|.#...|..#..|...#.|..#..|.#...|#....", "<": "....#|...#.|..#..|.#...|..#..|...#.|....#",
"=": ".....|.....|#####|.....|#####|.....|.....", "*": ".....|#.#.#|.###.|#####|.###.|#.#.#|.....",
"^": "..#..|.#.#.|#...#|.....|.....|.....|.....", ",": ".....|.....|.....|.....|.....|..#..|.#...",
"(": "...#.|..#..|.#...|.#...|.#...|..#..|...#.", ")": ".#...|..#..|...#.|...#.|...#.|..#..|.#...",
"#": ".#.#.|#####|.#.#.|.#.#.|.#.#.|#####|.#.#.",
"$": "..#..|..#..|#####|.###.|.###.|.#.#.|#...#", "%": "..#..|..#..|###..|.##..|.##..|.#...|#....",
"&": ".....|.....|.....|..#..|.....|.....|.....",
}
font = bytearray()
for code in range(32, 96):
    ch = chr(code)
    b = bytearray(16)
    if ch in G:
        rows = G[ch].split("|")
        grid = [[c == "#" for c in r] for r in rows]
        for y in range(8):
            for x in range(-1, 7):
                v = 0
                def on(yy, xx): return 0 <= yy < 7 and 0 <= xx < 5 and grid[yy][xx]
                if on(y, x): v = 1
                elif any(on(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) or on(y - 1, x - 1): v = 2   # dark outline
                if v & 1: b[y * 2] |= 0x80 >> (x + 1) if x < 7 else 0
                if v & 2: b[y * 2 + 1] |= 0x80 >> (x + 1) if x < 7 else 0
    font += b
blob("font2", font, 13)
# HUD bar tiles (2bpp, indices 64..): empty, full, end caps
bars = bytearray()
for kind in range(9):                           # 0..8 filled pixels (health bar segment)
    b = bytearray(16)
    for y in range(8):
        for x in range(8):
            if y in (0, 7): v = 2
            elif x < kind: v = 3 if y < 3 else 1
            else: v = 2 if y in (1, 6) else 0
            if v & 1: b[y * 2] |= 0x80 >> x
            if v & 2: b[y * 2 + 1] |= 0x80 >> x
    bars += b
blob("bar2", bars, 13)
consts["BAR_TILE0"] = 64

# BG palettes (CGRAM 0..127): 0 backdrop/HUD, 1 panorama
bgpal = [0] * 128
bgpal[0] = c5(12, 2, 6)          # backdrop: near-black red
bgpal[1] = c5(250, 246, 230); bgpal[2] = c5(20, 16, 30); bgpal[3] = c5(255, 214, 90)   # BG3 pal0: text
bgpal[5] = c5(250, 90, 70); bgpal[6] = c5(20, 16, 30); bgpal[7] = c5(255, 170, 120)   # BG3 pal1: P1 bar
bgpal[9] = c5(90, 170, 250); bgpal[10] = c5(20, 16, 30); bgpal[11] = c5(170, 220, 255) # BG3 pal2: P2 bar
bgpal[13] = c5(186, 14, 20); bgpal[14] = c5(18, 6, 10); bgpal[15] = c5(255, 86, 62)   # BG3 pal3: logo (blood)
for base, pal in ((32, far_pal), (48, near_pal), (64, floor_pal)):
    for i, c in enumerate(pal): bgpal[base + i] = c5(*c)
blob("bg_pal", b"".join(bytes([c & 0xFF, c >> 8]) for c in bgpal))

# ------------------------------------------------------------------ ball sprites
# radii 2..8 in 16x16 cells, 9..16 in 32x32 cells.  Shades 1..7 (variant A) / 8..14 (B), 15 = outline.
SMALL = list(range(2, 9))
LARGE = list(range(9, 17))

def ball_img(r, size, hi):
    im = Image.new("P", (size, size), 0)
    p = im.load()
    c = size / 2.0
    lx, ly, lz = -0.45, -0.55, 0.70
    for y in range(size):
        for x in range(size):
            dx, dy = (x + 0.5 - c) / r, (y + 0.5 - c) / r
            d2 = dx * dx + dy * dy
            if d2 <= 1.0:
                dz = math.sqrt(1 - d2)
                lam = max(0.0, dx * lx + dy * ly + dz * lz)
                spec = lam ** 18
                v = 1 + int(min(6, lam * 5.2 + spec * 3))
                if d2 > 0.80 and r >= 4: v = 1               # dark rim reads as an outline
                p[x, y] = v + (7 if hi else 0)
    return im

def obj_tiles(img):
    """4bpp tiles of an image (row-major 8x8)"""
    t, _ = tiles4(img, img.width, img.height)
    # tiles4 dedups; keep all instead
    out = []
    px = img.load()
    for ty in range(img.height // 8):
        for tx in range(img.width // 8):
            b = bytearray(32)
            for y in range(8):
                for x in range(8):
                    v = px[tx * 8 + x, ty * 8 + y] & 15
                    for pl in range(4):
                        if v >> pl & 1:
                            b[(pl // 2) * 16 + y * 2 + (pl & 1)] |= 0x80 >> x
            out.append(bytes(b))
    return out

# OBJ VRAM: 512 tiles in a 16-wide grid.  Place 32x32 balls first (4x4 blocks), then 16x16.
grid = [[None] * 16 for _ in range(32)]
objtile = {}   # (kind, r, hi) -> top-left tile number
def place(w, imgtiles, key):
    n = w // 8
    for gy in range(0, 32, n):
        for gx in range(0, 16, n):
            if all(grid[gy + j][gx + i] is None for j in range(n) for i in range(n)):
                for j in range(n):
                    for i in range(n):
                        grid[gy + j][gx + i] = imgtiles[j * n + i]
                objtile[key] = gy * 16 + gx
                return
    raise Exception("OBJ VRAM full")

# the Super FX-rendered fighters: all of name table 0 (each fighter's 64-px strip, rows
# 0..127) and the top 4 rows of name table 1 (rows 128..159); the select screen's cursors
# go in table 1's last 4 rows (select.s)
for gy in list(range(0, 20)) + list(range(28, 32)):
    for gx in range(16): grid[gy][gx] = b"RESERVED"
# ground shadow: dark ellipse 32x16 (two 16x16 cells), palette 7 with colour math subtract
sh = Image.new("P", (32, 16), 0); sp = sh.load()
for y in range(16):
    for x in range(32):
        if ((x + 0.5 - 16) / 15) ** 2 + ((y + 0.5 - 8) / 6) ** 2 <= 1: sp[x, y] = 1
place(16, obj_tiles(sh.crop((0, 0, 16, 16))), ("SH", 0, 0))
place(16, obj_tiles(sh.crop((16, 0, 32, 16))), ("SH", 1, 0))
# blood splatter (16x16) 3 frames: a ragged pool with drips running down
for f in range(3):
    im = Image.new("P", (16, 16), 0); p = im.load()
    rad = 3.5 + f * 2.2
    for y in range(16):
        for x in range(16):
            dx, dy = x + 0.5 - 8, y + 0.5 - 8
            # wider sideways, stretched downward where the drips run
            down = max(dy, 0.0)
            drip = 1.0 + 0.9 * max(0.0, math.cos(dx * 1.9)) ** 4 * min(1.0, down / 4.0)
            d = math.hypot(dx * 0.9, dy * (0.8 if dy < 0 else 0.6)) / drip
            ragged = 0.85 + 0.15 * math.sin(math.atan2(dy, dx) * 7 + f)
            if d < rad * ragged + 1.0 and d < 7.8:
                p[x, y] = 3 if d < rad * 0.45 else (2 if d < rad * 0.8 else 1)
    place(16, obj_tiles(im), ("SP", f, 0))
# blood pool welling up under a Fatality corpse: 4 growth stages, each 64x16 (four 16x16
# cells), a flat ragged ellipse on the floor: dark rim, mid body, a wet sheen near the top
for st in range(4):
    im = Image.new("P", (64, 16), 0); p = im.load()
    rx, ry = 11 + st * 6.8, 2.6 + st * 1.5
    for y in range(16):
        for x in range(64):
            dx, dy = x + 0.5 - 32, y + 0.5 - 8.5
            a = math.atan2(dy * 3, dx)
            rag = 1.0 + 0.10 * math.sin(a * 5 + st) + 0.06 * math.sin(a * 11 + 2 * st)
            d = math.hypot(dx / rx, dy / ry) / rag
            if d <= 1.0:
                c = 1 if d > 0.86 else 2
                sx, sy = dx / rx + 0.25, dy / ry + 0.35          # wet sheen up and to the left
                if st > 0 and math.hypot(sx * 1.3, sy) < 0.28 + 0.03 * st: c = 3
                p[x, y] = c
        # a lobe or two running off along the floor on the bigger stages
    for k in range(4):
        place(16, obj_tiles(im.crop((k * 16, 0, k * 16 + 16, 16))), ("PL", st, k))
# muzzle flash (16x16, 2 frames): a hot white core, yellow, orange spikes
for f in range(2):
    im = Image.new("P", (16, 16), 0); p = im.load()
    for y in range(16):
        for x in range(16):
            dx, dy = x + 0.5 - 8, y + 0.5 - 8
            a = math.atan2(dy, dx); r = math.hypot(dx, dy)
            spike = (0.55 + 0.45 * abs(math.cos(a * 3))) * (7.6 if f == 0 else 4.6)
            if r < spike:
                p[x, y] = 3 if r < spike * 0.35 else (2 if r < spike * 0.7 else 1)
    place(16, obj_tiles(im), ("MZ", f, 0))
# THE SOVEREIGN's portal (a magenta tear standing in the air): 32x64 from two 16x16 cells per
# stage - the top cap and the middle, left half; the right half is the same flipped, the
# bottom the cap flipped, the middle used twice.  Colours 4-7 of OBJ palette 2 (game.s
# flashPal: deep violet void, magenta, pink, white-hot rim).  Three stages: a slit, opening, open
for st, W in enumerate((2.5, 8.0, 14.5)):
    for part in ("cap", "mid"):
        im = Image.new("P", (16, 16), 0); p = im.load()
        for y in range(16):
            if part == "cap":
                w = W * math.sqrt(max(0.0, (y + 0.5) / 16.0))
            else:
                w = W * (1.0 + 0.06 * math.sin(y * 1.7 + st))
            w += 0.8 * math.sin(y * 2.3 + st * 1.3)                       # (ragged)
            for x in range(16):
                d = 16 - x - 0.5
                if d < w - 3.2: v = 4 if st else 6
                elif d < w - 1.4: v = 5
                elif d < w: v = 6
                elif d < w + 1.0 and (x + y + st) % 3 == 0: v = 7
                else: v = 0
                if st == 0 and 0 < v and d < w - 0.6: v = 7
                p[x, y] = v
        place(16, obj_tiles(im), ("PT", st, part))
# THE THRONE OF ETERNITY's surge: floating debris - a shard of stone edged in violet light,
# and a mote of the dimensional energy (OBJ palette 2, colours 4-7, as the portal)
im = Image.new("P", (16, 16), 0); p = im.load()
for (x, y) in [(6, 5), (7, 5), (8, 5), (5, 6), (6, 6), (7, 6), (8, 6), (9, 6), (5, 7), (6, 7), (7, 7), (8, 7), (9, 7), (10, 7),
               (6, 8), (7, 8), (8, 8), (9, 8), (10, 8), (7, 9), (8, 9), (9, 9), (8, 10)]:
    p[x, y] = 4
for (x, y) in [(6, 5), (5, 6), (5, 7), (6, 8), (7, 9), (8, 10)]: p[x, y] = 6
for (x, y) in [(10, 7), (10, 8), (9, 9)]: p[x, y] = 5
place(16, obj_tiles(im), ("DB", 0))
im = Image.new("P", (16, 16), 0); p = im.load()
for (x, y) in [(7, 6), (8, 6), (6, 7), (9, 7), (6, 8), (9, 8), (7, 9), (8, 9)]: p[x, y] = 5
for (x, y) in [(7, 7), (8, 7), (7, 8), (8, 8)]: p[x, y] = 7
place(16, obj_tiles(im), ("DB", 1))
objvram = bytearray()
for gy in range(32):
    for gx in range(16):
        objvram += grid[gy][gx] if grid[gy][gx] and grid[gy][gx] != b"RESERVED" else bytes(32)
blob("obj_tiles", objvram, 12)

def words(v): return b"".join(bytes([x & 0xFF, (x >> 8) & 0xFF]) for x in v)

# ---- Super FX: renderer program and circle half-width table, copied to Game Pak RAM at boot
import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsu as _gsu
_code, _gsyms = _gsu.Asm(0x5000).assemble(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "fx.gsu")).read())
_hot = _gsyms["hotEnd"] - _gsyms["hot"]
assert _gsyms["hot"] % 16 == 0 and _hot <= 560, "GSU hot code has outgrown the cache window: %d bytes" % _hot
print("gsu: hot code %d bytes (512 cached)" % _hot)
blob("gsu_code", _code, 15)
consts["GSU_SIZE"] = len(_code)
consts["GSU_START"] = _gsyms["start"]
rcp = bytearray()                       # 65536 / dy for edge slopes (GSU has no divide)
for dy in range(256):
    v = 32767 if dy < 2 else min(32767, 65536 // dy)
    rcp += bytes([v & 0xFF, v >> 8])
circ = bytearray()                      # circle half widths, [r][dy]
for r in range(32):
    for dy in range(32):
        circ.append(int(math.sqrt(max(0.0, (r + 0.5) ** 2 - dy * dy))) if dy <= r else 0)
blob("gsu_circ", rcp + circ, 15)        # $2000 reciprocals, $2200 circle table
consts["SHADOW_TILE"] = objtile[("SH", 0, 0)]
consts["SHADOW_TILE2"] = objtile[("SH", 1, 0)]
consts["SPARK_TILE"] = objtile[("SP", 0, 0)]
consts["MUZ_TILE"] = objtile[("MZ", 0, 0)]
consts["MUZ_TILE1"] = objtile[("MZ", 1, 0)]
for _st in range(4):
    for _k in range(4): consts["POOL_%d_%d" % (_st, _k)] = objtile[("PL", _st, _k)]
consts["SPARK_TILE1"] = objtile[("SP", 1, 0)]
consts["DEBRIS_TILE0"] = objtile[("DB", 0)]
consts["DEBRIS_TILE1"] = objtile[("DB", 1)]
for _st in range(3):
    consts["PORT_CAP%d" % _st] = objtile[("PT", _st, "cap")]
    consts["PORT_MID%d" % _st] = objtile[("PT", _st, "mid")]
consts["SPARK_TILE2"] = objtile[("SP", 2, 0)]

# ------------------------------------------------------------------ math tables
sinT = bytearray(); cosT = bytearray()
for a in range(256):
    sinT.append(int(round(127 * math.sin(a * 2 * math.pi / 256))) & 0xFF)
    cosT.append(int(round(127 * math.cos(a * 2 * math.pi / 256))) & 0xFF)
blob("sin8", sinT); blob("cos8", cosT)
# reciprocal: recip[f] = FOCAL*256/f for f in 0..1023 (f in world units); clamp
rec = [min(65535, (FOCAL * 256) // max(1, f)) for f in range(1024)]
blob("recip", words(rec), 1)
sc8 = [min(255, 65536 // max(1, i * 4 + 2)) for i in range(256)]
blob("scale8", bytes(sc8))
# atan2 helper: angle (0..255) for (dx, dy) with |dx|,|dy| <= 31 (5-bit + sign handled in code) -> 64x64 table
at = bytearray()
for dy in range(-32, 32):
    for dx in range(-32, 32):
        at.append(int(round(math.atan2(dy, dx) * 128 / math.pi)) & 0xFF if (dx or dy) else 0)
blob("atan64", at, 1)

# ------------------------------------------------------------------ emit
with open(os.path.join(OUT, "consts.inc"), "w") as f:
    for k, v in consts.items():
        f.write("%s = %d\n" % (k, v))
segs = {}
with open(os.path.join(OUT, "assets.s"), "w") as f:
    f.write("; generated by tools/gen_assets.py\n.include \"consts.inc\"\n")
    for label, data, seg in blobs:
        fn = label + ".bin"
        open(os.path.join(OUT, fn), "wb").write(data)
        f.write('.segment "%s"\n.export %s\n%s: .incbin "%s"\n' %
                ("BANK%d" % seg if seg is not None else "RODATA", label, label, fn))
    # the arena table: per arena near tiles (long, bytes), far tiles (long, bytes), near map,
    # far map, palette (CGRAM 32-79), palette animations (longs); 22 bytes each
    f.write('.segment "RODATA"\n.export stageTab, arenaNames\nstageTab:\n')
    for sfx_, nn, nf, sname in stage_rows:
        f.write("    .faraddr near%s_tiles\n    .word %d\n    .faraddr far%s_tiles\n    .word %d\n" % (sfx_, nn * 32, sfx_, nf * 32))
        f.write("    .faraddr near%s_map, far%s_map, stgpal%s, stganim%s\n" % (sfx_, sfx_, sfx_, sfx_))
    f.write("arenaNames: .word %s\n" % ", ".join(".loword(arenaName%d)" % i for i in range(len(stage_rows))))
    for i, (_, _, _, sname) in enumerate(stage_rows):
        f.write('arenaName%d: .byte "%s", 0\n' % (i, sname))
print("stage tiles: near %d, far %d; OBJ tiles used %d" %
      (n_near, n_far, sum(1 for r in grid for c in r if c)))

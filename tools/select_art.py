#!/usr/bin/env python3
"""Character select screen art -> build/select_art.s (+ preview/select_art.png)

  BG2 (4bpp)  the backdrop: header bar, the two player panels (spotlight, floor disc,
              frame, a dark band for the text) and the wells of the portrait grid.  It is
              symmetric, so the right half is the left half mirrored with palette 7.
  BG1 (4bpp)  the 6 x 2 portrait grid: a 24 x 24 headshot per finished fighter, rendered
              from its real model (tools/model.py) in its own palette; a locked
              silhouette for fighters still to be built.
  OBJ         the cursor frames (32 x 32): player 1, player 2, CPU.
  CGRAM 0-15 text (BG3 palettes 0-3), 16-95 portraits (BG palettes 1-5), 96-127 backdrop
  (BG palettes 6-7); OBJ palettes 4-5 the cursors.

Layout (8 px rows): 1 title | 2 name | 3-13 the fighter | 15 origin | 16 style | 17 weapon
| 18-20 biography | 21-26 the grid (cols 7-24), player status either side of it.
"""
import os, sys
from collections import Counter
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fighters as F
import model as M

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT, PREV = os.path.join(ROOT, "build"), os.path.join(ROOT, "preview")

GRID_X, GRID_Y, CELL = 56, 172, 24      # (BG1 is scrolled 4 px down to put the grid at 172)      # portrait grid origin and cell size (pixels)
FEET_Y = 110                            # where the preview fighters stand
PORT_PALS = (1, 2, 3, 4, 5)             # BG palettes for portraits
PAL_P1, PAL_P2 = 6, 7                   # backdrop palettes (left / right half)

def c5(r, g, b): return ((b >> 3) << 10) | ((g >> 3) << 5) | (r >> 3)
def rgb(w): return ((w & 31) << 3, ((w >> 5) & 31) << 3, ((w >> 10) & 31) << 3)

# ------------------------------------------------------------------ palettes
TEXT = [(8, 6, 12), (250, 246, 230), (16, 12, 24), (255, 214, 90),      # 0 white
        (0, 0, 0), (255, 104, 80), (16, 12, 24), (255, 170, 120),         # 1 player 1 red
        (0, 0, 0), (100, 176, 255), (16, 12, 24), (170, 220, 255),        # 2 player 2 blue
        (0, 0, 0), (255, 200, 64), (16, 12, 24), (255, 240, 170)]         # 3 gold
NEUTRAL = [(12, 11, 16), (24, 23, 32), (40, 40, 52), (70, 70, 86), (130, 130, 150)]   # backdrop 1..5
RAMP_RED = [(26, 8, 12), (42, 12, 16), (62, 16, 20), (86, 22, 24), (114, 30, 28), (150, 40, 34), (196, 60, 44), (246, 104, 72)]
RAMP_BLUE = [(8, 12, 30), (12, 18, 46), (16, 26, 66), (20, 36, 92), (26, 50, 124), (34, 68, 162), (50, 100, 210), (100, 160, 252)]
T0 = 6                                  # tint ramp: backdrop indices 6..13
def back_pal(ramp): return [(0, 0, 0)] + NEUTRAL + ramp + [(0, 0, 0), (0, 0, 0)]

# ------------------------------------------------------------------ backdrop (left half, mirrored)
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
def dith(v, x, y):
    """fractional ramp level -> integer, ordered dither"""
    i = int(v); f = v - i
    return i + (1 if f * 16 > BAYER[y & 3][x & 3] + 0.5 else 0)

# the tournament intermission (same tile set): a stone pole down the middle holding the
# ladder's portraits (BG1, cells INT_COL.. at rows INT_ROW0 - 3k, shifted INT_DX px
# right), and the bottom band plain (the countdown and the choice go there)
LADDER = min(8, len(F.ROSTER))          # the pole's cells: a window on the ladder (every playable fighter,
INT_COL, INT_ROW0, INT_DX = 14, 24, 4  # the mirror match last) that moves up it past 8
def pole_x0(): return INT_COL * 8 + INT_DX - 3        # 3 px of pole either side of a cell

def backdrop(inter=False):
    W, H = 128, 224
    img = Image.new("P", (W, H), 1)
    px = img.load()
    for y in range(H):
        for x in range(W):
            v = None
            if y < 15: v = ("n", 2 if y in (0, 13) else 1)
            elif y == 15: v = ("n", 4)
            elif y < 168:                                           # the player panel
                t = (y - 16) / 151
                lvl = 2.4 - 1.6 * t                                 # top a little lighter
                d = ((x - 64) / 50) ** 2 + ((y - 74) / 64) ** 2     # spotlight behind the fighter
                if d < 1: lvl += 2.6 * (1 - d) ** 1.5
                e = ((x - 64) / 34) ** 2 + ((y - FEET_Y) / 5.5) ** 2   # floor disc
                if e < 1: lvl = max(lvl, 3.2 + 2.2 * (1 - e))
                if y >= 118:                                        # dark band behind the text
                    lvl = 1.0 - 0.6 * (y - 118) / 49
                    if y == 118: lvl = 4
                if y <= 24: lvl = 0.6                               # name plate
                lvl = max(0, min(7, dith(lvl, x, y)))
                v = ("t", lvl)
                if x in (3, 124) and 25 <= y <= 166 or y == 25 and 3 <= x <= 124:   # frame
                    v = ("t", 6 if y < 118 else 4)
                if x >= 126: v = ("n", 0)                           # the gap between the panels
            elif y == 167: v = ("n", 0)
            else:                                                   # grid row: status area / wells
                if x < GRID_X:
                    v = ("t", max(0, min(2, dith(1.4 - (y - 168) / 60, x, y))))
                    if x == GRID_X - 2: v = ("t", 5)
                elif y < GRID_Y or y >= GRID_Y + 2 * CELL: v = ("n", 0)
                else:
                    v = ("n", 2 if (y - GRID_Y) % CELL < 12 else 1)
            if inter and y >= 168:                                  # plain band, both halves
                v = ("t", max(0, min(2, dith(1.4 - (y - 168) / 60, x, y))))
                if y == 168: v = ("t", 5)
            if inter:                                               # the pole (neutral colours:
                top = (INT_ROW0 - 3 * (LADDER - 1)) * 8 - 6         #  the same in both halves)
                bot = (INT_ROW0 + 3) * 8 + 2
                if x >= pole_x0() and top <= y < bot:
                    yy = y - top
                    edge = x == pole_x0()
                    if y < top + 4 or y >= bot - 3: v = ("n", 4 if y in (top, bot - 1) else 3)
                    elif edge: v = ("n", 4)
                    elif x == pole_x0() + 1: v = ("n", 0)
                    else: v = ("n", 2 if (x + yy // 3) % 5 else 1)
                    if bot <= y: v = ("n", 0)
            kind, lvl = v
            px[x, y] = (1 + lvl) if kind == "n" else (T0 + lvl)
    return img

# ------------------------------------------------------------------ portraits
def portrait(ch, sc=1.0, cx=11, cy=11, S=4, N=CELL):
    """24x24 headshot in the fighter's palette indices: render at 4x, majority-vote down, outline"""
    J = F.fk(ch, ch["stance"])
    big = Image.new("P", (N * S, N * S), 0)
    hx, hy = J[3][0], J[3][1]
    M.render(ch, F, J, list(range(16)), scale=sc * S, img=big, at=(cx * S - hx * sc * S, cy * S + hy * sc * S))
    bp = big.load()
    out = Image.new("P", (N, N), 0); po = out.load()
    for y in range(N):
        for x in range(N):
            c = Counter(bp[x * S + i, y * S + j] for i in range(S) for j in range(S))
            if c[0] > S * S // 2: continue
            del c[0]
            po[x, y] = c.most_common(1)[0][0]
    o = out.copy(); r = o.load()
    for y in range(N):
        for x in range(N):
            if po[x, y] == 0 and any(0 <= x + dx < N and 0 <= y + dy < N and po[x + dx, y + dy]
                                     for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                r[x, y] = M.INK
    for i in range(N): r[i, 0] = r[0, i] = M.INK                # cell border (top / left)
    return o

def locked():
    """silhouette for a fighter not built yet (backdrop palette: neutrals 1..5)"""
    N = CELL
    img = Image.new("P", (N, N), 0); d = ImageDraw.Draw(img)
    d.ellipse((7, 4, 16, 15), fill=3)                              # head
    d.polygon([(3, 24), (5, 18), (9, 16), (15, 16), (19, 18), (21, 24)], fill=3)   # shoulders
    q = [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."]
    for yy, row in enumerate(q):
        for xx, c in enumerate(row):
            if c == "#": img.putpixel((10 + xx, 6 + yy), 5)
    px = img.load()
    for i in range(N): px[i, 0] = px[0, i] = 1
    return img

def pack_palettes(ports, limit=15):
    """fighters' portrait colours -> as few 15-colour palettes as possible (first fit, the
    portraits with the most colours first; a portrait that fits nowhere has its closest
    colours merged until it does)"""
    import random
    def run(order):
        res, pals = {}, []
        for k in order: res[k] = _pack_one(pals, *ports[k], limit)
        err = 0
        for k in range(len(ports)):              # how far each portrait's pixels moved
            words, img = ports[k]; pi, rm = res[k]
            for v in img.getdata():
                if v: err += sum((a - b) ** 2 for a, b in zip(rgb(words[v]), rgb(pals[pi][rm[v] - 1])))
        return err, pals, res
    base = sorted(range(len(ports)), key=lambda k: -len(set(ports[k][1].getdata()) - {0}))
    best = run(base)
    rnd = random.Random(12)                      # (fixed seed: the same packing every build)
    for _ in range(60 if len(ports) > 2 else 0):
        o = list(base); rnd.shuffle(o)
        r = run(o)
        if r[0] < best[0]: best = r
    _, pals, res = best
    return pals, [res[k][0] for k in range(len(ports))], [res[k][1] for k in range(len(ports))]

def _pack_one(pals, words, img, limit):
    if True:
        used = sorted(set(img.getdata()) - {0})
        cols = {i: words[i] for i in used}
        while True:
            for pi, pal in enumerate(pals):
                if len(set(pal) | set(cols.values())) <= limit: break
            else:
                if len(pals) < len(PORT_PALS): pals.append([]); pi = len(pals) - 1
                else: pi = None
            if pi is not None and len(set(pals[pi]) | set(cols.values())) <= limit: break
            if pi is None:
                # every palette is in use and none has room: take the one it shares the most with
                # and move this portrait's odd colours onto the nearest colour already there
                pi = max(range(len(pals)), key=lambda k: len(set(pals[k]) & set(cols.values())) - len(set(cols.values()) - set(pals[k])))
                pal = pals[pi]
                while len(set(pal) | set(cols.values())) > limit:
                    extra = [i for i in cols if cols[i] not in pal]
                    keep_ = set(pal) | set(cols.values())
                    i, tgt = min(((i, t) for i in extra for t in keep_ if t != cols[i]),
                                 key=lambda it: sum((p - q) ** 2 for p, q in zip(rgb(cols[it[0]]), rgb(it[1]))))
                    old = cols[i]
                    for k2 in cols:
                        if cols[k2] == old: cols[k2] = tgt
                break
            # merge the two closest colours of this portrait
            ks = list(cols)
            best = min(((a, b) for a in ks for b in ks if a < b and cols[a] != cols[b]),
                       key=lambda ab: sum((p - q) ** 2 for p, q in zip(rgb(cols[ab[0]]), rgb(cols[ab[1]]))))
            cols[best[1]] = cols[best[0]]
        for w in cols.values():
            if w not in pals[pi]: pals[pi].append(w)
        return pi, {i: 1 + pals[pi].index(w) for i, w in cols.items()}

# ------------------------------------------------------------------ cursors (OBJ, 32 x 32)
TAGS = {"1": [".#.", "##.", ".#.", ".#.", "###"], "2": ["##.", "..#", ".#.", "#..", "###"],
        "C": [".##", "#..", "#..", "#..", ".##"]}
def cursor(kind):
    img = Image.new("P", (32, 32), 0); px = img.load()
    a, b = (1, 30) if kind == "1" else (3, 28)                      # player 1 outside, player 2 inside
    for i in range(a, b + 1):
        for t in (0, 1):
            for (x, y) in ((i, a + t), (i, b - t), (a + t, i), (b - t, i)):
                px[x, y] = 2 if t == 0 else 3
    # corner tag with the player number: top-left for player 1, top-right otherwise
    tx = 0 if kind == "1" else 24
    for y in range(8):
        for x in range(8): px[tx + x, y] = 1 if x in (0, 7) or y in (0, 7) else 2
    for yy, row in enumerate(TAGS[kind]):
        for xx, c in enumerate(row):
            if c == "#": px[tx + 2 + xx, 1 + yy] = 4
    return img

# ------------------------------------------------------------------ info lines (variable width)
VWF_ROW, VWF_LINES = 15, 6              # rows 15..20: origin, style, weapon, three lines of biography
def vwf_strips(info):
    """per slot: 6 lines x 16 tiles of 2bpp text (BG3 tiles 64.. for player 1, 160.. for player 2)"""
    import vwf
    out = bytearray()
    for k, i, inf in info:
        lines = [inf["origin"], inf["style"], inf["weapon"]] + F.wrap_bio(inf["bio"])
        lines += [""] * (VWF_LINES - len(lines))
        for l in lines: out += vwf.tiles2(vwf.render(l))
    return bytes(out)

def tile4(img, ox, oy, flip=False):
    b = bytearray(32); px = img.load()
    for y in range(8):
        for x in range(8):
            v = px[ox + (7 - x if flip else x), oy + y] & 15
            for p in range(4):
                if v >> p & 1: b[(p // 2) * 16 + y * 2 + (p & 1)] |= 0x80 >> x
    return bytes(b)

def hflip_tile(t):
    def rev(v): return int("{:08b}".format(v)[::-1], 2)
    return bytes(rev(v) for v in t)

def main():
    # --- backdrop: left half tiles, right half = mirrored + palette 7
    tiles, index = [], {}
    def back_map(half):
        mp = [0] * (32 * 32)
        for ty in range(28):
            for tx in range(16):
                t = tile4(half, tx * 8, ty * 8)
                if t not in index: index[t] = len(tiles); tiles.append(t)
                n = index[t]
                mp[ty * 32 + tx] = n | (PAL_P1 << 10)
                mp[ty * 32 + 31 - tx] = n | (PAL_P2 << 10) | 0x4000
        return mp
    bg2map = back_map(backdrop())
    intmap = back_map(backdrop(inter=True))
    assert len(tiles) <= 512, "backdrop: %d tiles" % len(tiles)
    bg2tiles = tiles

    # --- portraits (BG1)
    info = F.select_info()
    built = [(i, F.ROSTER[i]) for _, i, _ in info if i is not None]
    ports = {i: portrait(ch) for i, ch in built}
    pals, where, remap = pack_palettes([(F.palettes(ch)[0], ports[i]) for i, ch in built])
    pal_of, remap_of = {}, {}
    for (i, ch), pi, rm in zip(built, where, remap): pal_of[i], remap_of[i] = PORT_PALS[pi], rm
    t1, idx1, bg1map = [bytes(32)], {bytes(32): 0}, [0] * (32 * 32)
    lock = locked()
    portmap = {}
    for s, (k, i, inf) in enumerate(info):
        if i is None: img, pal = lock, PAL_P1
        else:
            img = ports[i].copy(); px = img.load()
            for y in range(CELL):
                for x in range(CELL):
                    if px[x, y]: px[x, y] = remap_of[i][px[x, y]]
            pal = pal_of[i]
        cx, cy = GRID_X // 8 + (s % 6) * 3, GRID_Y // 8 + (s // 6) * 3
        for ty in range(3):
            for tx in range(3):
                t = tile4(img, tx * 8, ty * 8)
                if t not in idx1: idx1[t] = len(t1); t1.append(t)
                bg1map[(cy + ty) * 32 + cx + tx] = idx1[t] | (pal << 10)
                if i is not None: portmap.setdefault(i, []).append(idx1[t] | (pal << 10))
    # beaten: the same portrait shaded (every other pixel its darkest colour), for the pole
    for i in sorted(portmap):
        rm, pal = remap_of[i], pal_of[i]
        ink = rm.get(M.INK) or min(rm.values(), key=lambda v: sum(rgb(pals[PORT_PALS.index(pal)][v - 1])))
        img = ports[i].copy(); px = img.load()
        for y in range(CELL):
            for x in range(CELL):
                if px[x, y]: px[x, y] = ink if (x + y) & 1 or x == 0 or y == 0 else rm[px[x, y]]
        for ty in range(3):
            for tx in range(3):
                t = tile4(img, tx * 8, ty * 8)
                if t not in idx1: idx1[t] = len(t1); t1.append(t)
                portmap[i].append(idx1[t] | (pal << 10))
    assert len(t1) <= 256
    # per roster fighter: its portrait's 9 BG1 map words (the intermission's pole), and an
    # OBJ copy in its own palette (the player's marker): 9 tiles + 16 colours
    port_words, thumbs = [], b""
    for i, ch in enumerate(F.ROSTER):
        port_words += portmap.get(i, [0] * 18)
        if i in ports:
            # its own palette, plus an opaque well behind it (it stands on the bright panel)
            [pal], _, [rm] = pack_palettes([(F.palettes(ch)[0], ports[i])], limit=14)
            img = ports[i].copy(); px = img.load()
            for y in range(CELL):
                for x in range(CELL):
                    px[x, y] = rm[px[x, y]] if px[x, y] else len(pal) + 1
            words = [0] + pal + [c5(44, 44, 58)]; words += [0] * (16 - len(words))
            thumbs += b"".join(tile4(img, tx * 8, ty * 8) for ty in range(3) for tx in range(3))
            thumbs += b"".join(bytes([w & 255, w >> 8]) for w in words)
        else: thumbs += bytes(320)

    # --- CGRAM 0..127
    cg = [0] * 128
    for i, c in enumerate(TEXT): cg[i] = c5(*c)
    for pi, pal in enumerate(pals):
        for j, w in enumerate(pal): cg[PORT_PALS[pi] * 16 + 1 + j] = w
    for j, c in enumerate(back_pal(RAMP_RED)): cg[PAL_P1 * 16 + j] = c5(*c)
    for j, c in enumerate(back_pal(RAMP_BLUE)): cg[PAL_P2 * 16 + j] = c5(*c)
    cg[PAL_P1 * 16] = cg[PAL_P2 * 16] = 0

    # --- cursors: OBJ tiles 448.. (rows 12-15 of the second name table), 32x32 at 448, 452, 456
    obj = [bytes(32)] * 64
    for n, kind in enumerate(("1", "2", "C")):
        img = cursor(kind)
        for ty in range(4):
            for tx in range(4):
                obj[ty * 16 + n * 4 + tx] = tile4(img, tx * 8, ty * 8)
    OBJ_PAL = {4: [(0, 0, 0), (20, 6, 8), (200, 40, 30), (255, 120, 90), (255, 250, 236)],
               5: [(0, 0, 0), (6, 10, 24), (40, 110, 230), (130, 190, 255), (255, 250, 236)]}
    objpal = []
    for p in (4, 5):
        cols = OBJ_PAL[p] + [(0, 0, 0)] * (16 - len(OBJ_PAL[p]))
        objpal += [c5(*c) for c in cols]

    # cursor pulse: 16 levels of (P1 ring, P1 light, P2 ring, P2 light); 15 = locked in (steady, brightest)
    def mix(a, b, t): return tuple(int(x + (y - x) * t) for x, y in zip(a, b))
    pulse = []
    for l in range(16):
        t = l / 15
        pulse += [c5(*mix((120, 22, 18), (255, 70, 50), t)), c5(*mix((200, 70, 50), (255, 200, 170), t)),
                  c5(*mix((24, 60, 140), (70, 150, 255), t)), c5(*mix((80, 130, 210), (200, 235, 255), t))]
    def words(v): return b"".join(bytes([w & 255, w >> 8]) for w in v)
    blobs = [("sel_bg2_tiles", b"".join(bg2tiles)), ("sel_bg2_map", words(bg2map[:32 * 28])),
             ("int_bg2_map", words(intmap[:32 * 28])), ("sel_portmap", words(port_words)), ("sel_thumb", thumbs),
             ("sel_bg1_tiles", b"".join(t1)), ("sel_bg1_map", words(bg1map)),
             ("sel_pal", words(cg)), ("sel_obj", b"".join(obj)), ("sel_objpal", words(objpal)), ("sel_pulse", words(pulse)), ("sel_vwf", vwf_strips(info))]
    asm = ["; generated by tools/select_art.py", '.segment "BANK17"']
    for name, data in blobs:
        open(os.path.join(OUT, name + ".bin"), "wb").write(data)
        if name == "sel_vwf": asm.append('.segment "BANK18"')       # (18 KB of text strips: a bank of their own)
        asm += [".export %s" % name, '%s: .incbin "%s.bin"' % (name, name)]
    open(os.path.join(OUT, "select_art.s"), "w").write("\n".join(asm) + "\n")
    with open(os.path.join(OUT, "select.inc"), "w") as f:
        f.write("SEL_BG2_NT = %d\nSEL_BG1_NT = %d\nSEL_FEET_Y = %d\n" % (len(bg2tiles), len(t1), FEET_Y))
        f.write("SEL_GRID_X = %d\nSEL_GRID_Y = %d\nSEL_CELL = %d\n" % (GRID_X, GRID_Y, CELL))
        f.write("SEL_BG1_DY = %d\nSEL_VWF_LINES = %d\nSEL_VWF_ROW = %d\n" % (GRID_Y % 8, VWF_LINES, VWF_ROW))
        f.write("INT_COL = %d\nINT_ROW0 = %d\nINT_DX = %d\nINT_CELLS = %d\n" % (INT_COL, INT_ROW0, INT_DX, LADDER))
    print("select art: backdrop %d tiles, portraits %d tiles, %d portrait palettes" % (len(bg2tiles), len(t1), len(pals)))

    # --- preview of the static layers
    def show(mp, tl, cgw):
        im = Image.new("RGB", (256, 224)); P = im.load()
        for ty in range(28):
            for tx in range(32):
                e = mp[ty * 32 + tx]; t = tl[e & 1023]; pal = (e >> 10) & 7; fl = e & 0x4000
                for y in range(8):
                    for x in range(8):
                        xx = 7 - x if fl else x
                        v = sum(((t[(p // 2) * 16 + y * 2 + (p & 1)] >> (7 - xx)) & 1) << p for p in range(4))
                        if v: P[tx * 8 + x, ty * 8 + y] = rgb(cgw[pal * 16 + v])
        return im
    a = show(bg2map, bg2tiles, cg); b = show(bg1map, t1, cg)
    a.paste(b, (0, 0), b.convert("L").point(lambda v: 255 if v else 0))
    a.resize((768, 672), Image.NEAREST).save(os.path.join(PREV, "select_art.png"))
    show(intmap, bg2tiles, cg).save("/tmp/int_bg2.png")

if __name__ == "__main__":
    main()

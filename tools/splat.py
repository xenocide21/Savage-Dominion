#!/usr/bin/env python3
"""BEYOND THE FOURTH WALL (the Sovereign's Fatality): the screen-side blood.

The body hurled at the camera hits the glass: BG3 (on top of everything) carries a run of
full-screen overlays, rows SPL_ROW0.. of the BG3 map, drawn in palette 3 (the logo's blood:
1 red, 2 near-black, 3 bright):

  0  clear
  1  RUSH1   a dark mass rushing at the glass (small)
  2  RUSH2   ... bigger
  3  COVER   it fills the screen
  4  SPLAT1  burst: large droplets and streaks across the glass
  5  SPLAT2  + a spray of smaller droplets
  6  SPLAT3  the streaks run down further (it lingers)

All the maps share one tile set, deduplicated and then cut down to the room in BG3's tile
space (tiles SPL_T0..255: 73-79 free, 80.. the title logo's, reloaded with the title) by
merging the rarest tiles into their nearest neighbours.
"""
import math, random
from PIL import Image, ImageDraw

W, H = 256, 184            # 32 x 23 tiles: BG3 rows 5..27
SPL_ROW0 = 5
SPL_T0 = 73
SPL_NT = 256 - SPL_T0
PAL = 3

def _blob(d, cx, cy, r, rng, col=1, lumpy=0.35, n=28):
    pts = []
    k = [rng.uniform(0, 6.28) for _ in range(3)]
    for i in range(n):
        a = 6.2832 * i / n
        rr = r * (1 + lumpy * (0.5 * math.sin(3 * a + k[0]) + 0.3 * math.sin(5 * a + k[1]) + 0.2 * math.sin(8 * a + k[2])))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=col)

def _shade(img):
    """1 = blood; rim pixels (touching empty) go dark (2); a few highlights (3) inside"""
    px = img.load(); out = img.copy(); po = out.load()
    for y in range(H):
        for x in range(W):
            if px[x, y] == 0: continue
            edge = any(px[x + dx, y + dy] == 0 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                       if 0 <= x + dx < W and 0 <= y + dy < H)
            if edge: po[x, y] = 2
    return out

def _hilite(d, drops, rng):
    for (x, y, r) in drops:
        if r >= 5:
            d.ellipse((x - r * 0.55, y - r * 0.6, x - r * 0.15, y - r * 0.25), fill=3)

def _drip(d, x, y, length, w, rng):
    """a streak running down the glass from (x, y), thinning, a bead at the bottom"""
    yy = y; ww = w
    while yy < y + length and yy < H:
        d.rectangle((x - ww / 2, yy, x + ww / 2, yy + 3), fill=1)
        yy += 3; ww = max(1.2, ww * 0.94)
        x += rng.choice((0, 0, 0, 0.5, -0.5))
    d.ellipse((x - ww - 0.8, yy - 1, x + ww + 0.8, yy + 2 * ww + 1), fill=1)
    return x, yy

def images():
    rng = random.Random(1987)
    out = []
    out.append(Image.new("P", (W, H), 0))                           # 0 clear
    cx, cy = 136, 56                    # (the mass rushes in where the body was ...)
    for r in (30, 70):                                               # 1, 2 the mass rushing in
        im = Image.new("P", (W, H), 0); d = ImageDraw.Draw(im)
        _blob(d, cx, cy, r, rng, col=2, lumpy=0.18)
        _blob(d, cx + r * 0.05, cy + r * 0.05, r * 0.8, rng, col=1, lumpy=0.25)
        _blob(d, cx - r * 0.3, cy - r * 0.35, r * 0.18, rng, col=3, lumpy=0.2)
        out.append(im)
    im = Image.new("P", (W, H), 1); d = ImageDraw.Draw(im)           # 3 it fills the glass
    for _ in range(7):
        _blob(d, rng.uniform(0, W), rng.uniform(0, H), rng.uniform(10, 26), rng, col=2, lumpy=0.5)
    out.append(im)
    # 4 the burst: big droplets out from the centre, streaks thrown outward, drips below
    cx, cy = 138, 24                    # (... and bursts high on the glass, above his head)
    im = Image.new("P", (W, H), 0); d = ImageDraw.Draw(im)
    drops = []
    _blob(d, cx, cy, 24, rng, lumpy=0.5, n=40); drops.append((cx, cy, 24))
    for _ in range(6):
        a = rng.uniform(0, 6.283); _blob(d, cx + math.cos(a) * 26, cy + math.sin(a) * 20, rng.uniform(7, 12), rng, lumpy=0.4)
    for i in range(22):                                              # thrown streaks, breaking up into beads
        a = rng.uniform(0, 6.283); L = rng.uniform(30, 130); w0 = rng.uniform(2.5, 6.5)
        t = 0.0
        while t < L:
            f = t / L; r = w0 * (1 - 0.75 * f)
            x = cx + math.cos(a) * (26 + t); y = cy + math.sin(a) * (26 + t) * 0.8
            d.ellipse((x - r, y - r, x + r, y + r), fill=1)
            t += 2.0 if f < 0.55 else rng.uniform(5, 12)            # (solid, then a trail of beads)
        x = cx + math.cos(a) * (26 + L); y = cy + math.sin(a) * (26 + L) * 0.8
        r = rng.uniform(3, 7); _blob(d, x, y, r, rng, lumpy=0.3); drops.append((x, y, r))
    for _ in range(14):                                              # big droplets
        x = rng.uniform(12, W - 12); y = rng.uniform(8, H - 30); r = rng.uniform(4, 11)
        _blob(d, x, y, r, rng, lumpy=0.35); drops.append((x, y, r))
    base_drops = list(drops)
    big = im.copy()
    out.append(_shade_hi(big, drops, rng))
    # 5 + the fine spray
    d = ImageDraw.Draw(big)
    for _ in range(90):
        a = rng.uniform(0, 6.283); dist = rng.uniform(40, 190)
        x = cx + math.cos(a) * dist; y = cy + math.sin(a) * dist * 0.75
        if not (0 <= x < W and 0 <= y < H): continue
        r = rng.uniform(1, 3.2)
        d.ellipse((x - r, y - r, x + r, y + r), fill=1)
    spray = big.copy()
    # drips start under the biggest drops
    starts = sorted(base_drops, key=lambda t: -t[2])[:9]
    drips = [(x + rng.uniform(-t * 0.4, t * 0.4), y + t * 0.8, max(2.0, t * 0.35)) for (x, y, t) in starts]
    d = ImageDraw.Draw(spray)
    for (x, y, w) in drips: _drip(d, x, y, rng.uniform(10, 22), w, rng)
    out.append(_shade_hi(spray, drops, rng))
    # 6 the drips run further
    run = spray.copy(); d = ImageDraw.Draw(run)
    for (x, y, w) in drips: _drip(d, x, y, rng.uniform(36, 70), w, rng)
    out.append(_shade_hi(run, drops, rng))
    return out

def _shade_hi(im, drops, rng):
    s = _shade(im); d = ImageDraw.Draw(s); _hilite(d, drops, rng)
    return s

def _tiles(im):
    px = im.load(); cells = []
    for ty in range(H // 8):
        for tx in range(W // 8):
            cells.append(tuple(px[tx * 8 + x, ty * 8 + y] for y in range(8) for x in range(8)))
    return cells

def build():
    """-> (tile bytes (2bpp), [map bytes per overlay], tile count, preview image)"""
    ims = images()
    cells = [_tiles(im) for im in ims]
    EMPTY = (0,) * 64
    count = {}
    for cs in cells:
        for c in cs:
            if c != EMPTY: count[c] = count.get(c, 0) + 1
    uniq = list(count)
    print('splat: %d unique tiles' % len(uniq))
    # cut down to the room: merge the rarest tile into its nearest (Hamming) neighbour
    remap = {c: c for c in uniq}
    live = dict(count)
    def dist(a, b): return sum(1 for p, q in zip(a, b) if p != q)
    while len(live) > SPL_NT:
        rare = min(live, key=lambda c: (live[c], sum(1 for p in c if p)))
        best = min((c for c in live if c != rare), key=lambda c: dist(rare, c))
        # an almost empty rare tile: drop it to empty instead, if that's closer
        if dist(rare, EMPTY) <= dist(rare, best): best = EMPTY
        for k, v in remap.items():
            if v == rare: remap[k] = best
        if best != EMPTY: live[best] += live[rare]
        del live[rare]
    order = sorted(live, key=lambda c: -live[c])
    idx = {c: SPL_T0 + i for i, c in enumerate(order)}
    tb = bytearray()
    for c in order:
        for y in range(8):
            lo = hi = 0
            for x in range(8):
                v = c[y * 8 + x]
                lo |= (v & 1) << (7 - x); hi |= ((v >> 1) & 1) << (7 - x)
            tb += bytes([lo, hi])
    maps = []
    for cs in cells:
        mb = bytearray()
        for c in cs:
            r = remap.get(c, EMPTY) if c != EMPTY else EMPTY
            t = 0 if r == EMPTY else idx[r]
            e = 0 if t == 0 else (t | (PAL << 10) | 0x2000)
            mb += bytes([e & 0xFF, e >> 8])
        maps.append(bytes(mb))
    # preview: each overlay as it will show (merged tiles) over grey
    cols = [(90, 90, 100), (186, 14, 20), (18, 6, 10), (255, 86, 62)]
    prev = Image.new("RGB", (W * 4 + 12, H * 2 + 4), (0, 0, 0))
    inv = {v: k for k, v in idx.items()}
    for n, cs in enumerate(cells):
        im = Image.new("RGB", (W, H)); p = im.load()
        for i, c in enumerate(cs):
            r = remap.get(c, EMPTY) if c != EMPTY else EMPTY
            for y in range(8):
                for x in range(8):
                    p[(i % 32) * 8 + x, (i // 32) * 8 + y] = cols[r[y * 8 + x]]
        prev.paste(im, ((n % 4) * (W + 4), (n // 4) * (H + 4)))
    return bytes(tb), maps, len(order), prev

if __name__ == "__main__":
    tb, maps, n, prev = build()
    print(n, "tiles"); prev.save("/tmp/splat_prev.png")

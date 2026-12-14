"""Stage art: THE ROOFTOP, the top of a skyscraper in a neon city at night.
Drawn procedurally, original art (the signs are invented shapes, no real names).

draw(w, h, floor_top, feet_y) -> far image, far palette, near image, near palette,
floor palette, palette animations (as stage_cathedral).

Far (BG palette 2, CGRAM 32-47): a violet night sky with a haze glow over the city, a
skyline of towers with lit windows, two neon signs on the towers (a magenta chevron
and a cyan ring), an elevated highway crossing the middle distance with traffic
streaming along it, and a roof parapet along the near edge.
Near (palette 3): a steel lattice antenna mast with a red aircraft light, and a rooftop
air-conditioning unit with its fan.  Floor (palette 4): a tar roof with a painted
helipad stripe and rain-wet patches that reflect the neon.

Palette animations (3 channels):
  far 1-14   one channel: the highway's tail and head lights streaming (5-8 drawn in
             colour order along the road, rotating so they move), the neon signs (9-10
             magenta, 12 cyan) buzzing and one of them stuttering off and on, the
             windows (11) twinkling, and the aircraft lights on the towers (13) blinking:
             96 frames x 3 ticks
  near 8-11  the mast's red aircraft light pulsing, the AC fan turning (blade colours rotate)
  floor 8-11 the neon reflections in the wet patches shimmering
"""
import math, random
from PIL import Image, ImageDraw

FAR_PAL = [(0, 0, 0),
    (12, 8, 28), (30, 18, 54), (62, 30, 84),                          # 1-3 sky: deep, mid, haze over the city
    (20, 16, 40),                                                     # 4 the towers (silhouettes)
    (60, 10, 20), (200, 30, 40), (255, 210, 120), (255, 250, 220),    # 5-8 traffic: tail dim / tail / head / head bright
    (230, 40, 170), (255, 140, 230),                                  # 9-10 magenta neon / its hot core
    (220, 180, 90),                                                   # 11 lit windows
    (40, 220, 240),                                                   # 12 cyan neon
    (255, 40, 30),                                                    # 13 aircraft lights
    (36, 30, 52),                                                     # 14 the highway's concrete / the parapet
    (8, 6, 18)]                                                       # 15 deepest shadow

NEAR_PAL = [(0, 0, 0),
    (8, 6, 16), (36, 34, 52), (62, 60, 80), (100, 98, 120),           # 1 ink, 2-4 steel
    (120, 40, 110), (40, 120, 140),                                   # 5-6 neon light caught on steel: magenta / cyan
    (24, 22, 34),                                                     # 7 grille
    (46, 44, 60), (70, 68, 88), (100, 98, 120), (255, 50, 36),       # 8-10 fan blades (rotating), 11 the red light
    (50, 48, 66), (0, 0, 0), (0, 0, 0), (0, 0, 0)]                    # 12 fan housing

FLOOR_PAL = [(0, 0, 0),
    (8, 6, 14), (26, 22, 34), (36, 32, 46), (52, 48, 62), (70, 66, 82),       # 1 seam, 2-3 tar, 4-5 gravel
    (200, 190, 150), (110, 104, 86),                                          # 6-7 helipad paint / worn
    (40, 20, 60), (120, 30, 110), (40, 140, 170), (230, 90, 200),             # 8-11 wet reflections
    (90, 16, 22), (20, 18, 28), (14, 10, 24), (0, 0, 0)]                     # 12 old blood, 13 drain, 14 the drop

FRAMES, TICKS = 96, 3

def _k(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)

def _anims():
    far = []
    for f in range(FRAMES):
        cols = []
        for i in range(1, 15):
            c = FAR_PAL[i]
            if 5 <= i <= 8: c = FAR_PAL[5 + (i - 5 + f) % 4]                 # traffic streams along the road
            if i in (9, 10):                                                 # magenta buzzes; stutters out mid-cycle
                buzz = 0.9 + 0.1 * ((f * 7) % 3) / 2
                if f in (50, 51, 53, 54, 55, 58): buzz = 0.18
                c = _k(c, buzz)
            if i == 12: c = _k(c, 0.85 + 0.15 * math.sin(f * 2 * math.pi / 32))
            if i == 11: c = _k(c, 0.9 + 0.1 * math.sin(f * 0.9))
            if i == 13: c = c if (f // 16) % 2 == 0 and f % 16 < 6 else (60, 10, 8)
            cols.append(c)
        far.append(cols)
    near = []
    for f in range(16):
        lamp = 0.35 + 0.65 * max(0.0, math.sin(f * 2 * math.pi / 16))
        near.append([NEAR_PAL[8 + (i + f) % 3] if i < 3 else _k(NEAR_PAL[11], lamp) for i in range(4)])
    wet = []
    for f in range(FRAMES):
        wet.append([_k(FLOOR_PAL[8 + i], 0.8 + 0.2 * math.sin(f * 2 * math.pi / 24 + i * 1.6)) for i in range(4)])
    return [(32 + 1, TICKS, far), (48 + 8, 4, near), (64 + 8, TICKS, wet)]

HORIZON, FEET, EDGE = 124, 186, 320    # (gen_assets: HORIZON, FEET_Y; the roof's edges, hu from the centre)

def draw(w, h, floor_top, feet_y):
    rr = random.Random(59)
    # ================= far (256 px repeat): the city
    far = Image.new("P", (256, h), 0)
    d = ImageDraw.Draw(far)
    d.rectangle([0, 0, 255, floor_top + 7], fill=1)
    for y in range(40, 100):                                           # the haze: dithered bands toward the horizon
        for x in range(256):
            t = (y - 40) / 60.0
            far.putpixel((x, y), 3 if t > 0.7 or (t > 0.4 and (x + y) % 2) else 2 if t > 0.25 or (t > 0.1 and (x + y) % 2) else 1)
    for y in range(100, floor_top + 8):
        for x in range(256): far.putpixel((x, y), 3)
    for k in range(18):                                                # a few stars high up
        far.putpixel((rr.randrange(256), rr.randrange(4, 34)), 11 if k % 5 == 0 else 3)
    # the far skyline: towers in silhouette with window grids (period 128 to save tiles)
    sky = Image.new("P", (128, h), 0)
    sd = ImageDraw.Draw(sky)
    towers = [(0, 16, 74), (18, 30, 58), (32, 46, 82), (50, 58, 66), (60, 78, 50), (82, 94, 70), (96, 112, 60), (114, 128, 78)]
    for x0, x1, top in towers:
        sd.rectangle([x0, top, x1 - 1, floor_top + 7], fill=4)
        for y in range(top + 4, floor_top, 4):
            for x in range(x0 + 2, x1 - 2, 3):
                if (x * 13 + y * 7 + x0) % 5 < 2: sky.putpixel((x, y), 11)
        sd.line([(x0 + (x1 - x0) // 2, top - 6), (x0 + (x1 - x0) // 2, top - 1)], fill=4)
        sky.putpixel((x0 + (x1 - x0) // 2, top - 7), 13)
    for x in range(0, 256, 128):
        for y in range(h):
            for xx in range(128):
                c = sky.getpixel((xx, y))
                if c: far.putpixel((x + xx, y), c)
    # two taller towers in front carrying the neon signs
    def tower(x0, x1, top):
        d.rectangle([x0, top, x1, floor_top + 7], fill=15)
        d.line([(x0, top), (x1, top)], fill=4)
        for y in range(top + 6, floor_top, 6):
            for x in range(x0 + 3, x1 - 2, 4):
                if (x * 5 + y * 3) % 7 < 3: far.putpixel((x, y), 11); far.putpixel((x + 1, y), 11)
    tower(36, 80, 44); tower(170, 222, 52)
    # the magenta chevron sign (a hot core inside its tube)
    def chev(cx_, cy_):
        for k in range(3):
            pts = [(cx_ - 12, cy_ - 8 + k * 7), (cx_, cy_ + k * 7), (cx_ + 12, cy_ - 8 + k * 7)]
            d.line(pts, fill=9, width=3); d.line(pts, fill=10, width=1)
    chev(58, 64)
    d.rectangle([44, 52, 72, 54], fill=4)                              # its bracket
    # the cyan ring sign
    d.ellipse([182, 62, 210, 90], outline=12, width=3)
    d.ellipse([189, 69, 203, 83], outline=12, width=2)
    d.line([(196, 54), (196, 62)], fill=4)
    # the elevated highway: a deck on pillars, the traffic streaming along it
    hy = floor_top - 30
    d.rectangle([0, hy, 255, hy + 6], fill=14); d.line([(0, hy + 6), (255, hy + 6)], fill=15)
    for x in range(8, 256, 40):
        d.rectangle([x, hy + 7, x + 5, floor_top + 7], fill=14); d.line([(x, hy + 7), (x, floor_top + 7)], fill=15)
    for x in range(256):                                               # two lanes: 5..8 in order along the road
        far.putpixel((x, hy + 2), 5 + (x // 3) % 4 if (x // 12) % 3 else 14)
        far.putpixel((x, hy + 4), 5 + (3 - (x // 3) % 4) if (x // 9) % 4 else 14)
    far_full = Image.new("P", (w, h), 0)
    far_full.paste(far, (0, 0)); far_full.paste(far, (256, 0))

    # ================= near (512 px, no repeat): the roof itself.  It ends: the building's two edges
    # are drops.  The layer above the floor moves like the floor's far edge, so a world x maps to
    # 256 + x * SC * k / 128 at a floor line of scroll factor k (k0 at the far edge): the roof's
    # side edges come out as slanted lines, fixed in the world wherever the camera is.
    near = Image.new("P", (w, h), 0)
    d = ImageDraw.Draw(near)
    SC = 201 / 256.0
    def kf(y): return 128.0 * (y + 1 - HORIZON) / (FEET - HORIZON)
    def half(y): return EDGE * SC * kf(y) / 128.0
    h0 = int(half(floor_top))                                          # the roof at the far edge: 256 +- h0
    L0, R0 = 256 - h0, 256 + h0
    # the low parapet along the far edge, ending at the corners, the neon caught on its lip
    d.rectangle([L0, floor_top - 9, R0, floor_top - 1], fill=2, outline=1)
    d.line([(L0 + 1, floor_top - 8), (R0 - 1, floor_top - 8)], fill=4)
    for x in range(L0 + 1, R0, 2): near.putpixel((x, floor_top - 7), 5 if (x // 40) % 2 else 6)
    for x in range(L0 + 12, R0, 22): d.line([(x, floor_top - 6), (x, floor_top - 2)], fill=1)
    # two antenna masts and an AC unit, inside the parapet
    def mast(mx0):
        mx1 = mx0 + 10
        d.line([(mx0, 40), (mx0, floor_top - 10)], fill=3); d.line([(mx1, 40), (mx1, floor_top - 10)], fill=2)
        for y in range(40, floor_top - 12, 9):
            d.line([(mx0, y), (mx1, y + 9)], fill=2); d.line([(mx1, y), (mx0, y + 9)], fill=3)
            d.line([(mx0, y), (mx1, y)], fill=4)
        for y in range(48, floor_top - 12, 3): near.putpixel((mx0, y), 5 if (y // 30) % 2 else 6)
        d.line([(mx0 + 5, 16), (mx0 + 5, 40)], fill=4)
        d.rectangle([mx0 + 3, 12, mx0 + 7, 16], fill=1)
        d.rectangle([mx0 + 4, 13, mx0 + 6, 15], fill=11)              # the aircraft light (11 pulses)
    mast(L0 + 14); mast(R0 - 26)
    ax, ay = 236, floor_top - 34
    d.rectangle([ax, ay, ax + 40, floor_top - 10], fill=12, outline=1)
    d.line([(ax + 1, ay + 1), (ax + 39, ay + 1)], fill=4)
    for y in range(ay + 4, floor_top - 12, 3): d.line([(ax + 3, y), (ax + 15, y)], fill=7)
    fx, fy = ax + 28, ay + 12
    d.ellipse([fx - 9, fy - 9, fx + 9, fy + 9], fill=7, outline=1)
    for i in range(3):                                                 # blades: 8, 9, 10 (they rotate)
        a = i * 2 * math.pi / 3
        pts = [(fx, fy), (fx + 8 * math.cos(a), fy + 8 * math.sin(a)), (fx + 8 * math.cos(a + 0.7), fy + 8 * math.sin(a + 0.7))]
        d.polygon(pts, fill=8 + i)
    d.ellipse([fx - 2, fy - 2, fx + 2, fy + 2], fill=4)
    # floor: tar and gravel inside the edges; past them the drop, the street lights far below
    edges, y, step = [floor_top], floor_top, 4.0
    while y < h:
        y += int(step); step *= 1.5; edges.append(min(y, h))
    for i, (y0, y1) in enumerate(zip(edges, edges[1:])):
        for yy in range(y0, y1):
            for x in range(w): near.putpixel((x, yy), 2 if i < 2 else 3)
        d.line([(0, y0), (w - 1, y0)], fill=1)
        for yy in range(y0 + 1, y1):                                   # gravel: a 32 px pattern (saves tiles)
            for x in range(w):
                hsh = ((x % 32) * 73 + yy * 151) % 97
                if hsh < 6 + i * 2: near.putpixel((x, yy), 5 if hsh < 2 else 4)
    for yy in range(feet_y + 6, feet_y + 9):                           # the helipad's edge stripe, worn
        for x in range(w): near.putpixel((x, yy), 6 if (x // 6) % 4 else 7)
    def wet(cx_, cy_, rx_, ry_, a, b):
        for yy in range(cy_ - ry_, cy_ + ry_ + 1):
            for xx in range(cx_ - rx_, cx_ + rx_ + 1):
                q = ((xx - cx_) / rx_) ** 2 + ((yy - cy_) / ry_) ** 2
                if q <= 1 and floor_top < yy < h:
                    near.putpixel((xx % w, yy), 8 if q > 0.6 else (a if (xx // 2) % 3 else b))
    for cx_ in (60, 190, 316, 440):
        wet(cx_, feet_y - 6, 18, 3, 9, 11)
    for cx_ in (124, 256, 380):
        wet(cx_, feet_y + 18, 16, 4, 10, 8)
    for cx_ in (100, 300):
        for yy in range(feet_y + 28, feet_y + 35):                     # old stains
            for xx in range(cx_ - 14, cx_ + 14):
                q = ((xx - cx_) / 14) ** 2 + ((yy - feet_y - 31) / 3.5) ** 2
                if q <= 1 and (q < 0.6 or (xx + yy) % 2): near.putpixel((xx, yy), 12)
    for yy in range(floor_top, h):                                     # the edges and the drop beyond
        hh = half(yy)
        for x in range(w):
            dd = abs(x - 256)
            if dd > hh:
                hsh = ((x % 32) * 7 + yy * 13) % 37
                near.putpixel((x, yy), 14 if hsh else (10, 11, 6)[(x // 32 + yy) % 3])
            elif dd > hh - 2:
                near.putpixel((x, yy), 5)
    near_full = near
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
    out.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "preview", "stage_rooftop.png"))

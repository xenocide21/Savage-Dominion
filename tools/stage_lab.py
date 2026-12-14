"""Stage art: THE LABORATORY, a sealed sublevel research lab where something was being grown.
Drawn procedurally, original art.

draw(w, h, floor_top, feet_y) -> far image, far palette, near image, near palette,
floor palette, palette animations (as stage_cathedral).

Far (BG palette 2, CGRAM 32-47): the lab's back wall of steel panels, a row of glass specimen
tanks full of glowing green fluid (one holds a dark clawed shape, one is smashed open and
empty), banks of monitors and status lights between them, pipes along the ceiling.
Near (palette 3): a steel support column striped with hazard paint, cables looping down,
a red warning beacon.  Floor (palette 4): diamond-plate steel with a hazard-striped edge,
a drain grate and a spill of glowing green coolant.

Palette animations (3 channels):
  far 1-14   one channel: bubbles rising in the tanks (5-8, drawn in colour order up each
             column, rotating so they rise), the fluid pulsing (9-10), the monitors and status
             lights blinking (12-14) and, once a cycle, the power browning out (everything dims
             and flickers back: 96 frames x 3 ticks, about 5 s)
  near 8-11  the warning beacon turning (a red light sweeping round)
  floor 8-11 the coolant spill glowing and fading
"""
import math, random
from PIL import Image, ImageDraw

FAR_PAL = [(0, 0, 0),
    (10, 12, 16), (24, 28, 34), (40, 46, 54), (66, 74, 84),           # 1 shadow, 2-4 steel dark / mid / light
    (18, 70, 44), (40, 120, 72), (96, 196, 122), (190, 250, 200),     # 5-8 bubbles: off, dim, mid, bright
    (14, 54, 34), (24, 92, 56),                                       # 9-10 the fluid: deep / lit
    (8, 30, 20),                                                      # 11 the shape in the tank
    (30, 150, 190), (220, 60, 40), (240, 190, 60),                    # 12-14 screen cyan, light red, light amber
    (90, 100, 110)]                                                   # 15 glass rim, pipe highlight

NEAR_PAL = [(0, 0, 0),
    (8, 10, 12), (36, 40, 46), (60, 66, 74), (96, 104, 112),          # 1 ink, 2-4 steel
    (200, 160, 20), (24, 22, 18),                                     # 5-6 hazard yellow / black
    (30, 30, 34),                                                     # 7 cable
    (90, 10, 10), (170, 20, 18), (240, 60, 40), (255, 190, 170),      # 8-11 beacon (turning)
    (16, 60, 36), (0, 0, 0), (0, 0, 0), (0, 0, 0)]                    # 12 green spill-light on steel

FLOOR_PAL = [(0, 0, 0),
    (8, 10, 12), (34, 38, 44), (50, 56, 64), (74, 80, 90), (104, 112, 122),   # 1 seam, 2-3 plate, 4-5 diamond studs
    (200, 160, 20), (24, 22, 18),                                             # 6-7 hazard stripe
    (16, 70, 40), (30, 120, 66), (70, 190, 110), (150, 240, 170),             # 8-11 coolant spill
    (90, 16, 22), (20, 22, 26), (0, 0, 0), (0, 0, 0)]                         # 12 old blood, 13 grate hole

FRAMES, TICKS = 96, 3

def _brown(f):
    """the power: 1.0 normal, dips and flickers once a cycle"""
    return {60: 0.45, 61: 0.7, 62: 0.35, 63: 0.3, 64: 0.8, 65: 0.4, 66: 0.85, 67: 0.95}.get(f, 1.0)

def _dim(c, k):
    return tuple(min(255, int(v * k)) for v in c)

def _anims():
    far = []
    for f in range(FRAMES):
        k = _brown(f)
        cols = []
        for i in range(1, 15):
            c = FAR_PAL[i]
            if 5 <= i <= 8: c = FAR_PAL[5 + (i - 5 + f) % 4]               # bubbles rise (colour order up a column)
            if i in (9, 10):                                                # the fluid breathes
                p = 0.86 + 0.14 * math.sin(f * 2 * math.pi / 48)
                c = _dim(c, p)
            if i == 12: c = _dim(c, 0.75 + 0.25 * ((f // 3) % 2))           # screens flicker
            if i == 13: c = c if (f // 12) % 2 else (60, 14, 10)           # a red light blinks
            if i == 14: c = c if (f // 5) % 3 else (70, 54, 16)            # an amber one, faster
            g = 1.0 if 5 <= i <= 11 else k                                  # the tanks keep their own glow
            cols.append(_dim(c, g if g == 1.0 else k))
        far.append(cols)
    beacon = []
    for s in range(8):                                                      # a light sweeping round: bright, mid, dim, off
        order = [(0.0, 0.2, 0.55, 1.0), (0.2, 0.55, 1.0, 0.55), (0.55, 1.0, 0.55, 0.2), (1.0, 0.55, 0.2, 0.0),
                 (0.55, 0.2, 0.0, 0.0), (0.2, 0.0, 0.0, 0.2), (0.0, 0.0, 0.2, 0.55), (0.0, 0.2, 0.55, 1.0)][s]
        beacon.append([tuple(int(dk + (b - dk) * kk) for b, dk in zip((255, 90, 70), (40, 6, 6))) for kk in order])
    spill = [[_dim(FLOOR_PAL[8 + i], 0.7 + 0.3 * (0.5 + 0.5 * math.sin(f * 2 * math.pi / 48 + i * 0.6))) for i in range(4)]
             for f in range(FRAMES)]
    return [(32 + 1, TICKS, far), (48 + 8, 4, beacon), (64 + 8, TICKS, spill)]

def draw(w, h, floor_top, feet_y):
    rr = random.Random(31)
    # ================= far (256 px repeat): the back wall
    far = Image.new("P", (256, h), 0)
    d = ImageDraw.Draw(far)
    d.rectangle([0, 0, 255, floor_top + 7], fill=2)
    # ceiling: a dark void with pipes and a gantry
    d.rectangle([0, 0, 255, 22], fill=1)
    for y, c in ((8, 3), (14, 2), (18, 3)):
        d.line([(0, y), (255, y)], fill=c); d.line([(0, y + 1), (255, y + 1)], fill=15 if c == 3 else 1)
    for x in range(0, 256, 32):                                         # pipe brackets
        d.rectangle([x + 3, 6, x + 5, 21], fill=4)
    d.rectangle([0, 23, 255, 26], fill=3); d.line([(0, 23), (255, 23)], fill=4); d.line([(0, 26), (255, 26)], fill=1)
    for x in range(0, 256, 8):                                          # gantry grille
        d.line([(x, 23), (x + 3, 26)], fill=1)
    # wall panels: steel sheets with seams and rivets
    for y in range(27, floor_top + 8):
        for x in range(256):
            if (x % 32 == 0) or (y - 27) % 36 == 0: far.putpixel((x, y), 1)
            elif x % 32 == 1: far.putpixel((x, y), 3)
    for py_ in range(27, floor_top, 36):
        for px_ in range(0, 256, 32):
            for rx_, ry_ in ((3, 3), (28, 3), (3, 32), (28, 32)):
                if py_ + ry_ < floor_top: far.putpixel((px_ + rx_, py_ + ry_), 4)
    # specimen tanks: glass cylinders of glowing fluid on steel plinths
    def tank(cx_, top, bot, r, kind):
        # cap and base
        d.rectangle([cx_ - r - 3, top - 7, cx_ + r + 3, top - 1], fill=3, outline=1)
        d.line([(cx_ - r - 2, top - 6), (cx_ + r + 2, top - 6)], fill=4)
        d.rectangle([cx_ - r - 4, bot + 1, cx_ + r + 4, bot + 12], fill=3, outline=1)
        d.line([(cx_ - r - 3, bot + 2), (cx_ + r + 3, bot + 2)], fill=4)
        for k in range(-r, r + 1, 4): far.putpixel((cx_ + k, bot + 8), 14 if k == 0 else 1)
        for y in range(top, bot + 1):
            for x in range(cx_ - r, cx_ + r + 1):
                e = abs(x - cx_) / r
                if kind == "broken" and y < top + 20 + int(6 * math.sin(x * 1.3)) and abs(x - cx_) < r - 1:
                    c = 2 if y > top + 3 else 1                             # glass gone, fluid drained: the wall shows
                elif kind == "broken":
                    c = 9 if y > bot - 6 else 2
                else:
                    c = 10 if e < 0.55 else 9
                far.putpixel((x, y), c)
            far.putpixel((cx_ - r, y), 15); far.putpixel((cx_ + r, y), 1)
            if kind != "broken" or y > top + 26: far.putpixel((cx_ - r + 3, y), 15 if (y // 3) % 3 else 10)   # glare
        if kind == "broken":                                                 # jagged teeth of glass round the hole
            for x in range(cx_ - r, cx_ + r + 1, 3):
                yy = top + 20 + int(6 * math.sin(x * 1.3))
                d.polygon([(x, yy), (x + 1, yy - 4 - (x % 5)), (x + 2, yy)], fill=15)
            return
        if kind == "shape":                                                  # a dark clawed shape, curled up
            s = 11
            d.ellipse([cx_ - 7, top + 18, cx_ + 7, top + 34], fill=s)        # head and shoulders
            d.polygon([(cx_ - 4, top + 18), (cx_ - 1, top + 6), (cx_ + 1, top + 18)], fill=s)   # crest
            d.polygon([(cx_ + 2, top + 18), (cx_ + 6, top + 9), (cx_ + 6, top + 20)], fill=s)
            d.ellipse([cx_ - 9, top + 30, cx_ + 8, top + 62], fill=s)        # body, knees drawn up
            d.line([(cx_ - 8, top + 40), (cx_ - 12, top + 54)], fill=s)      # arms and claws
            d.line([(cx_ + 7, top + 40), (cx_ + 11, top + 54)], fill=s)
            for k in (-1, 1):
                far.putpixel((cx_ - 12 + k, top + 55), s); far.putpixel((cx_ + 11 + k, top + 55), s)
            d.line([(cx_ + 2, top + 62), (cx_ + 8, bot - 2)], fill=s)        # tail
            far.putpixel((cx_ - 2, top + 25), 13)                            # one eye, open
        # bubble columns: colour order up each column (5..8), so they rise
        for bx in (cx_ - r + 4, cx_ - 2, cx_ + r - 4, cx_ + 4):
            for y in range(top + 2, bot - 1):
                if (y + bx * 3) % 5 == 0 and far.getpixel((bx, y)) in (9, 10):
                    far.putpixel((bx, y), 5 + (y % 4))
        # tubes from the cap up into the pipes
        d.line([(cx_ - 3, 22), (cx_ - 3, top - 8)], fill=3); d.line([(cx_ + 3, 22), (cx_ + 3, top - 8)], fill=1)
    tank(40, 44, floor_top - 14, 13, "shape")
    tank(128, 44, floor_top - 14, 13, "broken")
    tank(216, 44, floor_top - 14, 13, "plain")
    # broken glass and spilled fluid at the smashed tank's foot
    for k in range(18):
        x = 128 + rr.randrange(-26, 27); y = floor_top + rr.randrange(-6, 4)
        far.putpixel((x, y), 15)
    d.ellipse([104, floor_top - 2, 152, floor_top + 6], fill=9)
    # monitor banks between the tanks
    def bank(x0):
        d.rectangle([x0, 60, x0 + 34, floor_top + 7], fill=3, outline=1)
        d.line([(x0 + 1, 61), (x0 + 33, 61)], fill=4)
        for k, (mx, my) in enumerate(((x0 + 3, 66), (x0 + 18, 66), (x0 + 3, 84))):
            ww = 13 if k < 2 else 28
            d.rectangle([mx, my, mx + ww, my + 13], fill=1)
            for y in range(my + 2, my + 12):                              # scan lines, a trace
                for x in range(mx + 1, mx + ww):
                    if y % 2 == 0: far.putpixel((x, y), 2)
            for x in range(mx + 1, mx + ww):                               # a waveform
                yy = my + 7 + int(3 * math.sin((x - mx) * (0.6 + 0.3 * k) + k))
                far.putpixel((x, yy), 12)
        for k in range(6):                                                 # status lights
            far.putpixel((x0 + 4 + k * 5, 104), (13, 14, 12)[k % 3]); far.putpixel((x0 + 5 + k * 5, 104), 1)
        for y in range(110, floor_top, 4):                                 # vents
            d.line([(x0 + 4, y), (x0 + 30, y)], fill=1)
    bank(67); bank(155)
    # warning stencil band along the wall
    for x in range(256):
        for y in (floor_top - 18, floor_top - 17):
            if far.getpixel((x, y)) == 2: far.putpixel((x, y), 14 if (x // 4) % 2 else 1)
    # the wall's foot in shadow
    for y in range(floor_top - 4, floor_top + 8):
        for x in range(256):
            if far.getpixel((x, y)) in (2, 3, 4) and (x + y) % 2: far.putpixel((x, y), 1)
    far_full = Image.new("P", (w, h), 0)
    far_full.paste(far, (0, 0)); far_full.paste(far, (256, 0))

    # ================= near (128 px repeat): a hazard-striped column, cables, a beacon
    near = Image.new("P", (128, h), 0)
    d = ImageDraw.Draw(near)
    c0, c1 = 8, 26
    d.rectangle([c0, 0, c1, floor_top - 1], fill=3)
    d.line([(c0, 0), (c0, floor_top - 1)], fill=1); d.line([(c1, 0), (c1, floor_top - 1)], fill=1)
    d.line([(c0 + 2, 0), (c0 + 2, floor_top - 1)], fill=4); d.line([(c1 - 3, 0), (c1 - 3, floor_top - 1)], fill=2)
    for y in range(0, floor_top, 30):                                    # bolted collars
        d.rectangle([c0 - 2, y + 20, c1 + 2, y + 24], fill=2, outline=1)
        d.line([(c0 - 1, y + 21), (c1 + 1, y + 21)], fill=4)
    for y in range(floor_top - 34, floor_top):                           # hazard stripes on its foot
        for x in range(c0 + 1, c1):
            near.putpixel((x, y), 5 if ((x + y) // 4) % 2 else 6)
    for y in range(40, floor_top - 34):                                  # green light from the spill
        if y % 2: near.putpixel((c1 - 1, y), 12)
    # the beacon on a bracket
    bx, by = c1 + 8, 52
    d.rectangle([c1, by + 6, bx + 2, by + 8], fill=2, outline=1)
    d.rectangle([bx - 4, by + 4, bx + 4, by + 9], fill=2, outline=1)
    for i, (x0, x1) in enumerate(((bx - 4, bx - 2), (bx - 2, bx), (bx, bx + 2), (bx + 2, bx + 4))):
        d.rectangle([x0, by - 4, x1, by + 3], fill=8 + i)
    d.arc([bx - 4, by - 7, bx + 4, by + 1], 180, 360, fill=1)
    # cables looping down between the columns
    for (x0, x1, sag, c) in ((c1, 128 + c0, 40, 7), (c1, 128 + c0, 26, 1), (60, 100, 22, 7)):
        for x in range(x0, x1):
            t = (x - x0) / (x1 - x0)
            y = int(4 + sag * 4 * t * (1 - t)) + (0 if x0 == c1 else 12)
            near.putpixel((x % 128, y), c); near.putpixel((x % 128, y + 1), 1)
    # floor: diamond plate, a hazard edge where it meets the wall, a drain grate, the spill
    edges, y, step = [floor_top], floor_top, 4.0
    while y < h:
        y += int(step); step *= 1.5; edges.append(min(y, h))
    for i, (y0, y1) in enumerate(zip(edges, edges[1:])):
        for yy in range(y0, y1):
            for x in range(128):
                c = 2 if i < 2 else 3
                if (x + (yy - y0) * 2) % 8 == 0 and (yy - y0) % 3 == 1: c = 4 if i < 2 else 5      # studs
                near.putpixel((x, yy), c)
        d.line([(0, y0), (127, y0)], fill=1)
        for x in range(0, 128, 32): d.line([(x, y0), (x, y1 - 1)], fill=1)
    for yy in range(floor_top, floor_top + 3):                           # hazard edge
        for x in range(128):
            near.putpixel((x, yy), 6 if ((x + yy) // 3) % 2 else 7)
    for yy in range(feet_y + 10, feet_y + 22):                           # drain grate
        for x in range(90, 118):
            near.putpixel((x, yy), 13 if (x % 3 and (yy - feet_y) % 3) else 3)
    def blob(cx_, cy_, rx_, ry_, base):
        for yy in range(cy_ - ry_, cy_ + ry_ + 1):
            for xx in range(cx_ - rx_, cx_ + rx_ + 1):
                q = ((xx - cx_) / rx_) ** 2 + ((yy - cy_) / ry_) ** 2 + 0.25 * math.sin(xx * 0.7) * ((yy - cy_) / ry_) ** 2
                if q <= 1 and floor_top + 3 < yy < h:
                    near.putpixel((xx % 128, yy), base(q, xx, yy))
    blob(36, feet_y + 8, 22, 4, lambda q, x, y: 8 + min(3, int((1 - q) * 3.4 + ((x + y) % 2) * 0.5)))
    blob(70, floor_top + 6, 8, 1, lambda q, x, y: 8 + min(3, int((1 - q) * 2.5)))
    blob(64, feet_y + 30, 14, 3, lambda q, x, y: 12 if q < 0.7 or (x + y) % 2 else 2)   # an old stain
    for _ in range(20):                                                   # scuffs, glass chips
        gx, gy = rr.randrange(128), rr.randrange(feet_y - 6, h)
        if near.getpixel((gx, gy)) in (2, 3): near.putpixel((gx, gy), 4)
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
    out.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "preview", "stage_lab.png"))

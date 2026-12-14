"""Stage art: THE CATHEDRAL, the roofless nave of a ruined gothic cathedral in a night storm.
Drawn procedurally, original art.

draw(w, h, floor_top, feet_y) -> far image, far palette, near image, near palette,
floor palette, palette animations (as stage_caldera).

Far (BG palette 2, CGRAM 32-47): a storm sky through the broken roof, the nave's far wall
with lancet windows and a rose window of stained glass, rain falling through it all.
Near (palette 3): a clustered pillar with an iron candle stand.  Floor (palette 4): a
checkered marble floor, cracked, with rain puddles.

Palette animations (3 channels):
  far 1-14   one channel: the rain (5-8, drawn in colour order down each streak, rotating so it
             falls) and the lightning (every colour flares white for a moment, twice, then
             fades: one cycle of 96 frames x 3 ticks, about 5 s)
  near 8-11  the candle flames flicker
  floor 8-11 the puddles: a dull sheen that catches the lightning (same cycle as the sky)
"""
import math, random
from PIL import Image, ImageDraw

FAR_PAL = [(0, 0, 0),
    (10, 8, 22), (20, 16, 36), (34, 30, 52), (56, 52, 78),            # 1-2 sky, 3-4 cloud dark / lit
    (18, 16, 34), (40, 44, 70), (76, 84, 114), (124, 134, 164),       # 5-8 rain: off, dim, mid, bright
    (26, 22, 34), (44, 40, 52), (66, 62, 74),                         # 9-11 stone dark / mid / light
    (156, 28, 40), (34, 58, 168), (214, 164, 54),                     # 12-14 glass: red, blue, gold
    (12, 9, 16)]                                                      # 15 lead came / deep shadow

NEAR_PAL = [(0, 0, 0),
    (10, 8, 14), (38, 34, 46), (60, 56, 68), (88, 84, 96),            # 1 ink, 2-4 stone
    (44, 38, 44), (84, 76, 80),                                       # 5-6 iron dark / light
    (228, 216, 186),                                                  # 7 wax
    (170, 64, 16), (240, 136, 30), (255, 206, 92), (255, 246, 196),   # 8-11 flame
    (122, 86, 58), (30, 40, 34), (0, 0, 0), (0, 0, 0)]                # 12 candlelight on stone, 13 moss

FLOOR_PAL = [(0, 0, 0),
    (10, 8, 14), (30, 28, 40), (42, 40, 54), (96, 90, 96), (118, 112, 116),   # 1 seam, 2-3 slate, 4-5 marble
    (62, 58, 70), (20, 18, 26),                                               # 6 grit, 7 crack
    (22, 26, 44), (40, 46, 72), (64, 72, 104), (96, 106, 140),                # 8-11 puddle
    (90, 16, 22), (130, 124, 126), (0, 0, 0), (0, 0, 0)]                      # 12 old blood, 13 rubble

FRAMES, TICKS = 96, 3

def _flash(f):
    """lightning brightness 0..1 at frame f: a double strike, then a fade"""
    return {40: 1.0, 41: 0.55, 42: 0.15, 44: 0.9, 45: 0.7, 46: 0.5, 47: 0.36, 48: 0.24, 49: 0.14,
            50: 0.07, 51: 0.03}.get(f, 0.0)

def _lit(c, k, white=(236, 240, 255)):
    return tuple(min(255, int(a + (b - a) * k)) for a, b in zip(c, white))

def _anims():
    far = []
    for f in range(FRAMES):
        k = _flash(f)
        cols = []
        for i in range(1, 15):
            c = FAR_PAL[i]
            if 5 <= i <= 8: c = FAR_PAL[5 + (i - 5 - f) % 4]           # rain falls (colour order down a streak)
            g = 0.65 if 12 <= i <= 14 else 0.7 if i <= 8 else 0.32   # the sky and glass take it hardest
            cols.append(_lit(c, k * g))
        far.append(cols)
    flick = [(0, 1.0), (1, 0.92), (0, 1.04), (2, 0.86), (1, 0.98), (3, 0.9), (0, 1.0), (2, 0.95)]
    fire = [[tuple(min(255, int(c * kk)) for c in NEAR_PAL[8 + (i + s) % 4]) for i in range(4)] for s, kk in flick]
    pud = [[_lit(FLOOR_PAL[8 + i], _flash(f) * 0.8) for i in range(4)] for f in range(FRAMES)]
    return [(32 + 1, TICKS, far), (48 + 8, 5, fire), (64 + 8, TICKS, pud)]

def draw(w, h, floor_top, feet_y):
    rr = random.Random(23)
    # ================= far (256 px repeat)
    far = Image.new("P", (256, h), 0)
    d = ImageDraw.Draw(far)
    d.rectangle([0, 0, 255, 47], fill=1)
    d.rectangle([0, 48, 255, floor_top + 7], fill=2)
    for x in range(0, 256, 2):                                         # dithered seam
        far.putpixel((x + 1, 47), 2); far.putpixel((x, 49), 1)
    # storm clouds: two rolling banks (period 128 to save tiles)
    for x0 in (0, 128):
        for k in range(9):
            cx_, cy_ = x0 + k * 16 + rr.randrange(-3, 4), 14 + int(6 * math.sin(k * 1.7)) + rr.randrange(0, 4)
            r = 12 + rr.randrange(0, 8)
            d.ellipse([cx_ - r, cy_ - r // 2, cx_ + r, cy_ + r // 2], fill=3)
            d.ellipse([cx_ - r + 4, cy_ - r // 2, cx_ + r - 6, cy_ - r // 2 + 3], fill=4)
        for k in range(6):
            cx_, cy_ = x0 + 10 + k * 22, 36 + (k % 2) * 3
            d.ellipse([cx_ - 14, cy_ - 4, cx_ + 14, cy_ + 4], fill=3)
    rr = random.Random(23)
    cloud = far.crop((0, 0, 128, 48)); far.paste(cloud, (128, 0))
    # rain over the sky: streaks 2 px wide-apart, colour order down each streak (5..8 repeating)
    def rain(img, x0, x1, y0, y1, ok):
        for y in range(y0, y1):
            for x in range(x0, x1):
                if (x + (y // 4)) % 8 == 0 and ok(img.getpixel((x, y))):
                    img.putpixel((x, y), 5 + (3 - (y % 4)))
    rain(far, 0, 256, 0, floor_top + 8, lambda c: c in (1, 2))
    # the far wall: stone courses, ruined along its top
    top = [0] * 256
    for x in range(256):
        top[x] = 54 + int(10 * abs(math.sin(x / 41.0)) + 6 * abs(math.sin(x / 13.0 + 1)) + (3 if x % 37 < 4 else 0))
    for x in range(256):
        for y in range(top[x], floor_top + 8):
            far.putpixel((x, y), 10)
        far.putpixel((x, top[x]), 11)
        far.putpixel((x, top[x] + 1), 9 if (x // 3) % 2 else 11)
    for y in range(64, floor_top + 8, 8):                              # courses and joints
        for x in range(256):
            if far.getpixel((x, y)) == 10: far.putpixel((x, y), 9)
        off = 8 if (y // 8) % 2 else 0
        for x in range(off, 256, 16):
            for yy in range(y + 1, min(y + 8, floor_top + 8)):
                if far.getpixel((x, yy)) == 10: far.putpixel((x, yy), 9)
    # lancet windows (pointed arches) every 64 px, the rose window in the middle of the repeat
    def lancet(cx_, y0, y1, hw):
        for y in range(y0, y1):
            if y < y0 + hw * 2:                                         # the pointed head
                t = (y - y0) / (hw * 2)
                half = int(hw * math.sqrt(max(0, 1 - (1 - t) ** 2)))
            else:
                half = hw
            for x in range(cx_ - half, cx_ + half + 1):
                c = far.getpixel((x, y))
                if c in (9, 10, 11): far.putpixel((x, y), 2)
            if half:
                far.putpixel((cx_ - half - 1, y), 11); far.putpixel((cx_ + half + 1, y), 9)
        # a stone mullion, and broken glass still in the bottom panes
        for y in range(y0 + hw, y1): far.putpixel((cx_, y), 15)
        for y in range(y1 - 14, y1):
            for x in range(cx_ - hw, cx_ + hw + 1):
                if far.getpixel((x, y)) == 2 and (x * 7 + y * 3) % 5:
                    far.putpixel((x, y), (12, 13, 14)[((x - cx_ + hw) // 3 + (y // 5)) % 3])
            far.putpixel((cx_ - hw + (y % 3), y1 - 15 + (y % 4)), 15)
        for x in range(cx_ - hw, cx_ + hw + 1): far.putpixel((x, y1), 11)
    for cx_ in (32, 224):
        lancet(cx_, 78, 140, 7)
    lancet(88, 84, 140, 6); lancet(168, 84, 140, 6)
    # the rose window: a wheel of stained glass, leaded, half its glass gone
    rx, ry, R = 128, 96, 22
    for y in range(ry - R - 2, ry + R + 3):
        for x in range(rx - R - 2, rx + R + 3):
            dd = math.hypot(x - rx, y - ry)
            if dd <= R + 2 and dd > R: far.putpixel((x, y), 11 if y < ry else 9)
            elif dd <= R:
                a = math.atan2(y - ry, x - rx)
                spoke = int((a + math.pi) / (2 * math.pi) * 12) % 12
                ring = 0 if dd < 6 else 1 if dd < 14 else 2
                if abs(((a + math.pi) / (2 * math.pi) * 12) % 1 - 0.5) > 0.42 or dd in (6, 14) or abs(dd - 6) < 0.6 or abs(dd - 14) < 0.6:
                    c = 15
                elif ring == 0: c = 14
                elif ring == 1: c = (12, 13)[spoke % 2]
                else: c = (13, 12, 14)[spoke % 3]
                if ring == 2 and spoke in (2, 3, 7): c = 2            # broken panes: the sky shows
                far.putpixel((x, y), c)
    rain(far, rx - R, rx + R + 1, ry - R, ry + R + 1, lambda c: c == 2)
    for cx_ in (32, 88, 168, 224):
        rain(far, cx_ - 8, cx_ + 9, 76, 141, lambda c: c == 2)
    # buttress shafts between the windows, lit on one side
    for bx in (60, 196):
        d.rectangle([bx - 3, 70, bx + 3, floor_top + 7], fill=10)
        d.line([(bx - 3, 70), (bx - 3, floor_top + 7)], fill=11)
        d.line([(bx + 3, 70), (bx + 3, floor_top + 7)], fill=9)
        d.polygon([(bx - 5, 70), (bx, 62), (bx + 5, 70)], fill=11)
    # the wall's foot in shadow
    for y in range(floor_top - 4, floor_top + 8):
        for x in range(256):
            if far.getpixel((x, y)) in (9, 10, 11): far.putpixel((x, y), 9 if (x + y) % 2 else 15)
    far_full = Image.new("P", (w, h), 0)
    far_full.paste(far, (0, 0)); far_full.paste(far, (256, 0))

    # ================= near (128 px repeat): a clustered pillar and a candle stand
    near = Image.new("P", (128, h), 0)
    d = ImageDraw.Draw(near)
    p0, p1 = 6, 30
    ptop = [24 + int(7 * abs(math.sin(x * 0.9))) + (6 if x in (p0 + 5, p0 + 6, p0 + 7) else 0) for x in range(p0, p1 + 1)]
    for x in range(p0, p1 + 1):                                        # broken off: the roof is gone
        d.line([(x, ptop[x - p0]), (x, floor_top - 1)], fill=3)
    for sx in (p0 + 2, p0 + 9, p0 + 16):                              # shafts: shadow, body, highlight
        d.line([(sx, ptop[sx - p0] + 1), (sx, floor_top - 6)], fill=2)
        d.line([(sx + 4, ptop[sx + 4 - p0] + 1), (sx + 4, floor_top - 6)], fill=4)
    d.line([(p0, ptop[0]), (p0, floor_top - 1)], fill=1); d.line([(p1, ptop[-1]), (p1, floor_top - 1)], fill=1)
    for x in range(p0, p1 + 1):
        near.putpixel((x, ptop[x - p0]), 4 if x % 3 else 1)
    d.rectangle([p0 - 3, floor_top - 10, p1 + 3, floor_top - 1], fill=3, outline=1)   # the base
    d.line([(p0 - 2, floor_top - 9), (p1 + 2, floor_top - 9)], fill=4)
    for y in range(18, floor_top - 12, 22):                           # moss in the joints
        for k in range(4): near.putpixel((p0 + 1 + rr.randrange(p1 - p0 - 2), y + k % 2), 13)
    for y in range(40, floor_top - 12):                               # candlelight on the near face
        if y % 2: near.putpixel((p1 - 1, y), 12)
    # the candle stand: a tall iron stem, a tray, three candles
    sx, sy = 74, floor_top - 2
    d.line([(sx, sy - 70), (sx, sy)], fill=5)
    d.line([(sx + 1, sy - 70), (sx + 1, sy)], fill=6)
    d.polygon([(sx - 8, sy), (sx, sy - 8), (sx + 9, sy)], fill=5, outline=1)
    d.line([(sx - 14, sy - 70), (sx + 15, sy - 70)], fill=6)
    d.line([(sx - 14, sy - 69), (sx + 15, sy - 69)], fill=5)
    for k, (cx_, ch) in enumerate(((sx - 11, 10), (sx, 14), (sx + 12, 8))):
        d.rectangle([cx_ - 1, sy - 70 - ch, cx_ + 1, sy - 71], fill=7)
        fy = sy - 71 - ch
        d.polygon([(cx_ - 2, fy), (cx_, fy - 7), (cx_ + 2, fy)], fill=8)
        d.polygon([(cx_ - 1, fy), (cx_, fy - 5), (cx_ + 1, fy)], fill=9)
        near.putpixel((cx_, fy - 1), 11); near.putpixel((cx_, fy - 2), 10)
        for t in range(3, 3 + k * 2 + 2):                              # wax drips
            near.putpixel((cx_ + (1 if k % 2 else -1), sy - 70 - t), 7)
    # floor: checkered marble, slab rows deepening toward the camera, cracks and puddles
    edges, y, step = [floor_top], floor_top, 4.0
    while y < h:
        y += int(step); step *= 1.5; edges.append(min(y, h))
    for i, (y0, y1) in enumerate(zip(edges, edges[1:])):
        for x in range(128):
            light = ((x // 16) + i) % 2
            c = (4 if i < 2 else 5) if light else (2 if i < 2 else 3)
            for yy in range(y0, y1):
                near.putpixel((x, yy), c)
        d.line([(0, y0), (127, y0)], fill=1)
        for x in range(0, 128, 16): d.line([(x, y0), (x, y1 - 1)], fill=1)
        for _ in range(14 + i * 6):                                    # grit and wear
            gx, gy = rr.randrange(128), rr.randrange(y0 + 1, max(y0 + 2, y1))
            if gy < h: near.putpixel((gx, gy), 6)
    def crack(x, y, n):
        for _ in range(n):
            x += rr.choice((1, 1, 2)); y += rr.choice((-1, 0, 0, 1))
            y = max(floor_top + 2, min(h - 2, y))
            near.putpixel((x % 128, y), 7)
    crack(20, feet_y + 4, 30); crack(84, feet_y + 20, 26); crack(50, floor_top + 5, 18)
    def puddle(cx_, cy_, rx_, ry_):
        for yy in range(cy_ - ry_, cy_ + ry_ + 1):
            for xx in range(cx_ - rx_, cx_ + rx_ + 1):
                q = ((xx - cx_) / rx_) ** 2 + ((yy - cy_) / ry_) ** 2
                if q <= 1 and floor_top < yy < h:
                    near.putpixel((xx % 128, yy), 8 + min(3, int((1 - q) * 3.2 + ((xx + yy) % 2) * 0.6)))
    puddle(40, feet_y + 14, 18, 4); puddle(104, feet_y - 4, 10, 2); puddle(70, floor_top + 4, 8, 1)
    for yy in range(feet_y + 26, feet_y + 35):                         # an old stain, rubble chips
        for xx in range(82, 112):
            q = ((xx - 97) / 15) ** 2 + ((yy - feet_y - 30) / 4.2) ** 2
            if q <= 1 and (q < 0.6 or (xx + yy) % 2): near.putpixel((xx % 128, yy), 12)
    for _ in range(26):
        gx, gy = rr.randrange(128), rr.randrange(feet_y, h)
        near.putpixel((gx, gy), 13); near.putpixel((gx, min(h - 1, gy + 1)), 1)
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
    out.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "preview", "stage_cathedral.png"))

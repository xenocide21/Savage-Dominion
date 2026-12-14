"""Stage art: THE FOUNDRY, a steelworks on the night shift.
Drawn procedurally, original art.

draw(w, h, floor_top, feet_y) -> far image, far palette, near image, near palette,
floor palette, palette animations (as stage_cathedral).

Far (BG palette 2, CGRAM 32-47): the casting hall in the dark: a blast furnace's tapping
hole glowing white-hot, a huge ladle hanging from a gantry crane and pouring a stream of
molten steel into a mould, sparks falling from the pour, riveted girders, a conveyor of
glowing ingots along the back wall, smokestacks against a smoky sky through the roof
trusses.
Near (palette 3): a riveted I-beam column with a chain and hook hanging beside it and a
steam pipe with a valve.  Floor (palette 4): steel deck plates black with soot, an
embedded rail, rust, and a heat glow thrown across it from the pour.

Palette animations (3 channels):
  far 1-14   one channel: the molten stream (5-8, drawn in colour order down the pour so it
             flows), the ingots on the conveyor (in colour order along the belt so they move),
             the sparks falling, the furnace mouth and the mould breathing, and once a cycle a
             surge (the furnace flares and everything warm flashes brighter): 96 frames x 3 ticks
  near 8-11  the steam valve's glow and the pipe's hot joint pulsing
  floor 8-11 the heat glow on the floor flickering with the pour
"""
import math, random
from PIL import Image, ImageDraw

FAR_PAL = [(0, 0, 0),
    (10, 8, 10), (26, 20, 22), (44, 34, 34), (70, 54, 48),            # 1 black, 2-4 soot / iron / lit iron
    (150, 40, 10), (220, 90, 16), (255, 170, 40), (255, 240, 170),    # 5-8 molten: dark, red, orange, white
    (40, 24, 22),                                                     # 9 smoke
    (58, 30, 22),                                                     # 10 glow on the walls
    (110, 56, 26),                                                    # 11 glow, nearer the pour
    (255, 210, 90), (200, 110, 30), (120, 50, 20),                    # 12-14 sparks: bright, mid, fading
    (92, 80, 72)]                                                     # 15 steel highlight

NEAR_PAL = [(0, 0, 0),
    (8, 6, 8), (34, 30, 32), (58, 50, 48), (92, 80, 74),              # 1 ink, 2-4 steel
    (88, 44, 22), (130, 66, 30),                                      # 5-6 rust
    (44, 40, 40),                                                     # 7 chain
    (90, 24, 10), (170, 60, 16), (240, 130, 30), (255, 220, 140),     # 8-11 hot metal (pulsing)
    (70, 34, 20), (120, 116, 112), (0, 0, 0), (0, 0, 0)]              # 12 firelight on steel, 13 steam

FLOOR_PAL = [(0, 0, 0),
    (8, 6, 8), (28, 24, 26), (40, 34, 34), (60, 52, 50), (84, 74, 70),        # 1 seam, 2-3 plate, 4-5 worn
    (82, 42, 22), (120, 62, 28),                                              # 6-7 rust
    (60, 26, 12), (110, 46, 16), (170, 80, 24), (230, 140, 50),               # 8-11 heat glow
    (90, 16, 22), (100, 96, 92), (0, 0, 0), (0, 0, 0)]                        # 12 old blood, 13 the rail

FRAMES, TICKS = 96, 3

def _surge(f):
    """the furnace: 1.0 normal, a flare once a cycle"""
    return {30: 1.25, 31: 1.45, 32: 1.35, 33: 1.25, 34: 1.18, 35: 1.12, 36: 1.07, 37: 1.03}.get(f, 1.0)

def _k(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)

def _anims():
    far = []
    for f in range(FRAMES):
        s = _surge(f)
        cols = []
        for i in range(1, 15):
            c = FAR_PAL[i]
            if 5 <= i <= 8: c = FAR_PAL[5 + (i - 5 - f) % 4]                # the pour flows down
            if 12 <= i <= 14:                                               # sparks fall: colour order down each trail
                c = (FAR_PAL[12], FAR_PAL[13], FAR_PAL[14], FAR_PAL[1])[(i - 12 - f) % 4]
            if i in (10, 11):                                               # the warm light breathes
                c = _k(c, 0.9 + 0.1 * math.sin(f * 2 * math.pi / 24))
            if i in (5, 6, 7, 8, 10, 11): c = _k(c, s)
            cols.append(c)
        far.append(cols)
    hot = [[_k(NEAR_PAL[8 + i], 0.75 + 0.25 * (0.5 + 0.5 * math.sin(f * 2 * math.pi / 32 + i))) for i in range(4)] for f in range(32)]
    glow = []
    for f in range(FRAMES):
        fl = 0.8 + 0.12 * math.sin(f * 1.3) + 0.08 * math.sin(f * 3.7)
        glow.append([_k(FLOOR_PAL[8 + i], fl * _surge(f)) for i in range(4)])
    return [(32 + 1, TICKS, far), (48 + 8, 4, hot), (64 + 8, TICKS, glow)]

def draw(w, h, floor_top, feet_y):
    rr = random.Random(47)
    # ================= far (256 px repeat): the casting hall
    far = Image.new("P", (256, h), 0)
    d = ImageDraw.Draw(far)
    d.rectangle([0, 0, 255, floor_top + 7], fill=1)
    # smoky sky through the roof trusses, smokestacks
    for k in range(3):                                                 # smoke (period 64 to save tiles)
        cx_, cy_ = k * 22 + 8, 10 + (k * 7) % 10
        d.ellipse([cx_ - 20, cy_ - 7, cx_ + 20, cy_ + 7], fill=9)
    tile = far.crop((0, 0, 64, 24))
    for x in range(64, 256, 64): far.paste(tile, (x, 0))
    for sx in (30, 92, 200):
        d.rectangle([sx, 6, sx + 9, 40], fill=2); d.line([(sx, 6), (sx, 40)], fill=3)
        d.rectangle([sx - 1, 4, sx + 10, 7], fill=3)
        for k in range(3): d.ellipse([sx - 4 + k * 3, -4 - k * 4 + 6, sx + 12 + k * 4, 6 - k * 4 + 6], fill=9)
    for x in range(0, 256, 32):                                        # roof trusses
        d.line([(x, 40), (x + 16, 26)], fill=3); d.line([(x + 16, 26), (x + 32, 40)], fill=3)
        d.line([(x + 16, 26), (x + 16, 40)], fill=2)
    d.rectangle([0, 40, 255, 44], fill=3); d.line([(0, 40), (255, 40)], fill=15); d.line([(0, 44), (255, 44)], fill=1)
    # the back wall: corrugated iron, lit warm toward the pour
    for y in range(45, floor_top + 8):
        for x in range(256):
            c = 2 if x % 4 else 1
            dist = abs(x - 150)
            if c == 2 and dist < 70 and (x + y) % 2 == 0: c = 10 if dist > 30 else 11
            far.putpixel((x, y), c)
    # a gantry crane: two girders across the hall, a trolley
    for gy in (48, 56):
        d.rectangle([0, gy, 255, gy + 4], fill=3)
        d.line([(0, gy), (255, gy)], fill=4)
        for x in range(0, 256, 8): d.line([(x, gy + 1), (x + 4, gy + 4)], fill=2)
    d.rectangle([132, 50, 168, 62], fill=4, outline=1)
    # the ladle on its cables, tipped, pouring
    d.line([(140, 62), (140, 82)], fill=1); d.line([(160, 62), (160, 82)], fill=1)
    d.polygon([(128, 84), (174, 78), (170, 112), (136, 116)], fill=3, outline=1)
    d.line([(130, 86), (172, 80)], fill=15)
    d.polygon([(132, 84), (170, 79), (171, 82), (133, 87)], fill=8)                 # the white-hot lip
    for k in range(4): d.line([(136 + k * 8, 92), (138 + k * 8, 112)], fill=2)       # bands
    # the pour: a stream from the lip down into the mould (colour order down it: 5..8 cycling)
    for y in range(84, floor_top - 6):
        wob = int(1.5 * math.sin(y * 0.4))
        for dx in range(-2, 3):
            far.putpixel((128 + dx + wob, y), 5 + ((y // 3) % 4) if abs(dx) < 2 else 6 + ((y // 3) % 2))
    # the mould on the floor, molten inside
    d.rectangle([108, floor_top - 8, 150, floor_top + 4], fill=3, outline=1)
    d.rectangle([112, floor_top - 6, 146, floor_top - 2], fill=7)
    for x in range(112, 147, 3): far.putpixel((x, floor_top - 6), 8)
    # sparks falling from the splash: trails of 12..14 in order down each
    for k in range(14):
        sx = 128 + rr.randrange(-30, 31); sy = floor_top - 22 - rr.randrange(0, 20)
        for t in range(rr.randrange(4, 9)):
            x = sx + int(t * (sx - 128) / 22); y = sy + t
            if 0 <= x < 256: far.putpixel((x, y), 12 + ((y + k) % 3))
    # the blast furnace on the left: a riveted tower with the tapping hole glowing
    d.rectangle([10, 64, 62, floor_top + 7], fill=3, outline=1)
    d.line([(12, 64), (12, floor_top + 6)], fill=4)
    for y in range(70, floor_top, 10):
        for x in range(14, 60, 6): far.putpixel((x, y), 15)
    d.ellipse([24, 100, 48, 120], fill=6); d.ellipse([28, 104, 44, 116], fill=7); d.ellipse([32, 107, 40, 113], fill=8)
    d.polygon([(36, 120), (60, floor_top - 2), (52, floor_top + 2), (34, 122)], fill=5)          # the runner
    for y in range(124, floor_top):                                    # the runner's molten channel
        x = 36 + int((y - 120) * 0.6)
        far.putpixel((x, y), 5 + ((y // 3) % 4)); far.putpixel((x + 1, y), 6)
    # the ingot conveyor along the back wall: rollers, glowing ingots moving along it
    cy = floor_top - 24
    d.rectangle([176, cy, 255, cy + 5], fill=3, outline=1)
    d.rectangle([66, cy, 104, cy + 5], fill=3, outline=1)
    for x0 in (66, 176):
        x1 = 104 if x0 == 66 else 255
        for x in range(x0 + 2, x1, 6): d.ellipse([x, cy + 1, x + 3, cy + 4], fill=4)
        for x in range(x0 + 2, x1 - 6, 14):
            d.rectangle([x, cy - 5, x + 9, cy - 1], fill=6)
            for xx in range(x, min(256, x + 10)):                      # colour order along the belt: they move
                far.putpixel((xx, cy - 4), 5 + ((xx // 2) % 4))
        for x in range(x0 + 6, x1, 18): d.rectangle([x, cy + 6, x + 2, floor_top + 7], fill=2)
    # the floor line in shadow
    for y in range(floor_top - 2, floor_top + 8):
        for x in range(256):
            if far.getpixel((x, y)) in (2, 3, 4, 10, 11) and (x + y) % 2: far.putpixel((x, y), 1)
    rolled = Image.new("P", (256, h), 0)                               # the pour toward the middle of the view
    rolled.paste(far.crop((0, 0, 192, h)), (64, 0)); rolled.paste(far.crop((192, 0, 256, h)), (0, 0))
    far_full = Image.new("P", (w, h), 0)
    far_full.paste(rolled, (0, 0)); far_full.paste(rolled, (256, 0))

    # ================= near (128 px repeat): an I-beam, a chain and hook, a steam pipe
    near = Image.new("P", (128, h), 0)
    d = ImageDraw.Draw(near)
    b0, b1 = 6, 22
    d.rectangle([b0, 0, b1, floor_top - 1], fill=3)
    d.rectangle([b0, 0, b0 + 2, floor_top - 1], fill=4); d.rectangle([b1 - 2, 0, b1, floor_top - 1], fill=2)
    d.rectangle([b0 + 5, 0, b1 - 5, floor_top - 1], fill=2)          # the web, in shadow between the flanges
    for y in range(4, floor_top, 9):
        near.putpixel((b0 + 1, y), 13); near.putpixel((b1 - 1, y), 1)
    for y in range(30, floor_top, 3):                                  # rust running down
        near.putpixel((b0 + 3 + (y // 11) % 2, y), 5 if y % 2 else 6)
    for y in range(40, floor_top - 4):                                 # firelight on its warm face
        if y % 2: near.putpixel((b1, y), 12)
    d.rectangle([b0 - 3, floor_top - 6, b1 + 3, floor_top - 1], fill=3, outline=1)
    # the chain and hook
    cx_ = 54
    for y in range(0, 100, 4):
        d.ellipse([cx_ - 2, y, cx_ + 2, y + 5], outline=7)
        near.putpixel((cx_ - 1, y + 1), 4)
    d.arc([cx_ - 9, 98, cx_ + 3, 116], 0, 200, fill=3)
    d.arc([cx_ - 8, 99, cx_ + 2, 115], 0, 200, fill=4)
    d.line([(cx_, 98), (cx_, 103)], fill=3)
    near.putpixel((cx_ - 9, 105), 4)
    # the steam pipe: across the top, down beside the beam, a valve wheel with a hot joint
    py_ = 14
    d.rectangle([b1, py_, 128, py_ + 5], fill=3, outline=1); d.line([(b1, py_ + 1), (127, py_ + 1)], fill=4)
    for x in range(b1 + 10, 128, 26):
        d.rectangle([x, py_ - 1, x + 3, py_ + 6], fill=2, outline=1)
    d.rectangle([96, py_ + 6, 101, floor_top - 1], fill=3, outline=1); d.line([(97, py_ + 6), (97, floor_top - 1)], fill=4)
    vy = 76
    d.ellipse([90, vy - 7, 107, vy + 7], outline=1); d.ellipse([91, vy - 6, 106, vy + 6], outline=5)
    d.line([(98, vy - 6), (98, vy + 6)], fill=5); d.line([(91, vy), (106, vy)], fill=5)
    for i, yy in enumerate(range(vy + 14, vy + 22, 2)):                # the hot joint: 8..11
        d.line([(96, yy), (101, yy)], fill=8 + i)
    for k in range(8):                                                 # a wisp of steam from the joint
        near.putpixel((103 + k, vy + 15 - k // 2 - (k % 3)), 13)
    # floor: soot-black deck plates, a rail, rust, the heat glow toward the pour
    edges, y, step = [floor_top], floor_top, 4.0
    while y < h:
        y += int(step); step *= 1.5; edges.append(min(y, h))
    for i, (y0, y1) in enumerate(zip(edges, edges[1:])):
        for yy in range(y0, y1):
            for x in range(128):
                near.putpixel((x, yy), 2 if i < 2 else 3)
        d.line([(0, y0), (127, y0)], fill=1)
        for x in range(0, 128, 24): d.line([(x, y0), (x, y1 - 1)], fill=1)
        for _ in range(16 + i * 8):
            gx, gy = rr.randrange(128), rr.randrange(y0 + 1, max(y0 + 2, y1))
            if gy < h: near.putpixel((gx, gy), rr.choice((4, 5, 6, 7)))
    for yy in (feet_y - 6, feet_y - 4):                                # the rail
        d.line([(0, yy), (127, yy)], fill=13)
        d.line([(0, yy + 1), (127, yy + 1)], fill=1)
    for x in range(0, 128, 8): d.rectangle([x, feet_y - 7, x + 3, feet_y - 2], fill=6 if x % 16 else 7)
    for yy in range(floor_top + 3, feet_y - 12):                       # the heat glow along the far edge: 8..11
        for x in range(128):
            k = 1 - (yy - floor_top) / float(feet_y - 12 - floor_top)
            if near.getpixel((x, yy)) in (2, 3) and (x * 3 + yy * 5) % 9 < int(k * 4):
                near.putpixel((x, yy), 8 + min(3, int(k * 3.6 + ((x + yy) % 2) * 0.4)))
    for yy in range(feet_y + 26, feet_y + 34):                         # an old stain
        for xx in range(20, 50):
            q = ((xx - 35) / 15) ** 2 + ((yy - feet_y - 30) / 4.0) ** 2
            if q <= 1 and (q < 0.6 or (xx + yy) % 2): near.putpixel((xx, yy), 12)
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
    out.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "preview", "stage_foundry.png"))

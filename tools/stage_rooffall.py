"""Stage art: the drop from THE ROOFTOP (hidden: the Rooftop's stage Fatality cuts here; it is not
in the arena select).  The street at the foot of the skyscraper at night, looking along the
pavement: the tower's glass face rising out of the top of the view on the left of the centre,
lower buildings to the right, a streetlight, a parked car; the fighter falls past the tower's
corner (screen centre, x = 0) into the road.

draw(w, h, floor_top, feet_y) -> far image, far palette, near image, near palette,
floor palette, palette animations.

Far: the Rooftop's city (the same palette and animations: neon, traffic, windows).
Near (palette 3): the tower, the low buildings, the streetlight, the car.
Floor (palette 4): the pavement and its kerb, the road with its markings, a manhole.

Palette animations: the city's (far), the streetlight buzzing (near 8-11), none on the floor.
"""
import math, random
from PIL import Image, ImageDraw
import stage_rooftop as R

NEAR_PAL = [(0, 0, 0),
    (6, 6, 14), (18, 24, 44), (30, 40, 66), (52, 66, 98),             # 1 ink, 2-4 the tower's glass: dark, mid, lit edge
    (200, 170, 90), (90, 80, 60),                                     # 5 lit window, 6 dim window
    (40, 34, 46),                                                     # 7 brick, low buildings
    (120, 70, 20), (220, 140, 50), (255, 210, 120), (255, 245, 210),  # 8-11 the streetlight (buzzing)
    (64, 60, 74), (140, 24, 30), (200, 200, 210), (0, 0, 0)]          # 12 steel, 13 the car, 14 chrome

FLOOR_PAL = [(0, 0, 0),
    (8, 8, 12), (30, 30, 36), (42, 42, 50), (60, 60, 70), (82, 82, 92),       # 1 seam, 2-3 asphalt, 4-5 pavement
    (190, 180, 140), (110, 104, 84),                                          # 6-7 road paint / worn
    (70, 50, 30), (140, 100, 50), (200, 150, 70), (90, 70, 40),               # 8-11 streetlight on the road
    (90, 16, 22), (22, 22, 28), (0, 0, 0), (0, 0, 0)]                         # 12 old stain, 13 manhole

def _anims(far_anims):
    lamp = []
    for f in range(24):
        k = 1.0 if f not in (5, 6, 15) else 0.55
        lamp.append([tuple(min(255, int(v * k)) for v in NEAR_PAL[8 + i]) for i in range(4)])
    return [far_anims[0], (48 + 8, 4, lamp)]

def draw(w, h, floor_top, feet_y):
    rr = random.Random(83)
    far_full, far_pal, _, _, _, ra = R.draw(w, h, floor_top, feet_y)
    near = Image.new("P", (w, h), 0)
    d = ImageDraw.Draw(near)
    # the tower: a glass face from the top of the view down to the pavement, its corner by the centre
    t0, t1 = 120, 248
    d.rectangle([t0, 0, t1, floor_top - 1], fill=2)
    for y in range(0, floor_top - 4, 8):                               # floors: spandrels and windows
        d.line([(t0, y), (t1, y)], fill=1)
        for x in range(t0 + 3, t1 - 2, 7):
            c = 5 if (x * 3 + y * 5) % 11 < 3 else 6 if (x + y) % 9 == 0 else 3
            d.rectangle([x, y + 2, x + 4, y + 6], fill=c)
    for x in range(t0, t1, 7): d.line([(x, 0), (x, floor_top - 1)], fill=1)   # mullions
    d.line([(t1, 0), (t1, floor_top - 1)], fill=4); d.line([(t1 - 1, 0), (t1 - 1, floor_top - 1)], fill=4)
    d.rectangle([t0, floor_top - 22, t1, floor_top - 1], fill=1)         # the lobby: dark glass, a door
    for x in range(t0 + 6, t1, 18): d.rectangle([x, floor_top - 18, x + 12, floor_top - 2], fill=3)
    d.rectangle([t0 - 4, floor_top - 24, t1 + 4, floor_top - 22], fill=12)
    # lower buildings to the right, and far left past the tower
    for x0, x1, top in ((272, 330, 70), (330, 400, 90), (400, 470, 60), (20, 80, 80), (80, 120, 100)):
        d.rectangle([x0, top, x1 - 1, floor_top - 1], fill=7)
        d.line([(x0, top), (x1 - 1, top)], fill=12)
        for y in range(top + 6, floor_top - 10, 10):
            for x in range(x0 + 4, x1 - 6, 9):
                d.rectangle([x, y, x + 4, y + 5], fill=5 if (x + y * 3) % 7 < 2 else 1)
    # the streetlight: a pole on the pavement, the lamp over the road
    lx = 300
    d.line([(lx, 52), (lx, floor_top + 2)], fill=12); d.line([(lx + 1, 52), (lx + 1, floor_top + 2)], fill=1)
    d.line([(lx, 52), (lx - 18, 46)], fill=12)
    d.rectangle([lx - 26, 44, lx - 14, 48], fill=12)
    for i, x in enumerate(range(lx - 25, lx - 15, 3)): d.rectangle([x, 48, x + 2, 50], fill=8 + i)
    # a parked car at the kerb, right of the drop
    cx_, cy_ = 340, floor_top - 2
    d.polygon([(cx_, cy_), (cx_ + 4, cy_ - 10), (cx_ + 16, cy_ - 18), (cx_ + 44, cy_ - 18), (cx_ + 56, cy_ - 10),
               (cx_ + 64, cy_ - 8), (cx_ + 64, cy_)], fill=13, outline=1)
    d.polygon([(cx_ + 18, cy_ - 16), (cx_ + 42, cy_ - 16), (cx_ + 50, cy_ - 10), (cx_ + 12, cy_ - 10)], fill=2)
    for wx in (cx_ + 12, cx_ + 50):
        d.ellipse([wx - 6, cy_ - 6, wx + 6, cy_ + 6], fill=1); d.ellipse([wx - 2, cy_ - 2, wx + 2, cy_ + 2], fill=14)
    d.line([(cx_ + 2, cy_ - 6), (cx_ + 62, cy_ - 6)], fill=14)
    # floor: the pavement (near the buildings), the kerb, the road
    curb = floor_top + 8
    for yy in range(floor_top, h):
        for x in range(w):
            if yy < curb: c = 4 if ((x // 12) + (yy - floor_top) // 3) % 2 else 5
            elif yy < curb + 2: c = 5
            else: c = 2 if (yy // 4) % 2 else 3
            near.putpixel((x, yy), c)
    for x in range(0, w, 12): d.line([(x, floor_top), (x, curb - 1)], fill=1)
    for x in range(0, w, 32):                                          # the lane line
        d.rectangle([x, feet_y + 10, x + 18, feet_y + 12], fill=6 if x % 64 else 7)
    for gy in range(curb + 2, h):                                      # grit: a 32 px pattern (saves tiles)
        for gx in range(w):
            hsh = ((gx % 32) * 73 + gy * 151) % 89
            if hsh < 4: near.putpixel((gx, gy), 1 if hsh < 2 else 4)
    d.ellipse([360, feet_y + 22, 396, feet_y + 30], fill=13, outline=1)   # a manhole
    for yy in range(curb + 2, feet_y + 8):                             # the streetlight's pool on the road
        for x in range(lx - 60, lx + 20):
            q = ((x - lx + 20) / 46.0) ** 2 + ((yy - curb - 10) / 12.0) ** 2
            if q < 1 and (x + yy) % 2 == 0: near.putpixel((x, yy), 8 + min(2, int((1 - q) * 3)))
    R_pal = R.FAR_PAL
    return far_full, R_pal, near, NEAR_PAL, FLOOR_PAL, _anims(ra)

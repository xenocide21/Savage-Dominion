#!/usr/bin/env python3
"""Fighter definitions for the SNES arena fighter (ball-jointed 3D).

Everything about a fighter lives here, in plain data:
  * proportions, colours (4 materials x 7 shades), stance, speed
  * the "balls" that make up the body, hair, clothes and accessories
  * the move list (input, speed, damage, hit level, reactions)
Animations are keyframed poses -> forward kinematics -> per-frame joint positions,
written to ROM as int8 (x forward, y up, z left) in half-texel units.

Joint list (22):
  0 pelvis 1 chest 2 neck 3 head
  4 sh_n 5 el_n 6 hand_n   7 sh_f 8 el_f 9 hand_f     (n = near/left side, f = far/right)
  10 hip_n 11 knee_n 12 foot_n   13 hip_f 14 knee_f 15 foot_f
  16 hair1 17 hair2 18 hair3 19 acc (accessory / weapon tip / scarf end)
  20 toe_n 21 toe_f  (ball of the foot: feet plant and point on their own)
"""
import math, os, copy, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "build")
PREV = os.path.join(HERE, "..", "preview")
NJ = 22
FPS = 30            # animation frames per second (engine advances one every 2 ticks)

# ------------------------------------------------------------------ vector helpers
def v_add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def v_mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def rot_z(v, deg):      # pitch: rotates +y toward +x
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return (v[0] * c + v[1] * s, -v[0] * s + v[1] * c, v[2])
def rot_y(v, deg):      # yaw/twist: rotates +x toward -z
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return (v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c)
def rot_x(v, deg):      # roll: rotates +y toward +z
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return (v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c)

# ------------------------------------------------------------------ pose
POSE_KEYS = ["py", "px", "pz", "lean", "twist", "head",
             "nsh", "nsr", "nel", "fsh", "fsr", "fel",
             "nhp", "nhr", "nkn", "fhp", "fhr", "fkn", "spin",
             "nan", "fan",      # ankle: extra toe-down angle on top of the automatic rule
             "gun"]             # sidearm: 0 in the thigh holster .. 1 in the near (rear) hand
def pose(**kw):
    p = {k: 0.0 for k in POSE_KEYS}
    p.update(kw)
    return p
def mix(a, b, t):
    return {k: a[k] + (b[k] - a[k]) * t for k in POSE_KEYS}
def add(a, d):
    r = dict(a)
    for k, v in d.items(): r[k] = r[k] + v
    return r

def fk(ch, p, hairlag=(0, 0, 0)):
    """character proportions + pose -> 22 joint positions (world units, x fwd, y up, z left)"""
    B = ch["body"]
    J = [None] * NJ
    spin = p["spin"]
    def S(v): return rot_y(v, spin)         # whole-body spin (spinning kicks)
    pel = (p["px"], B["leg"] * 2 + B.get("ankle", 0) + p["py"], p["pz"])
    J[0] = pel
    up = rot_y(rot_z((0, 1, 0), p["lean"]), p["twist"])
    J[1] = v_add(pel, S(v_mul(up, B["torso"])))
    J[2] = v_add(J[1], S(v_mul(up, B["neck"])))
    hd = rot_y(rot_z((0, 1, 0), p["lean"] + p["head"]), p["twist"])
    J[3] = v_add(J[2], S(v_mul(hd, B["headr"])))
    side = rot_y((0, 0, 1), p["twist"])
    for s, (sh, sr, el, ji) in ((1, ("nsh", "nsr", "nel", 4)), (-1, ("fsh", "fsr", "fel", 7))):
        shp = v_add(J[1], S(v_mul(side, s * B["shw"])))
        # upper arm: hangs down, pitched forward by sh, rolled out by sr
        ua = rot_y(rot_x(rot_z((0, -1, 0), -p[sh]), s * p[sr]), p["twist"])
        elp = v_add(shp, S(v_mul(ua, B["uarm"])))
        fa = rot_y(rot_x(rot_z((0, -1, 0), -(p[sh] + p[el])), s * p[sr]), p["twist"])
        hnd = v_add(elp, S(v_mul(fa, B["farm"])))
        J[ji], J[ji + 1], J[ji + 2] = shp, elp, hnd
    for s, (hp, hr, kn, an, ji, ti) in ((1, ("nhp", "nhr", "nkn", "nan", 10, 20)), (-1, ("fhp", "fhr", "fkn", "fan", 13, 21))):
        hip = v_add(pel, S((0, 0, s * B["hipw"])))
        th = rot_x(rot_z((0, -1, 0), -p[hp]), s * p[hr])
        kne = v_add(hip, S(v_mul(th, B["leg"])))
        sh_ = rot_x(rot_z((0, -1, 0), -(p[hp] - p[kn])), s * p[hr])
        ft = v_add(kne, S(v_mul(sh_, B["leg"])))
        J[ji], J[ji + 1], J[ji + 2] = hip, kne, ft
        J[ti] = v_add(ft, S(rot_x(foot_dir(B, p[hp] - p[kn], p[an]), s * p[hr])))
    # hair / accessory points: offsets in head (or chest) space + a little lag
    for i, (anchor, off) in enumerate(ch["extra"]):
        o = rot_y(rot_z(off, p["lean"] + (p["head"] if anchor == 3 else 0)), p["twist"])
        J[16 + i] = v_add(v_add(J[anchor], S(o)), v_mul(hairlag, 0.6 + 0.4 * i))
    for i in range(len(ch["extra"]), 4):
        J[16 + i] = J[3]
    if ch.get("style", {}).get("hair") == "vbraid":     # the braid's end hangs with gravity
        L = math.sqrt(sum((J[17][i] - J[16][i]) ** 2 for i in range(3))) or 1.0
        d = tuple((J[17][i] - J[16][i]) / L for i in range(3))
        d = (d[0] * 0.45, d[1] * 0.45 - 0.55, d[2] * 0.45)
        n = math.sqrt(sum(c * c for c in d)) or 1.0
        e = v_add(J[16], v_mul(d, L / n))
        floor = min(J[12][1], J[15][1]) - B.get("ankle", 3.0) + 1.0
        J[17] = (e[0], max(e[1], floor), e[2])
    if "gun" in ch:                     # a sidearm on joints 18 (grip) -> 19 (muzzle)
        J[18], J[19] = gun_joints(ch, p, J)
    return J

def gun_joints(ch, p, J):
    """the pistol: holstered on the outside of the near thigh (muzzle down), or held in
    the near hand pointing along the forearm; p["gun"] blends the two (the draw)"""
    G = ch["gun"]
    def unit(a, b):
        d = v_add(b, v_mul(a, -1.0)); L = math.sqrt(sum(c * c for c in d)) or 1.0
        return v_mul(d, 1.0 / L)
    hip, kne = J[10], J[11]
    td = unit(hip, kne)
    hg = v_add(v_add(hip, v_mul(td, G["holster_t"] * ch["body"]["leg"])), (-G["holster_back"], 0.0, G["holster_out"]))
    hm = v_add(hg, v_mul(td, G["barrel"]))
    el, hn = J[5], J[6]
    fd = unit(el, hn)
    ag = v_add(hn, v_mul(fd, G["grip"]))
    am = v_add(ag, v_mul(fd, G["barrel"]))
    g = max(0.0, min(1.0, p.get("gun", 0.0)))
    mixv = lambda a, b: tuple(a[i] + (b[i] - a[i]) * g for i in range(3))
    return mixv(hg, ag), mixv(hm, am)

# ankle range, as the angle between the shin (pointing down the leg) and the foot
ANKLE_MIN, ANKLE_MAX = 40.0, 165.0

def foot_dir(B, shin_pitch, extra=0.0):
    """ankle -> ball of the foot, in the leg's own plane (before roll and spin).
    The foot tries to lie level (a planted foot stays on the floor through walks and
    crouches) within the ankle's range; `extra` points the toes further down
    (kicks, jumps).  shin_pitch = hip - knee angle, as fk uses it."""
    ah = B.get("ankle", 0.0); L = B.get("footl", 7.0)
    rest = math.degrees(math.atan2(-ah, L))             # a flat foot, ankle above the ball
    u = rot_z((0, -1, 0), -shin_pitch)
    shin = math.degrees(math.atan2(u[1], u[0]))
    want = rest - extra
    rel = (want - shin) % 360.0
    if not ANKLE_MIN <= rel <= ANKLE_MAX:
        d0 = min(abs(rel - ANKLE_MIN), 360 - abs(rel - ANKLE_MIN))
        d1 = min(abs(rel - ANKLE_MAX), 360 - abs(rel - ANKLE_MAX))
        rel = ANKLE_MIN if d0 < d1 else ANKLE_MAX
    a = math.radians(shin + rel); n = math.hypot(L, ah)
    return (math.cos(a) * n, math.sin(a) * n, 0.0)

# ------------------------------------------------------------------ materials / colour
def ramp(base, n=7):
    """dark -> light ramp of a base colour (SNES BGR555)"""
    out = []
    for i in range(n):
        k = 0.30 + 0.85 * i / (n - 1)
        r, g, b = [min(255, int(c * k + (40 * max(0, k - 1.0)))) for c in base]
        out.append(((b >> 3) << 10) | ((g >> 3) << 5) | (r >> 3))
    return out

def bgr(c):
    r, g, b = [max(0, min(255, int(v))) for v in c]
    return ((b >> 3) << 10) | ((g >> 3) << 5) | (r >> 3)

def ramp3(base):
    """Super FX shading: dark rim, mid tone, lit core"""
    return [bgr([c * 0.48 for c in base]), bgr([c * 0.80 for c in base]), bgr([c * 1.06 + 34 for c in base])]

def fxpal(cols):
    """one 16-colour OBJ palette: 0, 4 materials x 3 shades, specular, trail, outline.
    A material is a base colour (shades worked out by ramp3) or an explicit
    (dark, mid, light) triple, for hand-picked, hue-shifted ramps."""
    p = [0]
    for c in cols: p += [bgr(k) for k in c] if isinstance(c[0], (tuple, list)) else ramp3(c)
    return p + [bgr((255, 255, 240)), bgr((168, 10, 16)), bgr((12, 10, 16))]   # white, blood, outline

def palettes(ch):
    """(player 1 palette, mirror-match palette) for a fighter"""
    cols = ch["colors"]
    if "alt" in ch: return fxpal(cols), fxpal(ch["alt"])
    base = lambda c: c[1] if isinstance(c[0], (tuple, list)) else c
    alt = [tuple(int(c * 0.6) for c in base(cols[3])), tuple(min(255, int(c * 0.9 + 40)) for c in base(cols[2]))]
    return fxpal(cols), fxpal([cols[0], cols[1], alt[0], alt[1]])

SKIN = {"light": (236, 190, 150), "tan": (206, 150, 104), "brown": (150, 98, 64), "dark": (106, 68, 46)}

# ------------------------------------------------------------------ the roster
# body: leg (thigh = shin length), torso, neck, headr (head centre above neck), shw, hipw, uarm, farm
# balls: (jointA, jointB, t 0..1, radius, material)  material 0 skin, 1 hair/2nd, 2 outfit A, 3 outfit B
# extra: up to 4 extra joints: (anchor joint, offset (x fwd, y up, z left)) in the fighter's frame
def limb(a, b, ra, rb, mat, n=3):
    return [(a, b, i / (n - 1), ra + (rb - ra) * i / (n - 1), mat) for i in range(n)]

def base_body(B, M):
    """joint caps (rendered as shaded octagons); the limbs between them are polygons (base_segs)"""
    balls = []
    balls += [(0, 0, 0, B.get("hipr", 9) * 0.9, M["hip"]), (1, 1, 0, B.get("chestr", 10.5), M["top"])]
    balls += [(3, 3, 0, B.get("headsz", 8.5), 0)]                   # head
    for sh, el, hd in ((4, 5, 6), (7, 8, 9)):
        balls += [(sh, sh, 0, B.get("shr", 6), M.get("shoulder", M["top"]))]
        balls += [(el, el, 0, 4.2, M["farm"])]
        balls += [(hd, hd, 0, 4.2, M["hand"])]
    for hp, kn, ft in ((10, 11, 12), (13, 14, 15)):
        balls += [(kn, kn, 0, 5.2, M["shin"])]
        balls += [(ft, ft, 0, 4.5, M["feet"])]
    return balls

def base_segs(B, M):
    """flat-shaded limb polygons: (jointA, jointB, half-width at A, at B, material)"""
    s = []
    s += [(0, 1, B.get("waist", 8.5) * 0.95, B.get("chestr", 10.5) * 0.9, M["top"])]      # torso
    s += [(10, 13, B.get("thighr", 6.5), B.get("thighr", 6.5), M["hip"])]                  # pelvis
    s += [(2, 3, 3.6, 3.6, 0)]                                                              # neck
    for sh, el, hd in ((4, 5, 6), (7, 8, 9)):
        s += [(sh, el, 4.8, 4.2, M["uarm"]), (el, hd, 4.2, 3.6, M["farm"])]
    for hp, kn, ft in ((10, 11, 12), (13, 14, 15)):
        s += [(hp, kn, B.get("thighr", 6.5), 5.0, M["thigh"]), (kn, ft, 4.9, 4.0, M["shin"])]
    return s

ROSTER = []

def key(ch):
    """the name a fighter's move list, finisher and model are filed under"""
    return ch.get("model", ch["name"])

def fighter(**kw):
    ROSTER.append(kw)

# 1 KAZE - karate master: white gi, black belt, red headband tails, spiky black hair
fighter(name="KAZE", caption="KARATE", styleName="Karate", mats=dict(top=2, hip=2, thigh=2, shin=2, feet=0, uarm=2, farm=0, hand=0), male=True,
        body=dict(leg=21, torso=24, neck=5, headr=8, shw=11, hipw=6.5, uarm=15, farm=14, chestr=10.5, headsz=8.5),
        colors=[SKIN["tan"], (40, 36, 44), (236, 234, 226), (200, 40, 40)],   # skin, hair, gi, red
        extra=[(3, (-2, 8, 0)), (3, (-9, 4, 2)), (3, (-14, -2, 3)), (0, (2, 3, 0))],
        style=dict(hair="spikes", acc="headband"),
        stance=pose(py=-5, lean=8, nsh=55, nel=60, fsh=35, fel=95, nhp=28, nkn=18, fhp=-22, fkn=14, head=-4),
        speed=1.0, power=1.0, weight=1.0)

# 2 LIN - kung fu: red tunic, twin buns, gold trim, light and quick
fighter(name="LIN", caption="KUNG FU", styleName="Kung Fu", mats=dict(top=2, hip=2, thigh=2, shin=2, feet=1, uarm=2, farm=0, hand=0), male=False,
        body=dict(leg=19, torso=21, neck=5, headr=7.5, shw=9, hipw=6, uarm=13, farm=12, chestr=9, headsz=7.8, hipr=8.5, waist=7.5),
        colors=[SKIN["light"], (30, 24, 30), (210, 40, 54), (232, 190, 80)],
        extra=[(3, (-1, 5, 5.5)), (3, (-1, 5, -5.5)), (3, (-6, -3, 0)), (0, (3, -6, 0))],
        style=dict(hair="buns", acc="sash"),
        stance=pose(py=-3, lean=4, nsh=80, nel=40, fsh=60, fel=100, nhp=18, nkn=26, fhp=-14, fkn=8, nhr=4, head=-2),
        speed=1.18, power=0.82, weight=0.85)

# 3 BRUTUS - heavyweight wrestler: huge, bald with beard, red trunks, wristbands
fighter(name="BRUTUS", caption="WRESTLING", styleName="Pro Wrestling", mats=dict(top=0, hip=2, thigh=0, shin=3, feet=3, uarm=0, farm=0, hand=0), male=True,
        body=dict(leg=22, torso=26, neck=4, headr=8, shw=14, hipw=8, uarm=16, farm=15, chestr=14, headsz=8.8, hipr=12, waist=12.5, shr=8, thighr=8.5),
        colors=[SKIN["brown"], (40, 30, 24), (190, 30, 40), (240, 210, 70)],
        extra=[(3, (4, -5, 0)), (3, (2, -8, 0)), (6, (0, 2, 0)), (9, (0, 2, 0))],
        style=dict(hair="beard", acc="wristbands"),
        stance=pose(py=-8, lean=14, nsh=40, nel=70, fsh=30, fel=80, nhp=24, nkn=24, fhp=-18, fkn=20, nhr=8, fhr=8, head=-8),
        speed=0.78, power=1.32, weight=1.4)

# 4 VALKA - Nordic warrior: long blonde braid, silver shoulder guards, fur boots
fighter(name="VALKA", caption="VIKING", styleName="Viking Brawler", mats=dict(top=2, hip=2, thigh=2, shin=3, feet=3, uarm=0, farm=0, hand=0, shoulder=3), male=False,
        body=dict(leg=22, torso=23, neck=5, headr=7.8, shw=10.5, hipw=6.5, uarm=15, farm=14, chestr=10, headsz=8, hipr=9.5),
        colors=[SKIN["light"], (240, 206, 110), (70, 110, 180), (200, 206, 214)],
        extra=[(3, (-8, 0, 0)), (3, (-12, -9, 0)), (3, (-14, -19, 0)), (1, (-2, -2, 0))],
        style=dict(hair="braid", acc="shoulders"),
        stance=pose(py=-4, lean=6, nsh=50, nel=55, fsh=70, fel=70, nhp=24, nkn=14, fhp=-20, fkn=16, head=-2),
        speed=0.95, power=1.12, weight=1.1)

# 5 JACK MERCER (rough stand-in, to be remodelled) - boxer: beard, bare torso, black trunks, red gloves
# JACK MERCER "The Wrecking Ball" - heavyweight boxer, the reference character for the
# sculpted modeling standard (tools/sculpt.py).  Built big: broad back and shoulders,
# thick neck, heavy arms; bladed 3/4 stance with the chest turned to the camera, lead
# (far) hand out front, rear (near) hand at the chin.
fighter(name="JACK", caption="BOXING", styleName="Boxing", mats=dict(top=0, hip=2, thigh=0, shin=0, feet=2, uarm=0, farm=0, hand=3), male=True,
        body=dict(leg=21, ankle=3.0, footl=8.0, torso=25, neck=4.5, headr=8.5, shw=12.5, hipw=6.8, uarm=15, farm=13.5, chestr=12, headsz=8.6),
        colors=[((128, 72, 56), (204, 140, 104), (240, 192, 152)),     # skin: warm shadow, tan, lit
                ((36, 24, 24), (92, 60, 42), (142, 96, 66)),           # beard (the light shade doubles as deep skin shadow)
                ((24, 22, 32), (50, 48, 64), (116, 114, 140)),         # trunks and boots: black satin
                ((104, 14, 26), (196, 30, 36), (250, 104, 88))],       # gloves and trim: red
        alt=[((128, 72, 56), (204, 140, 104), (240, 192, 152)),
             ((36, 24, 24), (92, 60, 42), (142, 96, 66)),
             ((118, 118, 134), (196, 196, 206), (246, 246, 250)),     # mirror match: white trunks
             ((18, 36, 104), (36, 86, 200), (110, 170, 250))],        # ... and blue gloves
        extra=[],
        style=dict(hair="none", acc="gloves"),
        radius=24,              # a heavyweight in a 3/4 stance: stands further off than the rest
        stance=pose(py=-6, spin=-40, twist=-10, lean=18, head=-8, fsh=85, fel=70, fsr=10, nsh=45, nel=75, nsr=20,
                    nhp=-12, nkn=10, fhp=22, fkn=32, nan=6),
        speed=1.0, power=1.12, weight=1.0)     # heavy: a touch slower, hits harder

# 6 LUNA REYES (rough stand-in, to be remodelled) - capoeira: teal outfit, long ponytail, gold sash
fighter(name="LUNA", caption="CAPOEIRA", styleName="Capoeira", mats=dict(top=2, hip=2, thigh=2, shin=2, feet=0, uarm=0, farm=0, hand=0), male=False,
        body=dict(leg=23, torso=21, neck=5, headr=7.5, shw=9.5, hipw=6, uarm=14, farm=13, chestr=9, headsz=7.8, hipr=8.5, waist=7.5),
        colors=[SKIN["brown"], (52, 30, 24), (30, 150, 124), (244, 184, 60)],
        extra=[(3, (-7, 4, 0)), (3, (-12, -3, 0)), (3, (-14, -11, 0)), (2, (-6, -2, 3))],
        style=dict(hair="ponytail", acc="scarf"),
        stance=pose(py=-9, lean=10, nsh=40, nel=40, fsh=20, fel=50, nhp=34, nkn=34, fhp=-26, fkn=30, nhr=6, fhr=6, head=-4),
        speed=1.1, power=0.9, weight=0.9)

# 7 VERA VOLKOVA - THE RED WOLF: combat Sambo soldier.  Auburn braid, charcoal fitted
# top, olive tactical trousers with knee pads, black boots and fingerless gloves, a red
# armband, and a P226-style sidearm in a thigh holster (gun joints 18-19, see gun_joints)
fighter(name="VERA", caption="SAMBO", styleName="Combat Sambo", mats=dict(top=2, hip=3, thigh=3, shin=3, feet=2, uarm=0, farm=0, hand=2), male=False,
        body=dict(leg=23.0, ankle=2.7, footl=6.8, torso=21.5, neck=4.8, headr=7.0, shw=8.8, hipw=6.2, uarm=13.6, farm=12.2, chestr=8.4, headsz=7.4, hipr=8.4, waist=5.8),
        colors=[((150, 92, 78), (228, 170, 140), (252, 214, 188)),     # skin: fair
                ((84, 22, 16), (164, 50, 28), (220, 104, 60)),         # hair: auburn (and the red armband)
                ((20, 22, 28), (50, 54, 62), (104, 110, 122)),         # top, boots, gloves, holster, pistol: charcoal / black
                ((48, 54, 34), (92, 100, 62), (146, 154, 102))],       # trousers: olive drab
        alt=[((150, 92, 78), (228, 170, 140), (252, 214, 188)),
             ((110, 98, 78), (192, 178, 140), (240, 230, 196)),       # mirror match: platinum hair
             ((20, 22, 28), (50, 54, 62), (104, 110, 122)),
             ((108, 84, 54), (168, 136, 92), (218, 192, 144))],       # ... and desert tan trousers
        extra=[(3, (1.6, -7.6, 7.0)), (3, (7.6, -16.4, 8.0)), (0, (0, 0, 0)), (0, (0, 0, 0))],   # braid, then the gun (overwritten)
        gun=dict(holster_t=0.22, holster_back=1.0, holster_out=4.6, grip=1.6, barrel=7.4),
        style=dict(hair="vbraid", acc="sidearm"),
        radius=19,
        stance=pose(py=-5, spin=-38, twist=-10, lean=9, head=-4, fsh=88, fel=26, fsr=10, nsh=22, nel=140, nsr=8,
                    nhp=-14, nkn=12, fhp=22, fkn=26, nan=6),
        speed=1.05, power=1.0, weight=0.95)

def active_window(ch, keys, hj):
    """hit frames = where the striking joint reaches furthest forward (between the
    wind-up keyframe and the recovery keyframe), so every move's reach matches its look"""
    J = bake(ch, expand(ch, keys))
    lo = keys[0][0]; hi = len(J) - keys[-1][0]
    xs = [J[f][hj][0] for f in range(len(J))]
    m = max(range(lo, max(lo + 1, hi)), key=lambda f: xs[f])
    thr = xs[m] - max(4.0, abs(xs[m]) * 0.25)
    a = m
    while a > lo and xs[a - 1] >= thr: a -= 1
    b = m + 1
    while b < hi and xs[b] >= thr: b += 1
    if b - a < 2: b = a + 2
    return a, b

# ---- hit detection (side view: x forward, y up, in the game's joint units) --------
def hurt_boxes(ch, J):
    """the places this pose can be hit: [torso and head, legs], each (x0, x1, y0, y1).
    Arms are left out, so reaching out with a punch doesn't make you easier to hit."""
    B = ch["body"]
    def box(pts):
        return (q(min(J[i][0] - r for i, r in pts)), q(max(J[i][0] + r for i, r in pts)),
                q(min(J[i][1] - r for i, r in pts)), q(max(J[i][1] + r for i, r in pts)))
    chest, head = B["chestr"], B["headsz"]
    torso = [(0, 8), (1, chest), (2, 4), (3, head), (4, 5), (7, 5), (10, 5), (13, 5)]
    legs = [(i, 5) for i in range(10, 16)]
    return [box(torso), box(legs)]

def hit_box(mv, J, a0, a1, air):
    """-> (x0, x1, y0, y1) around the striking joint while the move is active"""
    if mv["box"]:
        back, front, down, up = mv["box"]
    elif air:
        # air attacks cover the whole limb and reach just behind the jumper (cross-ups)
        reach = min(q(J[f][mv["hj"]][0]) for f in range(a0, min(a1, len(J))))
        back, front, down, up = max(14, min(55, reach + 14)), 8, 20, 9
    else:
        back, front, down, up = 14, 8, 9, 9
    return (-back, front, -down, up)

FRAMESZ = NJ * 3 + 8                # joints, then two hurtboxes

def build_balls(ch):
    B = ch["body"]
    st = ch["style"]
    bl = base_body(B, ch["mats"])
    # hair / accessories (material 1 = hair or second colour)
    h = st["hair"]
    if h == "spikes":
        bl += [(3, 16, 0.6, 4.5, 1), (3, 17, 0.7, 4.2, 1), (3, 3, 0, 8.6, 1)][:2] + [(16, 16, 0, 3.5, 1), (17, 17, 0, 3.2, 1)]
    if h == "buns":
        bl += [(16, 16, 0, 3.8, 1), (17, 17, 0, 3.8, 1), (3, 18, 0.4, 7.0, 1)]
    if h == "beard":
        bl += [(16, 16, 0, 4.2, 1), (17, 17, 0, 3.4, 1)]
    if h == "braid":
        bl += [(3, 16, 0.5, 7.0, 1), (16, 16, 0, 4.5, 1), (16, 17, 0.5, 3.6, 1), (17, 17, 0, 3.4, 1), (17, 18, 0.5, 3.0, 1), (18, 18, 0, 3.4, 1)]
    if h == "mohawk":
        bl += [(16, 16, 0, 3.6, 1), (16, 17, 0.5, 3.4, 1), (17, 17, 0, 3.0, 1), (18, 18, 0, 3.0, 1), (16, 18, 0.5, 3.4, 1)]
    if h == "vbraid":                  # a single braid on joints 16-17
        bl += [(3, 16, 0.5, 6.0, 1), (16, 16, 0, 3.2, 1), (16, 17, 0.5, 2.6, 1), (17, 17, 0, 2.4, 1)]
    if h == "ponytail":
        bl += [(3, 16, 0.4, 7.0, 1), (16, 16, 0, 3.8, 1), (16, 17, 0.5, 3.4, 1), (17, 17, 0, 3.2, 1), (18, 18, 0, 2.8, 1)]
    a = st["acc"]
    if a == "headband":
        bl += [(3, 18, 0.55, 2.6, 3), (18, 18, 0, 2.4, 3)]          # headband tails
        bl += [(0, 19, 0.5, 4.0, 1)]                                 # black belt knot
    if a == "sash":
        bl += [(0, 19, 0.6, 3.6, 3), (19, 19, 0, 3.2, 3)]
    if a == "wristbands":
        bl += [(5, 6, 0.75, 4.6, 3), (8, 9, 0.75, 4.6, 3)]
    if a == "shoulders":
        bl += [(4, 4, 0, 7.5, 3), (7, 7, 0, 7.5, 3), (19, 19, 0, 4.0, 3)]
    if a == "gloves":
        bl += [(6, 6, 0, 6.2, 3), (9, 9, 0, 6.2, 3), (19, 19, 0, 2.6, 2)]   # shades = small dark ball
    if a == "sidearm":                 # the pistol, wherever it is
        bl += [(18, 19, 0.5, 3.2, 2), (18, 18, 0, 2.6, 2)]
    if a == "scarf":
        bl += [(2, 19, 0.5, 3.6, 3), (19, 19, 0, 3.4, 3), (1, 1, 0, 0.1, 3)]
    return bl

# ------------------------------------------------------------------ move sets
# Every fighter has their own move list.  A move:
#   name, inputs, keyframes [(dur, pose delta from stance)], hit joint, level, damage,
#   reaction, block advantage, lunge step
# inputs: "Y" "X" "B" "A" "L" with an optional direction prefix f (toward) b (away)
#   d (down / crouching) or j (in the air); "jab>X" = press X during the jab to chain
#   into this move (a string / combo).  Hit levels: 0 high, 1 mid, 2 low, 9 throw.
# Reactions: 0 stagger, 1 knockdown (as a combo ender, 5+ hits), 2 launch (4+ hits),
#   3 knockdown always (sweeps); otherwise a stagger.  Airborne targets always go down.  Hit joints: 3 head, 6/9 hands,
#   8 far elbow, 11 knee, 12/15 feet.
def P(**kw): return kw

GAME_SPEED = 1.32       # MMA pace: every attack / walk cycle plays this much faster

def M(name, inputs, keys, hj, lvl, dmg, react=0, adv=-4, step=3, label=None, box=None, shot=False):
    """box: this move's hitbox (back, front, down, up) around the striking joint,
    in game units, to override the default for its kind (see hit_box)"""
    return dict(name=name, inputs=inputs.split(), keys=keys, hj=hj, lvl=lvl, dmg=dmg,
                react=react, adv=adv, step=step, label=label or name.upper(), box=box, shot=shot)

# ---- shared keyframe library (fighters re-use these with their own inputs) ----
K = {}
K["jab"]      = [(3, P(nsh=30, nel=-50, lean=4)), (3, P(nsh=40, nel=-70, lean=6)), (5, P())]
K["straight"] = [(5, P(fsh=40, fel=-80, twist=-25, lean=8)), (3, P(fsh=55, fel=-110, twist=-35, lean=10, px=4)), (9, P())]
K["reverse"]  = [(4, P(fsh=40, fel=-80, twist=-30, lean=10, py=-3)), (3, P(fsh=60, fel=-115, twist=-45, lean=14, px=5, py=-4)), (9, P())]
K["frontkick"] = [(5, P(nhp=60, nkn=70)), (4, P(nhp=85, nkn=5, lean=-8, px=2)), (9, P())]
K["highkick"] = [(7, P(nhp=70, nkn=80, nhr=30, twist=20)), (4, P(nhp=100, nkn=0, nhr=45, lean=-18, twist=35)), (12, P())]
K["lowkick"]  = [(5, P(py=-6, nhp=40, nkn=40, lean=12)), (3, P(py=-8, nhp=55, nkn=-5, lean=14)), (8, P(py=-4))]
K["uppercut"] = [(6, P(py=-10, fsh=20, fel=120, lean=22, px=4)), (4, P(py=4, fsh=100, fel=20, lean=4, px=16, twist=-25)), (14, P())]
K["sweep"]    = [(7, P(py=-16, spin=-150, nhp=80, nkn=0, lean=24)), (7, P(py=-16, spin=-360, nhp=85, nkn=0, lean=24)), (14, P(py=-6, spin=-360))]
K["lunge"]    = [(8, P(py=-6, lean=16, fsh=-20, fel=60)), (5, P(px=12, fsh=80, fel=0, lean=20)), (16, P())]
K["flyside"]  = [(10, P(py=12, nhp=40, nkn=100, fhp=-40, fkn=80, lean=-6)), (6, P(py=16, nhp=95, nkn=0, fhp=-40, fkn=90, px=14, lean=-24)), (14, P())]
K["throw"]    = [(4, P(nsh=80, nel=0, fsh=80, fel=0, px=4)), (20, P(nsh=150, fsh=150, nel=20, fel=20, lean=-20, twist=60)), (12, P())]
K["hook"]     = [(4, P(nsh=70, nsr=40, nel=-80, twist=25, lean=6)), (3, P(nsh=88, nsr=-25, nel=-70, twist=-35, lean=10, px=5)), (9, P())]
K["bodyshot"] = [(4, P(py=-8, lean=22, fsh=20, fel=-40)), (3, P(py=-10, lean=26, fsh=60, fel=-70, px=4)), (9, P(py=-2))]
K["superman"] = [(6, P(py=-4, nhp=-30, fhp=40, fsh=-30, lean=-4)), (5, P(py=10, px=14, fsh=95, fel=-120, lean=16, nhp=-20, nkn=60, fkn=80)), (12, P())]
K["legkick"]  = [(5, P(twist=20, fhp=30, fkn=60, fhr=20)), (3, P(twist=40, py=-4, fhp=55, fkn=0, fhr=40, lean=10)), (9, P())]
K["bodykick"] = [(5, P(twist=30, fhp=50, fkn=70, fhr=30)), (3, P(twist=50, fhp=85, fkn=0, fhr=50, lean=-8)), (10, P())]
K["knee"]     = [(4, P(nhp=60, nkn=110, lean=-4, nsh=80, fsh=80, nel=60, fel=60)), (3, P(nhp=100, nkn=125, lean=-12, px=6, nsh=90, fsh=90, nel=70, fel=70)), (10, P())]
K["hammer"]   = [(5, P(nsh=170, nel=20, lean=-6)), (3, P(nsh=70, nel=0, lean=22, py=-4, px=3)), (9, P())]
K["hammer2"]  = [(4, P(fsh=170, fel=20, lean=-6, twist=-15)), (3, P(fsh=70, fel=0, lean=24, py=-5, px=4, twist=-30)), (10, P())]
K["backfist"] = [(5, P(spin=-180, nsh=40, lean=-4)), (4, P(spin=-360, nsh=90, nsr=70, nel=0, px=6)), (12, P(spin=-360))]
K["heeldrop"] = [(7, P(nhp=150, nkn=0, lean=-24)), (4, P(nhp=60, nkn=0, lean=14, px=6)), (12, P())]
K["flyknee"]  = [(6, P(py=-6, lean=6)), (5, P(py=14, px=14, nhp=110, nkn=130, fhp=-10, fkn=60, lean=-14, nsh=60, fsh=60, nel=60, fel=60)), (14, P())]
K["palm"]     = [(2, P(nsh=40, nel=-20, lean=4)), (2, P(nsh=85, nel=-95, lean=8, px=2)), (5, P())]
K["palm2"]    = [(2, P(fsh=40, fel=-20, twist=-15, lean=4)), (2, P(fsh=85, fel=-95, twist=-30, lean=9, px=3)), (6, P())]
K["palm3"]    = [(4, P(nsh=40, fsh=40, nel=60, fel=60, py=-4)), (3, P(nsh=85, fsh=85, nel=-90, fel=-90, lean=14, px=7, py=-6)), (12, P())]
K["crescent"] = [(6, P(nhp=60, nhr=60, nkn=10, twist=30)), (4, P(nhp=110, nhr=-10, nkn=0, twist=-20, lean=-16)), (11, P())]
K["tornado"]  = [(6, P(spin=180, nhp=80, nkn=10, lean=-8, py=6)), (6, P(spin=360, nhp=95, nkn=0, lean=-14, py=8)), (12, P(spin=360))]
K["tiger"]    = [(4, P(py=-6, lean=14, fsh=30, fel=-30)), (3, P(py=-8, lean=18, fsh=70, fel=-100, twist=-30, px=5)), (10, P())]
K["snapkick"] = [(4, P(nhp=55, nkn=80)), (3, P(nhp=95, nkn=10, lean=-10, px=2)), (8, P())]
K["sidekick"] = [(5, P(nhp=70, nkn=110, twist=60, lean=-6)), (4, P(nhp=85, nkn=0, twist=80, lean=-26, px=8)), (12, P())]
K["forearm"]  = [(4, P(nsh=90, nel=-40, nsr=30, twist=20)), (3, P(nsh=95, nel=-60, nsr=-35, twist=-25, lean=12, px=6)), (9, P())]
K["headbutt"] = [(5, P(lean=-18, head=-16, nsh=60, fsh=60, nel=80, fel=80)), (3, P(lean=30, head=20, px=6, nsh=70, fsh=70, nel=60, fel=60)), (12, P())]
K["clothes"]  = [(6, P(fsh=90, fsr=60, fel=0, twist=40)), (4, P(fsh=95, fsr=10, fel=0, twist=-40, lean=8, px=10)), (14, P())]
K["bigboot"]  = [(5, P(nhp=70, nkn=90)), (4, P(nhp=110, nkn=0, lean=-18, px=4)), (11, P())]
K["spear"]    = [(7, P(py=-14, lean=40, nsh=40, fsh=40)), (6, P(py=-16, lean=55, px=18, nsh=80, fsh=80, nel=20, fel=20)), (16, P())]
K["stomp"]    = [(5, P(nhp=80, nkn=100)), (3, P(nhp=40, nkn=10, lean=10, py=-4, px=3)), (10, P())]
K["dropkick"] = [(7, P(py=-6, nhp=30, fhp=30)), (6, P(py=12, lean=-50, nhp=90, fhp=90, nkn=0, fkn=0, px=12)), (16, P())]
K["charge"]   = [(10, P(py=-8, lean=30, nsh=0, fsh=0, nhr=10)), (8, P(px=18, lean=36, nsh=90, fsh=90, nel=0, fel=0)), (18, P())]
K["suplex"]   = [(5, P(nsh=80, fsh=80, nel=20, fel=20, px=4)), (20, P(nsh=170, fsh=170, lean=-60, py=-8)), (14, P())]
K["takedown"] = [(5, P(py=-14, lean=40, nsh=60, fsh=60, px=4)), (18, P(py=-24, lean=60, nsh=90, fsh=90, px=10)), (14, P())]
K["dhammer"]  = [(10, P(py=6, nsh=170, fsh=170, nel=0, fel=0, lean=-12)), (5, P(py=-4, nsh=60, fsh=60, nel=0, fel=0, lean=28, px=6)), (16, P())]
K["rush"]     = [(4, P(nsh=80, nel=-80)), (3, P(fsh=80, fel=-80, twist=-20)), (3, P(nsh=80, nel=-80, twist=10)), (3, P(fsh=85, fel=-90, twist=-30, px=6)), (12, P())]
K["slap"]     = [(3, P(nsh=60, nsr=50, nel=-30, twist=25)), (3, P(nsh=85, nsr=-20, nel=-40, twist=-30, lean=8, px=4)), (7, P())]
K["elbow"]    = [(4, P(fsh=80, fsr=50, fel=140, twist=30)), (3, P(fsh=85, fsr=10, fel=140, twist=-35, px=4, lean=8)), (10, P())]
K["martelo"]  = [(5, P(nhp=60, nkn=90, nhr=50, lean=-6)), (3, P(nhp=100, nkn=0, nhr=60, lean=-24, twist=20)), (10, P())]
K["armada"]   = [(5, P(spin=-180, py=-2, lean=-6)), (5, P(spin=-360, fhp=110, fkn=0, lean=-20)), (12, P(spin=-360))]
K["meialua"]  = [(8, P(py=-6, lean=35, spin=-160, nhp=100, nkn=10, nsh=-30, fsh=-30)), (8, P(py=-4, lean=40, spin=-360, nhp=120, nkn=0, nsh=-40, fsh=-40)), (14, P(spin=-360))]
K["chapa"]    = [(5, P(py=-6, nhp=40, nkn=60, lean=-6)), (3, P(py=-8, nhp=60, nkn=-5, lean=-12, px=3)), (9, P(py=-4))]
K["bencao"]   = [(5, P(nhp=70, nkn=90, lean=-4)), (4, P(nhp=90, nkn=0, lean=-20, px=4)), (12, P())]
K["ponteira"] = [(5, P(py=-10, nhp=40, nkn=60)), (4, P(py=4, nhp=120, nkn=0, lean=-20)), (14, P())]
K["axe"]      = K["heeldrop"]
# air attacks: legs tucked (the jump arc itself comes from the engine's physics)
TUCK = dict(nhp=60, nkn=100, fhp=40, fkn=110)
def air(d): r = dict(TUCK); r.update(d); return r
K["jpunch"]   = [(3, P(**air(dict(nsh=70, nel=60, lean=6)))), (3, P(**air(dict(nsh=60, nel=-30, lean=26, px=4)))), (10, P(**TUCK))]
K["jkick"]    = [(3, P(**TUCK)), (3, P(nhp=95, nkn=0, fhp=30, fkn=110, lean=-20, px=4, nsh=60, fsh=40)), (10, P(**TUCK))]
K["jknee"]    = [(3, P(**TUCK)), (3, P(nhp=110, nkn=130, fhp=10, fkn=100, lean=-6, px=6, nsh=80, fsh=80, nel=60, fel=60)), (10, P(**TUCK))]
K["jstomp"]   = [(3, P(**TUCK)), (3, P(nhp=40, nkn=0, fhp=50, fkn=0, lean=14, py=-6)), (10, P(**TUCK))]

MOVESETS = {
  "KAZE": [   # Shotokan karate: straight-line power, crisp three-hit strings
    M("jab",        "Y",          K["jab"],       6, 0,  6, 0,  2, 3, "KIZAMI JAB"),
    M("reverse",    "X jab>X frontkick>X", K["reverse"], 9, 0, 14, 0, -4, 5, "GYAKU ZUKI"),
    M("frontkick",  "B jab>B",    K["frontkick"], 12, 1, 12, 0, -3, 4, "MAE GERI"),
    M("roundhouse", "A reverse>A", K["highkick"], 12, 0, 18, 1, -8, 2, "MAWASHI GERI"),
    M("lowkick",    "dB",         K["lowkick"],   12, 2,  9, 0, -2, 2, "GEDAN KICK"),
    M("uppercut",   "dX",         K["uppercut"],  9, 1, 15, 2, -12, 4, "RISING PUNCH"),
    M("sweep",      "dA",         K["sweep"],     12, 2, 14, 3, -14, 0, "ASHI BARAI"),
    M("sidekick",   "fB",         K["sidekick"],  12, 1, 18, 1, -10, 6, "YOKO GERI"),
    M("lunge",      "fX",         K["lunge"],     9, 1, 20, 1, -10, 9, "OI ZUKI"),
    M("flyside",    "fA",         K["flyside"],   12, 0, 22, 1, -12, 8, "FLYING SIDE KICK"),
    M("axe",        "bA",         K["axe"],       12, 1, 20, 1, -12, 4, "KAKATO OTOSHI"),
    M("throw",      "L",          K["throw"],     6, 9, 24, 1, 0, 0, "SHOULDER THROW"),
    M("jpunch",     "jY jX",      K["jpunch"],    6, 1, 12, 0, 0, 0, "AIR PUNCH"),
    M("jkick",      "jB jA",      K["jkick"],     12, 1, 16, 0, 0, 0, "FLYING KICK"),
  ],
  "LIN": [    # Wing chun / long fist: lightning palm flurries, spinning kicks
    M("palm",       "Y",          K["palm"],      6, 0,  5, 0,  3, 2, "CHAIN PALM"),
    M("palm2",      "palm>Y",     K["palm2"],     9, 0,  6, 0,  2, 2, "CHAIN PALM 2"),
    M("palm3",      "palm2>Y",    K["palm3"],     9, 1, 14, 1, -6, 5, "TWIN DRAGON PALM", box=(14, 8, 24, 9)),
    M("tiger",      "X palm>X",   K["tiger"],     9, 1, 12, 0, -3, 4, "TIGER CLAW"),
    M("snapkick",   "B palm>B palm2>B", K["snapkick"], 12, 1, 10, 0, -2, 3, "SNAP KICK"),
    M("crescent",   "A snapkick>A", K["crescent"], 12, 0, 16, 1, -8, 2, "CRESCENT KICK"),
    M("lowkick",    "dB",         K["lowkick"],   12, 2,  8, 0, -2, 2, "SHIN KICK"),
    M("uppercut",   "dX",         K["uppercut"],  9, 1, 13, 2, -12, 4, "RISING PALM"),
    M("sweep",      "dA",         K["sweep"],     12, 2, 13, 3, -14, 0, "DRAGON SWEEP"),
    M("dragon",     "fX",         K["lunge"],     9, 1, 18, 1, -10, 9, "DRAGON FIST"),
    M("tornado",    "fA",         K["tornado"],   12, 0, 20, 1, -12, 6, "TORNADO KICK"),
    M("throw",      "L",          K["throw"],     6, 9, 22, 1, 0, 0, "WHEEL THROW"),
    M("jpunch",     "jY jX",      K["jpunch"],    6, 1, 11, 0, 0, 0, "AIR PALM"),
    M("jkick",      "jB jA",      K["jkick"],     12, 1, 14, 0, 0, 0, "FLYING KICK"),
  ],
  "BRUTUS": [ # Pro wrestler / grappler: slow, crushing strikes and two big throws
    M("forearm",    "Y",          K["forearm"],   6, 0,  9, 0,  0, 3, "FOREARM SMASH"),
    M("headbutt",   "forearm>Y",  K["headbutt"],  3, 0, 18, 0, -6, 4, "HEADBUTT"),
    M("clothes",    "X forearm>X bigboot>X", K["clothes"], 9, 0, 20, 1, -10, 9, "CLOTHESLINE"),
    M("bigboot",    "B",          K["bigboot"],   12, 1, 15, 0, -6, 4, "BIG BOOT"),
    M("dropkick",   "A",          K["dropkick"],  12, 1, 22, 1, -16, 6, "DROPKICK"),
    M("stomp",      "dB",         K["stomp"],     12, 2, 11, 0, -4, 2, "LEG STOMP"),
    M("uppercut",   "dX",         K["uppercut"],  9, 1, 17, 2, -12, 4, "EURO UPPERCUT"),
    M("spear",      "dA",         K["spear"],     6, 1, 20, 1, -16, 12, "SPEAR"),
    M("charge",     "fX",         K["charge"],    9, 1, 22, 1, -10, 10, "SHOULDER CHARGE"),
    M("heeldrop",   "fA",         K["heeldrop"],  12, 1, 20, 1, -12, 4, "LEG DROP"),
    M("suplex",     "L",          K["suplex"],    6, 9, 30, 1, 0, 0, "SUPLEX"),
    M("takedown",   "fL",         K["takedown"],  6, 9, 22, 1, 0, 0, "DOUBLE LEG"),
    M("jpunch",     "jY jX",      K["jpunch"],    6, 1, 14, 0, 0, 0, "AXE HANDLE"),
    M("jkick",      "jB jA",      K["jstomp"],    12, 1, 18, 0, 0, 0, "BODY DROP"),
  ],
  "VALKA": [  # Viking brawler: hammer fists, spinning backfist, knees and heel drops
    M("hammer",     "Y",          K["hammer"],    6, 1, 10, 0,  0, 3, "HAMMER FIST", box=(14, 8, 30, 9)),
    M("hammer2",    "hammer>Y",   K["hammer2"],   9, 1, 12, 0, -2, 3, "HAMMER FIST 2", box=(14, 8, 30, 9)),
    M("straight",   "X",          K["straight"],  9, 0, 14, 0, -4, 5, "STRAIGHT RIGHT"),
    M("knee",       "B straight>B", K["knee"],    11, 1, 15, 0, -3, 4, "KNEE STRIKE"),
    M("roundhouse", "A hammer2>A", K["highkick"], 12, 0, 18, 1, -8, 2, "ROUNDHOUSE"),
    M("lowkick",    "dB",         K["lowkick"],   12, 2, 10, 0, -2, 2, "LOW KICK"),
    M("uppercut",   "dX knee>X",  K["uppercut"],  9, 1, 15, 2, -12, 4, "UPPERCUT"),
    M("sweep",      "dA",         K["sweep"],     12, 2, 14, 3, -14, 0, "SWEEP"),
    M("dhammer",    "fX",         K["dhammer"],   6, 1, 22, 1, -10, 6, "DOUBLE HAMMER", box=(14, 8, 30, 9)),
    M("flyknee",    "fB",         K["flyknee"],   11, 1, 20, 2, -14, 10, "FLYING KNEE"),
    M("backfist",   "bX",         K["backfist"],  6, 0, 18, 0, -6, 4, "SPIN BACKFIST"),
    M("heeldrop",   "bA",         K["heeldrop"],  12, 1, 20, 1, -12, 4, "HEEL DROP"),
    M("throw",      "L",          K["throw"],     6, 9, 26, 1, 0, 0, "BEAR HUG SLAM"),
    M("jpunch",     "jY jX",      K["jpunch"],    6, 1, 13, 0, 0, 0, "AIR HAMMER"),
    M("jkick",      "jB jA",      K["jknee"],     11, 1, 16, 0, 0, 0, "AIR KNEE"),
  ],
  "JACK": [   # boxer: the jab-cross-hook-uppercut, leg kicks, superman punch
    M("jab",        "Y",          K["jab"],       6, 0,  6, 0,  3, 3, "JAB"),
    M("cross",      "X jab>X",    K["straight"],  9, 0, 13, 0, -2, 5, "CROSS"),
    M("hook",       "cross>Y",    K["hook"],      6, 0, 14, 0, -4, 3, "LEAD HOOK"),
    M("uppercut",   "dX hook>X",  K["uppercut"],  9, 1, 16, 2, -12, 4, "UPPERCUT"),
    M("bodykick",   "B",          K["bodykick"],  15, 1, 14, 0, -4, 2, "BODY KICK"),
    M("headkick",   "A",          K["highkick"],  12, 0, 18, 1, -8, 2, "HEAD KICK"),
    M("legkick",    "dB cross>B", K["legkick"],   15, 2, 10, 0, -2, 2, "CALF KICK"),
    M("bodyshot",   "fY",         K["bodyshot"],  9, 1, 12, 0, -2, 4, "LIVER SHOT"),
    M("superman",   "fX",         K["superman"],  9, 0, 18, 0, -6, 10, "SUPERMAN PUNCH"),
    M("rush",       "fA",         K["rush"],      9, 0, 20, 1, -10, 5, "FLURRY"),
    M("sweep",      "dA",         K["sweep"],     12, 2, 12, 3, -14, 0, "LEG SWEEP"),
    M("throw",      "L",          K["throw"],     6, 9, 22, 1, 0, 0, "CLINCH TOSS"),
    M("jpunch",     "jY jX",      K["jpunch"],    6, 1, 12, 0, 0, 0, "AIR PUNCH"),
    M("jkick",      "jB jA",      K["jknee"],     11, 1, 15, 0, 0, 0, "FLYING KNEE"),
  ],
  "LUNA": [   # Capoeira: flowing spinning kicks, sweeps and low pushes
    M("slap",       "Y",          K["slap"],      6, 0,  6, 0,  2, 2, "GALOPANTE"),
    M("elbow",      "X slap>X",   K["elbow"],     8, 0, 13, 0, -3, 4, "COTOVELADA"),
    M("martelo",    "B slap>B",   K["martelo"],   12, 0, 15, 0, -4, 2, "MARTELO"),
    M("armada",     "A martelo>A", K["armada"],   15, 0, 18, 1, -8, 3, "ARMADA"),
    M("chapa",      "dB",         K["chapa"],     12, 2,  9, 0, -2, 3, "CHAPA BAIXA"),
    M("ponteira",   "dX",         K["ponteira"],  12, 1, 15, 2, -12, 3, "PONTEIRA"),
    M("rasteira",   "dA",         K["sweep"],     12, 2, 14, 3, -14, 0, "RASTEIRA"),
    M("bencao",     "fB elbow>B", K["bencao"],    12, 1, 14, 0, -4, 5, "BENCAO"),
    M("meialua",    "fA bencao>A", K["meialua"],  12, 0, 20, 1, -12, 4, "MEIA LUA"),
    M("queixada",   "bA",         K["crescent"],  12, 0, 17, 1, -8, 2, "QUEIXADA"),
    M("throw",      "L",          K["throw"],     6, 9, 22, 1, 0, 0, "BALAO"),
    M("jpunch",     "jY jX",      K["jpunch"],    6, 1, 11, 0, 0, 0, "AIR STRIKE"),
    M("jkick",      "jB jA",      K["jkick"],     12, 1, 15, 0, 0, 0, "VOO KICK"),
  ],
}
for _n, _ms in MOVESETS.items():
    _names = [m["name"] for m in _ms]
    assert len(set(_names)) == len(_names), _n
    for _m in _ms:
        for _i in _m["inputs"]:
            if ">" in _i: assert _i.split(">")[0] in _names, (_n, _i)

def moves_for(ch): return MOVESETS[key(ch)]

def is_air(mv):
    """jump-in attacks have inputs like "jY" ("jab>X" is a chain from a move named jab)"""
    return any(i.startswith("j") and ">" not in i for i in mv["inputs"])

def move_keys(ch, mv):
    """keyframes at this fighter's speed and the global MMA pace"""
    spd = ch["speed"] * GAME_SPEED
    return [(max(1, round(d / spd)), dl) for d, dl in mv["keys"]]

# reaction / movement animations (deltas from stance)
ANIMS = {
    "idle":     [(15, P(py=-1.5, nsh=4, fsh=4, lean=1)), (15, P(py=0))],
    "walkf":    [(4, P(px=2, nhp=16, nkn=8, fhp=-8, fkn=22, lean=2)), (4, P(px=0, nhp=-8, nkn=22, fhp=16, fkn=8, lean=2))],
    "walkb":    [(5, P(px=-2, nhp=-8, nkn=18, fhp=12, fkn=8)), (5, P(px=0, nhp=14, nkn=8, fhp=-8, fkn=18))],
    "sidestep": [(4, P(py=-4, pz=6, nhr=16, fhr=-10)), (4, P(py=-2, pz=0))],
    "crouch":   [(1, P(py=-14, nhp=40, nkn=70, fhp=10, fkn=80, lean=14))],
    "guard":    [(1, P(nsh=95, nel=95, fsh=90, fel=100, lean=4, head=-6))],
    "cguard":   [(1, P(py=-14, nhp=40, nkn=70, fhp=10, fkn=80, lean=16, nsh=95, nel=95, fsh=90, fel=100))],
    "hit":      [(3, P(lean=-24, head=-20, nsh=-20, fsh=-30, px=-3)), (8, P(lean=-10, px=-2))],
    "hitlow":   [(3, P(py=-6, nhp=-20, nkn=30, lean=20)), (8, P(py=-2))],
    "fall":     [(6, P(py=-10, lean=-50, nhp=40, fhp=50, nsh=120, fsh=130, px=-8)), (8, P(py=-30, lean=-85, nhp=60, fhp=70, nkn=20, fkn=20, nsh=150, fsh=160, px=-14))],
    "down":     [(1, P(py=-36, lean=-90, nhp=80, fhp=85, nkn=30, fkn=10, nsh=170, fsh=160, px=-16))],
    "getup":    [(8, P(py=-26, lean=-40, nhp=60, nkn=90, fhp=30, fkn=60, nsh=60, fsh=80, px=-10)), (8, P(py=-8, lean=10, nhp=30, nkn=40, px=-4)), (4, P())],
    "launched": [(6, P(lean=-40, head=-20, nhp=30, nkn=40, fhp=20, fkn=60, nsh=110, fsh=140)), (10, P(lean=-70, nhp=50, nkn=30, fhp=40, fkn=60, nsh=150, fsh=160))],
    "thrown":   [(8, P(py=10, lean=-60, nsh=140, fsh=140, nhp=40, fhp=20)), (8, P(py=0, lean=-90, spin=-60, nhp=60, fhp=60, nsh=160, fsh=150))],
    "win":      [(10, P(nsh=170, nel=10, fsh=20, fel=60, py=2, head=8)), (10, P(nsh=175, nel=0, fsh=20, fel=60, py=3, head=10))],
    "jump":     [(2, P(py=-8, nhp=40, nkn=60, fhp=10, fkn=60, lean=10)), (5, P(py=4, nhp=60, nkn=100, fhp=40, fkn=110, nsh=70, nel=70, fsh=50, fel=80, lean=4))],
    "dashf":    [(3, P(py=-4, lean=20, px=4, nhp=40, nkn=30, fhp=-30, fkn=40, nsh=70, fsh=60)), (5, P(py=-2, lean=12))],
    "dashb":    [(3, P(py=4, lean=-10, px=-4, nhp=-10, fhp=20, fkn=40)), (5, P(py=-2, lean=2))],
    "dizzy":    [(12, P(py=-5, lean=-12, head=24, twist=18, nsh=-15, fsh=-10, nel=20, fel=15, nkn=24, fkn=18, px=-2)),
                 (12, P(py=-3, lean=-4, head=16, twist=-16, nsh=-5, fsh=-20, nel=10, fel=25, nkn=14, fkn=28, px=1)),
                 (10, P(py=-1))],
    "ko":       [(1, P(py=-36, lean=-90, nhp=80, fhp=85, nkn=30, fkn=10, nsh=170, fsh=160, px=-16, head=10))],
}
# ---- Fatality victims (every fighter can be killed, so these are shared) ----
# Written as absolute joint angles (every fighter's stance differs) and planted: the
# pelvis drops until the listed joints rest on the floor.  plant "knees" or "body".
V_HANG = dict(nsh=-8, nsr=6, nel=18, fsh=-14, fsr=6, fel=22)     # arms hanging
V_KNEEL = dict(nhp=-2, nkn=96, fhp=-8, fkn=100, nhr=0, fhr=0, nan=-46, fan=-46, twist=0)
V_PRONE = dict(nhp=-86, nkn=8, fhp=-82, fkn=14, nhr=0, fhr=0, nan=-20, fan=-24, twist=0, spin=-8,
               nsh=-82, nsr=10, nel=8, fsh=-76, fsr=10, fel=12)   # arms flat along the sides
VICTIM = {
    # beaten to the knees: the legs give, they drop onto both knees, head down
    "v_kneel": [(5, "knees", dict(V_HANG, lean=2, head=10, nhp=24, nkn=70, fhp=16, fkn=76, nan=-20, fan=-20, rise=10)),
                (5, "knees", dict(V_KNEEL, **V_HANG, lean=6, head=22)),
                (4, "knees", dict(V_KNEEL, **V_HANG, lean=12, head=28))],
    # held on the knees and struck in the face: the head snaps back, then lolls forward
    "v_snap":  [(0, "knees", dict(V_KNEEL, **V_HANG, lean=12, head=28)),
                (2, "knees", dict(V_KNEEL, **dict(V_HANG, fsh=-40, nsh=6), lean=-10, head=-30)),
                (5, "knees", dict(V_KNEEL, **V_HANG, lean=12, head=28))],
    # shot from behind while kneeling: the head jerks forward, then lolls
    "v_jolt":  [(0, "knees", dict(V_KNEEL, **V_HANG, lean=12, head=28)),
                (2, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-24, fsh=-30), lean=24, head=46)),
                (5, "knees", dict(V_KNEEL, **V_HANG, lean=14, head=32))],
    # dead: the last blow drives them face first into the floor, and they lie still
    "v_dead":  [(0, "knees", dict(V_KNEEL, **V_HANG, lean=12, head=28)),
                (3, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-30, fsh=-40), lean=46, head=24)),
                (5, "body", dict(V_PRONE, lean=78, head=6, nhp=-50, nkn=40, fhp=-46, fkn=46, nsh=-50, fsh=-46, rise=3)),
                (4, "body", dict(V_PRONE, lean=92, head=-4))],
}

def victim_keys(ch, name):
    """-> keyframes (dur, delta) for a Fatality victim anim, fitted to this fighter"""
    st = ch["stance"]; floor = min(j[1] for j in fk(ch, st)); out = []
    for dur, plant, absq in VICTIM[name]:
        q = dict(st); q.update({k: v for k, v in absq.items() if k != "rise"})
        J = fk(ch, q)
        low = min(J[i][1] for i in ((11, 14) if plant == "knees" else (0, 1, 2, 3, 5, 8)))
        q["py"] -= low - floor - absq.get("rise", 1.5)
        out.append((dur, delta(ch, q)))
    return out

# Fatality victims whose head is destroyed: the head (and hair) joints are pulled
# down onto the neck in the baked frames, so the head draws as a crushed ruin
CRUSHED = {"v_dead"}

def post_anim(ch, name, J):
    if name not in CRUSHED: return J
    out = []
    for fr in J:
        fr = list(fr); nk = fr[2]
        for j in (3, 16, 17, 18, 19):
            fr[j] = tuple(nk[i] + (fr[j][i] - nk[i]) * 0.18 for i in range(3))
        out.append(fr)
    return out

# a fighter's own versions of the reaction / movement animations (same lengths, so
# the engine's timings hold): ANIMS_BY[name][anim] = keyframes
ANIMS_BY = {}

def anims_for(ch):
    a = dict(ANIMS)
    for k in VICTIM: a[k] = victim_keys(ch, k)
    for k, v in ANIMS_BY.get(key(ch), {}).items():
        assert k in ANIMS, k
        assert k in LOOPING or sum(d for d, _ in v) == sum(d for d, _ in ANIMS[k]), (key(ch), k)
        a[k] = v
    return a

# ------------------------------------------------------------------ pose solving (authoring aid)
def _search(f, x, steps, lo, hi, iters=6):
    """coordinate descent over a few angles: f(x) -> error"""
    x = list(x); best = f(x)
    for it in range(iters):
        for i in range(len(x)):
            st = steps[i] / (2 ** it)
            for _ in range(40):
                moved = False
                for d in (st, -st):
                    y = list(x); y[i] = min(hi[i], max(lo[i], y[i] + d)); e = f(y)
                    if e < best - 1e-6: x, best, moved = y, e, True; break
                if not moved: break
    return x, best

def solve_arm(ch, p, side, target, bend=None, elbow=None):
    """pose p (absolute) with one arm moved so its hand reaches target (x, y[, z]) in the
    fighter's side view; bend = preferred elbow angle (soft), elbow = where the elbow
    should be (x, y), to pick the arm's shape.  -> new absolute pose"""
    sh, sr, el, hj = ("nsh", "nsr", "nel", 6) if side == "n" else ("fsh", "fsr", "fel", 9)
    tz = target[2] if len(target) > 2 else None
    def err(v):
        q = dict(p); q[sh], q[sr], q[el] = v
        Jq = fk(ch, q); h = Jq[hj]
        e = (h[0] - target[0]) ** 2 + (h[1] - target[1]) ** 2
        if elbow is not None: e += 0.5 * ((Jq[hj - 1][0] - elbow[0]) ** 2 + (Jq[hj - 1][1] - elbow[1]) ** 2)
        if tz is not None: e += 0.3 * (h[2] - tz) ** 2
        if bend is not None: e += 0.002 * (v[2] - bend) ** 2
        return e
    v, _ = _search(err, [p[sh], p[sr], p[el]], [20, 20, 20], [-80, -40, 0], [200, 90, 155])
    q = dict(p); q[sh], q[sr], q[el] = v
    return q

def solve_leg(ch, p, side, target, bend=None):
    """pose p with one leg moved so its ankle reaches target (x, y[, z])"""
    hp, hr, kn, fj = ("nhp", "nhr", "nkn", 12) if side == "n" else ("fhp", "fhr", "fkn", 15)
    tz = target[2] if len(target) > 2 else None
    def err(v):
        q = dict(p); q[hp], q[hr], q[kn] = v
        f = fk(ch, q)[fj]
        e = (f[0] - target[0]) ** 2 + (f[1] - target[1]) ** 2
        if tz is not None: e += 0.3 * (f[2] - tz) ** 2
        if bend is not None: e += 0.002 * (v[2] - bend) ** 2
        return e
    v, _ = _search(err, [p[hp], p[hr], p[kn]], [20, 10, 20], [-90, -30, 0], [150, 60, 150])
    q = dict(p); q[hp], q[hr], q[kn] = v
    return q

def delta(ch, q):
    """absolute pose -> keyframe delta from the fighter's stance"""
    st = ch["stance"]
    return {k: q[k] - st[k] for k in POSE_KEYS if abs(q[k] - st[k]) > 1e-6}

def expand(ch, keys, loop=False):
    """keyframes (dur, delta) from the stance -> list of poses at 30 fps (eased).
    A first key of length 0 sets where the animation starts from (getting up starts
    lying down), instead of the stance."""
    st = ch["stance"]
    frames = []
    prev = dict(st)
    for dur, d in keys:
        tgt = add(st, d)
        if dur == 0: prev = tgt; continue
        for i in range(1, int(dur) + 1):
            t = i / dur
            t = t * t * (3 - 2 * t)
            frames.append(mix(prev, tgt, t))
        prev = tgt
    return frames

def ground(ch, p, J, lag):
    """keep a pose on top of the floor (the level of the standing feet).  Lying on
    the back, legs that hang through it swing up at the hip first, so the body
    still rests flat; anything left below the floor lifts the whole pose."""
    floor = min(j[1] for j in fk(ch, ch["stance"]))
    if p["lean"] < -45:
        p = dict(p)
        body = min(J[i][1] for i in range(10))          # pelvis, torso, head, arms
        rest = max(0, floor - body)
        for hip, knee in (("nhp", 11), ("fhp", 14)):
            for _ in range(60):
                if min(J[knee][1], J[knee + 1][1]) + rest >= floor: break
                p[hip] += 2
                J = fk(ch, p, lag)
    # a toe pointed into the floor stays on it (the heel rises instead of the body)
    J = list(J)
    for ank, toe in ((12, 20), (15, 21)):
        a, t = J[ank], J[toe]
        if t[1] < floor <= a[1]:
            dx, dz = t[0] - a[0], t[2] - a[2]
            L = math.sqrt((t[0] - a[0]) ** 2 + (t[1] - a[1]) ** 2 + dz ** 2)
            dy = floor - a[1]
            h = math.sqrt(max(0.0, L * L - dy * dy)); k = h / (math.hypot(dx, dz) or 1)
            J[toe] = (a[0] + dx * k, floor, a[2] + dz * k)
    low = min(j[1] for j in J) - floor
    return [(j[0], j[1] - low, j[2]) for j in J] if low < 0 else J

def bake(ch, poses):
    """poses -> joints per frame, with a simple trailing lag for hair / scarves"""
    out = []
    lag = (0, 0, 0)
    prevhead = None
    for p in poses:
        J = fk(ch, p, lag)
        # side view: nothing may sink through the floor
        J = ground(ch, p, J, lag)
        if prevhead is not None:
            vel = (J[3][0] - prevhead[0], J[3][1] - prevhead[1], J[3][2] - prevhead[2])
            lag = v_add(v_mul(lag, 0.6), v_mul(vel, -1.2))
        prevhead = J[3]
        out.append(J)
    return out

SCALE = 0.6     # design units -> floor texels (fighters ~48 texels tall)
def q(v):   # design units -> int8 half-texels
    return max(-127, min(127, int(round(v * 2 * SCALE))))

# ------------------------------------------------------------------ preview
def preview(ch, J, balls, cols, img, ox, oy, scale=2.2, yaw=25):
    pts = []
    for (a, b, t, r, m) in balls:
        pa, pb = J[a], J[b]
        p = (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t, pa[2] + (pb[2] - pa[2]) * t)
        p = rot_y(p, yaw)
        pts.append((p[2] * -1, p, r, m))        # depth: larger z (toward viewer) drawn last
    d = ImageDraw.Draw(img)
    for _, p, r, m in sorted(pts, key=lambda e: -e[1][2] if False else e[1][2]):
        x, y = ox + p[0] * scale, oy - p[1] * scale
        rr = r * scale
        c = cols[m]
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=tuple(int(k * 0.55) for k in c))
        d.ellipse([x - rr * 0.85, y - rr * 0.92, x + rr * 0.7, y + rr * 0.7], fill=c)
        d.ellipse([x - rr * 0.5, y - rr * 0.6, x - rr * 0.05, y - rr * 0.15], fill=tuple(min(255, int(k * 1.25 + 30)) for k in c))

# ------------------------------------------------------------------ emit

# ------------------------------------------------------------------ finishers
# On the match-deciding KO the loser is left dizzy at a sliver of health ("FINISH THEM!").
# Enter the fighter's code (stick directions are toward / away / down, then a button)
# in close range and the finisher plays itself out.  Script steps:
#   ("anim", name, ticks)  play a move / base anim (the move's strike frame lands a hit)
#   ("wait", t) ("dim", level, t) ("launch", vy, push) ("jump", vy, drift) ("slow", t)
#   ("name",) ("orbit", speed) ("final", vy, push)  -- final: the victim flies off, K.O.
FIN_TOK = {"F": 1, "B": 2, "D": 3, "Y": 4, "X": 5, "Bk": 6, "A": 7, "L": 8}
FIN_ARROW = {"F": "->", "B": "<-", "D": "Down", "Y": "Y", "X": "X", "Bk": "B", "A": "A", "L": "L"}
def flurry(names, t, n):
    return [("anim", names[i % len(names)], t) for i in range(n)]
INTRO = [("name",), ("orbit", 1), ("dim", 7, 50), ("anim", "win", 34)]
FINISHERS = {
  "KAZE":   dict(title="THOUSAND FISTS", seq="B F F X", steps=INTRO +
             flurry(["jab", "reverse"], 9, 10) + [("anim", "lunge", 16), ("anim", "uppercut", 16), ("launch", 1700, 200),
             ("jump", 1500, 30), ("wait", 12), ("anim", "jkick", 14), ("slow", 60), ("dim", 4, 30), ("final", 600, 2600)]),
  "LIN":    dict(title="DRAGON TEMPEST", seq="D D F A", steps=INTRO +
             flurry(["palm", "palm2"], 7, 12) + [("anim", "crescent", 14), ("anim", "tornado", 18), ("anim", "uppercut", 16),
             ("launch", 1700, 200), ("jump", 1500, 30), ("wait", 12), ("anim", "jkick", 14), ("slow", 60), ("dim", 4, 30), ("final", 500, 2600)]),
  "BRUTUS": dict(title="TITAN BOMB", seq="F B F L", steps=INTRO +
             flurry(["forearm", "headbutt"], 12, 6) + [("anim", "clothes", 18), ("anim", "uppercut", 16), ("launch", 2000, 100),
             ("jump", 1800, 20), ("wait", 16), ("anim", "jpunch", 14), ("slow", 70), ("dim", 3, 40), ("final", 100, 2800)]),
  "VALKA":  dict(title="VALHALLA FALLS", seq="D B D X", steps=INTRO +
             flurry(["hammer", "hammer2"], 9, 8) + [("anim", "backfist", 16), ("anim", "knee", 14), ("anim", "flyknee", 18),
             ("launch", 1800, 200), ("jump", 1600, 30), ("wait", 12), ("anim", "jkick", 14), ("slow", 60), ("dim", 4, 30), ("final", 300, 2700)]),
  # FATALITY: TEN COUNT.  Drops them to their knees, takes a fistful of the back of
  # the head and beats the face in with the brass knuckles, then one overhand caves
  # the skull and drives the body into the floor.  He shakes the blood off over it.
  "JACK":   dict(title="TEN COUNT", seq="F F F Y", steps=[("name",), ("dim", 7, 60), ("vanim", "v_kneel"),
             ("pose", "fat_grab", 26), ("vhit", "v_snap")] + flurry(["fat_pound"], 18, 5) + flurry(["fat_pound"], 14, 5) +
             [("wait", 10), ("fanim", "fat_final", 56, 12), ("dim", 4, 90), ("pose", "fat_win", 70), ("ko",)]),
  "LUNA":   dict(title="CARNAVAL STORM", seq="B D F A", steps=INTRO +
             flurry(["martelo", "armada"], 13, 6) + [("anim", "meialua", 20), ("anim", "meialua", 20), ("anim", "ponteira", 16),
             ("launch", 1700, 200), ("jump", 1500, 30), ("wait", 12), ("anim", "jkick", 14), ("slow", 60), ("dim", 4, 30), ("final", 600, 2600)]),
}
FIN_OPS = {"anim": 1, "wait": 2, "dim": 3, "launch": 4, "jump": 5, "slow": 6, "name": 7, "final": 8, "orbit": 9,
           # Fatalities: ("vanim", base anim) victim plays it; ("vhit", base anim) the victim's
           # reaction to blows (held in place, blood from the face); ("pose", name, t) an anim
           # with no blow; ("fanim", name, t) the killing blow; ("ko",) the body stays down
           "vanim": 10, "vhit": 11, "pose": 12, "fanim": 13, "ko": 14,
           # ("vturn",) the victim turns its back; ("gunon",) the scripted blows are gunshots
           "vturn": 15, "gunon": 16}

def fin_seq_words(ch):
    toks = []
    for t in FINISHERS[key(ch)]["seq"].split():
        toks.append(FIN_TOK["Bk" if t == "Bk" else t])
    assert len(toks) == 4
    hi = (toks[0] << 8) | toks[1]; lo = (toks[2] << 8) | toks[3]
    return lo, hi

def fin_legend(ch):
    return " ".join(FIN_ARROW[t] for t in FINISHERS[key(ch)]["seq"].split())

def fin_script(ch, base, ms):
    out = []
    names = {m["name"]: i for i, m in enumerate(ms)}
    for st in FINISHERS[key(ch)]["steps"]:
        op = FIN_OPS[st[0]]
        if st[0] in ("vanim", "vhit"):
            out += [op, (list(ANIMS.keys()) + list(VICTIM.keys())).index(st[1]), 0, 0]
        elif st[0] in ("anim", "pose", "fanim"):
            nm, t = st[1], st[2]
            if st[0] == "pose":
                if nm in names: out += [op, base + names[nm], 255, t]
                else: out += [op, (list(ANIMS.keys()) + list(VICTIM.keys())).index(nm), 255, t]
            elif nm in names:
                mv = ms[names[nm]]; kk = move_keys(ch, mv)
                a0 = active_window(ch, kk, mv["hj"])[0] if mv["lvl"] != 9 else kk[0][0]
                if len(st) > 3: a0 = st[3]          # the script says which frame the blow lands on
                t = max(t, (a0 + 1) * 2 + 1)
                out += [op, base + names[nm], a0, t]
            else:
                out += [op, (list(ANIMS.keys()) + list(VICTIM.keys())).index(nm), 255, t]
        elif st[0] in ("launch", "jump", "final"):
            out += [op, st[1] // 16, (st[2] // 16 if st[0] != "jump" else st[2]) & 0xFF, 0]
        elif st[0] in ("vturn", "gunon"):
            out += [op, 0, 0, 0]
        elif st[0] in ("wait", "slow", "orbit"):
            out += [op, st[1], 0, 0]
        elif st[0] == "dim":
            out += [op, st[1], st[2], 0]
        else:
            out += [op, 0, 0, 0]
    return out + [0, 0, 0, 0]

LOOPING = {"idle", "walkf", "walkb", "sidestep", "win", "dizzy"}   # (v_*: held on the last frame)
BTN = {"Y": 1, "X": 2, "B": 3, "A": 4, "L": 5}
DIRC = {"": 0, "f": 1, "b": 2, "d": 3, "j": 4}
BTNPAD = {"Y": "PAD_Y", "X": "PAD_X", "B": "PAD_B", "A": "PAD_A", "L": "PAD_L"}
DIRPAD = {"": "0", "f": "PAD_RIGHT", "b": "PAD_LEFT", "d": "PAD_DOWN"}
MAXMOVES = 32
MVF_CANCEL = 1       # move flag: a connecting hit may cancel into this move
MVF_SHOT = 2         # move flag: a sidearm shot (muzzle flash and bang when it fires)

def move_table(ch):
    """-> list of (button, dir, from-move or 255, move) input entries; chains first"""
    ms = moves_for(ch)
    ids = {m["name"]: i for i, m in enumerate(ms)}
    chains, plain = [], []
    for i, m in enumerate(ms):
        for inp in m["inputs"]:
            if ">" in inp:
                fr, bt = inp.split(">")
                chains.append((BTN[bt], 0, ids[fr], i))
            else:
                plain.append((BTN[inp[-1]], DIRC[inp[:-1]], 255, i))
    return chains + plain

def legend_inputs(m, ms):
    lab = {x["name"]: x["label"].title() for x in ms}
    nice = {"f": "->", "b": "<-", "d": "Down+", "j": "Air "}
    out = []
    for inp in m["inputs"]:
        if ">" in inp:
            fr, bt = inp.split(">"); out.append("after %s: %s" % (lab[fr], bt))
        else:
            d = inp[:-1]; out.append((nice[d] if d else "") + inp[-1])
    return out

class Packer:
    """hands out 32 KB ROM banks for fighter data (banks 32-63 of the 2 MB cart)"""
    FIRST_BANK, END_BANK = 32, 64
    def __init__(self): self.bank, self.used = self.FIRST_BANK, 0
    def place(self, size):
        """-> assembler line selecting a bank with room for `size` bytes in one piece"""
        assert size <= 0x8000, size
        if self.used + size > 0x8000: self.bank, self.used = self.bank + 1, 0
        assert self.bank < self.END_BANK, "fighter data no longer fits in the ROM"
        self.used += size
        return '.segment "BANK%d"' % self.bank

def roster_tables():
    """the per-fighter pointer tables the game indexes by character number"""
    n = len(ROSTER)
    labels = ["ch%d" % i for i in range(n)]
    out = ['.segment "RODATA"']
    def table(name, lines):
        out.append(".export %s" % name)
        out.append("%s:" % name)
        out.extend("    " + l for l in lines)
    table("palTab", [".faraddr %s_pal" % c for c in labels])
    table("ballListTab", [".faraddr %s_balls" % c for c in labels])
    for tab, suffix in (("moveTab", "move"), ("segTab", "segs"), ("partTab", "parts"), ("shapeTab", "shapes")):
        table(tab, [".faraddr %s_%s\n    .byte 0" % (c, suffix) for c in labels])
    out.append(".export animTabLo, animTabBk")
    for i, c in enumerate(labels):
        lo, bk = ("animTabLo:", "animTabBk:") if i == 0 else ("", "")
        out.append("%s .word .loword(%s_anim)" % (lo, c))
        out.append("%s .byte ^%s_anim, 0" % (bk, c))
    for tab, suffix in (("inTab", "inputs"), ("aiTab", "ai"), ("aiChTab", "aichain"), ("finTab", "fin"), ("finNameTab", "finName")):
        table(tab, [".word .loword(%s_%s)" % (c, suffix) for c in labels])
    seqs = [fin_seq_words(c) for c in ROSTER]
    table("finLoTab", [".word %d" % lo for lo, hi in seqs])
    table("finHiTab", [".word %d" % hi for lo, hi in seqs])
    table("finSeqTab", [".byte %d, %d, %d, %d" % (hi >> 8, hi & 255, lo >> 8, lo & 255) for lo, hi in seqs])
    table("styleTab", [".word .loword(%s_caption)" % c for c in labels])
    table("radTab", [".byte %d" % ch.get("radius", 18) for ch in ROSTER])   # body radius: how close two fighters stand
    for c, ch in zip(labels, ROSTER):
        out.append('%s_caption: .byte "%s", 0' % (c, ch["caption"]))
    return out

# fighters authored to the sculpted standard bring their own animation sets
import anim_jack
ANIMS_BY["JACK"], MOVESETS["JACK"], _ = anim_jack.build(sys.modules[__name__])
import anim_vera
ANIMS_BY["VERA"], MOVESETS["VERA"], _ = anim_vera.build(sys.modules[__name__])
# FATALITY: EXECUTION.  She spins them round and stamps the back of a knee so they kneel
# with their back to her, draws, and empties the magazine into the back of the head;
# the last round puts them face down.  She lowers the pistol, holsters it, stands over them.
_shots = [("anim", "fat_shot", t, 0) for t in (16, 13, 11, 10, 10)]
FINISHERS["VERA"] = dict(title="EXECUTION", seq="B F B Y", steps=[("name",), ("dim", 7, 60),
                     ("pose", "fat_grab", 24), ("vturn",), ("pose", "fat_kick", 12), ("vanim", "v_kneel"), ("wait", 16),
                     ("pose", "fat_draw", 30), ("vhit", "v_jolt"), ("gunon",)] + _shots +
                     [("wait", 6), ("fanim", "fat_shot", 30, 0), ("dim", 4, 90), ("pose", "fat_win", 90), ("ko",)])
for _ms in MOVESETS.values():
    _names = [m["name"] for m in _ms]
    assert len(set(_names)) == len(_names) and len(_ms) <= 32
    for _m in _ms:
        for _i in _m["inputs"]:
            if ">" in _i: assert _i.split(">")[0] in _names, _i

# development only: ROSTER_PAD=<n> fills the roster up to n with copies, to test
# that the game copes with a larger cast
for _i in range(len(ROSTER), int(os.environ.get("ROSTER_PAD", "0"))):
    _c = dict(ROSTER[_i % 6]); _c["model"] = _c["name"]; _c["name"] = "TEST%02d" % (_i + 1)
    ROSTER.append(_c)

def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)
    asm = ['; generated by tools/fighters.py', '.include "consts.inc"', '.include "regs.inc"']
    sheet = Image.new("RGB", (len(ROSTER) * 150, 2 * 240), (30, 26, 40))
    base = list(ANIMS.keys()) + list(VICTIM.keys())
    assert 6 <= len(ROSTER) <= 32
    consts = {"NJOINT": NJ, "JBASE": NJ * 2, "NFIGHTER": len(ROSTER), "LADDER_LEN": min(5, len(ROSTER) - 1), "NBASEANIM": len(base),
              "MAXMOVES": MAXMOVES, "MVF_CANCEL": MVF_CANCEL, "MVF_SHOT": MVF_SHOT,
              "FRAMESZ": FRAMESZ}
    for i, n in enumerate(base): consts["AN_" + n.upper()] = i
    banks = Packer()
    legend = ["# Move lists", "", "Controls: D-pad moves; Up jumps (Up+toward / Up+away jump in / out);",
              "Down crouches; R guards;",
              "double-tap toward / away dashes in / backdashes.  Y punch, X power punch,",
              "B kick, A power kick, L throw.  'after Jab: X' = press X while the jab is",
              "still out to chain into the next hit of the string.", "",
              "Combos: when a hit connects, ANY ground move can cancel into any other",
              "(each move up to 3 times per combo), so mix strings and cancels for long",
              "combos.  Damage grows with every hit: single hits are weak, big combos",
              "are devastating.  Knockdowns only happen as combo enders (5+ hits),",
              "launchers (4+ hits), sweeps, throws, or when the target is in the air.",
              "COMBO BREAKER: press L while being hit (3rd hit onward), once per round.", "",
              "FINISHERS: when the KO would decide the match, the loser is left dizzy at a",
              "sliver of health for 5 seconds (FINISH THEM!).  Get close and enter your",
              "fighter's finisher code (one press each, in order, quickly) for a cinematic",
              "finishing move.  Any normal hit just knocks them out.", ""]
    for ci, ch in enumerate(ROSTER):
        name = "ch%d" % ci
        ms = moves_for(ch)
        assert len(ms) <= MAXMOVES
        frames = bytearray()
        atab = []                       # (offset into the frame file, frame count)
        def add_anim(J):
            atab.append((len(frames), len(J)))
            for fr in J:
                for (x, y, z) in fr: frames.extend((q(x) & 0xFF, q(y) & 0xFF, q(z) & 0xFF))
                for b in hurt_boxes(ch, fr): frames.extend(v & 0xFF for v in b)
        an_ch = anims_for(ch)
        for an in base: add_anim(post_anim(ch, an, bake(ch, expand(ch, an_ch[an]))))
        base_size = len(frames)
        rec = []
        for mi, mv in enumerate(ms):
            kk = move_keys(ch, mv)
            J = bake(ch, expand(ch, kk))
            add_anim(J)
            total = sum(d for d, _ in kk)
            if mv["lvl"] == 9:
                a0s = kk[0][0]; a1s = a0s + 2
            else:
                a0s, a1s = active_window(ch, kk, mv["hj"])
            air = is_air(mv)
            rec.append((len(base) + mi, a0s, a1s, mv["lvl"], min(60, int(mv["dmg"] * ch["power"])), mv["react"],
                        1 if air else 0, mv["adv"] & 0xFF, mv["step"], mv["hj"] * 3, total,
                    (MVF_CANCEL if mv["lvl"] != 9 and not air else 0) | (MVF_SHOT if mv.get("shot") else 0))
                       + tuple(v & 0xFF for v in hit_box(mv, J, a0s, a1s, air)))
        open(os.path.join(OUT, name + "_frames.bin"), "wb").write(frames)
        # each animation sits whole inside one bank; different ones may be in different banks
        for ai, (off, n) in enumerate(atab):
            size = n * FRAMESZ
            asm.append(banks.place(size))
            asm.append('%s_a%d: .incbin "%s_frames.bin", %d, %d' % (name, ai, name, off, size))
        import model as _M
        blob, table = _M.export(ch, sys.modules[__name__])
        segs = base_segs(ch["body"], ch["mats"])
        balls = build_balls(ch)
        # everything else about the fighter goes together in one piece
        asm.append(banks.place(2 + len(blob) + 1 + 10 * len(table) + 5 * len(segs) + 4 * len(atab)
                               + 1 + 5 * len(balls) + 64 + len(rec) * len(rec[0])))
        asm.append('.export %s_shapes, %s_parts, %s_anim, %s_balls, %s_pal, %s_move, %s_segs' % ((name,) * 7))
        asm.append('%s_shapes: .word %d' % (name, len(blob)))
        for i in range(0, len(blob), 24):
            asm.append('    .byte ' + ", ".join(str(b) for b in blob[i:i + 24]))
        asm.append('%s_parts: .byte %d' % (name, len(table)))
        for (a, b, side, bn, bf, on, of) in table:
            asm.append('    .byte %d, %d, %d, %d, %d, 0' % (a * 2, b * 2, side, bn & 0xFF, bf & 0xFF))
            asm.append('    .word %d, %d' % (on, of))
        asm.append('%s_segs:' % name)
        for (a, b, wa, wb, m) in segs:
            asm.append('    .byte %d, %d, %d, %d, %d' % (a * 2, b * 2, int(wa * 4 * SCALE), int(wb * 4 * SCALE), m))
        # anim table: frame data address (lo word), frame count, bank
        asm.append('%s_anim:' % name)
        for ai, (off, n) in enumerate(atab):
            asm.append('    .word .loword(%s_a%d)\n    .byte %d, ^%s_a%d' % (name, ai, n, name, ai))
        asm.append('%s_nballs: .byte %d' % (name, len(balls)))
        asm.append('%s_balls:' % name)
        for (a, b, t, r, m) in balls:
            asm.append('    .byte %d, %d, %d, %d, %d' % (a * 2, b * 2, min(255, int(t * 256)), int(r * 4 * SCALE), m))
        p1, p2 = palettes(ch)
        asm.append('%s_pal: .word %s' % (name, ", ".join(str(c) for c in p1 + p2)))
        # moves: anim, active start/end, level, damage, reaction, air flag, block adv, step, hit joint*3, total,
        # flags, hitbox x0, x1, y0, y1
        asm.append('%s_move:' % name)
        for r in rec: asm.append('    .byte ' + ", ".join(str(v) for v in r))
        # inputs / CPU tables (bank 0)
        asm.append('.segment "RODATA"')
        asm.append('.export %s_inputs, %s_ai, %s_aichain' % (name, name, name))
        asm.append('%s_inputs:' % name)
        tab = move_table(ch)
        for e in tab: asm.append('    .byte %d, %d, %d, %d' % e)
        asm.append('    .byte 0, 0, 0, 0')
        ground = [(m, inp) for m in ms for inp in m["inputs"] if ">" not in inp and not inp.startswith("j")]
        pool = [ground[i % len(ground)] for i in range(16)]
        asm.append('%s_ai: .word ' % name + ", ".join("%s|%s" % (BTNPAD[inp[-1]], DIRPAD[inp[:-1]]) for _, inp in pool))
        chainbtn = []
        for i in range(MAXMOVES):
            c = [e for e in tab if e[2] == i]
            chainbtn.append(["0", "PAD_Y", "PAD_X", "PAD_B", "PAD_A", "PAD_L"][c[0][0]] if c else "0")
        asm.append('%s_aichain: .word ' % name + ", ".join(chainbtn))
        # finisher: script, title, input code
        asm.append('.export %s_fin, %s_finName' % (name, name))
        asm.append('%s_fin: .byte ' % name + ", ".join(str(b) for b in fin_script(ch, len(base), ms)))
        asm.append('%s_finName: .byte "%s", 0' % (name, FINISHERS[key(ch)]["title"]))
        # legend
        legend.append("## %s - %s" % (ch["name"], ch.get("styleName", "")))
        legend.append("")
        legend.append("| Move | Input | Hits | Notes |")
        legend.append("|---|---|---|---|")
        for m in [m for m in ms if m["inputs"]]:
            note = {0: "", 1: "knockdown as a combo ender (5+ hits)", 2: "launcher in combos (4+ hits)", 3: "knockdown"}[m["react"]]
            if m["lvl"] == 9: note = "throw (unblockable, close)"
            legend.append("| %s | %s | %s | %s |" % (m["label"].title(), " / ".join(legend_inputs(m, ms)),
                          {0: "high", 1: "mid", 2: "low", 9: "throw"}[m["lvl"]], note))
        legend.append("| **FINISHER: %s** | %s | - | only on a dizzy opponent, close range |" % (FINISHERS[key(ch)]["title"].title(), fin_legend(ch)))
        legend.append("")
        # preview: stance + a kick (ball model, base colours)
        cols = [c[1] if isinstance(c[0], (tuple, list)) else c for c in ch["colors"]]
        J = fk(ch, ch["stance"])
        preview(ch, J, balls, cols, sheet, ci * 150 + 75, 200)
        kk = expand(ch, move_keys(ch, ms[3]))
        J2 = bake(ch, kk)[min(len(kk) - 1, 8)]
        preview(ch, J2, balls, cols, sheet, ci * 150 + 75, 440)
        ImageDraw.Draw(sheet).text((ci * 150 + 50, 8), ch["name"] + (" (M)" if ch["male"] else " (F)"), fill=(255, 255, 255))
        print("%-7s base %5d  moves %5d  (%d moves, %d input entries)" % (ch["name"], base_size, len(frames) - base_size, len(ms), len(tab)))
    sheet.save(os.path.join(PREV, "roster.png"))
    asm.append('.segment "RODATA"\n.export fighterNames, animLoop')
    asm.append('fighterNames: ' + "\n".join('    .byte "%-7s"' % c["name"] for c in ROSTER))
    asm.append('animLoop: .byte ' + ", ".join("1" if n in LOOPING else "0" for n in base))
    asm.append('.export ballCount\nballCount: .byte ' + ", ".join(str(len(build_balls(c))) for c in ROSTER))
    asm.append('.export segCount\nsegCount: .byte ' + ", ".join(str(len(base_segs(c["body"], c["mats"]))) for c in ROSTER))
    asm.extend(roster_tables())
    print("fighter data: banks %d-%d" % (banks.FIRST_BANK, banks.bank))
    open(os.path.join(OUT, "fighters.s"), "w").write("\n".join(asm) + "\n")
    open(os.path.join(OUT, "movelist.md"), "w").write("\n".join(legend) + "\n")
    with open(os.path.join(OUT, "fighters.inc"), "w") as f:
        for k, v in consts.items(): f.write("%s = %d\n" % (k, v))

if __name__ == "__main__":
    main()

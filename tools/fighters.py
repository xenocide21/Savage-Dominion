#!/usr/bin/env python3
"""Fighter definitions for Savage Dominion (ball-jointed 3D skeletons).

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
             "gun", "gunrot",           # sidearm: 0 in the thigh holster .. 1 in the near (rear) hand
             "gunrot2",                 # twin weapons: the far hand's grip (gunrot is the near hand's)
             "chain", "cape"]                # Kato's kusarigama: how far the weight is out past its rest length;
                                        # Vark's tail: its swing (degrees) from trailing behind him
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
    if ch.get("tail"):                  # a tail on joints 16 (its middle) and 17 (its tip): it trails back and
        L1, L2, a0 = ch["tail"]         # down from the pelvis at a0 degrees, swung by p["chain"] (+ up and over)
        a1 = math.radians(a0 + p.get("chain", 0.0) + p["lean"] * 0.5)
        a2 = math.radians(a0 + p.get("chain", 0.0) * 1.35 + p["lean"] * 0.5 - 18)
        base = v_add(J[0], S((-math.cos(math.radians(a0)) * 3.0, 2.0, 0.0)))
        J[16] = v_add(base, S((-math.cos(a1) * L1, math.sin(a1) * L1, 2.0)))
        J[17] = v_add(J[16], S((-math.cos(a2) * L2, math.sin(a2) * L2, 3.0)))
        J[17] = v_add(J[17], v_mul(hairlag, 1.0))
    # hair / accessory points: offsets in head (or chest) space + a little lag
    for i, (anchor, off) in enumerate(ch["extra"]):
        o = rot_y(rot_z(off, p["lean"] + (p["head"] if anchor == 3 else 0)), p["twist"])
        J[16 + i] = v_add(v_add(J[anchor], S(o)), v_mul(hairlag, 0.6 + 0.4 * i))
    for i in range(len(ch["extra"]), 4):
        if ch.get("tail") and i < 2: continue
        J[16 + i] = J[3]
    if ch.get("style", {}).get("hair") in ("vbraid", "vtail"):     # the braid's or ponytail's end hangs with gravity
        L = math.sqrt(sum((J[17][i] - J[16][i]) ** 2 for i in range(3))) or 1.0
        d = tuple((J[17][i] - J[16][i]) / L for i in range(3))
        d = (d[0] * 0.45, d[1] * 0.45 - 0.55, d[2] * 0.45)
        n = math.sqrt(sum(c * c for c in d)) or 1.0
        e = v_add(J[16], v_mul(d, L / n))
        floor = min(J[12][1], J[15][1]) - B.get("ankle", 3.0) + 1.0
        J[17] = (e[0], max(e[1], floor), e[2])
    if ch.get("style", {}).get("hair") == "cape":      # THE SOVEREIGN's cape: 16 at the upper back, 17 its hem,
        a = math.radians(min(62.0, p.get("cape", 0.0)))   # hanging straight down at 0, raised out behind him as
        L = ch["cape"]                                 # "cape" goes up (90: straight out behind - it floats)
        sp = math.radians(p["spin"])
        d = (-math.sin(a) * L, -math.cos(a) * L)
        J[17] = (J[16][0] + d[0] * math.cos(sp), J[16][1] + d[1], J[16][2] - d[0] * math.sin(sp))
        floor = min(J[12][1], J[15][1]) - B.get("ankle", 3.0) + 2.0
        J[17] = (J[17][0], max(J[17][1], floor), J[17][2])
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
    if G.get("kusari"):
        # Kato's kusarigama: the kama is part of the near forearm (it rides in the fist); the
        # chain runs from the near fist to the far fist and on to the weight.  18 is the
        # weight, out from the far hand at p["gunrot"] degrees from the far forearm in the
        # side view (+ clockwise facing +x), G["rest"] + p["chain"] units away; 19 is the
        # weight's far end, G["weight"] units on in the same direction (a fixed-length bone,
        # so the weight keeps its size however long the chain runs)
        el, hn = J[8], J[9]
        fx, fy = hn[0] - el[0], hn[1] - el[1]; fl = math.hypot(fx, fy)
        if fl < 1e-6: fx, fy, fl = 1.0, 0.0, 1.0
        fx, fy = fx / fl, fy / fl
        r = math.radians(p.get("gunrot", 0.0))
        dx, dy = fx * math.cos(r) + fy * math.sin(r), fy * math.cos(r) - fx * math.sin(r)
        L = G["rest"] + max(0.0, p.get("chain", 0.0))
        z = min(hn[2], J[6][2]) - 1.0                       # (behind the near arm: the near fist's kama stays in front)
        w0 = (hn[0] + dx * L, hn[1] + dy * L, z)
        return w0, (w0[0] + dx * G["weight"], w0[1] + dy * G["weight"], z)
    if G.get("staff"):
        # THE SOVEREIGN's scepter in the near (rear) fist: 18 its butt, 19 its head (the trident).
        # p["gunrot"] is a WORLD angle in the side view: 0 upright, 90 pointing straight forward.
        hn = J[6]
        r = math.radians(p.get("gunrot", 0.0))
        sp = math.radians(p["spin"])
        d3 = (math.sin(r) * math.cos(sp), math.cos(r), -math.sin(r) * math.sin(sp))
        up, dn = G["len"] * (1.0 - G["grip"]), G["len"] * G["grip"]
        z = hn[2] + 1.0
        return ((hn[0] - d3[0] * dn, hn[1] - d3[1] * dn, z - d3[2] * dn),      # 18 the butt,
                (hn[0] + d3[0] * up, hn[1] + d3[1] * up, z + d3[2] * up))      # 19 the head (shots flash at 19)
    if G.get("flail"):
        # Malachi's executioner's flail, in the far (lead) fist: the haft and chain run from the
        # fist to 18 (where the chain meets the head), the iron head on 18 -> 19 (a fixed-length
        # bone, G["head"]).  Unlike the kusari, p["gunrot"] is a WORLD angle in the side view so
        # the head hangs with gravity: 0 straight down, 90 straight out in front (facing +x),
        # 180 straight overhead, -90 straight back.  G["rest"] + p["chain"] units of haft and chain.
        hn = J[9]
        r = math.radians(p.get("gunrot", 0.0))
        dx, dy = math.sin(r), -math.cos(r)
        sp = math.radians(p["spin"])                     # (a spin turns the swing with the body)
        L = G["rest"] + max(-G["rest"] + 4.0, p.get("chain", 0.0))
        z = hn[2] + 2.0
        d3 = (dx * math.cos(sp), dy, -dx * math.sin(sp))
        h0 = (hn[0] + d3[0] * L, hn[1] + d3[1] * L, z + d3[2] * L)
        e = G["head"] * 1.3                              # (19 sits past the head's tip: the render box takes it all in)
        return h0, (h0[0] + d3[0] * e, h0[1] + d3[1] * e, h0[2] + d3[2] * e)
    if G.get("blades"):
        # Vark's bone blades: one out of each forearm past the fist (18 the near one's tip, 19
        # the far one's), p["gun"] of their full length (0: drawn back in, a zero-length bone,
        # not drawn), each at p["gunrot"] / p["gunrot2"] degrees from its forearm as in "twin"
        g = max(0.0, min(1.0, p.get("gun", 0.0)))
        out = []
        for el, hn, key in ((J[5], J[6], "gunrot"), (J[8], J[9], "gunrot2")):
            if g <= 0.0 or abs(p.get(key, 0.0)) >= 160.0: out.append(hn); continue   # (turned right back: that one stays in)
            fx, fy = hn[0] - el[0], hn[1] - el[1]; fl = math.hypot(fx, fy)
            if fl < 1e-6: fx, fy, fl = 1.0, 0.0, 1.0
            fx, fy = fx / fl, fy / fl
            r = math.radians(p.get(key, 0.0))
            dx, dy = fx * math.cos(r) + fy * math.sin(r), fy * math.cos(r) - fx * math.sin(r)
            L = G["barrel"] * g
            out.append((hn[0] + dx * L, hn[1] + dy * L, max(hn[2], el[2]) + 2.0))
        return out[0], out[1]
    if G.get("twin"):
        # a weapon in each fist (Akari's sai): 18 is the near one's tip, 19 the far one's,
        # their bones running from the hand (6, 9).  Each leaves the fist at p["gunrot"] /
        # p["gunrot2"] degrees from its forearm in the side view (+ clockwise facing +x):
        # 0 held forward, out past the knuckles; 180 reversed, lying back along the forearm.
        # The tips sit toward the camera of the arm, so the blade is drawn over it.
        out = []
        for el, hn, key in ((J[5], J[6], "gunrot"), (J[8], J[9], "gunrot2")):
            fx, fy = hn[0] - el[0], hn[1] - el[1]; fl = math.hypot(fx, fy)
            if fl < 1e-6: fx, fy, fl = 1.0, 0.0, 1.0
            fx, fy = fx / fl, fy / fl
            r = math.radians(p.get(key, 0.0))
            dx, dy = fx * math.cos(r) + fy * math.sin(r), fy * math.cos(r) - fx * math.sin(r)
            L = G["barrel"]
            out.append((hn[0] + dx * L, hn[1] + dy * L, max(hn[2], el[2]) + 3.0))
        return out[0], out[1]
    if G.get("summon"):
        # a weapon summoned out of thin air: in the near hand while p["gun"] > 0, along the
        # forearm (rotated by p["gunrot"] degrees in the side view); otherwise both joints
        # sit on the hand, and a part on a zero-length bone is not drawn (render.s)
        g = p.get("gun", 0.0)
        hn = J[6]
        if g <= 0.0: return hn, hn
        el = J[5]; fd = unit(el, hn)
        fd = (fd[0], fd[1], 0.0); n_ = math.hypot(fd[0], fd[1]) or 1.0
        fd = (fd[0] / n_, fd[1] / n_, 0.0)       # kept in the side view: never foreshortened
        a = math.radians(p.get("gunrot", 0.0))
        fd = (fd[0] * math.cos(a) - fd[1] * math.sin(a), fd[0] * math.sin(a) + fd[1] * math.cos(a), fd[2])
        ag = v_add(hn, v_mul(fd, G["grip"]))
        return ag, v_add(ag, v_mul(fd, G["barrel"]))
    if G.get("belt"):
        # an axe through the back of the belt: head up at (u, v) in the torso's side-view
        # frame, the haft hanging at `angle` from straight down (toward the back); in hand
        # the haft leaves the fist at "rot" degrees from the forearm (+ p["gunrot"]), the
        # fist `grip` from the end of the haft (negative: haft below the fist)
        u_, v_, out, ang = G["belt"]
        P0, P1 = J[0], J[1]
        ux, uy = P1[0] - P0[0], P1[1] - P0[1]; ul = math.hypot(ux, uy) or 1.0
        ux, uy = ux / ul, uy / ul
        nx, ny = uy, -ux
        hd_ = (P0[0] + ux * v_ + nx * u_, P0[1] + uy * v_ + ny * u_, P0[2] + out)
        a = math.radians(ang)
        dx, dy = -nx * math.sin(a) - ux * math.cos(a), -ny * math.sin(a) - uy * math.cos(a)
        hend = (hd_[0] + dx * G["barrel"], hd_[1] + dy * G["barrel"], hd_[2])
        el, hn = J[5], J[6]
        if G.get("wrist"):                 # p["gunrot"]: the haft's angle from the forearm in the side view (+ clockwise, facing +x)
            fx, fy = hn[0] - el[0], hn[1] - el[1]; fl = math.hypot(fx, fy)
            if fl < 1e-6: fx, fy, fl = 1.0, 0.0, 1.0
            fx, fy = fx / fl, fy / fl
            r = math.radians(p.get("gunrot", 0.0))
            fd = (fx * math.cos(r) + fy * math.sin(r), fy * math.cos(r) - fx * math.sin(r), 0.0)
            hn = (hn[0], hn[1], min(hn[2], el[2]) - 1.5)     # the fist closes over the haft: it passes behind
        elif G.get("absolute"):            # the haft's angle in the side view: p["gunrot"] degrees from straight up, + forward
            r = math.radians(p.get("gunrot", 0.0))
            fd = (math.sin(r), math.cos(r), 0.0)
        else:
            fd = unit(el, hn)
            r = math.radians(G.get("rot", 0.0) + p.get("gunrot", 0.0))
            fd = (fd[0] * math.cos(r) - fd[1] * math.sin(r), fd[0] * math.sin(r) + fd[1] * math.cos(r), fd[2])
        ag = v_add(hn, v_mul(fd, G["grip"]))
        am = v_add(ag, v_mul(fd, G["barrel"]))
        g = max(0.0, min(1.0, p.get("gun", 0.0)))
        mixv = lambda a, b: tuple(a[i] + (b[i] - a[i]) * g for i in range(3))
        return mixv(hend, ag), mixv(hd_, am)
    if G.get("sheath"):
        # a sword in a scabbard on the belt: the mouth at (u forward, v up) in the torso's own
        # side-view frame (as the cut-outs are drawn), the blade pointing back and down at
        # `angle` below the torso's horizontal, so it follows the hips through every pose
        u_, v_, out, ang = G["sheath"]
        P0, P1 = J[0], J[1]
        ux, uy = P1[0] - P0[0], P1[1] - P0[1]; ul = math.hypot(ux, uy) or 1.0
        ux, uy = ux / ul, uy / ul
        nx, ny = uy, -ux                                   # the cut-out's front
        hg = (P0[0] + ux * v_ + nx * u_, P0[1] + uy * v_ + ny * u_, P0[2] + out)
        a = math.radians(ang)
        dx, dy = -nx * math.cos(a) - ux * math.sin(a), -ny * math.cos(a) - uy * math.sin(a)
        hm = (hg[0] + dx * G["barrel"], hg[1] + dy * G["barrel"], hg[2])
    else:
        hip, kne = J[10], J[11]
        td = unit(hip, kne)
        hg = v_add(v_add(hip, v_mul(td, G["holster_t"] * ch["body"]["leg"])), (-G["holster_back"], 0.0, G["holster_out"]))
        hm = v_add(hg, v_mul(td, G.get("hbarrel", G["barrel"])))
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

# JACK MERCER - "Wrecking Ball", heavyweight boxer (the reference fighter): bladed 3/4 stance, lead
# (far) hand out front, rear (near) hand at the chin.
fighter(name="JACK", music=dict(theme="jack", intro="jack_intro", win="jack_win"), info=dict(full="JACK MERCER", origin="DETROIT, USA", style="DIRTY BOXING", weapon="BRASS KNUCKLES",
        bio="THROWN OUT OF BOXING. NOW HE FIGHTS DIRTY."),
        caption="BOXING", styleName="Boxing", mats=dict(top=0, hip=2, thigh=0, shin=0, feet=2, uarm=0, farm=0, hand=3), male=True,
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
        stance=pose(py=-6, spin=-40, twist=-10, lean=18, head=-8, fsh=85, fel=70, fsr=10, nsh=30, nel=70, nsr=20,
                    nhp=-12, nkn=10, fhp=22, fkn=32, nan=6),
        speed=1.0, power=1.12, weight=1.0)     # heavy: a touch slower, hits harder

# LUNA REYES - THE TEMPEST: capoeira.  Long legs, short torso, a high crown ponytail of
# locs; hot-pink halter top and headwrap, flared white skirt with a pink hem over crimson
# briefs, crimson capoeira cord, white hand and ankle wraps, bare feet; a straight-razor
# navalha folded under a strap on the near thigh (gun joints 18-19, see gun_joints)
fighter(name="LUNA", music=dict(theme="luna", intro="luna_intro", win="luna_win"), info=dict(full="LUNA REYES", origin="BAHIA, BRAZIL", style="CAPOEIRA", weapon="NAVALHA RAZOR",
        bio="THE TEMPEST. A RAZOR HIDES IN EVERY SPIN."),
        caption="CAPOEIRA", styleName="Capoeira", mats=dict(top=3, hip=2, thigh=0, shin=0, feet=0, uarm=0, farm=0, hand=2), male=False,
        body=dict(leg=24.2, ankle=2.4, footl=7.0, torso=21.0, neck=5.0, headr=6.8, shw=8.2, hipw=6.0, uarm=13.0, farm=11.6, chestr=8.2, headsz=7.0, hipr=8.0, waist=5.0),
        colors=[((86, 44, 28), (146, 88, 58), (198, 136, 96)),         # skin: deep warm brown
                ((16, 10, 12), (44, 30, 30), (92, 66, 60)),            # hair: near-black locs
                ((164, 160, 180), (236, 234, 246), (255, 255, 255)),   # skirt, waistband, wraps: white
                ((168, 16, 46), (234, 66, 138), (255, 164, 204))],     # top, headwrap, hem: hot pink; briefs, cord, lips, razor: crimson
        extra=[(3, (-5.6, 8.8, 0.0)), (3, (-13.0, 1.0, 0.0)), (0, (0, 0, 0)), (0, (0, 0, 0))],   # crown knot, the locs' end, then the navalha (overwritten)
        gun=dict(holster_t=0.52, holster_back=-1.6, holster_out=-1.5, grip=1.4, barrel=16.0, hbarrel=0.6),
        style=dict(hair="vtail", acc="sash"),
        radius=18,
        stance=pose(py=-9, spin=-36, twist=-8, lean=13, head=-6, fsh=62, fel=92, fsr=8, nsh=-12, nel=52, nsr=10, nhp=40, nkn=44, fhp=-26, fkn=34, nhr=6, fhr=6),
        speed=1.1, power=0.9, weight=0.9)

# NALIN SORAYA - THE EIGHT LIMBS: Muay Thai, an aggressive mid-range pressure fighter.  Compact
# and powerful; upright square stance, hands high and elbows wide, lead heel up.  Hair in a tight
# bun under a red mongkhon (headband ring, its tail sticking out behind), red pra jiad on both
# upper arms, black sports top and wide black Thai shorts with a gold waistband and side panels,
# white hand wraps under reinforced forearm guards (banded steel, always worn: her weapon)
fighter(name="NALIN", music=dict(theme="nalin", intro="nalin_intro", win="nalin_win"), info=dict(full="NALIN SORAYA", origin="BANGKOK", style="MUAY THAI", weapon="FOREARM GUARDS",
        bio="THE EIGHT LIMBS. STEEL ON BOTH FOREARMS."),
        caption="MUAY THAI", styleName="Muay Thai", mats=dict(top=2, hip=2, thigh=0, shin=0, feet=0, uarm=0, farm=2, hand=2), male=False,
        body=dict(leg=22.4, ankle=2.6, footl=7.2, torso=21.4, neck=4.6, headr=7.0, shw=9.6, hipw=6.4, uarm=13.8, farm=12.6, chestr=9.0, headsz=7.2, hipr=8.4, waist=5.8),
        colors=[((132, 80, 50), (194, 136, 94), (232, 182, 136)),       # skin: warm olive tan
                ((18, 12, 12), (44, 32, 30), (190, 28, 36)),           # hair: black (the light shade is the red of the mongkhon and pra jiad)
                ((18, 16, 22), (44, 40, 50), (150, 150, 166)),         # top, shorts: black; the light shade is the steel of the guards
                ((140, 92, 18), (226, 170, 46), (255, 226, 130))],     # waistband, panels, guard bands: gold
        alt=[((132, 80, 50), (194, 136, 94), (232, 182, 136)),
             ((18, 12, 12), (44, 32, 30), (36, 90, 210)),              # mirror match: blue mongkhon
             ((150, 18, 26), (206, 36, 44), (250, 120, 110)),          # ... red kit
             ((140, 92, 18), (226, 170, 46), (255, 226, 130))],
        extra=[],
        style=dict(hair="none", acc="mongkhon"),
        radius=19,
        stance=pose(py=-4, spin=-30, twist=-6, lean=4, head=-6, fsh=60, fel=107, fsr=4, nsh=18, nel=108, nsr=49,
                    nhp=-12, nkn=12, fhp=16, fkn=22, nan=0, fan=26),
        speed=1.0, power=1.05, weight=0.95)

# 7 VERA VOLKOVA - THE RED WOLF: combat Sambo soldier.  Auburn braid, charcoal fitted
# top, olive tactical trousers with knee pads, black boots and fingerless gloves, a red
# armband, and a P226-style sidearm in a thigh holster (gun joints 18-19, see gun_joints)
fighter(name="VERA", music=dict(theme="vera", intro="vera_intro", win="vera_win"), info=dict(full="VERA VOLKOVA", origin="MOSCOW, RUSSIA", style="COMBAT SAMBO", weapon="P226 SIDEARM",
        bio="THE RED WOLF. A SOLDIER WHO NEVER MISSES."),
        caption="SAMBO", styleName="Combat Sambo", mats=dict(top=2, hip=3, thigh=3, shin=3, feet=2, uarm=0, farm=0, hand=2), male=False,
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

# MIN-JAE PARK - THE LAST LESSON: Taekwondo and Korean Gumdo.  Lean and long-legged, a
# kicker's hips; side-on and light on his feet, lead hand loose at chest height, rear hand
# guarding the body.  White dobok jacket with a black-trimmed collar crossed into a V,
# deep navy trousers, black belt with a red-and-blue insignia, red wrist wraps, white
# training shoes, short dark hair.  His sword - a Joseon hwando with a ring guard and a
# red tassel on the pommel - rides in a black scabbard on the near hip (gun joints 18-19,
# drawn in the rear hand; see gun_joints, "sheath")
fighter(name="MIN-JAE", music=dict(theme="minjae", intro="minjae_intro", win="minjae_win"), info=dict(full="MIN-JAE PARK", origin="SEOUL, KOREA", style="TAEKWONDO/GUMDO", weapon="HWANDO SWORD",
        bio="THE LAST LESSON|KICKS FIRST,|THEN THE SWORD."),
        caption="TAEKWONDO", styleName="Taekwondo", mats=dict(top=2, hip=3, thigh=3, shin=3, feet=2, uarm=2, farm=2, hand=0), male=True,
        body=dict(leg=24.0, ankle=2.8, footl=7.4, torso=23.0, neck=4.8, headr=7.4, shw=10.4, hipw=6.4, uarm=14.2, farm=12.8, chestr=10.0, headsz=7.8, hipr=8.4, waist=6.4),
        colors=[((150, 98, 70), (214, 164, 124), (244, 206, 168)),     # skin: light warm
                ((14, 12, 14), (34, 30, 34), (176, 30, 40)),           # hair and belt: black (the light shade is the red of the wraps, insignia and tassel)
                ((150, 152, 170), (226, 228, 236), (255, 255, 255)),   # dobok jacket, shoes; the dark shade doubles as blade steel
                ((14, 20, 46), (30, 42, 88), (70, 104, 176))],         # trousers: deep navy (the light shade is the blue accent)
        alt=[((150, 98, 70), (214, 164, 124), (244, 206, 168)),
             ((14, 12, 14), (34, 30, 34), (30, 120, 200)),             # mirror match: blue wraps and tassel
             ((22, 22, 30), (54, 54, 66), (128, 130, 150)),            # ... black jacket
             ((110, 16, 24), (170, 32, 40), (232, 96, 96))],           # ... and deep red trousers
        extra=[(3, (0.0, 0.0, 0.0)), (3, (0.0, 0.0, 0.0)), (0, (0, 0, 0)), (0, (0, 0, 0))],
        gun=dict(sheath=(7.0, 3.6, 7.0, 32.0), grip=1.2, barrel=27.0),
        style=dict(hair="none", acc="sword"),
        radius=19,
        stance=pose(py=-5, spin=-48, twist=-6, lean=6, head=-6, fsh=58, fel=78, fsr=6, nsh=24, nel=96, nsr=26,
                    nhp=-16, nkn=14, fhp=20, fkn=22, nan=4, fan=10),
        speed=1.1, power=0.95, weight=0.9)


# DIEGO SANTOS - pro wrestling heavyweight: the biggest frame in the game, a gut over
# the belt, shirtless; black lucha mask with gold trim over the whole face; heavyweight
# championship belt (gold centre plate with a star, side plates); black leather
# bracers on both forearms over bare fists; black leather trunks, knee pads, tall
# wrestling boots; tribal sleeve on the near arm.  His steel chair is never carried:
# it is summoned into his hands for the moves that use it (gun joints 18-19,
# gun_joints "summon": both joints on the hand = not drawn)
fighter(name="DIEGO", music=dict(theme="diego", intro="diego_intro", win="diego_win"), info=dict(full="DIEGO SANTOS", origin="MEXICO CITY", style="PRO WRESTLING", weapon="STEEL CHAIR",
        bio="A RING VETERAN. THE CHAIR IS ALWAYS NEAR."),
        caption="WRESTLING", styleName="Pro Wrestling", mats=dict(top=0, hip=2, thigh=0, shin=2, feet=2, uarm=0, farm=2, hand=0), male=True,
        body=dict(leg=23.5, ankle=3.3, footl=9.2, torso=29, neck=3.6, headr=9.0, shw=15.2, hipw=8.4, uarm=16.5, farm=14.5, chestr=15, headsz=9.2),
        colors=[((112, 64, 42), (178, 116, 80), (222, 164, 120)),     # skin: brown
                ((20, 20, 30), (46, 42, 58), (112, 70, 50)),           # tattoo ink (the light shade doubles as deep skin shadow)
                ((18, 16, 22), (46, 44, 56), (108, 106, 128)),         # mask, trunks, bracers, boots, chair: black leather / steel
                ((120, 80, 16), (212, 164, 40), (252, 230, 124))],     # belt plates, mask trim: gold
        alt=[((112, 64, 42), (178, 116, 80), (222, 164, 120)),
             ((20, 20, 30), (46, 42, 58), (112, 70, 50)),
             ((96, 12, 20), (172, 30, 36), (236, 96, 84)),             # mirror match: red mask and leathers
             ((104, 106, 122), (184, 188, 200), (246, 246, 250))],     # ... and a silver belt
        extra=[(0, (0, 0, 0)), (0, (0, 0, 0)), (0, (0, 0, 0)), (0, (0, 0, 0))],
        gun=dict(summon=True, grip=1.0, barrel=40.0),
        style=dict(hair="none", acc="none"),
        radius=27,              # the widest body in the game
        stance=pose(py=-8, spin=-40, twist=-8, lean=17, head=-4, fsh=58, fsr=40, fel=26, nsh=36, nsr=32, nel=39,
                    nhp=-16, nkn=16, fhp=26, fkn=36, nan=6),   # hunched, wide, both hands open and low: ready to tie up
        speed=0.86, power=1.24, weight=1.35)   # slow, hits hardest, hard to move

# BJORN HALVORSEN - The Berserker: Viking brawling.  As heavy as Diego but built as a
# fighting man rather than a ring heavyweight: huge shoulders and traps, a hard torso;
# long unkempt red-brown hair and a great beard, a scarred, snarling face; a wolf-fur
# mantle over the shoulders, a leather strap across the chest, a heavy belt, leather
# bracers studded with iron, wool trousers wrapped at the shins, fur-topped boots.  His
# bearded battle axe hangs from the back of his belt, head up, until he takes it in hand
# (gun joints 18-19, gun_joints "belt").
fighter(name="BJORN", music=dict(theme="bjorn", intro="bjorn_intro", win="bjorn_win"),
        info=dict(full="BJORN HALVORSEN", origin="BERGEN, NORWAY", style="VIKING BRAWLING", weapon="BEARDED AXE",
                  bio="THE BERSERKER. PAIN ONLY MAKES HIM WORSE."),
        caption="BERSERKER", styleName="Viking Brawling", mats=dict(top=0, hip=3, thigh=3, shin=3, feet=2, uarm=0, farm=2, hand=0), male=True,
        body=dict(leg=23.5, ankle=3.3, footl=9.4, torso=29, neck=4.0, headr=9.0, shw=15.8, hipw=7.8, uarm=16.5, farm=14.5, chestr=15, headsz=9.2),
        colors=[((120, 72, 54), (196, 140, 108), (236, 188, 152)),    # skin: fair, weathered
                ((62, 24, 14), (124, 54, 28), (180, 92, 50)),         # hair and beard: red-brown
                ((40, 24, 16), (90, 58, 34), (144, 104, 66)),         # leather, the axe's haft
                ((50, 40, 34), (118, 100, 84), (190, 176, 156))],     # wolf fur, wool, iron and the axe head
        alt=[((120, 72, 54), (196, 140, 108), (236, 188, 152)),
             ((30, 26, 24), (64, 58, 52), (110, 100, 90)),            # mirror match: black hair
             ((28, 24, 22), (60, 50, 44), (100, 88, 76)),             # ... dark leather
             ((96, 98, 108), (176, 180, 188), (236, 238, 244))],      # ... and a white wolf pelt
        extra=[(0, (0, 0, 0)), (0, (0, 0, 0)), (0, (0, 0, 0)), (0, (0, 0, 0))],
        gun=dict(belt=(-13.0, 6.0, 8.0, 28.0), grip=-6.0, barrel=36.0, wrist=True),
        style=dict(hair="none", acc="none"),
        radius=27,
        stance=pose(py=-7, spin=-40, twist=-6, lean=16, head=-6, fsh=56, fsr=85, fel=24, nsh=24, nsr=51, nel=82,
                    nhp=-16, nkn=16, fhp=26, fkn=36, nan=6),   # fists up, chin down, ready to walk through anything
        rage=True, hide=212,                  # rages under a third of his HP; takes 83% damage
        speed=0.88, power=1.2, weight=1.4)    # slow, hits very hard, the hardest to move

# AKARI KENJI - THE IRON LOTUS: traditional karate with the sai (kobudo).  Upright and
# exact: a black gi, its jacket crossed in a V, the red belt knotted at the front with its
# tails, hair drawn back into a high knot, bare feet, and a sai in each fist (gun_joints
# "twin": joint 18 the near sai's tip, 19 the far one's)
fighter(name="AKARI", music=dict(theme="akari", intro="akari_intro", win="akari_win"),
        info=dict(full="AKARI KENJI", origin="OSAKA, JAPAN", style="KARATE", weapon="TWIN SAI",
                  bio="THE IRON LOTUS. ONE OPENING IS ALL SHE NEEDS."),
        caption="KARATE", styleName="Karate", mats=dict(top=2, hip=2, thigh=2, shin=2, feet=0, uarm=2, farm=2, hand=0), male=False,
        body=dict(leg=23.0, ankle=2.6, footl=7.2, torso=22.4, neck=4.6, headr=7.0, shw=9.8, hipw=6.4, uarm=13.9, farm=12.6, chestr=9.2, headsz=7.2, hipr=8.4, waist=5.8),
        colors=[((146, 94, 70), (212, 164, 128), (242, 204, 170)),     # skin: light warm
                ((10, 8, 12), (30, 26, 32), (208, 168, 72)),           # hair: black (the light shade is the gold of the stitching)
                ((12, 12, 16), (40, 40, 50), (136, 138, 152)),         # gi: black; the light shade is its sheen and the sai's steel
                ((104, 12, 18), (184, 28, 36), (242, 96, 88))],        # the belt, the sai grips: red
        alt=[((146, 94, 70), (212, 164, 128), (242, 204, 170)),
             ((10, 8, 12), (30, 26, 32), (180, 184, 200)),             # mirror match: silver stitching
             ((150, 150, 164), (222, 222, 230), (255, 255, 255)),      # ... a white gi
             ((104, 12, 18), (184, 28, 36), (242, 96, 88))],
        extra=[],
        gun=dict(twin=True, barrel=15.5),
        style=dict(hair="none", acc="none"),
        radius=19,
        stance=pose(py=-5, spin=-34, twist=-8, lean=2, head=-4, fsh=74, fel=48, fsr=6, nsh=22, nel=112, nsr=36,
                    nhp=-14, nkn=12, fhp=18, fkn=20, nan=0, fan=10,
                    gunrot=170, gunrot2=-12),     # rear sai reversed along the forearm, the lead one pointing at you
        punish=True,                          # +3/8 damage into an opponent recovering from an attack
        tactics=dict(counter="bX", antiair="bA", punish="fX", press=True),   # the CPU's counter-fighter
        speed=1.05, power=1.0, weight=0.9)

# KATO - THE PHANTOM: ninjutsu and the kusarigama.  Lean and low: a black jacket wrapped
# and bound at the waist with a deep red sash, fitted trousers bound at the shins, split-toe
# tabi; a deep red hood over long silver-white hair that spills out at the front and down
# his back, a black mask over his nose and mouth.  The kama rides in his near fist (part of
# the forearm); its chain runs to the far fist and on to the weight (gun_joints "kusari":
# joint 18 the weight, 19 its far end)
fighter(name="KATO", music=dict(theme="kato", intro="kato_intro", win="kato_win"),
        info=dict(full="KATO", origin="IGA, JAPAN", style="NINJUTSU", weapon="KUSARIGAMA",
                  bio="THE PHANTOM.|THE CHAIN STRIKES|FROM THE SHADOWS."),
        caption="NINJUTSU", styleName="Ninjutsu", mats=dict(top=2, hip=2, thigh=2, shin=2, feet=2, uarm=2, farm=2, hand=0), male=True,
        body=dict(leg=24.0, ankle=2.6, footl=7.2, torso=23.0, neck=4.6, headr=7.2, shw=10.0, hipw=6.2, uarm=14.0, farm=12.6, chestr=9.6, headsz=7.6, hipr=8.0, waist=6.0),
        colors=[((138, 96, 78), (204, 160, 130), (236, 200, 170)),     # skin: what little shows (eyes, hands)
                ((112, 116, 134), (192, 196, 212), (244, 246, 252)),   # hair: silver-white
                ((16, 16, 22), (50, 50, 60), (178, 182, 198)),         # cloth: black and charcoal; the light shade is the steel
                ((66, 8, 14), (138, 20, 30), (212, 62, 58))],          # the hood, sash, wraps, the kama's grip: deep red
        alt=[((138, 96, 78), (204, 160, 130), (236, 200, 170)),
             ((18, 16, 22), (46, 42, 50), (96, 92, 104)),              # mirror match: black hair
             ((16, 16, 22), (50, 50, 60), (178, 182, 198)),
             ((14, 36, 70), (30, 74, 140), (92, 146, 210))],           # ... and a deep blue hood
        extra=[],
        gun=dict(kusari=True, rest=9.0, weight=4.4),
        style=dict(hair="none", acc="none"),
        radius=19,
        stance=pose(py=-9, spin=-40, twist=-10, lean=16, head=-8, fsh=48, fel=36, fsr=10, nsh=28, nel=58, nsr=30,
                    nhp=-22, nkn=30, fhp=34, fkn=44, nan=4, fan=14, gunrot=84),   # low: the kama raised before his chin, the weight hanging from the lead hand
        frail=19, evade=5,                    # takes 19/16 damage; his dashes are Shadow Steps (they slip attacks early on)
        tactics=dict(counter="fX", antiair="bA", punish="fA"),   # the CPU: the weight stops a charge, the sky hook takes jumpers
        speed=1.2, power=0.9, weight=0.85)

# VARK - THE APEX PREDATOR: an alien hunter.  Tall and hunched, heavily muscled: teal-green
# hide under charcoal plates of natural armour (shoulders, forearms, shins, a ridge of
# spines down the back), an elongated skull swept back into a spiked crest, a long jaw
# full of teeth, red markings and eyes.  Digitigrade legs on long clawed feet, three
# claws on each hand, a heavy plated tail (joints 16-17, swung by "chain").  A bone blade
# grows out of each forearm past the fist (gun_joints "blades": "gun" 0 drawn in .. 1 out).
fighter(name="VARK", music=dict(theme="vark", intro="vark_intro", win="vark_win"),
        info=dict(full="VARK", origin="UNKNOWN WORLD", style="PRIMAL COMBAT", weapon="BONE BLADES",
                  bio="APEX PREDATOR.|YOU ARE HUNTED.|YOU ARE PREY."),
        caption="PREDATOR", styleName="Primal Combat", mats=dict(top=0, hip=1, thigh=0, shin=1, feet=0, uarm=0, farm=1, hand=0), male=True,
        body=dict(leg=25.5, ankle=4.6, footl=10.5, torso=28.0, neck=6.0, headr=8.4, shw=14.6, hipw=7.4, uarm=17.0, farm=16.0, chestr=14.0, headsz=10.0, hipr=9.0, waist=8.0),
        colors=[((34, 64, 62), (70, 116, 108), (132, 176, 160)),     # hide: deep teal-green
                ((20, 22, 28), (46, 50, 60), (88, 96, 108)),          # armour plates, crest, claws: charcoal
                ((138, 124, 94), (206, 194, 162), (244, 238, 218)),   # bone: the blades, teeth, spines
                ((82, 16, 20), (146, 36, 38), (224, 94, 74))],        # markings, the mouth, the eyes: muted red
        alt=[((44, 34, 58), (90, 70, 110), (146, 122, 164)),         # mirror match: a violet hide
             ((20, 22, 28), (46, 50, 60), (88, 96, 108)),
             ((138, 124, 94), (206, 194, 162), (244, 238, 218)),
             ((16, 66, 74), (30, 130, 140), (120, 220, 220))],        # ... and cyan markings
        extra=[],
        tail=(17.0, 19.0, -34.0),
        gun=dict(blades=True, barrel=17.0),
        style=dict(hair="none", acc="none"),
        radius=24,
        stance=pose(py=-10, spin=-34, twist=-8, lean=30, head=-28, fsh=64, fel=34, fsr=14, nsh=40, nel=56, nsr=24,
                    nhp=-6, nkn=52, fhp=44, fkn=74, nan=18, fan=24, chain=10),   # hunched, coiled, claws out low
        tactics=dict(counter="bA", antiair="bX", punish="fX", press=True),   # the CPU: vanishes from a read attack (Hunter's Ambush), rakes jumpers, lunges into a whiff
        speed=1.08, power=1.12, weight=1.2)

# AEGIS-09, THE MACHINE: a purpose-built combat android.  Almost human at rest - slim, upright,
# elegant, long silver-white hair - and frighteningly mechanical once she moves.  A white
# synthetic shell over black mechanics, red optical sensors, a red core and energy channels;
# heavy forearm housings that project a plasma blade each past the fist (gun_joints "blades",
# like Vark's: "gun" 0 retracted .. 1 out).  Her hair hangs from joints 16-17 (style vtail).
fighter(name="AEGIS-09", hud="AEGIS", music=dict(theme="aegis", intro="aegis_intro", win="aegis_win"),
        info=dict(full="AEGIS-09", origin="PROTOTYPE LAB", style="COMBAT SYSTEM", weapon="PLASMA BLADES",
                  bio="THE MACHINE.|NO LIMITS.|NO MISTAKES."),
        caption="ANDROID", styleName="Mechanical Combat", mats=dict(top=0, hip=0, thigh=0, shin=0, feet=0, uarm=2, farm=0, hand=2), male=False,
        body=dict(leg=24.4, ankle=2.8, footl=7.4, torso=22.0, neck=5.2, headr=7.0, shw=9.0, hipw=6.2, uarm=14.0, farm=13.2, chestr=8.4, headsz=7.4, hipr=8.4, waist=5.4),
        colors=[((140, 140, 150), (216, 216, 222), (252, 252, 255)),   # the white synthetic shell (and her face)
                ((92, 96, 130), (164, 170, 206), (226, 232, 252)),    # silver-white hair, cool and lavender against the white shell
                ((12, 12, 16), (34, 36, 44), (84, 88, 104)),           # the black mechanics: joints, waist, neck, hands
                ((112, 8, 14), (226, 30, 40), (255, 150, 136))],       # red light: optics, core, channels, the plasma blades
        alt=[((40, 42, 50), (78, 82, 94), (138, 144, 160)),            # mirror match: a gunmetal shell
             ((18, 18, 22), (40, 40, 48), (90, 92, 104)),              # ... black hair
             ((12, 12, 16), (34, 36, 44), (84, 88, 104)),
             ((8, 70, 110), (30, 170, 230), (170, 240, 255))],         # ... and cyan light
        extra=[(3, (-5.0, 0.0, -1.0)), (3, (-8.0, -28.0, -1.0)), (0, (0, 0, 0)), (0, (0, 0, 0))],   # the hair: behind the head, its ends down her back
        gun=dict(blades=True, barrel=18.0),
        # System Override (inter.s ovr*): the energy flaring through her - two alternating glows,
        # then the vent after it.  Each (player 1, mirror match), ramps as colors.
        ovrpal=[([((176, 120, 128), (240, 196, 202), (255, 238, 236)), ((120, 92, 120), (196, 160, 190), (246, 222, 236)),
                  ((60, 6, 10), (120, 16, 22), (220, 56, 56)), ((200, 30, 30), (255, 96, 80), (255, 230, 214))],
                 [((60, 70, 90), (98, 120, 150), (160, 200, 230)), ((24, 30, 40), (50, 60, 80), (110, 140, 170)),
                  ((6, 40, 60), (16, 90, 120), (60, 190, 230)), ((30, 170, 220), (110, 230, 255), (220, 252, 255))]),
                ([((190, 110, 116), (250, 182, 186), (255, 232, 228)), ((134, 90, 116), (210, 156, 184), (252, 220, 232)),
                  ((84, 8, 12), (160, 20, 26), (250, 80, 70)), ((240, 60, 50), (255, 140, 120), (255, 250, 240))],
                 [((70, 84, 106), (110, 140, 170), (180, 220, 245)), ((28, 34, 46), (60, 72, 96), (130, 160, 190)),
                  ((8, 56, 80), (20, 120, 160), (90, 220, 250)), ((60, 200, 240), (150, 245, 255), (240, 255, 255))]),
                ([((108, 108, 116), (170, 170, 176), (214, 214, 220)), ((80, 82, 104), (140, 144, 172), (196, 200, 220)),
                  ((12, 12, 16), (34, 36, 44), (84, 88, 104)), ((60, 10, 12), (100, 22, 26), (150, 64, 64))],
                 [((32, 34, 40), (62, 66, 76), (110, 116, 130)), ((16, 16, 20), (36, 36, 44), (80, 82, 94)),
                  ((12, 12, 16), (34, 36, 44), (84, 88, 104)), ((8, 40, 60), (20, 80, 110), (70, 130, 160))])],
        style=dict(hair="vtail", acc="blades"),
        radius=19,
        stance=pose(py=-3, spin=-34, twist=-6, lean=4, head=-2, fsh=72, fel=64, fsr=8, nsh=30, nel=108, nsr=10,
                    nhp=-10, nkn=10, fhp=20, fkn=22, nan=4, gunrot=170, gunrot2=170),   # (the blades in: turned right back)   # upright and still: the lead arm out, the rear guarding the body
        tactics=dict(counter="bB", antiair="bX", punish="fX", press=False),   # the CPU: parries a read attack, uppercuts jumpers, thrusts into a whiff
        speed=1.04, power=1.06, weight=1.1)

# MALACHI - THE HOLLOW: an ancient undead executioner, raised after centuries in the ground.
# The biggest frame in the game, hunched and heavy: a ragged black executioner's hood over a
# skull of grey, dried flesh, green grave-light burning in the sockets.  Rusted iron armour - spiked pauldrons, a
# breastplate, vambraces, greaves - over ash-grey dead flesh, the belly rotted open to the ribs;
# black leather straps, chains bound round his chest, a skirt of leather straps.  The
# executioner's flail rides in his lead (far) fist (gun_joints "flail": 18 where the chain
# meets the head, 19 the head's end), its head hanging below it.
fighter(name="MALACHI", music=dict(theme="malachi", intro="malachi_intro", win="malachi_win"),
        info=dict(full="MALACHI", origin="ANCIENT GREECE", style="PANKRATION", weapon="EXECUTION FLAIL",
                  bio="THE HOLLOW.|THE GRAVE SENT|HIM BACK."),
        caption="UNDEAD", styleName="Brutal Pankration", mats=dict(top=1, hip=2, thigh=2, shin=1, feet=1, uarm=0, farm=1, hand=0), male=True,
        body=dict(leg=25.6, ankle=3.6, footl=10.0, torso=30.0, neck=4.2, headr=8.4, shw=16.4, hipw=8.4, uarm=17.4, farm=15.6, chestr=16.0, headsz=9.6, hipr=9.6, waist=8.6),
        colors=[((56, 62, 58), (116, 122, 108), (180, 180, 158)),     # dead flesh, ash-grey (the light shade is the skull's bone)
                ((40, 30, 28), (96, 70, 52), (172, 136, 96)),         # rusted iron armour
                ((14, 12, 14), (40, 36, 40), (112, 110, 118)),        # the hood, leather, chain, the flail's iron
                ((20, 72, 42), (70, 180, 100), (196, 255, 196))],     # grave-light: the eyes, the cracks, the shockwave
        alt=[((78, 68, 74), (146, 134, 136), (208, 198, 192)),        # mirror match: pale, bloodless flesh
             ((36, 38, 44), (78, 82, 92), (138, 144, 154)),           # ... blackened iron
             ((14, 12, 14), (40, 36, 40), (112, 110, 118)),
             ((60, 20, 90), (140, 60, 200), (226, 170, 255))],        # ... and violet light
        extra=[(0, (0, 0, 0)), (0, (0, 0, 0)), (0, (0, 0, 0)), (0, (0, 0, 0))],
        gun=dict(flail=True, rest=15.0, head=15.0),
        style=dict(hair="none", acc="flail"),
        radius=27,
        stance=pose(py=-7, spin=-40, twist=-8, lean=20, head=-18, fsh=54, fel=30, fsr=16, nsh=20, nel=64, nsr=20,
                    nhp=-14, nkn=16, fhp=28, fkn=34, nan=6, gunrot=4, chain=3),   # hunched, the head hung low; the flail held out in the lead fist, its head hanging, the rear fist low
        hide=216,                             # dead flesh under iron: takes 84% damage
        tactics=dict(counter="bA", antiair="bX", punish="fY", press=True),   # the CPU: headbutts through a read attack (armor), uppercuts jumpers, the wide swing into a whiff
        speed=0.84, power=1.2, weight=1.45)

# THE SOVEREIGN - EMPEROR BEYOND REALITY: the final boss, an interdimensional emperor in a
# humanoid incarnation.  Tall and upright, never hurried.  Ornate black armour with aged-gold
# trim and geometric gold lines, an asymmetric pair of pauldrons (the near one tall and spiked),
# a chest plate set with a magenta dimensional insignia, long armoured tassets; a crown-helm
# of black and gold spikes over an exposed, pale, severe face with glowing magenta eyes; a
# long imperial cape from the shoulders (joints 16-17, style cape: p["cape"] raises it so it
# can float against gravity).  His scepter - a gold trident-headed staff - in the rear (near)
# fist (gun_joints "staff"); the lead hand open, free for telekinesis.
fighter(name="SOVEREIGN", hud="EMPEROR", boss=True, music=dict(theme="sovereign", intro="sovereign_intro", win="sovereign_win"),
        info=dict(full="THE SOVEREIGN", origin="BEYOND REALITY", style="IMPERIAL DOMINION", weapon="THE SCEPTER",
                  bio="EMPEROR BEYOND|REALITY."),
        caption="EMPEROR", styleName="Imperial Dominion", mats=dict(top=2, hip=2, thigh=2, shin=2, feet=2, uarm=2, farm=2, hand=2), male=True,
        body=dict(leg=26.6, ankle=3.0, footl=8.8, torso=27.4, neck=4.8, headr=7.8, shw=12.8, hipw=7.2, uarm=16.4, farm=15.0, chestr=11.6, headsz=8.2, hipr=9.0, waist=7.2),
        colors=[((92, 80, 108), (166, 154, 176), (226, 218, 234)),    # pale, bloodless face (a cold violet cast)
                ((98, 66, 22), (178, 136, 56), (238, 206, 118)),      # aged gold: trim, crown, the scepter
                ((12, 8, 20), (38, 30, 56), (88, 76, 118)),           # black imperial armour, violet-tinted
                ((120, 16, 76), (218, 46, 168), (255, 168, 240))],    # dimensional energy: magenta - violet
        alt=[((92, 80, 108), (166, 154, 176), (226, 218, 234)),
             ((110, 110, 120), (176, 178, 190), (236, 238, 246)),     # mirror: silver
             ((40, 6, 10), (90, 18, 26), (150, 50, 60)),              # ... crimson armour
             ((20, 60, 130), (60, 140, 230), (180, 230, 255))],       # ... blue energy
        # Absolute Dominion (the System Override machinery): two pulsing glows - the armour's light
        # shade turned to dimensional light, the energy white-hot, the face lit violet - and the
        # expiry (the "vent": the power drains out of him, dull and grey for a moment)
        ovrpal=[([((120, 96, 150), (196, 170, 226), (248, 236, 255)), ((140, 96, 40), (220, 170, 80), (255, 232, 150)),
                  ((20, 8, 36), (64, 24, 96), (210, 60, 200)), ((190, 40, 170), (255, 110, 230), (255, 230, 255))],
                 [((100, 100, 130), (170, 170, 200), (236, 236, 255)), ((140, 140, 150), (200, 202, 214), (250, 250, 255)),
                  ((60, 8, 14), (120, 24, 40), (220, 80, 110)), ((40, 100, 200), (110, 180, 255), (220, 245, 255))]),
                ([((140, 110, 176), (214, 186, 240), (255, 246, 255)), ((160, 110, 50), (236, 186, 96), (255, 240, 170)),
                  ((30, 10, 50), (90, 30, 130), (240, 90, 230)), ((230, 70, 200), (255, 150, 240), (255, 250, 255))],
                 [((116, 116, 150), (186, 186, 216), (246, 246, 255)), ((156, 156, 166), (214, 216, 228), (255, 255, 255)),
                  ((80, 10, 20), (150, 30, 50), (240, 110, 140)), ((60, 130, 230), (140, 200, 255), (236, 250, 255))]),
                ([((90, 86, 96), (150, 146, 156), (206, 204, 210)), ((100, 86, 60), (150, 134, 100), (200, 186, 150)),
                  ((12, 10, 16), (34, 30, 42), (70, 64, 84)), ((70, 40, 70), (120, 80, 120), (180, 150, 180))],
                 [((90, 86, 96), (150, 146, 156), (206, 204, 210)), ((100, 100, 108), (150, 150, 160), (200, 200, 210)),
                  ((30, 10, 14), (70, 24, 30), (120, 60, 70)), ((40, 60, 90), (80, 110, 140), (150, 180, 210))])],
        # ... and his boss phases (variants 4, 5): PHASE II, Dominion Unleashed - the armour's
        # light shade a glowing magenta crack-line, the eyes and gems hotter; PHASE III, Beyond
        # Reality - the armour itself breaking into violet light, the face lit, gold burning pale
        ovrpal_phase=[([((104, 86, 124), (176, 160, 196), (240, 230, 255)), ((108, 70, 26), (190, 146, 62), (246, 214, 130)),
                        ((14, 8, 24), (44, 30, 66), (230, 60, 190)), ((150, 24, 110), (240, 70, 200), (255, 210, 250))],
                       [((100, 100, 130), (170, 170, 200), (236, 236, 255)), ((120, 120, 130), (186, 188, 200), (240, 242, 250)),
                        ((44, 6, 10), (96, 20, 30), (200, 70, 110)), ((30, 80, 170), (80, 160, 240), (200, 240, 255))]),
                      ([((130, 100, 160), (206, 176, 236), (255, 244, 255)), ((150, 110, 60), (226, 190, 120), (255, 244, 200)),
                        ((40, 12, 70), (150, 40, 180), (255, 120, 240)), ((220, 60, 190), (255, 150, 240), (255, 255, 255))],
                       [((116, 116, 150), (186, 186, 216), (246, 246, 255)), ((150, 150, 160), (210, 212, 224), (255, 255, 255)),
                        ((90, 10, 30), (180, 40, 70), (250, 130, 160)), ((60, 130, 230), (150, 210, 255), (240, 252, 255))])],
        extra=[(1, (-7.0, 2.0, 0.0)), (1, (-7.0, -60.0, 0.0)), (0, (0, 0, 0)), (0, (0, 0, 0))],   # the cape: 16 at the upper back
        cape=62.0,
        gun=dict(staff=True, len=96.0, grip=0.52),
        style=dict(hair="cape", acc="regal"),
        tactics=dict(counter="dX", antiair="bX", punish="fY", press=False),   # the CPU: Rebuke a read attack, Ascension on jumpers, a Rift Lance into a whiff; never presses
        radius=22,
        stance=pose(py=-2, spin=-30, twist=-4, lean=-2, head=-8, fsh=34, fel=30, fsr=6, nsh=-26, nel=20, nsr=12,
                    nhp=-8, nkn=6, fhp=12, fkn=8, gunrot=-4, cape=6),   # upright, imperial: the lead hand raised and open, the scepter planted at his side
        speed=1.0, power=1.2, weight=1.3)       # the slowest, hits hardest, the hardest to move

# ---------------------------------------------------------------- character select
# The twelve-fighter select grid, in screen order (two rows of six).  Finished fighters
# carry their select-screen text in fighter(info=...); the ones still to be built keep
# theirs here until they get a fighter() entry, and show as locked "coming soon" slots.
PLANNED = {
    "MALACHI": dict(full="MALACHI", origin="ANCIENT GREECE", style="PANKRATION", weapon="EXECUTION FLAIL",
                    bio="AN UNDEAD GLADIATOR. THE ARENA KEPT HIM."),
}
SELECT_GRID = ["JACK", "LUNA", "BJORN", "AKARI", "DIEGO", "NALIN",
               "KATO", "VERA", "VARK", "AEGIS-09", "MIN-JAE", "MALACHI"]
SEL_W, SEL_PX, SEL_LINES = 15, 112, 3   # name: characters (fixed font); other lines: pixels (tools/vwf.py); bio lines

def wrap_bio(text):
    """bio -> at most SEL_LINES lines of variable-width text SEL_PX wide ('|' forces a break)"""
    import vwf
    return vwf.wrap(text, SEL_PX, SEL_LINES)

def select_info():
    """[(grid key, fighter index or None, info)] for the twelve slots"""
    by = {c["name"]: i for i, c in enumerate(ROSTER)}
    out = []
    for k in SELECT_GRID:
        i = by.get(k)
        inf = ROSTER[i]["info"] if i is not None else PLANNED[k]
        import vwf
        assert len(inf["full"]) <= SEL_W, (k, inf["full"])
        for f in ("origin", "style", "weapon"): assert vwf.width(inf[f]) <= SEL_PX, (k, f, inf[f])
        out.append((k, i, inf))
    assert all(c["name"] in SELECT_GRID for c in ROSTER if not c.get("boss")), "every fighter needs a select slot"
    return out

def select_tables():
    """select screen data: slot -> fighter, fighter -> slot, and each slot's text (bank 16)"""
    info = select_info()
    out = ['.segment "RODATA"', ".export selChar, charSlot",
           "selChar: .byte " + ", ".join("$FF" if i is None else str(i) for _, i, _ in info),
           "charSlot: .byte " + ", ".join(str([i for _, i, _ in info].index(n)) if n in [i for _, i, _ in info] else "0" for n in range(len(ROSTER))),
           '.segment "BANK16"', ".export selInfo", "selInfo:"]
    strs = []
    for s, (k, i, inf) in enumerate(info):
        fields = [inf["full"], inf["origin"], inf["style"], inf["weapon"]] + wrap_bio(inf["bio"])
        fields += [""] * (4 + SEL_LINES - len(fields))
        out.append("    .word " + ", ".join(".loword(sel%d_%d)" % (s, f) for f in range(len(fields))))
        strs += ['sel%d_%d: .byte "%s", 0' % (s, f, t) for f, t in enumerate(fields)]
    return out + strs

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
    if a == "blades":                  # AEGIS-09: the plasma blades' tips and her hair's ends, so the
        bl += [(18, 18, 0, 0.1, 3), (19, 19, 0, 0.1, 3), (17, 17, 0, 0.1, 1), (16, 16, 0, 0.1, 1)]   # render box takes them in (radius ~0: not drawn)
    if a == "regal":                   # THE SOVEREIGN: the scepter's ends and the cape's hem, for the render box
        bl += [(18, 18, 0, 0.1, 2), (19, 19, 0, 0.1, 2), (17, 17, 0, 0.1, 2)]
    if a == "flail":                   # MALACHI: the flail's head, so the render box takes it in
        bl += [(18, 19, 0.5, 0.1, 2), (18, 18, 0, 0.1, 2), (19, 19, 0, 0.1, 2)]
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
# Reactions: 0 stagger, 1 knockdown (as a combo ender, 4+ hits), 2 launch (4+ hits),
#   3 knockdown always (sweeps); otherwise a stagger.  Airborne targets always go down.  Hit joints: 3 head, 6/9 hands,
#   8 far elbow, 11 knee, 12/15 feet.
def P(**kw): return kw

GAME_SPEED = 1.32       # MMA pace: every attack / walk cycle plays this much faster

# combo roles (the Killer Instinct structure): any basic strike OPENS a combo; after an opener
# or a linker a plain button is that button's AUTO-DOUBLE (two hits); LINKERS are each fighter's
# multi-hit weapon moves; ENDERS (knockdowns, launchers, sweeps) finish it
KIND_OPEN, KIND_AUTO, KIND_LINK, KIND_END = 0, 1, 2, 3

def M(name, inputs, keys, hj, lvl, dmg, react=0, adv=-4, step=3, label=None, box=None, shot=False, hits=None, kind=None, levels=None,
      joints=None, blade=False, parry=False):
    """box: this move's hitbox (back, front, down, up) around the striking joint,
    in game units, to override the default for its kind (see hit_box).
    hits: for a multi-hit move, the indices of the keyframes where each blow lands (2 or 3).
    kind: combo role (KIND_*); by default enders are the moves that knock down or launch"""
    if kind is None: kind = KIND_END if react in (1, 2, 3) else KIND_OPEN
    return dict(name=name, inputs=inputs.split(), keys=keys, hj=hj, lvl=lvl, dmg=dmg,
                react=react, adv=adv, step=step, label=label or name.upper(), box=box, shot=shot,
                hits=hits, kind=kind, levels=levels, joints=joints, blade=blade, parry=parry)

def double(kv, hit=1, re=3, again=3):
    """-> (keys, hits): an AUTO-DOUBLE made from a single strike: it lands, pulls back to
    the wind-up and lands again, then recovers as the original did"""
    k = list(kv)
    return k[:hit + 1] + [(re, k[hit - 1][1]), (again, k[hit][1])] + k[hit + 1:], [hit, hit + 2]

def AD(btn, kv, hj, lvl, dmg, label, hit=1, **kw):
    """an auto-double move for button btn (Y X B A) from the strike kv"""
    ks, hits = double(kv, hit)
    return M("ad_" + btn.lower(), "a" + btn, ks, hj, lvl, dmg, 0, -2, 2, label, kind=KIND_AUTO, hits=hits, **kw)

def hit_windows(ch, mv, keys):
    """-> [(start, end)] anim frames of each hit: the reach-based active window for a single
    hit, or a short window around each named keyframe of a multi-hit move"""
    if not mv.get("hits"):
        return [active_window(ch, keys, mv["hj"])]
    ends = []; t = 0
    for d, _ in keys:
        t += int(d); ends.append(t - 1)
    return [(max(0, ends[k] - 1), ends[k] + 2) for k in mv["hits"]]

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
    # THE THRONE OF ETERNITY's introduction (src/inter.s throneIntro): only The Sovereign has
    # real ones (tools/anim_sovereign.py); everyone else's are a single standing frame
    "throne_sit":  [(1, P())],
    "throne_rise": [(1, P())],
    "throne_walk": [(1, P())],
    "throne_hand": [(1, P())],
}
# ---- Fatality victims (every fighter can be killed, so these are shared) ----
# Written as absolute joint angles (every fighter's stance differs) and planted: the
# pelvis drops until the listed joints rest on the floor.  plant "knees", "body" or "feet".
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
    # held by the hair on the knees: the head wrenched back, the throat bared
    "v_bare":  [(0, "knees", dict(V_KNEEL, **V_HANG, lean=12, head=28)),
                (3, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-2, fsh=-6), lean=-8, head=-40)),
                (4, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=4, fsh=-2), lean=-6, head=-36))],
    # throat cut: the head held back, then released: they sag and pitch face first, and lie still
    "v_slump": [(0, "knees", dict(V_KNEEL, **V_HANG, lean=-6, head=-36)),
                (10, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-6, fsh=-12), lean=-10, head=-30)),
                (3, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-6, fsh=-12), lean=-6, head=-26)),
                (6, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-30, fsh=-40), lean=40, head=30)),
                (5, "body", dict(V_PRONE, lean=78, head=6, nhp=-50, nkn=40, fhp=-46, fkn=46, nsh=-50, fsh=-46, rise=3)),
                (4, "body", dict(V_PRONE, lean=92, head=-4))],
    # ---- THE LAST LESSON (Min-jae): the beaten fighter is given one last chance.  They gather
    # themselves and raise their arm to strike ...
    "v_rise":  [(0, "feet", dict(V_HANG, lean=18, head=24, twist=0, nhp=20, nkn=34, fhp=24, fkn=36)),
                (12, "feet", dict(V_HANG, lean=4, head=-4, twist=-10, nhp=-14, nkn=14, fhp=18, fkn=20,
                                  fsh=60, fsr=10, fel=80, nsh=150, nsr=10, nel=40)),
                (10, "feet", dict(V_HANG, lean=6, head=2, twist=-10, nhp=-14, nkn=16, fhp=18, fkn=22,
                                  fsh=58, fsr=10, fel=84, nsh=146, nsr=10, nel=44))],
    # ... and throw everything into one desperate charge, the raised arm swinging down
    "v_charge": [(0, "feet", dict(V_HANG, lean=6, head=2, twist=-10, nhp=-14, nkn=16, fhp=18, fkn=22,
                                  fsh=58, fsr=10, fel=84, nsh=146, nsr=10, nel=44)),
                 (4, "feet", dict(V_HANG, lean=-6, head=-6, twist=-24, px=2, nhp=-10, nkn=20, fhp=22, fkn=24,
                                  fsh=40, fsr=10, fel=70, nsh=175, nsr=10, nel=70)),
                 (6, "feet", dict(V_HANG, lean=26, head=4, twist=30, px=8, nhp=-34, nkn=8, fhp=60, fkn=50,
                                  fsh=-20, fsr=10, fel=30, nsh=84, nsr=10, nel=10)),
                 (3, "feet", dict(V_HANG, lean=28, head=6, twist=32, px=3, nhp=-36, nkn=8, fhp=62, fkn=52,
                                  fsh=-24, fsr=10, fel=30, nsh=78, nsr=10, nel=8))],
    # the blow is knocked aside: the arm flies wide and they stumble past their balance
    "v_parried": [(0, "feet", dict(V_HANG, lean=28, head=6, twist=32, px=3, nhp=-36, nkn=8, fhp=62, fkn=52,
                                   fsh=-24, fsr=10, fel=30, nsh=78, nsr=10, nel=8)),
                  (3, "feet", dict(V_HANG, lean=-8, head=-12, twist=-30, px=3, nhp=-24, nkn=14, fhp=44, fkn=40,
                                   fsh=10, fsr=20, fel=40, nsh=150, nsr=60, nel=20)),
                  (6, "feet", dict(V_HANG, lean=4, head=6, twist=-20, px=8, nhp=-20, nkn=18, fhp=36, fkn=36,
                                   fsh=20, fsr=20, fel=50, nsh=132, nsr=50, nel=30))],
    # the thrust to the throat: the head snaps back - and everything stops
    "v_throat": [(0, "feet", dict(V_HANG, lean=-14, head=-34, twist=-14, px=8, nhp=-18, nkn=16, fhp=32, fkn=30,
                                  fsh=40, fsr=10, fel=60, nsh=60, nsr=20, nel=50)),
                 (30, "feet", dict(V_HANG, lean=-14, head=-36, twist=-14, px=8, nhp=-18, nkn=16, fhp=32, fkn=30,
                                   fsh=40, fsr=10, fel=60, nsh=58, nsr=20, nel=52))],
    # the sword comes out: they stagger back a step, try to stay up, the legs go, and they
    # pitch forward onto the floor and lie still
    "v_collapse": [(0, "feet", dict(V_HANG, lean=-14, head=-36, twist=-14, px=8, nhp=-18, nkn=16, fhp=32, fkn=30,
                                    fsh=40, fsr=10, fel=60, nsh=58, nsr=20, nel=52)),
                   (8, "feet", dict(V_HANG, lean=-8, head=-20, twist=-6, px=4, nhp=6, nkn=26, fhp=18, fkn=30,
                                    fsh=20, fel=40, nsh=30, nel=40)),
                   (8, "feet", dict(V_HANG, lean=8, head=14, twist=0, px=3, nhp=24, nkn=64, fhp=20, fkn=70)),
                   (6, "knees", dict(V_KNEEL, **V_HANG, lean=12, head=26, px=3)),
                   (5, "body", dict(V_PRONE, lean=78, head=6, nhp=-50, nkn=40, fhp=-46, fkn=46, nsh=-50, fsh=-46, rise=3, px=3)),
                   (4, "body", dict(V_PRONE, lean=92, head=-4, px=3))],
    "v_dead":  [(0, "knees", dict(V_KNEEL, **V_HANG, lean=12, head=28)),
                (3, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-30, fsh=-40), lean=46, head=24)),
                (5, "body", dict(V_PRONE, lean=78, head=6, nhp=-50, nkn=40, fhp=-46, fkn=46, nsh=-50, fsh=-46, rise=3)),
                (4, "body", dict(V_PRONE, lean=92, head=-4))],
}

# STEEL CHAIR DECAPITATION (Diego): kneeling, the chair goes through the neck.  The body
# jolts, stays up on its knees for a moment while the neck fountains, sags back and goes
# over onto its back.  The head is taken off the body in the baked frames (DECAP).
VICTIM["v_decap"] = [(0, "knees", dict(V_KNEEL, **V_HANG, lean=12, head=28)),
                     (3, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-20, fsh=-26, nel=30, fel=34), lean=2, head=28)),
                     (14, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-14, fsh=-18), lean=-4, head=28)),
                     (8, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=10, fsh=4, nel=30, fel=30), lean=-34, head=28)),
                     (6, "body", dict(V_KNEEL, nsh=60, nsr=10, nel=30, fsh=40, fsr=10, fel=40, lean=-88, head=28,
                                      nhp=40, nkn=120, fhp=36, fkn=124, rise=2)),
                     (4, "body", dict(V_KNEEL, nsh=70, nsr=10, nel=20, fsh=50, fsr=10, fel=30, lean=-92, head=28,
                                      nhp=46, nkn=112, fhp=40, fkn=118, rise=1)),
                     (26, "body", dict(V_KNEEL, nsh=72, nsr=10, nel=20, fsh=52, fsr=10, fel=30, lean=-92, head=28,
                                       nhp=46, nkn=112, fhp=40, fkn=118, rise=1))]

# SKULL SPLITTER (Bjorn): kneeling, the axe comes down through the crown.  The body drops
# an inch under the blow, stays up a long moment with the axe in it, then topples forward
# onto its face.  The head is crushed into the shoulders (CRUSHED).
VICTIM["v_cleave"] = [(0, "knees", dict(V_KNEEL, **V_HANG, lean=12, head=28)),
                      (2, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-20, fsh=-26), lean=18, head=40, rise=-3)),
                      (16, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-14, fsh=-18), lean=16, head=36, rise=-3)),
                      (8, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-40, fsh=-46), lean=50, head=30)),
                      (6, "body", dict(V_PRONE, lean=86, head=10)),
                      (30, "body", dict(V_PRONE, lean=88, head=8))]

# FINAL JUDGMENT (Akari): the Iron Fist folds them in half on their feet ...
VICTIM["v_gut"] = [(0, "feet", dict(V_HANG, lean=4, head=6, twist=-20, px=8, nhp=-20, nkn=18, fhp=36, fkn=36,
                                    fsh=20, fsr=20, fel=50, nsh=132, nsr=50, nel=30)),
                   (2, "feet", dict(V_HANG, lean=40, head=20, twist=-4, px=6, nhp=10, nkn=30, fhp=40, fkn=40,
                                    fsh=40, fsr=10, fel=90, nsh=40, nsr=10, nel=90)),
                   (8, "feet", dict(V_HANG, lean=34, head=16, twist=-4, px=6, nhp=6, nkn=26, fhp=36, fkn=36,
                                    fsh=36, fsr=10, fel=86, nsh=36, nsr=10, nel=86))]
# ... and kneeling, both sai go in above the collarbones: the body jolts up onto them and
# hangs there; when they come out it sags and pitches forward onto its face
VICTIM["v_judged"] = [(0, "knees", dict(V_KNEEL, **V_HANG, lean=12, head=28)),
                      (2, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=20, fsh=14, nel=40, fel=44), lean=-6, head=-20, rise=1)),
                      (30, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=14, fsh=10, nel=36, fel=40), lean=-4, head=-16, rise=1)),
                      (8, "knees", dict(V_KNEEL, **dict(V_HANG, nsh=-30, fsh=-40), lean=40, head=30)),
                      (6, "body", dict(V_PRONE, lean=78, head=6, nhp=-50, nkn=40, fhp=-46, fkn=46, nsh=-50, fsh=-46, rise=3)),
                      (30, "body", dict(V_PRONE, lean=92, head=-4))]

# PHANTOM'S LAST DANCE (Kato): the chain round the throat, both hands clawing at it as
# they are dragged in, staggering; the cuts land on them held like that
VICTIM["v_snared"] = [(0, "feet", dict(lean=6, head=-24, twist=-10, nsh=56, nsr=10, nel=128, fsh=52, fsr=10, fel=132,
                                       nhp=-10, nkn=14, fhp=16, fkn=18)),
                      (3, "feet", dict(lean=26, head=-30, twist=-6, px=4, nsh=62, nsr=10, nel=124, fsh=58, fsr=10, fel=128,
                                       nhp=-34, nkn=10, fhp=40, fkn=30)),
                      (6, "feet", dict(lean=16, head=-20, twist=-10, px=2, nsh=56, nsr=10, nel=128, fsh=52, fsr=10, fel=132,
                                       nhp=-16, nkn=20, fhp=24, fkn=26))]

# THE EXECUTION (Malachi): the flail's head driven through the chest - the body jolts back
# onto it and hangs there, pinned, the head thrown back and the arms flung out ...
VICTIM["v_impaled"] = [(0, "feet", dict(V_HANG, lean=4, head=8, nhp=-12, nkn=14, fhp=20, fkn=18)),
                       (2, "feet", dict(V_HANG, lean=-18, head=-30, twist=-10, px=4, nhp=-18, nkn=16, fhp=30, fkn=28,
                                        fsh=46, fsr=10, fel=50, nsh=60, nsr=20, nel=46)),
                       (28, "feet", dict(V_HANG, lean=-14, head=-36, twist=-14, px=8, nhp=-18, nkn=16, fhp=32, fkn=30,
                                         fsh=40, fsr=10, fel=60, nsh=58, nsr=20, nel=52))]
# ... (wrenched free, they pitch forward onto their face: v_collapse) and the skull crushed
# where they lie: the body jumps under the blow and lies still, the head a ruin (CRUSHED)
VICTIM["v_skull"] = [(0, "body", dict(V_PRONE, lean=92, head=-4, px=3)),
                     (2, "body", dict(V_PRONE, lean=94, head=8, px=3, rise=0.5)),
                     (4, "body", dict(V_PRONE, lean=92, head=10, px=3)),
                     (30, "body", dict(V_PRONE, lean=92, head=10, px=3))]

# BEYOND THE FOURTH WALL (the Sovereign): held up off their feet by the throat, both hands
# clawing at his wrist, the legs kicking - weaker as it goes on ...
def _choke(k, lean, head, kick):
    return dict(lean=lean, head=head, twist=-6, px=6, nsh=60, nsr=12, nel=126, fsh=56, fsr=12, fel=130,
                nhp=10 + kick, nkn=26 + kick, fhp=-4 - kick, fkn=18 + k, nan=-40, fan=-40 + kick, rise=22)
VICTIM["v_choked"] = ([(0, "feet", _choke(0, 6, -26, 0))] +
                      [(6, "feet", _choke(i % 3 * 6, 6 + i % 2 * 4, -28 - i % 2 * 6, (18, -10)[i % 2])) for i in range(12)] +
                      [(10, "feet", _choke(4, 4, -30, (8, -4)[i % 2])) for i in range(8)] +
                      [(30, "feet", _choke(4, 2, -32, 2))])
# ... and hurled at the camera, flailing
VICTIM["v_hurled"] = [(0, "feet", _choke(0, -10, -30, 10)),
                      (4, "feet", dict(lean=-34, head=-40, twist=-20, nsh=110, nsr=30, nel=40, fsh=120, fsr=30, fel=30,
                                       nhp=50, nkn=60, fhp=-30, fkn=40, nan=-30, fan=-30, rise=16)),
                      (8, "feet", dict(lean=-60, head=-30, twist=-40, nsh=150, nsr=40, nel=20, fsh=90, fsr=40, fel=60,
                                       nhp=70, nkn=30, fhp=-50, fkn=70, nan=-30, fan=-30, rise=16))]

def victim_keys(ch, name):
    """-> keyframes (dur, delta) for a Fatality victim anim, fitted to this fighter"""
    st = ch["stance"]; floor = min(j[1] for j in fk(ch, st)); out = []
    for dur, plant, absq in VICTIM[name]:
        q = dict(st); q.update({k: v for k, v in absq.items() if k != "rise"})
        J = fk(ch, q)
        low = min(J[i][1] for i in ((11, 14) if plant == "knees" else (12, 15, 20, 21) if plant == "feet" else (0, 1, 2, 3, 5, 8)))
        q["py"] -= low - floor - absq.get("rise", 0.0 if plant == "feet" else 1.5)
        out.append((dur, delta(ch, q)))
    return out

# Fatality victims whose head is destroyed: the head (and hair) joints are pulled
# down onto the neck in the baked frames, so the head draws as a crushed ruin
CRUSHED = {"v_dead", "v_cleave", "v_skull"}

DECAP = {"v_decap"}

# TERMINATION PROTOCOL (AEGIS-09): cut to pieces where they stand.  The body stays on its
# feet with its arms hanging; one by one the blades take it apart: the near arm off at the
# shoulder, the far arm, then a cut through both hips drops the trunk while the legs stand
# a moment and topple, and last the head comes off the fallen trunk.  Each severed piece is
# a rigid group of joints flung clear (chop_pieces); CHOP gives the frames of the cuts.
VICTIM["v_chop"] = [(0, "feet", dict(V_HANG, lean=6, head=12, nsh=-4, fsh=-10)),
                    (12, "feet", dict(V_HANG, lean=2, head=6, twist=-10, nsh=-4, fsh=-10)),
                    (90, "feet", dict(V_HANG, lean=4, head=10, twist=-6, nsh=-4, fsh=-10))]
CHOP = dict(narm=6, farm=16, trunk=28, head=44)

def decap_head(ch, J):
    """the head (and anything hung on it) leaves the body on the first frame: thrown up
    and back off the neck, spinning; it lands, bounces, and rolls away along the floor
    until it rests.  A rigid motion of the head joints in the victim's own frame."""
    floor = min(j[1] for j in fk(ch, ch["stance"]))
    hr = ch["body"]["headr"]
    hj = [2, 3] + [16 + i for i, (a, _) in enumerate(ch["extra"]) if a == 3] + list(range(16 + len(ch["extra"]), 20))
    hj = [j for j in hj if j < len(J[0]) and not ("gun" in ch and j in (18, 19))]
    c0 = J[0][3]
    rel = {j: tuple(J[0][j][i] - c0[i] for i in range(3)) for j in hj}
    x, y, z = c0; vx, vy = -1.25, 3.4; ang = 0.0; w = -16.0; rest_y = floor + hr * 0.92
    out = []
    for f, fr in enumerate(J):
        if f > 0:
            vy -= 0.5; x += vx; y += vy; ang += w
            if y <= rest_y:
                y = rest_y
                if vy < -1.6: vy = -vy * 0.32; vx *= 0.75; w = math.degrees(vx / hr)
                else: vy = 0.0; vx *= 0.93; w = math.degrees(vx / hr)
        a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
        fr = list(fr)
        for j, (rx, ry, rz) in rel.items():
            fr[j] = (x + rx * ca - ry * sa, y + rx * sa + ry * ca, z + rz)
        out.append(fr)
    return out

def fly_piece(J, joints, f0, vx, vy, w, floor, damp=0.35):
    """joints leave the body at frame f0 as one rigid piece: flung (vx, vy units a frame),
    spinning w degrees a frame, falling, bouncing off the floor and coming to rest"""
    if f0 >= len(J): return J
    c0 = tuple(sum(J[f0][j][i] for j in joints) / len(joints) for i in range(3))
    rel = {j: tuple(J[f0][j][i] - c0[i] for i in range(3)) for j in joints}
    x, y, z = c0; ang = 0.0; rest = False
    out = list(J)
    for f in range(f0, len(J)):
        if f > f0 and not rest:
            vy -= 0.5; x += vx; y += vy; ang += w
        a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
        pts = {j: (x + rx * ca - ry * sa, y + rx * sa + ry * ca, z + rz) for j, (rx, ry, rz) in rel.items()}
        low = min(p[1] for p in pts.values())
        if low < floor:                                  # on the floor: lift it out, bounce, settle
            y += floor - low
            pts = {j: (p[0], p[1] + floor - low, p[2]) for j, p in pts.items()}
            if vy < -1.4: vy = -vy * damp; vx *= 0.6; w *= 0.5
            else: vy = 0.0; vx *= 0.8; w *= 0.6
            if abs(vx) < 0.05 and abs(w) < 0.5: rest = True
        fr = list(out[f])
        for j, p in pts.items(): fr[j] = p
        out[f] = fr
    return out

def chop_pieces(ch, J):
    floor = min(j[1] for j in fk(ch, ch["stance"])) + 1.0
    n_ex = len(ch["extra"])
    head = [2, 3] + [16 + i for i, (a, _) in enumerate(ch["extra"]) if a == 3]
    trunk_x = [j for j in (16, 17) if j not in head]                       # a tail, a sash: they go with the trunk
    weap = [18, 19] if "gun" in ch else []
    C = CHOP
    J = fly_piece(J, [4, 5, 6] + weap, C["narm"], -2.2, 3.4, -24.0, floor)    # the near arm, at the shoulder
    J = fly_piece(J, [7, 8, 9], C["farm"], -2.8, 2.8, 20.0, floor)            # the far arm
    J = fly_piece(J, [0, 1] + head + trunk_x, C["trunk"], -1.5, 1.4, -11.0, floor)  # the trunk drops off the hips, back
    J = fly_piece(J, [10, 11, 12, 20], C["trunk"] + 4, 0.8, 0.4, 9.0, floor)   # the legs stand, then topple
    J = fly_piece(J, [13, 14, 15, 21], C["trunk"] + 7, -0.4, 0.4, -9.0, floor)
    J = fly_piece(J, head, C["head"], -2.6, 3.8, -18.0, floor)                # and the head off the fallen trunk
    return J

def post_anim(ch, name, J):
    if name in DECAP: return decap_head(ch, J)
    if name == "v_chop": return chop_pieces(ch, J)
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

# ---- grapples: the opponent is held through the whole move --------------------------
# A grapple move carries mv["grab"] = dict(vkeys, impacts).  vkeys follow the thrower's
# keys one for one after the grab (his key 0 reaches for them): (pose, anchor), the
# pose the opponent's whole body takes (absolute angles in their own frame, forward =
# toward the thrower; "down" = lying as that fighter lies when knocked down), and where
# they are: ("j", their joint, his joints, dx, dy) = that joint of theirs sits on the
# mean of those joints of his (+ dx forward, dy up), or ("floor", x) = on the floor,
# their root x in front of him.  Every fighter gets a victim anim "g_<move>" fitted to
# its own body, and a table of where its root is, frame by frame (GRAB_TAB), which the
# engine follows (fighter's fX / fY), so the hands stay on the body whatever its size.
GRABS = {}          # victim anim name -> (thrower name, move name)

def grab_names():
    return list(GRABS.keys())

def _down_pose(ch):
    d = ANIMS_BY.get(key(ch), {}).get("down", ANIMS["down"])[-1][1]
    return add(ch["stance"], d)

_GV = {}
def grab_victim(ch, gname):
    """-> (victim keyframes, [(D, H)] per frame in design units, impact frames)"""
    k_ = (ch["name"], gname)
    if k_ not in _GV: _GV[k_] = _grab_victim(ch, gname)
    return _GV[k_]

def _grab_victim(ch, gname):
    att_name, mvname = GRABS[gname]
    att = [c for c in ROSTER if c["name"] == att_name][0]
    mv = [m for m in moves_for(att) if m["name"] == mvname][0]
    kk = move_keys(att, mv)
    JA = bake(att, expand(att, kk))[kk[0][0]:]
    durs = [d for d, _ in kk[1:]]
    st = ch["stance"]
    floor = min(j[1] for j in fk(ch, st))
    qs, ancs = [], []
    for e, anc in mv["grab"]["vkeys"]:
        if e == "down": q = _down_pose(ch)
        else:
            q = dict(st); q.update(e)
            if anc[0] == "floor":          # lying: plant the body
                Jq = fk(ch, q)
                low = min(Jq[i][1] for i in (0, 1, 2, 3, 4, 5, 7, 8))
                q["py"] -= low - floor - 1.5
        qs.append(q); ancs.append(anc)
    # whole turns: each key's angles taken nearest the key before it (a body landing at
    # lean 266 and lying at -94 is the same body: don't spin it round again)
    prevq = st
    for q in qs:
        for k in ("lean", "nhp", "fhp", "nsh", "fsh"):
            while q[k] - prevq[k] > 180: q[k] -= 360
            while q[k] - prevq[k] < -180: q[k] += 360
        prevq = q
    d_start = (att.get("radius", 18) + ch.get("radius", 18)) / (2 * SCALE)
    def ev(anc, f, JV):
        if anc[0] == "start": return d_start, 0.0
        if anc[0] == "floor": return anc[1], 0.0
        _, vj, ajs, dx, dy = anc
        tx = sum(JA[f][a][0] for a in ajs) / len(ajs) + dx
        ty = sum(JA[f][a][1] for a in ajs) / len(ajs) + dy
        return tx + JV[f][vj][0], ty - JV[f][vj][1]
    for pass_ in range(2):
        keys_ = [(d, delta(ch, q)) for d, q in zip(durs, qs)]
        JV = bake(ch, expand(ch, keys_))
        if pass_: break
        f = -1
        for k, d in enumerate(durs):
            f += d
            if ancs[k][0] == "j":
                _, H = ev(ancs[k], f, JV)
                if H < 0: qs[k]["py"] += H
    DH = []; f = 0; prev = ("start",)
    for k, d in enumerate(durs):
        for i in range(1, d + 1):
            t = i / d; t = t * t * (3 - 2 * t)
            D0, H0 = ev(prev, f, JV); D1, H1 = ev(ancs[k], f, JV)
            DH.append((D0 + (D1 - D0) * t, max(0.0, H0 + (H1 - H0) * t)))
            f += 1
        prev = ancs[k]
    ends = []; t = 0
    for d in durs: t += d; ends.append(t - 1)
    imp = [ends[k] for k in mv["grab"]["impacts"]]
    return keys_, DH, imp

def anims_for(ch):
    a = dict(ANIMS)
    for k in VICTIM: a[k] = victim_keys(ch, k)
    for k in GRABS: a[k] = grab_victim(ch, k)[0]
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
    flail = ch.get("gun", {}).get("flail")
    fa = fv = None
    for p in poses:
        if flail:
            # the flail's head swings on its chain: it follows the keyed angle on a spring, so
            # it trails the arm, carries through and settles (chain momentum, delayed weapon)
            tgt = p.get("gunrot", 0.0)
            if fa is None: fa, fv = tgt, 0.0
            else:
                fv = fv * 0.45 + (tgt - fa) * 0.42
                fa += fv
            p = dict(p, gunrot=fa)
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
JY_BIAS = 60    # a joint's height is stored this many half-texels low: -56 .. 155 design units
def qy(v):  # (a raised axe or chair reaches ~136, past q's 105)
    return max(-127, min(127, int(round(v * 2 * SCALE)) - JY_BIAS))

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
  # FATALITY: TEN COUNT.  Drops them to their knees, takes a fistful of the back of
  # the head and beats the face in with the brass knuckles, then one overhand caves
  # the skull and drives the body into the floor.  He shakes the blood off over it.
  "JACK":   dict(title="TEN COUNT", seq="F F F Y", steps=[("name",), ("dim", 7, 60), ("vanim", "v_kneel"),
             ("pose", "fat_grab", 26), ("vhit", "v_snap")] + flurry(["fat_pound"], 18, 5) + flurry(["fat_pound"], 14, 5) +
             [("wait", 10), ("fanim", "fat_final", 56, 12), ("dim", 4, 90), ("pose", "fat_win", 70), ("ko",)]),
}
FIN_OPS = {"anim": 1, "wait": 2, "dim": 3, "launch": 4, "jump": 5, "slow": 6, "name": 7, "final": 8, "orbit": 9,
           # Fatalities: ("vanim", base anim) victim plays it; ("vhit", base anim) the victim's
           # reaction to blows (held in place, blood from the face); ("pose", name, t) an anim
           # with no blow; ("fanim", name, t) the killing blow; ("ko",) the body stays down
           "vanim": 10, "vhit": 11, "pose": 12, "fanim": 13, "ko": 14,
           # ("vturn",) the victim turns its back; ("gunon",) the scripted blows are gunshots
           "vturn": 15, "gunon": 16,
           # ("vdeath", victim anim) the killing blow plays this instead of the crushed head;
           # ("freeze", ticks) time stands still at the kill; ("spray",) the wound sprays blood;
           # ("vjoint", j) the scripted blows bleed from joint j; ("sfx", "NAME"); ("song", n)
           "vdeath": 17, "freeze": 18, "spray": 19, "vjoint": 20, "sfx": 21, "song": 22,
           # ("kback", push) the killer steps back and keeps that distance; ("vpush", push) the victim surges forward
           "kback": 23, "vpush": 24,
           # ("ext", n): the finisher's own machinery (inter.s finExt; BEYOND THE FOURTH WALL)
           "ext": 25}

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
        if st[0] in ("vanim", "vhit", "vdeath"):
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
        elif st[0] in ("vturn", "gunon", "spray"):
            out += [op, st[1] if len(st) > 1 else 0, 0, 0]
        elif st[0] == "sfx":
            import spc
            out += [op, [n for n, *_ in spc.SFX].index(st[1]), 0, 0]
        elif st[0] in ("wait", "slow", "orbit", "freeze", "vjoint", "song", "kback", "vpush", "ext"):
            out += [op, st[1], 0, 0]
        elif st[0] == "dim":
            out += [op, st[1], st[2], 0]
        else:
            out += [op, 0, 0, 0]
    return out + [0, 0, 0, 0]

LOOPING = {"idle", "walkf", "walkb", "sidestep", "win", "dizzy", "throne_sit", "throne_rise", "throne_walk", "throne_hand"}   # (v_*: held on the last frame)
BTN = {"Y": 1, "X": 2, "B": 3, "A": 4, "L": 5}
DIRC = {"": 0, "f": 1, "b": 2, "d": 3, "j": 4, "a": 5}     # a: the auto-double for that button
BTNPAD = {"Y": "PAD_Y", "X": "PAD_X", "B": "PAD_B", "A": "PAD_A", "L": "PAD_L"}
DIRPAD = {"": "0", "f": "PAD_RIGHT", "b": "PAD_LEFT", "d": "PAD_DOWN"}
MAXMOVES = 32
MVF_CANCEL = 1       # move flag: a connecting hit may cancel into this move
MVF_SHOT = 2         # move flag: a sidearm shot (muzzle flash and bang when it fires)
MVF_BLADE = 4        # move flag: a sword cut (steel whoosh, a slash sound when it bites)
MVF_PARRY = 8        # move flag: a sword counter: parries any strike that reaches it before its cut
MVF_STEEL = 16       # move flag: a steel weapon blow (a clang when it lands)
MVF_ARMOR = 32       # move flag: heavy armor: takes blows (damage, no reaction) up to the end of its active window
MVF_AMBUSH = 64      # move flag: Hunter's Ambush: the move hands over to the ambush state (inter.s); the next move is its opener
MVF_HYD = 128        # move flag: a hydraulic blow (AEGIS-09): System Override makes it much heavier (inter.s dmgScale)

def move_table(ch, ovr=False):
    """-> list of (button, dir, from-move or 255, move) input entries; chains first.
    Moves marked ovr (System Override follow-ups) only go in the ovr=True table"""
    ms = moves_for(ch)
    ids = {m["name"]: i for i, m in enumerate(ms)}
    chains, plain, oplain = [], [], []
    for i, m in enumerate(ms):
        if m.get("ovr") and not ovr: continue
        for inp in m["inputs"]:
            if ">" in inp:
                fr, bt = inp.split(">")
                chains.append((BTN[bt], 0, ids[fr], i))
            else:
                (oplain if m.get("ovr") else plain).append((BTN[inp[-1]], DIRC[inp[:-1]], 255, i))
    return chains + oplain + plain          # (an override's own version of an input comes first)

def legend_inputs(m, ms):
    lab = {x["name"]: x["label"].title() for x in ms}
    nice = {"f": "->", "b": "<-", "d": "Down+", "j": "Air ", "a": "Auto-double: "}
    out = []
    for inp in m["inputs"]:
        if ">" in inp:
            fr, bt = inp.split(">"); out.append("after %s: %s" % (lab[fr], bt))
        else:
            d = inp[:-1]; out.append((nice[d] if d else "") + inp[-1])
    return out

class Packer:
    """hands out 32 KB ROM banks for fighter data: banks 32-63 of the first 2 MB, then
    64-127 (the second 2 MB, read by the CPU only: the GSU never touches fighter data)"""
    FIRST_BANK, END_BANK = 32, 128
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
    out.append(".export finBank\nfinBank: .word ^%s_fin" % labels[0])
    seqs = [fin_seq_words(c) for c in ROSTER]
    table("finLoTab", [".word %d" % lo for lo, hi in seqs])
    table("finHiTab", [".word %d" % hi for lo, hi in seqs])
    table("finSeqTab", [".byte %d, %d, %d, %d" % (hi >> 8, hi & 255, lo >> 8, lo & 255) for lo, hi in seqs])
    table("styleTab", [".word .loword(%s_caption)" % c for c in labels])
    table("radTab", [".byte %d" % ch.get("radius", 18) for ch in ROSTER])
    out.append('.segment "BANK3"')
    table("inTabO", [".word .loword(%s_ovrin)" % c for c in labels])                   # the inputs under System Override
    ovr = []
    for ch in ROSTER:
        ms = moves_for(ch)
        ovr.append(next((i for i, m in enumerate(ms) if m.get("override")), 255))
    table("ovrTab", [".byte %d" % v for v in ovr])                                     # the System Override move, or 255
    masks = []
    for ch in ROSTER:
        mk = sum(1 << i for i, m in enumerate(moves_for(ch)) if m.get("ovr"))
        masks.append(".word %d, %d" % (mk & 0xFFFF, mk >> 16))
    table("ovrMask", masks)                                                            # its follow-ups: a bit per move
    masks = []
    for ch in ROSTER:
        mk = sum(1 << i for i, m in enumerate(moves_for(ch)) if m.get("otg"))
        masks.append(".word %d, %d" % (mk & 0xFFFF, mk >> 16))
    table("otgMask", masks)                                                            # grounded follow-ups (Malachi): a bit per move
    def key_ends(ch, m):
        kk = move_keys(ch, m); t, ends = 0, []
        for d, _ in kk:
            t += int(d); ends.append(t - 1)
        return kk, ends
    fx, pull, frac = [], [], []
    for ci, ch in enumerate(ROSTER):
        for i, m in enumerate(moves_for(ch)):
            if m.get("quake"):              # the frame its head is lowest in the blow: it hits the floor
                kk = move_keys(ch, m); J = bake(ch, expand(ch, kk)); a0, a1 = hit_windows(ch, m, kk)[0]
                fr = range(a0, min(a1 + 3, len(J)))
                fx.append((ci, i, next((f for f in fr if J[f][19][1] < 14), min(fr, key=lambda f: J[f][19][1])), 3))
            if m.get("fx"):                 # (key, kind): fires on the frame that key ends
                kk, ends = key_ends(ch, m)
                for k, kind in m["fx"]: fx.append((ci, i, max(1, ends[k]), kind))
            if m.get("pull"):               # dragged in from the end of key a to the end of key b
                kk, ends = key_ends(ch, m); a, b = m["pull"]
                pull.append((ci, i, ends[a - 1] if a else 0, ends[b]))
            if m.get("fracture"): frac.append((ci, i))
    out.append(".export fxList, pullList, fracList")
    out.append("fxList:   " + " ".join(".byte %d, %d, %d, %d" % e + "\n         " for e in fx) + ".byte 255")
    out.append("pullList: " + " ".join(".byte %d, %d, %d, %d" % e + "\n         " for e in pull) + ".byte 255")
    out.append("fracList: " + " ".join(".byte %d, %d" % e + "\n         " for e in frac) + ".byte 255")
    masks = []
    for ch in ROSTER:
        mk = sum(1 << i for i, m in enumerate(moves_for(ch)) if m.get("fargrab"))
        masks.append(".word %d, %d" % (mk & 0xFFFF, mk >> 16))
    table("farMask", masks)                                                            # grapples at range (the Sovereign's Grasp): a bit per move
    out.append('.segment "RODATA"')
    table("rageTab", [".byte %d" % (1 if ch.get("rage") else 0) for ch in ROSTER])      # berserker: rages under 1/3 HP
    table("defTab", [".byte %d" % ch.get("hide", 0) for ch in ROSTER])                  # damage taken * n / 256 (0 = all)
    import spc as _spc
    _sfx = [n for n, *_ in _spc.SFX]
    VOICE_OF = {"JACK": "VJACK", "LUNA": "VLUNA", "NALIN": "VNALIN", "VERA": "VVERA", "MIN-JAE": "VMINJAE",
                "DIEGO": "VDIEGO", "BJORN": "VBJORN", "AKARI": "KIAI", "KATO": "VKATO", "VARK": "VVARK", "AEGIS-09": "VAEGIS", "MALACHI": "VMALACHI"}
    # each fighter's voice: their first of three SFX (a cry, a yell, going down; 0 = none)
    table("voiceTab", [".byte %d" % (_sfx.index(VOICE_OF[key(ch)]) if key(ch) in VOICE_OF else 0) for ch in ROSTER])
    table("punishTab", [".byte %d" % (1 if ch.get("punish") else 0) for ch in ROSTER])  # precision: +3/8 into an opponent's recovery
    table("fragTab", [".byte %d" % ch.get("frail", 0) for ch in ROSTER])                # damage taken * n / 16 (0 = as is): fragile fighters
    table("evadeTab", [".byte %d" % ch.get("evade", 0) for ch in ROSTER])               # Shadow Step: a dash slips attacks while its timer > n (0 = never)
    # CPU tactics (opt-in): the pad bits of a parry to answer attacks with, an anti-air, a
    # punisher for an opponent's recovery, and 1 to press harder on a weakened opponent
    def pad(inp): return "0" if not inp else "%s|%s" % (BTNPAD[inp[-1]], DIRPAD[inp[:-1]])
    table("aiTacTab", [".word %s, %s, %s, %d" % (pad(ch.get("tactics", {}).get("counter")), pad(ch.get("tactics", {}).get("antiair")),
                                                 pad(ch.get("tactics", {}).get("punish")), 1 if ch.get("tactics", {}).get("press") else 0)
                       for ch in ROSTER])
    table("summonTab", [".byte %d" % (1 if ch.get("gun", {}).get("summon") else 0) for ch in ROSTER])   # weapon appears from nowhere   # body radius: how close two fighters stand
    for c, ch in zip(labels, ROSTER):
        out.append('%s_caption: .byte "%s", 0' % (c, ch["caption"]))
    return out

# fighters authored to the sculpted standard bring their own animation sets
import anim_jack
ANIMS_BY["JACK"], MOVESETS["JACK"], _ = anim_jack.build(sys.modules[__name__])
import anim_vera
ANIMS_BY["VERA"], MOVESETS["VERA"], _ = anim_vera.build(sys.modules[__name__])
import anim_luna
ANIMS_BY["LUNA"], MOVESETS["LUNA"], _ = anim_luna.build(sys.modules[__name__])
import anim_nalin
ANIMS_BY["NALIN"], MOVESETS["NALIN"], _ = anim_nalin.build(sys.modules[__name__])
import anim_minjae
ANIMS_BY["MIN-JAE"], MOVESETS["MIN-JAE"], _ = anim_minjae.build(sys.modules[__name__])
import anim_diego, anim_bjorn
ANIMS_BY["DIEGO"], MOVESETS["DIEGO"], _ = anim_diego.build(sys.modules[__name__])
ANIMS_BY["BJORN"], MOVESETS["BJORN"], _ = anim_bjorn.build(sys.modules[__name__])
import anim_akari
ANIMS_BY["AKARI"], MOVESETS["AKARI"], _ = anim_akari.build(sys.modules[__name__])
import anim_kato
ANIMS_BY["KATO"], MOVESETS["KATO"], _ = anim_kato.build(sys.modules[__name__])
import anim_vark
ANIMS_BY["VARK"], MOVESETS["VARK"], _ = anim_vark.build(sys.modules[__name__])
import anim_aegis
ANIMS_BY["AEGIS-09"], MOVESETS["AEGIS-09"], _ = anim_aegis.build(sys.modules[__name__])
import anim_malachi
ANIMS_BY["MALACHI"], MOVESETS["MALACHI"], _ = anim_malachi.build(sys.modules[__name__])
import anim_sovereign
ANIMS_BY["SOVEREIGN"], MOVESETS["SOVEREIGN"], _ = anim_sovereign.build(sys.modules[__name__])
for _c in ROSTER:
    for _m in MOVESETS.get(key(_c), []):
        if "grab" in _m: GRABS["g_" + _m["name"]] = (_c["name"], _m["name"])
# FATALITY: EXECUTION.  She spins them round and stamps the back of a knee so they kneel
# with their back to her, draws, and empties the magazine into the back of the head;
# the last round puts them face down.  She lowers the pistol, holsters it, stands over them.
_shots = [("anim", "fat_shot", t, 0) for t in (16, 13, 11, 10, 10)]
FINISHERS["VERA"] = dict(title="EXECUTION", seq="B F B Y", steps=[("name",), ("dim", 7, 60),
                     ("pose", "fat_grab", 24), ("vturn",), ("pose", "fat_kick", 12), ("vanim", "v_kneel"), ("wait", 16),
                     ("pose", "fat_draw", 30), ("vhit", "v_jolt"), ("gunon",)] + _shots +
                     [("wait", 6), ("fanim", "fat_shot", 30, 0), ("dim", 4, 90), ("pose", "fat_win", 90), ("ko",)])
_cuts = [("anim", "fat_slash" if k % 2 == 0 else "fat_back", t) for k, t in enumerate((16, 13, 11, 10, 9, 9))]
FINISHERS["LUNA"] = dict(title="NAVALHA DE SANGUE", seq="B D F A", steps=[("name",), ("dim", 7, 60),
                     ("anim", "meialua", 30), ("vanim", "v_kneel"), ("wait", 14),
                     ("pose", "fat_open", 36), ("vhit", "v_snap")] + _cuts +
                     [("wait", 6), ("pose", "fat_hair", 13), ("vanim", "v_bare"), ("wait", 22),
                      ("vhit", "v_slump"), ("fanim", "fat_cut", 40, 14), ("wait", 18),
                      ("pose", "fat_shake", 16), ("dim", 4, 90), ("pose", "fat_win", 90), ("ko",)])
# FATALITY: THE EIGHTH LIMB.  A head kick drops them to their knees; the plum clinch locks
# behind the head and the knees come up into the face, faster and faster; then she springs and
# drives the point of the elbow down through the top of the skull, and bows in the wai over them.
_knees = [("anim", "fat_knee", t) for t in (14, 12, 10, 9, 8, 8, 7)]
FINISHERS["NALIN"] = dict(title="THE EIGHTH LIMB", seq="D D F Bk", steps=[("name",), ("dim", 7, 60),
                     ("anim", "headkick", 28), ("vanim", "v_kneel"), ("wait", 12),
                     ("pose", "fat_clinch", 14), ("vhit", "v_snap")] + _knees +
                     [("wait", 6), ("fanim", "fat_elbow", 52, 22), ("wait", 20),
                      ("dim", 4, 90), ("pose", "fat_win", 100), ("ko",)])
# FATALITY: THE LAST LESSON.  He steps back, draws, and gives them one last chance.  They
# gather themselves and charge; a flick of the blade knocks the blow aside, one step and one
# thrust to the throat - and time stands still (the blood spray hangs in the air, the music
# stops).  He draws the sword out; they stagger, the legs go, they fall and lie still.  He
# lowers the sword, bows to them, sheathes it.
FINISHERS["MIN-JAE"] = dict(title="THE LAST LESSON", seq="B B F X", steps=[("name",), ("dim", 7, 60),
                     ("kback", 48), ("pose", "fat_ready", 34), ("vanim", "v_rise"), ("wait", 24),
                     ("vanim", "v_charge"), ("vpush", 50), ("wait", 9),
                     ("pose", "fat_parry", 4), ("sfx", "CLANG"), ("vanim", "v_parried"), ("wait", 12),
                     ("vhit", "v_throat"), ("vjoint", 2), ("vdeath", "v_throat"), ("freeze", 20), ("spray", 2), ("song", 0),
                     ("fanim", "fat_thrust", 34, 6), ("wait", 6),
                     ("pose", "fat_withdraw", 16), ("sfx", "DRAW"), ("vanim", "v_collapse"), ("wait", 36),
                     ("pose", "fat_bow", 70), ("sfx", "DRAW"), ("dim", 4, 90), ("pose", "fat_win", 90), ("ko",)])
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

# FATALITY: STEEL CHAIR DECAPITATION.  Takes the head in both hands and drives his forehead
# through it: down they go onto their knees.  He steps back, opens his hand, and the steel
# chair is in it.  Both hands, back over the shoulder, and the edge of the seat goes through
# the neck: the head flies off and rolls away across the floor, the neck fountains straight
# up, the body sags back and goes over.  The chair drops from his hand and is gone; he
# stands over them with both arms raised.
# FATALITY: SKULL SPLITTER.  A boot drops them to their knees.  The axe comes off his
# belt; both hands, high over his head, a roar; then Ragnarok, straight down through the
# crown of the skull: the head is split into the shoulders, blood fountains, the body
# stays up a long moment, then topples onto its face.  He wrenches the axe free and
# lifts it over the body.
FINISHERS["BJORN"] = dict(title="SKULL SPLITTER", seq="D D B X", steps=[("name",), ("dim", 7, 60),
                     ("vhit", "v_kneel"), ("anim", "fat_kick", 50, 9), ("wait", 14),
                     ("pose", "fat_draw", 40), ("pose", "fat_raise", 50),
                     ("vdeath", "v_cleave"), ("vjoint", 2), ("freeze", 16), ("spray", 2), ("song", 0),
                     ("fanim", "fat_chop", 40, 4), ("wait", 24),
                     ("dim", 4, 90), ("pose", "fat_win", 140), ("ko",)])
FINISHERS["DIEGO"] = dict(title="STEEL CHAIR DECAPITATION", seq="F B F X", steps=[("name",), ("dim", 7, 60),
                     ("pose", "fat_grab", 34), ("vhit", "v_kneel"), ("anim", "fat_butt", 48, 6), ("wait", 16),
                     ("pose", "fat_summon", 46), ("pose", "fat_raise", 40),
                     ("vdeath", "v_decap"), ("vjoint", 2), ("freeze", 16), ("spray", 2), ("song", 0),
                     ("fanim", "fat_swing", 44, 5), ("wait", 30),
                     ("dim", 4, 90), ("pose", "fat_win", 150), ("ko",)])
FINISHERS["AKARI"] = dict(title="FINAL JUDGMENT", seq="F B F X", steps=[("name",), ("dim", 7, 60),
                     ("kback", 48), ("pose", "fat_ready", 34), ("vanim", "v_rise"), ("wait", 24),
                     ("vanim", "v_charge"), ("vpush", 50), ("wait", 9),
                     ("pose", "fat_catch", 4), ("sfx", "CLANG"), ("vanim", "v_parried"), ("wait", 10),
                     ("vhit", "v_gut"), ("anim", "fat_punch", 34), ("vhit", "v_kneel"), ("anim", "fat_kick", 40),
                     ("pose", "fat_raise", 30), ("vdeath", "v_judged"), ("vjoint", 2), ("freeze", 16), ("spray", 2), ("song", 0),
                     ("fanim", "fat_stab", 40, 3), ("wait", 6), ("pose", "fat_pull", 30), ("sfx", "DRAW"),
                     ("wait", 20), ("dim", 4, 90), ("pose", "win", 110), ("ko",)])
FINISHERS["KATO"] = dict(title="PHANTOM'S LAST DANCE", seq="B F B Y", steps=[("name",), ("dim", 7, 60),
                     ("kback", 40), ("pose", "fat_spin", 34),
                     ("pose", "fat_snare", 6), ("sfx", "CLANG"), ("vanim", "v_snared"), ("vpush", 14), ("wait", 14),
                     ("vhit", "v_snared")] + flurry(["slash", "reverse", "hookcut"], 9, 6) +
                    [("vhit", "v_kneel"), ("anim", "descend", 26),
                     ("pose", "fat_raise", 28), ("vdeath", "v_decap"), ("vjoint", 2), ("freeze", 16), ("spray", 2), ("song", 0),
                     ("fanim", "fat_reap", 44, 3), ("wait", 30), ("dim", 4, 90), ("pose", "win", 110), ("ko",)])

# PREDATOR'S DOMINION: he circles low on all fours, blades sliding out, springs onto them and
# drives them to their knees, rakes them through with the blades, takes the head in both
# claws - and bites it off: the jaws close (a crunch), he wrenches back and the head is gone,
# blood fountaining from the neck; then he rears up and roars
FINISHERS["VARK"] = dict(title="PREDATOR'S DOMINION", seq="D F D Y", steps=[("name",), ("dim", 7, 60),
                     ("kback", 40), ("pose", "fat_stalk", 40), ("sfx", "VVARK"),
                     ("pose", "fat_pounce", 10), ("sfx", "THUD"), ("vhit", "v_kneel"), ("vpush", 14), ("wait", 10)] +
                    flurry(["guts", "swipe", "cross"], 9, 6) +
                    [("vhit", "v_kneel"), ("pose", "fat_grip", 22), ("sfx", "VVARKHV"),
                     ("pose", "fat_bite", 8), ("sfx", "HITHV"), ("vdeath", "v_decap"), ("vjoint", 2), ("freeze", 16), ("spray", 2), ("song", 0),
                     ("fanim", "fat_bite", 40, 2), ("wait", 20), ("sfx", "ROAR"), ("dim", 4, 90), ("pose", "fat_roar", 110), ("ko",)])
# TERMINATION PROTOCOL: the blades slide out and she tilts her head - precisely - at the beaten
# fighter.  One glide in; the hydraulic hand locks on the throat; piston blows to the body;
# then she lets go and takes them apart where they stand: the near arm off at the shoulder,
# the far arm, both legs through the hips - the trunk drops and the legs topple - and last
# the head off the fallen trunk (v_chop).  She retracts the blades and turns her head a few
# exact degrees toward the pieces.
FINISHERS["AEGIS-09"] = dict(title="TERMINATION PROTOCOL", seq="F D F X", steps=[("name",), ("dim", 7, 60),
                     ("kback", 36), ("pose", "fat_deploy", 34), ("sfx", "DRAW"),
                     ("pose", "fat_seize", 8), ("sfx", "BLOCK"), ("vhit", "v_snared"), ("vpush", 14), ("wait", 6)] +
                    flurry(["gut", "pfist"], 10, 4) +
                    [("vhit", "v_snared"), ("pose", "fat_impale", 10), ("sfx", "SLASH"), ("vhit", "v_gut"), ("spray", 1), ("wait", 10),
                     ("vdeath", "v_chop"), ("vjoint", 4), ("spray", 2), ("song", 0),
                     ("fanim", "fat_chop", 210, 0), ("wait", 20), ("ko",)])
# THE EXECUTION: he drags himself up to the beaten fighter and takes the chain up short;
# drives the flail's head straight through the chest and holds it there; wrenches it back
# out and they pitch forward onto their face; raises it high overhead with both hands and
# brings it down on the skull; and stands over them as the chain settles on the floor.
FINISHERS["MALACHI"] = dict(title="THE EXECUTION", seq="D B D Y", steps=[("name",), ("dim", 7, 60),
                     ("kback", 34), ("pose", "walkf", 32), ("sfx", "VMALACHI"), ("pose", "fat_draw", 30),
                     ("vhit", "v_impaled"), ("vjoint", 1), ("anim", "fat_impale", 52, 3), ("sfx", "HITHV"), ("spray", 1), ("wait", 20),
                     ("vhit", "v_collapse"), ("anim", "fat_rip", 30, 2), ("sfx", "DRAW"), ("wait", 44),
                     ("pose", "fat_raise", 50), ("sfx", "VMALACHIHV"),
                     ("vdeath", "v_skull"), ("vjoint", 3), ("freeze", 16), ("spray", 2), ("song", 0),
                     ("fanim", "fat_crush", 46, 3), ("wait", 24),
                     ("dim", 4, 90), ("pose", "fat_stand", 160), ("ko",)])
# THE SOVEREIGN (placeholder until his own Fatality, BEYOND THE FOURTH WALL, is built): the
# Absolute Ruin at point-blank range
FINISHERS["SOVEREIGN"] = dict(title="BEYOND THE FOURTH WALL", seq="B F B Y", steps=[("name",), ("dim", 7, 60),
                     ("ext", 0), ("song", 0), ("pose", "fat_seize", 14), ("sfx", "BLOCK"), ("vanim", "v_choked"),
                     ("kback", 0), ("wait", 46),
                     ("pose", "fat_look", 64),
                     ("pose", "fat_throw", 11), ("sfx", "SWISH"), ("vanim", "v_hurled"), ("ext", 1), ("wait", 70),
                     ("pose", "fat_leave", 84), ("ext", 2), ("wait", 36), ("kback", 40), ("wait", 30), ("kback", 40),
                     ("wait", 26), ("ext", 3), ("wait", 66), ("ext", 5), ("wait", 40), ("ko",), ("ext", 4)])

def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(PREV, exist_ok=True)
    asm = ['; generated by tools/fighters.py', '.include "consts.inc"', '.include "regs.inc"']
    sheet = Image.new("RGB", (len(ROSTER) * 150, 2 * 240), (30, 26, 40))
    base = list(ANIMS.keys()) + list(VICTIM.keys()) + grab_names()
    assert 2 <= len(ROSTER) <= 32
    names_ = [c["name"] for c in ROSTER]
    consts = {"DEF_P1": names_.index("JACK"), "DEF_P2": names_.index("NALIN"), "SEL_N": len(SELECT_GRID), "SEL_COLS": 6, "NJOINT": NJ, "JBASE": NJ * 2, "NFIGHTER": len(ROSTER), "BOSS_PASS": next((i for i, m in enumerate(moves_for(ROSTER[-1])) if m["name"] == "passage"), 0),
              "BOSS_LEAVE": next((i for i, m in enumerate(moves_for(ROSTER[-1])) if m["name"] == "fat_leave"), 0),
              "BOSS_LANCE": next((i for i, m in enumerate(moves_for(ROSTER[-1])) if m["name"] == "lance"), 0), "NPLAY": sum(1 for c in ROSTER if not c.get("boss")), "LADDER_LEN": sum(1 for c in ROSTER if not c.get("boss")), "NBASEANIM": len(base),
              "MAXMOVES": MAXMOVES, "MVF_CANCEL": MVF_CANCEL, "MVF_SHOT": MVF_SHOT, "MVF_BLADE": MVF_BLADE, "MVF_PARRY": MVF_PARRY, "MVF_STEEL": MVF_STEEL, "MVF_ARMOR": MVF_ARMOR, "MVF_AMBUSH": MVF_AMBUSH, "MVF_HYD": MVF_HYD,
              "FRAMESZ": FRAMESZ}
    for i, n in enumerate(base): consts["AN_" + n.upper()] = i
    banks = Packer()
    legend = ["# Savage Dominion - move lists", "",
              "*Generated by `tools/fighters.py` (`build/movelist.md`); do not edit by hand.*", "",
              "Controls: D-pad moves; Up jumps (Up+toward / Up+away jump in / out);",
              "Down crouches; R guards; double-tap toward / away dashes in / backdashes.",
              "Y punch, X power punch, B kick, A power kick, L throw.  'after Jab: X' = press X",
              "while the jab is still out to chain into the next hit of the string.", "",
              "Weapons: every fighter carries a signature weapon that can't be dropped or",
              "knocked away.  Weapon moves sit in the normal combo chains and reach a little",
              "further than punches and kicks.", "",
              "Combos (the Killer Instinct structure): any basic strike is an OPENER.",
              "When it connects, a plain button (Y, X, B or A) cancels into that button's",
              "AUTO-DOUBLE (two hits).  Doubles and LINKERS (each fighter's three-hit",
              "specials, marked below) cancel into each other, and anything but an opener",
              "into an ENDER: opener, double, linker, double, linker ... ender.  A move",
              "can't cancel into itself, and every repeat of a move in the same combo hits",
              "softer and staggers less, so mashing one button runs dry within a few",
              "repeats while mixing buttons keeps a combo going.  Damage grows with every hit:",
              "single hits are weak, big combos are devastating.  Knockdowns: enders",
              "knock down and launchers launch from the 4th hit of a combo on; sweeps,",
              "throws and hits on an airborne target always do.  Every hit draws blood.",
              "COMBO BREAKER: press L while caught in an auto-double or a linker (not",
              "an opener or an ender), once per round.", "",
              "FATALITIES: when the KO would decide the match, the loser is left dizzy at a",
              "sliver of health for 5 seconds (FINISH THEM!).  Get close and enter your",
              "fighter's Fatality code (one press each, in order, quickly).  The victim is",
              "killed on screen, a pool of blood spreads under the body and the winner",
              "strikes a victory pose.  Any normal hit just knocks them out.", ""]
    for ci, ch in enumerate(ROSTER):
        name = "ch%d" % ci
        ms = moves_for(ch)
        assert len(ms) <= MAXMOVES
        for i, m in enumerate(ms):      # the engine starts the move after an ambush as its opener
            if m.get("ambush"): assert i + 1 < len(ms) and not ms[i + 1]["inputs"] and ms[i + 1]["dmg"] > 0, m["name"]
        frames = bytearray()
        atab = []                       # (offset into the frame file, frame count)
        def add_anim(J):
            atab.append((len(frames), len(J)))
            for fr in J:
                for (x, y, z) in fr: frames.extend((q(x) & 0xFF, qy(y) & 0xFF, q(z) & 0xFF))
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
                wins = [(a0s, a1s)]
            else:
                wins = hit_windows(ch, mv, kk)
                a0s, a1s = wins[0][0], wins[-1][1]
            assert 1 <= len(wins) <= 3, mv["name"]
            air = is_air(mv)
            rec.append((len(base) + mi, a0s, a1s, mv["lvl"], min(60, int(mv["dmg"] * ch["power"])), mv["react"],
                        1 if air else 0, mv["adv"] & 0xFF, mv["step"], mv["hj"] * 3, total,
                    (MVF_CANCEL if mv["lvl"] != 9 and not air else 0) | (MVF_SHOT if mv.get("shot") else 0)
                    | (MVF_BLADE if mv.get("blade") else 0) | (MVF_PARRY if mv.get("parry") else 0)
                    | (MVF_STEEL if mv.get("steel") else 0) | (MVF_ARMOR if mv.get("armor") else 0) | (MVF_AMBUSH if mv.get("ambush") else 0) | (MVF_HYD if mv.get("hydraulic") else 0))
                       + tuple(v & 0xFF for v in hit_box(mv, J, a0s, a1s, air))
                       + tuple(v for w in (wins + [(0, 0)] * (3 - len(wins))) for v in w)
                       + (len(wins), mv.get("kind", 0))
                       + tuple((list(mv.get("levels") or []) + [255] * 3)[:3])
                       + tuple(((list(j * 3 for j in mv.get("joints") or [])) + [255] * 3)[:3])
                       + ((grab_names().index("g_" + mv["name"]) + 1) if "grab" in mv else 0, 0))
            assert len(rec[-1]) == 32
            if mv["lvl"] != 9 and not mv.get("hits"):
                rec[-1] = (rec[-1][0], wins[0][0], wins[0][1]) + rec[-1][3:]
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
                               + 1 + 5 * len(balls) + 64 + 64 * len(ch.get("ovrpal", []) + ch.get("ovrpal_phase", [])) + len(rec) * len(rec[0])))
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
        for v in ch.get("ovrpal", []) + ch.get("ovrpal_phase", []):   # System Override: its palette variants, each (p1, mirror)
            asm.append('    .word %s' % ", ".join(str(c) for c in fxpal(v[0]) + fxpal(v[1])))
        # moves: anim, active start/end, level, damage, reaction, air flag, block adv, step, hit joint*3, total,
        # flags, hitbox x0, x1, y0, y1
        asm.append('%s_move:' % name)
        for r in rec: asm.append('    .byte ' + ", ".join(str(v) for v in r))
        # inputs / CPU tables (bank 0)
        # the input table lives in BANK3 (findMove reads it long through inP); the rest in bank 0
        asm.append('.segment "BANK3"')
        asm.append('.export %s_inputs, %s_ai, %s_aichain' % (name, name, name))
        asm.append('%s_inputs:' % name)
        tab = move_table(ch)
        for e in tab: asm.append('    .byte %d, %d, %d, %d' % e)
        asm.append('    .byte 0, 0, 0, 0')
        asm.append('.export %s_ovrin' % name)
        if any(m.get("ovr") for m in ms):                 # System Override: the table with its follow-ups
            asm.append('%s_ovrin:' % name)
            for e in move_table(ch, True): asm.append('    .byte %d, %d, %d, %d' % e)
            asm.append('    .byte 0, 0, 0, 0')
        else:
            asm.append('%s_ovrin = %s_inputs' % (name, name))
        asm.append('.segment "RODATA"')
        ground = [(m, inp) for m in ms for inp in m["inputs"] if ">" not in inp and inp[:-1] in ("", "f", "b", "d")]
        pool = [ground[i % len(ground)] for i in range(16)]
        asm.append('%s_ai: .word ' % name + ", ".join("%s|%s" % (BTNPAD[inp[-1]], DIRPAD[inp[:-1]]) for _, inp in pool))
        chainbtn = []
        for i in range(MAXMOVES):
            c = [e for e in tab if e[2] == i]
            chainbtn.append(["0", "PAD_Y", "PAD_X", "PAD_B", "PAD_A", "PAD_L"][c[0][0]] if c else "0")
        asm.append('%s_aichain: .word ' % name + ", ".join(chainbtn))
        # finisher: script, title, input code
        asm.append('.export %s_fin, %s_finName' % (name, name))
        asm.append('.segment "BANK3"')                     # (bank 0 is full: engine.s reads the scripts long, finL)
        asm.append('%s_fin: .byte ' % name + ", ".join(str(b) for b in fin_script(ch, len(base), ms)))
        asm.append('.segment "RODATA"')
        asm.append('%s_finName: .byte "%s", 0' % (name, FINISHERS[key(ch)]["title"]))
        # legend
        legend.append("## %s - %s" % (ch["name"], ch.get("styleName", "")))
        legend.append("")
        legend.append("| Move | Input | Hits | Notes |")
        legend.append("|---|---|---|---|")
        for m in [m for m in ms if m["inputs"]]:
            note = {0: "", 1: "ender: knockdown (4+ hit combo)", 2: "ender: launcher (4+ hit combo)", 3: "knockdown"}[m["react"]]
            if m.get("kind") == KIND_AUTO: note = "auto-double, 2 hits"
            if m.get("kind") == KIND_LINK: note = "LINKER, 3 hits" + (" (low, mid, high)" if m.get("levels") == [2, 1, 0] else "")
            if m["lvl"] == 9: note = "throw (unblockable, close)"
            if m.get("shot"): note = ("pistol, medium-close range; " + note).rstrip("; ")
            if m.get("override"): note = "SPECIAL: faster, heavier hydraulics, extra follow-ups"
            if m.get("ovr"): note = ("during System Override only; " + note).rstrip("; ")
            if m.get("quake"): note = ("SPECIAL: long wind-up, the floor shakes; " + note).rstrip("; ")
            if m.get("armor") and ch["name"] == "MALACHI": note = (note + "; armor (walks through 2 hits)").lstrip("; ")
            if m.get("otg"): note = (note + "; hits a fallen opponent").lstrip("; ")
            if m.get("ambush"):
                op = ms[ms.index(m) + 1]
                note = "vanish; drop in behind (%s)" % op["label"].title()
            boss = ch.get("boss")
            if boss:                                                   # (THE SOVEREIGN's own words)
                if m.get("fargrab"): note = "grapple at range (unblockable)"
                if m.get("override"): note = "SPECIAL: Absolute Dominion - faster, heavier, the enhanced Lance / Edict / Ruin"
                if m.get("ovr"): note = note.replace("System Override", "Absolute Dominion")
                if m.get("armor"): note = (note + "; armor").lstrip("; ")
                if m.get("fx") and m["name"].startswith("lance"): note = ("rift: long range, blockable; " + note).rstrip("; ")
                if m.get("pull"): note = ("drags a grounded opponent in; " + note).rstrip("; ")
                if m.get("fracture"): note = ("a tear under them: they fall out in front of him; " + note).rstrip("; ")
            legend.append("| %s | %s | %s | %s |" % (" ".join(w.capitalize() for w in m["label"].lower().split()), " / ".join(legend_inputs(m, ms)),
                          "-" if m.get("ambush") else {0: "high", 1: "mid", 2: "low", 9: "throw"}[m["lvl"]], note))
        legend.append("| **FATALITY: %s** | %s | - | only on a dizzy opponent, close range |" % (" ".join(w.capitalize() for w in FINISHERS[key(ch)]["title"].split()), fin_legend(ch)))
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
    asm.append('fighterNames: ' + "\n".join('    .byte "%-7s"' % c.get("hud", c["name"]) for c in ROSTER))   # (7 characters: hud= for a longer name)
    asm.append('animLoop: .byte ' + ", ".join("1" if n in LOOPING else "0" for n in base))
    # grapples: for each (grapple, victim): victim anim, frame count, up to 4 impact frames,
    # then the victim's root per frame: forward of the thrower, up (half-texels)
    gptr = []
    for gi, gn in enumerate(grab_names()):
        for ci, c in enumerate(ROSTER):
            _, DH, imp = grab_victim(c, gn)
            data = [base.index(gn), len(DH)] + (imp + [255] * 4)[:4]
            for D_, H_ in DH: data += [q(D_) & 0xFF, max(0, q(H_))]
            asm.append(banks.place(len(data)))
            asm.append('grp%d_%d: .byte %s' % (gi, ci, ", ".join(str(b) for b in data)))
            gptr.append('grp%d_%d' % (gi, ci))
    asm.append('.segment "BANK3"\n.export grapPtr\ngrapPtr:')         # (bank 0 is full: engine.s reads it long)
    for g_ in gptr: asm.append('    .faraddr %s' % g_)
    if not gptr: asm.append('    .faraddr 0')
    asm.append('.segment "RODATA"')
    asm.append('.export ballCount\nballCount: .byte ' + ", ".join(str(len(build_balls(c))) for c in ROSTER))
    asm.append('.export segCount\nsegCount: .byte ' + ", ".join(str(len(base_segs(c["body"], c["mats"]))) for c in ROSTER))
    asm.extend(roster_tables())
    asm.extend(select_tables())
    print("fighter data: banks %d-%d" % (banks.FIRST_BANK, banks.bank))
    open(os.path.join(OUT, "fighters.s"), "w").write("\n".join(asm) + "\n")
    open(os.path.join(OUT, "movelist.md"), "w").write("\n".join(legend) + "\n")
    with open(os.path.join(OUT, "fighters.inc"), "w") as f:
        consts["JY_BIAS"] = JY_BIAS
        for k, v in consts.items(): f.write("%s = %d\n" % (k, v))

if __name__ == "__main__":
    main()

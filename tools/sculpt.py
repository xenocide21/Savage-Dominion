#!/usr/bin/env python3
"""The sculpted modeling standard for Savage Dominion fighters (JACK is the reference).

A fighter is a paper puppet of flat, shaded cut-outs, one per bone, drawn by the
Super FX in depth order (model.py stores and encodes them).  This builder sets the
rules every fighter follows:

PRESENTATION  Fighters stand bladed, chest turned three-quarters to the camera, as
    hand-drawn fighting-game characters do: the camera-side (near) arm is the rear
    hand, the far arm leads.  The torso and head are drawn in that 3/4 view; limbs
    are drawn from the side.
LIGHT  From above and in front of the fighter (toward the opponent).  Every cut-out
    has a base shade with an ink outline, a shadow on its back / underside and a lit
    strip on its front / top; muscle and costume detail goes on top.  Far-side limbs
    are one shade darker and keep only their silhouette and main shadow.
JOINTS  Each limb starts in a socket cap: a fill without ink around its joint, in the
    colour of whatever covers the joint, drawn over the cut in the outline.  So a
    thigh grows out of the trunks, a forearm out of the elbow, a foot out of the boot,
    with no ring at the joint.  Convex pieces join through BRIDGE fills that hide the
    ink where one piece's border lies inside the other.
FEET  A separate cut-out on the ankle -> toe bone, so a planted foot stays flat while
    the shin moves (fighters.foot_dir).
BUDGET  About 70 polygons and 330 corners per fighter (both figures share the Super FX
    with the arena at 20 fps or better).  Details smaller than a pixel or two are left
    out, except on the face.

Coordinates while authoring: each part is drawn on its bone in the stance pose with
bone.along(t, across): t = fraction along the bone, across = design units toward the
bone's front.  Torso and head use small local frames (forward, up) built on the same.
"""
import math
import model as Mdl
from model import Part, Bone, MAT, SKIN_D, SKIN, SKIN_L, HAIR_D, HAIR, HAIR_L, A_D, A_M, A_L, B_D, B_M, B_L, WHITE, INK
from anatomy import prof, dome, W

def keep(p):
    """mark the polygon just added as an intended detail (never dropped for size)"""
    p.keep.add(len(p.polys) - 1)

def new_part(name, a, b, bone, side=None, depth=0):
    p = Part(name, a, b, bone, side=side, depth=depth)
    p.keep = set()
    return p

def cap(p, col, bone, t, rf, rb, t_cut, f_cut, b_cut, n=4):
    """socket cap: a dome around the joint at t joined to the limb's width at t_cut,
    filled without ink"""
    pts = dome(bone, t, rf, rb, n=n) + [bone.along(t_cut, f_cut), bone.along(t_cut, -b_cut)]
    p.poly(col, pts)

def band(p, col, bone, st, t0, t1, f0, f1, inflate=0.0, near_only=False, outline=False):
    """a slice of a profile: t0..t1 along, f0..f1 across (0 back edge, 1 front edge)"""
    p.poly(col, prof(bone, st, t0, t1, frac=(f0, f1), inflate=inflate), near_only=near_only, outline=outline)

# ------------------------------------------------------------------ JACK
# design units; profiles are (t, front, back) half-widths
JACK = dict(
    uarm=[(0.00, 5.8, 6.2), (0.18, 6.2, 5.8), (0.36, 5.0, 5.0), (0.56, 5.6, 4.8), (0.80, 4.4, 4.0), (1.00, 3.6, 3.6), (1.08, 3.3, 3.4)],
    delt=(6.0, 6.4),
    farm=[(-0.04, 3.7, 3.9), (0.14, 4.8, 4.4), (0.40, 4.2, 3.8), (0.70, 3.4, 3.2), (0.86, 3.2, 3.0)],
    elbow=(3.6, 3.9),
    thigh=[(0.00, 6.6, 7.0), (0.20, 7.4, 6.6), (0.45, 7.0, 6.0), (0.72, 5.8, 5.0), (0.92, 4.8, 4.4), (1.04, 4.4, 4.1)],
    hip=(5.6, 5.8),
    calf=[(0.00, 4.4, 4.2), (0.16, 4.4, 5.4), (0.32, 4.1, 6.0), (0.50, 3.7, 5.0), (0.70, 3.1, 3.6), (0.94, 2.9, 3.0), (1.04, 3.0, 3.2)],
    knee=(4.6, 4.4),
)

def build_jack(ch, J, style):
    B = ch["body"]
    D = JACK
    sv = lambda j: (J[j][0], J[j][1])
    parts = []

    # ================= torso: chest (ribcage, pecs, traps) + abdomen and pelvis, 3/4 view
    tb = Bone(sv(0), sv(1)); L = tb.L
    tor = new_part("torso", 0, 1, tb, depth=0)
    T = lambda u, v: tb.along(v / L, u)          # u forward, v up from the pelvis joint
    chest = [T(-11.6, 25.6), T(-12.4, 21.5), T(-10.4, 15.5), T(-8.0, 10.0), T(8.6, 10.0), T(10.8, 15.0),
             T(12.6, 20.0), T(12.2, 25.4), T(6.0, 29.2), T(-3.6, 29.8), T(-9.4, 28.2)]
    abdo = [T(-8.4, 12.5), T(-9.8, 5.0), T(-10.0, 3.0), T(9.6, 3.0), T(9.4, 6.0), T(8.8, 12.5)]   # (trunks below)
    tor.poly(SKIN, chest, outline=True)
    tor.poly(SKIN, abdo, outline=True)
    tor.poly(SKIN, [T(-7.4, 10.0), T(8.0, 10.0), T(8.0, 12.4), T(-7.4, 12.4)])             # bridge: hides the waist seam
    # light: back in shadow, front edge lit
    tor.poly(SKIN_D, [T(-11.6, 25.6), T(-12.4, 21.5), T(-10.4, 15.5), T(-8.6, 11.0), T(-9.6, 5.0), T(-6.6, 5.0),
                      T(-7.4, 15.0), T(-8.6, 22.0), T(-8.6, 26.6)])
    # pecs: near (middle of the cut-out) and far (toward the front), lit tops, shadow beneath
    tor.poly(SKIN_D, [T(-6.8, 18.2), T(1.6, 16.4), T(2.4, 17.6), T(-6.0, 19.6)]); keep(tor)
    tor.poly(SKIN_D, [T(3.4, 16.2), T(11.4, 16.8), T(11.6, 18.2), T(3.6, 17.6)]); keep(tor)
    tor.poly(SKIN_L, [T(-5.4, 21.4), T(1.4, 19.6), T(10.6, 19.6), T(10.8, 22.6), T(-4.6, 24.0)])
    # midline (sternum to navel) and two ab grooves
    tor.poly(SKIN_D, [T(2.4, 13.0), T(3.4, 13.0), T(3.0, 22.0), T(2.0, 22.0)]); keep(tor)       # sternum, between the pecs
    for v in (11.0,):
        tor.poly(SKIN_D, [T(-3.2, v - 0.1), T(8.2, v + 0.4), T(8.2, v + 1.5), T(-3.2, v + 1.0)]); keep(tor)
    # trunks: black satin, red waistband
    trunks = [T(-10.4, 5.4), T(-10.6, -0.5), T(-9.4, -6.8), T(8.8, -6.8), T(10.2, -1.0), T(10.0, 5.2)]
    tor.poly(A_M, trunks, outline=True)
    tor.poly(A_D, [T(-10.4, 5.4), T(-10.6, -0.5), T(-9.4, -6.8), T(-6.4, -6.8), T(-7.2, 5.4)])
    tor.poly(B_M, [T(-10.4, 3.4), T(10.0, 3.2), T(10.0, 6.4), T(-10.2, 6.6)], outline=True)
    parts.append(tor)

    # ================= head: thick neck, bald skull, heavy brow, flat nose, short full beard
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    H = lambda x, y: hb.along(1.0 + y / HL_, x)  # x forward, y up from the head centre
    hd.poly(SKIN, [H(-6.0, -5.6), H(2.4, -8.6), H(4.4, -9.6), H(4.6, -14.6), H(-7.4, -14.6), H(-8.2, -9.0)], outline=True)
    hd.poly(SKIN, [H(-6.0, -12.4), H(3.6, -12.4), H(4.2, -16.0), H(-7.2, -16.0)])           # neck root: no ink, sinks into the traps
    skull = [H(-7.8, 0.6), H(-6.4, 6.0), H(-1.0, 8.9), H(4.8, 7.4), H(7.6, 2.8),
             H(8.9, -1.6), H(7.6, -4.4), H(6.8, -7.8), H(2.6, -9.4), H(-1.6, -7.8), H(-6.0, -3.6)]
    hd.poly(SKIN, skull, outline=True)
    hd.poly(SKIN_D, [H(-7.8, 0.6), H(-6.0, -3.6), H(-2.6, -6.6), H(-4.6, -0.4), H(-7.2, 4.0)])             # back of the skull
    hd.poly(SKIN_L, [H(-2.4, 7.8), H(1.6, 8.4), H(5.2, 6.6), H(6.6, 3.8), H(3.2, 4.4), H(-1.2, 5.6)])
    hd.poly(HAIR_D, [H(3.2, 3.6), H(7.8, 3.0), H(8.0, 2.2), H(3.4, 2.6)])                              # heavy brow
    hd.poly(INK, [H(4.8, 2.2), H(6.8, 2.0), H(6.7, 0.4), H(4.9, 0.6)])                                # near eye, deep under the brow
    beard = [H(0.6, -0.8), H(3.0, -3.2), H(5.6, -3.0), H(8.2, -3.4), H(7.8, -7.0), H(6.0, -10.4), H(1.4, -10.6), H(-0.8, -7.4)]
    hd.poly(HAIR, beard, outline=True)
    hd.poly(HAIR_D, [H(0.6, -0.8), H(1.6, -2.0), H(3.0, -10.2), H(1.4, -10.6), H(-0.8, -7.4)])
    hd.poly(SKIN_D, [H(-3.6, 1.6), H(-1.8, 1.8), H(-1.2, -1.2), H(-2.2, -2.6), H(-3.6, -1.6)])             # ear (thick, a fighter's)
    hd.poly(INK, [H(4.4, -5.2), H(7.8, -5.0), H(7.8, -5.9), H(4.6, -6.0)]); keep(hd)                       # mouth line in the beard
    parts.append(hd)

    # ================= arms: big deltoid caps, biceps / triceps, taped wrists, red gloves
    for sh, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        near = side == "n"
        ub = Bone(sv(sh), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh, el, ub, side=side)
        st = D["uarm"]
        ua.poly(SKIN, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(SKIN, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)   # far side: mostly behind the chest
        band(ua, SKIN_D, ub, st, 0.0, 1.05, 0.0, 0.32, near_only=True)
        band(ua, SKIN_L, ub, st, 0.06, 0.80, 0.60, 0.88, near_only=True)                 # deltoid and biceps
        if near:                                                                          # tattoo armband
            band(ua, HAIR_D, ub, st, 0.56, 0.66, 0.0, 1.0, inflate=-0.3); keep(ua)
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        st = D["farm"]
        fa.poly(SKIN, prof(fb, st, 0.06), outline=True)
        cap(fa, SKIN, fb, 0.0, *D["elbow"], 0.16, *W(st, 0.16))
        band(fa, SKIN_D, fb, st, 0.0, 0.86, 0.0, 0.30, near_only=True)
        band(fa, WHITE, fb, st, 0.68, 0.88, 0.0, 1.0, inflate=0.5, outline=True)       # hand tape
        # glove: a padded mitt, knuckles forward, thumb along the top, laced cuff
        k = 1.0 / fb.L; g0 = 0.86
        G = lambda d, a: fb.along(g0 + d * k, a)
        glove = [G(0.0, 4.4), G(2.2, 5.0), G(7.6, 4.8), G(10.2, 2.6), G(10.4, -1.8), G(8.6, -4.6), G(2.2, -4.8), G(0.0, -4.4)]
        fa.poly(B_M, glove, outline=True)
        fa.poly(B_D, [G(0.0, -4.4), G(2.2, -4.8), G(8.6, -4.6), G(10.4, -1.8), G(10.2, -0.6), G(0.6, -1.8)])
        fa.poly(B_L, [G(2.6, 4.2), G(7.2, 4.0), G(8.8, 2.0), G(3.0, 2.2)], near_only=True)
        # weighted brass knuckles: a dark metal bar across the knuckles, proud of the glove
        fa.poly(A_M, [G(7.4, 5.4), G(10.9, 4.0), G(11.6, -0.4), G(11.0, -4.2), G(7.6, -5.4), G(6.8, -1.0)], outline=True)
        parts.append(fa)

    # ================= legs: trunks over the thighs, bare knees, high-top boots, separate feet
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = D["thigh"]
        th.poly(SKIN, prof(tbn, st, 0.42), outline=True)
        band(th, SKIN_D, tbn, st, 0.60, 1.0, 0.0, 0.30, near_only=True)
        # trunk leg: loose satin, flared hem; its top is a cap (no ink) in the trunks
        tl = [(t, f + 0.7 + 0.6 * t, b + 0.7 + 0.6 * t) for t, f, b in st if t <= 0.45] + [(0.48, 7.9, 6.9)]
        th.poly(A_M, prof(tbn, tl, 0.06), outline=True)
        cap(th, A_M, tbn, 0.0, *D["hip"], 0.14, *W(tl, 0.14)); th.nearonly.add(len(th.polys) - 1)
        band(th, A_D, tbn, tl, 0.0, 0.48, 0.0, 0.34, near_only=True)
        band(th, B_M, tbn, tl, 0.02, 0.48, 0.48, 0.60, near_only=True)                   # red side stripe
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = D["calf"]
        sh_.poly(SKIN, prof(sb, st, 0.06, 0.50), outline=True)
        cap(sh_, SKIN, sb, 0.0, *D["knee"], 0.16, *W(st, 0.16))
        sh_.poly(A_M, prof(sb, st, 0.44, inflate=0.7), outline=True)                     # boot shaft
        band(sh_, A_D, sb, st, 0.44, 1.04, 0.0, 0.32, inflate=0.7, near_only=True)
        band(sh_, B_M, sb, st, 0.44, 0.50, 0.0, 1.0, inflate=0.9); keep(sh_)            # red boot top
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        # authored around the stance foot: ankle at (0, ah), ball on the floor
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        boot = [Fp(-3.4, 0.0), Fp(8.4, 0.0), Fp(8.9, 1.2), Fp(7.4, 2.8), Fp(3.4, 5.0), Fp(0.0, 6.6), Fp(-3.4, 6.2), Fp(-4.0, 2.4)]
        fo.poly(A_M, boot, outline=True)
        fo.poly(A_M, [Fp(-3.0, 4.6), Fp(2.4, 4.6), Fp(2.8, 8.2), Fp(-3.2, 8.2)])                       # cap over the shaft seam
        fo.poly(A_D, [Fp(-3.4, 0.0), Fp(8.4, 0.0), Fp(8.8, 0.9), Fp(-3.8, 1.0)])                       # sole
        parts.append(fo)
    return parts

BUILDERS = {"JACK": build_jack}

def build(ch, J, style):
    parts = BUILDERS[ch.get("model", ch["name"])](ch, J, style)
    return parts

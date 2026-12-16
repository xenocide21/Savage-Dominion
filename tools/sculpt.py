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

# ------------------------------------------------------------------ VERA
# a lean, athletic grappler: narrower shoulders than Jack, a real waist, wider hips
VERA = dict(
    uarm=[(0.00, 3.9, 4.2), (0.18, 4.1, 3.8), (0.40, 3.4, 3.4), (0.60, 3.5, 3.1), (0.82, 2.9, 2.7), (1.00, 2.5, 2.5), (1.08, 2.4, 2.4)],
    delt=(4.1, 4.3),
    farm=[(-0.04, 2.6, 2.7), (0.14, 3.2, 3.0), (0.40, 2.9, 2.6), (0.70, 2.4, 2.2), (0.86, 2.2, 2.1)],
    elbow=(2.5, 2.7),
    thigh=[(0.00, 5.6, 6.4), (0.18, 5.6, 5.8), (0.45, 5.0, 4.8), (0.72, 4.2, 3.9), (0.92, 3.7, 3.4), (1.04, 3.5, 3.3)],
    hip=(5.0, 5.6),
    calf=[(0.00, 3.6, 3.5), (0.16, 3.6, 4.2), (0.32, 3.4, 4.5), (0.50, 3.1, 3.9), (0.70, 2.8, 3.1), (0.94, 2.7, 2.8), (1.04, 2.8, 2.9)],
    knee=(3.8, 3.7),
)

def build_vera(ch, J, style):
    B = ch["body"]
    D = VERA
    sv = lambda j: (J[j][0], J[j][1])
    parts = []

    # ================= torso: fitted sleeveless top (charcoal), belt, olive trousers; 3/4 view
    tb = Bone(sv(0), sv(1)); L = tb.L
    tor = new_part("torso", 0, 1, tb, depth=0)
    T = lambda u, v: tb.along(v / L, u)          # u forward, v up from the pelvis joint
    # two convex pieces (each polygon is drawn as its hull): the chest with the bust in
    # profile at the front, and a narrow waist below it; a seam fill joins them
    chest = [T(-8.2, 22.0), T(-8.8, 18.4), T(-7.0, 13.4), T(-5.0, 10.4), T(5.4, 10.4), T(9.4, 11.4), T(12.2, 13.4),
             T(13.0, 16.0), T(12.0, 18.8), T(8.0, 21.4), T(3.4, 23.6), T(-2.8, 24.2), T(-7.0, 23.4)]
    waist = [T(-4.9, 11.2), T(-4.4, 7.2), T(-5.6, 3.0), T(5.2, 3.0), T(4.4, 7.2), T(5.0, 11.2)]
    tor.poly(A_M, chest, outline=True)
    tor.poly(A_M, waist, outline=True)
    tor.poly(A_M, [T(-4.4, 10.0), T(4.8, 10.0), T(4.8, 11.8), T(-4.4, 11.8)])               # seam fill
    tor.poly(A_D, [T(-8.2, 22.0), T(-8.8, 18.4), T(-7.0, 13.4), T(-5.0, 10.4), T(-3.2, 10.4), T(-4.6, 15.0), T(-5.8, 21.8)])
    tor.poly(A_D, [T(-4.9, 11.2), T(-4.4, 7.2), T(-5.6, 3.0), T(-3.4, 3.0), T(-2.6, 11.2)])
    tor.poly(A_L, [T(3.0, 16.8), T(7.4, 19.0), T(11.8, 18.4), T(12.6, 16.2), T(8.4, 15.4)])                  # top of the bust lit
    tor.poly(A_D, [T(4.2, 11.4), T(10.2, 12.4), T(11.8, 13.8), T(5.0, 13.0)]); keep(tor)                     # shadow beneath it
    tor.poly(SKIN, [T(-2.0, 24.0), T(3.6, 23.4), T(3.0, 20.8), T(0.4, 19.8), T(-1.4, 21.2)])
    tor.poly(SKIN_D, [T(-2.0, 24.0), T(-0.4, 23.8), T(-0.2, 21.4), T(-1.4, 21.2)])
    # slim belt low on the hips
    tor.poly(A_D, [T(-7.2, 3.8), T(6.8, 3.6), T(7.4, 1.4), T(-7.8, 1.6)], outline=True)
    tor.poly(A_L, [T(2.8, 3.4), T(4.8, 3.3), T(4.9, 1.6), T(2.8, 1.7)]); keep(tor)
    # trousers over the hips: waist out to a rounded hip and seat, a short rise
    tr = [T(-7.8, 1.8), T(-9.0, -1.2), T(-8.8, -4.4), T(-7.2, -6.8), T(-3.4, -7.6), T(3.0, -6.8), T(6.6, -4.6), T(8.0, -1.6), T(7.4, 1.6)]
    tor.poly(B_M, tr, outline=True)
    tor.poly(B_D, [T(-7.8, 1.8), T(-9.0, -1.2), T(-8.8, -4.4), T(-7.2, -6.8), T(-5.0, -7.2), T(-5.6, -1.4), T(-5.4, 1.8)])
    tor.poly(B_L, [T(4.2, 0.6), T(7.4, 0.0), T(7.0, -2.8), T(4.6, -2.2)])                    # front of the hip catches the light
    parts.append(tor)

    # ================= head: fair face, auburn hair pulled back tight, the braid behind
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    H = lambda x, y: hb.along(1.0 + y / HL_, x)
    hd.poly(SKIN, [H(-4.6, -5.4), H(1.8, -7.0), H(3.4, -8.0), H(3.6, -12.4), H(-5.0, -12.4), H(-5.6, -8.2)], outline=True)   # neck
    hd.poly(SKIN, [H(-4.4, -10.6), H(2.8, -10.6), H(3.2, -13.6), H(-5.0, -13.6)])                                          # neck root
    face = [H(-5.6, 0.6), H(-4.8, 5.4), H(-0.6, 7.6), H(4.0, 6.6), H(6.2, 3.2), H(7.0, 0.0), H(6.6, -2.6),
            H(5.6, -4.8), H(3.4, -6.8), H(0.4, -6.6), H(-2.6, -4.2), H(-5.0, -2.2)]
    hd.poly(SKIN, face, outline=True)
    hd.poly(SKIN_D, [H(-5.0, -2.2), H(-2.6, -4.2), H(0.4, -6.6), H(1.2, -5.4), H(-1.2, -2.2), H(-3.4, 0.2)])             # jaw shadow
    hd.poly(SKIN_L, [H(3.0, 2.2), H(5.8, 1.6), H(6.4, -0.6), H(4.0, -0.4)])                                               # cheekbone
    hair = [H(-6.4, 0.6), H(-5.6, 5.8), H(-1.4, 8.4), H(3.4, 7.8), H(6.2, 4.8), H(5.6, 3.6), H(2.2, 4.6),
            H(-1.4, 3.2), H(-2.6, -0.8), H(-4.4, -3.2), H(-6.0, -1.8)]
    hd.poly(HAIR, hair, outline=True)
    hd.poly(HAIR_D, [H(-6.4, 0.6), H(-6.0, -1.8), H(-4.4, -3.2), H(-2.6, -0.8), H(-3.4, 2.4), H(-5.4, 4.0)])
    hd.poly(HAIR_L, [H(-2.2, 7.6), H(2.6, 7.4), H(5.0, 5.6), H(1.4, 5.8), H(-1.8, 6.2)])
    hd.poly(HAIR_D, [H(3.4, 2.6), H(6.0, 2.2), H(6.0, 1.6), H(3.4, 1.9)]); keep(hd)                                      # brow
    hd.poly(INK, [H(4.2, 1.4), H(5.6, 1.2), H(5.6, 0.2), H(4.3, 0.3)]); keep(hd)                                         # eye
    hd.poly(SKIN_D, [H(5.0, -3.4), H(6.6, -3.0), H(6.4, -3.8), H(5.0, -4.0)]); keep(hd)                                 # lips
    hd.poly(SKIN_D, [H(-2.8, 0.6), H(-1.4, 0.8), H(-1.0, -1.4), H(-2.6, -2.0)]); keep(hd)                               # ear
    parts.append(hd)
    # braid: from behind the ear forward over the near shoulder and down the chest, in two plaited
    # pieces, tied off with a black band
    for a_, b_, t0, t1, w0, w1, nm, tie in ((3, 16, 0.45, 1.06, 2.9, 2.6, "braid0", False), (16, 17, -0.04, 1.0, 2.6, 1.7, "braid1", True)):
        bb = Bone(sv(a_), sv(b_))
        br = new_part(nm, a_, b_, bb, depth=3)          # draped over the near shoulder: on top of the upper arm
        st = [(t0, w0, w0), ((t0 + t1) / 2, (w0 + w1) / 2 + 0.3, (w0 + w1) / 2 + 0.3), (t1, w1, w1)]
        br.poly(HAIR, prof(bb, st, t0, t1), outline=True)
        n = 1
        for i in range(n):
            u = t0 + (t1 - t0) * (i + 0.5) / n
            br.poly(HAIR_D, [bb.along(u - 0.05, -w0 * 0.9), bb.along(u + 0.06, w0 * 0.9), bb.along(u + 0.12, w0 * 0.9), bb.along(u + 0.02, -w0 * 0.9)]); keep(br)
        if tie:
            br.poly(A_D, prof(bb, [(0.80, 1.9, 1.9), (0.92, 1.9, 1.9)], 0.80, 0.92, inflate=0.4)); keep(br)
            br.poly(HAIR, [bb.along(0.92, -1.6), bb.along(0.92, 1.6), bb.along(1.22, 0.8), bb.along(1.26, -1.2)], outline=True)
        parts.append(br)

    # ================= arms: bare, toned; red armband on the rear arm; fingerless gloves
    for sh, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        near = side == "n"
        ub = Bone(sv(sh), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh, el, ub, side=side)
        st = D["uarm"]
        ua.poly(SKIN, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(SKIN, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)
        band(ua, SKIN_D, ub, st, 0.0, 1.05, 0.0, 0.32, near_only=True)
        band(ua, SKIN_L, ub, st, 0.08, 0.78, 0.62, 0.88, near_only=True)
        if near:
            band(ua, HAIR, ub, st, 0.64, 0.78, 0.0, 1.0, inflate=0.4, outline=True); keep(ua)   # the red armband
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        st = D["farm"]
        fa.poly(SKIN, prof(fb, st, 0.06), outline=True)
        cap(fa, SKIN, fb, 0.0, *D["elbow"], 0.16, *W(st, 0.16))
        band(fa, SKIN_D, fb, st, 0.0, 0.86, 0.0, 0.30, near_only=True)
        # fingerless glove: black, the fingers bare at the front
        k = 1.0 / fb.L; g0 = 0.84
        G = lambda d, a: fb.along(g0 + d * k, a)
        fist = [G(0.0, 3.0), G(1.8, 3.4), G(5.2, 3.2), G(6.8, 1.6), G(6.8, -1.6), G(5.2, -3.0), G(1.8, -3.2), G(0.0, -3.0)]
        fa.poly(A_M, fist, outline=True)
        fa.poly(SKIN, [G(5.0, 3.1), G(6.8, 1.6), G(6.8, -1.6), G(5.0, -2.9)])                    # bare fingers
        fa.poly(A_D, [G(0.0, -3.0), G(1.8, -3.2), G(5.0, -2.9), G(5.0, -0.8), G(0.4, -1.0)], near_only=True)
        parts.append(fa)

    # ================= legs: olive trousers, knee pads, black boots, thigh holster (near)
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        near = side == "n"
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = D["thigh"]
        th.poly(B_M, prof(tbn, st, 0.06), outline=True)
        cap(th, B_M, tbn, 0.0, *D["hip"], 0.14, *W(st, 0.14)); th.nearonly.add(len(th.polys) - 1)
        band(th, B_D, tbn, st, 0.0, 1.04, 0.0, 0.30, near_only=True)
        band(th, B_L, tbn, st, 0.10, 0.70, 0.74, 0.90, near_only=True)
        if near:    # drop-leg holster: two straps round the thigh, the holster on the outside
            band(th, A_D, tbn, st, 0.18, 0.23, 0.0, 1.0, inflate=0.3); keep(th)
            band(th, A_D, tbn, st, 0.44, 0.49, 0.0, 1.0, inflate=0.3); keep(th)
            band(th, A_M, tbn, st, 0.14, 0.58, 0.28, 0.66, inflate=0.6, outline=True); keep(th)
        else:       # cargo pocket
            band(th, B_D, tbn, st, 0.40, 0.66, 0.36, 0.72); keep(th)
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = D["calf"]
        sh_.poly(B_M, prof(sb, st, 0.06, 0.62), outline=True)
        cap(sh_, B_M, sb, 0.0, *D["knee"], 0.16, *W(st, 0.16))
        band(sh_, B_D, sb, st, 0.06, 0.62, 0.0, 0.32, near_only=True)
        sh_.poly(A_M, prof(sb, st, 0.56, inflate=0.6), outline=True)                    # boot shaft
        band(sh_, A_D, sb, st, 0.56, 1.04, 0.0, 0.32, inflate=0.6, near_only=True)
        # knee pad: a black shell over the front of the knee
        kp = [sb.along(-0.16, 1.6), sb.along(-0.18, 4.8), sb.along(-0.02, 5.6), sb.along(0.16, 4.8), sb.along(0.20, 1.8)]
        sh_.poly(A_M, kp, outline=True); keep(sh_)
        sh_.poly(A_L, [sb.along(-0.12, 4.2), sb.along(-0.02, 5.0), sb.along(0.10, 4.4), sb.along(0.00, 3.6)], near_only=True); keep(sh_)
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        boot = [Fp(-3.0, 0.0), Fp(7.6, 0.0), Fp(8.1, 1.2), Fp(6.6, 2.6), Fp(3.0, 4.6), Fp(0.0, 6.2), Fp(-3.0, 5.8), Fp(-3.6, 2.2)]
        fo.poly(A_M, boot, outline=True)
        fo.poly(A_M, [Fp(-2.8, 4.4), Fp(2.2, 4.4), Fp(2.6, 7.8), Fp(-3.0, 7.8)])
        fo.poly(A_D, [Fp(-3.0, 0.0), Fp(7.6, 0.0), Fp(8.0, 1.0), Fp(-3.4, 1.0)])
        parts.append(fo)

    # ================= the sidearm: a black P226-style pistol on the gun bone (grip -> muzzle);
    # across + is "up" when it points forward, so the grip hangs on the - side
    gb = Bone(sv(18), sv(19)); gL = gb.L or 1.0
    gun = new_part("gun", 18, 19, gb, depth=4)
    Gp = lambda d, a: gb.along(d / gL, a)
    gun.poly(A_D, [Gp(-1.2, 1.6), Gp(7.6, 1.6), Gp(7.8, 0.0), Gp(5.4, -0.6), Gp(1.8, -0.6), Gp(1.2, -4.6), Gp(-1.0, -4.8), Gp(-1.6, -0.6)], outline=True)
    parts.append(gun)
    return parts

# ------------------------------------------------------------------ LUNA
# LUNA REYES, THE TEMPEST - capoeira.  A dancer's build: long legs, short torso, narrow
# shoulders, a real waist.  Read at a glance by a high crown ponytail of thick locs that
# whips through her spins, a hot-pink halter crop top and headwrap, a flared white skirt
# with a pink hem over crimson briefs, a crimson capoeira cord knotted at the hip whose
# tails fly with the skirt, and white wraps on hands and ankles over bare feet.
# The navalha is a square-tipped straight razor with a crimson handle (gun joints 18-19):
# folded under a black strap on the near thigh, it unfolds into her rear hand when drawn.
LUNA = dict(
    uarm=[(0.00, 3.4, 3.7), (0.18, 3.6, 3.3), (0.40, 2.9, 2.9), (0.60, 3.0, 2.7), (0.82, 2.5, 2.3), (1.00, 2.1, 2.1), (1.08, 2.0, 2.0)],
    delt=(3.7, 3.8),
    farm=[(-0.04, 2.2, 2.3), (0.14, 2.8, 2.6), (0.40, 2.5, 2.2), (0.70, 2.0, 1.8), (0.86, 1.8, 1.7)],
    elbow=(2.1, 2.3),
    # thigh: the glute and hamstring behind the hip, the quad bulging high at the front,
    # tapering to a narrow knee
    thigh=[(0.00, 5.4, 6.6), (0.14, 5.9, 6.2), (0.32, 5.4, 5.2), (0.56, 4.5, 4.2), (0.78, 3.6, 3.4), (0.94, 3.1, 3.1), (1.04, 3.2, 3.1)],
    hip=(5.2, 6.0),
    # calf: muscle high at the back, a long taper to a slim ankle
    calf=[(0.00, 3.2, 3.1), (0.10, 3.1, 3.8), (0.28, 2.9, 4.5), (0.46, 2.5, 3.9), (0.66, 2.0, 2.7), (0.84, 1.8, 1.9), (1.04, 2.0, 2.1)],
    knee=(3.3, 3.1),
)

def build_luna(ch, J, style):
    B = ch["body"]
    D = LUNA
    sv = lambda j: (J[j][0], J[j][1])
    parts = []

    # ================= torso: halter crop top, bare midriff with a real waist, white waistband
    # and crimson cord at the hips, crimson briefs (only seen when the skirt flies up)
    tb = Bone(sv(0), sv(1)); L = tb.L
    tor = new_part("torso", 0, 1, tb, depth=0)
    T = lambda u, v: tb.along(v / L, u)          # u forward, v up from the pelvis joint
    # ribcage tapering in to the waist, pelvis flaring out to the hips: two convex pieces
    tor.poly(SKIN, [T(-6.2, 14.6), T(6.0, 14.6), T(4.6, 8.4), T(-4.4, 8.4)], outline=True)
    tor.poly(SKIN, [T(-4.6, 9.0), T(4.8, 9.0), T(7.6, 2.4), T(-7.8, 2.4)], outline=True)
    tor.poly(SKIN, [T(-4.2, 8.0), T(4.4, 8.0), T(4.4, 9.6), T(-4.2, 9.6)])                      # seam fill
    tor.poly(SKIN_D, [T(-6.2, 14.6), T(-3.8, 14.6), T(-2.6, 8.6), T(-3.0, 2.6), T(-7.8, 2.4), T(-4.4, 8.4)])   # flank in shadow
    tor.poly(SKIN_L, [T(2.6, 13.0), T(5.0, 13.2), T(4.0, 9.2), T(2.4, 9.0)]); keep(tor)         # front of the ribs lit
    # the halter top: bust in profile at the front, cut high above the waist
    top = [T(-7.6, 22.4), T(-8.2, 18.8), T(-6.8, 14.8), T(-5.4, 13.4), T(5.0, 13.4), T(8.8, 14.0), T(11.4, 15.6),
           T(12.0, 17.8), T(10.8, 20.2), T(7.2, 22.2), T(3.0, 23.4), T(-2.6, 23.8), T(-6.8, 23.4)]
    tor.poly(B_M, top, outline=True)
    tor.poly(B_D, [T(-7.6, 22.4), T(-8.2, 18.8), T(-6.8, 14.8), T(-5.4, 13.4), T(-3.6, 13.4), T(-4.8, 17.6), T(-5.8, 22.6)])
    tor.poly(B_L, [T(3.2, 17.6), T(7.4, 19.6), T(11.0, 19.0), T(11.6, 17.0), T(7.8, 16.2)]); keep(tor)    # the bust catches the light
    tor.poly(B_D, [T(-5.4, 13.4), T(8.8, 14.0), T(9.4, 15.0), T(-5.6, 14.6)]); keep(tor)                   # crimson trim on the hem
    # halter neck: the strap rises from the top to the back of the neck, shoulders left bare
    tor.poly(SKIN, [T(-2.2, 24.6), T(3.4, 24.0), T(2.8, 21.6), T(0.0, 20.6), T(-1.8, 21.8)])
    # crimson briefs low on the pelvis
    tor.poly(B_D, [T(-7.6, 2.6), T(7.4, 2.6), T(8.0, -0.6), T(5.6, -3.8), T(1.6, -4.8), T(-2.8, -4.2), T(-7.4, -2.4)], outline=True); keep(tor)
    parts.append(tor)
    skp = new_part("skirt", 0, 1, tb, depth=2)
    # THE SKIRT: its own piece on the pelvis bone, drawn in front of both thighs (cloth over
    # the legs, which come out from under the hem).  A wrap skort, sewn as one garment on the pelvis so it can never come apart.
    # The body is an A-line from the waistband round the back and sides to the front
    # underlap; the wrap panel crosses over it from the front of the waist in a diagonal edge
    # down to the hem, with a button line along that edge.  Only the lower front corner of the
    # wrap panel is left open here: the same panel is drawn again on the front thigh, lying
    # exactly over this one at rest, and a front kick lifts it off that corner (the briefs show).
    WRAP = [(4.6, 1.6), (8.4, 1.6), (9.6, -2.0), (11.4, -7.4), (5.0, -9.0), (-2.4, -9.8), (0.2, -4.0)]
    skp.poly(A_M, [T(-8.6, 1.8), T(8.0, 1.8), T(9.4, -2.4), T(4.6, -3.0), T(2.2, -9.0), T(-4.0, -9.2), T(-12.2, -8.0), T(-10.2, -1.6)], outline=True)
    skp.poly(A_D, [T(-8.6, 1.8), T(-7.0, 1.8), T(-8.6, -8.4), T(-12.2, -8.0), T(-10.2, -1.6)])          # the back edge in shadow
    skp.poly(B_M, [T(2.2, -9.0), T(-4.0, -9.2), T(-12.2, -8.0), T(-12.0, -7.2), T(-4.0, -8.4), T(2.4, -8.2)]); keep(skp)   # pink hem
    # the underlap in the wrap panel's shadow, along its diagonal edge
    skp.poly(A_D, [T(3.0, 1.6), T(4.4, 1.6), T(-2.6, -9.4), T(-4.0, -9.2)]); keep(skp)
    # the wrap panel's upper half, fixed at the waist (the thigh's copy lies over it)
    skp.poly(A_M, [T(x, y) for x, y in WRAP if y > -3.4] + [T(9.2, -3.2), T(0.6, -3.2)], outline=True)
    # white waistband with the crimson cord over it
    skp.poly(A_M, [T(-8.2, 4.6), T(7.9, 4.6), T(8.4, 1.4), T(-8.6, 1.4)], outline=True); keep(skp)
    skp.poly(A_D, [T(-8.2, 4.6), T(-5.6, 4.6), T(-5.8, 1.4), T(-8.6, 1.4)])
    skp.poly(B_D, [T(-8.3, 3.6), T(8.0, 3.6), T(8.1, 2.4), T(-8.4, 2.4)]); keep(skp)
    skp.poly(B_D, [T(6.6, 4.2), T(8.6, 4.2), T(8.6, 1.4), T(6.6, 1.4)], outline=True); keep(skp)                 # the cord's knot
    parts.append(skp)

    # ================= head: small and fine-featured; locs swept up under a pink headwrap
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    k = 0.93
    H = lambda x, y: hb.along(1.0 + (y * k) / HL_, x * k)
    hd.poly(SKIN, [H(-4.4, -5.6), H(1.6, -7.0), H(3.0, -8.2), H(3.2, -13.2), H(-4.6, -13.2), H(-5.0, -8.4)], outline=True)   # long neck
    hd.poly(SKIN_D, [H(-4.4, -5.6), H(-2.2, -6.2), H(-2.6, -13.2), H(-4.6, -13.2), H(-5.0, -8.4)])
    face = [H(-5.0, 0.8), H(-4.4, 5.2), H(-0.6, 7.2), H(3.8, 6.4), H(5.8, 3.6), H(6.4, 1.8), H(7.8, -0.6),
            H(6.8, -2.4), H(6.6, -4.2), H(5.0, -6.0), H(2.6, -6.8), H(-0.2, -6.2), H(-2.8, -3.8), H(-4.8, -1.6)]
    hd.poly(SKIN, face, outline=True)
    hd.poly(SKIN_D, [H(-4.8, -1.6), H(-2.8, -3.8), H(-0.2, -6.2), H(1.2, -5.2), H(-1.0, -2.0), H(-3.2, 0.6)])     # jaw shadow
    hd.poly(SKIN_L, [H(3.2, 2.2), H(6.0, 1.4), H(6.6, -0.6), H(4.0, -0.4)]); keep(hd)                            # high cheekbone
    # locs: tight to the skull, swept up and back into the crown
    hair = [H(-6.0, 0.6), H(-5.6, 6.0), H(-1.8, 8.8), H(2.6, 8.6), H(5.6, 6.0), H(5.8, 4.4), H(2.6, 5.0),
            H(-0.6, 3.6), H(-2.2, -0.2), H(-3.8, -3.4), H(-5.8, -2.0)]
    hd.poly(HAIR, hair, outline=True)
    hd.poly(HAIR_D, [H(-6.0, 0.6), H(-5.8, -2.0), H(-3.8, -3.4), H(-2.2, -0.2), H(-3.0, 2.8), H(-5.2, 4.2)])
    # the pink headwrap: a wide band from the hairline back over the crown
    hd.poly(B_M, [H(4.0, 6.8), H(5.8, 5.6), H(5.2, 4.2), H(0.4, 6.6), H(-3.6, 7.0), H(-2.8, 8.8), H(1.4, 9.2)], outline=True); keep(hd)
    # fierce eye: white, dark iris, a winged liner line; heavy brow; crimson lips; hoop earring
    hd.poly(HAIR_D, [H(3.0, 3.4), H(6.4, 3.0), H(6.4, 2.2), H(3.2, 2.6)]); keep(hd)                              # brow
    hd.poly(WHITE, [H(3.8, 1.8), H(6.2, 1.6), H(6.2, 0.4), H(3.9, 0.5)]); keep(hd)
    hd.poly(INK, [H(5.0, 1.8), H(6.2, 1.7), H(6.2, 0.4), H(5.1, 0.4)]); keep(hd)
    hd.poly(INK, [H(2.6, 2.0), H(3.9, 1.9), H(3.9, 1.4), H(2.6, 2.4)]); keep(hd)                                 # liner wing
    hd.poly(B_D, [H(5.6, -2.6), H(7.0, -2.6), H(7.0, -4.2), H(5.4, -4.2)]); keep(hd)                            # crimson lips
    hd.poly(SKIN_D, [H(-2.6, 0.8), H(-1.2, 1.0), H(-0.8, -1.4), H(-2.4, -1.8)]); keep(hd)                       # ear
    hd.poly(A_L, [H(-2.6, -2.0), H(-0.8, -2.2), H(-1.2, -4.6), H(-2.6, -4.4)]); keep(hd)                        # silver hoop
    # the crown knot where the locs are gathered, bound in pink
    hd.poly(HAIR, [H(-4.8, 6.0), H(-2.6, 9.4), H(0.6, 10.4), H(1.4, 8.4), H(-1.6, 6.4)], outline=True); keep(hd)
    parts.append(hd)

    # ponytail: the locs rise from the crown knot (joint 16) and fall heavy behind (to joint 17);
    # thick enough to read as her outline, split into locs at the ends
    bb = Bone(sv(3), sv(16))
    tl = new_part("tail0", 3, 16, bb, depth=1)
    tl.poly(HAIR, prof(bb, [(0.50, 2.6, 2.6), (0.80, 3.2, 3.2), (1.10, 3.6, 3.6)], 0.50, 1.10), outline=True)
    tl.poly(B_M, prof(bb, [(0.62, 2.9, 2.9), (0.76, 3.1, 3.1)], 0.62, 0.76, inflate=0.4), outline=True); keep(tl)   # pink wrap
    parts.append(tl)
    bb = Bone(sv(16), sv(17))
    tl = new_part("tail1", 16, 17, bb, depth=1)
    st = [(-0.08, 3.6, 3.6), (0.36, 4.4, 4.0), (0.78, 4.0, 3.6), (0.96, 3.4, 3.2)]
    tl.poly(HAIR, prof(bb, st, -0.06, 0.96), outline=True)
    tl.poly(HAIR_D, prof(bb, st, 0.0, 0.96, frac=(0.0, 0.30)))
    for a_, ln in ((-1.8, 1.18), (1.8, 1.12)):                                       # loose ends
        tl.poly(HAIR, [bb.along(0.90, a_ - 1.2), bb.along(0.90, a_ + 1.2), bb.along(ln, a_ + 0.3), bb.along(ln, a_ - 0.4)], outline=True); keep(tl)
    parts.append(tl)

    # ================= arms: slim, bare; crimson armlet on the rear arm; white hand wraps
    for sh, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        near = side == "n"
        ub = Bone(sv(sh), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh, el, ub, side=side)
        st = D["uarm"]
        ua.poly(SKIN, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(SKIN, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)
        band(ua, SKIN_D, ub, st, 0.0, 1.05, 0.0, 0.32, near_only=True)
        band(ua, SKIN_L, ub, st, 0.06, 0.62, 0.60, 0.88, near_only=True)                       # deltoid and biceps lit
        if near:
            band(ua, B_D, ub, st, 0.58, 0.68, 0.0, 1.0, inflate=0.4, outline=True); keep(ua)
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        st = D["farm"]
        fa.poly(SKIN, prof(fb, st, 0.06), outline=True)
        cap(fa, SKIN, fb, 0.0, *D["elbow"], 0.16, *W(st, 0.16))
        band(fa, SKIN_D, fb, st, 0.0, 0.86, 0.0, 0.30, near_only=True)
        kk = 1.0 / fb.L; g0 = 0.84
        G = lambda d, a: fb.along(g0 + d * kk, a)
        hand = [G(0.0, 2.4), G(1.8, 2.8), G(4.8, 2.6), G(6.2, 1.2), G(6.2, -1.4), G(4.8, -2.6), G(1.8, -2.7), G(0.0, -2.4)]
        fa.poly(SKIN, hand, outline=True)
        fa.poly(A_M, [G(0.0, 2.4), G(1.8, 2.8), G(4.0, 2.7), G(4.0, -2.6), G(1.8, -2.7), G(0.0, -2.4)])       # the wrap over the palm and knuckles
        fa.poly(A_L, [G(0.6, 2.2), G(3.6, 2.4), G(3.6, 1.0), G(0.6, 1.0)], near_only=True)
        fa.poly(SKIN_D, [G(4.0, -2.6), G(4.8, -2.6), G(6.2, -1.4), G(6.2, -0.4), G(4.0, -0.6)], near_only=True)  # fingers curled under
        parts.append(fa)

    # ================= legs: bare and athletic; the skirt rides the thighs so a kick flips it up
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        near = side == "n"
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = D["thigh"]
        th.poly(SKIN, prof(tbn, st, 0.06), outline=True)
        cap(th, SKIN, tbn, 0.0, *D["hip"], 0.14, *W(st, 0.14)); th.nearonly.add(len(th.polys) - 1)
        band(th, SKIN_D, tbn, st, 0.0, 1.04, 0.0, 0.30, near_only=True)                           # hamstring in shadow
        band(th, SKIN_L, tbn, st, 0.14, 0.70, 0.66, 0.90, near_only=True)                         # the quad lit
        if near:
            # the black thigh strap with the folded navalha tucked under it (the handle shows)
            Q = lambda t, a_: tbn.along(t, a_)
            th.poly(INK, [Q(0.46, -6.0), Q(0.46, 5.9), Q(0.53, 5.6), Q(0.53, -5.6)]); keep(th)
            th.poly(B_D, [Q(0.36, 1.2), Q(0.36, 3.8), Q(0.66, 3.6), Q(0.66, 1.4)], outline=True); keep(th)
            th.poly(A_L, [Q(0.62, 1.4), Q(0.62, 3.6), Q(0.67, 3.6), Q(0.67, 1.4)]); keep(th)   # the steel at the folded end
        if near:
            # the wrap panel (see the skirt): its own piece on the front thigh, drawn over the skirt; authored in the pelvis's frame so at rest it lies
            # exactly over the torso's copy; carried by the front thigh, so it lifts on a kick
            wp = new_part("wrap", hp, kn, tbn, depth=2)
            wp.poly(A_M, [T(x, y) for x, y in WRAP], outline=True)
            wp.poly(A_L, [T(6.4, 0.6), T(8.4, 0.6), T(9.8, -6.6), T(8.0, -7.4)]); keep(wp)   # the front catches the light
            wp.poly(B_M, [T(11.4, -7.4), T(5.0, -9.0), T(-2.4, -9.8), T(-2.0, -9.0), T(5.0, -8.2), T(11.2, -6.6)]); keep(wp)   # pink hem
            for bx, by in ((3.4, -0.6), (1.8, -3.8)):                                                   # buttons along the edge
                wp.poly(B_M, [T(bx - 0.7, by + 0.7), T(bx + 0.7, by + 0.7), T(bx + 0.7, by - 0.7), T(bx - 0.7, by - 0.7)]); keep(wp)
            parts.append(wp)
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = D["calf"]
        sh_.poly(SKIN, prof(sb, st, 0.04, 1.04), outline=True)
        cap(sh_, SKIN, sb, 0.0, *D["knee"], 0.16, *W(st, 0.16))
        band(sh_, SKIN_D, sb, st, 0.06, 1.0, 0.0, 0.30, near_only=True)
        band(sh_, SKIN_L, sb, st, 0.10, 0.60, 0.58, 0.86, near_only=True)                        # shin lit
        sh_.poly(SKIN_L, [sb.along(-0.06, 1.6), sb.along(-0.08, 3.4), sb.along(0.06, 3.6), sb.along(0.08, 1.8)], near_only=True); keep(sh_)   # kneecap
        band(sh_, A_M, sb, st, 0.80, 1.02, 0.0, 1.0, inflate=0.4, outline=True); keep(sh_)       # ankle wrap
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        foot = [Fp(-2.8, 0.0), Fp(7.0, 0.0), Fp(7.6, 0.8), Fp(7.0, 1.8), Fp(4.4, 2.6), Fp(1.6, 4.2), Fp(-1.6, 4.6), Fp(-3.0, 3.4), Fp(-3.4, 1.4)]
        fo.poly(SKIN, foot, outline=True)
        fo.poly(SKIN_D, [Fp(-2.8, 0.0), Fp(7.0, 0.0), Fp(7.4, 0.8), Fp(-3.2, 0.8)])              # sole
        fo.poly(SKIN_L, [Fp(4.4, 2.4), Fp(6.8, 1.6), Fp(6.6, 1.0), Fp(4.2, 1.8)], near_only=True)    # top of the toes
        fo.poly(A_M, [Fp(-1.8, 4.6), Fp(1.6, 4.2), Fp(3.0, 3.2), Fp(1.4, 1.0), Fp(-0.4, 1.4), Fp(-1.6, 3.0)]); keep(fo)   # wrap over the arch
        parts.append(fo)

    # ================= the navalha: a straight razor on the gun bone (grip -> tip), drawn behind
    # the fist so only the blade (and the handle's shoulder) shows past the knuckles.  The bone is
    # full length in the hand and nearly nothing in the holster, where it hides behind the thigh:
    # drawing it reads as the blade unfolding from the strap into her hand.
    # authored on a bone of the in-hand length (the stance bone is the folded stub), so the
    # outline and every proportion are right when it's open
    g0, g1 = sv(18), sv(19); dx, dy = g1[0] - g0[0], g1[1] - g0[1]; dl = math.hypot(dx, dy)
    if dl < 1e-3: dx, dy, dl = 0.0, -1.0, 1.0
    gL = ch["gun"]["barrel"]
    gb = Bone(g0, (g0[0] + dx / dl * gL, g0[1] + dy / dl * gL))
    gun = new_part("gun", 18, 19, gb, depth=0)
    Gs = lambda t, a_: gb.along(t, a_)       # fractions: the shape scales with the bone
    gun.poly(B_D, [Gs(-0.08, 1.5), Gs(0.47, 1.3), Gs(0.47, -1.5), Gs(-0.08, -1.7)], outline=True)        # crimson handle
    gun.poly(WHITE, [Gs(0.47, 1.1), Gs(1.00, 1.4), Gs(1.00, -1.2), Gs(0.86, -1.7), Gs(0.47, -1.0)], outline=True)   # blade: square tip, a slight belly on the edge
    gun.poly(A_D, [Gs(0.47, 1.1), Gs(1.00, 1.4), Gs(1.00, 0.7), Gs(0.47, 0.5)])                         # the spine
    gun.poly(INK, [Gs(0.48, 0.2), Gs(0.51, 0.2), Gs(0.51, -0.4), Gs(0.48, -0.4)]); keep(gun)              # pivot pin
    parts.append(gun)
    return parts

# ------------------------------------------------------------------ NALIN
# NALIN SORAYA, THE EIGHT LIMBS - Muay Thai.  Compact and powerful: square shoulders, a
# fighter's back and arms, thick conditioned shins.  Read at a glance by the red mongkhon round
# her head (its tail sticking out behind), the tight bun under it, red pra jiad bands trailing
# from both upper arms, chunky steel-banded forearm guards over white hand wraps, and wide
# black Thai shorts with a gold waistband and gold side panels.
NALIN = dict(
    uarm=[(0.00, 4.2, 4.5), (0.18, 4.5, 4.1), (0.40, 3.7, 3.6), (0.60, 3.8, 3.3), (0.82, 3.1, 2.9), (1.00, 2.6, 2.6), (1.08, 2.5, 2.5)],
    delt=(4.5, 4.7),
    farm=[(-0.04, 2.8, 2.9), (0.14, 3.4, 3.2), (0.40, 3.1, 2.8), (0.70, 2.6, 2.4), (0.86, 2.4, 2.3)],
    elbow=(2.8, 3.0),
    thigh=[(0.00, 6.0, 6.8), (0.16, 6.4, 6.4), (0.36, 5.8, 5.4), (0.60, 4.8, 4.4), (0.82, 3.9, 3.6), (0.94, 3.5, 3.3), (1.04, 3.5, 3.3)],
    hip=(5.6, 6.2),
    calf=[(0.00, 3.6, 3.5), (0.10, 3.6, 4.4), (0.28, 3.4, 5.1), (0.46, 3.0, 4.4), (0.66, 2.5, 3.1), (0.84, 2.2, 2.3), (1.04, 2.3, 2.4)],
    knee=(3.8, 3.6),
)

def build_nalin(ch, J, style):
    B = ch["body"]
    D = NALIN
    sv = lambda j: (J[j][0], J[j][1])
    parts = []
    RED = HAIR_L

    # ================= torso: black sports top, a hard bare midriff, Thai shorts on the hips
    tb = Bone(sv(0), sv(1)); L = tb.L
    tor = new_part("torso", 0, 1, tb, depth=0)
    T = lambda u, v: tb.along(v / L, u)
    tor.poly(SKIN, [T(-7.0, 15.0), T(6.6, 15.0), T(5.4, 8.6), T(-5.2, 8.6)], outline=True)          # ribcage to waist
    tor.poly(SKIN, [T(-5.4, 9.2), T(5.6, 9.2), T(8.0, 3.0), T(-8.2, 3.0)], outline=True)            # waist to hips
    tor.poly(SKIN, [T(-5.0, 8.2), T(5.2, 8.2), T(5.2, 9.8), T(-5.0, 9.8)])
    tor.poly(SKIN_D, [T(-7.0, 15.0), T(-4.6, 15.0), T(-3.4, 8.8), T(-3.6, 3.2), T(-8.2, 3.0), T(-5.2, 8.6)])
    tor.poly(SKIN_L, [T(2.6, 13.6), T(5.4, 13.8), T(4.6, 9.6), T(2.6, 9.4)]); keep(tor)
    for v in (8.0, 11.0):                                                                           # abs
        tor.poly(SKIN_D, [T(0.6, v), T(5.0, v + 0.3), T(5.0, v + 1.0), T(0.6, v + 0.8)]); keep(tor)
    tor.poly(SKIN_D, [T(2.6, 5.0), T(3.4, 5.0), T(3.4, 14.0), T(2.6, 14.0)]); keep(tor)             # midline
    # the sports top: bust in profile, cut straight under it, wide straps
    top = [T(-8.6, 22.8), T(-9.2, 19.0), T(-7.6, 14.6), T(-5.8, 13.0), T(5.6, 13.0), T(9.4, 13.8), T(12.0, 15.6),
           T(12.6, 17.8), T(11.4, 20.4), T(7.6, 22.4), T(3.2, 23.8), T(-2.8, 24.4), T(-7.6, 23.8)]
    tor.poly(A_M, top, outline=True)
    tor.poly(A_D, [T(-8.6, 22.8), T(-9.2, 19.0), T(-7.6, 14.6), T(-5.8, 13.0), T(-4.0, 13.0), T(-5.2, 17.6), T(-6.4, 22.8)])
    tor.poly(A_L, [T(3.6, 17.8), T(7.8, 19.6), T(11.4, 19.0), T(12.0, 17.0), T(8.2, 16.4)]); keep(tor)
    tor.poly(B_M, [T(-5.8, 13.0), T(9.4, 13.8), T(9.8, 14.8), T(-6.0, 14.2)]); keep(tor)            # gold band under the bust
    tor.poly(SKIN, [T(-2.6, 27.4), T(3.4, 26.8), T(3.6, 24.4), T(3.0, 21.8), T(0.2, 20.8), T(-2.2, 22.0)])         # neck
    tor.poly(SKIN_D, [T(-2.6, 27.4), T(-0.8, 27.2), T(-0.6, 21.6), T(-2.2, 22.0)])
    # Thai shorts: high gold waistband, wide black satin over the hips
    sh = [T(-9.0, 4.6), T(-10.4, 0.4), T(-10.2, -6.8), T(9.6, -6.8), T(10.4, -0.6), T(8.8, 4.6)]
    tor.poly(A_M, sh, outline=True)
    tor.poly(A_D, [T(-9.0, 4.6), T(-10.4, 0.4), T(-10.2, -6.8), T(-7.0, -6.8), T(-7.2, 4.6)])
    tor.poly(B_M, [T(-9.2, 2.6), T(9.0, 2.4), T(8.8, 6.0), T(-9.0, 6.2)], outline=True); keep(tor)   # gold waistband
    tor.poly(B_D, [T(-9.2, 2.6), T(-6.8, 2.6), T(-6.8, 6.2), T(-9.0, 6.2)])
    tor.poly(B_L, [T(1.6, 5.2), T(6.6, 5.0), T(6.6, 3.6), T(1.6, 3.8)]); keep(tor)
    parts.append(tor)

    # ================= head: strong brow and jaw, hair scraped back into a bun, the mongkhon
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    H = lambda x, y: hb.along(1.0 + y / HL_, x)
    # the neck stops above the shoulder line: the torso's neck (drawn behind the arms) meets it,
    # so it never lies over the near deltoid
    hd.poly(SKIN, [H(-4.0, -5.4), H(1.8, -7.0), H(2.8, -8.0), H(2.6, -9.6), H(-3.8, -9.6), H(-4.6, -8.0)], outline=True)
    hd.poly(SKIN_D, [H(-4.0, -5.4), H(-2.2, -6.0), H(-2.4, -9.6), H(-3.8, -9.6), H(-4.6, -8.0)])
    face = [H(-5.4, 0.8), H(-4.6, 5.4), H(-0.6, 7.4), H(4.0, 6.6), H(6.0, 3.6), H(6.8, 1.4), H(7.6, -0.8),
            H(6.8, -2.2), H(6.8, -4.0), H(5.6, -6.0), H(2.8, -7.0), H(-0.2, -6.4), H(-2.8, -4.0), H(-5.0, -1.8)]
    hd.poly(SKIN, face, outline=True)
    hd.poly(SKIN_D, [H(-5.0, -1.8), H(-2.8, -4.0), H(-0.2, -6.4), H(1.4, -5.6), H(-1.0, -2.2), H(-3.4, 0.4)])   # jaw
    hd.poly(SKIN_L, [H(3.2, 2.2), H(6.0, 1.6), H(6.6, -0.4), H(4.0, -0.4)]); keep(hd)                           # cheekbone
    hair = [H(-6.2, 0.8), H(-5.6, 6.2), H(-1.6, 8.6), H(3.2, 8.2), H(5.8, 5.6), H(5.6, 4.2), H(2.6, 5.0),
            H(-0.6, 3.6), H(-2.2, -0.4), H(-4.0, -3.4), H(-6.0, -2.0)]
    hd.poly(HAIR, hair, outline=True)
    hd.poly(HAIR_D, [H(-6.2, 0.8), H(-6.0, -2.0), H(-4.0, -3.4), H(-2.2, -0.4), H(-3.0, 2.8), H(-5.4, 4.2)])
    hd.poly(HAIR, [H(-10.0, 0.6), H(-9.8, 3.8), H(-7.6, 4.8), H(-5.4, 3.8), H(-5.4, 0.2), H(-7.6, -0.8)], outline=True); keep(hd)   # the bun
    hd.poly(HAIR_D, [H(-10.0, 0.6), H(-8.8, -0.4), H(-7.6, -0.8), H(-8.0, 2.2)]); keep(hd)
    hd.poly(HAIR_D, [H(3.0, 3.6), H(6.6, 3.2), H(6.6, 2.2), H(3.2, 2.6)]); keep(hd)                    # brow
    hd.poly(WHITE, [H(3.8, 1.8), H(6.2, 1.6), H(6.2, 0.4), H(3.9, 0.5)]); keep(hd)
    hd.poly(INK, [H(4.9, 1.8), H(6.2, 1.7), H(6.2, 0.4), H(5.0, 0.4)]); keep(hd)
    hd.poly(SKIN_D, [H(5.4, -3.0), H(7.0, -2.8), H(7.0, -3.8), H(5.4, -4.0)]); keep(hd)                # mouth
    hd.poly(SKIN_D, [H(-2.6, 0.8), H(-1.2, 1.0), H(-0.8, -1.4), H(-2.4, -1.8)]); keep(hd)              # ear
    # the mongkhon: a thick red rope ring round the head at the brow line, tilted up at the back
    # over the bun, gold-bound, and its tail sticking straight out behind
    hd.poly(RED, [H(6.4, 4.6), H(6.6, 3.2), H(-0.4, 4.2), H(-6.6, 4.8), H(-6.8, 6.6), H(-0.6, 5.8)], outline=True); keep(hd)
    hd.poly(B_M, [H(-3.6, 4.4), H(-2.4, 4.4), H(-2.4, 6.0), H(-3.6, 6.2)]); keep(hd)
    hd.poly(RED, [H(-6.6, 5.0), H(-6.6, 6.6), H(-13.4, 8.0), H(-13.8, 7.0)], outline=True); keep(hd)   # tail
    parts.append(hd)

    # ================= arms: muscled shoulders, red pra jiad, steel-banded forearm guards, white wraps
    for sh_j, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        near = side == "n"
        ub = Bone(sv(sh_j), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh_j, el, ub, side=side)
        st = D["uarm"]
        ua.poly(SKIN, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(SKIN, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)
        band(ua, SKIN_D, ub, st, 0.0, 1.05, 0.0, 0.32, near_only=True)
        band(ua, SKIN_L, ub, st, 0.06, 0.70, 0.60, 0.88, near_only=True)
        band(ua, RED, ub, st, 0.30, 0.42, 0.0, 1.0, inflate=0.5, outline=True); keep(ua)                 # pra jiad
        ua.poly(RED, [ub.along(0.36, -st[2][2] - 0.4), ub.along(0.36, -st[2][2] - 1.6), ub.along(0.62, -st[2][2] - 2.6), ub.along(0.62, -st[2][2] - 1.4)], outline=True); keep(ua)   # its tail
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        st = D["farm"]
        fa.poly(SKIN, prof(fb, st, 0.06, 0.20), outline=True)
        cap(fa, SKIN, fb, 0.0, *D["elbow"], 0.16, *W(st, 0.16))
        # the guard: a steel shell from below the elbow to the wrist, two gold bands, riveted
        gst = [(t, f + 1.5, b + 1.5) for t, f, b in st if t >= 0.14] + [(0.92, 3.8, 3.6)]
        fa.poly(A_L, prof(fb, gst, 0.16, 0.92), outline=True)
        band(fa, A_M, fb, gst, 0.16, 0.92, 0.0, 0.34, near_only=True)
        band(fa, B_M, fb, gst, 0.22, 0.30, 0.0, 1.0, inflate=0.3); keep(fa)
        band(fa, B_M, fb, gst, 0.78, 0.86, 0.0, 1.0, inflate=0.3); keep(fa)
        # wrapped fist: white tape over the knuckles
        k = 1.0 / fb.L; g0 = 0.86
        G = lambda d, a: fb.along(g0 + d * k, a)
        fist = [G(0.0, 2.8), G(1.8, 3.2), G(5.2, 3.0), G(6.6, 1.4), G(6.6, -1.6), G(5.2, -3.0), G(1.8, -3.0), G(0.0, -2.8)]
        fa.poly(WHITE, fist, outline=True)
        fa.poly(A_L, [G(0.0, -2.8), G(1.8, -3.0), G(5.2, -3.0), G(6.6, -1.6), G(6.6, -0.6), G(0.4, -1.0)], near_only=True)
        parts.append(fa)

    # ================= legs: wide Thai shorts flaring to mid thigh with gold side panels, hard shins, bare feet
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        near = side == "n"
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = D["thigh"]
        th.poly(SKIN, prof(tbn, st, 0.40), outline=True)
        band(th, SKIN_D, tbn, st, 0.40, 1.0, 0.0, 0.30, near_only=True)
        band(th, SKIN_L, tbn, st, 0.44, 0.86, 0.62, 0.88, near_only=True)
        tl = [(t, f + 1.4 + 1.6 * t, b + 1.4 + 1.6 * t) for t, f, b in st if t <= 0.40] + [(0.46, 8.6, 7.4)]
        th.poly(A_M, prof(tbn, tl, 0.06), outline=True)
        cap(th, A_M, tbn, 0.0, *D["hip"], 0.14, *W(tl, 0.14)); th.nearonly.add(len(th.polys) - 1)
        band(th, A_D, tbn, tl, 0.0, 0.46, 0.0, 0.34, near_only=True)
        band(th, B_M, tbn, tl, 0.04, 0.46, 0.44, 0.66, near_only=True); keep(th)                     # gold side panel
        band(th, B_M, tbn, tl, 0.40, 0.46, 0.0, 1.0); keep(th)                                       # gold hem
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = D["calf"]
        sh_.poly(SKIN, prof(sb, st, 0.04, 1.04), outline=True)
        cap(sh_, SKIN, sb, 0.0, *D["knee"], 0.16, *W(st, 0.16))
        band(sh_, SKIN_D, sb, st, 0.06, 1.0, 0.0, 0.30, near_only=True)
        band(sh_, SKIN_L, sb, st, 0.08, 0.78, 0.64, 0.92, near_only=True)                          # the shin bone lit
        sh_.poly(SKIN_L, [sb.along(-0.06, 1.8), sb.along(-0.08, 3.8), sb.along(0.06, 4.0), sb.along(0.08, 2.0)], near_only=True); keep(sh_)
        band(sh_, WHITE, sb, st, 0.86, 1.02, 0.0, 1.0, inflate=0.3, outline=True); keep(sh_)        # ankle tape
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        foot = [Fp(-3.0, 0.0), Fp(7.2, 0.0), Fp(7.8, 0.8), Fp(7.2, 1.8), Fp(4.6, 2.8), Fp(1.6, 4.4), Fp(-1.6, 4.8), Fp(-3.2, 3.6), Fp(-3.6, 1.4)]
        fo.poly(SKIN, foot, outline=True)
        fo.poly(SKIN_D, [Fp(-3.0, 0.0), Fp(7.2, 0.0), Fp(7.6, 0.8), Fp(-3.4, 0.8)])
        fo.poly(SKIN_L, [Fp(4.6, 2.6), Fp(7.0, 1.6), Fp(6.8, 1.0), Fp(4.4, 1.8)], near_only=True)
        parts.append(fo)
    return parts

# ------------------------------------------------------------------ MIN-JAE
# MIN-JAE PARK, THE LAST LESSON - Taekwondo and Korean Gumdo.  Lean and long-legged: narrow
# waist, kicker's hips and thighs, square but not heavy shoulders.  Read at a glance by the
# white dobok jacket (black collar crossed into a V, a short skirt below the black belt),
# deep navy trousers, red wrist wraps, white shoes, and the sword: a hwando in a black
# lacquered scabbard on the near hip, its ring guard and the red tassel on the pommel
# showing in front of the belt.
MINJAE = dict(
    uarm=[(0.00, 5.0, 5.4), (0.18, 5.4, 5.0), (0.40, 4.5, 4.4), (0.60, 4.5, 4.0), (0.82, 3.8, 3.5), (1.00, 3.3, 3.2), (1.08, 3.1, 3.1)],
    delt=(5.2, 5.6),
    farm=[(-0.04, 3.4, 3.5), (0.14, 4.1, 3.8), (0.40, 3.7, 3.4), (0.70, 3.3, 3.0), (0.86, 3.4, 3.1)],
    elbow=(3.4, 3.6),
    thigh=[(0.00, 7.0, 7.6), (0.16, 7.4, 7.2), (0.36, 6.8, 6.4), (0.60, 6.0, 5.6), (0.82, 5.0, 4.8), (0.94, 4.6, 4.4), (1.04, 4.4, 4.2)],
    hip=(6.4, 6.8),
    calf=[(0.00, 4.4, 4.2), (0.12, 4.3, 4.8), (0.30, 4.0, 5.2), (0.50, 3.8, 4.6), (0.70, 3.8, 4.0), (0.88, 4.2, 4.2), (1.02, 4.6, 4.4)],
    knee=(4.6, 4.4),
)

def build_minjae(ch, J, style):
    B = ch["body"]
    D = MINJAE
    sv = lambda j: (J[j][0], J[j][1])
    parts = []
    RED = HAIR_L; BLUE = B_L; BLK = HAIR_D

    # ================= torso: the dobok jacket to the belt, navy trousers at the seat
    tb = Bone(sv(0), sv(1)); L = tb.L
    tor = new_part("torso", 0, 1, tb, depth=0)
    T = lambda u, v: tb.along(v / L, u)
    tor.poly(B_M, [T(-9.8, 4.0), T(-10.6, -1.2), T(-10.2, -7.6), T(9.4, -7.6), T(10.0, -1.2), T(9.2, 4.0)], outline=True)   # trousers
    tor.poly(B_D, [T(-9.8, 4.0), T(-10.6, -1.2), T(-10.2, -7.6), T(-7.0, -7.6), T(-7.2, 4.0)])
    tor.poly(SKIN, [T(-2.8, 30.4), T(4.0, 29.8), T(4.2, 26.4), T(3.4, 23.4), T(0.2, 22.4), T(-2.6, 23.6)])   # neck
    tor.poly(SKIN_D, [T(-2.8, 30.4), T(-1.0, 30.2), T(-0.8, 23.2), T(-2.6, 23.6)])
    jk = [T(-10.2, 25.0), T(-11.0, 20.4), T(-9.6, 14.6), T(-8.6, 8.4), T(-9.2, 2.6), T(9.2, 2.6), T(9.6, 8.6),
          T(10.8, 14.6), T(11.8, 19.6), T(11.0, 24.2), T(5.8, 27.8), T(-2.8, 28.6), T(-8.6, 27.2)]
    tor.poly(A_M, jk, outline=True)
    tor.poly(A_D, [T(-10.2, 25.0), T(-11.0, 20.4), T(-9.6, 14.6), T(-8.6, 8.4), T(-9.2, 2.6), T(-6.4, 2.6), T(-6.0, 9.0),
                   T(-7.2, 15.4), T(-7.6, 21.0), T(-7.2, 26.4), T(-8.6, 27.2)])
    tor.poly(A_L, [T(4.6, 22.6), T(10.4, 21.6), T(10.8, 16.8), T(8.0, 15.4)]); keep(tor)                      # chest lit
    tor.poly(A_D, [T(-4.0, 14.4), T(4.4, 13.0), T(9.6, 13.6), T(9.4, 14.6), T(4.4, 14.2), T(-3.8, 15.6)]); keep(tor)   # fold under the chest
    tor.poly(A_D, [T(-3.0, 7.6), T(5.0, 6.8), T(5.2, 7.8), T(-2.8, 8.6)]); keep(tor)                           # blouse over the belt
    # the V: skin, then the black collar along both edges, the outer lapel running on down to the waist
    tor.poly(SKIN, [T(0.8, 28.4), T(9.6, 25.6), T(5.6, 17.4)])
    tor.poly(SKIN_D, [T(4.6, 22.6), T(6.8, 23.4), T(5.6, 19.0)]); keep(tor)                                   # sternum shadow
    tor.poly(BLK, [T(0.0, 28.6), T(1.8, 28.4), T(6.4, 17.6), T(1.2, 2.8), T(-0.6, 2.8), T(4.6, 17.2)]); keep(tor)
    tor.poly(BLK, [T(8.8, 26.0), T(10.4, 25.2), T(6.6, 18.2), T(5.6, 19.4)]); keep(tor)
    # the black belt with its insignia: a red-over-blue taegeuk roundel
    tor.poly(BLK, [T(-9.4, 2.4), T(9.4, 2.2), T(9.4, 5.6), T(-9.2, 5.8)], outline=True); keep(tor)
    tor.poly(RED, [T(1.6, 4.0), T(2.4, 5.0), T(3.6, 5.0), T(4.4, 4.0)]); keep(tor)
    tor.poly(BLUE, [T(1.6, 4.0), T(2.4, 3.0), T(3.6, 3.0), T(4.4, 4.0)]); keep(tor)
    parts.append(tor)

    # the jacket's skirt: its own piece on the pelvis, in front of both thighs (they come out from under it)
    hm = new_part("hem", 0, 1, tb, depth=2)
    hm.poly(A_M, [T(-9.4, 3.0), T(9.2, 3.0), T(10.2, -2.4), T(9.8, -8.0), T(1.4, -8.8), T(-6.0, -8.6), T(-10.6, -7.0), T(-10.4, -1.0)], outline=True)
    hm.poly(A_D, [T(-9.4, 3.0), T(-6.8, 3.0), T(-7.4, -8.7), T(-10.6, -7.0), T(-10.4, -1.0)])
    hm.poly(A_L, [T(6.8, 1.6), T(9.4, 1.6), T(9.6, -6.6), T(7.4, -6.8)]); keep(hm)
    hm.poly(BLK, [T(-0.4, 3.0), T(1.2, 3.0), T(0.6, -8.8), T(-1.0, -8.7)]); keep(hm)                            # the lapel's edge
    hm.poly(BLK, [T(-9.4, 2.4), T(9.4, 2.2), T(9.4, 5.6), T(-9.2, 5.8)], outline=True); keep(hm)               # belt over the skirt's top
    hm.poly(RED, [T(1.6, 4.0), T(2.4, 5.0), T(3.6, 5.0), T(4.4, 4.0)]); keep(hm)
    hm.poly(BLUE, [T(1.6, 4.0), T(2.4, 3.0), T(3.6, 3.0), T(4.4, 4.0)]); keep(hm)
    hm.poly(BLK, [T(5.4, 3.0), T(7.2, 3.0), T(7.8, -6.4), T(6.0, -6.6)], outline=True); keep(hm)               # belt tails
    hm.poly(BLK, [T(7.0, 3.0), T(8.4, 3.0), T(10.4, -4.8), T(9.0, -5.2)], outline=True); keep(hm)
    hm.poly(BLK, [T(5.0, 1.8), T(8.6, 1.8), T(8.6, 6.0), T(5.0, 6.0)], outline=True); keep(hm)                 # knot
    parts.append(hm)

    # ================= head: short dark hair, clean jaw, calm eyes
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    k_ = 1.06
    H = lambda x, y: hb.along(1.0 + y * k_ / HL_, x * k_)
    hd.poly(SKIN, [H(-4.2, -5.4), H(2.0, -7.0), H(3.0, -8.0), H(2.8, -9.4), H(-4.0, -9.4), H(-4.8, -8.0)], outline=True)
    hd.poly(SKIN_D, [H(-4.2, -5.4), H(-2.4, -6.0), H(-2.6, -9.4), H(-4.0, -9.4), H(-4.8, -8.0)])
    face = [H(-5.6, 0.8), H(-4.8, 5.4), H(-0.6, 7.6), H(4.0, 6.8), H(6.0, 3.8), H(6.4, 1.6), H(7.4, -0.8),
            H(6.6, -2.2), H(6.6, -4.2), H(5.6, -6.4), H(2.6, -7.4), H(-0.6, -6.6), H(-3.0, -4.0), H(-5.2, -1.8)]
    hd.poly(SKIN, face, outline=True)
    hd.poly(SKIN_D, [H(-5.2, -1.8), H(-3.0, -4.0), H(-0.6, -6.6), H(1.2, -6.0), H(-1.0, -2.4), H(-3.6, 0.4)])    # jaw
    hd.poly(SKIN_L, [H(3.0, 2.0), H(5.8, 1.2), H(6.2, -0.6), H(3.8, -0.4)]); keep(hd)                           # cheekbone
    hair = [H(-6.4, 0.6), H(-6.0, 5.6), H(-2.4, 8.8), H(2.4, 9.0), H(5.6, 7.2), H(6.6, 4.6), H(5.0, 5.0),
            H(3.0, 4.4), H(0.6, 4.8), H(-1.2, 3.0), H(-2.0, 0.6), H(-3.8, -1.6), H(-5.8, -1.4)]
    hd.poly(HAIR, hair, outline=True)
    hd.poly(BLK, [H(-6.4, 0.6), H(-5.8, -1.4), H(-3.8, -1.6), H(-2.0, 0.6), H(-3.0, 3.6), H(-5.6, 4.6)])
    hd.poly(HAIR_L if False else HAIR, [H(1.0, 8.0), H(4.6, 7.4), H(5.4, 6.2)]); keep(hd)
    hd.poly(BLK, [H(3.4, 3.4), H(6.4, 3.0), H(6.4, 2.4), H(3.4, 2.8)]); keep(hd)                               # brow
    hd.poly(WHITE, [H(4.0, 1.7), H(6.2, 1.6), H(6.0, 0.9), H(4.2, 1.0)]); keep(hd)                              # eye: long and narrow
    hd.poly(INK, [H(5.0, 1.7), H(6.2, 1.6), H(6.0, 0.9), H(5.1, 0.9)]); keep(hd)
    hd.poly(SKIN_D, [H(5.6, -3.4), H(6.8, -3.2), H(6.8, -3.9), H(5.6, -4.1)]); keep(hd)                         # mouth
    hd.poly(SKIN_D, [H(-2.8, 1.0), H(-1.2, 1.2), H(-0.8, -1.4), H(-2.6, -1.8)]); keep(hd)                       # ear
    parts.append(hd)

    # ================= arms: white sleeves to the wrist, red wraps, bare fists
    for sh_j, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        ub = Bone(sv(sh_j), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh_j, el, ub, side=side)
        st = [(t, f + 0.8, b + 0.8) for t, f, b in D["uarm"]]
        ua.poly(A_M, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(A_M, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)
        band(ua, A_D, ub, st, 0.0, 1.05, 0.0, 0.34, near_only=True)
        band(ua, A_L, ub, st, 0.06, 0.62, 0.62, 0.88, near_only=True)
        band(ua, A_D, ub, st, 0.62, 0.70, 0.30, 0.90, near_only=True); keep(ua)                                   # a crease
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        st = [(t, f + 1.0 + 0.6 * max(t, 0), b + 1.0 + 0.6 * max(t, 0)) for t, f, b in D["farm"]]               # the sleeve widens to the cuff
        fa.poly(A_M, prof(fb, st, 0.06, 0.78), outline=True)
        cap(fa, A_M, fb, 0.0, *[e + 0.8 for e in D["elbow"]], 0.16, *W(st, 0.16))
        band(fa, A_D, fb, st, 0.0, 0.78, 0.0, 0.32, near_only=True)
        band(fa, A_L, fb, st, 0.10, 0.60, 0.64, 0.90, near_only=True)
        wst = D["farm"]
        band(fa, RED, fb, wst, 0.76, 0.90, 0.0, 1.0, inflate=0.5, outline=True); keep(fa)                          # wrist wrap
        band(fa, HAIR, fb, wst, 0.76, 0.90, 0.0, 0.30, inflate=0.5, near_only=True)
        k = 1.0 / fb.L; g0 = 0.88
        G = lambda d, a: fb.along(g0 + d * k, a)
        fist = [G(0.0, 2.6), G(1.8, 3.0), G(4.8, 2.8), G(6.0, 1.4), G(6.0, -1.4), G(4.8, -2.8), G(1.8, -2.8), G(0.0, -2.6)]
        fa.poly(SKIN, fist, outline=True)
        fa.poly(SKIN_D, [G(0.0, -2.6), G(1.8, -2.8), G(4.8, -2.8), G(6.0, -1.4), G(6.0, -0.4), G(0.4, -0.8)], near_only=True)
        fa.poly(SKIN_L, [G(2.0, 2.6), G(4.6, 2.4), G(4.6, 1.4), G(2.0, 1.6)], near_only=True)
        parts.append(fa)

    # ================= legs: loose navy trousers to the ankle, white shoes
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = D["thigh"]
        th.poly(B_M, prof(tbn, st, 0.06), outline=True)
        cap(th, B_M, tbn, 0.0, *D["hip"], 0.14, *W(st, 0.14)); th.nearonly.add(len(th.polys) - 1)
        band(th, B_D, tbn, st, 0.0, 1.0, 0.0, 0.32, near_only=True)
        band(th, BLUE, tbn, st, 0.18, 0.80, 0.66, 0.84, near_only=True)
        band(th, B_D, tbn, st, 0.50, 0.58, 0.40, 0.90, near_only=True); keep(th)                                 # a fold
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = D["calf"]
        sh_.poly(B_M, prof(sb, st, 0.04, 1.02), outline=True)
        cap(sh_, B_M, sb, 0.0, *D["knee"], 0.16, *W(st, 0.16))
        band(sh_, B_D, sb, st, 0.06, 1.0, 0.0, 0.32, near_only=True)
        band(sh_, BLUE, sb, st, 0.10, 0.70, 0.66, 0.86, near_only=True)
        sh_.poly(BLUE, [sb.along(-0.06, 1.8), sb.along(-0.08, 3.6), sb.along(0.06, 3.8), sb.along(0.08, 2.0)], near_only=True); keep(sh_)   # knee lit
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        shoe = [Fp(-3.4, 0.0), Fp(7.4, 0.0), Fp(8.0, 0.8), Fp(7.4, 2.0), Fp(4.4, 3.2), Fp(1.6, 4.8), Fp(-1.8, 5.2), Fp(-3.6, 3.8), Fp(-4.0, 1.4)]
        fo.poly(A_M, shoe, outline=True)
        fo.poly(A_D, [Fp(-3.4, 0.0), Fp(7.4, 0.0), Fp(7.8, 1.0), Fp(-3.8, 1.0)])                                      # sole
        fo.poly(RED, [Fp(-0.4, 1.4), Fp(1.2, 1.4), Fp(3.4, 3.6), Fp(2.2, 4.2)], near_only=True); keep(fo)             # stripe
        fo.poly(A_L, [Fp(4.4, 2.8), Fp(7.2, 1.8), Fp(6.8, 1.2), Fp(4.2, 2.0)], near_only=True)
        parts.append(fo)

    # ================= the scabbard: black lacquer, steel fittings, on the belt at the near hip,
    # pointing back and down (gun_joints "sheath" puts the sheathed blade along it)
    u0, v0, _, ang = ch["gun"]["sheath"]
    a = math.radians(ang)
    du, dv = -math.cos(a), -math.sin(a); pu, pv = -dv, du
    S_ = lambda t, w: T(u0 + du * t + pu * w, v0 + dv * t + pv * w)
    sl = ch["gun"]["barrel"] + 1.0
    sy = new_part("saya", 0, 1, tb, depth=2)
    sy.poly(BLK, [S_(-0.4, 1.7), S_(sl - 1.2, 1.5), S_(sl, 0.6), S_(sl, -0.8), S_(sl - 1.2, -1.5), S_(-0.4, -1.7)], outline=True)
    sy.poly(HAIR, [S_(0.0, 1.5), S_(sl - 1.4, 1.3), S_(sl - 1.4, 0.6), S_(0.0, 0.7)])                               # lacquer sheen
    for t0, t1 in ((-0.4, 1.4), (6.0, 7.2), (sl - 2.4, sl)):
        sy.poly(A_D, [S_(t0, 1.9), S_(t1, 1.9), S_(t1, -1.9), S_(t0, -1.9)], outline=True); keep(sy)                  # steel mouth, band, chape
    sy.poly(RED, [S_(2.6, 1.8), S_(4.0, 1.8), S_(4.0, -1.8), S_(2.6, -1.8)]); keep(sy)                               # the hanger cord
    parts.append(sy)

    # ================= the sword: a hwando on the gun bone (grip -> tip), authored on a bone of its
    # full length; the fist hides the grip in the hand, the scabbard hides the blade on the hip
    g0, g1 = sv(18), sv(19); dx, dy = g1[0] - g0[0], g1[1] - g0[1]; dl = math.hypot(dx, dy)
    if dl < 1e-3: dx, dy, dl = 0.0, -1.0, 1.0
    gL = ch["gun"]["barrel"]
    gb = Bone(g0, (g0[0] + dx / dl * gL, g0[1] + dy / dl * gL))
    gun = new_part("gun", 18, 19, gb, depth=0)
    Gs = lambda t, a_: gb.along(t, a_)
    gun.poly(WHITE if False else A_M, [Gs(0.03, 1.0), Gs(0.60, 1.1), Gs(0.92, 0.9), Gs(1.00, 0.2), Gs(0.98, -0.6), Gs(0.60, -1.1), Gs(0.03, -1.0)], outline=True)   # blade, a slight curve to the tip
    gun.poly(A_D, [Gs(0.03, 1.0), Gs(0.60, 1.1), Gs(0.92, 0.9), Gs(0.92, 0.5), Gs(0.60, 0.5), Gs(0.03, 0.4)])         # the back of the blade
    gun.poly(A_L, [Gs(0.10, -0.6), Gs(0.86, -0.6), Gs(0.86, -0.9), Gs(0.10, -0.9)]); keep(gun)                        # the edge catching the light
    gun.poly(BLK, [Gs(-0.24, 0.9), Gs(-0.01, 0.9), Gs(-0.01, -0.9), Gs(-0.24, -0.9)], outline=True)                     # grip
    gun.poly(RED, [Gs(-0.20, 0.9), Gs(-0.17, 0.9), Gs(-0.17, -0.9), Gs(-0.20, -0.9)]); keep(gun)                       # cord wrap
    gun.poly(RED, [Gs(-0.10, 0.9), Gs(-0.07, 0.9), Gs(-0.07, -0.9), Gs(-0.10, -0.9)]); keep(gun)
    gun.poly(A_D, [Gs(-0.02, 2.2), Gs(0.03, 2.2), Gs(0.03, -2.2), Gs(-0.02, -2.2)], outline=True); keep(gun)           # ring guard
    gun.poly(A_D, [Gs(-0.28, 1.1), Gs(-0.24, 1.1), Gs(-0.24, -1.1), Gs(-0.28, -1.1)], outline=True); keep(gun)          # pommel
    gun.poly(RED, [Gs(-0.27, -0.6), Gs(-0.24, -0.8), Gs(-0.33, -4.4), Gs(-0.38, -4.0)], outline=True); keep(gun)        # the tassel
    parts.append(gun)
    return parts

# ------------------------------------------------------------------ DIEGO
# the heavyweight: everything about a fifth bigger than Jack, a gut that rolls over the belt
DIEGO = dict(
    uarm=[(0.00, 7.6, 8.0), (0.18, 8.2, 7.6), (0.36, 6.8, 6.7), (0.56, 7.5, 6.5), (0.80, 5.9, 5.4), (1.00, 4.9, 4.8), (1.08, 4.4, 4.5)],
    delt=(7.4, 7.8),
    farm=[(-0.04, 5.0, 5.2), (0.14, 6.4, 5.8), (0.40, 5.7, 5.2), (0.70, 4.9, 4.5), (0.86, 4.4, 4.2)],
    elbow=(4.5, 4.8),
    thigh=[(0.00, 8.6, 9.1), (0.20, 9.6, 8.6), (0.45, 9.2, 7.8), (0.72, 7.7, 6.5), (0.92, 6.4, 5.7), (1.04, 5.8, 5.4)],
    hip=(6.8, 7.0),
    calf=[(0.00, 5.8, 5.4), (0.16, 5.8, 7.0), (0.32, 5.4, 7.8), (0.50, 4.9, 6.5), (0.70, 4.1, 4.8), (0.94, 3.9, 4.0), (1.04, 4.0, 4.2)],
    knee=(5.6, 5.3),
)

def star(p, col, c, r, ang=90.0):
    """a five-point star: the inner pentagon and five tips (all convex), kept"""
    pts = lambda rr, a0: [(c[0] + rr * math.cos(math.radians(a0 + 72 * i)), c[1] + rr * math.sin(math.radians(a0 + 72 * i))) for i in range(5)]
    O = pts(r, ang); I = pts(r * 0.42, ang + 36)
    p.poly(col, I); keep(p)
    for i in range(5):
        p.poly(col, [O[i], I[i], I[i - 1]]); keep(p)

def chair_part(a, b):
    """the steel folding chair, open, drawn three-quarter like the reference photo: held
    by the foot of the near rear leg (t 0); the rear legs run straight up into the
    backrest uprights, top of the backrest at t 1.  x = toward the seat's front; the
    chair's width shows as an offset (WX, WY) to the far side.  Authored on a nominal
    40-unit bone (the summoned weapon is always drawn at that length, gun_joints)."""
    Lc = 40.0
    cb = Bone((0.0, 0.0), (0.0, Lc))
    p = new_part("chair", a, b, cb, depth=-1)
    WX, WY = 10.0, 3.0
    C = lambda x, y, far=False: cb.along((y + (WY if far else 0)) / Lc, x + (WX if far else 0))
    def tube(x0, y0, x1, y1, col=A_M, far=False, w=1.1):
        p.poly(col, [C(x0 - w, y0, far), C(x0 + w, y0, far), C(x1 + w, y1, far), C(x1 - w, y1, far)], outline=True); keep(p)
    # far side first: rear leg / upright, front leg
    tube(0.0, 0.0, -1.2, 39.0, A_D, far=True)
    tube(15.0, 0.0, 13.6, 18.0, A_D, far=True)
    # cross bars between the legs, near the feet
    p.poly(A_D, [C(0.6, 3.6), C(0.6, 5.0), C(WX + 0.6, 5.0 + WY), C(WX + 0.6, 3.6 + WY)], outline=True); keep(p)
    p.poly(A_D, [C(14.6, 3.6), C(14.6, 5.0), C(WX + 14.6, 5.0 + WY), C(WX + 14.6, 3.6 + WY)], outline=True); keep(p)
    # seat pan: top in the light, front lip in shadow
    seat = [C(-0.6, 18.0), C(14.6, 17.0), C(14.6 + WX, 17.0 + WY), C(-0.6 + WX, 18.0 + WY)]
    p.poly(A_M, seat, outline=True)
    p.poly(A_L, [C(2.0, 18.4), C(12.6, 17.8), C(12.0 + WX, 18.6 + WY), C(2.4 + WX, 19.2 + WY)])
    p.poly(A_D, [C(-0.6, 16.0), C(14.6, 15.2), C(14.6, 17.0), C(-0.6, 18.0)], outline=True)
    # backrest panel between the uprights, sheen across its top
    back = [C(-0.6, 26.0), C(-0.6 + WX, 26.0 + WY), C(-1.4 + WX, 37.4 + WY), C(-1.4, 37.4)]
    p.poly(A_M, back, outline=True)
    p.poly(A_L, [C(-1.0, 33.4), C(-1.0 + WX, 33.4 + WY), C(-1.3 + WX, 36.2 + WY), C(-1.3, 36.2)])
    # near side on top: front leg, rear leg / upright, rubber feet
    tube(15.0, 0.0, 13.6, 18.0)
    tube(0.0, 0.0, -1.2, 39.0)
    p.poly(INK, [C(-1.0, -0.6), C(1.0, -0.6), C(1.0, 1.6), C(-1.0, 1.6)]); keep(p)
    p.poly(INK, [C(14.0, -0.6), C(16.0, -0.6), C(16.0, 1.6), C(14.0, 1.6)]); keep(p)
    return p

def build_diego(ch, J, style):
    B = ch["body"]
    D = DIEGO
    sv = lambda j: (J[j][0], J[j][1])
    parts = []

    # ================= torso: barrel chest, heavy pecs, a gut over the championship belt
    tb = Bone(sv(0), sv(1)); L = tb.L
    tor = new_part("torso", 0, 1, tb, depth=0)
    T = lambda u, v: tb.along(v / 26.7, u * 1.08)     # authored for a 26.7-unit torso
    chest = [T(-13.8, 28.0), T(-14.8, 23.0), T(-13.0, 16.5), T(-11.0, 11.0), T(11.6, 11.0), T(13.8, 16.0),
             T(15.0, 21.0), T(14.4, 27.0), T(7.6, 31.2), T(-4.0, 32.0), T(-11.0, 30.4)]
    belly = [T(-11.6, 13.5), T(-12.4, 6.0), T(-12.0, 0.0), T(12.0, -1.0), T(15.6, 2.6), T(17.4, 7.0), T(16.6, 11.0), T(14.4, 14.0)]
    tor.poly(SKIN, chest, outline=True)
    tor.poly(SKIN, belly, outline=True)
    tor.poly(SKIN, [T(-10.4, 10.6), T(11.8, 10.6), T(11.8, 13.8), T(-10.4, 13.8)])            # bridge
    tor.poly(SKIN_D, [T(-13.8, 28.0), T(-14.8, 23.0), T(-13.0, 16.5), T(-11.4, 11.0), T(-12.2, 5.0), T(-8.6, 5.0),
                      T(-9.0, 16.0), T(-10.4, 23.0), T(-10.4, 29.0)])
    # pecs, heavy and low; lit band across the top of the chest
    tor.poly(SKIN_D, [T(-8.4, 19.4), T(2.0, 17.2), T(3.0, 18.8), T(-7.4, 21.2)]); keep(tor)
    tor.poly(SKIN_D, [T(4.2, 17.0), T(13.8, 17.4), T(14.0, 19.0), T(4.4, 18.6)]); keep(tor)
    tor.poly(SKIN_L, [T(-6.6, 23.2), T(1.6, 21.0), T(13.4, 21.0), T(13.4, 24.6), T(-5.6, 26.0)])
    tor.poly(SKIN_D, [T(3.0, 14.0), T(4.0, 14.0), T(3.6, 23.6), T(2.6, 23.6)]); keep(tor)    # sternum
    # the gut: lit front, the fold beneath it over the belt, navel
    tor.poly(SKIN_L, [T(9.6, 13.2), T(14.4, 13.6), T(16.8, 10.2), T(16.8, 7.4), T(11.0, 8.4)])
    tor.poly(SKIN_D, [T(-9.0, 5.4), T(16.4, 4.8), T(17.0, 6.4), T(-9.0, 6.8)]); keep(tor)
    tor.poly(SKIN_D, [T(9.6, 9.0), T(11.0, 9.0), T(11.0, 10.2), T(9.6, 10.2)]); keep(tor)
    # trunks: black leather
    trunks = [T(-12.0, 3.0), T(-12.2, -1.0), T(-11.0, -7.4), T(10.2, -7.4), T(12.0, -1.0), T(12.2, 2.0)]
    tor.poly(A_M, trunks, outline=True)
    tor.poly(A_D, [T(-12.0, 3.0), T(-12.2, -1.0), T(-11.0, -7.4), T(-7.4, -7.4), T(-8.4, 3.0)])
    # championship belt: leather strap, side plate, big gold centre plate with a star
    tor.poly(A_D, [T(-12.6, -1.4), T(12.4, -2.4), T(15.6, 0.6), T(15.4, 4.6), T(-12.2, 5.2)], outline=True)
    tor.poly(B_M, [T(-10.4, -0.8), T(-6.6, -1.0), T(-6.6, 4.6), T(-10.4, 4.8)], outline=True)
    plate = [T(-0.4, -2.0), T(1.6, -4.2), T(11.6, -4.2), T(14.2, -2.0), T(14.4, 5.6), T(12.0, 7.8), T(1.8, 8.0), T(-0.4, 5.8)]
    tor.poly(B_M, plate, outline=True)
    tor.poly(B_D, [T(-0.4, -2.0), T(1.6, -4.2), T(11.6, -4.2), T(14.2, -2.0), T(14.2, -0.8), T(-0.4, -0.8)])
    tor.poly(B_L, [T(1.0, 5.8), T(13.0, 5.6), T(12.0, 7.4), T(1.8, 7.6)])
    c = T(7.0, 1.9)
    star(tor, B_L, c, 3.2)
    parts.append(tor)

    # ================= head: short thick neck; black mask over the whole head, gold trim
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    H = lambda x, y: hb.along(1.0 + y / HL_, x)
    hd.poly(SKIN, [H(-7.0, -5.0), H(2.4, -8.6), H(5.0, -9.8), H(5.4, -14.6), H(-8.4, -14.6), H(-9.0, -8.4)], outline=True)
    hd.poly(SKIN, [H(-7.0, -12.0), H(4.4, -12.0), H(5.0, -16.0), H(-8.2, -16.0)])
    hd.poly(SKIN_D, [H(-9.0, -8.4), H(-7.0, -5.0), H(-4.6, -6.6), H(-6.0, -14.6), H(-8.4, -14.6)])
    mask = [H(-8.0, 0.6), H(-6.6, 6.2), H(-1.0, 9.2), H(4.8, 7.8), H(7.8, 3.2), H(9.0, -1.4),
            H(8.6, -5.0), H(7.6, -8.6), H(3.0, -10.4), H(-1.8, -8.8), H(-6.2, -4.0)]
    hd.poly(A_M, mask, outline=True)
    hd.poly(A_D, [H(-8.0, 0.6), H(-6.2, -4.0), H(-1.8, -8.8), H(-3.6, -2.0), H(-6.8, 4.4)])          # back of the head
    hd.poly(A_L, [H(-2.6, 8.2), H(1.6, 8.8), H(5.0, 7.2), H(6.4, 4.6), H(2.8, 5.2), H(-1.4, 6.2)])
    # gold: crest stripe over the crown, eye surround, mouth trim, laces at the back
    hd.poly(B_M, [H(5.4, 3.6), H(6.8, 3.4), H(3.4, 8.4), H(1.6, 8.8)]); keep(hd)
    hd.poly(B_M, [H(0.6, 3.8), H(4.4, 3.8), H(7.8, 3.4), H(8.4, 1.2), H(7.4, -1.2), H(4.4, -1.0), H(1.2, 2.2)])
    hd.poly(SKIN_D, [H(4.2, 2.0), H(5.2, 2.8), H(7.0, 2.6), H(7.6, 1.2), H(6.8, 0.0), H(4.8, 0.2)]); keep(hd)    # the eye hole
    hd.poly(INK, [H(5.6, 2.2), H(6.8, 2.1), H(6.8, 0.6), H(5.7, 0.6)]); keep(hd)
    hd.poly(B_M, [H(8.2, 2.4), H(9.0, 1.8), H(9.0, 0.4), H(8.2, 0.6)]); keep(hd)                    # far eye's trim, on the edge
    hd.poly(B_M, [H(4.4, -5.4), H(8.6, -5.0), H(8.4, -6.2), H(4.6, -6.6)]); keep(hd)                # mouth trim (closed)
    hd.poly(B_D, [H(-7.6, -0.4), H(-6.4, -0.2), H(-4.4, -5.2), H(-5.6, -5.6)]); keep(hd)            # laces
    parts.append(hd)

    # ================= arms: huge shoulders, tribal sleeve (near), leather bracers, bare fists
    for sh, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        near = side == "n"
        ub = Bone(sv(sh), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh, el, ub, side=side)
        st = D["uarm"]
        ua.poly(SKIN, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(SKIN, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)
        band(ua, SKIN_D, ub, st, 0.0, 1.05, 0.0, 0.32, near_only=True)
        band(ua, SKIN_L, ub, st, 0.06, 0.80, 0.60, 0.88, near_only=True)
        if near:                                          # tribal sleeve: bands and points
            for t0, t1, a0, a1, tip in ((0.16, 0.20, -2.0, 5.2, (0.40, 3.0)), (0.30, 0.34, -3.2, 4.6, (0.52, -1.0)),
                                        (0.60, 0.64, -4.0, 4.4, (0.80, 2.2)), (0.70, 0.74, -2.6, 4.0, (0.88, -0.4))):
                ua.poly(HAIR_D, [ub.along(t0, a0), ub.along(t0, a1), ub.along(t1, a1), ub.along(tip[0], tip[1])]); keep(ua)
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        st = D["farm"]
        fa.poly(SKIN, prof(fb, st, 0.06), outline=True)
        cap(fa, SKIN, fb, 0.0, *D["elbow"], 0.16, *W(st, 0.16))
        band(fa, SKIN_D, fb, st, 0.0, 0.30, 0.0, 0.30, near_only=True)
        # bracer: thick leather from mid forearm to the wrist, two straps
        fa.poly(A_M, prof(fb, st, 0.30, 0.90, inflate=0.8), outline=True)
        band(fa, A_D, fb, st, 0.30, 0.90, 0.0, 0.34, inflate=0.8, near_only=True)
        band(fa, A_L, fb, st, 0.40, 0.46, 0.0, 1.0, inflate=0.9); keep(fa)
        band(fa, A_L, fb, st, 0.74, 0.80, 0.0, 1.0, inflate=0.9); keep(fa)
        # bare fist: knuckles forward, thumb across the top
        k = 1.0 / fb.L; g0 = 0.88
        G = lambda d, a: fb.along(g0 + d * k, a)
        fist = [G(0.0, 3.8), G(1.6, 4.4), G(6.4, 4.2), G(8.4, 2.4), G(8.6, -1.4), G(7.2, -3.8), G(1.6, -4.2), G(0.0, -3.8)]
        fa.poly(SKIN, fist, outline=True)
        fa.poly(SKIN_D, [G(0.0, -3.8), G(1.6, -4.2), G(7.2, -3.8), G(8.6, -1.4), G(8.4, -0.6), G(0.6, -1.6)])
        fa.poly(SKIN_L, [G(2.2, 3.8), G(6.0, 3.6), G(6.6, 1.8), G(2.6, 2.0)], near_only=True)
        fa.poly(SKIN_D, [G(6.0, 3.4), G(6.8, 3.4), G(7.0, -2.4), G(6.2, -2.4)]); keep(fa)        # finger line
        parts.append(fa)

    # ================= legs: leather trunk legs, knee pads, tall wrestling boots
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = D["thigh"]
        th.poly(SKIN, prof(tbn, st, 0.18), outline=True)
        band(th, SKIN_D, tbn, st, 0.30, 1.0, 0.0, 0.30, near_only=True)
        band(th, SKIN_L, tbn, st, 0.34, 0.80, 0.66, 0.90, near_only=True)
        tl = [(t, f + 0.5, b + 0.5) for t, f, b in st if t <= 0.20] + [(0.26, 9.2, 8.2)]
        th.poly(A_M, prof(tbn, tl, 0.04), outline=True)
        cap(th, A_M, tbn, 0.0, *D["hip"], 0.12, *W(tl, 0.12)); th.nearonly.add(len(th.polys) - 1)
        band(th, A_D, tbn, tl, 0.0, 0.26, 0.0, 0.34, near_only=True)
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = D["calf"]
        sh_.poly(SKIN, prof(sb, st, 0.10, 0.44), outline=True)
        sh_.poly(A_M, prof(sb, st, 0.38, inflate=0.8), outline=True)                     # boot shaft
        band(sh_, A_D, sb, st, 0.38, 1.04, 0.0, 0.32, inflate=0.8, near_only=True)
        band(sh_, B_M, sb, st, 0.38, 0.43, 0.0, 1.0, inflate=1.0); keep(sh_)            # gold boot top
        # knee pad: a thick leather dome over the joint
        f0, b0 = W(st, 0.20)
        sh_.poly(A_M, dome(sb, 0.02, 6.6, 6.2, n=4) + [sb.along(0.22, f0 + 1.4), sb.along(0.22, -b0 - 1.0)], outline=True)
        sh_.poly(A_L, [sb.along(-0.08, 4.8), sb.along(0.18, f0 + 1.2), sb.along(0.18, f0 - 1.0), sb.along(-0.04, 2.6)], near_only=True)
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        boot = [Fp(-3.8, 0.0), Fp(9.2, 0.0), Fp(9.8, 1.4), Fp(8.2, 3.0), Fp(3.8, 5.4), Fp(0.0, 7.2), Fp(-3.8, 6.8), Fp(-4.4, 2.6)]
        fo.poly(A_M, boot, outline=True)
        fo.poly(A_M, [Fp(-3.4, 5.0), Fp(2.8, 5.0), Fp(3.2, 8.8), Fp(-3.6, 8.8)])
        fo.poly(A_D, [Fp(-3.8, 0.0), Fp(9.2, 0.0), Fp(9.6, 1.0), Fp(-4.2, 1.1)])
        parts.append(fo)

    parts.append(chair_part(18, 19))
    return parts

# ------------------------------------------------------------------ BJORN
# the Berserker: Diego's mass built as a fighter: broader shoulders and traps, a hard
# torso instead of a gut; limbs from Diego's profiles, the forearms thicker still
BJORN = dict(DIEGO, farm=[(-0.04, 5.0, 5.2), (0.14, 6.4, 5.8), (0.40, 5.7, 5.2), (0.70, 4.8, 4.5), (0.86, 4.3, 4.1)],
             delt=(8.2, 8.4))

def axe_part(a, b):
    """the bearded battle axe: a long ash haft (t 0 = its end, under the fist), the head at
    the top, its blade on the front side with the long 'beard' hooking down the haft.
    Authored on a nominal 36-unit bone (the weapon's fixed length, gun_joints "belt")."""
    Lc = 36.0
    cb = Bone((0.0, 0.0), (0.0, Lc))
    p = new_part("axe", a, b, cb, depth=1)
    C = lambda y, x: cb.along(y / Lc, x)
    p.poly(A_M, [C(-0.5, -1.2), C(-0.5, 1.2), C(36.5, 1.0), C(36.5, -1.0)], outline=True)       # haft
    p.poly(A_D, [C(-0.5, -1.2), C(-0.5, -0.2), C(36.5, -0.2), C(36.5, -1.0)])
    p.poly(A_D, [C(2.0, -1.5), C(2.0, 1.5), C(5.0, 1.5), C(5.0, -1.5)]); keep(p)              # leather grip wrap
    p.poly(A_D, [C(7.0, -1.5), C(7.0, 1.5), C(8.6, 1.5), C(8.6, -1.5)]); keep(p)
    # the head: socket round the haft, the blade sweeping forward, the beard hanging down
    p.poly(B_D, [C(29.0, -2.4), C(29.0, 2.4), C(35.0, 2.4), C(35.0, -2.4)], outline=True)
    p.poly(B_M, [C(29.6, 2.0), C(24.0, 5.0), C(21.0, 10.4), C(26.0, 12.6), C(37.6, 12.0), C(35.4, 2.0)], outline=True)
    p.poly(B_L, [C(23.0, 9.6), C(26.0, 12.0), C(37.0, 11.6), C(36.4, 9.4), C(26.4, 9.6)])
    p.poly(WHITE, [C(22.0, 10.6), C(26.2, 12.4), C(37.4, 12.0), C(37.4, 11.2), C(26.4, 11.4)]); keep(p)   # the edge
    p.poly(B_D, [C(30.0, 2.6), C(26.6, 4.8), C(27.6, 6.0), C(31.2, 3.6)]); keep(p)                     # the beard's hollow
    return p

def build_bjorn(ch, J, style):
    B = ch["body"]
    D = BJORN
    sv = lambda j: (J[j][0], J[j][1])
    parts = []

    # ================= torso: a slab of a chest, hard abs, the strap across it, belt, wool below
    tb = Bone(sv(0), sv(1)); L = tb.L
    tor = new_part("torso", 0, 1, tb, depth=0)
    T = lambda u, v: tb.along(v / 26.7, u * 1.08)
    chest = [T(-14.2, 28.0), T(-15.0, 23.0), T(-12.8, 16.5), T(-10.0, 10.6), T(10.4, 10.6), T(13.2, 16.0),
             T(15.2, 21.0), T(14.6, 27.0), T(7.6, 31.4), T(-4.0, 32.2), T(-11.2, 30.6)]
    abdo = [T(-10.6, 13.0), T(-11.4, 5.0), T(-11.4, 0.0), T(11.0, -0.4), T(11.6, 5.0), T(10.8, 13.0)]
    tor.poly(SKIN, chest, outline=True)
    tor.poly(SKIN, abdo, outline=True)
    tor.poly(SKIN, [T(-9.4, 10.2), T(10.0, 10.2), T(10.0, 13.6), T(-9.4, 13.6)])
    tor.poly(SKIN_D, [T(-14.2, 28.0), T(-15.0, 23.0), T(-12.8, 16.5), T(-10.6, 11.0), T(-11.4, 3.0), T(-8.0, 3.0),
                      T(-9.0, 16.0), T(-10.6, 23.0), T(-10.6, 29.0)])
    tor.poly(SKIN_D, [T(-8.0, 19.0), T(2.4, 17.0), T(3.2, 18.6), T(-7.2, 20.8)]); keep(tor)       # pecs
    tor.poly(SKIN_D, [T(4.2, 16.8), T(13.8, 17.4), T(14.0, 19.0), T(4.4, 18.4)]); keep(tor)
    tor.poly(SKIN_L, [T(-6.4, 23.2), T(1.8, 21.0), T(13.4, 21.0), T(13.6, 24.6), T(-5.6, 26.0)])
    tor.poly(SKIN_D, [T(3.2, 3.0), T(4.2, 3.0), T(3.8, 15.0), T(2.8, 15.0)]); keep(tor)          # midline (abs)
    for v in (13.4, 9.0):                                                                         # ab grooves
        tor.poly(SKIN_D, [T(-3.0, v), T(10.0, v + 0.4), T(10.0, v + 1.4), T(-3.0, v + 1.0)]); keep(tor)
    tor.poly(SKIN_L, [T(5.0, 10.6), T(10.6, 11.0), T(10.8, 4.4), T(5.4, 4.4)])
    tor.poly(SKIN_D, [T(-2.0, 25.0), T(5.0, 21.6), T(5.4, 22.4), T(-1.6, 26.0)]); keep(tor)      # an old scar
    # the strap: from the far shoulder down across the chest to the near hip, an iron ring
    tor.poly(A_M, [T(9.0, 31.0), T(13.4, 29.0), T(-6.0, 4.6), T(-10.6, 6.6)], outline=True)
    tor.poly(A_L, [T(10.4, 30.0), T(12.0, 29.4), T(-7.0, 5.4), T(-8.6, 6.0)])
    # wool trousers (the hips), the heavy belt with an iron buckle
    tor.poly(B_D, [T(-11.8, 2.0), T(-12.0, -2.0), T(-10.6, -8.0), T(10.0, -8.0), T(11.8, -2.0), T(11.8, 1.4)], outline=True)
    tor.poly(A_D, [T(-11.8, 2.0), T(-12.0, -2.0), T(-10.6, -8.0), T(-7.0, -8.0), T(-8.2, 2.0)])
    tor.poly(A_D, [T(-12.4, -2.2), T(12.0, -2.8), T(12.4, 2.6), T(-12.2, 3.4)], outline=True)
    tor.poly(A_M, [T(-12.0, 0.8), T(12.2, 0.2), T(12.3, 1.4), T(-12.0, 2.0)])
    tor.poly(B_L, [T(3.0, -2.8), T(8.4, -2.8), T(8.4, 3.0), T(3.0, 3.0)], outline=True); keep(tor)
    tor.poly(B_D, [T(4.6, -1.2), T(6.8, -1.2), T(6.8, 1.4), T(4.6, 1.4)]); keep(tor)
    # the wolf-fur mantle over the shoulders: lumps of pelt, light tips, a shadow beneath
    tor.poly(B_D, [T(-17.4, 26.0), T(-16.6, 16.0), T(-12.0, 20.0), T(-4.0, 26.0), T(6.0, 27.4), T(12.0, 26.0), T(16.6, 23.0),
                   T(17.0, 29.6), T(9.0, 35.0), T(-4.0, 36.6), T(-14.0, 34.0)], outline=True)
    for (u0, v0) in ((-15.4, 22.0), (-15.0, 28.0), (-10.0, 31.8), (-4.0, 33.2), (2.0, 33.2), (8.0, 31.8), (13.0, 29.6), (15.4, 25.0)):
        tor.poly(B_M, [T(u0 - 3.4, v0 - 1.6), T(u0 + 3.4, v0 - 1.8), T(u0 + 2.6, v0 + 2.8), T(u0, v0 + 3.8), T(u0 - 2.6, v0 + 2.6)])
        tor.poly(B_L, [T(u0 - 1.6, v0 + 1.4), T(u0 + 1.2, v0 + 1.2), T(u0, v0 + 3.2)]); keep(tor)
    tor.poly(B_M, [T(-12.0, 33.0), T(-8.0, 39.6), T(-2.0, 41.0), T(3.0, 38.6), T(2.0, 34.0), T(-6.0, 33.0)], outline=True)   # the collar of the pelt
    tor.poly(B_L, [T(-8.6, 37.0), T(-6.0, 40.0), T(-2.6, 40.2), T(-5.0, 37.6)]); keep(tor)
    tor.poly(B_M, [T(-19.0, 24.0), T(-18.0, 14.0), T(-15.0, 18.0), T(-14.0, 30.0)], outline=True)                      # hanging down the back
    parts.append(tor)

    # ================= head: thick neck; long red-brown hair, a great beard; scarred, snarling
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    H = lambda x, y: hb.along(1.0 + y / HL_, x)
    hd.poly(HAIR, [H(-9.4, 2.0), H(-6.0, 7.6), H(-3.0, 4.0), H(-4.2, -10.0), H(-7.4, -20.0), H(-11.4, -17.0), H(-10.6, -6.0)], outline=True)  # hair down the back
    hd.poly(HAIR_D, [H(-9.4, 2.0), H(-10.6, -6.0), H(-11.4, -17.0), H(-9.0, -19.0), H(-8.0, -4.0)])
    hd.poly(SKIN, [H(-6.4, -5.6), H(2.4, -8.6), H(4.4, -9.6), H(4.6, -14.6), H(-7.4, -14.6), H(-8.4, -9.0)], outline=True)    # neck
    skull = [H(-7.8, 0.6), H(-6.4, 6.0), H(-1.0, 8.9), H(4.8, 7.4), H(7.6, 2.8),
             H(8.9, -1.6), H(7.6, -4.4), H(6.8, -7.8), H(2.6, -9.4), H(-1.6, -7.8), H(-6.0, -3.6)]
    hd.poly(SKIN, skull, outline=True)
    hd.poly(SKIN_D, [H(3.0, 3.2), H(8.0, 2.6), H(8.6, -1.0), H(6.8, -2.0), H(3.6, 0.0)])                      # brow shadow, cheek
    hd.poly(INK, [H(4.6, 2.0), H(6.8, 1.6), H(6.6, 0.4), H(4.8, 0.6)]); keep(hd)                              # the eye, glaring
    hd.poly(HAIR_D, [H(3.0, 3.8), H(8.2, 2.8), H(8.4, 1.8), H(3.2, 2.6)]); keep(hd)                           # brow, knotted down
    hd.poly(SKIN_D, [H(5.2, 4.8), H(5.8, 4.8), H(6.4, -1.8), H(5.8, -1.8)]); keep(hd)                         # a scar through it
    hd.poly(SKIN_L, [H(7.6, 0.6), H(9.4, -0.6), H(9.0, -2.4), H(7.4, -2.0)])                                  # nose
    # the hair: over the crown, a wild fringe at the temple
    hd.poly(HAIR, [H(-8.4, 1.0), H(-7.0, 7.4), H(-1.0, 9.8), H(5.4, 8.4), H(8.2, 4.4), H(5.0, 4.6), H(0.6, 6.0), H(-3.0, 2.8)], outline=True)
    hd.poly(HAIR_L, [H(-2.6, 8.8), H(2.0, 9.4), H(5.4, 7.8), H(1.6, 7.0), H(-1.8, 6.8)])
    hd.poly(HAIR_D, [H(-3.0, 2.8), H(0.6, 6.0), H(1.6, 3.6), H(-1.6, 0.6)])
    # the beard: from the cheekbone down over the throat to the chest, split at the chin
    beard = [H(0.4, -0.4), H(3.4, -2.4), H(6.4, -2.6), H(9.0, -3.4), H(9.0, -8.0), H(7.4, -14.6), H(3.6, -17.4),
             H(-0.4, -15.0), H(-1.8, -8.0)]
    hd.poly(HAIR, beard, outline=True)
    hd.poly(HAIR_D, [H(0.4, -0.4), H(1.6, -2.4), H(2.6, -16.0), H(-0.4, -15.0), H(-1.8, -8.0)])
    hd.poly(HAIR_L, [H(6.0, -4.0), H(8.4, -4.6), H(7.6, -11.0), H(5.6, -9.0)])
    hd.poly(INK, [H(4.6, -5.4), H(8.8, -5.0), H(8.6, -6.2), H(4.8, -6.4)]); keep(hd)                          # mouth, a snarl
    hd.poly(WHITE, [H(6.4, -5.4), H(8.4, -5.2), H(8.4, -5.8), H(6.4, -5.9)]); keep(hd)                        # teeth
    hd.poly(B_L, [H(4.8, -13.8), H(6.6, -13.8), H(6.6, -15.6), H(4.8, -15.6)]); keep(hd)                      # an iron bead in it
    parts.append(hd)

    # ================= arms: fur over the shoulders, huge arms, studded bracers, bare fists
    for sh, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        near = side == "n"
        ub = Bone(sv(sh), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh, el, ub, side=side)
        st = D["uarm"]
        ua.poly(SKIN, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(SKIN, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)
        band(ua, SKIN_D, ub, st, 0.0, 1.05, 0.0, 0.32, near_only=True)
        band(ua, SKIN_L, ub, st, 0.06, 0.80, 0.60, 0.88, near_only=True)
        # the pelt over the shoulder cap
        ua.poly(B_M, dome(ub, 0.0, D["delt"][0] + 1.4, D["delt"][1] + 1.4, n=6) + prof(ub, st, 0.0, 0.26, inflate=1.4), outline=True, near_only=True)
        band(ua, B_L, ub, st, 0.04, 0.22, 0.55, 0.95, inflate=1.4, near_only=True)
        band(ua, B_D, ub, st, 0.20, 0.27, 0.0, 1.0, inflate=1.2, near_only=True); keep(ua)
        for t0, a0 in ((0.06, 0.25), (0.12, 0.6), (0.18, 0.35), (0.02, 0.75)):                    # tufts
            f0, b0 = W(st, t0)
            w_ = f0 + b0 + 2.8
            x0 = -b0 - 1.4 + w_ * a0
            ua.poly(B_L, [ub.along(t0, x0 - 1.2), ub.along(t0, x0 + 1.2), ub.along(t0 + 0.07, x0)], near_only=True); keep(ua)
        for a0 in (0.15, 0.45, 0.75):                                                              # ragged edge
            f0, b0 = W(st, 0.26)
            x0 = -b0 - 1.2 + (f0 + b0 + 2.4) * a0
            ua.poly(B_D, [ub.along(0.25, x0 - 1.6), ub.along(0.25, x0 + 1.6), ub.along(0.33, x0)], near_only=True); keep(ua)
        if near:
            band(ua, SKIN_D, ub, st, 0.52, 0.56, 0.2, 0.9, inflate=-0.4); keep(ua)                 # a scar across the bicep
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        st = D["farm"]
        fa.poly(SKIN, prof(fb, st, 0.06), outline=True)
        cap(fa, SKIN, fb, 0.0, *D["elbow"], 0.16, *W(st, 0.16))
        band(fa, SKIN_D, fb, st, 0.0, 0.30, 0.0, 0.30, near_only=True)
        fa.poly(A_M, prof(fb, st, 0.32, 0.90, inflate=0.8), outline=True)                          # bracer
        band(fa, A_D, fb, st, 0.32, 0.90, 0.0, 0.34, inflate=0.8, near_only=True)
        band(fa, B_M, fb, st, 0.44, 0.50, 0.0, 1.0, inflate=0.9); keep(fa)                         # iron bands
        band(fa, B_M, fb, st, 0.74, 0.80, 0.0, 1.0, inflate=0.9); keep(fa)
        k = 1.0 / fb.L; g0 = 0.88
        G = lambda d, a: fb.along(g0 + d * k, a)
        fist = [G(0.0, 4.0), G(1.6, 4.6), G(6.6, 4.4), G(8.6, 2.6), G(8.8, -1.4), G(7.4, -4.0), G(1.6, -4.4), G(0.0, -4.0)]
        fa.poly(SKIN, fist, outline=True)
        fa.poly(SKIN_D, [G(0.0, -4.0), G(1.6, -4.4), G(7.4, -4.0), G(8.8, -1.4), G(8.6, -0.6), G(0.6, -1.6)])
        fa.poly(SKIN_L, [G(2.2, 4.0), G(6.2, 3.8), G(6.8, 2.0), G(2.6, 2.2)], near_only=True)
        fa.poly(SKIN_D, [G(6.2, 3.6), G(7.0, 3.6), G(7.2, -2.6), G(6.4, -2.6)]); keep(fa)
        parts.append(fa)

    # ================= legs: wool trousers, wrapped shins, fur-topped boots
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = [(t, f + 0.8, b + 0.8) for t, f, b in D["thigh"]]                                     # wool: a little loose
        th.poly(B_D, prof(tbn, st, 0.02), outline=True)
        cap(th, B_D, tbn, 0.0, *D["hip"], 0.12, *W(st, 0.12)); th.nearonly.add(len(th.polys) - 1)
        band(th, A_D, tbn, st, 0.0, 1.04, 0.0, 0.34, near_only=True)
        band(th, B_M, tbn, st, 0.30, 0.80, 0.70, 0.88, near_only=True)
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = [(t, f + 0.6, b + 0.6) for t, f, b in D["calf"]]
        sh_.poly(B_D, prof(sb, st, 0.0, 0.52), outline=True)
        cap(sh_, B_D, sb, -0.02, *D["knee"], 0.14, *W(st, 0.14))
        band(sh_, A_D, sb, st, 0.0, 0.52, 0.0, 0.34, near_only=True)
        for t0 in (0.16, 0.30, 0.44):                                                              # leg wraps
            band(sh_, A_M, sb, st, t0, t0 + 0.05, 0.0, 1.0, inflate=0.3); keep(sh_)
        sh_.poly(A_M, prof(sb, st, 0.50, inflate=0.6), outline=True)                                # boot
        band(sh_, A_D, sb, st, 0.50, 1.04, 0.0, 0.34, inflate=0.6, near_only=True)
        sh_.poly(B_L, prof(sb, st, 0.48, 0.60, inflate=1.6), outline=True)                          # fur cuff
        band(sh_, B_M, sb, st, 0.55, 0.60, 0.0, 1.0, inflate=1.6); keep(sh_)
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        boot = [Fp(-3.8, 0.0), Fp(9.4, 0.0), Fp(10.0, 1.4), Fp(8.4, 3.0), Fp(3.8, 5.4), Fp(0.0, 7.2), Fp(-3.8, 6.8), Fp(-4.4, 2.6)]
        fo.poly(A_M, boot, outline=True)
        fo.poly(A_M, [Fp(-3.4, 5.0), Fp(2.8, 5.0), Fp(3.2, 8.8), Fp(-3.6, 8.8)])
        fo.poly(A_D, [Fp(-3.8, 0.0), Fp(9.4, 0.0), Fp(9.8, 1.0), Fp(-4.2, 1.1)])
        parts.append(fo)

    parts.append(axe_part(18, 19))
    return parts

# ------------------------------------------------------------------ AKARI
# AKARI KENJI, THE IRON LOTUS - karate and the sai.  Athletic and upright: a black gi
# crossed in a V (gold stitching on the collar, a small gold lotus on the chest), the red
# belt knotted at the front with both tails, wide black trousers to the ankle, bare feet,
# hair drawn back into a high knot tied in red, and a sai in each fist.
AKARI = dict(
    uarm=[(0.00, 4.3, 4.6), (0.18, 4.6, 4.2), (0.40, 3.8, 3.7), (0.60, 3.8, 3.4), (0.82, 3.2, 3.0), (1.00, 2.7, 2.7), (1.08, 2.6, 2.6)],
    delt=(4.6, 4.8),
    farm=[(-0.04, 2.9, 3.0), (0.14, 3.4, 3.2), (0.40, 3.1, 2.8), (0.70, 2.6, 2.4), (0.86, 2.4, 2.3)],
    elbow=(2.9, 3.1),
    thigh=[(0.00, 6.6, 7.2), (0.16, 7.0, 6.8), (0.36, 6.6, 6.2), (0.60, 6.0, 5.6), (0.82, 5.4, 5.0), (0.94, 5.0, 4.8), (1.04, 4.8, 4.6)],
    hip=(6.0, 6.6),
    calf=[(0.00, 4.8, 4.6), (0.12, 4.8, 5.0), (0.30, 4.6, 5.2), (0.50, 4.6, 5.0), (0.70, 4.8, 4.8), (0.88, 5.2, 5.0), (1.02, 5.4, 5.2)],
    knee=(4.8, 4.6),
)

def sai_part(name, a, b, J, L, depth):
    """a sai on the bone hand (a) -> tip (b), authored on its full length L: the blade
    starts at the fist's edge (the grip is in the hand, unseen), the two side prongs (yoku)
    curving out of the guard toward the tip"""
    sv = lambda j: (J[j][0], J[j][1])
    g0, g1 = sv(a), sv(b); dx, dy = g1[0] - g0[0], g1[1] - g0[1]; dl = math.hypot(dx, dy)
    if dl < 1e-3: dx, dy, dl = 1.0, 0.0, 1.0
    sb = Bone(g0, (g0[0] + dx / dl * L, g0[1] + dy / dl * L))
    S = lambda d, w: sb.along(d / L, w)               # d: units from the hand, w: across
    sp = new_part(name, a, b, sb, depth=depth)
    t0 = 3.0
    sp.poly(B_M, [S(t0 - 1.2, 1.3), S(t0 + 0.2, 1.3), S(t0 + 0.2, -1.3), S(t0 - 1.2, -1.3)], outline=True); keep(sp)   # the red grip wrap at the fist
    for sg in (1, -1):                                                                                                  # yoku
        sp.poly(A_L, [S(t0, 0.4 * sg), S(t0 + 0.6, 2.6 * sg), S(t0 + 3.4, 3.0 * sg), S(t0 + 4.6, 2.4 * sg),
                      S(t0 + 3.6, 2.2 * sg), S(t0 + 1.6, 2.0 * sg), S(t0 + 0.8, 0.6 * sg)], outline=True); keep(sp)
    blade = [S(t0, 0.9), S(L - 2.0, 0.6), S(L, 0.0), S(L - 2.0, -0.6), S(t0, -0.9)]                                    # monouchi
    sp.poly(A_L, blade, outline=True); keep(sp)
    sp.poly(WHITE, [S(t0 + 0.8, 0.4), S(L - 2.4, 0.25), S(L - 2.4, -0.05), S(t0 + 0.8, 0.0)]); keep(sp)               # its edge in the light
    sp.poly(A_M, [S(t0 - 0.2, 1.5), S(t0 + 0.6, 1.5), S(t0 + 0.6, -1.5), S(t0 - 0.2, -1.5)], outline=True); keep(sp)   # the guard
    return sp

def build_akari(ch, J, style):
    B = ch["body"]
    D = AKARI
    sv = lambda j: (J[j][0], J[j][1])
    parts = []
    GOLD = HAIR_L; RED = B_M

    # ================= torso: the gi jacket crossed in a V, the red belt, the trousers' seat
    tb = Bone(sv(0), sv(1)); L = tb.L
    tor = new_part("torso", 0, 1, tb, depth=0)
    T = lambda u, v: tb.along(v * 0.96 / L, u * 0.92)
    tor.poly(A_M, [T(-9.8, 4.0), T(-10.6, -1.2), T(-10.2, -7.6), T(9.4, -7.6), T(10.0, -1.2), T(9.2, 4.0)], outline=True)   # trousers
    tor.poly(A_D, [T(-9.8, 4.0), T(-10.6, -1.2), T(-10.2, -7.6), T(-7.0, -7.6), T(-7.2, 4.0)])
    tor.poly(SKIN, [T(-2.8, 30.4), T(4.0, 29.8), T(4.2, 26.4), T(3.4, 23.4), T(0.2, 22.4), T(-2.6, 23.6)])        # neck
    tor.poly(SKIN_D, [T(-2.8, 30.4), T(-1.0, 30.2), T(-0.8, 23.2), T(-2.6, 23.6)])
    jk = [T(-10.2, 25.0), T(-11.0, 20.4), T(-9.6, 14.6), T(-8.2, 8.4), T(-8.8, 2.6), T(8.8, 2.6), T(9.0, 8.6),
          T(10.6, 13.4), T(12.4, 17.0), T(12.2, 20.2), T(10.6, 24.0), T(5.8, 27.8), T(-2.8, 28.6), T(-8.6, 27.2)]
    tor.poly(A_M, jk, outline=True)
    tor.poly(A_D, [T(-10.2, 25.0), T(-11.0, 20.4), T(-9.6, 14.6), T(-8.2, 8.4), T(-8.8, 2.6), T(-6.0, 2.6), T(-5.6, 9.0),
                   T(-7.0, 15.4), T(-7.4, 21.0), T(-7.2, 26.4), T(-8.6, 27.2)])
    tor.poly(A_L, [T(6.4, 19.6), T(11.4, 19.2), T(11.8, 17.0), T(9.4, 15.2)]); keep(tor)                       # the chest catching the light
    tor.poly(A_D, [T(-2.0, 13.6), T(5.0, 12.4), T(10.4, 13.0), T(10.2, 14.0), T(5.0, 13.6), T(-1.8, 14.8)]); keep(tor)   # fold under the bust
    tor.poly(A_D, [T(-3.0, 7.6), T(5.0, 6.8), T(5.2, 7.8), T(-2.8, 8.6)]); keep(tor)                           # blouse over the belt
    # the V: skin, then the collar's band along both edges, gold-stitched, the lapel running on down to the belt
    tor.poly(SKIN, [T(1.6, 28.2), T(9.2, 25.4), T(6.0, 19.2)])
    tor.poly(SKIN_D, [T(5.2, 23.0), T(6.8, 23.6), T(6.0, 20.6)]); keep(tor)
    tor.poly(A_D, [T(0.4, 28.6), T(2.6, 28.4), T(7.0, 19.2), T(1.6, 2.8), T(-0.6, 2.8), T(5.0, 18.8)], outline=True); keep(tor)
    tor.poly(GOLD, [T(1.6, 28.2), T(2.2, 28.2), T(6.4, 19.2), T(6.0, 18.8)]); keep(tor)
    tor.poly(A_D, [T(8.6, 26.0), T(10.6, 25.0), T(7.2, 19.0), T(6.2, 20.2)], outline=True); keep(tor)
    # the gold lotus on the left breast (her far side: on the near lapel as we see it)
    tor.poly(GOLD, [T(-4.6, 19.8), T(-3.6, 22.2), T(-2.6, 19.8), T(-3.6, 18.8)]); keep(tor)
    tor.poly(GOLD, [T(-6.0, 20.4), T(-5.2, 21.4), T(-3.8, 19.4)]); keep(tor)
    tor.poly(GOLD, [T(-1.2, 20.4), T(-2.0, 21.4), T(-3.4, 19.4)]); keep(tor)
    # the red belt
    tor.poly(RED, [T(-9.2, 2.4), T(9.2, 2.2), T(9.2, 5.6), T(-9.0, 5.8)], outline=True); keep(tor)
    tor.poly(B_D, [T(-9.2, 2.4), T(-6.6, 2.4), T(-6.6, 5.8), T(-9.0, 5.8)]); keep(tor)
    parts.append(tor)

    # the jacket's skirt over the hips, the belt's knot and tails in front
    hm = new_part("hem", 0, 1, tb, depth=2)
    hm.poly(A_M, [T(-8.8, 3.0), T(8.8, 3.0), T(9.8, -2.4), T(9.4, -7.4), T(1.4, -8.2), T(-6.0, -8.0), T(-10.2, -6.6), T(-9.8, -1.0)], outline=True)
    hm.poly(A_D, [T(-8.8, 3.0), T(-6.4, 3.0), T(-7.0, -8.1), T(-10.2, -6.6), T(-9.8, -1.0)])
    hm.poly(A_L, [T(6.8, 1.6), T(9.0, 1.6), T(9.2, -6.0), T(7.4, -6.2)]); keep(hm)
    hm.poly(A_D, [T(-0.4, 3.0), T(1.4, 3.0), T(0.8, -8.2), T(-1.0, -8.1)], outline=True); keep(hm)           # the lapel's edge
    hm.poly(RED, [T(-9.2, 2.4), T(9.2, 2.2), T(9.2, 5.6), T(-9.0, 5.8)], outline=True); keep(hm)               # belt over the skirt's top
    hm.poly(B_D, [T(-9.2, 2.4), T(-6.6, 2.4), T(-6.6, 5.8), T(-9.0, 5.8)]); keep(hm)
    hm.poly(RED, [T(4.6, 3.0), T(6.6, 3.0), T(6.2, -7.0), T(4.2, -6.6)], outline=True); keep(hm)               # belt tails
    hm.poly(B_D, [T(4.6, 3.0), T(5.2, 3.0), T(4.8, -6.8), T(4.2, -6.6)]); keep(hm)
    hm.poly(RED, [T(6.4, 3.0), T(8.0, 3.0), T(10.2, -5.6), T(8.6, -6.2)], outline=True); keep(hm)
    hm.poly(GOLD, [T(5.0, -4.4), T(6.2, -4.4), T(6.1, -5.4), T(4.9, -5.2)]); keep(hm)                          # her name, stitched on the tail
    hm.poly(RED, [T(4.2, 1.6), T(8.4, 1.6), T(8.6, 6.2), T(4.0, 6.2)], outline=True); keep(hm)                 # knot
    hm.poly(B_L, [T(5.0, 4.8), T(7.8, 4.8), T(7.8, 5.6), T(5.0, 5.6)]); keep(hm)
    parts.append(hm)

    # ================= head: fine jaw, calm narrow eyes, hair swept back into a high knot tied in red
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    H = lambda x, y: hb.along(1.0 + y / HL_, x)
    hd.poly(SKIN, [H(-4.0, -5.4), H(1.8, -7.0), H(2.8, -8.0), H(2.6, -9.6), H(-3.8, -9.6), H(-4.6, -8.0)], outline=True)
    hd.poly(SKIN_D, [H(-4.0, -5.4), H(-2.2, -6.0), H(-2.4, -9.6), H(-3.8, -9.6), H(-4.6, -8.0)])
    face = [H(-5.4, 0.8), H(-4.6, 5.4), H(-0.6, 7.4), H(4.0, 6.6), H(6.0, 3.6), H(6.6, 1.4), H(7.2, -0.8),
            H(6.6, -2.2), H(6.6, -4.0), H(5.4, -5.8), H(2.8, -6.8), H(-0.2, -6.2), H(-2.8, -4.0), H(-5.0, -1.8)]
    hd.poly(SKIN, face, outline=True)
    hd.poly(SKIN_D, [H(-5.0, -1.8), H(-2.8, -4.0), H(-0.2, -6.2), H(1.2, -5.6), H(-1.0, -2.2), H(-3.4, 0.4)])   # jaw
    hd.poly(SKIN_L, [H(3.2, 2.0), H(5.8, 1.4), H(6.2, -0.4), H(4.0, -0.4)]); keep(hd)                           # cheekbone
    hair = [H(-6.4, 0.6), H(-5.8, 6.2), H(-1.6, 8.8), H(3.2, 8.4), H(5.8, 5.8), H(6.0, 4.0), H(3.0, 5.0),
            H(0.4, 4.6), H(-1.4, 2.6), H(-2.2, -0.4), H(-4.0, -3.0), H(-6.0, -2.0)]
    hd.poly(HAIR, hair, outline=True)
    hd.poly(HAIR_D, [H(-6.4, 0.6), H(-6.0, -2.0), H(-4.0, -3.0), H(-2.2, -0.4), H(-3.0, 2.8), H(-5.4, 4.2)])
    hd.poly(HAIR_D, [H(-1.0, 7.8), H(2.6, 8.0), H(4.6, 6.4), H(1.4, 6.8)]); keep(hd)                            # the sweep back
    hd.poly(HAIR, [H(-7.6, 6.4), H(-6.4, 10.2), H(-3.6, 11.0), H(-2.2, 8.8), H(-4.0, 6.0)], outline=True); keep(hd)   # the knot, high at the back
    hd.poly(HAIR_D, [H(-7.6, 6.4), H(-6.8, 8.6), H(-4.8, 8.0), H(-4.0, 6.0)]); keep(hd)
    hd.poly(RED, [H(-7.4, 6.6), H(-4.2, 5.4), H(-3.8, 6.4), H(-7.0, 7.8)], outline=True); keep(hd)              # the red tie
    hd.poly(HAIR, [H(-6.8, 6.6), H(-9.6, 3.0), H(-10.6, -1.4), H(-9.0, -0.6), H(-7.4, 2.4), H(-5.6, 5.6)], outline=True); keep(hd)   # its tail
    hd.poly(HAIR_D, [H(-3.0, 4.6), H(-1.6, 5.4), H(-2.0, 1.8)]); keep(hd)                                      # temple
    hd.poly(HAIR_D, [H(3.2, 3.4), H(6.4, 3.0), H(6.4, 2.3), H(3.2, 2.7)]); keep(hd)                            # brow, set level
    hd.poly(WHITE, [H(4.0, 1.7), H(6.2, 1.6), H(6.0, 0.8), H(4.2, 0.9)]); keep(hd)                              # eye
    hd.poly(INK, [H(5.0, 1.7), H(6.2, 1.6), H(6.0, 0.8), H(5.1, 0.8)]); keep(hd)
    hd.poly(INK, [H(3.8, 1.9), H(6.4, 1.8), H(6.4, 1.6), H(3.8, 1.7)]); keep(hd)                                # lash line
    hd.poly(SKIN_D, [H(5.4, -3.2), H(6.8, -3.0), H(6.8, -3.8), H(5.4, -4.0)]); keep(hd)                         # mouth
    hd.poly(SKIN_D, [H(-2.6, 0.8), H(-1.2, 1.0), H(-0.8, -1.4), H(-2.4, -1.8)]); keep(hd)                       # ear
    parts.append(hd)

    # ================= arms: black sleeves to the middle of the forearm, bare wrists and fists
    for sh_j, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        ub = Bone(sv(sh_j), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh_j, el, ub, side=side)
        st = [(t, f + 1.0, b + 1.0) for t, f, b in D["uarm"]]
        ua.poly(A_M, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(A_M, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)
        band(ua, A_D, ub, st, 0.0, 1.05, 0.0, 0.34, near_only=True)
        band(ua, A_L, ub, st, 0.14, 0.46, 0.72, 0.84, near_only=True)
        band(ua, A_D, ub, st, 0.62, 0.70, 0.30, 0.90, near_only=True); keep(ua)                                   # a crease
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        wst = D["farm"]
        fa.poly(SKIN, prof(fb, wst, 0.40, 0.90), outline=True)                                                   # the bare forearm
        band(fa, SKIN_D, fb, wst, 0.40, 0.90, 0.0, 0.30, near_only=True)
        st = [(t, f + 1.2 + 0.8 * max(t, 0), b + 1.2 + 0.8 * max(t, 0)) for t, f, b in D["farm"] if t <= 0.40] + [(0.56, 5.0, 4.6)]
        fa.poly(A_M, prof(fb, st, 0.06, 0.56), outline=True)                                                     # the sleeve, wide at its end
        cap(fa, A_M, fb, 0.0, *[e + 1.0 for e in D["elbow"]], 0.16, *W(st, 0.16))
        band(fa, A_D, fb, st, 0.0, 0.56, 0.0, 0.32, near_only=True)
        band(fa, A_D, fb, st, 0.50, 0.56, 0.0, 1.0); keep(fa)                                                     # the cuff
        k = 1.0 / fb.L; g0 = 0.88
        G = lambda d, a: fb.along(g0 + d * k, a)
        fist = [G(0.0, 2.5), G(1.8, 2.9), G(4.6, 2.7), G(5.8, 1.3), G(5.8, -1.3), G(4.6, -2.7), G(1.8, -2.7), G(0.0, -2.5)]
        fa.poly(SKIN, fist, outline=True)
        fa.poly(SKIN_D, [G(0.0, -2.5), G(1.8, -2.7), G(4.6, -2.7), G(5.8, -1.3), G(5.8, -0.4), G(0.4, -0.8)], near_only=True)
        fa.poly(SKIN_L, [G(2.0, 2.5), G(4.4, 2.3), G(4.4, 1.4), G(2.0, 1.6)], near_only=True)
        parts.append(fa)

    # ================= legs: wide black gi trousers to the ankle, bare feet
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = D["thigh"]
        th.poly(A_M, prof(tbn, st, 0.06), outline=True)
        cap(th, A_M, tbn, 0.0, *D["hip"], 0.14, *W(st, 0.14)); th.nearonly.add(len(th.polys) - 1)
        band(th, A_D, tbn, st, 0.0, 1.0, 0.0, 0.32, near_only=True)
        band(th, A_L, tbn, st, 0.24, 0.52, 0.74, 0.82, near_only=True)
        band(th, A_D, tbn, st, 0.50, 0.58, 0.40, 0.90, near_only=True); keep(th)                                 # a fold
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = D["calf"]
        sh_.poly(A_M, prof(sb, st, 0.04, 0.96), outline=True)
        cap(sh_, A_M, sb, 0.0, *D["knee"], 0.16, *W(st, 0.16))
        band(sh_, A_D, sb, st, 0.06, 0.96, 0.0, 0.32, near_only=True)
        band(sh_, A_D, sb, st, 0.88, 0.96, 0.0, 1.0); keep(sh_)                                                   # the hem
        sh_.poly(SKIN, [sb.along(0.95, 2.4), sb.along(1.06, 2.2), sb.along(1.06, -2.2), sb.along(0.95, -2.4)], outline=True)   # ankle
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        foot = [Fp(-3.0, 0.0), Fp(7.2, 0.0), Fp(7.8, 0.8), Fp(7.2, 1.8), Fp(4.6, 2.8), Fp(1.6, 4.2), Fp(-1.6, 4.6), Fp(-3.2, 3.6), Fp(-3.6, 1.4)]
        fo.poly(SKIN, foot, outline=True)
        fo.poly(SKIN_D, [Fp(-3.0, 0.0), Fp(7.2, 0.0), Fp(7.6, 0.8), Fp(-3.4, 0.8)])
        fo.poly(SKIN_L, [Fp(4.6, 2.6), Fp(7.0, 1.6), Fp(6.8, 1.0), Fp(4.4, 1.8)], near_only=True)
        parts.append(fo)

    # ================= the sai: one in each fist (gun_joints "twin")
    sL = ch["gun"]["barrel"]
    parts.append(sai_part("sain", 6, 18, J, sL, depth=3))
    parts.append(sai_part("saif", 9, 19, J, sL, depth=0))
    return parts

# ------------------------------------------------------------------ KATO
# KATO, THE PHANTOM - ninjutsu and the kusarigama.  Lean, built for speed: a charcoal
# jacket wrapped over a black under-layer and bound with a deep red sash, fitted trousers
# bound at the shins, black split-toe tabi and gloves; a deep red hood over long
# silver-white hair that spills out at his face and down his back; a black mask over the
# nose and mouth, only the eyes showing.  The kama rides in the near fist; its chain runs
# to the far fist and on to the weight (gun_joints "kusari").
KATO = dict(
    uarm=[(0.00, 4.6, 5.0), (0.18, 5.0, 4.6), (0.40, 4.2, 4.1), (0.60, 4.2, 3.8), (0.82, 3.6, 3.3), (1.00, 3.0, 3.0), (1.08, 2.9, 2.9)],
    delt=(4.9, 5.2),
    farm=[(-0.04, 3.2, 3.3), (0.14, 3.8, 3.5), (0.40, 3.4, 3.1), (0.70, 2.9, 2.7), (0.86, 2.9, 2.7)],
    elbow=(3.2, 3.4),
    thigh=[(0.00, 6.6, 7.2), (0.16, 7.0, 6.8), (0.36, 6.4, 6.0), (0.60, 5.6, 5.2), (0.82, 4.8, 4.6), (0.94, 4.4, 4.2), (1.04, 4.2, 4.0)],
    hip=(6.0, 6.4),
    calf=[(0.00, 4.2, 4.0), (0.12, 4.2, 4.6), (0.30, 3.9, 5.0), (0.50, 3.6, 4.4), (0.70, 3.4, 3.8), (0.88, 3.6, 3.8), (1.02, 3.8, 3.8)],
    knee=(4.4, 4.2),
)

def chain_part(name, a, b, J, depth, sag, n):
    """a length of chain on bone a -> b: n short links, alternately lit and dark steel,
    hanging `sag` units off the straight line at its middle (a fixed shape along the bone,
    so the run bows however long it is)"""
    sv = lambda j: (J[j][0], J[j][1])
    cb = Bone(sv(a), sv(b))
    cp = new_part(name, a, b, cb, depth=depth)
    w = 0.7
    pts = [(i / n, -sag * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for i in range(n):
        (s0, o0), (s1, o1) = pts[i], pts[i + 1]
        cp.poly(A_L if i % 2 else A_D, [cb.along(s0, o0 + w), cb.along(s1, o1 + w), cb.along(s1, o1 - w), cb.along(s0, o0 - w)])
        keep(cp)
    return cp

def build_kato(ch, J, style):
    B = ch["body"]
    D = KATO
    sv = lambda j: (J[j][0], J[j][1])
    parts = []
    RED, RED_D, RED_L = B_M, B_D, B_L
    STEEL, STEEL_D = A_L, A_D

    tb = Bone(sv(0), sv(1)); L = tb.L
    T = lambda u, v: tb.along(v * 0.96 / L, u * 0.92)

    # ================= torso: the wrapped jacket, the black under-layer, the red sash
    tor = new_part("torso", 0, 1, tb, depth=0)
    tor.poly(A_M, [T(-9.2, 4.0), T(-9.8, -1.2), T(-9.4, -7.6), T(8.8, -7.6), T(9.4, -1.2), T(8.6, 4.0)], outline=True)   # trousers' seat
    tor.poly(A_D, [T(-9.2, 4.0), T(-9.8, -1.2), T(-9.4, -7.6), T(-6.4, -7.6), T(-6.6, 4.0)])
    jk = [T(-9.6, 25.0), T(-10.4, 20.4), T(-9.0, 14.6), T(-7.8, 8.4), T(-8.4, 2.6), T(8.4, 2.6), T(8.6, 8.6),
          T(10.0, 13.4), T(11.4, 17.0), T(11.2, 20.2), T(9.8, 24.0), T(5.4, 27.6), T(-2.6, 28.4), T(-8.2, 27.0)]
    tor.poly(A_M, jk, outline=True)
    tor.poly(A_D, [T(-9.6, 25.0), T(-10.4, 20.4), T(-9.0, 14.6), T(-7.8, 8.4), T(-8.4, 2.6), T(-5.4, 2.6), T(-5.2, 9.0),
                   T(-6.6, 15.4), T(-7.0, 21.0), T(-6.8, 26.4), T(-8.2, 27.0)])
    tor.poly(A_D, [T(1.0, 28.4), T(8.8, 25.2), T(5.6, 18.6), T(1.2, 12.0), T(-0.8, 12.6)], outline=True); keep(tor)   # the black under-layer in the V
    tor.poly(A_M, [T(5.0, 18.8), T(10.6, 18.4), T(10.4, 12.6), T(1.6, 3.0), T(-0.4, 3.0), T(4.8, 12.6)], outline=True); keep(tor)   # the wrap's crossing edge
    tor.poly(A_D, [T(2.0, 9.4), T(8.4, 9.0), T(8.4, 10.0), T(2.4, 10.6)]); keep(tor)                             # the jacket blousing over the sash
    # the red sash, wide, wound twice
    tor.poly(RED, [T(-8.8, 1.6), T(8.8, 1.4), T(8.8, 7.4), T(-8.6, 7.6)], outline=True); keep(tor)
    tor.poly(RED_D, [T(-8.8, 1.6), T(-6.0, 1.6), T(-6.0, 7.6), T(-8.6, 7.6)]); keep(tor)
    tor.poly(RED_D, [T(-6.0, 4.2), T(8.8, 4.0), T(8.8, 4.8), T(-6.0, 5.0)]); keep(tor)
    parts.append(tor)

    # the jacket's skirt over the hips, the sash knotted at the back with its tails
    hm = new_part("hem", 0, 1, tb, depth=2)
    hm.poly(A_M, [T(-8.4, 3.0), T(8.4, 3.0), T(9.2, -2.4), T(8.6, -6.4), T(1.4, -7.2), T(-5.8, -7.0), T(-9.6, -5.6), T(-9.2, -1.0)], outline=True)
    hm.poly(A_D, [T(-8.4, 3.0), T(-6.0, 3.0), T(-6.6, -7.1), T(-9.6, -5.6), T(-9.2, -1.0)])
    hm.poly(A_D, [T(0.2, 3.0), T(1.8, 3.0), T(1.4, -7.2), T(-0.4, -7.1)], outline=True); keep(hm)               # the wrap's edge
    hm.poly(RED, [T(-8.8, 1.6), T(8.8, 1.4), T(8.8, 7.4), T(-8.6, 7.6)], outline=True); keep(hm)
    hm.poly(RED_D, [T(-8.8, 1.6), T(-6.0, 1.6), T(-6.0, 7.6), T(-8.6, 7.6)]); keep(hm)
    hm.poly(RED_D, [T(-6.0, 4.2), T(8.8, 4.0), T(8.8, 4.8), T(-6.0, 5.0)]); keep(hm)
    hm.poly(RED, [T(-9.8, 6.6), T(-7.6, 6.6), T(-8.8, -6.4), T(-11.0, -5.6)], outline=True); keep(hm)            # the tails, behind
    hm.poly(RED_D, [T(-11.6, 5.6), T(-9.8, 6.4), T(-12.8, -3.0), T(-14.2, -2.0)], outline=True); keep(hm)
    hm.poly(RED, [T(-11.2, 4.4), T(-7.6, 4.0), T(-7.4, 8.4), T(-11.0, 8.6)], outline=True); keep(hm)             # the knot
    parts.append(hm)

    # the hood's drape over the shoulders (a short red cowl), over the jacket
    cw = new_part("cowl", 0, 1, tb, depth=1)
    cw.poly(RED, [T(-10.6, 29.6), T(-11.4, 24.6), T(-8.4, 21.8), T(-1.0, 22.6), T(6.4, 22.8), T(9.6, 24.6), T(7.4, 28.6), T(2.0, 31.0), T(-5.6, 31.4)], outline=True)
    cw.poly(RED_D, [T(-10.6, 29.6), T(-11.4, 24.6), T(-8.4, 21.8), T(-5.0, 22.2), T(-6.4, 27.0), T(-7.2, 30.8)])
    cw.poly(RED_L, [T(3.4, 28.2), T(7.6, 26.2), T(7.0, 25.0), T(3.0, 26.8)]); keep(cw)
    cw.poly(RED_D, [T(-2.0, 23.4), T(6.0, 23.6), T(6.0, 24.4), T(-2.0, 24.2)]); keep(cw)                          # its hem's fold
    # the long silver hair, out from under the back of the hood and down to the sash
    cw.poly(HAIR, [T(-6.0, 32.4), T(-11.6, 30.4), T(-14.6, 22.0), T(-15.4, 12.0), T(-13.6, 5.6), T(-11.4, 7.4), T(-10.6, 16.0), T(-8.8, 25.0)], outline=True); keep(cw)
    cw.poly(HAIR_D, [T(-11.6, 30.4), T(-14.6, 22.0), T(-15.4, 12.0), T(-13.6, 5.6), T(-13.0, 13.0), T(-12.6, 24.0)]); keep(cw)
    cw.poly(HAIR_L, [T(-8.4, 30.2), T(-10.4, 26.0), T(-11.6, 18.0), T(-10.8, 19.0), T(-9.2, 26.0)]); keep(cw)
    cw.poly(HAIR_D, [T(-12.0, 21.0), T(-11.6, 12.0), T(-12.2, 11.6), T(-12.8, 20.0)]); keep(cw)                       # a parting between strands
    parts.append(cw)

    # ================= head: the deep red hood, silver hair spilling out at the face, the black mask
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    H = lambda x, y: hb.along(1.0 + y / HL_, x)
    hood = [H(-8.6, -3.0), H(-8.8, 3.6), H(-6.8, 8.8), H(-2.4, 11.6), H(3.4, 11.4), H(7.0, 8.6), H(8.4, 4.4),
            H(8.0, -1.0), H(6.2, -7.8), H(-1.0, -9.8), H(-6.8, -8.0)]
    hd.poly(RED, hood, outline=True)
    hd.poly(RED_D, [H(-8.6, -3.0), H(-8.8, 3.6), H(-6.8, 8.8), H(-3.6, 10.8), H(-4.4, 4.0), H(-4.6, -6.0), H(-6.8, -8.0)])
    hd.poly(RED_L, [H(0.6, 10.6), H(4.8, 10.0), H(6.2, 8.0), H(2.4, 8.6)]); keep(hd)                              # the crown catching the light
    hd.poly(RED_D, [H(-1.6, 6.8), H(1.6, 9.4), H(2.6, 8.8), H(-0.6, 6.2)]); keep(hd)                              # a fold
    # the opening: the face in the hood's shadow, the black mask over the nose and mouth,
    # silver hair across the brow and down past the jaw on both sides
    hd.poly(INK, [H(0.8, 7.4), H(6.8, 7.2), H(8.0, 2.0), H(7.8, -4.0), H(5.8, -7.4), H(0.6, -6.6), H(0.0, 1.0)]); keep(hd)
    hd.poly(SKIN_D, [H(2.6, 4.6), H(7.4, 4.4), H(8.0, 0.6), H(2.8, 0.8)]); keep(hd)                                # brow and eyes
    hd.poly(SKIN, [H(4.4, 3.4), H(7.6, 3.2), H(7.8, 1.2), H(4.6, 1.4)]); keep(hd)
    hd.poly(INK, [H(4.0, 4.2), H(7.8, 3.6), H(7.8, 3.0), H(4.0, 3.4)]); keep(hd)                                  # brow, drawn down hard
    hd.poly(INK, [H(5.2, 2.6), H(7.8, 2.4), H(7.8, 1.6), H(5.2, 1.8)]); keep(hd)                                  # the eye, narrow
    hd.poly(B_L, [H(6.4, 2.4), H(7.2, 2.3), H(7.2, 1.8), H(6.4, 1.9)]); keep(hd)                                  # a red glint
    hd.poly(A_D, [H(2.4, 0.8), H(8.4, 0.6), H(8.8, -1.4), H(7.4, -5.8), H(5.0, -7.6), H(1.6, -6.6), H(1.4, -1.6)], outline=True); keep(hd)   # the mask
    hd.poly(A_M, [H(6.4, 0.2), H(8.4, 0.0), H(8.2, -1.4), H(6.6, -1.2)]); keep(hd)                                # the nose's ridge under it
    hd.poly(A_M, [H(4.0, -3.4), H(7.4, -3.6), H(7.2, -4.2), H(4.0, -4.0)]); keep(hd)                              # a fold
    hd.poly(HAIR, [H(0.6, 7.6), H(5.6, 7.8), H(8.2, 5.6), H(7.0, 4.6), H(4.6, 5.6), H(2.6, 4.4), H(1.0, 4.8)], outline=True); keep(hd)   # bangs
    hd.poly(HAIR_D, [H(4.6, 5.6), H(7.0, 4.6), H(7.6, 5.2), H(5.4, 6.4)]); keep(hd)
    hd.poly(HAIR, [H(0.4, 5.0), H(2.0, 4.6), H(2.2, -3.0), H(1.4, -9.4), H(0.2, -8.4), H(-0.2, -2.0)], outline=True); keep(hd)   # a lock down past the jaw
    hd.poly(HAIR_D, [H(0.2, -8.4), H(1.4, -9.4), H(1.6, -4.0), H(0.6, -2.0)]); keep(hd)
    parts.append(hd)

    # ================= arms: charcoal sleeves, red-and-black wraps on the forearms, black gloves
    for sh_j, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        ub = Bone(sv(sh_j), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh_j, el, ub, side=side)
        st = [(t, f + 0.8, b + 0.8) for t, f, b in D["uarm"]]
        ua.poly(A_M, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(A_M, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)
        band(ua, A_D, ub, st, 0.0, 1.05, 0.0, 0.34, near_only=True)
        keep(ua)
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        wst = [(t, f + 0.4, b + 0.4) for t, f, b in D["farm"]]
        fa.poly(A_M, prof(fb, wst, 0.0, 0.90), outline=True)
        cap(fa, A_M, fb, 0.0, *[e + 0.6 for e in D["elbow"]], 0.16, *W(wst, 0.16))
        band(fa, A_D, fb, wst, 0.0, 0.90, 0.0, 0.32, near_only=True)
        for t0 in (0.36, 0.52, 0.68):                                                                              # the wraps, red over black
            band(fa, RED, fb, wst, t0, t0 + 0.08, 0.0, 1.0)
            band(fa, RED_D, fb, wst, t0, t0 + 0.08, 0.0, 0.34, near_only=True)
        keep(fa)
        k = 1.0 / fb.L; g0 = 0.88
        G = lambda d, a: fb.along(g0 + d * k, a)
        if side == "n":
            # the kama, gripped near the end of its handle: the haft rises out of the fist (the
            # thumb's side), the blade set across its head, curving forward and down to the point
            fa.poly(RED_D, [G(1.2, -1.8), G(3.8, -1.8), G(5.8, -15.6), G(3.2, -15.6)], outline=True); keep(fa)        # the haft, wrapped red
            fa.poly(RED, [G(2.4, -4.0), G(3.6, -4.0), G(5.0, -14.6), G(3.8, -14.6)]); keep(fa)
            fa.poly(RED_L, [G(2.6, -7.0), G(3.4, -7.0), G(3.8, -9.6), G(3.0, -9.6)]); keep(fa)
            fa.poly(STEEL, [G(1.0, 1.4), G(3.8, 1.4), G(3.8, 3.4), G(1.0, 3.4)], outline=True); keep(fa)            # the ring at its butt (the chain's end)
            fa.poly(STEEL_D, [G(2.8, -14.6), G(6.4, -14.4), G(6.4, -17.4), G(3.0, -17.6)], outline=True); keep(fa)   # the collar at its head
            blade = [G(5.8, -17.0), G(10.0, -17.6), G(14.6, -16.4), G(18.2, -13.6), G(20.0, -9.8), G(17.8, -11.8), G(14.2, -13.8), G(9.8, -14.8), G(6.0, -15.0)]
            fa.poly(STEEL, blade, outline=True); keep(fa)
            fa.poly(STEEL_D, [G(6.0, -16.8), G(10.0, -17.4), G(14.6, -16.2), G(18.2, -13.4), G(14.6, -15.2), G(10.0, -16.2)]); keep(fa)   # its back
            fa.poly(WHITE, [G(9.8, -15.0), G(14.2, -14.0), G(17.4, -11.8), G(14.4, -13.4), G(10.0, -14.4)]); keep(fa)    # the edge
        fist = [G(0.0, 2.6), G(1.8, 3.0), G(4.6, 2.8), G(5.8, 1.3), G(5.8, -1.3), G(4.6, -2.8), G(1.8, -2.8), G(0.0, -2.6)]
        fa.poly(A_D, fist, outline=True)                                                                              # gloved
        fa.poly(A_M, [G(2.0, 2.6), G(4.4, 2.4), G(4.4, 1.4), G(2.0, 1.6)], near_only=True)
        fa.poly(SKIN, [G(4.6, 0.6), G(5.6, 0.4), G(5.6, -1.0), G(4.6, -1.2)], near_only=True)                         # bare knuckles past the glove's cut
        parts.append(fa)

    # ================= legs: fitted trousers, bound at the shin, split-toe tabi
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = D["thigh"]
        th.poly(A_M, prof(tbn, st, 0.06), outline=True)
        cap(th, A_M, tbn, 0.0, *D["hip"], 0.14, *W(st, 0.14)); th.nearonly.add(len(th.polys) - 1)
        band(th, A_D, tbn, st, 0.0, 1.0, 0.0, 0.32, near_only=True)
        band(th, A_L, tbn, st, 0.26, 0.50, 0.76, 0.82, near_only=True); keep(th)
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = D["calf"]
        sh_.poly(A_M, prof(sb, st, 0.04, 0.96), outline=True)
        cap(sh_, A_M, sb, 0.0, *D["knee"], 0.16, *W(st, 0.16))
        band(sh_, A_D, sb, st, 0.30, 0.96, 0.0, 1.0)                                                               # the black shin binding
        band(sh_, A_D, sb, st, 0.04, 0.30, 0.0, 0.32, near_only=True)
        for t0 in (0.38, 0.58, 0.78):
            band(sh_, RED_D, sb, st, t0, t0 + 0.05, 0.0, 1.0)                                                       # its red cords
        keep(sh_)
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        foot = [Fp(-3.0, 0.0), Fp(7.0, 0.0), Fp(7.6, 0.8), Fp(7.0, 1.8), Fp(4.4, 2.8), Fp(1.6, 4.4), Fp(-1.6, 4.8), Fp(-3.2, 3.8), Fp(-3.6, 1.4)]
        fo.poly(A_D, foot, outline=True)
        fo.poly(A_M, [Fp(1.6, 4.2), Fp(4.2, 2.8), Fp(3.8, 2.2), Fp(1.4, 3.4)], near_only=True)
        fo.poly(INK, [Fp(5.0, 0.2), Fp(5.6, 0.2), Fp(5.2, 2.2), Fp(4.6, 2.2)], near_only=True)                       # the split toe
        parts.append(fo)

    # ================= the chain: near fist -> far fist (slack) -> the weight; the weight itself
    parts.append(chain_part("chainA", 6, 9, J, depth=1, sag=3.0, n=10))
    parts.append(chain_part("chainB", 9, 18, J, depth=1, sag=1.2, n=12))
    wb = Bone(sv(18), sv(19))
    wt = new_part("weight", 18, 19, wb, depth=1)
    wt.poly(STEEL_D, [wb.along(-0.15, 0.0), wb.along(0.2, 1.4), wb.along(0.75, 1.9), wb.along(1.05, 0.9), wb.along(1.05, -0.9),
                      wb.along(0.75, -1.9), wb.along(0.2, -1.4)], outline=True)
    wt.poly(STEEL, [wb.along(0.2, 0.9), wb.along(0.7, 1.4), wb.along(0.9, 0.6), wb.along(0.4, 0.2)]); keep(wt)
    parts.append(wt)
    return parts

# ------------------------------------------------------------------ VARK
# VARK, THE APEX PREDATOR - an alien hunter.  Teal-green hide under charcoal plates of
# natural armour, red markings; an elongated skull swept back into a spiked crest, a long
# toothed jaw; huge shoulders and forearms, three claws to a hand; digitigrade legs on
# long clawed feet; a plated tail; a bone blade out of each forearm (gun_joints "blades").
VARK = dict(
    uarm=[(0.00, 6.4, 6.8), (0.18, 7.0, 6.4), (0.40, 5.8, 5.8), (0.60, 6.0, 5.4), (0.82, 5.0, 4.6), (1.00, 4.4, 4.2), (1.08, 4.2, 4.0)],
    delt=(7.2, 7.6),
    farm=[(-0.04, 4.6, 4.6), (0.14, 6.0, 5.2), (0.40, 5.6, 4.8), (0.70, 4.6, 4.0), (0.86, 4.0, 3.6)],
    elbow=(4.6, 4.8),
    thigh=[(0.00, 8.4, 9.0), (0.16, 9.0, 8.6), (0.36, 8.4, 7.8), (0.60, 7.4, 6.6), (0.82, 6.0, 5.4), (0.94, 5.4, 5.0), (1.04, 5.0, 4.8)],
    hip=(7.6, 8.2),
    calf=[(0.00, 5.0, 4.8), (0.12, 5.2, 6.0), (0.30, 4.8, 6.6), (0.50, 4.0, 5.4), (0.70, 3.4, 4.2), (0.88, 3.2, 3.6), (1.02, 3.4, 3.6)],
    knee=(5.4, 5.2),
)

def bone_blade(name, a, b, J, L, depth):
    """a bone blade out of the forearm on bone hand (a) -> tip (b), authored on its full
    length L: rooted back along the forearm, curving to a point; a ridged spine"""
    sv = lambda j: (J[j][0], J[j][1])
    g0, g1 = sv(a), sv(b); dx, dy = g1[0] - g0[0], g1[1] - g0[1]; dl = math.hypot(dx, dy)
    if dl < 1e-3: dx, dy, dl = 1.0, 0.0, 1.0
    sb = Bone(g0, (g0[0] + dx / dl * L, g0[1] + dy / dl * L))
    S = lambda d, w: sb.along(d / L, w)
    bp = new_part(name, a, b, sb, depth=depth)
    edge = [S(-5.0, 3.2), S(2.0, 4.0), S(8.0, 3.6), S(13.0, 2.4), S(L, 0.0), S(12.0, 0.8), S(6.0, 0.6), S(-5.0, 0.4)]
    bp.poly(A_M, edge, outline=True); keep(bp)
    bp.poly(A_D, [S(-5.0, 0.4), S(6.0, 0.6), S(12.0, 0.8), S(L - 1.0, 0.3), S(12.0, 1.6), S(6.0, 1.6), S(-5.0, 1.4)]); keep(bp)   # its underside
    bp.poly(A_L, [S(0.0, 3.4), S(8.0, 3.2), S(13.0, 2.0), S(8.0, 2.6), S(0.0, 2.8)]); keep(bp)                                    # the edge
    for d in (-2.0, 2.4, 6.6):                                                                                                    # ridges
        bp.poly(A_D, [S(d, 1.8), S(d + 0.8, 1.8), S(d + 1.2, 3.0), S(d + 0.4, 3.2)]); keep(bp)
    return bp

def build_vark(ch, J, style):
    B = ch["body"]
    D = VARK
    sv = lambda j: (J[j][0], J[j][1])
    parts = []
    HIDE, HIDE_D, HIDE_L = SKIN, SKIN_D, SKIN_L
    PLATE, PLATE_D, PLATE_L = HAIR, HAIR_D, HAIR_L
    BONE, BONE_D, BONE_L = A_M, A_D, A_L
    RED, RED_D, RED_L = B_M, B_D, B_L

    # ================= the tail: two plated lengths, tapering, spines along the top
    for a, b, w0, w1, nm in ((0, 16, 5.6, 4.0, "tail1"), (16, 17, 4.0, 1.2, "tail2")):
        tb_ = Bone(sv(a), sv(b))
        tp = new_part(nm, a, b, tb_, depth=0)
        st = [(-0.06, w0, w0), (0.5, (w0 + w1) / 2 + 0.3, (w0 + w1) / 2 + 0.3), (1.08, w1, w1)]
        tp.poly(HIDE, prof(tb_, st, -0.06, 1.08), outline=True)
        band(tp, HIDE_D, tb_, st, -0.06, 1.08, 0.0, 0.40)
        for t0 in (0.1, 0.4, 0.7):
            band(tp, PLATE, tb_, st, t0, t0 + 0.2, 0.45, 1.0, outline=True)
            band(tp, PLATE_L, tb_, st, t0 + 0.02, t0 + 0.08, 0.80, 0.95)
        keep(tp)
        if nm == "tail2":
            tp.poly(BONE, [tb_.along(0.92, 1.4), tb_.along(1.45, 0.0), tb_.along(0.92, -1.4)], outline=True); keep(tp)   # the barb
        parts.append(tp)

    # ================= torso: a deep, hunched chest under plates, the spines down the back
    tb = Bone(sv(0), sv(1)); L = tb.L
    T = lambda u, v: tb.along(v * 0.96 / L, u * 0.92)
    tor = new_part("torso", 0, 1, tb, depth=0)
    body = [T(-11.0, 6.0), T(-12.0, -2.0), T(-10.0, -8.0), T(9.0, -8.0), T(11.0, -1.0), T(12.0, 8.0), T(15.6, 16.0),
            T(16.6, 24.0), T(14.0, 31.0), T(6.0, 35.0), T(-6.0, 34.0), T(-13.0, 28.0), T(-14.0, 18.0)]
    tor.poly(HIDE, body, outline=True)
    tor.poly(HIDE_D, [T(-11.0, 6.0), T(-12.0, -2.0), T(-10.0, -8.0), T(-6.0, -8.0), T(-7.0, 6.0), T(-9.0, 18.0), T(-8.0, 30.0), T(-13.0, 28.0), T(-14.0, 18.0)])
    tor.poly(HIDE_L, [T(9.0, 26.0), T(14.4, 25.0), T(14.0, 18.0), T(10.0, 20.0)]); keep(tor)                     # the chest catching the light
    for v0 in (4.0, 9.0, 14.0):                                                                                  # the belly's ridged plates
        tor.poly(PLATE, [T(4.0, v0), T(11.0, v0 + 0.4), T(12.0, v0 + 3.6), T(4.4, v0 + 3.6)], outline=True); keep(tor)
        tor.poly(PLATE_L, [T(8.0, v0 + 2.6), T(11.4, v0 + 2.8), T(11.6, v0 + 3.4), T(8.0, v0 + 3.3)]); keep(tor)
    tor.poly(RED, [T(2.0, 20.0), T(12.0, 22.0), T(11.0, 23.2), T(2.4, 21.6)]); keep(tor)                          # markings
    tor.poly(RED, [T(-4.0, 10.0), T(-1.0, 22.0), T(-2.2, 22.4), T(-5.2, 10.6)]); keep(tor)
    tor.poly(PLATE, [T(-10.0, 4.0), T(10.0, 4.0), T(10.0, -8.0), T(-10.0, -8.0)], outline=True); keep(tor)         # the plated hips
    tor.poly(PLATE_D, [T(-10.0, 4.0), T(-6.0, 4.0), T(-6.0, -8.0), T(-10.0, -8.0)]); keep(tor)
    for v0, h in ((30.0, 6.0), (24.0, 7.0), (18.0, 6.0), (12.0, 5.0)):                                            # spines
        tor.poly(BONE, [T(-11.0, v0), T(-11.0 - h, v0 + h * 0.6), T(-11.6, v0 + 3.0)], outline=True); keep(tor)
    parts.append(tor)

    # ================= head: the elongated skull swept back into a spiked crest, the long jaw
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    H = lambda x, y: hb.along(1.0 + y / HL_, x)
    skull = [H(-6.0, -6.0), H(-12.0, 2.0), H(-18.0, 9.0), H(-14.0, 11.0), H(-4.0, 9.6), H(4.0, 7.6), H(10.0, 4.0),
             H(13.4, 0.6), H(12.0, -1.6), H(4.0, -1.0), H(-2.0, -5.0)]
    hd.poly(PLATE, skull, outline=True)
    hd.poly(PLATE_D, [H(-6.0, -6.0), H(-12.0, 2.0), H(-18.0, 9.0), H(-14.0, 6.0), H(-6.0, 2.0), H(-2.0, -5.0)])
    hd.poly(PLATE_L, [H(-10.0, 9.6), H(2.0, 8.2), H(8.0, 5.4), H(2.0, 6.6), H(-8.0, 8.0)]); keep(hd)
    for x0, y0, x1, y1 in ((-16.0, 10.0, -24.0, 16.0), (-10.0, 10.4, -15.0, 18.0), (-3.0, 9.6, -6.0, 16.0)):     # the crest's horns
        hd.poly(BONE, [H(x0 + 2.0, y0 - 0.6), H(x1, y1), H(x0 - 1.4, y0 - 0.8)], outline=True); keep(hd)
    jaw = [H(-2.0, -5.0), H(4.0, -1.6), H(12.4, -1.6), H(12.0, -4.0), H(6.0, -6.4), H(-1.0, -8.0)]
    hd.poly(HIDE, jaw, outline=True); keep(hd)
    hd.poly(HIDE_D, [H(-1.0, -8.0), H(6.0, -6.4), H(12.0, -4.0), H(6.0, -5.0), H(-0.6, -6.4)]); keep(hd)
    hd.poly(RED_D, [H(3.0, -1.0), H(13.0, -0.6), H(12.8, -2.0), H(3.6, -2.4)]); keep(hd)                           # the mouth
    hd.poly(RED_D, [H(3.0, -0.4), H(13.4, 0.0), H(13.0, -3.0), H(3.6, -3.4)]); keep(hd)                            # the mouth, open
    for x in (6.0, 10.6):                                                                                           # fangs, top and bottom
        hd.poly(BONE_L, [H(x, -0.2), H(x + 1.0, -0.2), H(x + 0.5, -2.4)]); keep(hd)
    hd.poly(BONE_L, [H(8.0, -3.2), H(9.0, -3.2), H(8.5, -1.2)]); keep(hd)
    hd.poly(INK, [H(5.4, 3.6), H(8.8, 2.6), H(8.6, 1.6), H(5.4, 2.4)]); keep(hd)                                    # the eye socket
    hd.poly(RED_L, [H(6.4, 3.0), H(8.2, 2.4), H(8.0, 1.9), H(6.4, 2.4)]); keep(hd)                                  # the eye
    hd.poly(RED, [H(0.0, 5.6), H(6.0, 5.0), H(6.0, 4.4), H(0.4, 4.8)]); keep(hd)                                    # a marking over the brow
    parts.append(hd)

    # ================= arms: huge shoulders under a spiked plate, armoured forearms, three claws
    for sh_j, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        ub = Bone(sv(sh_j), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh_j, el, ub, side=side)
        st = D["uarm"]
        ua.poly(HIDE, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(HIDE, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)
        band(ua, HIDE_D, ub, st, 0.0, 1.05, 0.0, 0.34, near_only=True)
        band(ua, HIDE_L, ub, st, 0.20, 0.50, 0.74, 0.86, near_only=True)
        ua.poly(PLATE, dome(ub, 0.0, 8.0, 8.4, n=5) + [ub.along(0.30, 6.6), ub.along(0.30, -6.6)], outline=True, near_only=True)   # the shoulder plate
        ua.poly(BONE, [ub.along(-0.10, 6.0), ub.along(-0.36, 11.0), ub.along(0.02, 8.2)], outline=True, near_only=True)            # its spike
        keep(ua)
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        st = D["farm"]
        fa.poly(HIDE, prof(fb, st, 0.0, 0.90), outline=True)
        cap(fa, HIDE, fb, 0.0, *D["elbow"], 0.16, *W(st, 0.16))
        band(fa, HIDE_D, fb, st, 0.0, 0.90, 0.0, 0.32, near_only=True)
        band(fa, PLATE, fb, st, 0.10, 0.80, 0.55, 1.0, outline=True)                                                 # the forearm plate (the blade's sheath)
        band(fa, PLATE_L, fb, st, 0.14, 0.70, 0.84, 0.96)
        band(fa, RED, fb, st, 0.70, 0.78, 0.55, 1.0)                                                                  # the slit the blade comes out of
        keep(fa)
        k = 1.0 / fb.L; g0 = 0.86
        G = lambda d, a: fb.along(g0 + d * k, a)
        hand = [G(0.0, 3.4), G(2.0, 3.8), G(5.0, 3.4), G(6.0, 1.0), G(6.0, -2.0), G(4.0, -3.6), G(0.0, -3.2)]
        fa.poly(HIDE, hand, outline=True)
        fa.poly(HIDE_D, [G(0.0, -3.2), G(4.0, -3.6), G(6.0, -2.0), G(5.6, -0.8), G(0.4, -1.0)], near_only=True)
        for a0, a1 in ((2.8, 1.6), (0.4, -0.8), (-1.8, -3.0)):                                                       # three hooked claws
            fa.poly(BONE_D, [G(5.4, a0), G(11.4, a0 - 0.6), G(13.2, a1 - 2.0), G(10.0, a1 - 0.2), G(5.6, a1)], outline=True)
        keep(fa)
        parts.append(fa)

    # ================= legs: heavy thighs, plated shins, long digitigrade clawed feet
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = D["thigh"]
        th.poly(HIDE, prof(tbn, st, 0.06), outline=True)
        cap(th, HIDE, tbn, 0.0, *D["hip"], 0.14, *W(st, 0.14)); th.nearonly.add(len(th.polys) - 1)
        band(th, HIDE_D, tbn, st, 0.0, 1.0, 0.0, 0.32, near_only=True)
        band(th, HIDE_L, tbn, st, 0.24, 0.52, 0.76, 0.86, near_only=True)
        band(th, RED, tbn, st, 0.40, 0.46, 0.50, 1.0, near_only=True); keep(th)                                       # a marking
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = D["calf"]
        sh_.poly(HIDE, prof(sb, st, 0.04, 0.96), outline=True)
        cap(sh_, HIDE, sb, 0.0, *D["knee"], 0.16, *W(st, 0.16))
        band(sh_, HIDE_D, sb, st, 0.04, 0.96, 0.0, 0.32, near_only=True)
        band(sh_, PLATE, sb, st, 0.08, 0.70, 0.60, 1.0, outline=True)                                                 # the shin plate
        band(sh_, PLATE_L, sb, st, 0.12, 0.60, 0.86, 0.96); keep(sh_)
        sh_.poly(BONE, [sb.along(0.02, 4.6), sb.along(-0.14, 8.0), sb.along(0.14, 5.4)], outline=True, near_only=True); keep(sh_)   # the knee spur
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        foot = [Fp(-2.6, ah + 1.6), Fp(-1.0, ah + 2.4), Fp(2.4, 3.0), Fp(9.0, 1.8), Fp(10.6, 0.6), Fp(8.0, 0.0), Fp(0.6, 0.0), Fp(-1.4, 1.2)]
        fo.poly(HIDE, foot, outline=True)                                                                             # the long foot, its heel raised
        fo.poly(HIDE_D, [Fp(0.6, 0.0), Fp(8.0, 0.0), Fp(9.4, 1.0), Fp(0.4, 1.4)])
        fo.poly(BONE, [Fp(-2.4, ah + 1.2), Fp(-5.0, ah + 0.4), Fp(-2.6, ah - 0.4)], outline=True, near_only=True)    # the dewclaw
        for x0 in (8.4, 10.2):                                                                                        # the toe claws
            fo.poly(PLATE_D, [Fp(x0, 1.6), Fp(x0 + 3.2, 0.8), Fp(x0 + 3.6, -0.2), Fp(x0 + 0.6, 0.0)], outline=True)
        keep(fo)
        parts.append(fo)

    # ================= the bone blades (gun_joints "blades")
    bL = ch["gun"]["barrel"]
    parts.append(bone_blade("bladen", 6, 18, J, bL, depth=3))
    parts.append(bone_blade("bladef", 9, 19, J, bL, depth=0))
    return parts

# ------------------------------------------------------------------ AEGIS-09
# AEGIS-09, THE MACHINE - a purpose-built combat android.  At rest almost human: a slim,
# elegant female figure, upright and still, long silver-white hair falling down her back.
# Up close, unmistakably artificial: a white synthetic shell over black mechanics, seams
# between the plates, an exposed black spine-and-rib section at the waist with red
# energy channels, black joints with hydraulic pistons behind the elbows and knees, a
# cranial unit over the ear, red optical sensors for eyes, a red core in the chest.  Her
# forearms are heavy black-and-white housings with a red emitter strip along the top: the
# plasma blades project out of them past the fist (gun_joints "blades", the bone running
# 18 / 19), red light with a white-hot core.
# Ramps: SKIN the white shell (and her face), HAIR the silver hair, A the black
# mechanics, B the red light (eyes, core, channels, the blades).
AEGIS = dict(
    uarm=[(0.00, 3.9, 4.2), (0.18, 4.1, 3.8), (0.40, 3.5, 3.5), (0.60, 3.5, 3.2), (0.82, 3.0, 2.8), (1.00, 2.7, 2.7), (1.08, 2.6, 2.6)],
    delt=(4.3, 4.5),
    farm=[(-0.04, 3.0, 3.0), (0.14, 4.0, 3.6), (0.40, 4.2, 3.6), (0.70, 3.8, 3.2), (0.86, 3.2, 2.8)],   # the blade housings: heavier than a human forearm
    elbow=(2.9, 3.1),
    thigh=[(0.00, 5.2, 6.2), (0.14, 5.4, 5.8), (0.32, 5.0, 5.0), (0.56, 4.3, 4.0), (0.78, 3.5, 3.3), (0.94, 3.0, 3.0), (1.04, 3.1, 3.0)],
    hip=(4.9, 5.6),
    calf=[(0.00, 3.2, 3.1), (0.10, 3.2, 3.8), (0.28, 3.0, 4.2), (0.46, 2.6, 3.7), (0.66, 2.1, 2.6), (0.84, 1.9, 2.0), (1.04, 2.1, 2.2)],
    knee=(3.3, 3.1),
)

def plasma_blade(name, a, b, J, L, depth):
    """a plasma blade projected from the forearm housing on bone hand (a) -> tip (b),
    authored on its full length L: a straight, slightly curved edge of red light with a
    white-hot core, rooted in the emitter above the fist"""
    sv = lambda j: (J[j][0], J[j][1])
    g0, g1 = sv(a), sv(b); dx, dy = g1[0] - g0[0], g1[1] - g0[1]; dl = math.hypot(dx, dy)
    if dl < 1e-3: dx, dy, dl = 1.0, 0.0, 1.0
    sb = Bone(g0, (g0[0] + dx / dl * L, g0[1] + dy / dl * L))
    S = lambda d, w: sb.along(d / L, w)
    bp = new_part(name, a, b, sb, depth=depth)
    glow = [S(-3.0, 4.2), S(4.0, 4.6), S(L * 0.6, 4.0), S(L * 0.9, 2.8), S(L + 1.0, 1.2), S(L * 0.8, 0.0), S(0.0, 0.4), S(-3.0, 1.0)]
    bp.poly(B_D, glow); keep(bp)                                                       # the outer glow (no ink: light)
    bp.poly(B_M, [S(-2.0, 3.6), S(4.0, 3.9), S(L * 0.6, 3.4), S(L * 0.9, 2.4), S(L, 1.4), S(L * 0.6, 1.4), S(-2.0, 1.6)]); keep(bp)
    bp.poly(B_L, [S(-1.0, 3.0), S(L * 0.6, 2.8), S(L * 0.9, 2.0), S(L * 0.6, 2.2), S(-1.0, 2.2)]); keep(bp)   # the edge
    bp.poly(WHITE, [S(0.0, 2.6), S(L * 0.55, 2.5), S(L * 0.55, 2.3), S(0.0, 2.4)]); keep(bp)                    # the white-hot core
    return bp

def build_aegis(ch, J, style):
    B = ch["body"]
    D = AEGIS
    sv = lambda j: (J[j][0], J[j][1])
    parts = []
    SH, SH_D, SH_L = SKIN, SKIN_D, SKIN_L          # the white shell
    MK, MK_D, MK_L = A_M, A_D, A_L                 # the black mechanics
    RD, RD_D, RD_L = B_M, B_D, B_L                 # the red light

    # ================= hair: long, straight, silver-white, down her back (joints 16-17)
    for a_, b_, t0, t1, w0, w1, nm in ((3, 16, 0.10, 1.04, 4.6, 3.6, "hair0"), (16, 17, -0.04, 1.0, 3.6, 1.2, "hair1")):
        hb_ = Bone(sv(a_), sv(b_))
        hp = new_part(nm, a_, b_, hb_, depth=0)
        st = [(t0, w0, w0), ((t0 + t1) / 2, (w0 + w1) / 2 + 0.4, (w0 + w1) / 2 + 0.4), (t1, w1, w1)]
        hp.poly(HAIR, prof(hb_, st, t0, t1), outline=True)
        band(hp, HAIR_D, hb_, st, t0, t1, 0.0, 0.26)
        band(hp, HAIR_L, hb_, st, t0, t1, 0.62, 0.74); keep(hp)                           # sheen running down it, strand by strand
        band(hp, HAIR_L, hb_, st, t0 + 0.1, t1, 0.36, 0.44); keep(hp)
        band(hp, HAIR_D, hb_, st, t0 + 0.2, t1, 0.50, 0.54); keep(hp)
        if nm == "hair1":                                                                  # the ends, cut straight and fine
            hp.poly(HAIR, [hb_.along(0.96, -w1), hb_.along(1.16, -w1 * 0.6), hb_.along(1.08, 0.2), hb_.along(1.22, w1 * 0.6), hb_.along(0.96, w1)], outline=True)   # the ends, in fine points
        parts.append(hp)

    # ================= torso: the white chest shell, the exposed mechanical waist, the hip plates
    tb = Bone(sv(0), sv(1)); L = tb.L
    tor = new_part("torso", 0, 1, tb, depth=0)
    T = lambda u, v: tb.along(v / L, u)
    waist = [T(-4.6, 12.0), T(-4.0, 7.0), T(-5.4, 2.6), T(5.0, 2.6), T(4.0, 7.0), T(4.6, 12.0)]
    tor.poly(MK, waist, outline=True)                                                     # the black mechanical waist
    for v0 in (4.2, 6.8, 9.4):                                                             # its segments, like ribs
        tor.poly(MK_L, [T(-3.0, v0), T(3.6, v0), T(3.4, v0 + 0.8), T(-2.8, v0 + 0.8)]); keep(tor)
    tor.poly(RD, [T(1.0, 3.6), T(1.8, 3.6), T(1.8, 11.2), T(1.0, 11.2)]); keep(tor)       # an energy channel up the front
    chest = [T(-8.0, 22.4), T(-8.6, 18.6), T(-6.8, 13.6), T(-4.8, 11.0), T(5.2, 11.0), T(9.2, 12.0), T(12.0, 13.8),
             T(12.8, 16.2), T(11.8, 19.0), T(7.8, 21.6), T(3.2, 23.6), T(-2.8, 24.2), T(-7.0, 23.4)]
    tor.poly(SH, chest, outline=True)
    tor.poly(SH_D, [T(-8.0, 22.4), T(-8.6, 18.6), T(-6.8, 13.6), T(-4.8, 11.0), T(-3.0, 11.0), T(-4.4, 15.4), T(-5.6, 22.0)])
    tor.poly(SH_L, [T(2.8, 17.0), T(7.2, 19.2), T(11.6, 18.6), T(12.4, 16.4), T(8.2, 15.6)]); keep(tor)          # the bust's curve lit
    tor.poly(SH_D, [T(4.0, 11.6), T(10.0, 12.6), T(11.6, 14.0), T(4.8, 13.2)]); keep(tor)
    tor.poly(MK, [T(-2.4, 23.6), T(3.6, 23.0), T(3.2, 20.4), T(0.4, 19.4), T(-1.6, 20.8)]); keep(tor)            # the black collar
    tor.poly(MK_D, [T(-7.6, 17.4), T(-1.2, 16.0), T(-1.0, 15.4), T(-7.4, 16.8)]); keep(tor)                      # plate seams
    tor.poly(MK_D, [T(0.4, 19.2), T(1.0, 12.0), T(0.4, 12.0), T(-0.2, 19.0)]); keep(tor)
    tor.poly(RD, [T(4.6, 19.0), T(6.4, 20.2), T(7.6, 18.8), T(5.8, 17.6)]); keep(tor)                            # the core
    tor.poly(RD_L, [T(5.4, 19.0), T(6.4, 19.6), T(6.8, 18.8), T(5.8, 18.4)]); keep(tor)
    tor.poly(RD, [T(-7.4, 21.0), T(-6.4, 21.0), T(-5.8, 13.4), T(-6.8, 13.4)]); keep(tor)                        # a channel down the spine
    hips = [T(-7.6, 3.0), T(-8.8, -0.8), T(-8.4, -4.4), T(-6.8, -6.8), T(-3.0, -7.4), T(3.2, -6.6), T(6.6, -4.4), T(7.8, -1.0), T(7.0, 3.0)]
    tor.poly(SH, hips, outline=True)                                                      # the hip shell
    tor.poly(SH_D, [T(-7.6, 3.0), T(-8.8, -0.8), T(-8.4, -4.4), T(-6.8, -6.8), T(-4.6, -7.2), T(-5.2, -1.0), T(-5.0, 3.0)])
    tor.poly(SH_L, [T(3.6, 1.6), T(6.8, 1.0), T(6.6, -2.4), T(4.0, -1.8)]); keep(tor)
    tor.poly(MK_D, [T(-1.0, 3.0), T(3.8, -5.6), T(3.0, -6.0), T(-1.8, 2.6)]); keep(tor)                           # a seam across it
    parts.append(tor)

    # ================= head: a calm, almost human face in white synthetic skin; red optics; the cranial unit
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    H = lambda x, y: hb.along(1.0 + y / HL_, x)
    hd.poly(MK, [H(-4.2, -5.0), H(1.6, -6.6), H(3.0, -8.0), H(3.2, -12.4), H(-4.6, -12.4), H(-5.2, -8.0)], outline=True)   # the black mechanical neck
    for y0 in (-11.0, -9.0, -7.0):
        hd.poly(MK_L, [H(-3.6, y0), H(2.4, y0), H(2.4, y0 + 0.6), H(-3.6, y0 + 0.6)]); keep(hd)                   # cables
    face = [H(-5.4, 0.6), H(-4.6, 5.4), H(-0.6, 7.6), H(4.0, 6.6), H(6.0, 3.2), H(6.8, 0.0), H(6.4, -2.6),
            H(5.4, -4.8), H(3.2, -6.8), H(0.4, -6.6), H(-2.6, -4.2), H(-5.0, -2.2)]
    hd.poly(SH, face, outline=True)
    hd.poly(SH_D, [H(-5.0, -2.2), H(-2.6, -4.2), H(0.4, -6.6), H(1.2, -5.4), H(-1.2, -2.2), H(-3.4, 0.2)])
    hd.poly(SH_L, [H(3.0, 2.2), H(5.6, 1.6), H(6.2, -0.6), H(4.0, -0.4)]); keep(hd)                           # cheekbone
    hd.poly(MK_D, [H(3.0, -1.8), H(5.8, -1.8), H(5.8, -2.2), H(3.0, -2.2)]); keep(hd)                          # a seam along the jaw
    hair = [H(-6.6, 0.4), H(-5.8, 6.0), H(-1.4, 8.6), H(3.6, 8.0), H(6.4, 5.0), H(6.0, 3.4), H(2.6, 5.0),
            H(-0.6, 4.8), H(-2.4, 1.0), H(-4.4, -4.0), H(-6.2, -2.4)]
    hd.poly(HAIR, hair, outline=True)
    hd.poly(HAIR_D, [H(-6.6, 0.4), H(-6.2, -2.4), H(-4.4, -4.0), H(-2.4, 1.0), H(-3.4, 2.4), H(-5.4, 4.0)])
    hd.poly(HAIR_L, [H(-2.2, 7.8), H(2.8, 7.6), H(5.2, 5.6), H(1.4, 6.0), H(-1.8, 6.4)]); keep(hd)
    hd.poly(HAIR, [H(4.0, 6.6), H(6.4, 5.0), H(7.0, 1.6), H(5.8, 3.4)], outline=True); keep(hd)              # a lock framing the face
    hd.poly(HAIR, [H(-4.8, 3.0), H(-2.6, 2.6), H(-2.0, -3.4), H(-3.0, -7.0), H(-5.0, -6.0), H(-5.8, -1.0)], outline=True); keep(hd)   # hair falling past the ear
    hd.poly(HAIR_D, [H(-5.8, -1.0), H(-5.0, -6.0), H(-4.2, -6.4), H(-4.6, -0.8)]); keep(hd)
    hd.poly(SH, [H(-3.6, 3.4), H(-0.6, 3.6), H(0.0, -0.4), H(-3.4, -0.8), H(-4.4, 1.4)], outline=True); keep(hd)   # the cranial unit over the ear
    hd.poly(MK, [H(-2.8, 2.6), H(-0.8, 2.6), H(-0.6, 0.2), H(-2.8, 0.0)]); keep(hd)
    hd.poly(RD, [H(-2.2, 1.8), H(-1.2, 1.8), H(-1.2, 0.8), H(-2.2, 0.8)]); keep(hd)
    hd.poly(INK, [H(3.8, 1.8), H(6.0, 1.4), H(6.0, 0.2), H(3.8, 0.4)]); keep(hd)                              # the eye socket
    hd.poly(RD_L, [H(4.4, 1.4), H(5.8, 1.1), H(5.8, 0.6), H(4.4, 0.8)]); keep(hd)                             # the red optic
    hd.poly(RD, [H(3.6, -0.6), H(4.0, -0.6), H(3.4, -3.6), H(3.0, -3.6)]); keep(hd)                           # a circuit line down the cheek
    hd.poly(SH_D, [H(5.0, -3.4), H(6.4, -3.0), H(6.2, -3.8), H(5.0, -4.0)]); keep(hd)                          # lips
    parts.append(hd)

    # ================= arms: white shells over black joints, a hydraulic piston behind each elbow,
    # the heavy blade housings with the red emitter strip, black articulated hands
    for sh_j, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        ub = Bone(sv(sh_j), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh_j, el, ub, side=side)
        st = D["uarm"]
        ua.poly(MK, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(MK, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)
        ua.poly(SH, dome(ub, 0.0, 3.8, 4.0, n=5) + [ub.along(0.28, 3.2), ub.along(0.28, -3.2)], outline=True, near_only=True)   # the shoulder shell
        ua.poly(SH_L, [ub.along(-0.12, 3.2), ub.along(0.02, 4.4), ub.along(0.20, 3.6), ub.along(0.06, 2.6)], near_only=True); keep(ua)
        band(ua, SH, ub, st, 0.40, 0.84, 0.50, 1.0, outline=True)                        # the upper-arm plate
        band(ua, SH_D, ub, st, 0.40, 0.84, 0.50, 0.62, near_only=True)
        band(ua, MK_L, ub, st, 0.40, 1.04, 0.04, 0.18, near_only=True); keep(ua)        # the piston rod behind the arm
        band(ua, RD, ub, st, 0.20, 0.26, 0.40, 1.0, near_only=True); keep(ua)          # a channel round the shoulder
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        st = D["farm"]
        fa.poly(MK, prof(fb, st, 0.0, 0.88), outline=True)
        cap(fa, MK, fb, 0.0, *D["elbow"], 0.16, *W(st, 0.16))
        band(fa, SH, fb, st, 0.14, 0.82, 0.0, 0.70, outline=True)                         # the white housing
        band(fa, SH_D, fb, st, 0.14, 0.82, 0.0, 0.24, near_only=True)
        band(fa, SH_L, fb, st, 0.20, 0.70, 0.52, 0.64); keep(fa)
        band(fa, MK_D, fb, st, 0.14, 0.82, 0.72, 1.0); keep(fa)                           # the emitter rail along the top
        band(fa, RD, fb, st, 0.22, 0.80, 0.82, 0.94); keep(fa)                            # ... its red strip
        band(fa, MK_L, fb, st, 0.02, 0.12, 0.10, 0.90); keep(fa)                          # the elbow piston's end
        k = 1.0 / fb.L; g0 = 0.86
        G = lambda d, a: fb.along(g0 + d * k, a)
        hand = [G(0.0, 2.8), G(1.6, 3.2), G(4.8, 3.0), G(6.2, 1.4), G(6.2, -1.6), G(4.8, -2.8), G(1.6, -3.0), G(0.0, -2.8)]
        fa.poly(MK, hand, outline=True)                                                   # the black mechanical hand
        fa.poly(SH, [G(1.2, 3.0), G(4.6, 2.8), G(4.6, 1.6), G(1.2, 1.8)]); keep(fa)       # knuckle plate
        fa.poly(MK_L, [G(4.8, 1.2), G(6.0, 1.0), G(6.0, 0.4), G(4.8, 0.6)]); keep(fa)    # finger joints
        fa.poly(MK_L, [G(4.8, -0.8), G(6.0, -1.0), G(6.0, -1.6), G(4.8, -1.4)]); keep(fa)
        parts.append(fa)

    # ================= legs: long, white-shelled, black knees with pistons, pointed armoured feet
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = D["thigh"]
        th.poly(MK, prof(tbn, st, 0.06), outline=True)
        cap(th, SH, tbn, 0.0, *D["hip"], 0.14, *W(st, 0.14)); th.nearonly.add(len(th.polys) - 1)
        band(th, SH, tbn, st, 0.06, 0.82, 0.42, 1.0, outline=True)                       # the thigh shell, the black frame behind it
        band(th, SH_D, tbn, st, 0.06, 0.82, 0.42, 0.56, near_only=True)
        band(th, SH_L, tbn, st, 0.14, 0.60, 0.76, 0.88, near_only=True); keep(th)
        band(th, RD, tbn, st, 0.50, 0.80, 0.08, 0.14, near_only=True); keep(th)        # a channel down the back of the thigh
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = D["calf"]
        sh_.poly(MK, prof(sb, st, 0.02, 0.96), outline=True)
        cap(sh_, MK, sb, 0.0, *D["knee"], 0.16, *W(st, 0.16))
        band(sh_, SH, sb, st, 0.14, 0.96, 0.46, 1.0, outline=True)                        # the shin shell, into the boot
        band(sh_, SH_D, sb, st, 0.14, 0.96, 0.46, 0.60, near_only=True)
        band(sh_, SH_L, sb, st, 0.14, 0.60, 0.80, 0.92); keep(sh_)
        band(sh_, MK_L, sb, st, 0.04, 0.60, 0.04, 0.16, near_only=True); keep(sh_)     # the calf piston
        sh_.poly(SH, [sb.along(-0.14, 1.6), sb.along(-0.16, 4.6), sb.along(-0.02, 5.2), sb.along(0.14, 4.4), sb.along(0.18, 1.8)], outline=True); keep(sh_)   # the knee cap
        sh_.poly(RD, [sb.along(-0.04, 3.4), sb.along(0.02, 3.8), sb.along(0.06, 3.4), sb.along(0.0, 3.0)], near_only=True); keep(sh_)
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        foot = [Fp(-2.6, 0.0), Fp(8.4, 0.0), Fp(8.8, 0.8), Fp(6.0, 2.4), Fp(2.6, 4.4), Fp(0.0, 6.0), Fp(-2.8, 5.6), Fp(-3.2, 2.0)]
        fo.poly(SH, foot, outline=True)                                                  # the armoured foot, a long pointed toe
        fo.poly(SH_D, [Fp(-2.6, 0.0), Fp(8.4, 0.0), Fp(8.6, 0.8), Fp(-3.0, 1.0)])
        fo.poly(MK, [Fp(-2.6, 0.0), Fp(-0.6, 0.0), Fp(-0.8, -0.0), Fp(-1.6, 2.0), Fp(-2.8, 2.0)], outline=True); keep(fo)   # the heel spur
        fo.poly(RD, [Fp(1.6, 3.4), Fp(5.2, 1.8), Fp(5.0, 1.4), Fp(1.4, 2.8)], near_only=True); keep(fo)
        parts.append(fo)

    # ================= the plasma blades (gun_joints "blades": zero length when retracted, not drawn)
    bL = ch["gun"]["barrel"]
    parts.append(plasma_blade("bladen", 6, 18, J, bL, depth=3))
    parts.append(plasma_blade("bladef", 9, 19, J, bL, depth=0))
    return parts

# ------------------------------------------------------------------ MALACHI
# MALACHI, THE HOLLOW - an ancient undead executioner.  The biggest frame in the game, hunched:
# a ragged black executioner's hood over a skull of dried grey flesh, green grave-light in the
# sockets, the jaw hanging slack over bare teeth.
# Rusted iron: spiked pauldrons, a breastplate over the chest, vambraces, knee cops, greaves,
# sabatons.  Ash-grey dead flesh on the upper arms, cracked through with green light; the belly
# rotted open to the ribs.  Black leather straps, chains bound across the chest, a skirt of
# leather straps.  The executioner's flail in the lead (far) fist (gun_joints "flail").
# Ramps: SKIN dead flesh (its light shade the bone), HAIR rusted iron, A black (hood, leather,
# chain, the flail's iron), B the grave-light.
MALACHI = dict(
    uarm=[(0.00, 7.0, 7.4), (0.18, 7.6, 7.0), (0.40, 6.4, 6.2), (0.60, 6.6, 5.8), (0.82, 5.4, 5.0), (1.00, 4.8, 4.6), (1.08, 4.6, 4.4)],
    delt=(8.0, 8.4),
    farm=[(-0.04, 5.2, 5.4), (0.14, 6.6, 6.0), (0.40, 6.2, 5.6), (0.70, 5.4, 4.8), (0.86, 4.8, 4.4)],
    elbow=(5.0, 5.2),
    thigh=[(0.00, 8.8, 9.4), (0.16, 9.4, 9.0), (0.36, 8.8, 8.2), (0.60, 7.6, 7.0), (0.82, 6.4, 5.8), (0.94, 5.8, 5.4), (1.04, 5.4, 5.2)],
    hip=(8.0, 8.6),
    calf=[(0.00, 5.4, 5.2), (0.12, 5.8, 6.4), (0.30, 5.6, 7.0), (0.50, 5.0, 6.2), (0.70, 4.6, 5.0), (0.88, 4.6, 4.6), (1.02, 4.8, 4.8)],
    knee=(5.8, 5.6),
)

def flail_parts(J, G, depth):
    """the executioner's flail: the haft out of the lead fist and the heavy chain (bone 9 -> 18),
    the iron head (18 -> 19, G["head"] long): an irregular, studded lump with spikes"""
    sv = lambda j: (J[j][0], J[j][1])
    out = []
    cb = Bone(sv(9), sv(18)); Lc = max(cb.L, 1.0)
    cp = new_part("flail", 9, 18, cb, depth=depth)
    hl = min(7.0, Lc * 0.5) / Lc                                           # the haft: 7 units of iron-bound wood
    cp.poly(A_M, [cb.along(-0.16, 2.3), cb.along(hl, 2.1), cb.along(hl, -2.1), cb.along(-0.16, -2.3)], outline=True); keep(cp)
    cp.poly(A_L, [cb.along(-0.10, 1.4), cb.along(hl, 1.2), cb.along(hl, 0.6), cb.along(-0.10, 0.6)]); keep(cp)
    cp.poly(HAIR_D, [cb.along(hl - 0.04, 2.2), cb.along(hl + 0.03, 2.2), cb.along(hl + 0.03, -2.2), cb.along(hl - 0.04, -2.2)], outline=True); keep(cp)   # the iron cap, the ring
    cp.poly(A_D, [cb.along(hl, 1.0), cb.along(1.0, 1.0), cb.along(1.0, -1.0), cb.along(hl, -1.0)]); keep(cp)   # the chain: heavy links
    n = 5
    for i in range(n):
        s0 = hl + (1.0 - hl) * (i + 0.1) / n; s1 = hl + (1.0 - hl) * (i + 0.7) / n
        cp.poly(A_L, [cb.along(s0, 2.0), cb.along(s1, 2.0), cb.along(s1, -2.0), cb.along(s0, -2.0)], outline=True); keep(cp)
    out.append(cp)
    hb = Bone(sv(18), sv(19)); Lh = G["head"]
    g0 = sv(18); dx, dy = hb.B[0] - g0[0], hb.B[1] - g0[1]; dl = math.hypot(dx, dy)
    if dl < 1e-3: dx, dy, dl = 0.0, -1.0, 1.0
    Lb = Lh * 1.3                                                          # (the bone runs past the tip: fighters.gun_joints)
    hb = Bone(g0, (g0[0] + dx / dl * Lb, g0[1] + dy / dl * Lb))
    kk = Lh / 9.0
    Hh = lambda d, w: hb.along(d * kk / Lb, w * kk)
    hp = new_part("fhead", 18, 19, hb, depth=depth)
    lump = [Hh(-0.4, 1.6), Hh(1.2, 3.6), Hh(3.2, 4.4), Hh(6.4, 4.0), Hh(8.6, 2.4), Hh(9.2, -0.4), Hh(8.0, -3.4),
            Hh(5.4, -4.6), Hh(2.4, -4.0), Hh(0.6, -2.6), Hh(-0.4, -1.6)]
    hp.poly(A_L, lump, outline=True)                                       # the irregular iron head
    hp.poly(A_M, [Hh(-0.4, -1.6), Hh(0.6, -2.6), Hh(2.4, -4.0), Hh(5.4, -4.6), Hh(8.0, -3.4), Hh(6.4, -2.0), Hh(2.4, -1.6)])
    hp.poly(WHITE, [Hh(2.4, 3.2), Hh(5.6, 3.4), Hh(7.2, 2.2), Hh(4.6, 2.4)]); keep(hp)
    hp.poly(HAIR, [Hh(3.4, 4.2), Hh(4.6, 4.3), Hh(4.6, -4.3), Hh(3.4, -4.1)], outline=True); keep(hp)   # a rusted band round it
    for d, w, ex in ((2.4, 3.8, (0.0, 4.4)), (6.2, 3.9, (0.6, 4.0)), (9.0, 0.6, (3.6, 0.0)), (6.6, -3.8, (0.6, -4.2)), (2.2, -3.8, (-0.4, -4.0))):
        hp.poly(A_M, [Hh(d - 1.0, w * 0.9), Hh(d + ex[0], w + ex[1]), Hh(d + 1.0, w * 0.9)], outline=True); keep(hp)   # the spikes
    hp.poly(B_D, [Hh(5.0, 0.8), Hh(6.4, 0.4), Hh(6.0, -1.2), Hh(4.6, -0.8)]); keep(hp)             # a stain of old blood / grave-light in the pits
    out.append(hp)
    return out

def build_malachi(ch, J, style):
    B = ch["body"]
    D = MALACHI
    sv = lambda j: (J[j][0], J[j][1])
    parts = []
    FL, FL_D, FL_L = SKIN, SKIN_D, SKIN_L          # dead flesh (the light shade: bone)
    IR, IR_D, IR_L = HAIR, HAIR_D, HAIR_L          # rusted iron
    BK, BK_D, BK_L = A_M, A_D, A_L                 # black: hood, leather, chain
    GL, GL_D, GL_L = B_M, B_D, B_L                 # grave-light

    # ================= torso: the rusted breastplate, the rotted belly open to the ribs, chains, straps
    tb = Bone(sv(0), sv(1)); L = tb.L
    T = lambda u, v: tb.along(v * 0.96 / L, u * 0.92)
    tor = new_part("torso", 0, 1, tb, depth=0)
    body = [T(-12.0, 6.0), T(-12.6, -2.0), T(-11.0, -8.0), T(10.0, -8.0), T(12.0, -1.0), T(12.6, 8.0), T(15.6, 16.0),
            T(17.0, 24.0), T(14.6, 31.0), T(6.0, 34.6), T(-6.0, 34.0), T(-13.6, 28.6), T(-14.4, 18.0)]
    tor.poly(FL, body, outline=True)                                                         # the dead flesh under it all
    tor.poly(FL_D, [T(-12.0, 6.0), T(-12.6, -2.0), T(-11.0, -8.0), T(-7.0, -8.0), T(-8.0, 6.0), T(-9.6, 18.0), T(-9.0, 30.0), T(-13.6, 28.6), T(-14.4, 18.0)])
    tor.poly(INK, [T(-1.0, 6.0), T(12.0, 6.6), T(14.6, 15.0), T(0.0, 15.6), T(-2.6, 10.0)]); keep(tor)   # the belly rotted open ...
    for v0 in (7.4, 10.0, 12.6):                                                             # ... to the ribs
        tor.poly(FL_L, [T(0.4, v0), T(12.6, v0 + 0.6), T(13.4, v0 + 1.8), T(0.6, v0 + 1.4)]); keep(tor)
    tor.poly(FL_L, [T(-0.8, 6.0), T(0.6, 6.0), T(1.0, 15.6), T(-0.4, 15.6)]); keep(tor)       # the spine showing through
    tor.poly(GL_D, [T(3.0, 9.0), T(6.0, 9.4), T(5.6, 11.6), T(3.2, 11.2)]); keep(tor)       # a cold light inside him
    plate = [T(-12.6, 30.0), T(-13.4, 20.0), T(-9.0, 15.0), T(14.8, 15.4), T(16.8, 22.0), T(15.6, 29.0), T(8.0, 33.6), T(-4.0, 34.2)]
    tor.poly(IR, plate, outline=True)                                                         # the rusted breastplate
    tor.poly(IR_D, [T(-12.6, 30.0), T(-13.4, 20.0), T(-9.0, 15.0), T(-6.0, 15.0), T(-8.6, 22.0), T(-8.0, 32.4), T(-4.0, 34.2)])
    tor.poly(IR_L, [T(6.0, 28.6), T(13.8, 26.6), T(15.4, 22.0), T(10.0, 23.6)]); keep(tor)
    tor.poly(IR_D, [T(2.0, 33.6), T(3.4, 33.4), T(3.0, 16.0), T(1.6, 16.0)]); keep(tor)     # its ridge
    for u0, v0 in ((-4.0, 18.0), (10.0, 18.4), (-4.4, 30.0)):                                # rivets / rust holes
        tor.poly(BK_D, [T(u0, v0), T(u0 + 1.4, v0), T(u0 + 1.4, v0 + 1.4), T(u0, v0 + 1.4)]); keep(tor)
    for v0 in (24.0,):                                                                         # chains bound across the chest
        for k in range(5):
            u = -10.0 + k * 5.2
            tor.poly(BK_L if k % 2 else BK_D, [T(u, v0 + k * 0.5), T(u + 5.0, v0 + k * 0.5 + 0.5), T(u + 5.0, v0 + k * 0.5 + 2.0), T(u, v0 + k * 0.5 + 1.5)], outline=(k % 2 == 1)); keep(tor)
    tor.poly(BK, [T(-12.0, 6.4), T(12.4, 6.4), T(12.6, 0.4), T(-12.4, 0.4)], outline=True); keep(tor)   # the heavy belt
    tor.poly(IR, [T(6.0, 7.0), T(11.6, 7.0), T(11.6, -0.2), T(6.0, -0.2)], outline=True); keep(tor)    # its iron buckle
    tor.poly(IR_L, [T(7.0, 5.6), T(10.6, 5.6), T(10.6, 4.6), T(7.0, 4.6)]); keep(tor)
    parts.append(tor)

    # the skirt of leather straps over the hips (in front of the thighs)
    sk = new_part("skirt", 0, 1, tb, depth=2)
    for u0, u1, lg in ((-11.0, -5.0, 15.0), (-5.0, 1.0, 17.0), (1.0, 7.0, 16.0), (7.0, 13.0, 14.0)):
        sk.poly(BK, [T(u0, 1.0), T(u1, 1.0), T(u1 + 0.6, -lg), T(u0 + 0.8, -lg + 1.0)], outline=True); keep(sk)
        sk.poly(BK_L, [T(u1 - 1.6, 0.0), T(u1 - 0.6, 0.0), T(u1 - 0.2, -lg + 1.0), T(u1 - 1.2, -lg + 1.0)]); keep(sk)
    parts.append(sk)

    # ================= head: the executioner's hood, a skull of dried flesh in its opening
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    H = lambda x, y: hb.along(1.0 + y / HL_, x)
    hood = [H(-8.6, -6.0), H(-10.0, 2.0), H(-8.0, 8.6), H(-2.4, 11.6), H(4.0, 11.0), H(8.4, 7.4), H(9.6, 2.0),
            H(9.4, -3.0), H(7.0, -8.0), H(0.0, -10.0), H(-7.0, -9.4)]
    hd.poly(BK, hood, outline=True)                                                          # the black hood, its cowl over the shoulders
    hd.poly(BK_D, [H(-8.6, -6.0), H(-10.0, 2.0), H(-8.0, 8.6), H(-4.4, 9.6), H(-5.4, 2.0), H(-4.0, -9.6), H(-7.0, -9.4)])
    hd.poly(BK_L, [H(-1.0, 10.8), H(4.0, 10.2), H(7.2, 7.4), H(3.6, 8.6), H(-1.0, 9.4)]); keep(hd)
    face = [H(1.0, 6.8), H(5.6, 7.0), H(8.6, 3.6), H(9.0, -0.6), H(8.0, -3.8), H(4.0, -4.4), H(1.2, -1.0), H(0.4, 3.4)]
    hd.poly(FL_L, face, outline=True)                                                        # the skull, bone under a skin of dried flesh
    hd.poly(FL, [H(1.2, -1.0), H(4.0, -4.4), H(5.6, -4.0), H(3.6, -0.4), H(2.4, 4.4), H(0.4, 3.4)])
    hd.poly(FL, [H(5.0, 0.0), H(7.6, -0.6), H(7.4, -2.4), H(5.2, -2.6)]); keep(hd)                                # the sunken cheek
    hd.poly(INK, [H(3.6, 4.4), H(8.2, 3.0), H(8.4, 0.4), H(5.0, 0.0), H(3.2, 2.0)]); keep(hd)                     # the deep socket
    hd.poly(GL, [H(5.0, 2.8), H(7.6, 2.0), H(7.4, 1.2), H(5.4, 1.4)]); keep(hd)                                  # the grave-light
    hd.poly(GL_L, [H(6.0, 2.4), H(7.2, 2.0), H(7.0, 1.6), H(6.0, 1.8)]); keep(hd)
    hd.poly(INK, [H(8.0, -0.4), H(9.2, -0.6), H(8.8, -1.8)]); keep(hd)                                            # the nose, rotted away
    jaw = [H(3.6, -3.6), H(8.4, -2.6), H(9.0, -5.0), H(8.6, -8.6), H(5.6, -9.6), H(3.0, -7.0)]
    hd.poly(FL_L, jaw, outline=True); keep(hd)                                                # the slack jaw
    hd.poly(FL, [H(3.0, -7.0), H(5.6, -9.6), H(8.6, -8.6), H(8.4, -7.6), H(5.4, -8.2), H(3.6, -6.0)]); keep(hd)
    hd.poly(INK, [H(5.0, -3.2), H(8.8, -2.6), H(8.8, -5.2), H(5.4, -5.4)]); keep(hd)                              # the gaping mouth
    hd.poly(FL_L, [H(5.4, -3.0), H(8.8, -2.6), H(8.7, -3.6), H(8.0, -3.2), H(7.4, -3.9), H(6.8, -3.3), H(6.2, -3.9), H(5.6, -3.4)]); keep(hd)   # bare teeth, top
    hd.poly(FL_L, [H(5.6, -5.2), H(8.6, -5.0), H(8.4, -4.2), H(7.8, -4.6), H(7.2, -4.0), H(6.6, -4.6), H(6.0, -4.0), H(5.6, -4.4)]); keep(hd)   # ... and bottom
    hd.poly(GL_D, [H(2.0, 2.0), H(2.6, 2.0), H(3.6, -2.6), H(3.0, -2.6)]); keep(hd)                               # a crack across the cheek, lit from within
    hd.poly(BK, [H(0.0, 7.6), H(6.6, 8.0), H(9.4, 4.2), H(8.4, 4.6), H(5.0, 6.6), H(1.0, 6.2)], outline=True); keep(hd)   # the hood's edge over the brow
    parts.append(hd)

    # ================= arms: spiked rusted pauldrons, ash-grey dead flesh cracked with light, iron vambraces
    for sh_j, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        ub = Bone(sv(sh_j), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh_j, el, ub, side=side)
        st = D["uarm"]
        ua.poly(FL, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(FL, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)
        band(ua, FL_D, ub, st, 0.0, 1.05, 0.0, 0.34, near_only=True)
        band(ua, FL_L, ub, st, 0.36, 0.62, 0.74, 0.86, near_only=True)
        band(ua, GL_D, ub, st, 0.50, 0.78, 0.44, 0.50, near_only=True); keep(ua)             # a crack of grave-light
        band(ua, BK, ub, st, 0.62, 0.70, 0.0, 1.0, outline=True); keep(ua)                   # a leather strap round the arm
        pa = dome(ub, -0.04, 9.6, 10.0, n=6) + [ub.along(0.34, 8.4), ub.along(0.40, 0.0), ub.along(0.34, -8.6)]
        ua.poly(IR, pa, outline=True)                                                         # the rusted pauldron
        ua.poly(IR_D, [ub.along(0.34, -8.6), ub.along(0.40, 0.0), ub.along(0.30, 0.0), ub.along(0.20, -9.4)], near_only=True)
        ua.poly(IR_L, [ub.along(-0.20, 5.0), ub.along(-0.04, 8.6), ub.along(0.14, 7.0), ub.along(0.0, 3.6)], near_only=True); keep(ua)
        ua.poly(IR_D, [ub.along(0.20, 9.0), ub.along(0.26, 9.0), ub.along(0.32, -9.0), ub.along(0.26, -9.0)], near_only=True); keep(ua)   # its lames
        for t0, a0, tip in ((-0.28, 4.0, (-0.66, 7.6)), (-0.12, 8.6, (-0.30, 15.0))):
            ua.poly(IR_L, [ub.along(t0, a0 - 2.4), ub.along(*tip), ub.along(t0 + 0.14, a0)], outline=True); keep(ua)   # its spikes
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        st = D["farm"]
        fa.poly(FL, prof(fb, st, 0.0, 0.90), outline=True)
        cap(fa, FL, fb, 0.0, *D["elbow"], 0.16, *W(st, 0.16))
        band(fa, FL_D, fb, st, 0.0, 0.90, 0.0, 0.32, near_only=True)
        band(fa, IR, fb, st, 0.20, 0.84, 0.0, 1.0, outline=True)                             # the iron vambrace
        band(fa, IR_D, fb, st, 0.20, 0.84, 0.0, 0.30, near_only=True)
        band(fa, IR_L, fb, st, 0.26, 0.74, 0.74, 0.88); keep(fa)
        band(fa, BK, fb, st, 0.44, 0.50, 0.0, 1.0); keep(fa)                                   # its strap
        fa.poly(IR_L, [fb.along(0.30, W(st, 0.30)[0]), fb.along(0.40, W(st, 0.40)[0] + 4.0), fb.along(0.46, W(st, 0.46)[0])], outline=True, near_only=True); keep(fa)   # a spike off it
        k = 1.0 / fb.L; g0 = 0.86
        G = lambda d, a: fb.along(g0 + d * k, a)
        fist = [G(-0.4, 4.8), G(2.4, 5.6), G(6.4, 5.4), G(8.4, 3.0), G(8.6, -1.4), G(7.0, -4.4), G(3.0, -5.0), G(-0.4, -4.4)]
        fa.poly(FL, fist, outline=True)                                                       # the great grey fist
        fa.poly(FL_D, [G(0.0, -4.0), G(5.4, -4.4), G(7.4, -2.6), G(7.0, -1.2), G(0.4, -1.4)], near_only=True)
        fa.poly(FL_L, [G(6.0, 5.0), G(8.0, 2.8), G(7.2, 2.2), G(5.4, 4.2)]); keep(fa)        # bone at the knuckles
        fa.poly(FL_D, [G(5.6, 1.0), G(8.4, 0.6), G(8.4, -0.2), G(5.6, 0.2)], near_only=True); keep(fa)   # the fingers' crease
        fa.poly(BK, [G(1.0, 4.8), G(5.0, 4.8), G(5.0, 3.2), G(1.0, 3.2)]); keep(fa)          # a leather wrap
        parts.append(fa)

    # ================= legs: leather-wrapped thighs, iron knee cops with a spike, greaves, sabatons
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = D["thigh"]
        th.poly(BK, prof(tbn, st, 0.06), outline=True)
        cap(th, BK, tbn, 0.0, *D["hip"], 0.14, *W(st, 0.14)); th.nearonly.add(len(th.polys) - 1)
        band(th, BK_D, tbn, st, 0.0, 1.0, 0.0, 0.34, near_only=True)
        band(th, BK_L, tbn, st, 0.24, 0.54, 0.76, 0.84, near_only=True)
        for t0 in (0.40, 0.66):                                                                # wrappings
            band(th, BK_D, tbn, st, t0, t0 + 0.05, 0.0, 1.0); keep(th)
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = D["calf"]
        sh_.poly(BK, prof(sb, st, 0.04, 0.96), outline=True)
        cap(sh_, BK, sb, 0.0, *D["knee"], 0.16, *W(st, 0.16))
        band(sh_, IR, sb, st, 0.18, 0.96, 0.30, 1.0, outline=True)                            # the greave
        band(sh_, IR_D, sb, st, 0.18, 0.96, 0.30, 0.44, near_only=True)
        band(sh_, IR_L, sb, st, 0.22, 0.70, 0.82, 0.92); keep(sh_)
        sh_.poly(IR, [sb.along(-0.14, 2.0), sb.along(-0.16, 6.6), sb.along(0.0, 7.6), sb.along(0.18, 6.6), sb.along(0.22, 2.0)], outline=True); keep(sh_)   # the knee cop
        sh_.poly(IR_L, [sb.along(-0.10, 5.0), sb.along(-0.04, 6.8), sb.along(0.08, 6.2), sb.along(0.02, 4.8)], near_only=True); keep(sh_)
        sh_.poly(IR_L, [sb.along(-0.02, 6.6), sb.along(0.02, 11.4), sb.along(0.10, 6.8)], outline=True, near_only=True); keep(sh_)   # its spike
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        foot = [Fp(-3.6, 0.0), Fp(9.6, 0.0), Fp(10.4, 1.2), Fp(8.4, 3.0), Fp(3.4, 5.0), Fp(0.0, 6.6), Fp(-3.4, 6.2), Fp(-4.2, 2.4)]
        fo.poly(IR, foot, outline=True)                                                       # the iron sabaton
        fo.poly(IR_D, [Fp(-3.6, 0.0), Fp(9.6, 0.0), Fp(10.2, 1.0), Fp(-4.0, 1.4)])
        for x0 in (3.0, 5.8):                                                                  # its lames
            fo.poly(IR_D, [Fp(x0, 4.6 - x0 * 0.3), Fp(x0 + 0.8, 4.4 - x0 * 0.3), Fp(x0 + 0.8, 1.2), Fp(x0, 1.2)], near_only=True); keep(fo)
        parts.append(fo)

    # ================= the executioner's flail (gun_joints "flail"), in the lead fist
    parts += flail_parts(J, ch["gun"], depth=1)
    return parts

# ------------------------------------------------------------------ THE SOVEREIGN
# THE SOVEREIGN, EMPEROR BEYOND REALITY - the final boss.  Tall, upright, regal: ornate black
# armour (violet-tinted) edged and traced with aged gold in geometric lines; the near pauldron
# tall, tiered and spiked, the far one low and plain (asymmetric); a chest plate set with a
# magenta dimensional insignia; long armoured tassets to the knee; a crown-helm of black and
# gold spikes, a tall central spike, over an exposed pale face, severe, magenta eyes; the long
# imperial cape from his upper back (16 -> 17, behind everything); the gold scepter with its
# trident head in the rear fist (18 butt, 19 head).
# Ramps: SKIN the pale face, HAIR aged gold, A the black armour, B dimensional energy.
SOVEREIGN = dict(
    uarm=[(0.00, 5.6, 5.8), (0.20, 6.0, 5.6), (0.45, 5.2, 5.0), (0.70, 4.8, 4.6), (0.92, 4.4, 4.2), (1.06, 4.0, 3.8)],
    delt=(6.4, 6.8),
    farm=[(-0.04, 4.2, 4.4), (0.16, 5.0, 4.8), (0.50, 4.6, 4.2), (0.80, 4.2, 3.8), (0.88, 4.0, 3.6)],
    elbow=(4.2, 4.4),
    thigh=[(0.00, 7.4, 7.8), (0.18, 7.8, 7.4), (0.40, 7.0, 6.6), (0.64, 6.2, 5.6), (0.86, 5.2, 4.8), (1.04, 4.8, 4.6)],
    hip=(6.8, 7.2),
    calf=[(0.00, 4.8, 4.6), (0.14, 5.2, 5.6), (0.34, 5.2, 6.0), (0.56, 4.8, 5.2), (0.78, 4.2, 4.4), (1.02, 4.4, 4.4)],
    knee=(5.0, 4.8),
)

def build_sovereign(ch, J, style):
    B = ch["body"]
    D = SOVEREIGN
    sv = lambda j: (J[j][0], J[j][1])
    parts = []
    FC, FC_D, FC_L = SKIN, SKIN_D, SKIN_L          # the pale face
    GO, GO_D, GO_L = HAIR, HAIR_D, HAIR_L          # aged gold
    BK, BK_D, BK_L = A_M, A_D, A_L                 # black imperial armour
    EN, EN_D, EN_L = B_M, B_D, B_L                 # dimensional energy

    # ================= the imperial cape (16 -> 17), behind everything: black outside, the
    # violet-black lining showing at the edge, a gold hem
    cb = Bone(sv(16), sv(17)); Lc = cb.L
    cp = new_part("cape", 16, 17, cb, depth=-8)
    C = lambda t, a: cb.along(t, a)
    cape = [C(-0.04, 2.0), C(0.30, 3.6), C(0.70, 5.6), C(1.00, 7.4), C(1.02, -1.0), C(0.98, -10.6), C(0.70, -9.0),
            C(0.36, -6.6), C(0.0, -4.0)]
    cp.poly(BK, cape, outline=True)
    cp.poly(BK_D, [C(0.0, -4.0), C(0.36, -6.6), C(0.70, -9.0), C(0.98, -10.6), C(0.96, -6.0), C(0.66, -4.6), C(0.30, -3.0)])
    cp.poly(EN_D, [C(0.10, 2.6), C(0.40, 4.2), C(0.74, 6.0), C(0.96, 7.2), C(0.96, 5.6), C(0.72, 4.4), C(0.40, 2.8)]); keep(cp)   # the lining
    cp.poly(GO, [C(0.94, 7.4), C(1.02, 7.4), C(1.04, -10.8), C(0.96, -10.6)], outline=True); keep(cp)                        # the gold hem
    cp.poly(BK_L, [C(0.20, -1.0), C(0.86, -2.6), C(0.86, -3.6), C(0.24, -2.0)]); keep(cp)                                    # a fold
    parts.append(cp)

    # ================= torso: the black cuirass, gold-edged, geometric gold lines, the insignia
    tb = Bone(sv(0), sv(1)); L = tb.L
    T = lambda u, v: tb.along(v * 0.96 / L, u * 0.92)
    tor = new_part("torso", 0, 1, tb, depth=0)
    body = [T(-8.6, 4.0), T(-9.0, -4.0), T(-8.0, -7.6), T(8.0, -7.6), T(9.0, -2.0), T(8.8, 6.0), T(11.4, 14.0),
            T(12.6, 22.0), T(11.0, 28.0), T(5.0, 31.0), T(-5.0, 30.6), T(-10.6, 26.0), T(-10.6, 14.0)]
    tor.poly(BK, body, outline=True)
    tor.poly(BK_D, [T(-8.6, 4.0), T(-9.0, -4.0), T(-8.0, -7.6), T(-4.0, -7.6), T(-5.0, 4.0), T(-6.0, 16.0), T(-6.4, 28.0), T(-10.6, 26.0), T(-10.6, 14.0)])
    tor.poly(BK_L, [T(4.0, 26.0), T(10.0, 24.0), T(11.4, 18.0), T(7.0, 20.0)]); keep(tor)                                   # the cuirass's shine
    tor.poly(GO, [T(-2.0, 30.4), T(5.0, 30.8), T(11.0, 27.8), T(10.4, 26.4), T(5.0, 29.0), T(-2.0, 28.8)]); keep(tor)       # gold collar edge
    tor.poly(GO, [T(1.0, 26.0), T(2.4, 26.0), T(6.0, 8.0), T(4.6, 8.0)]); keep(tor)                                        # geometric gold lines
    tor.poly(GO_D, [T(6.0, 12.0), T(11.0, 14.0), T(11.2, 15.4), T(6.0, 13.6)]); keep(tor)
    ins = [T(8.0, 23.0), T(11.6, 19.0), T(8.0, 14.6), T(4.6, 19.0)]
    tor.poly(GO, [T(8.0, 24.6), T(13.0, 19.0), T(8.0, 13.0), T(3.2, 19.0)], outline=True); keep(tor)                        # the insignia: gold frame ...
    tor.poly(EN, ins); keep(tor)                                                                                            # ... the magenta gem
    tor.poly(EN_L, [T(8.0, 22.0), T(9.6, 20.0), T(8.0, 19.0), T(6.6, 20.0)]); keep(tor)
    tor.poly(GO, [T(-9.0, 4.4), T(9.0, 4.4), T(9.2, 0.6), T(-9.2, 0.6)], outline=True); keep(tor)                          # the gold girdle
    tor.poly(EN_D, [T(4.0, 4.0), T(7.0, 4.0), T(7.0, 1.0), T(4.0, 1.0)]); keep(tor)
    parts.append(tor)

    # the long armoured tassets, front and side, black with gold edges and a violet centre panel
    sk = new_part("tassets", 0, 1, tb, depth=2)
    sk.poly(BK, [T(-9.0, 1.0), T(10.0, 1.0), T(11.4, -20.0), T(4.0, -24.0), T(-2.0, -21.0), T(-9.6, -19.0)], outline=True); keep(sk)
    sk.poly(EN_D, [T(3.0, 0.0), T(8.0, 0.0), T(8.4, -19.0), T(5.0, -21.4), T(3.4, -19.0)]); keep(sk)                      # the violet panel
    sk.poly(GO, [T(8.4, 0.0), T(10.0, 0.0), T(11.4, -20.0), T(9.6, -20.6)]); keep(sk)                                     # gold edges
    sk.poly(GO, [T(-2.0, -19.6), T(4.0, -22.6), T(11.4, -19.4), T(11.4, -20.6), T(4.0, -24.0), T(-2.0, -21.0)]); keep(sk)
    sk.poly(BK_D, [T(-9.0, 0.0), T(-3.0, 0.0), T(-3.6, -20.6), T(-9.6, -19.0)]); keep(sk)
    parts.append(sk)

    # ================= head: the crown-helm over a pale, severe, exposed face
    hb = Bone(sv(2), sv(3)); HL_ = hb.L
    hd = new_part("head", 2, 3, hb, depth=2)
    H = lambda x, y: hb.along(1.0 + y / HL_, x)
    helm = [H(-6.8, -5.0), H(-7.6, 2.0), H(-6.0, 7.0), H(-1.0, 8.6), H(5.0, 7.6), H(7.2, 4.0), H(5.6, -1.0), H(-2.0, -8.0), H(-6.0, -8.0)]
    hd.poly(BK, helm, outline=True)                                                          # the black helm behind and over the head
    hd.poly(BK_D, [H(-6.8, -5.0), H(-7.6, 2.0), H(-6.0, 7.0), H(-4.0, 7.4), H(-4.6, -6.0), H(-6.0, -8.0)])
    face = [H(0.6, 4.4), H(5.6, 4.6), H(7.2, 2.0), H(7.6, -1.6), H(7.0, -3.4), H(5.8, -6.4), H(3.4, -7.4), H(1.0, -5.0), H(0.0, 0.0)]
    hd.poly(FC, face, outline=True)                                                          # the exposed face
    hd.poly(FC_D, [H(1.0, -5.0), H(3.4, -7.4), H(4.6, -7.2), H(2.6, -4.0), H(1.4, 1.0), H(0.0, 0.0)])
    hd.poly(FC_L, [H(5.2, 4.0), H(7.0, 1.8), H(7.0, 0.6), H(5.2, 2.4)]); keep(hd)                                          # the hard brow, the cheekbone
    hd.poly(FC_D, [H(3.4, 0.2), H(7.4, 0.4), H(7.0, -1.0), H(4.0, -1.0)]); keep(hd)                                         # the sunken cheek
    hd.poly(INK, [H(3.6, 2.6), H(7.0, 2.4), H(7.0, 1.4), H(4.0, 1.4)]); keep(hd)                                            # the deep-set eye ...
    hd.poly(EN_L, [H(4.6, 2.4), H(6.6, 2.2), H(6.4, 1.6), H(4.8, 1.6)]); keep(hd)                                           # ... glowing magenta
    hd.poly(FC_D, [H(5.0, -4.2), H(7.0, -4.0), H(6.8, -4.6), H(5.2, -4.8)]); keep(hd)                                       # the thin, hard mouth
    hd.poly(GO, [H(-7.0, 4.0), H(-1.0, 6.0), H(6.6, 5.0), H(7.4, 3.6), H(1.0, 4.4), H(-6.8, 2.4)], outline=True); keep(hd)   # the gold circlet
    for x0, h0, w0, col in ((-6.0, 9.0, 1.8, GO), (-2.4, 12.0, 1.8, GO), (1.4, 22.0, 2.2, BK), (4.6, 11.0, 1.6, GO), (6.6, 7.6, 1.4, GO)):
        hd.poly(col, [H(x0 - w0, 5.0), H(x0, 5.0 + h0), H(x0 + w0, 5.0)], outline=True); keep(hd)                        # the crown's spikes, the tall black one
    hd.poly(EN, [H(0.6, 6.6), H(1.4, 9.0), H(2.2, 6.6), H(1.4, 5.6)]); keep(hd)                                             # a gem at its base
    parts.append(hd)

    # ================= arms: the near pauldron tall, tiered, spiked; the far one low and plain
    for sh_j, el, hn, side in ((4, 5, 6, "n"), (7, 8, 9, "f")):
        ub = Bone(sv(sh_j), sv(el)); fb = Bone(sv(el), sv(hn))
        ua = new_part("uarm" + side, sh_j, el, ub, side=side)
        st = D["uarm"]
        ua.poly(BK, dome(ub, 0.0, *D["delt"], n=6) + prof(ub, st, 0.0), outline=True, near_only=True)
        ua.poly(BK, dome(ub, 0.0, *D["delt"], n=2) + prof(ub, st, 0.2), outline=True, far_only=True)
        band(ua, BK_D, ub, st, 0.0, 1.05, 0.0, 0.34, near_only=True)
        band(ua, GO, ub, st, 0.80, 0.88, 0.0, 1.0); keep(ua)                                  # a gold band above the elbow
        if side == "n":
            pa = dome(ub, -0.06, 9.6, 10.4, n=6) + [ub.along(0.34, 9.0), ub.along(0.42, 0.0), ub.along(0.34, -9.6)]
            ua.poly(BK, pa, outline=True)                                                     # the great pauldron, tiered
            ua.poly(GO, [ub.along(0.30, 9.4), ub.along(0.36, 9.4), ub.along(0.44, 0.0), ub.along(0.36, -9.8), ub.along(0.30, -9.8), ub.along(0.38, 0.0)], outline=True); keep(ua)
            ua.poly(BK_L, [ub.along(-0.24, 4.0), ub.along(-0.08, 8.6), ub.along(0.10, 7.4), ub.along(-0.04, 3.6)]); keep(ua)
            ua.poly(GO, [ub.along(0.08, 9.6), ub.along(0.14, 9.8), ub.along(0.0, -0.0), ub.along(-0.02, 0.0)]); keep(ua)   # a gold line across it
            for t0, a0, tip in ((-0.32, 2.0, (-0.80, 4.0)), (-0.22, 6.4, (-0.58, 12.6)), (-0.10, 9.4, (-0.26, 16.0))):
                ua.poly(GO, [ub.along(t0, a0 - 2.6), ub.along(*tip), ub.along(t0 + 0.14, a0)], outline=True); keep(ua)   # its gold spikes
        else:
            pa = dome(ub, -0.02, 7.4, 7.8, n=4) + [ub.along(0.26, 7.0), ub.along(0.30, -7.4)]
            ua.poly(BK, pa, outline=True); keep(ua)                                           # the low, plain far pauldron
            ua.poly(GO, [ub.along(0.22, 7.2), ub.along(0.28, 7.2), ub.along(0.30, -7.4), ub.along(0.24, -7.4)]); keep(ua)
        parts.append(ua)

        fa = new_part("farm" + side, el, hn, fb, side=side)
        st = D["farm"]
        fa.poly(BK, prof(fb, st, 0.0, 0.90), outline=True)
        cap(fa, BK, fb, 0.0, *D["elbow"], 0.16, *W(st, 0.16))
        band(fa, BK_D, fb, st, 0.0, 0.90, 0.0, 0.32, near_only=True)
        band(fa, GO, fb, st, 0.60, 0.90, 0.0, 1.0, outline=True)                             # the gold-cuffed gauntlet
        band(fa, GO_L, fb, st, 0.64, 0.86, 0.74, 0.90); keep(fa)
        band(fa, BK_L, fb, st, 0.20, 0.56, 0.76, 0.86, near_only=True); keep(fa)
        k = 1.0 / fb.L; g0 = 0.86
        G = lambda d, a: fb.along(g0 + d * k, a)
        if side == "f":                                                                       # the lead hand: open, long fingers spread
            hand = [G(0.0, 3.4), G(2.0, 4.2), G(6.0, 4.8), G(9.0, 3.6), G(8.6, 2.6), G(5.6, 2.6), G(9.4, 1.0), G(9.0, -0.4),
                    G(5.4, 0.0), G(8.4, -2.4), G(7.6, -3.2), G(3.6, -2.8), G(0.0, -3.0)]
            fa.poly(BK, hand, outline=True)
            fa.poly(BK_L, [G(2.0, 3.4), G(6.0, 4.0), G(8.4, 3.2), G(5.6, 3.0)]); keep(fa)
            fa.poly(EN_D, [G(1.0, 1.4), G(4.0, 1.4), G(4.0, -1.4), G(1.0, -1.4)]); keep(fa)                  # light in the palm
        else:                                                                                 # the rear hand: closed on the scepter
            fist = [G(-0.4, 3.6), G(2.4, 4.4), G(5.6, 4.0), G(6.8, 1.6), G(6.6, -2.4), G(4.6, -3.8), G(0.0, -3.6)]
            fa.poly(BK, fist, outline=True)
            fa.poly(BK_L, [G(4.6, 3.8), G(6.4, 1.8), G(5.8, 1.4), G(4.2, 3.2)]); keep(fa)
        parts.append(fa)

    # ================= legs: black greaves, gold-edged knee cops, pointed sabatons
    for hp, kn, ft, toe, side in ((10, 11, 12, 20, "n"), (13, 14, 15, 21, "f")):
        tbn = Bone(sv(hp), sv(kn)); sb = Bone(sv(kn), sv(ft)); fob = Bone(sv(ft), sv(toe))
        th = new_part("thigh" + side, hp, kn, tbn, side=side)
        st = D["thigh"]
        th.poly(BK, prof(tbn, st, 0.06), outline=True)
        cap(th, BK, tbn, 0.0, *D["hip"], 0.14, *W(st, 0.14)); th.nearonly.add(len(th.polys) - 1)
        band(th, BK_D, tbn, st, 0.0, 1.0, 0.0, 0.34, near_only=True)
        band(th, BK_L, tbn, st, 0.30, 0.66, 0.76, 0.84, near_only=True); keep(th)
        parts.append(th)

        sh_ = new_part("shin" + side, kn, ft, sb, side=side)
        st = D["calf"]
        sh_.poly(BK, prof(sb, st, 0.04, 0.96), outline=True)
        cap(sh_, BK, sb, 0.0, *D["knee"], 0.16, *W(st, 0.16))
        band(sh_, BK_D, sb, st, 0.04, 0.96, 0.0, 0.34, near_only=True)
        band(sh_, GO, sb, st, 0.20, 0.90, 0.86, 1.0); keep(sh_)                               # a gold line down the greave
        sh_.poly(BK, [sb.along(-0.12, 1.6), sb.along(-0.14, 6.0), sb.along(0.0, 7.0), sb.along(0.18, 6.0), sb.along(0.22, 1.6)], outline=True); keep(sh_)   # the knee cop
        sh_.poly(GO, [sb.along(-0.14, 5.6), sb.along(0.0, 7.0), sb.along(0.18, 5.8), sb.along(0.12, 5.0), sb.along(0.0, 6.0), sb.along(-0.08, 4.8)]); keep(sh_)
        parts.append(sh_)

        fo = new_part("foot" + side, ft, toe, fob, side=side)
        A = sv(ft); ah = B.get("ankle", 3.0)
        Fp = lambda x, y: (A[0] + x, A[1] - ah + y)
        foot = [Fp(-3.0, 0.0), Fp(10.4, 0.0), Fp(8.0, 2.4), Fp(3.0, 4.4), Fp(0.0, 5.6), Fp(-3.0, 5.0), Fp(-3.6, 2.0)]
        fo.poly(BK, foot, outline=True)                                                       # the pointed sabaton
        fo.poly(GO, [Fp(2.0, 3.6), Fp(8.4, 1.6), Fp(8.0, 2.4), Fp(3.0, 4.4)]); keep(fo)
        parts.append(fo)

    # ================= the scepter: a gold staff, a magenta gem in a trident head (19), a gold butt (18)
    sb_ = Bone(sv(18), sv(19)); Ls = max(sb_.L, 1.0)
    sp = new_part("scepter", 18, 19, sb_, depth=3)
    S_ = lambda d, a: sb_.along(d / Ls, a)
    sp.poly(GO, [S_(0.0, 1.2), S_(Ls - 10.0, 1.2), S_(Ls - 10.0, -1.2), S_(0.0, -1.2)], outline=True)                     # the shaft
    sp.poly(GO_D, [S_(0.0, -0.4), S_(Ls - 10.0, -0.4), S_(Ls - 10.0, -1.2), S_(0.0, -1.2)])
    sp.poly(GO, [S_(-1.6, 1.6), S_(1.6, 1.6), S_(1.6, -1.6), S_(-1.6, -1.6)], outline=True); keep(sp)                     # the butt cap
    for side_ in (1, -1):                                                                     # the trident's two side prongs ...
        sp.poly(GO, [S_(Ls - 9.0, 2.0 * side_), S_(Ls - 7.0, 6.6 * side_), S_(Ls + 4.0, 7.4 * side_), S_(Ls - 3.0, 4.0 * side_), S_(Ls - 5.0, 2.0 * side_)], outline=True); keep(sp)
    sp.poly(GO, [S_(Ls - 4.0, 1.6), S_(Ls + 10.0, 0.0), S_(Ls - 4.0, -1.6)], outline=True); keep(sp)                     # ... the long centre one
    sp.poly(GO, [S_(Ls - 11.0, 2.2), S_(Ls - 3.0, 2.6), S_(Ls - 3.0, -2.6), S_(Ls - 11.0, -2.2)], outline=True); keep(sp)  # its collar
    sp.poly(EN, [S_(Ls - 9.0, 0.0), S_(Ls - 5.4, 2.0), S_(Ls - 1.6, 0.0), S_(Ls - 5.4, -2.0)], outline=True); keep(sp)    # its magenta gem
    sp.poly(EN_L, [S_(Ls - 7.0, 0.4), S_(Ls - 5.4, 1.0), S_(Ls - 3.8, 0.4), S_(Ls - 5.4, -0.2)]); keep(sp)
    parts.append(sp)
    return parts

BUILDERS = {"JACK": build_jack, "VERA": build_vera, "LUNA": build_luna, "NALIN": build_nalin, "MIN-JAE": build_minjae, "DIEGO": build_diego, "BJORN": build_bjorn, "AKARI": build_akari, "KATO": build_kato, "VARK": build_vark, "AEGIS-09": build_aegis, "MALACHI": build_malachi, "SOVEREIGN": build_sovereign}

def build(ch, J, style):
    parts = BUILDERS[ch.get("model", ch["name"])](ch, J, style)
    return parts

#!/usr/bin/env python3
"""BJORN HALVORSEN's animation set: The Berserker, Viking brawling (sculpt.py standard).

Written like anim_diego.py: poses are changes from his stance, hands and feet placed by
target with arm(q, side, x, y) / leg(...), x forward from the pelvis, y up from the floor.
Stance: head (7, 84), chest (6, 71), pelvis (0, 43); lead fist (27, 70), rear fist (15, 64).
An opponent at the usual distance has the chin near (35, 70), ribs (35, 52), knees (34, 20).

THE AXE  His bearded axe hangs from the back of his belt (pose key "gun" 0) and comes to
    his rear (near) hand for the axe moves ("gun" 1: the draw is the blend between keys).
    In hand "gunrot" is the wrist: the haft's angle from the forearm in the side view (a
    fist round a haft: -90 square), so the axe turns with the arm (fighters.gun_joints).  Joint 18 is the haft's end (a hand's breadth
    under the fist), 19 the head.  Like Vera's pistol it is in most of his strings: the
    axe-handle jab, the chop, the low sweep, the axe flurry, Ragnarok, the axe drop, a
    grapple and his Fatality; it goes back on the belt before the stance.
WEIGHT  Heavy and deliberate, like Diego, but a brawler's: the elbow, the head and the
    shoulder are weapons, and the heavy blows carry armor (fighters MVF_ARMOR): they take
    a hit or two without stopping.  Under a third of his HP he rages (engine rageTab).
"""
import math, os, sys
AXEDBG = os.environ.get("AXEDBG")

def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "BJORN"][0]
    S = ch["stance"]
    J0 = F.fk(ch, S)

    def at(**kw):
        q = dict(S)
        for k, v in kw.items(): q[k] = S[k] + v
        for side, keys_, aj in (("n", ("nhp", "nkn", "nhr"), 12), ("f", ("fhp", "fkn", "fhr"), 15)):
            if not any(k in kw for k in keys_) and any(k in kw for k in ("py", "px", "pz", "spin")):
                q = F.solve_leg(ch, q, side, J0[aj])
        return q

    def arm(q, side, x, y, z=None, bend=None, elbow=None):
        return F.solve_arm(ch, q, side, (x, y) if z is None else (x, y, z), bend, elbow)

    def sarm(q, x, y, elbow, dz=-4.0):
        """the rear (axe) arm out to the side: the fist at (x, y) level in depth with the
        shoulder (+ dz), the elbow near `elbow`, so the forearm points where it should"""
        z = F.fk(ch, q)[4][2] + dz
        def err(qq):
            J = F.fk(ch, qq); h, e = J[6], J[5]
            return (h[0] - x) ** 2 + (h[1] - y) ** 2 + 0.3 * (h[2] - z) ** 2 + 0.5 * ((e[0] - elbow[0]) ** 2 + (e[1] - elbow[1]) ** 2)
        best = None
        for a in range(-80, 201, 12):                    # a coarse sweep first: the descent alone gets stuck
            for b in range(-40, 91, 13):
                for c in range(0, 156, 13):
                    qq = dict(q, nsh=a, nsr=b, nel=c); e = err(qq)
                    if best is None or e < best[0]: best = (e, qq)
        return F.solve_arm(ch, best[1], "n", (x, y, z), None, elbow)

    def reach(q, a, bent=0.96):
        """the rear (axe) arm all but straight out from the shoulder at `a` degrees from
        straight up (+ forward): where a chop lands, the arms extended down into it"""
        sh = F.fk(ch, q)[4]; r = math.radians(a); d = (math.sin(r), math.cos(r))
        L = (LU + LF) * bent
        return sarm(q, sh[0] + d[0] * L, sh[1] + d[1] * L, (sh[0] + d[0] * LU, sh[1] + d[1] * LU))

    def guard(q, side, x, y, bend=120):
        dx = q["px"] - S["px"]
        return F.solve_arm(ch, q, side, (x + dx, y + q["py"] - S["py"]), bend)

    def leg(q, side, x, y, z=None, bend=None):
        return F.solve_leg(ch, q, side, (x, y) if z is None else (x, y, z), bend)

    _J = F.fk(ch, S); LU, LF = math.dist(_J[4], _J[5]), math.dist(_J[5], _J[6])     # upper arm, forearm
    WR = (-150.0, -15.0)      # the wrist (fighters.gun_joints "wrist"): the haft's angle from the forearm

    def axe(q, ang):
        """the axe in his rear hand, its haft at about `ang` degrees from straight up (+ forward).
        A fist closes round a haft running across it, the head on the thumb side: -90 from
        the forearm is square, -150 cocked right back (over the shoulder), -15 bent through
        at the end of a chop.  That wrist angle is what the pose stores, so the axe turns with
        the forearm through every in-between frame; `ang` is where it should point, and the
        wrist gets as near as it can."""
        J = F.fk(ch, q); el, hn = J[5], J[6]
        fa = math.degrees(math.atan2(hn[0] - el[0], hn[1] - el[1]))
        w = max(WR[0], min(WR[1], (ang - fa + 540) % 360 - 180))
        if AXEDBG: print("axe want %4d  forearm %4d (2D %4.1f)  wrist %4d -> haft %4d  sh %s el %s hn %s" % (ang, fa, math.hypot(hn[0] - el[0], hn[1] - el[1]), w, fa + w, tuple(round(v) for v in J[4]), tuple(round(v) for v in el), tuple(round(v) for v in hn)), file=sys.stderr)
        return dict(q, gun=1.0, gunrot=w)

    def grip2(q, t=0.22):
        """the lead hand joins the rear one on the haft, t of the way up from its end"""
        J = F.fk(ch, q)
        a, b = J[18], J[19]
        p = tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
        return arm(q, "f", p[0], p[1], bend=60)

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]
    ST = at()

    # ================================================================ movement and reactions
    A = {}
    A["idle"] = keys((16, at(py=-1.8, lean=2.5, head=3, nsh=4, fsh=4, twist=2)), (16, at(py=0.4, lean=-0.5, head=-1)))
    # the stalk: heavy, rolling, the shoulders leading
    A["walkf"] = keys((6, at(px=3.2, py=-2.2, twist=8, lean=4, fhp=10, fkn=28, nhp=-22, nkn=20, nan=10)),
                      (6, at(px=0.6, py=0.6, twist=-6, fhp=0, fkn=38, nhp=-8, nkn=8)))
    A["walkb"] = keys((7, at(px=-3.0, py=-2.2, twist=-6, nhp=-26, nkn=16, fhp=16, fkn=32)),
                      (7, at(px=-0.5, py=0.6, twist=6, nhp=-10, nkn=8, fhp=28, fkn=30)))
    cr = at(py=-14, lean=16, head=-2, nhp=24, nkn=62, fhp=50, fkn=84, nan=0)
    cr = guard(guard(cr, "f", 26, 56), "n", 14, 52)
    A["crouch"] = keys((1, cr))
    g = at(lean=8, head=-8, twist=6, py=-2)
    g = arm(g, "f", 22, 76, bend=140); g = arm(g, "n", 16, 72, bend=145)
    A["guard"] = keys((1, g))
    cg = dict(cr, lean=S["lean"] + 18)
    cg = arm(cg, "f", 22, 58, bend=140); cg = arm(cg, "n", 16, 54, bend=145)
    A["cguard"] = keys((1, cg))
    # he barely rocks when hit: the head goes, the body stays
    A["hit"] = keys((3, at(lean=-10, head=-22, twist=-8, px=-1.5, fsh=-14)), (8, at(lean=-3, head=-6, px=-1)))
    A["hitlow"] = keys((3, at(py=-4, lean=18, head=8, px=-1.5, fsh=-14, nsh=-14, nkn=12)), (8, at(py=-2, lean=6)))
    A["fall"] = keys((6, at(py=-10, lean=-48, spin=20, head=-12, px=-6, nsh=80, nel=-30, fsh=60, fel=-30, nhp=46, fhp=30)),
                     (8, at(py=-35, lean=-92, spin=40, head=-4, px=-15, nsh=118, nel=-40, fsh=104, fel=-40, nhp=70, nkn=40, fhp=78, fkn=12)))
    down = at(py=-38, lean=-94, spin=40, head=6, px=-15, nsh=124, nel=-46, fsh=110, fel=-40, nhp=78, nkn=34, fhp=84, fkn=12, nan=-20, fan=-30)
    A["down"] = keys((1, down))
    A["ko"] = keys((1, dict(down, head=S["head"] + 14, nsh=S["nsh"] + 140, fsh=S["fsh"] + 118)))
    A["getup"] = keys((0, down), (8, at(py=-26, lean=-26, spin=20, px=-9, nsh=36, nel=-10, fsh=20, nhp=72, nkn=102, fhp=30, fkn=72)),
                      (8, at(py=-12, lean=30, px=-4, nhp=44, nkn=64, fhp=34, fkn=56, fsh=-30, nsh=-20)), (4, at(py=-2)))
    A["launched"] = keys((6, at(lean=-36, head=-22, spin=10, nsh=70, nel=-30, fsh=60, fel=-40, nhp=30, nkn=40, fhp=40, fkn=60)),
                         (10, at(lean=-72, head=-10, spin=30, nsh=100, nel=-40, fsh=90, fel=-40, nhp=50, nkn=30, fhp=60, fkn=50)))
    A["thrown"] = keys((8, at(py=10, lean=-60, spin=20, nsh=110, fsh=100, nhp=40, fhp=20, nkn=30, fkn=40)),
                       (8, at(py=0, lean=-92, spin=40, nsh=130, fsh=120, nhp=70, fhp=70, nkn=20, fkn=20)))
    # win: the axe up over his head, roaring; then he beats it against his chest
    w1 = axe(arm(arm(at(py=1, lean=-8, head=16, twist=12), "n", 4, 114, bend=20), "f", 26, 96, bend=60), -6)
    w2 = axe(arm(arm(at(py=-1, lean=6, head=4, twist=4), "n", 10, 74, bend=150), "f", 22, 76, bend=140), -40)
    A["win"] = keys((14, w1), (10, w1), (8, w2), (6, w1))
    A["jump"] = keys((2, at(py=-10, lean=14, nhp=30, nkn=50, fhp=50, fkn=70)),
                     (5, at(py=2, lean=6, nhp=46, nkn=90, fhp=60, fkn=100, nan=30, fan=30)))
    A["dashf"] = keys((3, at(py=-5, lean=24, px=5, fhp=30, fkn=30, nhp=-30, nkn=24, nan=20)), (5, at(py=-2, lean=8)))
    A["dashb"] = keys((3, at(py=1, lean=-4, px=-4, nhp=-26, nkn=12, fhp=12, fkn=26)), (5, at(py=-2, lean=2)))
    A["dizzy"] = keys((12, at(py=-6, lean=-6, head=22, twist=14, fsh=-50, fel=-20, nsh=-30, nel=-30, nkn=26, fkn=14, px=-2)),
                      (12, at(py=-3, lean=4, head=12, twist=-10, fsh=-56, fel=-14, nsh=-36, nel=-24, nkn=14, fkn=30, px=1)),
                      (10, at(py=-2, fsh=-40, nsh=-30)))
    A["sidestep"] = keys((5, at(py=-3, pz=6)), (5, at(py=-1)))

    KD = {}
    # ================================================================ brawling
    # HEAVY JAB: the lead fist, the shoulder behind it
    j0 = arm(at(twist=6, px=-1, py=-1, lean=14), "f", 22, 72, bend=110)
    j1 = arm(at(lean=22, twist=-10, px=3, py=-2, fhp=32, fkn=34), "f", 40, 72, z=0, bend=10)
    KD["jab"] = keys((3, j0), (3, j1), (7, ST))
    # AXE HANDLE: the axe comes off the belt reversed, the butt of the haft rams the face
    ah0 = axe(sarm(at(twist=-10, lean=10, py=-1), 6, 80, (2, 66)), -70)
    ah1 = axe(sarm(at(twist=14, lean=22, px=4, py=-3, nan=20), 30, 66, (22, 74)), -10)
    ah2 = axe(sarm(at(twist=10, lean=18, px=3, py=-2), 22, 64, (12, 66)), -10)
    KD["axehandle"] = keys((4, ah0), (3, ah1), (4, ah2), (8, ST))
    # AXE CHOP: wound back over the rear shoulder, then flat across at chest height; he
    # keeps turning after it bites
    ch0 = axe(sarm(at(twist=-34, spin=-8, lean=4, py=-3, px=-2, nhp=-20, nkn=22), -8, 88, (-12, 74)), -100)
    ch1 = axe(arm(at(twist=26, spin=8, lean=20, py=-5, px=6, nan=40, nhp=-10, nkn=18), "n", 24, 64, z=4, bend=20), 76)
    ch1 = guard(ch1, "f", 18, 62)
    ch2 = axe(arm(at(twist=44, spin=16, lean=24, py=-6, px=7, nan=40), "n", 20, 58, z=10, bend=40), 112)
    ch2 = guard(ch2, "f", 16, 60)
    KD["chop"] = keys((7, ch0), (4, ch1), (4, ch2), (12, ST))
    # LOW SWEEP: drops low and swings the axe along the floor at the ankles
    sw0 = axe(reach(at(py=-12, lean=24, twist=-26, nhp=20, nkn=50, fhp=44, fkn=74), 205, 0.85), 120)
    sw1 = axe(arm(at(py=-16, lean=34, twist=20, spin=8, px=5, nhp=24, nkn=58, fhp=52, fkn=86), "n", 22, 28, bend=20), 128)
    sw2 = axe(arm(at(py=-16, lean=34, twist=36, spin=14, px=6, nhp=24, nkn=58, fhp=52, fkn=86), "n", 18, 26, z=8, bend=30), 150)
    KD["sweep"] = keys((6, sw0), (4, sw1), (4, sw2), (12, ST))
    # RAGNAROK: both hands on the haft, the axe high over his head (he takes blows and keeps
    # coming), then the execution: straight down through whatever is in front of him
    rg0 = grip2(axe(arm(at(lean=-14, head=10, py=2, twist=-8, px=-2), "n", -2, 112, bend=30), -40))
    rg1 = grip2(axe(arm(at(lean=-18, head=12, py=3, twist=-8, px=-2), "n", -4, 116, bend=30), -60))
    rg2 = grip2(axe(reach(at(lean=36, head=-6, py=-12, px=8, nhp=-30, nkn=30, fhp=36, fkn=46, nan=30), 120), 95))
    rg3 = grip2(axe(reach(at(lean=42, head=-6, py=-14, px=8, nhp=-30, nkn=34, fhp=36, fkn=50, nan=30), 145), 120))
    KD["ragnarok"] = keys((8, rg0), (8, rg1), (4, rg2), (3, rg3), (6, rg3), (10, ST))
    # ELBOW SMASH: steps in and drives the rear elbow through the jaw
    e0 = at(twist=-24, lean=10, py=-2); e0 = dict(e0, nsh=70, nsr=60, nel=150)
    e1 = at(twist=30, spin=8, lean=22, px=6, py=-4, nan=30, nhp=-24, nkn=20); e1 = dict(e1, nsh=95, nsr=88, nel=150)
    e1 = guard(e1, "f", 20, 70)
    KD["elbow"] = keys((5, e0), (3, e1), (4, e1), (10, ST))
    # RISING ELBOW: under the chin, upward; launches
    u0 = at(py=-12, lean=26, twist=-14); u0 = dict(u0, fsh=30, fsr=40, fel=150)
    u1 = at(py=2, lean=-2, twist=20, px=6); u1 = dict(u1, fsh=150, fsr=40, fel=150)
    u1 = guard(u1, "n", 14, 64)
    KD["upelbow"] = keys((6, u0), (4, u1), (3, u1), (12, ST))
    # HEADBUTT: grabs the shoulders and drives his forehead through the face
    hb0 = arm(arm(at(lean=-6, head=-22, px=1), "f", 34, 66, bend=60), "n", 32, 62, bend=60)
    hb1 = arm(arm(at(lean=30, head=24, px=5, py=-4), "f", 34, 62, bend=70), "n", 32, 58, bend=70)
    KD["headbutt"] = keys((5, hb0), (3, hb1), (3, hb1), (10, ST))
    # VIKING BOOT: the lead foot flat into the gut, pushing them off
    b0 = guard(at(lean=-4, fhp=66, fkn=96, py=1, fan=-10), "f", 16, 72)
    b1 = guard(at(lean=-14, px=4, py=2, fhp=92, fkn=8, fan=-30), "f", 12, 72)
    KD["boot"] = keys((5, b0), (4, b1), (3, b1), (11, ST))
    # KNEE: grabs the neck and drives the rear knee up
    k0 = arm(arm(at(lean=8, px=2), "f", 36, 72, bend=40), "n", 32, 70, bend=40)
    k1 = arm(arm(at(lean=-6, px=6, py=2, nhp=104, nkn=118, nan=40, fkn=12), "f", 34, 66, bend=50), "n", 32, 64, bend=50)
    KD["knee"] = keys((4, k0), (3, k1), (10, ST))
    # STOMP: up high, down on the foot
    s0 = at(fhp=64, fkn=96, lean=-4, py=3, fan=-20)
    s1 = leg(at(lean=14, py=-5, px=4), "f", 32, 4, bend=30)
    KD["stomp"] = keys((6, s0), (3, s1), (12, ST))
    # SHOULDER CHARGE: drops the shoulder and runs straight through them
    c0 = guard(guard(at(py=-12, lean=34, twist=-8, nhp=-10, nkn=40, fhp=40, fkn=60), "f", 8, 56), "n", 4, 52)
    c1 = guard(guard(at(py=-10, lean=38, twist=-10, px=12, fhp=40, fkn=30, nhp=-40, nkn=20, nan=40), "f", 14, 56), "n", 8, 52)
    KD["charge"] = keys((6, c0), (5, c1), (4, c1), (12, ST))
    # ---- linkers
    # AXE FLURRY: three hacks, overhand, back-hand, overhand, the axe never stopping
    fz0 = axe(arm(at(twist=-16, lean=2, py=0), "n", 2, 96, bend=60), -30)
    fz1 = axe(reach(at(twist=16, lean=26, px=5, py=-5), 115), 90)
    fz2 = axe(reach(at(twist=-6, lean=12, px=3, py=-2), 20, 0.8), -60)
    fz3 = axe(arm(at(twist=-30, spin=-10, lean=18, px=6, py=-4), "n", 30, 66, z=-6, bend=20), 70)
    fz4 = axe(arm(at(twist=-20, lean=-6, py=1), "n", 0, 104, bend=50), -40)
    fz5 = axe(reach(at(twist=20, lean=32, px=7, py=-8, nhp=-20, nkn=30), 145), 120)
    KD["axeflurry"] = keys((4, fz0), (3, fz1), (3, fz2), (3, fz3), (4, fz4), (3, fz5), (12, ST))
    # ELBOW BARRAGE: the elbows, left, right, and one down on the collarbone
    eb0 = guard(dict(at(twist=-20, lean=10), nsh=70, nsr=60, nel=150), "f", 20, 72)
    eb1 = guard(dict(at(twist=26, lean=20, px=4, py=-3), nsh=95, nsr=88, nel=150), "f", 20, 70)
    eb2 = dict(at(twist=-26, lean=12, px=3), fsh=70, fsr=70, fel=150); eb2 = guard(eb2, "n", 14, 62)
    eb3 = dict(at(twist=-10, lean=22, px=5, py=-4), fsh=100, fsr=88, fel=150); eb3 = guard(eb3, "n", 14, 60)
    eb4 = dict(at(twist=10, lean=-6, py=2), nsh=150, nsr=60, nel=150)
    eb5 = dict(at(twist=14, lean=34, px=6, py=-8), nsh=110, nsr=60, nel=150)
    KD["elbows"] = keys((4, eb0), (3, eb1), (3, eb2), (3, eb3), (4, eb4), (3, eb5), (12, ST))
    # ---- air
    TUCK = dict(nhp=40, nkn=90, fhp=60, fkn=100, nan=30, fan=30)
    ad0 = grip2(axe(arm(at(lean=-10, **TUCK), "n", -2, 104, bend=40), -40))
    ad1 = grip2(axe(reach(at(lean=34, **TUCK), 130), 105))
    KD["axedrop"] = keys((3, ad0), (3, ad1), (10, at(**TUCK)))
    fk0 = at(lean=8, nhp=40, nkn=90, fhp=60, fkn=100)
    fk1 = at(lean=-8, nhp=100, nkn=100, fhp=10, fkn=60, nan=30)
    KD["flyknee"] = keys((3, fk0), (3, fk1), (10, at(**TUCK)))

    # ================================================================ grapples
    def rot(q, th):
        q = dict(q)
        q["lean"] = q.get("lean", 0) + th
        for k in ("nhp", "fhp", "nsh", "fsh"): q[k] = q.get(k, 0) - th
        return q
    VB = dict(lean=0, head=0, twist=0, spin=-4, px=0, py=0, pz=0, nsh=10, nsr=10, nel=30, fsh=-8, fsr=10, fel=30,
              nhp=0, nhr=0, nkn=12, fhp=4, fhr=0, fkn=14, nan=0, fan=0)
    def V(**kw):
        q = dict(VB); q.update(kw); return q
    HANDS = (6, 9)

    # ---- SHOULDER TOSS (L): hoists them up onto his shoulder and hurls them over it
    ts0 = arm(arm(at(lean=24, py=-4, px=3), "f", 34, 56, bend=60), "n", 32, 50, bend=60)
    ts1 = arm(arm(at(lean=40, py=-18, px=4, nhp=-14, nkn=46, fhp=40, fkn=70, head=-10), "f", 30, 50, bend=80), "n", 24, 40, bend=60)
    ts2 = arm(arm(at(lean=4, py=-2, px=1, twist=-10, head=-4), "f", 18, 86, bend=120), "n", 6, 80, bend=110)
    ts3 = arm(arm(at(lean=-24, py=0, px=-2, twist=-20, head=12), "f", 4, 100, bend=60), "n", -8, 98, bend=60)
    ts4 = arm(arm(at(lean=-6, py=-6, px=-4, twist=-10), "f", -6, 70, bend=60), "n", -10, 66, bend=60)
    KD["toss"] = keys((5, ts0), (6, ts1), (8, ts2), (6, ts3), (5, ts4), (14, ST))
    v_ts = [
        (V(lean=50, head=30, nsh=-20, fsh=-10, nkn=20, fkn=24), ("j", 0, HANDS, -6, 8)),
        (rot(V(head=10, nsh=30, nel=40, fsh=40, fel=40, nkn=20, fkn=30), 90), ("j", 0, (4,), 2, 8)),
        (rot(V(head=0, nsh=80, nel=30, fsh=100, fel=30, nkn=20, fkn=30), 170), ("j", 0, (4,), -6, 16)),
        (rot(V(head=-10, nsh=140, nel=30, fsh=150, fel=30, nkn=20, fkn=40), 266), ("floor", -72)),
        ("down", ("floor", -72)),
    ]
    # ---- HEADBUTTS (-> L): holds them by the shoulders and splits their face three times
    def hold(q):
        return arm(arm(q, "f", 30, 64, bend=70), "n", 28, 60, bend=70)
    hc0 = hold(at(lean=10, px=3))
    hcb = hold(at(lean=-8, head=-24, px=1, py=1))
    hch = hold(at(lean=28, head=26, px=4, py=-4))
    hc5 = arm(arm(at(lean=16, px=6, py=-2), "f", 40, 58, bend=20), "n", 36, 54, bend=20)
    KD["clinch"] = keys((5, hc0), (4, hcb), (3, hch), (4, hcb), (3, hch), (5, hcb), (3, hch), (5, hc5), (12, ST))
    VS = dict(nsh=20, nel=40, fsh=30, fel=40, nkn=16, fkn=20)
    v_hc = [
        (V(lean=4, head=6, **VS), ("j", 1, HANDS, 6, -4)),
        (V(lean=-14, head=-36, **VS), ("j", 1, HANDS, 6, -4)),
        (V(lean=4, head=8, **VS), ("j", 1, HANDS, 6, -4)),
        (V(lean=-16, head=-40, **VS), ("j", 1, HANDS, 6, -4)),
        (V(lean=4, head=10, nsh=30, nel=50, fsh=40, fel=50, nkn=24, fkn=28), ("j", 1, HANDS, 6, -4)),
        (V(lean=-20, head=-44, nsh=60, nel=30, fsh=70, fel=30, nkn=30, fkn=30), ("j", 1, HANDS, 6, -4)),
        (rot(V(head=-10, nsh=140, nel=30, fsh=150, fel=30, nkn=40, fkn=30, nhp=20), -94), ("floor", 44)),
        ("down", ("floor", 44)),
    ]
    # ---- AXE TRIP (<- L): hooks the back of the knee with the axe's beard, yanks the leg out
    # from under them, and stamps down on the chest
    at0 = axe(arm(at(lean=20, py=-8, px=4, twist=-10), "n", 30, 30, bend=40), 150)
    at1 = axe(arm(at(lean=0, py=-4, px=-4, twist=-24, nhp=-30, nkn=24), "n", 6, 40, bend=60), 110)
    at2 = axe(reach(leg(at(lean=10, py=-2, px=2), "f", 40, 26, bend=40), 155, 0.95), 115)
    at3 = axe(reach(leg(at(lean=16, py=-8, px=4), "f", 42, 6, bend=30), 160, 0.95), 120)
    KD["axetrip"] = keys((5, at0), (6, at1), (6, at2), (4, at3), (8, at3), (12, ST))
    v_at = [
        (V(lean=-24, head=-20, nsh=70, nel=40, fsh=80, fel=40, nhp=50, nkn=10, fkn=20), ("j", 11, (19,), 4, -2)),
        (rot(V(head=-20, nsh=150, nel=30, fsh=160, fel=30, nkn=10, fkn=40, nhp=20), -94), ("floor", 34)),
        (rot(V(head=10, nsh=130, nel=40, fsh=140, fel=50, nkn=40, fkn=60, nhp=40), -94), ("floor", 34)),
        ("down", ("floor", 34)),
        ("down", ("floor", 34)),
    ]
    # ---- BACKBREAKER (Down L): lifts them across his chest and drops onto one knee, their
    # spine across his thigh; rolls them off onto the floor
    bb0 = arm(arm(at(lean=24, py=-6, px=4), "f", 34, 56, bend=60), "n", 32, 46, bend=60)
    bb1 = arm(arm(at(lean=2, py=0, px=2, head=-6), "f", 20, 86, bend=120), "n", 14, 70, bend=110)
    bb2 = at(lean=10, py=-24, px=4, nhp=40, nkn=90, fhp=60, fkn=150, head=-14)
    bb2 = arm(arm(bb2, "f", 28, 46, bend=80), "n", 16, 50, bend=80)
    bb3 = arm(arm(dict(bb2, lean=S["lean"] + 16), "f", 32, 42, bend=60), "n", 20, 46, bend=60)
    bb4 = arm(arm(at(lean=30, py=-14, px=6, nhp=20, nkn=60, fhp=40, fkn=80), "f", 40, 30, bend=40), "n", 34, 30, bend=40)
    KD["backbreaker"] = keys((5, bb0), (8, bb1), (5, bb2), (8, bb3), (6, bb4), (12, ST))
    v_bb = [
        (rot(V(head=-10, nsh=90, nel=40, fsh=110, fel=40, nkn=30, fkn=40, nhp=20), -80), ("j", 0, HANDS, -2, -4)),
        (rot(V(head=-40, nsh=150, nel=20, fsh=160, fel=20, nkn=20, fkn=30, nhp=40, fhp=30, lean=-20), -70), ("j", 0, (11,), 4, 6)),
        (rot(V(head=-44, nsh=160, nel=20, fsh=170, fel=20, nkn=30, fkn=40, nhp=46, fhp=40, lean=-24), -70), ("j", 0, (11,), 4, 6)),
        (rot(V(head=-10, nsh=140, nel=30, fsh=150, fel=30, nkn=40, fkn=30, nhp=20), -94), ("floor", 36)),
        ("down", ("floor", 36)),
    ]

    # ================================================================ Fatality: SKULL SPLITTER
    # A boot drops the dazed opponent to their knees (head about (30, 52)).  The axe comes
    # off his belt; he takes it in both hands and raises it high, roaring; then Ragnarok:
    # straight down through the crown of the skull.  He wrenches it free and lifts it,
    # bloody, over the body.
    fk0 = guard(at(lean=-4, fhp=66, fkn=96, py=1, fan=-10), "f", 16, 72)
    fk1 = guard(at(lean=-14, px=4, py=2, fhp=92, fkn=8, fan=-30), "f", 12, 72)
    KD["fat_kick"] = keys((8, fk0), (4, fk1), (6, fk1), (10, ST))
    fd0 = axe(arm(at(px=-6, lean=6, twist=-10, head=8), "n", 10, 50, bend=60), 60)
    KD["fat_draw"] = keys((14, fd0), (8, fd0))
    fr0 = grip2(axe(arm(at(px=-6, lean=-16, head=16, py=2, twist=-8), "n", -6, 114, bend=30), -40))
    fr1 = grip2(axe(arm(at(px=-6, lean=-20, head=20, py=3, twist=-8), "n", -8, 118, bend=30), -64))
    KD["fat_raise"] = keys((0, fd0), (12, fr0), (16, fr1))
    fc1 = grip2(axe(reach(at(px=-2, lean=34, head=-4, py=-12, nhp=-30, nkn=34, fhp=36, fkn=50, nan=30), 120), 95))
    fc2 = grip2(axe(reach(at(px=-2, lean=40, head=-6, py=-14, nhp=-30, nkn=36, fhp=36, fkn=52, nan=30), 145), 120))
    KD["fat_chop"] = keys((0, fr1), (4, fc1), (2, fc2), (16, fc2))
    fw1 = grip2(axe(arm(at(px=-4, lean=10, head=4, py=-4), "n", 10, 60, bend=60), 60))
    fw2 = axe(arm(arm(at(px=-4, py=1, lean=-10, head=18, twist=12), "n", 2, 116, bend=20), "f", 24, 100, bend=60), -6)
    KD["fat_win"] = keys((0, fc2), (12, fw1), (10, fw1), (14, fw2), (40, fw2))

    M = F.M
    moves = [   # the axe in most strings; the heavy blows carry armor
        M("jab",        "Y",           KD["jab"],        9, 0,  9, 0,  2, 2, "HEAVY JAB"),
        M("axehandle",  "X jab>X",     KD["axehandle"],  18, 0, 14, 0, -2, 3, "AXE HANDLE"),
        M("chop",       "fX axehandle>X", KD["chop"],    19, 0, 22, 1, -10, 5, "AXE CHOP", ),
        M("sweep",      "dX",          KD["sweep"],      19, 2, 16, 3, -10, 3, "LOW AXE SWEEP"),
        M("ragnarok",   "bX",          KD["ragnarok"],   19, 1, 32, 1, -16, 4, "RAGNAROK"),
        M("elbow",      "fY",          KD["elbow"],      5, 0, 15, 0, -4, 5, "ELBOW SMASH"),
        M("upelbow",    "dY",          KD["upelbow"],    8, 0, 16, 2, -12, 3, "RISING ELBOW"),
        M("headbutt",   "bY",          KD["headbutt"],   3, 0, 16, 0, -4, 2, "HEADBUTT"),
        M("boot",       "B",           KD["boot"],       15, 1, 13, 0, -6, 3, "VIKING BOOT"),
        M("knee",       "fB",          KD["knee"],       11, 1, 13, 0, -3, 2, "KNEE"),
        M("stomp",      "dB",          KD["stomp"],      15, 2, 12, 0, -4, 1, "STOMP"),
        M("charge",     "A",           KD["charge"],     1, 1, 14, 0, -6, 9, "SHOULDER CHARGE"),
        M("toss",       "L",           KD["toss"],       6, 9, 22, 1, 0, 0, "SHOULDER TOSS"),
        M("clinch",     "fL",          KD["clinch"],     6, 9, 24, 1, 0, 0, "HEADBUTT CLINCH"),
        M("axetrip",    "bL",          KD["axetrip"],    19, 9, 22, 1, 0, 0, "AXE TRIP"),
        M("backbreaker", "dL",         KD["backbreaker"], 6, 9, 26, 1, 0, 0, "BACKBREAKER"),
        F.AD("Y", KD["jab"],       9, 0, 6, "DOUBLE JAB"),
        F.AD("X", KD["axehandle"], 18, 0, 8, "DOUBLE AXE HANDLE"),
        F.AD("B", KD["knee"],      11, 1, 6, "DOUBLE KNEE"),
        F.AD("A", KD["stomp"],     15, 2, 5, "DOUBLE STOMP"),
        M("axeflurry",  "fA",          KD["axeflurry"],  19, 1, 7, 0, -2, 3, "AXE FLURRY", kind=F.KIND_LINK, hits=[1, 3, 5]),
        M("elbows",     "bB",          KD["elbows"],     5, 0, 6, 0, -2, 2, "ELBOW BARRAGE", kind=F.KIND_LINK, hits=[1, 3, 5]),
        M("axedrop",    "jY jX",       KD["axedrop"],    19, 1, 16, 0, 0, 0, "AXE DROP"),
        M("flyknee",    "jB jA",       KD["flyknee"],    11, 1, 14, 0, 0, 0, "FLYING KNEE"),
        M("fat_kick",   "", KD["fat_kick"],  15, 0, 0, 0, 0, 0, "-"),
        M("fat_draw",   "", KD["fat_draw"],  6, 0, 0, 0, 0, 0, "-"),
        M("fat_raise",  "", KD["fat_raise"], 6, 0, 0, 0, 0, 0, "-"),
        M("fat_chop",   "", KD["fat_chop"],  19, 0, 0, 0, 0, 0, "-"),
        M("fat_win",    "", KD["fat_win"],   6, 9, 0, 0, 0, 0, "-"),
    ]
    by = {m["name"]: m for m in moves}
    for n in ("chop", "sweep", "ragnarok", "axeflurry", "axedrop"): by[n]["steel"] = True
    for n in ("ragnarok", "chop", "elbow", "charge", "headbutt"): by[n]["armor"] = True
    by["toss"]["grab"] = dict(vkeys=v_ts, impacts=[3])
    by["clinch"]["grab"] = dict(vkeys=v_hc, impacts=[1, 3, 5, 6])
    by["axetrip"]["grab"] = dict(vkeys=v_at, impacts=[1, 2])
    by["backbreaker"]["grab"] = dict(vkeys=v_bb, impacts=[1, 3])
    for m in moves:
        if "grab" in m: assert len(m["grab"]["vkeys"]) == len(m["keys"]) - 1, m["name"]
    return A, moves, KD

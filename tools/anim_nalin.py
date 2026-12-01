#!/usr/bin/env python3
"""NALIN SORAYA, The Eight Limbs: Muay Thai (sculpt.py standard).

Written like anim_luna.py: poses are changes from her stance; strikes place the hand,
elbow, knee or foot by target, x forward from the pelvis and y up from the floor.  An
opponent at exchange distance has the chin near (31, 68), ribs near (29, 50), thigh near
(29, 26); a kneeling one has the face near (32, 54).

Her legs: the FAR leg is the front one (lead heel up), the NEAR leg the rear one.  Her lead
hand is the far arm, the rear hand the near arm.  Turning positive (spin +) brings the rear
hip through, which is how her roundhouses and rear knees turn into the target.

The weapon is the forearm guards: always worn, nothing to draw.  The elbow and forearm
strikes are where they hit hardest, so those moves carry weapon damage and reach.
"""

def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "NALIN"][0]
    S = ch["stance"]
    J0 = F.fk(ch, S)

    def at(**kw):
        """absolute pose from stance + changes; legs left alone stay planted"""
        q = dict(S)
        for k, v in kw.items(): q[k] = S[k] + v
        for side, keys_, aj in (("n", ("nhp", "nkn", "nhr"), 12), ("f", ("fhp", "fkn", "fhr"), 15)):
            if not any(k in kw for k in keys_) and any(k in kw for k in ("py", "px", "pz", "spin")):
                q = F.solve_leg(ch, q, side, J0[aj])
        return q

    def ab(q, **kw):
        q = dict(q); q.update(kw); return q

    def arm(q, side, x, y, z=None, bend=None, elbow=None):
        return F.solve_arm(ch, q, side, (x, y) if z is None else (x, y, z), bend, elbow)

    def leg(q, side, x, y, z=None, bend=None):
        return F.solve_leg(ch, q, side, (x, y) if z is None else (x, y, z), bend)

    def hg(q):
        """both hands back up in the high guard, wherever the body is"""
        dx = q["px"] - S["px"]; dy = q["py"] - S["py"]
        q = arm(q, "f", 19 + dx, 70 + dy, bend=105, elbow=(16 + dx, 56 + dy))
        return arm(q, "n", 11 + dx, 63 + dy, z=8, bend=108, elbow=(6 + dx, 52 + dy))

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]

    # ------------------------------------------------------------ the rhythm and movement
    A = {}
    # the Muay Thai bounce: up on the lead toes and down, the lead foot tapping, guard high
    b0 = hg(at(py=1.2, lean=-1, fhp=4, fkn=-4, fan=8))
    b1 = hg(at(py=-0.8, lean=2, fhp=-2, fkn=6))
    A["idle"] = keys((8, b0), (8, b1))
    A["walkf"] = keys((4, hg(at(px=2.6, py=-0.6, fhp=12, fkn=18, nhp=-6, nkn=10))), (4, hg(at(px=0.8, py=0.6, fhp=4, fkn=6))))
    A["walkb"] = keys((5, hg(at(px=-2.4, py=-0.6, nhp=-14, nkn=12, fhp=4))), (5, hg(at(px=-0.4, py=0.6))))
    A["sidestep"] = keys((4, hg(at(py=-3, pz=6))), (4, hg(at(py=-1))))
    cr = hg(at(py=-12, lean=14, head=-2, nhp=40, nkn=74, fhp=56, fkn=84, fan=-20))
    A["crouch"] = keys((1, cr))
    # her guard is the forearm guards: both forearms up as a wall in front of the head
    g = at(lean=6, head=-8, twist=4)
    g = arm(g, "f", 16, 74, bend=150, elbow=(15, 58))
    g = arm(g, "n", 12, 72, z=6, bend=150, elbow=(12, 56))
    A["guard"] = keys((1, g))
    cg = dict(cr, lean=S["lean"] + 18)
    cg = arm(arm(cg, "f", 15, 58, bend=150), "n", 11, 56, z=6, bend=150)
    A["cguard"] = keys((1, cg))
    A["hit"] = keys((3, at(lean=-18, head=-22, twist=-10, px=-3, fsh=-30, nsh=-20)), (8, hg(at(lean=-6, head=-4, px=-2))))
    A["hitlow"] = keys((3, at(py=-5, lean=20, head=8, px=-2, fsh=-20, nsh=-20, fhp=-10, fkn=16)), (8, hg(at(py=-2, lean=6))))
    A["fall"] = keys((6, at(py=-12, lean=-55, spin=20, head=-10, px=-8, nsh=80, nel=-40, fsh=40, fel=-30, nhp=50, fhp=30)),
                     (8, at(py=-30, lean=-92, spin=38, head=-4, px=-16, nsh=110, nel=-50, fsh=80, fel=-40, nhp=70, nkn=40, fhp=80, fkn=10)))
    down = at(py=-34, lean=-94, spin=38, head=6, px=-16, nsh=120, nel=-60, fsh=90, fel=-60, nhp=78, nkn=34, fhp=86, fkn=12, nan=-20, fan=-50)
    A["down"] = keys((1, down))
    A["ko"] = keys((1, dict(down, head=S["head"] + 14, nsh=S["nsh"] + 140, fsh=S["fsh"] + 90)))
    A["getup"] = keys((0, down), (7, at(py=-24, lean=-24, spin=18, px=-10, nsh=30, fsh=-10, nhp=70, nkn=100, fhp=30, fkn=70)),
                      (8, at(py=-8, lean=14, px=-4, nhp=40, nkn=60, fhp=30, fkn=50)), (5, hg(at())))
    A["launched"] = keys((6, at(lean=-40, head=-22, spin=10, nsh=70, nel=-30, fsh=40, fel=-40, nhp=30, nkn=40, fhp=40, fkn=60)),
                         (10, at(lean=-75, head=-10, spin=30, nsh=100, nel=-40, fsh=70, fel=-40, nhp=50, nkn=30, fhp=60, fkn=50)))
    A["thrown"] = keys((8, at(py=10, lean=-60, spin=20, nsh=110, fsh=80, nhp=40, fhp=20, nkn=30, fkn=40)),
                       (8, at(py=0, lean=-92, spin=38, nsh=130, fsh=100, nhp=70, fhp=70, nkn=20, fkn=20)))
    # win: the wai: she steps back, presses her wrapped hands together before her face and bows
    w0 = arm(arm(at(py=2, lean=-2, head=4, twist=2), "f", 8, 72, bend=140), "n", 8, 72, z=0, bend=140)
    w1 = arm(arm(at(py=1, lean=20, head=16, twist=2), "f", 10, 66, bend=140), "n", 10, 66, z=0, bend=140)
    A["win"] = keys((0, hg(at())), (10, w0), (12, w0), (10, w1), (24, w1), (10, w0), (60, w0))
    A["jump"] = keys((2, hg(at(py=-8, lean=10, nhp=30, nkn=50, fhp=50, fkn=70))),
                     (5, hg(at(py=4, lean=6, nhp=50, nkn=100, fhp=70, fkn=110, nan=30, fan=30))))
    A["dashf"] = keys((3, hg(at(py=-3, lean=18, px=5, fhp=30, fkn=30, nhp=-30, nkn=24))), (5, hg(at(py=-1, lean=8))))
    A["dashb"] = keys((3, hg(at(py=2, lean=-6, px=-5, nhp=-30, nkn=10, fhp=10, fkn=20))), (5, hg(at(py=-1, lean=2))))
    A["dizzy"] = keys((12, at(py=-6, lean=-8, head=22, twist=14, fsh=-50, fel=-20, nsh=-10, nel=-50, nkn=24, fkn=14, px=-2)),
                      (12, at(py=-3, lean=2, head=12, twist=-10, fsh=-60, fel=-10, nsh=-20, nel=-40, nkn=14, fkn=28, px=1)),
                      (10, at(py=-2, fsh=-40, nsh=-10)))

    # ------------------------------------------------------------ the eight limbs
    KV = {}
    # MAT: the jab and cross
    j1 = arm(at(lean=6, twist=-8, px=2), "f", 34, 70, bend=4)
    KV["jab"] = keys((2, hg(at(twist=4))), (2, j1), (5, hg(at())))
    c1 = arm(at(lean=10, twist=34, spin=10, px=4), "n", 36, 68, z=4, bend=4)
    c1 = arm(c1, "f", 16, 70, bend=110)
    KV["cross"] = keys((3, hg(at(twist=-10))), (3, c1), (8, hg(at())))
    # SOK TAD: the rear elbow slashes across at head height, the guard's steel edge leading
    e0 = hg(at(twist=-18))
    e1 = arm(at(twist=52, spin=18, lean=12, px=5, nan=20), "n", 18, 72, elbow=(28, 68))
    e1 = arm(e1, "f", 14, 70, bend=120)
    KV["elbow"] = keys((3, e0), (3, e1), (9, hg(at())))
    # SOK NGAT: the lead elbow rips upward under the chin
    u0 = hg(at(py=-6, lean=14, twist=-6))
    u1 = arm(at(py=1, lean=-6, twist=-18, px=4), "f", 22, 80, elbow=(28, 66))
    KV["upelbow"] = keys((3, u0), (3, u1), (9, hg(at())))
    # SOK KLAB: the spinning back elbow: she turns her back and the rear elbow comes round
    # with the turn at head height
    s0 = hg(at(spin=100, twist=10, lean=4))
    SE = dict(nsh=50, nsr=90, nel=120)                      # the rear arm folded, elbow turned out
    s1 = ab(at(spin=230, lean=6, px=3), **SE)
    s2 = ab(at(spin=355, lean=8, px=7), **SE)
    KV["spinelbow"] = keys((3, s0), (3, s1), (3, s2), (3, s2), (9, hg(at(spin=360))))
    # TEEP: the lead foot pushes straight into the stomach
    t0 = hg(ab(at(lean=-4, py=1), fhp=96, fkn=120))
    t1 = hg(leg(at(lean=-18, px=4, py=2), "f", 40, 46, bend=0))
    KV["teep"] = keys((3, t0), (3, t1), (3, t1), (8, hg(at())))
    # TE TAD: the rear roundhouse, shin into the ribs, the hip turned all the way through and
    # the same-side arm swinging down behind for power
    r0 = hg(at(spin=20, twist=10, lean=-2))
    r1 = leg(at(spin=50, twist=20, lean=-16, px=3, py=2), "n", 33, 52, bend=4)
    r1 = arm(arm(r1, "n", -12, 44, bend=20), "f", 18, 72, bend=100)
    KV["roundhouse"] = keys((3, r0), (3, r1), (3, r1), (10, hg(at())))
    # head kick: the same kick, higher
    h1 = leg(at(spin=56, twist=22, lean=-26, px=3, py=3), "n", 31, 68, bend=4)
    h1 = arm(arm(h1, "n", -14, 40, bend=20), "f", 16, 74, bend=100)
    KV["headkick"] = keys((4, r0), (3, h1), (3, h1), (11, hg(at())))
    # low kick: the rear shin chops down across the thigh
    l1 = leg(at(spin=40, twist=16, lean=4, px=3, py=-2), "n", 30, 24, bend=6)
    l1 = arm(l1, "n", -10, 46, bend=30)
    KV["lowkick"] = keys((3, r0), (3, l1), (8, hg(at())))
    # KHAO TRONG: the straight rear knee, both hands reaching out to drag the head down onto it
    k0 = arm(arm(at(lean=6, px=2), "f", 30, 72, bend=40), "n", 28, 70, z=4, bend=40)
    k1 = arm(arm(ab(at(lean=-14, px=5, py=3, spin=24), nhp=112, nkn=124), "f", 26, 62, bend=70), "n", 24, 60, z=4, bend=70)
    KV["knee"] = keys((3, k0), (3, k1), (3, k1), (9, hg(at())))
    # GUARD STORM (linker): the steel-banded rear elbow three times: across the face, down
    # into the collarbone and ribs, and across the face again
    eb = arm(at(twist=40, spin=14, lean=22, px=5, py=-4, nan=20), "n", 22, 54, elbow=(30, 58))
    eb = arm(eb, "f", 14, 66, bend=120)
    KV["guards"] = keys((3, e0), (3, e1), (3, e0), (3, eb), (3, e0), (3, e1), (9, hg(at())))
    # KNEE STORM (linker): she keeps the clinch and knees three times, the last one high
    k2 = arm(arm(ab(at(lean=-20, px=6, py=4, spin=24), nhp=124, nkn=124), "f", 26, 66, bend=70), "n", 24, 64, z=4, bend=70)
    KV["knees"] = keys((3, k0), (3, k1), (3, k0), (3, k1), (3, k0), (3, k2), (9, hg(at())))
    # sweep: the rear leg scythes the lead ankle out from under them
    w1 = leg(at(spin=34, twist=10, lean=12, py=-6, px=2), "n", 32, 4, bend=4)
    KV["sweep"] = keys((3, hg(at(spin=16, py=-3))), (3, dict(w1, nan=S["nan"] + 30)), (10, hg(at(py=-2))))
    # PLUM CLINCH: both hands behind the head, three knees, then thrown down past her hip
    p0 = arm(arm(at(lean=8, px=5), "f", 28, 76, bend=60), "n", 26, 74, z=4, bend=60)
    p1 = ab(p0, nhp=108, nkn=126, lean=S["lean"] - 8)
    p2 = arm(arm(at(lean=30, twist=60, spin=40, py=-6), "f", 14, 58, bend=60), "n", 10, 56, bend=60)
    KV["throw"] = keys((4, p0), (4, p1), (4, p0), (4, p1), (14, p2), (12, hg(at())))
    # air elbow and flying knee
    TUCK = dict(nhp=50, nkn=100, fhp=70, fkn=110, nan=30, fan=30)
    ae1 = arm(at(lean=20, **TUCK), "n", 20, 64, elbow=(26, 58))
    KV["jelbow"] = keys((2, hg(at(**TUCK))), (3, ae1), (8, hg(at(**TUCK))))
    fk1 = ab(at(lean=-10, fhp=-10, fkn=40, fan=20), nhp=120, nkn=130)
    fk1 = arm(arm(fk1, "f", 22, 74, bend=60), "n", 20, 72, z=4, bend=60)
    KV["jknee"] = keys((3, hg(at(**TUCK))), (3, fk1), (3, fk1), (10, hg(at(**TUCK))))

    # ------------------------------------------------------------ Fatality: THE EIGHTH LIMB
    # A head kick drops them to their knees.  She takes the plum clinch, both hands locked behind
    # the head, and drives knee after knee into the face.  Then she lets go, springs, and brings
    # the point of the elbow straight down through the top of the skull.  The wai over the body.
    # (kneeling victim at close range: face about (32, 54), crown about (31, 60))
    fc = arm(arm(at(lean=12, px=6, py=-1), "f", 32, 60, bend=60), "n", 30, 58, z=4, bend=60)
    KV["fat_clinch"] = keys((5, fc), (6, fc))
    fk_hi = arm(arm(ab(at(lean=-6, px=6, py=1, spin=20), nhp=96, nkn=128), "f", 30, 56, bend=70), "n", 28, 54, z=4, bend=70)
    KV["fat_knee"] = keys((0, fc), (2, fk_hi), (2, fk_hi), (2, fc))
    fj0 = arm(arm(at(py=-6, lean=8, px=4), "f", 14, 60, bend=80), "n", 10, 62, bend=80)
    fj1 = arm(arm(at(py=14, lean=-6, px=5, **TUCK), "f", 16, 72, bend=90), "n", 14, 96, elbow=(18, 88))
    fj2 = arm(arm(at(py=4, lean=24, px=7, nhp=40, nkn=90, fhp=60, fkn=100), "f", 14, 60, bend=90), "n", 20, 64, elbow=(31, 60))
    fj3 = arm(arm(at(py=-6, lean=30, px=7), "f", 14, 52, bend=90), "n", 18, 54, elbow=(30, 50))
    KV["fat_elbow"] = keys((0, fc), (5, fj0), (7, fj1), (5, fj1), (2, fj2), (3, fj3), (16, fj3))
    KV["fat_win"] = keys((0, fj3), (10, hg(at(px=4))), (12, w0), (10, w1), (30, w1), (10, w0), (30, w0))

    M = F.M
    GUARD = (14, 10, 10, 10)     # the forearm guards: a heavy steel edge, a little more reach than a fist
    moves = [
        M("jab",        "Y",                KV["jab"],        9, 0,  6, 0,  3, 3, "JAB"),
        M("cross",      "X jab>X",          KV["cross"],      6, 0, 12, 0, -2, 4, "CROSS"),
        M("elbow",      "fX cross>X",       KV["elbow"],      5, 0, 16, 0, -4, 5, "SOK TAD", box=GUARD),
        M("upelbow",    "dX",               KV["upelbow"],    8, 0, 14, 2, -8, 4, "SOK NGAT", box=GUARD),
        M("spinelbow",  "bX",               KV["spinelbow"],  5, 0, 18, 1, -10, 4, "SOK KLAB", box=GUARD),
        M("teep",       "B",                KV["teep"],       15, 1, 10, 0, -4, 3, "TEEP"),
        M("roundhouse", "A cross>A",        KV["roundhouse"], 12, 1, 15, 0, -6, 3, "TE TAD"),
        M("headkick",   "fA roundhouse>A",  KV["headkick"],   12, 0, 19, 1, -10, 3, "HEAD KICK"),
        M("lowkick",    "dB jab>B",         KV["lowkick"],    12, 2, 10, 0, -2, 2, "LOW KICK"),
        M("knee",       "fB elbow>B",       KV["knee"],       11, 1, 15, 2, -8, 4, "KHAO TRONG"),
        M("sweep",      "dA",               KV["sweep"],      12, 2, 12, 3, -12, 2, "SWEEP"),
        M("throw",      "L",                KV["throw"],      6, 9, 24, 1, 0, 0, "PLUM CLINCH"),
        # the combo grammar: auto-doubles (a plain button after an opener or a linker)
        F.AD("Y", KV["jab"],        9, 0, 5, "DOUBLE JAB"),
        F.AD("X", KV["elbow"],      5, 0, 7, "DOUBLE SOK", box=GUARD),
        F.AD("B", KV["teep"],       15, 1, 5, "DOUBLE TEEP"),
        F.AD("A", KV["roundhouse"], 12, 1, 6, "DOUBLE TE"),
        # linkers: three hits each
        M("guards",     "fY",               KV["guards"],     5, 0, 6, 0, -2, 4, "GUARD STORM", box=GUARD, kind=F.KIND_LINK,
          hits=[1, 3, 5], levels=[0, 1, 0]),
        M("knees",      "bB",               KV["knees"],      11, 1, 5, 0, -2, 4, "KNEE STORM", kind=F.KIND_LINK, hits=[1, 3, 5]),
        M("jelbow",     "jY jX",            KV["jelbow"],     5, 1, 14, 0, 0, 0, "AIR ELBOW", box=GUARD),
        M("jknee",      "jB jA",            KV["jknee"],      11, 1, 16, 0, 0, 0, "FLYING KNEE"),
        # the Fatality's pieces: no input, the script plays them
        M("fat_clinch", "", KV["fat_clinch"], 9, 9, 0, 0, 0, 0, "-"),
        M("fat_knee",   "", KV["fat_knee"],   11, 0, 0, 0, 0, 0, "-"),
        M("fat_elbow",  "", KV["fat_elbow"],  5, 0, 0, 0, 0, 0, "-", box=GUARD),
        M("fat_win",    "", KV["fat_win"],    6, 9, 0, 0, 0, 0, "-"),
    ]
    return A, moves, KV

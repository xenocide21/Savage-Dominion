#!/usr/bin/env python3
"""JACK MERCER's animation set: the reference for authoring fighters to the sculpted
standard (sculpt.py).

Poses are written as changes from his stance, as everywhere in fighters.py, but the
hands and feet of strikes are placed by target: arm(q, side, x, y) bends the arm so
the hand joint (the glove's cuff; the glove face is about 10 units further on)
reaches (x, y) in his side view, x forward from the pelvis, y up from the floor.
Reference points in the stance: head centre (7, 75), chest (5, 63), pelvis (0, 39);
an opponent standing at the usual exchange distance has his chin near (36, 68) and
his ribs near (34, 50).

Handedness (sculpt.py): the far arm and leg lead (jab, lead hook, push kick, stomp),
the near ones are the rear hand and leg (cross, uppercut, overhand, knee).
"""

def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "BJORN"][0]
    S = ch["stance"]
    P, K = F.P, F.K

    J0 = F.fk(ch, S)

    def at(**kw):
        """absolute pose from stance + changes.  Legs the changes leave alone stay
        planted: they bend so the foot stays where it stood, whatever the hips do."""
        q = dict(S)
        for k, v in kw.items(): q[k] = S[k] + v
        for side, keys_, aj in (("n", ("nhp", "nkn", "nhr"), 12), ("f", ("fhp", "fkn", "fhr"), 15)):
            if not any(k in kw for k in keys_) and any(k in kw for k in ("py", "px", "pz", "spin")):
                q = F.solve_leg(ch, q, side, J0[aj])
        return q

    def arm(q, side, x, y, z=None, bend=None, elbow=None):
        return F.solve_arm(ch, q, side, (x, y) if z is None else (x, y, z), bend, elbow)

    def guard(q, side, x, y, bend=150):     # a covering hand: placed relative to the body as it moves
        dx = q["px"] - S["px"]
        return F.solve_arm(ch, q, side, (x + dx, y + q["py"] - S["py"]), bend)

    def leg(q, side, x, y, z=None, bend=None):
        return F.solve_leg(ch, q, side, (x, y) if z is None else (x, y, z), bend)

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]

    # ------------------------------------------------------------ movement and reactions
    A = {}
    # breathing in the guard: shoulders roll, gloves bob a little
    A["idle"] = keys((15, at(py=-1.2, lean=1.5, nsh=3, fsh=-3, fel=4, head=1)), (15, at()))
    # heavyweight shuffle: lead foot slides out, rear foot follows; the guard stays up
    A["walkf"] = keys((4, at(px=2.5, py=-1.0, fhp=10, fkn=24, nhp=-18, nkn=18, lean=2, nan=8)),
                      (4, at(px=0.5, py=0.5, fhp=2, fkn=36, nhp=-6, nkn=6, lean=1)))
    A["walkb"] = keys((5, at(px=-2.5, py=-1.0, nhp=-22, nkn=14, fhp=14, fkn=30, lean=-1)),
                      (5, at(px=-0.5, py=0.5, nhp=-8, nkn=8, fhp=24, fkn=28)))
    # crouch: sit into the legs, chin behind the lead shoulder, gloves high
    cr = at(py=-13, lean=10, head=-2, nhp=20, nkn=58, fhp=46, fkn=78, nan=0)
    A["crouch"] = keys((1, cr))
    # high guard: both gloves up in front of the face, elbows tight to the ribs
    g = at(lean=4, head=-6, twist=6)
    g = arm(g, "f", 20, 70, bend=150); g = arm(g, "n", 15, 66, bend=150)
    A["guard"] = keys((1, g))
    cg = dict(cr, lean=S["lean"] + 14)
    cg = arm(cg, "f", 18, 56, bend=150); cg = arm(cg, "n", 13, 52, bend=150)
    A["cguard"] = keys((1, cg))
    # hit high: the head snaps back, the guard opens; then he shakes it off
    A["hit"] = keys((3, at(lean=-20, head=-18, twist=-8, px=-3, fsh=-25, fel=-20, nsh=-10, nel=-15)),
                    (8, at(lean=-8, head=-4, px=-2, fsh=-8)))
    # hit to the body: folds over it
    A["hitlow"] = keys((3, at(py=-5, lean=22, head=6, px=-2, fsh=-20, nsh=-25, nel=20, nhp=-6, nkn=16)),
                       (8, at(py=-2, lean=6)))
    # knocked down: arms fling up, falls back flat (spin out of the 3/4 turn so he lands
    # on his back), lies there, rolls up to a knee and stands
    A["fall"] = keys((6, at(py=-12, lean=-55, spin=20, head=-10, px=-8, nsh=90, nel=-40, fsh=60, fel=-40, nhp=50, fhp=30)),
                     (8, at(py=-32, lean=-92, spin=40, head=-4, px=-16, nsh=120, nel=-50, fsh=110, fel=-40, nhp=70, nkn=40, fhp=80, fkn=10)))
    down = at(py=-35, lean=-94, spin=40, head=6, px=-16, nsh=130, nel=-60, fsh=115, fel=-50, nhp=78, nkn=34, fhp=86, fkn=12, nan=-20, fan=-30)
    A["down"] = keys((1, down))
    A["ko"] = keys((1, dict(down, head=S["head"] + 14, nsh=S["nsh"] + 150, fsh=S["fsh"] + 120)))
    A["getup"] = keys((0, down), (8, at(py=-26, lean=-30, spin=20, px=-10, nsh=40, nel=-10, fsh=20, nhp=70, nkn=100, fhp=30, fkn=70)),
                      (8, at(py=-10, lean=14, px=-4, nhp=40, nkn=60, fhp=30, fkn=50, fsh=-10)), (4, at()))
    A["launched"] = keys((6, at(lean=-40, head=-22, spin=10, nsh=80, nel=-30, fsh=70, fel=-40, nhp=30, nkn=40, fhp=40, fkn=60)),
                         (10, at(lean=-75, head=-10, spin=30, nsh=110, nel=-40, fsh=100, fel=-40, nhp=50, nkn=30, fhp=60, fkn=50)))
    A["thrown"] = keys((8, at(py=10, lean=-60, spin=20, nsh=120, fsh=110, nhp=40, fhp=20, nkn=30, fkn=40)),
                       (8, at(py=0, lean=-92, spin=40, nsh=140, fsh=130, nhp=70, fhp=70, nkn=20, fkn=20)))
    # win: rear glove punches the sky, lead glove beats the chest
    w1 = at(py=2, lean=-4, head=12, twist=20); w1 = arm(w1, "n", 2, 100, bend=10); w1 = arm(w1, "f", 14, 60, bend=120)
    w2 = dict(w1, py=S["py"] + 3); w2 = arm(w2, "n", 4, 102, bend=5); w2 = arm(w2, "f", 16, 64, bend=130)
    A["win"] = keys((10, w1), (10, w2))
    # jump: crouch, then knees up with the guard tight
    A["jump"] = keys((2, at(py=-8, lean=12, nhp=30, nkn=50, fhp=50, fkn=70)),
                     (5, at(py=4, lean=6, nhp=50, nkn=100, fhp=70, fkn=110, nan=30, fan=30)))
    A["dashf"] = keys((3, at(py=-4, lean=26, px=5, fhp=30, fkn=30, nhp=-34, nkn=24, nan=20)), (5, at(py=-2, lean=10)))
    A["dashb"] = keys((3, at(py=2, lean=-6, px=-5, nhp=-30, nkn=10, fhp=10, fkn=20)), (5, at(py=-2, lean=2)))
    # dizzy: guard dropped, knees buckling, head lolling
    A["dizzy"] = keys((12, at(py=-6, lean=-8, head=22, twist=14, fsh=-50, fel=-30, nsh=-30, nel=-40, nkn=26, fkn=14, px=-2)),
                      (12, at(py=-3, lean=2, head=12, twist=-10, fsh=-60, fel=-20, nsh=-40, nel=-30, nkn=14, fkn=30, px=1)),
                      (10, at(py=-2, fsh=-40, nsh=-30)))
    A["sidestep"] = keys((4, at(py=-3, pz=6)), (4, at(py=-1)))

    # ------------------------------------------------------------ strikes
    KJ = {}
    # JAB: lead hand straight out to the chin and back, the shoulder rolls up to cover
    j1 = arm(at(lean=4, twist=-6, px=1), "f", 38, 72, z=0)
    KJ["jab"] = keys((2, at(twist=4, px=-0.5)), (3, j1), (5, at()))
    # CROSS: the rear hand, the hips and shoulders turn into it, rear heel lifts
    c0 = at(twist=-10, py=-1)
    c1 = at(twist=36, spin=10, lean=10, px=4, py=-2, nan=40, nhp=-6, nkn=14)
    c1 = arm(c1, "n", 37, 70, z=0); c1 = guard(c1, "f", 18, 62)
    KJ["cross"] = keys((3, c0), (3, c1), (8, at()))
    # LEAD HOOK: coil away, the elbow comes up level, the fist swings through the jaw
    h0 = arm(at(twist=-24, lean=6, py=-2), "f", 18, 72, bend=110)
    h1 = at(twist=26, spin=6, lean=10, py=-3, px=3, fan=20)
    h1 = dict(h1, fsh=92, fsr=72, fel=96)
    h1 = guard(h1, "n", 12, 60)
    KJ["hook"] = keys((3, h0), (3, h1), (8, at()))
    # UPPERCUT: dip under, drive up off the rear leg, rear fist rises through the chin
    u0 = at(py=-10, lean=24, twist=-12)
    u0 = arm(u0, "n", 10, 46, bend=100)
    u1 = at(py=3, lean=2, twist=30, spin=8, px=8, nan=30)
    u1 = arm(u1, "n", 22, 64, z=4, elbow=(19, 46)); u1 = guard(u1, "f", 18, 62)
    KJ["uppercut"] = keys((5, u0), (4, u1), (13, at()))
    # BODY SHOT: drop the level, lead hook to the liver
    b0 = at(py=-9, lean=26, twist=-20)
    b1 = at(py=-12, lean=30, twist=22, px=3)
    b1 = dict(b1, fsh=70, fsr=60, fel=80); b1 = arm(b1, "f", 34, 50, z=0, bend=70)
    b1 = guard(b1, "n", 10, 56)
    KJ["bodyshot"] = keys((4, b0), (3, b1), (9, at(py=-2)))
    # OVERHAND: the rear fist loops over the top and crashes down, whole weight behind it
    o0 = at(py=-4, lean=-6, twist=-22); o0 = arm(o0, "n", -6, 86, bend=90)
    o1 = at(py=-3, lean=14, twist=40, spin=12, px=8, nan=40)
    o1 = arm(o1, "n", 44, 64, z=0, elbow=(35, 72)); o1 = guard(o1, "f", 12, 56)
    KJ["overhand"] = keys((6, o0), (4, o1), (14, at()))
    # WRECKING BALL: a lunging lead hook with a big step, his signature
    r0 = at(py=-6, lean=14, twist=-36, px=-4); r0 = arm(r0, "f", 10, 70, bend=100)
    r1 = at(py=-6, lean=20, twist=34, spin=10, px=8, fhp=34, fkn=34, nhp=-30, nkn=10, nan=34)
    r1 = arm(r1, "f", 38, 70, z=-2, bend=95); r1 = guard(r1, "n", 18, 58)
    KJ["wrecking"] = keys((7, r0), (5, r1), (16, at()))
    # ELBOW: dirty boxing, the rear elbow swung level into the jaw
    e1 = at(twist=44, spin=10, lean=10, px=6, nan=30)
    e1 = dict(e1, nsh=92, nsr=40, nel=150); e1 = guard(e1, "f", 16, 58)
    KJ["elbow"] = keys((4, at(twist=-12, nsh=40, nel=60)), (3, e1), (9, at()))
    # KNEE: grabs the back of the neck and drives the rear knee up into the body
    k0 = arm(arm(at(lean=4), "f", 32, 72, bend=40), "n", 28, 70, bend=40)
    k1 = at(lean=-6, px=6, py=2, nhp=104, nkn=118, nan=40, fkn=10)
    k1 = arm(arm(k1, "f", 30, 66, bend=50), "n", 28, 64, bend=50)
    KJ["knee"] = keys((4, k0), (3, k1), (10, at()))
    # PUSH KICK: lead foot to the gut, shoves them off
    t0 = at(lean=-4, fhp=70, fkn=100, py=1, fan=-10)
    t1 = at(lean=-14, px=4, py=2, fhp=86, fkn=0, fan=-40)
    KJ["teep"] = keys((5, t0), (4, t1), (11, at()))
    # LOW KICK: a short chopping kick into the lead calf
    l0 = at(fhp=20, fkn=60, twist=8)
    l1 = leg(at(twist=-12, lean=10, py=-3, px=2), "f", 32, 9, bend=10)
    l1 = dict(l1, fan=30)
    KJ["lowkick"] = keys((4, l0), (3, l1), (8, at(py=-1)))
    # STOMP: lead foot raised and slammed down on the shin: trips them
    s0 = at(fhp=60, fkn=90, lean=-4, py=2, fan=-20)
    s1 = leg(at(lean=12, py=-4, px=4), "f", 30, 4, bend=30)
    KJ["stomp"] = keys((6, s0), (4, s1), (12, at(py=-1)))
    # CLINCH TOSS: both arms wrap the neck, a twist of the hips and over they go
    g0 = arm(arm(at(lean=6, px=4), "f", 32, 70, bend=60), "n", 30, 66, bend=60)
    g1 = at(lean=-16, twist=70, spin=20, py=-4, nan=30)
    g1 = arm(arm(g1, "f", 18, 84, bend=60), "n", 12, 80, bend=60)
    KJ["throw"] = keys((4, g0), (20, g1), (12, at()))
    # AIR HAMMER: from the jump, the rear fist clubbed down onto the head
    TUCK = dict(nhp=50, nkn=100, fhp=70, fkn=110, nan=30, fan=30)
    a0 = arm(at(lean=-4, **TUCK), "n", 0, 92, bend=90)
    a1 = arm(at(lean=24, **TUCK), "n", 34, 58, bend=20)
    KJ["jpunch"] = keys((3, a0), (3, a1), (10, at(**TUCK)))
    # FLYING KNEE
    q0 = at(**TUCK)
    q1 = at(lean=-8, px=6, nhp=110, nkn=130, fhp=20, fkn=90, nan=40, fan=30)
    q1 = arm(arm(q1, "f", 28, 72, bend=60), "n", 26, 68, bend=60)
    KJ["jknee"] = keys((3, q0), (3, q1), (10, at(**TUCK)))

    # ------------------------------------------------------------ linkers
    # BRASS FLURRY: the knuckle-dustered rear fist three times: cross to the face, a short
    # hook into the ribs, and an uppercut up through the chin
    bf0 = arm(at(py=-6, lean=16, twist=-8), "n", 12, 56, bend=100); bf0 = guard(bf0, "f", 18, 62)
    bf1 = at(py=-10, lean=26, twist=30, spin=8, px=4)
    bf1 = arm(bf1, "n", 32, 50, z=0, bend=70); bf1 = guard(bf1, "f", 14, 60)
    KJ["brass"] = keys((3, c0), (3, c1), (3, bf0), (3, bf1), (3, u0), (3, u1), (12, at()))
    # KNEE BARRAGE: holds the neck and drives the knee in three times, the last one higher
    k2 = at(lean=-10, px=7, py=3, nhp=118, nkn=124, nan=40, fkn=10)
    k2 = arm(arm(k2, "f", 28, 60, bend=60), "n", 26, 58, bend=60)
    KJ["knees"] = keys((4, k0), (3, k1), (3, k0), (3, k1), (3, k0), (3, k2), (10, at()))

    # ------------------------------------------------------------ Fatality: TEN COUNT
    # The opponent is on their knees in front of him (kneeling victim's head about
    # (28, 52) at the finisher distance).  He takes a fistful of the back of the head
    # with the lead hand and hammers the face with the knuckle-dustered rear fist,
    # then a last overhand drives the ruined head into the floor.
    HOLD = (27, 59)
    def held(q):                            # lead hand keeps its grip on the head
        return arm(q, "f", HOLD[0], HOLD[1], bend=120, elbow=(16, 66))
    gr0 = arm(at(lean=12, px=3, py=-3), "f", 34, 66, bend=100)
    gr1 = held(at(lean=22, px=4, py=-6, twist=-8, head=10))
    gr1 = arm(gr1, "n", 4, 66, bend=140, elbow=(-8, 62))
    KJ["fat_grab"] = keys((6, gr0), (6, gr1))
    pc = held(arm(at(lean=20, px=3, py=-6, twist=-10, head=10), "n", 4, 66, bend=140, elbow=(-8, 62)))
    ph = arm(dict(pc, twist=S["twist"] + 16, head=S["head"] + 12, nan=S["nan"] + 20), "n", 30, 52, z=0, bend=50, elbow=(16, 66))
    ph = dict(ph, fsh=pc["fsh"], fsr=pc["fsr"], fel=pc["fel"])     # the grip does not move
    KJ["fat_pound"] = keys((0, pc), (3, pc), (2, ph), (3, pc))
    # the last blow: he stands tall, the fist goes up over his head, and it comes down
    fw = held(arm(at(lean=-6, px=3, py=-1, twist=-24, head=4), "n", -6, 104, bend=40))
    fh = at(lean=44, px=7, py=-14, twist=40, spin=12, head=22, nan=40, nkn=40, fkn=40)
    fh = arm(arm(fh, "n", 32, 34, z=0, bend=10), "f", 10, 44, bend=90)
    ff = arm(arm(at(lean=38, px=7, py=-13, twist=36, spin=10, head=24, nkn=36, fkn=36), "n", 30, 26, bend=10), "f", 8, 40, bend=90)
    KJ["fat_final"] = keys((0, pc), (10, fw), (3, fh), (10, ff))
    # over the body: straightens up and flicks the blood off the knuckles, looks down
    # (a step back off the body first: it fell at his feet)
    wa = arm(arm(at(lean=6, head=18, py=-1, px=-9), "n", 5, 30, bend=40), "f", 1, 50, bend=110)
    wb = arm(arm(at(lean=6, head=18, py=-1, px=-9), "n", 13, 24, bend=10), "f", 1, 50, bend=110)
    wc = arm(arm(at(lean=-2, head=22, twist=10, px=-10), "n", -4, 34, bend=20), "f", -6, 40, bend=30)
    KJ["fat_win"] = keys((0, ff), (8, wa), (3, wb), (4, wa), (3, wb), (14, wc))

    M = F.M
    moves = [   # boxing and dirty boxing: heavy hands, short strings, and a few cheap shots
        M("jab",      "Y",          KJ["jab"],      9, 0,  7, 0,  3, 3, "JAB"),
        M("cross",    "X jab>X",    KJ["cross"],    6, 0, 14, 0, -2, 5, "CROSS"),
        M("hook",     "cross>Y",    KJ["hook"],     9, 0, 15, 0, -4, 3, "LEAD HOOK"),
        M("uppercut", "dX hook>X",  KJ["uppercut"], 6, 1, 17, 2, -12, 5, "UPPERCUT"),
        M("bodyshot", "dY",         KJ["bodyshot"], 9, 1, 12, 0, -2, 4, "LIVER SHOT"),
        M("overhand", "fX",         KJ["overhand"], 6, 0, 20, 1, -8, 8, "OVERHAND"),
        M("wrecking", "fY",         KJ["wrecking"], 9, 0, 22, 1, -12, 12, "WRECKING BALL"),
        M("elbow",    "bX",         KJ["elbow"],    5, 0, 13, 0, -3, 4, "DIRTY ELBOW"),
        M("knee",     "B",          KJ["knee"],     11, 1, 12, 0, -2, 3, "CLINCH KNEE"),
        M("teep",     "A",          KJ["teep"],     15, 1, 12, 1, -6, 2, "PUSH KICK"),
        M("lowkick",  "dB cross>B", KJ["lowkick"],  15, 2, 9, 0, -2, 2, "CALF KICK"),
        M("stomp",    "dA",         KJ["stomp"],    15, 2, 12, 3, -14, 1, "SHIN STOMP"),
        M("throw",    "L",          KJ["throw"],    6, 9, 24, 1, 0, 0, "CLINCH TOSS"),
        # the combo grammar: auto-doubles (a plain button after an opener or a linker)
        F.AD("Y", KJ["jab"],   9, 0, 5, "DOUBLE JAB"),
        F.AD("X", KJ["cross"], 6, 0, 7, "ONE-TWO BRASS"),
        F.AD("B", KJ["knee"],  11, 1, 6, "DOUBLE KNEE"),
        F.AD("A", KJ["teep"],  15, 1, 6, "DOUBLE TEEP"),
        # linkers: three hits each
        M("brass",    "bY",         KJ["brass"],    6, 0, 6, 0, -2, 3, "BRASS FLURRY", kind=F.KIND_LINK, hits=[1, 3, 5], levels=[0, 1, 0]),
        M("knees",    "fB",         KJ["knees"],    11, 1, 5, 0, -2, 3, "KNEE BARRAGE", kind=F.KIND_LINK, hits=[1, 3, 5]),
        M("jpunch",   "jY jX",      KJ["jpunch"],   6, 1, 14, 0, 0, 0, "AIR HAMMER"),
        M("jknee",    "jB jA",      KJ["jknee"],    11, 1, 15, 0, 0, 0, "FLYING KNEE"),
        # the Fatality's pieces: no input, the script plays them
        M("fat_grab",  "", KJ["fat_grab"],  9, 9, 0, 0, 0, 0, "-"),
        M("fat_pound", "", KJ["fat_pound"], 6, 0, 0, 0, 0, 0, "-"),
        M("fat_final", "", KJ["fat_final"], 6, 0, 0, 0, 0, 0, "-"),
        M("fat_win",   "", KJ["fat_win"],   6, 9, 0, 0, 0, 0, "-"),
    ]
    return A, moves, KJ

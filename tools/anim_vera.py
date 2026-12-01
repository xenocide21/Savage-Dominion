#!/usr/bin/env python3
"""VERA VOLKOVA, THE RED WOLF: combat Sambo and the sidearm (sculpt.py standard).

Written like anim_jack.py: poses are changes from her stance; hands and feet of
strikes are placed by target with arm(q, side, x, y) / leg(...), x forward from the
pelvis, y up from the floor.  Reference points in the stance: head (3, 77), chest
(2, 65), pelvis (0, 44); an opponent at the usual exchange distance has their chin
near (31, 68), ribs near (29, 50), knees near (30, 20).

The sidearm lives on joints 18-19 (fighters.gun_joints).  The pose key "gun" says
where it is: 0 in the thigh holster, 1 in the near (rear, right) hand pointing along
the forearm.  Every pistol move shows the whole handling, fast: the hand drops to the
holster (gun 0), draws (gun 1) as it comes up, fires, and puts it back (gun 0 again)
before the stance.  A shot chained onto a shot keeps the gun up.
"""

def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "VERA"][0]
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

    def arm(q, side, x, y, z=None, bend=None, elbow=None):
        return F.solve_arm(ch, q, side, (x, y) if z is None else (x, y, z), bend, elbow)

    def guard(q, side, x, y, bend=150):
        dx = q["px"] - S["px"]
        return F.solve_arm(ch, q, side, (x + dx, y + q["py"] - S["py"]), bend)

    def leg(q, side, x, y, z=None, bend=None):
        return F.solve_leg(ch, q, side, (x, y) if z is None else (x, y, z), bend)

    def gun(q, g):
        q = dict(q); q["gun"] = g; return q

    def holster(q):
        """near hand on the grip in the holster (the gun still in it)"""
        dx = q["px"] - S["px"]; dy = q["py"] - S["py"]
        return gun(arm(q, "n", -5.6 + dx, 37.6 + dy, bend=20), 0.0)

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]

    # ------------------------------------------------------------ movement and reactions
    A = {}
    A["idle"] = keys((15, at(py=-1.0, lean=1.5, fsh=-3, fel=4, nsh=2, head=1)), (15, at()))
    # soldier's shuffle: short steps, guard up, weight centred
    A["walkf"] = keys((4, at(px=2.2, py=-0.8, fhp=10, fkn=20, nhp=-16, nkn=14, lean=1)),
                      (4, at(px=0.4, py=0.4, fhp=0, fkn=30, nhp=-6, nkn=6)))
    A["walkb"] = keys((5, at(px=-2.2, py=-0.8, nhp=-20, nkn=12, fhp=12, fkn=26)),
                      (5, at(px=-0.4, py=0.4, nhp=-8, nkn=6, fhp=20, fkn=22)))
    A["sidestep"] = keys((4, at(py=-3, pz=6)), (4, at(py=-1)))
    cr = at(py=-13, lean=12, head=-2, nhp=24, nkn=62, fhp=46, fkn=80, nan=0)
    A["crouch"] = keys((1, cr))
    g = at(lean=4, head=-6, twist=6)
    g = arm(g, "f", 18, 70, bend=150); g = arm(g, "n", 13, 66, bend=150)
    A["guard"] = keys((1, g))
    cg = dict(cr, lean=S["lean"] + 14)
    cg = arm(cg, "f", 16, 55, bend=150); cg = arm(cg, "n", 11, 51, bend=150)
    A["cguard"] = keys((1, cg))
    A["hit"] = keys((3, at(lean=-20, head=-20, twist=-8, px=-3, fsh=-30, fel=-20, nsh=-10, nel=-20)),
                    (8, at(lean=-8, head=-4, px=-2, fsh=-10)))
    A["hitlow"] = keys((3, at(py=-5, lean=22, head=8, px=-2, fsh=-30, nsh=-20, nel=10, nhp=-6, nkn=16)),
                       (8, at(py=-2, lean=6)))
    A["fall"] = keys((6, at(py=-12, lean=-55, spin=20, head=-10, px=-8, nsh=80, nel=-40, fsh=40, fel=-30, nhp=50, fhp=30)),
                     (8, at(py=-32, lean=-92, spin=38, head=-4, px=-16, nsh=110, nel=-50, fsh=80, fel=-30, nhp=70, nkn=40, fhp=80, fkn=10)))
    down = at(py=-36, lean=-94, spin=38, head=6, px=-16, nsh=120, nel=-60, fsh=90, fel=-40, nhp=78, nkn=34, fhp=86, fkn=12, nan=-20, fan=-30)
    A["down"] = keys((1, down))
    A["ko"] = keys((1, dict(down, head=S["head"] + 14, nsh=S["nsh"] + 140, fsh=S["fsh"] + 90)))
    # gets up fast, the way she was trained: rolls to a knee, then straight into the stance
    A["getup"] = keys((0, down), (7, at(py=-26, lean=-28, spin=18, px=-10, nsh=30, nel=-10, fsh=-10, nhp=70, nkn=100, fhp=30, fkn=70)),
                      (8, at(py=-10, lean=16, px=-4, nhp=40, nkn=60, fhp=30, fkn=50, fsh=-20)), (5, at()))
    A["launched"] = keys((6, at(lean=-40, head=-22, spin=10, nsh=70, nel=-30, fsh=40, fel=-40, nhp=30, nkn=40, fhp=40, fkn=60)),
                         (10, at(lean=-75, head=-10, spin=30, nsh=100, nel=-40, fsh=70, fel=-40, nhp=50, nkn=30, fhp=60, fkn=50)))
    A["thrown"] = keys((8, at(py=10, lean=-60, spin=20, nsh=110, fsh=80, nhp=40, fhp=20, nkn=30, fkn=40)),
                       (8, at(py=0, lean=-92, spin=38, nsh=130, fsh=100, nhp=70, fhp=70, nkn=20, fkn=20)))
    # win: draws the sidearm, checks it at eye level, holsters it, stands easy (one long
    # cycle, so it plays through once while the winner is shown)
    stand = at(py=2, lean=-2, head=4, twist=4, nhp=-4, nkn=4, fhp=4, fkn=6)
    stand = arm(arm(stand, "f", 4, 44, bend=20), "n", -2, 42, bend=20)
    w_reach = holster(dict(stand))
    w_check = gun(arm(at(py=2, lean=-4, head=8, twist=10), "n", 12, 72, z=10, bend=130), 1.0)
    w_check = arm(w_check, "f", 8, 52, bend=60)
    w_tilt = gun(arm(dict(w_check), "n", 14, 76, z=10, bend=140), 1.0)
    A["win"] = keys((0, stand), (10, stand), (4, w_reach), (5, w_check), (8, w_tilt), (6, w_check),
                    (5, w_reach), (5, stand), (60, stand))
    A["jump"] = keys((2, at(py=-8, lean=12, nhp=30, nkn=50, fhp=50, fkn=70)),
                     (5, at(py=4, lean=6, nhp=50, nkn=100, fhp=70, fkn=110, nan=30, fan=30)))
    A["dashf"] = keys((3, at(py=-4, lean=24, px=5, fhp=30, fkn=30, nhp=-34, nkn=24, nan=20)), (5, at(py=-2, lean=10)))
    A["dashb"] = keys((3, at(py=2, lean=-6, px=-5, nhp=-30, nkn=10, fhp=10, fkn=20)), (5, at(py=-2, lean=2)))
    A["dizzy"] = keys((12, at(py=-6, lean=-8, head=22, twist=14, fsh=-60, fel=-20, nsh=-20, nel=-50, nkn=24, fkn=14, px=-2)),
                      (12, at(py=-3, lean=2, head=12, twist=-10, fsh=-70, fel=-10, nsh=-30, nel=-40, nkn=14, fkn=28, px=1)),
                      (10, at(py=-2, fsh=-50, nsh=-20)))

    # ------------------------------------------------------------ strikes (combat Sambo)
    KV = {}
    # JAB: lead hand straight to the chin
    j1 = arm(at(lean=6, twist=-6, px=1), "f", 33, 70, z=0)
    KV["jab"] = keys((2, at(twist=4, px=-0.5)), (3, j1), (5, at()))
    # CROSS: rear hand, hips and shoulders turn into it
    c1 = at(twist=34, spin=10, lean=10, px=4, py=-2, nan=36, nhp=-6, nkn=12)
    c1 = arm(c1, "n", 32, 69, z=0); c1 = guard(c1, "f", 16, 64)
    KV["cross"] = keys((3, at(twist=-10, py=-1)), (3, c1), (8, at()))
    # ELBOW: steps in, the rear elbow slashes across the jaw
    e1 = at(twist=44, spin=12, lean=12, px=6, nan=30)
    e1 = dict(e1, nsh=94, nsr=36, nel=150); e1 = guard(e1, "f", 14, 60)
    KV["elbow"] = keys((4, at(twist=-12, nsh=-10, nel=40)), (3, e1), (9, at()))
    # CLINCH KNEE: both hands pull the head down, the rear knee drives up
    k0 = arm(arm(at(lean=4), "f", 28, 70, bend=40), "n", 25, 68, bend=40)
    k1 = at(lean=-6, px=5, py=2, nhp=104, nkn=118, nan=40, fkn=10)
    k1 = arm(arm(k1, "f", 26, 64, bend=50), "n", 24, 62, bend=50)
    KV["knee"] = keys((4, k0), (3, k1), (10, at()))
    # LOW KICK: lead shin chops the calf
    l1 = leg(at(twist=-12, lean=10, py=-3, px=2), "f", 30, 9, bend=10)
    KV["lowkick"] = keys((4, at(fhp=20, fkn=60, twist=8)), (3, dict(l1, fan=30)), (8, at(py=-1)))
    # BODY KICK: rear-leg roundhouse into the ribs
    b0 = at(twist=-20, lean=-4, spin=10, nhp=40, nkn=90, py=1)
    b1 = leg(at(twist=40, spin=40, lean=-16, px=4, py=2), "n", 32, 48, bend=10)
    b1 = guard(b1, "f", 14, 66)
    KV["bodykick"] = keys((4, b0), (3, b1), (10, at()))
    # HEAD KICK: the same, high, the arm swinging down to counterbalance
    h1 = leg(at(twist=46, spin=46, lean=-30, px=3, py=3), "n", 30, 60, bend=8)
    h1 = dict(h1, fsh=S["fsh"] - 70, fel=10)
    KV["headkick"] = keys((5, b0), (3, h1), (12, at()))
    # FOOT SWEEP: drops low, the lead foot reaps the ankles (they go down)
    s1 = leg(at(py=-12, lean=18, twist=-16, px=2, nhp=30, nkn=70), "f", 32, 2, bend=4)
    s1 = dict(s1, fan=40)
    KV["sweep"] = keys((4, at(py=-8, lean=10, nhp=24, nkn=50)), (3, s1), (10, at(py=-3)))
    # HIP THROW: steps in, hip under them, both arms haul them over
    t0 = arm(arm(at(lean=8, px=5), "f", 28, 70, bend=60), "n", 24, 64, bend=60)
    t1 = at(lean=30, twist=70, spin=30, py=-8, nhp=20, nkn=40, fhp=30, fkn=50)
    t1 = arm(arm(t1, "f", 12, 82, bend=60), "n", 8, 76, bend=60)
    KV["throw"] = keys((4, t0), (20, t1), (12, at()))
    # ANKLE LOCK: drops, traps a leg under the arm and twists it to the floor
    a0_ = arm(arm(at(py=-14, lean=30, px=6, nhp=30, nkn=70, fhp=50, fkn=80), "f", 30, 18, bend=50), "n", 26, 14, bend=50)
    a1_ = arm(arm(at(py=-24, lean=-10, spin=20, px=2, nhp=60, nkn=110, fhp=70, fkn=120), "f", 18, 24, bend=60), "n", 14, 20, bend=60)
    KV["anklelock"] = keys((5, a0_), (18, a1_), (12, at()))
    # AIR ELBOW / FLYING KNEE from the jump
    TUCK = dict(nhp=50, nkn=100, fhp=70, fkn=110, nan=30, fan=30)
    je0 = at(lean=-6, nsh=40, nel=150, **TUCK)
    je1 = dict(at(lean=26, **TUCK), nsh=S["nsh"] + 80, nel=150)
    KV["jelbow"] = keys((3, je0), (3, je1), (10, at(**TUCK)))
    q1 = at(lean=-8, px=6, nhp=110, nkn=130, fhp=20, fkn=90, nan=40, fan=30)
    q1 = arm(arm(q1, "f", 24, 72, bend=60), "n", 22, 68, bend=60)
    KV["jknee"] = keys((3, at(**TUCK)), (3, q1), (10, at(**TUCK)))

    # ------------------------------------------------------------ the sidearm
    # aim: rear arm out at shoulder height, shoulder turned in, lead hand back to guard
    def aim(q, y=64, x=22):
        q = arm(q, "n", x, y, z=6, bend=8)
        return guard(gun(q, 1.0), "f", 10, 62)
    hip = lambda q: gun(arm(q, "n", 6, 47, bend=60), 1.0)             # clearing the holster
    pre = holster(at(twist=-10, lean=8, py=-2))
    fire = aim(at(twist=26, spin=8, lean=4, px=2))
    kick_ = aim(at(twist=24, spin=8, lean=0, px=1, head=-3), y=67, x=21)   # recoil
    back = holster(at(twist=-6, lean=6, py=-2))
    # QUICK DRAW: hand to the holster, draw, one shot, back in the holster
    KV["quick"] = keys((2, pre), (2, hip(at(twist=6, lean=6, py=-1))), (2, fire), (3, kick_), (3, back), (3, at()))
    # LOW DRAW: drops to a crouch as she draws and shoots low, at the knees
    lpre = holster(at(py=-10, lean=14, twist=-10, nhp=24, nkn=56, fhp=44, fkn=74))
    lfire = at(py=-12, lean=16, twist=24, spin=8, nhp=24, nkn=60, fhp=46, fkn=78)
    lfire = guard(gun(arm(lfire, "n", 22, 36, z=6, bend=8), 1.0), "f", 10, 52)
    lback = holster(at(py=-8, lean=12, twist=-6, nhp=20, nkn=48, fhp=40, fkn=66))
    KV["lowdraw"] = keys((3, lpre), (2, lfire), (3, dict(lfire, head=lfire["head"] - 3)), (3, lback), (4, at()))
    # RED WOLF: the gun goes back in the holster as she shoots in low for both legs,
    # and drives them into the floor
    r0 = holster(at(py=-6, lean=16, twist=-4, px=2))
    r1 = at(py=-16, lean=44, px=10, nhp=40, nkn=80, fhp=-10, fkn=40, nan=20)
    r1 = arm(arm(r1, "f", 32, 26, bend=40), "n", 30, 22, bend=40)
    r2 = at(py=-10, lean=34, px=12, nhp=30, nkn=60, fhp=0, fkn=30)
    r2 = arm(arm(r2, "f", 34, 34, bend=40), "n", 32, 30, bend=40)
    KV["redwolf"] = keys((0, kick_), (3, r0), (3, r1), (3, r2), (12, at()))

    # DOUBLE TAP (the auto-double): drawn, two shots, holstered
    KV["dtap"] = keys((2, pre), (2, hip(at(twist=6, lean=6, py=-1))), (2, fire), (2, kick_), (2, fire),
                      (3, kick_), (3, back), (3, at()))
    # TRIPLE BURST (linker): drawn low from a crouch and the burst walks up the body as
    # she rises: knees, stomach, face
    mfire = at(py=-6, lean=8, twist=24, spin=8, nhp=12, nkn=30, fhp=24, fkn=40)
    mfire = guard(gun(arm(mfire, "n", 22, 50, z=6, bend=8), 1.0), "f", 10, 56)
    hfire = aim(at(twist=26, spin=8, lean=0, px=2, py=1), y=72, x=21)
    rec = lambda q: dict(q, head=q["head"] - 3)
    KV["burst"] = keys((3, lpre), (2, lfire), (2, rec(lfire)), (3, mfire), (2, rec(mfire)), (3, hfire),
                       (3, rec(hfire)), (3, back), (4, at()))
    # KNEE BARRAGE (linker): the clinch, three knees, the last one rising to the chest
    KV["knees"] = keys((4, k0), (3, k1), (3, k0), (3, k1), (3, k0), (3, dict(k1, nhp=k1["nhp"] + 12, py=k1["py"] + 2)), (10, at()))

    # ------------------------------------------------------------ Fatality: EXECUTION
    # grabs them, spins them round, stamps the back of a knee so they drop facing away,
    # then draws and empties the magazine into the back of the head (head about
    # (44, 54) once they kneel with their back to her); lowers it, holsters, stands
    fg0 = arm(arm(at(lean=8, px=4), "f", 30, 64, bend=40), "n", 28, 60, bend=40)
    fg1 = arm(arm(at(lean=4, twist=50, spin=14, px=3), "f", 16, 60, bend=80), "n", 12, 56, bend=80)
    KV["fat_grab"] = keys((5, fg0), (5, fg1), (2, fg1))
    fk0 = at(nhp=50, nkn=90, lean=-4, py=2, px=4)
    fk1 = leg(at(lean=6, py=-2, px=6), "n", 26, 14, bend=20)
    KV["fat_kick"] = keys((4, fk0), (3, fk1), (5, at(px=4)))
    taim = lambda q: guard(gun(arm(q, "n", 37, 57, z=6, bend=6), 1.0), "f", 8, 58)
    tA = taim(at(px=10, lean=10, twist=20, spin=8, py=-2, head=4))
    tR = gun(arm(dict(tA), "n", 35, 61, z=6, bend=14), 1.0)                 # recoil
    KV["fat_draw"] = keys((0, at(px=4)), (3, holster(at(px=6, lean=8, twist=-8, py=-2))),
                          (3, gun(arm(at(px=8, lean=8, py=-2), "n", 8, 48, bend=60), 1.0)), (5, tA), (4, tA))
    KV["fat_shot"] = keys((0, tA), (1, tR), (3, tA))
    tL = gun(arm(at(px=8, lean=4, head=14, twist=10), "n", 24, 36, z=6, bend=10), 1.0)   # lowered, looking at the body
    tH = holster(at(px=6, lean=2, head=16))
    stand2 = arm(arm(at(px=6, py=2, lean=-2, head=12), "f", 4, 44, bend=20), "n", -2, 42, bend=20)
    KV["fat_win"] = keys((0, tA), (6, tA), (7, tL), (6, tH), (8, stand2), (30, stand2))

    M = F.M
    GUNBOX = (4, 34, 8, 8)      # hitscan: from the muzzle well past a kick's reach, medium-close
    moves = [
        M("jab",       "Y",                 KV["jab"],       9, 0,  6, 0,  3, 3, "JAB"),
        M("cross",     "X jab>X",           KV["cross"],     6, 0, 12, 0, -2, 4, "CROSS"),
        M("elbow",     "fX",                KV["elbow"],     5, 0, 13, 0, -4, 5, "ELBOW STRIKE"),
        M("knee",      "B",                 KV["knee"],      11, 1, 11, 0, -2, 3, "CLINCH KNEE"),
        M("lowkick",   "dB cross>B",        KV["lowkick"],   15, 2, 8, 0, -2, 2, "LOW KICK"),
        M("bodykick",  "A",                 KV["bodykick"],  12, 1, 13, 0, -6, 3, "BODY KICK"),
        M("headkick",  "fA",                KV["headkick"],  12, 0, 16, 1, -10, 4, "HEAD KICK"),
        M("sweep",     "dA",                KV["sweep"],     15, 2, 10, 3, -12, 2, "FOOT SWEEP"),
        M("throw",     "L",                 KV["throw"],     6, 9, 22, 1, 0, 0, "HIP THROW"),
        M("anklelock", "dL",                KV["anklelock"], 9, 9, 20, 3, 0, 0, "ANKLE LOCK"),
        M("jelbow",    "jY jX",             KV["jelbow"],    5, 1, 13, 0, 0, 0, "AIR ELBOW"),
        M("jknee",     "jB jA",             KV["jknee"],     11, 1, 15, 0, 0, 0, "FLYING KNEE"),
        # the sidearm: punch damage, scaled in combos like everything else
        M("quick",     "bY cross>Y",        KV["quick"],     19, 1, 8, 0, -4, 0, "QUICK DRAW", box=GUNBOX, shot=True),
        M("lowdraw",   "dY",                KV["lowdraw"],   19, 2, 8, 0, -6, 0, "LOW DRAW", box=GUNBOX, shot=True),
        M("redwolf",   "quick>X",           KV["redwolf"],   9, 1, 16, 3, -10, 8, "RED WOLF", box=(14, 12, 18, 10)),
        # the combo grammar: auto-doubles (a plain button after an opener or a linker)
        M("ad_y",      "aY",                KV["dtap"],      19, 1, 5, 0, -2, 2, "DOUBLE TAP", box=GUNBOX, shot=True,
          kind=F.KIND_AUTO, hits=[2, 4]),
        F.AD("X", KV["cross"],    6, 0, 6, "DOUBLE CROSS"),
        F.AD("B", KV["knee"],     11, 1, 6, "DOUBLE KNEE"),
        F.AD("A", KV["bodykick"], 12, 1, 6, "DOUBLE KICK"),
        # linkers: three hits each
        M("burst",     "bX",                KV["burst"],     19, 1, 5, 0, -2, 5, "TRIPLE BURST", box=GUNBOX, shot=True,
          kind=F.KIND_LINK, hits=[1, 3, 5], levels=[2, 1, 0]),
        M("knees",     "bB",                KV["knees"],     11, 1, 5, 0, -2, 3, "KNEE BARRAGE", kind=F.KIND_LINK, hits=[1, 3, 5]),
        # the Fatality's pieces: no input, the script plays them
        M("fat_grab",  "", KV["fat_grab"],  9, 9, 0, 0, 0, 0, "-"),
        M("fat_kick",  "", KV["fat_kick"],  12, 9, 0, 0, 0, 0, "-"),
        M("fat_draw",  "", KV["fat_draw"],  19, 9, 0, 0, 0, 0, "-"),
        M("fat_shot",  "", KV["fat_shot"],  19, 0, 0, 0, 0, 0, "-"),
        M("fat_win",   "", KV["fat_win"],   6, 9, 0, 0, 0, 0, "-"),
    ]
    return A, moves, KV

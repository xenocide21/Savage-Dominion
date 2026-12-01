#!/usr/bin/env python3
"""MIN-JAE PARK, The Last Lesson: Taekwondo and Korean Gumdo (sculpt.py standard).

Written like anim_nalin.py: poses are changes from his stance; strikes place the hand,
foot or sword by target, x forward from the pelvis and y up from the floor.  An opponent
at exchange distance has the chin near (31, 68), ribs near (29, 50), knee near (30, 20).

His legs: the FAR leg is the front (lead) leg, the NEAR leg the rear one; the lead hand is
the far arm, the rear hand the near arm.  Turning positive (spin +) brings the rear hip
through (roundhouses); turning negative turns his back to the opponent (back kick,
spinning hook kick).

The sword lives on joints 18-19 (fighters.gun_joints, "sheath"): pose key "gun" 0 is in the
scabbard on the near hip, 1 in the rear (near) hand, the blade along the forearm.  Every
sword move draws it by animation (the hand goes to the hilt with gun 0 and comes away with
gun 1) and puts it back the same way.  The kicks are his game; the sword adds reach.
"""
import math


def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "MIN-JAE"][0]
    S = ch["stance"]
    J0 = F.fk(ch, S)
    FARM = ch["body"]["farm"]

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

    def gun(q, g):
        q = dict(q); q["gun"] = g; return q

    def gd(q):
        """the Taekwondo guard wherever the body is: lead hand loose at chest height, rear
        hand covering the body"""
        dx = q["px"] - S["px"]; dy = q["py"] - S["py"]
        q = arm(q, "f", 21 + dx, 62 + dy, bend=95, elbow=(14 + dx, 54 + dy))
        return arm(q, "n", 9 + dx, 55 + dy, z=9, bend=100, elbow=(2 + dx, 50 + dy))

    def hilt(q):
        """the rear hand on the sword's grip in the scabbard (gun 0)"""
        q = gun(q, 0.0)
        J = F.fk(ch, q); g0, g1 = J[18], J[19]
        d = [g1[i] - g0[i] for i in range(3)]; L = math.sqrt(sum(c * c for c in d)) or 1.0
        t = [g0[i] - d[i] / L * 2.2 for i in range(3)]
        return gun(arm(q, "n", t[0], t[1], z=t[2], bend=60), 0.0)

    def blade(q, hx, hy, ang, z=8):
        """the sword in the rear hand at (hx, hy), the blade pointing `ang` degrees (0 =
        straight at the opponent, 90 = straight up)"""
        a = math.radians(ang)
        q = arm(q, "n", hx, hy, z=z, elbow=(hx - math.cos(a) * FARM, hy - math.sin(a) * FARM))
        return gun(q, 1.0)

    def lg(q):
        """lead hand back in the guard only"""
        dx = q["px"] - S["px"]; dy = q["py"] - S["py"]
        return arm(q, "f", 20 + dx, 62 + dy, bend=95, elbow=(14 + dx, 54 + dy))

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]

    # ------------------------------------------------------------ rhythm and movement
    A = {}
    # the Taekwondo bounce: light on the balls of the feet, a steady rhythm
    b0 = gd(at(py=1.6, lean=-1, fhp=3, fkn=-3, nhp=-2, nkn=-2))
    b1 = gd(at(py=-1.0, lean=1, fhp=-1, fkn=5, nkn=4))
    A["idle"] = keys((7, b0), (7, b1))
    A["walkf"] = keys((4, gd(at(px=2.8, py=0.4, fhp=14, fkn=16, nhp=-6, nkn=8))), (4, gd(at(px=0.8, py=1.0, fhp=4, fkn=4))))
    A["walkb"] = keys((4, gd(at(px=-2.6, py=0.4, nhp=-18, nkn=10, fhp=4))), (4, gd(at(px=-0.4, py=1.0))))
    A["sidestep"] = keys((4, gd(at(py=-3, pz=6))), (4, gd(at(py=-1))))
    cr = gd(at(py=-13, lean=16, head=-2, nhp=42, nkn=78, fhp=56, fkn=86, fan=-20))
    A["crouch"] = keys((1, cr))
    # block: the lead forearm up across the head, the rear across the body (makgi)
    g = at(lean=4, head=-6, twist=6)
    g = arm(g, "f", 18, 74, bend=140, elbow=(16, 60))
    g = arm(g, "n", 14, 56, z=8, bend=130, elbow=(6, 52))
    A["guard"] = keys((1, g))
    cg = dict(cr, lean=S["lean"] + 20)
    cg = arm(arm(cg, "f", 16, 56, bend=140), "n", 12, 50, z=8, bend=130)
    A["cguard"] = keys((1, cg))
    A["hit"] = keys((3, at(lean=-18, head=-22, twist=-10, px=-3, fsh=-30, nsh=-20)), (8, gd(at(lean=-6, head=-4, px=-2))))
    A["hitlow"] = keys((3, at(py=-5, lean=20, head=8, px=-2, fsh=-20, nsh=-20, fhp=-10, fkn=16)), (8, gd(at(py=-2, lean=6))))
    A["fall"] = keys((6, at(py=-12, lean=-55, spin=20, head=-10, px=-8, nsh=80, nel=-40, fsh=40, fel=-30, nhp=50, fhp=30)),
                     (8, at(py=-30, lean=-92, spin=38, head=-4, px=-16, nsh=110, nel=-50, fsh=80, fel=-40, nhp=70, nkn=40, fhp=80, fkn=10)))
    down = at(py=-34, lean=-94, spin=38, head=6, px=-16, nsh=120, nel=-60, fsh=90, fel=-60, nhp=78, nkn=34, fhp=86, fkn=12, nan=-20, fan=-50)
    A["down"] = keys((1, down))
    A["ko"] = keys((1, dict(down, head=S["head"] + 14, nsh=S["nsh"] + 140, fsh=S["fsh"] + 90)))
    # kip-up: he rolls back onto his shoulders and springs up onto his feet
    A["getup"] = keys((0, down), (7, at(py=-26, lean=-60, spin=18, px=-10, nsh=60, fsh=40, nhp=110, nkn=60, fhp=100, fkn=50)),
                      (8, at(py=-6, lean=10, px=-4, nhp=40, nkn=60, fhp=30, fkn=50)), (5, gd(at())))
    A["launched"] = keys((6, at(lean=-40, head=-22, spin=10, nsh=70, nel=-30, fsh=40, fel=-40, nhp=30, nkn=40, fhp=40, fkn=60)),
                         (10, at(lean=-75, head=-10, spin=30, nsh=100, nel=-40, fsh=70, fel=-40, nhp=50, nkn=30, fhp=60, fkn=50)))
    A["thrown"] = keys((8, at(py=10, lean=-60, spin=20, nsh=110, fsh=80, nhp=40, fhp=20, nkn=30, fkn=40)),
                       (8, at(py=0, lean=-92, spin=38, nsh=130, fsh=100, nhp=70, fhp=70, nkn=20, fkn=20)))
    # win: feet together, hands at the belt, the small formal bow (gyeongrye), then back up
    st0 = at(py=1, lean=-2, head=2, twist=4, spin=10, nhp=4, nkn=-10, fhp=-14, fkn=-18)
    st0 = arm(arm(st0, "f", 6, 46, bend=40), "n", 4, 46, z=6, bend=40)
    st1 = dict(st0, lean=st0["lean"] + 26, head=st0["head"] + 10)
    st1 = arm(arm(st1, "f", 10, 42, bend=40), "n", 8, 42, z=6, bend=40)
    A["win"] = keys((0, gd(at())), (10, st0), (12, st0), (10, st1), (22, st1), (10, st0), (60, st0))
    A["jump"] = keys((2, gd(at(py=-8, lean=10, nhp=30, nkn=50, fhp=50, fkn=70))),
                     (5, gd(at(py=4, lean=6, nhp=50, nkn=100, fhp=70, fkn=110, nan=30, fan=30))))
    A["dashf"] = keys((3, gd(at(py=-2, lean=14, px=6, fhp=30, fkn=26, nhp=-30, nkn=20))), (5, gd(at(py=-1, lean=6))))
    A["dashb"] = keys((3, gd(at(py=3, lean=-6, px=-6, nhp=-30, nkn=10, fhp=10, fkn=20))), (5, gd(at(py=-1, lean=2))))
    A["dizzy"] = keys((12, at(py=-6, lean=-8, head=22, twist=14, fsh=-50, fel=-20, nsh=-10, nel=-50, nkn=24, fkn=14, px=-2)),
                      (12, at(py=-3, lean=2, head=12, twist=-10, fsh=-60, fel=-10, nsh=-20, nel=-40, nkn=14, fkn=28, px=1)),
                      (10, at(py=-2, fsh=-40, nsh=-10)))

    # ------------------------------------------------------------ hands
    KV = {}
    # JAB: the lead fist straight out
    j1 = arm(at(lean=6, twist=-8, px=2), "f", 35, 70, bend=4)
    KV["jab"] = keys((2, gd(at(twist=4))), (2, j1), (5, gd(at())))
    # REVERSE PUNCH (baro jireugi): the rear fist driven out from the hip, the hips square up
    c1 = arm(at(lean=8, twist=36, spin=12, px=4), "n", 37, 62, z=4, bend=4)
    c1 = arm(c1, "f", 10, 52, bend=120)                          # lead hand pulled back to the hip
    KV["cross"] = keys((3, gd(at(twist=-10))), (3, c1), (8, gd(at())))

    # ------------------------------------------------------------ kicks (the heart of it)
    # FRONT KICK (ap chagi): the lead knee snaps up and the ball of the foot spears the stomach
    fk0 = lg(ab(at(lean=-4, py=1), fhp=96, fkn=124, fan=-20))
    fk1 = lg(leg(at(lean=-14, px=4, py=2), "f", 42, 50, bend=0))
    KV["frontkick"] = keys((3, fk0), (2, fk1), (2, fk1), (7, gd(at())))
    # ROUNDHOUSE (dollyeo chagi): the rear leg, the support foot turning, the instep into the ribs
    r0 = gd(at(spin=24, twist=12, lean=-2))
    r1 = leg(at(spin=62, twist=24, lean=-18, px=4, py=2), "n", 36, 56, bend=2)
    r1 = arm(arm(r1, "n", -10, 46, bend=20), "f", 18, 70, bend=100)
    KV["roundhouse"] = keys((3, r0), (3, r1), (2, r1), (9, gd(at())))
    # SIDE KICK (yeop chagi): turned fully side-on, the knee chambered across the body and
    # the heel driven straight out at the ribs - his longest kick
    s0 = lg(ab(at(spin=-30, lean=-6, py=1), fhp=100, fkn=128, fhr=10))
    s1 = leg(at(spin=-40, lean=-30, px=6, py=3), "f", 48, 54, bend=0)
    s1 = arm(arm(s1, "f", 10, 66, bend=110), "n", -12, 54, z=6, bend=40)
    KV["sidekick"] = keys((4, s0), (3, s1), (3, s1), (11, gd(at())))
    # AXE KICK (naeryeo chagi): the straight lead leg swung up past the head, then the heel
    # brought straight down onto the opponent's head - his heaviest kick
    a0 = lg(ab(at(spin=34, lean=-22, py=2, px=1), fhp=160, fkn=0, fan=-30))
    a1 = lg(ab(at(spin=34, lean=-8, py=1, px=5), fhp=118, fkn=0, fan=-30))
    a2 = lg(ab(at(spin=30, lean=8, px=6), fhp=84, fkn=4, fan=-20))
    KV["axekick"] = keys((5, gd(at(lean=-4))), (4, a0), (2, a1), (2, a2), (14, gd(at())))
    # BACK KICK (dwit chagi), spinning: he turns his back and drives the rear heel straight back
    # into the body, looking over his shoulder
    bk0 = gd(at(spin=-70, twist=-10, lean=4, head=16))
    bk1 = ab(at(spin=-130, lean=20, px=4, head=30), nhp=-20, nkn=120)
    bk2 = ab(at(spin=-140, lean=30, px=8, head=34), nhp=-98, nkn=0)
    KV["backkick"] = keys((3, bk0), (3, bk1), (3, bk2), (3, bk2), (11, gd(at())))
    # SPINNING HOOK KICK (dwit huryeo chagi): a full turn backwards, the rear leg straight and
    # high, the heel hooking through the head where it passes nearest the opponent
    hk = []
    for sp_, ln_ in ((-110, 4), (-200, -8), (-290, -24), (-370, -18)):
        q_ = ab(at(spin=sp_, lean=ln_, py=2), nhp=96, nkn=6, nhr=20)
        q_.update(nsh=S["nsh"] + 40, nel=40, fsh=S["fsh"] + 10, fel=50)
        hk.append(q_)
    KV["spinhook"] = keys((3, gd(at(spin=-60, lean=4))), (3, hk[0]), (3, hk[1]), (3, hk[2]), (3, hk[3]), (12, gd(at(spin=-360))))
    # LOW KICK: the lead foot cuts the knee
    lk1 = lg(leg(at(lean=-8, px=2), "f", 34, 18, bend=4))
    KV["lowkick"] = keys((3, lg(ab(at(), fhp=50, fkn=80))), (2, lk1), (8, gd(at())))
    # SWEEP: dropped low, the rear leg scythes round at the ankles
    w0 = gd(at(py=-16, lean=20, spin=16, nhp=50, nkn=90, fhp=60, fkn=110))
    w1 = leg(at(py=-20, lean=24, spin=50, twist=10), "n", 34, 4, bend=4)
    KV["sweep"] = keys((3, w0), (3, dict(w1, nan=S["nan"] + 30)), (12, gd(at(py=-2))))
    # air: JUMPING ROUNDHOUSE (twio dollyeo chagi) and a flying side kick
    TUCK = dict(nhp=50, nkn=100, fhp=70, fkn=110, nan=30, fan=30)
    jr = ab(at(spin=50, twist=20, lean=-20, fhp=70, fkn=110, fan=30), nhp=96, nkn=8, nhr=30)
    jr = arm(jr, "n", -10, 52, bend=20)
    KV["jkick"] = keys((2, gd(at(**TUCK))), (3, jr), (3, jr), (10, gd(at(**TUCK))))
    js = ab(at(spin=30, lean=-26, nhp=60, nkn=110, nan=30), fhp=92, fkn=0, fan=-20)
    KV["jside"] = keys((2, gd(at(**TUCK))), (3, js), (3, js), (10, gd(at(**TUCK))))

    # ------------------------------------------------------------ the sword (Gumdo)
    # QUICK DRAW (balgeom): the hand to the hilt, and the draw is the cut - a level cut across
    # the body at chest height - then the blade flicked clean and returned
    qd0 = lg(hilt(at(twist=-14, lean=8, py=-2)))
    qd1 = lg(blade(at(twist=10, lean=10, py=-2, px=2), 16, 54, -10))
    qd2 = lg(blade(at(twist=40, spin=14, lean=12, py=-2, px=6), 32, 60, 6))
    qd3 = lg(blade(at(twist=50, spin=18, lean=10, py=-2, px=6), 26, 64, 40))
    KV["quickdraw"] = keys((3, qd0), (2, qd1), (2, qd2), (3, qd3), (4, lg(hilt(at(twist=-6, lean=6, py=-1)))), (5, gd(at())))
    # RISING CUT (ollyeo begi): from a crouch the blade comes out low and rises through the body
    # and chin - strong vertical coverage, and it lifts them
    rc0 = lg(hilt(at(py=-12, lean=20, twist=-10, nhp=40, nkn=74, fhp=50, fkn=80)))
    rc1 = lg(blade(at(py=-10, lean=14, twist=10, px=2, nhp=36, nkn=66, fhp=46, fkn=72), 22, 36, -30))
    rc2 = lg(blade(at(py=2, lean=-8, twist=30, spin=10, px=5), 26, 66, 60))
    rc3 = lg(blade(at(py=3, lean=-10, twist=30, spin=10, px=5), 16, 82, 88))
    KV["risingcut"] = keys((3, rc0), (2, rc1), (2, rc2), (2, rc3), (4, rc3), (5, lg(hilt(at(py=-2, lean=6)))), (6, gd(at())))
    # CROSSING SLASH (gyocha begi): a long stride in and a heavy diagonal cut from high outside
    # down across the body - real reach, and a real wait afterwards
    cs0 = lg(hilt(at(twist=-16, lean=6)))
    cs1 = lg(blade(at(twist=-24, lean=-6, px=2), 10, 84, 120))
    cs2 = lg(blade(at(twist=30, spin=14, lean=22, px=10, py=-6, fhp=40, fkn=44, nhp=-34, nkn=16), 34, 60, -20))
    cs3 = lg(blade(at(twist=46, spin=18, lean=26, px=10, py=-6, fhp=40, fkn=44, nhp=-34, nkn=16), 26, 40, -60))
    KV["crossslash"] = keys((3, cs0), (4, cs1), (2, cs2), (3, cs3), (8, cs3), (5, lg(hilt(at(px=4, lean=6)))), (6, gd(at())))
    # SWORD COUNTER (bangeo begi): the sword out and up in front of him, waiting; anything that
    # reaches it is knocked aside (MVF_PARRY) and the cut comes straight back down the line
    sc0 = lg(hilt(at(twist=-8, lean=2)))
    sc1 = lg(blade(at(twist=12, lean=-4, px=-1), 5, 72, 84, z=None))
    sc2 = lg(blade(at(twist=34, spin=12, lean=16, px=6), 32, 62, -4))
    KV["counter"] = keys((2, sc0), (2, sc1), (8, sc1), (2, sc2), (4, sc2), (5, lg(hilt(at(lean=4)))), (5, gd(at())))
    # air cut: from the jump the sword drawn and chopped down
    ja0 = lg(blade(at(lean=-6, **TUCK), 6, 86, 110))
    ja1 = lg(blade(at(lean=22, **TUCK), 30, 54, -40))
    KV["jcut"] = keys((2, ja0), (3, ja1), (3, ja1), (9, gd(at(**TUCK))))
    # throw: TRIP THROW: he steps in, takes the collar and reaps the lead leg out (the sword stays sheathed)
    t0 = arm(arm(at(lean=8, px=5), "f", 30, 66, bend=60), "n", 28, 62, z=4, bend=60)
    t1 = arm(arm(ab(at(lean=26, twist=50, spin=30, py=-4), nhp=60, nkn=10), "f", 16, 54, bend=60), "n", 12, 52, bend=60)
    KV["throw"] = keys((4, t0), (16, t1), (12, gd(at())))

    # ------------------------------------------------------------ combos: doubles and linkers
    # GUMDO COMBINATION (linker): a front kick opens them up, the sword comes out on the way down
    # and cuts twice - across and back
    gc1 = lg(hilt(fk1))
    gc2 = lg(blade(at(twist=30, spin=12, lean=14, px=6, py=-2), 32, 60, 0))
    gc3 = lg(blade(at(twist=-10, spin=0, lean=10, px=6, py=-2), 30, 54, 30))
    KV["gumdo"] = keys((3, lg(hilt(fk0))), (2, gc1), (3, gc1), (3, gc2), (3, qd3), (3, gc3), (4, lg(hilt(at(px=2, lean=6)))), (6, gd(at())))
    # DRAGON'S EDGE (linker, his special): a jumping switch kick, a back-spinning heel, and the
    # sword drawn out of the turn in one decisive cut
    de0 = lg(ab(at(py=6, lean=-10, **dict(TUCK, fhp=96, fkn=8)), fhp=96, fkn=8))
    de1 = ab(at(spin=-140, lean=26, px=7, head=32), nhp=-96, nkn=0)
    de2 = lg(blade(at(spin=-360 + 30, twist=40, lean=18, px=10, py=-4), 34, 60, -8))
    KV["dragon"] = keys((3, gd(at(py=-4, lean=6))), (3, de0), (3, gd(at(spin=-100, lean=4))), (3, de1),
                        (3, lg(hilt(at(spin=-300, lean=8)))), (3, de2), (6, de2), (5, lg(hilt(at(px=4, lean=6)))), (6, gd(at())))

    # ------------------------------------------------------------ Fatality: THE LAST LESSON
    # He gives them one last chance.  He steps back, draws, and waits, the sword low at his
    # side.  They gather themselves and charge.  A small flick of the blade knocks the blow
    # aside; a step and one thrust to the throat - and time stands still.  He draws the sword
    # out, they stagger and fall.  He lowers the sword, bows to them, and sheathes it.
    fr0 = lg(hilt(at(px=0, lean=2)))
    fr1 = blade(at(px=-1, lean=0, twist=-4), 14, 52, -50)
    fr1 = arm(fr1, "f", 12, 56, bend=60)
    fr2 = blade(at(px=-2, lean=-2, twist=-6, head=-4, nhp=-10, nkn=8, fhp=10, fkn=12), 8, 46, -60)
    fr2 = arm(fr2, "f", 4, 50, bend=40)
    KV["fat_ready"] = keys((0, gd(at())), (8, fr0), (10, fr1), (12, fr2), (20, fr2))
    # the parry: hardly a movement - the blade flicks up and out, the body stays where it is
    fp1 = arm(blade(at(px=-2, lean=-2, twist=4, head=-4, nhp=-10, nkn=8, fhp=10, fkn=12), 18, 58, 50), "f", 4, 50, bend=40)
    fp2 = arm(blade(at(px=-2, lean=-2, twist=8, head=-4, nhp=-10, nkn=8, fhp=10, fkn=12), 16, 62, 80), "f", 4, 50, bend=40)
    KV["fat_parry"] = keys((0, fr2), (2, fp1), (2, fp2), (6, fp2))
    # the thrust: one step and the arm extends, the point at the throat
    ft1 = blade(at(px=4, lean=10, twist=20, spin=8, py=-2, fhp=30, fkn=30, nhp=-30, nkn=14), 26, 66, 2, z=6)
    ft1 = arm(ft1, "f", 10, 58, bend=80)
    KV["fat_thrust"] = keys((0, fp2), (3, dict(fp2, lean=fp2["lean"] + 4)), (3, ft1), (24, ft1))
    # the withdrawal: deliberately, the sword drawn back out of them
    fw1 = arm(blade(at(px=-2, lean=4, twist=0, py=-1), 10, 60, 0, z=8), "f", 8, 54, bend=60)
    fw2 = arm(blade(at(px=-2, lean=0, twist=-6), 10, 50, -40), "f", 6, 50, bend=50)
    KV["fat_withdraw"] = keys((0, ft1), (8, fw1), (6, fw2), (10, fw2))
    # respect: the blade lowered at his side, he looks down at them, the small bow, and the
    # sword goes home in the scabbard
    fb0 = arm(blade(at(px=-2, lean=6, head=14), 6, 46, -70), "f", 6, 48, bend=40)
    fb1 = arm(blade(at(px=-2, lean=26, head=22), 8, 42, -70), "f", 8, 44, bend=40)
    fb2 = lg(hilt(at(px=0, lean=6, twist=-10)))
    KV["fat_bow"] = keys((0, fw2), (10, fb0), (14, fb0), (10, fb1), (18, fb1), (10, fb0), (8, fb2), (6, fb2))
    stw = arm(arm(gun(at(py=1, lean=-2, head=2, twist=4, spin=10, nhp=4, nkn=-10, fhp=-14, fkn=-18), 0.0), "f", 6, 46, bend=40), "n", 4, 46, z=6, bend=40)
    KV["fat_win"] = keys((0, fb2), (10, stw), (80, stw))

    M = F.M
    BLADE = (16, 12, 9, 9)      # around the blade tip: the length of the blade and a little more
    moves = [
        M("jab",        "Y",                KV["jab"],        9, 0,  6, 0,  3, 3, "JAB"),
        M("cross",      "X jab>X",          KV["cross"],      6, 0, 12, 0, -2, 4, "REVERSE PUNCH"),
        M("frontkick",  "B",                KV["frontkick"],  15, 1, 10, 0, -3, 3, "FRONT KICK"),
        M("roundhouse", "A frontkick>A",    KV["roundhouse"], 12, 1, 14, 0, -5, 3, "ROUNDHOUSE"),
        M("sidekick",   "fB",               KV["sidekick"],   15, 1, 17, 1, -10, 4, "SIDE KICK"),
        M("axekick",    "fA",               KV["axekick"],    15, 0, 22, 1, -12, 3, "AXE KICK"),
        M("backkick",   "bB",               KV["backkick"],   12, 1, 18, 1, -10, 4, "SPINNING BACK KICK"),
        M("spinhook",   "bA",               KV["spinhook"],   12, 0, 20, 1, -14, 3, "SPINNING HOOK KICK"),
        M("lowkick",    "dB",               KV["lowkick"],    15, 2, 8, 0, -2, 2, "LOW CUT KICK"),
        M("sweep",      "dA",               KV["sweep"],      12, 2, 11, 3, -12, 2, "SWEEP"),
        M("throw",      "L",                KV["throw"],      6, 9, 22, 1, 0, 0, "TRIP THROW"),
        M("jcut",       "jY jX",            KV["jcut"],       19, 1, 13, 0, 0, 0, "AIR CUT", box=BLADE, blade=True),
        M("jkick",      "jB",               KV["jkick"],      12, 1, 15, 0, 0, 0, "JUMPING ROUNDHOUSE"),
        M("jside",      "jA",               KV["jside"],      15, 1, 17, 0, 0, 0, "FLYING SIDE KICK"),
        # the sword
        M("quickdraw",  "bY",               KV["quickdraw"],  19, 1, 11, 0, -4, 2, "QUICK DRAW", box=BLADE, blade=True),
        M("risingcut",  "dX",               KV["risingcut"],  19, 1, 14, 2, -12, 3, "RISING CUT", box=BLADE, blade=True),
        M("crossslash", "bX",               KV["crossslash"], 19, 1, 19, 1, -16, 9, "CROSSING SLASH", box=BLADE, blade=True),
        M("counter",    "fX",               KV["counter"],    19, 1, 13, 0, -6, 2, "SWORD COUNTER", box=BLADE, blade=True, parry=True,
          hits=[3]),
        # the combo grammar: auto-doubles (a plain button after an opener or a linker)
        F.AD("Y", KV["jab"],        9, 0, 5, "DOUBLE JAB"),
        F.AD("X", KV["quickdraw"],  19, 1, 6, "DOUBLE CUT", hit=2, box=BLADE, blade=True),
        F.AD("B", KV["frontkick"],  15, 1, 5, "DOUBLE FRONT KICK"),
        F.AD("A", KV["roundhouse"], 12, 1, 6, "DUBAL CHAGI"),
        # linkers: three hits each, kicks and the sword together
        M("gumdo",      "fY",               KV["gumdo"],      15, 1, 6, 0, -2, 4, "GUMDO COMBINATION", box=BLADE, blade=True,
          kind=F.KIND_LINK, hits=[1, 3, 5], joints=[15, 19, 19]),
        M("dragon",     "dY",               KV["dragon"],     15, 1, 7, 0, -4, 6, "DRAGON'S EDGE", box=BLADE, blade=True,
          kind=F.KIND_LINK, hits=[1, 3, 5], levels=[0, 0, 1], joints=[15, 12, 19]),
        # the Fatality's pieces: no input, the script plays them
        M("fat_ready",    "", KV["fat_ready"],    19, 9, 0, 0, 0, 0, "-"),
        M("fat_parry",    "", KV["fat_parry"],    19, 9, 0, 0, 0, 0, "-"),
        M("fat_thrust",   "", KV["fat_thrust"],   19, 0, 0, 0, 0, 0, "-", box=BLADE),
        M("fat_withdraw", "", KV["fat_withdraw"], 19, 9, 0, 0, 0, 0, "-"),
        M("fat_bow",      "", KV["fat_bow"],      19, 9, 0, 0, 0, 0, "-"),
        M("fat_win",      "", KV["fat_win"],      6, 9, 0, 0, 0, 0, "-"),
    ]
    return A, moves, KV

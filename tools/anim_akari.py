#!/usr/bin/env python3
"""AKARI KENJI's animation set: The Iron Lotus, karate and the sai (sculpt.py standard).

Written like anim_nalin.py: poses are changes from her stance; strikes place the fist, sai
or foot by target, x forward from the pelvis and y up from the floor.  Stance: head
(0, 78), chest (1, 66), pelvis (0, 44); lead fist (25, 69), rear fist (6, 63).  An
opponent at exchange distance has the chin near (31, 68), ribs near (29, 50), thigh near
(29, 26); a kneeling one has the face near (32, 54), the collarbones near (30, 48).

Her legs: the FAR leg is the front one, the NEAR leg the rear one.  Her lead hand is the
far arm, the rear hand the near arm.  Twisting positive drives the rear hip through,
which is where her reverse punches and rear kicks get their power.

THE SAI  One in each fist, always (fighters.gun_joints "twin": joint 18 the rear sai's
    tip, 19 the lead one's).  "gunrot" (rear) and "gunrot2" (lead) are each hand's grip,
    the blade's angle from the forearm: 0 held forward, out past the knuckles, for the
    thrusts; 180 reversed, lying back along the forearm, for the blocks and for the
    punches (the fist and the steel along the arm strike together).  Her kamae holds the
    rear sai reversed and points the lead one at the opponent's eyes; the grips flip
    between keys, as a sai does in the hand.
KARATE  Upright, planted and exact: every punch chambers, the other fist pulls back to
    the hip (hikite) as it lands, and the hip turns behind it; kicks chamber the knee
    first and snap back.  No spinning for its own sake.  The Iron Lotus Counter is a real
    parry (fighters MVF_PARRY, as Min-jae's sword counter): crossed sai catch the blow and
    the rear sai comes straight back down the line.  She hits harder into openings
    (engine punishTab): anyone still recovering from an attack takes +40%.
"""
import math

FWD, REV = 0.0, 180.0           # the sai's grips (gunrot / gunrot2)

def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "AKARI"][0]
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

    def sai(q, n=None, f=None):
        """the grips: n the rear sai, f the lead one (FWD / REV / any angle)"""
        q = dict(q)
        if n is not None: q["gunrot"] = float(n)
        if f is not None: q["gunrot2"] = float(f)
        return q

    def hg(q, n=170.0, f=-12.0):
        """her kamae wherever the body is: the lead sai out at the eyes, the rear fist
        guarding the solar plexus with its sai reversed along the forearm"""
        dx = q["px"] - S["px"]; dy = q["py"] - S["py"]
        q = arm(q, "f", 25 + dx, 69 + dy, bend=70, elbow=(17 + dx, 62 + dy))
        q = arm(q, "n", 7 + dx, 62 + dy, z=10, bend=112, elbow=(3 + dx, 54 + dy))
        return sai(q, n, f)

    def hikite(q, side, dz=0.0):
        """the other fist pulled back to the hip as a punch lands: power from the pull"""
        dx = q["px"] - S["px"]; dy = q["py"] - S["py"]
        return arm(q, side, -4 + dx, 48 + dy, z=(6 if side == "n" else -6) + dz, bend=110)

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]
    ST = hg(at())

    # ------------------------------------------------------------ stance, movement, reactions
    A = {}
    # breathing in kamae: barely a movement; the lead sai stays on the line
    A["idle"] = keys((18, hg(at(py=-0.6, lean=0.6))), (18, hg(at(py=0.4, lean=-0.4))))
    # the shuffle: the lead foot slides, the rear foot follows; nothing crosses
    A["walkf"] = keys((5, hg(at(px=3.0, py=-0.4, fhp=10, fkn=14, nhp=-8, nkn=10))), (5, hg(at(px=1.0, py=0.4, fhp=2, fkn=4, nhp=-18, nkn=16))))
    A["walkb"] = keys((6, hg(at(px=-3.0, py=-0.4, nhp=-24, nkn=16, fhp=12))), (6, hg(at(px=-1.0, py=0.4, nhp=-12, nkn=8, fhp=6))))
    A["sidestep"] = keys((4, hg(at(py=-3, pz=6))), (4, hg(at(py=-1))))
    # crouch: kiba-dachi low, the sai crossed low in front (gedan juji)
    cr = at(py=-13, lean=10, head=-2, nhp=40, nkn=76, fhp=54, fkn=84, fan=-16)
    cr = sai(arm(arm(cr, "f", 20, 42, bend=60), "n", 16, 40, z=8, bend=70), FWD, FWD)
    A["crouch"] = keys((1, cr))
    # the high guard: both sai reversed, forearms up, the blades a wall along them
    g = at(lean=2, head=-6, twist=4)
    g = arm(g, "f", 18, 78, bend=140, elbow=(18, 60))
    g = arm(g, "n", 14, 76, z=8, bend=140, elbow=(14, 58))
    A["guard"] = keys((1, sai(g, REV, REV)))
    cg = at(py=-13, lean=14, head=-4, nhp=40, nkn=76, fhp=54, fkn=84, fan=-16)
    cg = arm(arm(cg, "f", 18, 56, bend=140, elbow=(18, 40)), "n", 14, 54, z=8, bend=140, elbow=(14, 38))
    A["cguard"] = keys((1, sai(cg, REV, REV)))
    A["hit"] = keys((3, sai(at(lean=-16, head=-22, twist=-10, px=-3, fsh=-30, nsh=-16), REV, REV)), (8, hg(at(lean=-6, head=-4, px=-2))))
    A["hitlow"] = keys((3, sai(at(py=-5, lean=20, head=8, px=-2, fsh=-20, nsh=-20, fhp=-10, fkn=16), REV, REV)), (8, hg(at(py=-2, lean=6))))
    A["fall"] = keys((6, sai(at(py=-12, lean=-55, spin=20, head=-10, px=-8, nsh=80, nel=-40, fsh=40, fel=-30, nhp=50, fhp=30), REV, REV)),
                     (8, sai(at(py=-30, lean=-92, spin=38, head=-4, px=-16, nsh=110, nel=-50, fsh=80, fel=-40, nhp=70, nkn=40, fhp=80, fkn=10), REV, REV)))
    down = sai(at(py=-34, lean=-94, spin=38, head=6, px=-16, nsh=120, nel=-60, fsh=90, fel=-60, nhp=78, nkn=34, fhp=86, fkn=12, nan=-20, fan=-50), REV, REV)
    A["down"] = keys((1, down))
    A["ko"] = keys((1, dict(down, head=S["head"] + 14, nsh=S["nsh"] + 140, fsh=S["fsh"] + 90)))
    A["getup"] = keys((0, down), (7, sai(at(py=-24, lean=-24, spin=18, px=-10, nsh=30, fsh=-10, nhp=70, nkn=100, fhp=30, fkn=70), REV, REV)),
                      (8, sai(at(py=-8, lean=14, px=-4, nhp=40, nkn=60, fhp=30, fkn=50), REV, REV)), (5, hg(at())))
    A["launched"] = keys((6, sai(at(lean=-40, head=-22, spin=10, nsh=70, nel=-30, fsh=40, fel=-40, nhp=30, nkn=40, fhp=40, fkn=60), REV, REV)),
                         (10, sai(at(lean=-75, head=-10, spin=30, nsh=100, nel=-40, fsh=70, fel=-40, nhp=50, nkn=30, fhp=60, fkn=50), REV, REV)))
    A["thrown"] = keys((8, sai(at(py=10, lean=-60, spin=20, nsh=110, fsh=80, nhp=40, fhp=20, nkn=30, fkn=40), REV, REV)),
                       (8, sai(at(py=0, lean=-92, spin=38, nsh=130, fsh=100, nhp=70, fhp=70, nkn=20, fkn=20), REV, REV)))
    # win: she draws her feet together, both sai reversed along the forearms at her sides,
    # and bows (rei); then the sai turn forward and she settles back into kamae
    musubi = dict(nhp=2, nkn=2, fhp=2, fkn=2, nhr=0, fhr=0, nan=0, fan=0)
    w0 = sai(arm(arm(ab(at(py=3, lean=-2, head=2, twist=4, spin=-6), **musubi), "f", 4, 46, z=-8, bend=10), "n", -2, 46, z=10, bend=10), REV, REV)
    w1 = sai(arm(arm(ab(at(py=2, lean=26, head=10, twist=4, spin=-6), **musubi), "f", 8, 44, z=-8, bend=10), "n", 4, 44, z=10, bend=10), REV, REV)
    A["win"] = keys((0, ST), (10, w0), (14, w0), (10, w1), (22, w1), (10, w0), (16, w0), (10, ST), (50, ST))
    A["jump"] = keys((2, hg(at(py=-8, lean=10, nhp=30, nkn=50, fhp=50, fkn=70))),
                     (5, hg(at(py=4, lean=4, nhp=50, nkn=100, fhp=70, fkn=110, nan=30, fan=30))))
    A["dashf"] = keys((3, hg(at(py=-3, lean=12, px=5, fhp=30, fkn=30, nhp=-30, nkn=24))), (5, hg(at(py=-1, lean=4))))
    # her evasion: a sharp step straight back out of range, guard up
    A["dashb"] = keys((3, sai(hg(at(py=-2, lean=-8, px=-6, nhp=-34, nkn=20, fhp=10, fkn=24)), REV, REV)), (5, hg(at(py=-1, lean=-2))))
    A["dizzy"] = keys((12, at(py=-6, lean=-8, head=22, twist=14, fsh=-50, fel=-20, nsh=-10, nel=-50, nkn=24, fkn=14, px=-2)),
                      (12, at(py=-3, lean=2, head=12, twist=-10, fsh=-60, fel=-10, nsh=-20, nel=-40, nkn=14, fkn=28, px=1)),
                      (10, at(py=-2, fsh=-40, nsh=-10)))

    # ------------------------------------------------------------ punches and sai
    KV = {}
    # KIZAMI: the lead sai darts straight out at the face and straight back
    kz1 = sai(arm(at(lean=6, twist=-8, px=3, fhp=6), "f", 34, 72, bend=4), 170, -4)
    KV["jab"] = keys((2, hg(at(twist=4))), (2, kz1), (6, ST))
    # GYAKU-ZUKI: the reverse punch.  The rear fist chambers at the hip, the hip snaps
    # round and the fist drives out, sai reversed along the forearm; the lead fist pulls
    # back to the hip as it lands
    gz0 = sai(hikite(arm(at(twist=-14, lean=2), "n", -2, 50, z=8, bend=120), "f"), REV, REV)
    gz1 = sai(hikite(arm(at(lean=6, twist=34, spin=10, px=4, fhp=8), "n", 36, 66, z=4, bend=4), "f", dz=-2), REV, REV)
    KV["reverse"] = keys((3, gz0), (3, gz1), (3, gz1), (7, ST))
    # BODY PUNCH: short, the lead fist hooking up under the ribs, the hip behind it
    bp0 = sai(arm(at(py=-4, lean=12, twist=-12), "f", 12, 54, bend=90), 170, REV)
    bp1 = sai(hikite(arm(at(py=-6, lean=16, twist=-30, px=4), "f", 28, 52, bend=40, elbow=(18, 48)), "n"), REV, REV)
    KV["bodypunch"] = keys((2, bp0), (3, bp1), (8, ST))
    # TETSUKEN (Iron Fist): one long sliding step into a deep stance and the reverse punch
    # with everything behind it - the hip all the way round, the lead fist ripped back
    tk0 = sai(hikite(arm(at(py=-4, twist=-20, lean=0), "n", -4, 48, z=8, bend=120), "f"), REV, REV)
    tk1 = sai(hikite(arm(at(py=-7, lean=8, twist=44, spin=14, px=9, fhp=26, fkn=26, nhp=-30, nkn=6), "n", 44, 64, z=4, bend=0), "f", dz=-2), REV, REV)
    KV["tetsuken"] = keys((5, tk0), (3, tk1), (5, tk1), (10, ST))
    # AGE-ZUKI: the rising punch, rear fist up under the chin from a dip; launches
    az0 = sai(at(py=-10, lean=14, twist=-10), REV, REV)
    az0 = hikite(arm(az0, "n", 2, 46, z=8, bend=120), "f")
    az1 = sai(hikite(arm(at(py=2, lean=-6, twist=24, px=4), "n", 28, 86, bend=40, elbow=(20, 70)), "f"), REV, REV)
    KV["rising"] = keys((4, az0), (3, az1), (3, az1), (12, ST))
    # crouching body strike: from kiba-dachi, the lead sai thrust low into the stomach
    cb1 = sai(arm(at(py=-13, lean=14, head=-2, nhp=40, nkn=76, fhp=54, fkn=84, fan=-16, px=3), "f", 36, 42, bend=4), REV, -6)
    cb1 = arm(cb1, "n", 10, 40, z=8, bend=100)
    KV["crouchstrike"] = keys((2, cr), (3, cb1), (8, cr))

    # ------------------------------------------------------------ kicks
    # MAE GERI: the rear knee chambers high, the foot snaps out into the stomach and back
    mg0 = hg(ab(at(lean=-2, py=1), nhp=96, nkn=124, nan=20))
    mg1 = hg(leg(at(lean=-12, px=2, py=1), "n", 40, 50, bend=0))
    KV["frontkick"] = keys((3, mg0), (2, mg1), (3, mg0), (6, ST))
    # MAWASHI GERI: the rear roundhouse to the head, the hip turned over, the knee chambered
    # sideways first
    mw0 = hg(ab(at(spin=30, twist=14, lean=-4, py=1), nhp=86, nkn=120, nhr=40))
    mw1 = hg(leg(at(spin=60, twist=24, lean=-24, px=2, py=3), "n", 31, 72, bend=4))
    KV["roundhouse"] = keys((4, mw0), (3, mw1), (2, mw1), (3, mw0), (7, ST))
    # YOKO GERI KEKOMI: the lead side thrust kick, heel first, the body turned side-on
    yk0 = hg(ab(at(twist=-30, spin=-30, lean=-4, py=1), fhp=88, fkn=124, fhr=10))
    yk1 = hg(leg(at(twist=-40, spin=-40, lean=-22, px=4, py=2), "f", 44, 52, bend=0))
    KV["sidekick"] = keys((4, yk0), (3, yk1), (3, yk1), (3, yk0), (8, ST))
    # NAMI GERI (Breaking Wave): the side kick driven through on a long sliding skip - the
    # rear foot slides up behind the lead and the whole body goes in behind the heel
    nm0 = hg(at(px=8, py=-2, twist=-30, spin=-30, lean=-2, nhp=6, nkn=20))
    nm1 = hg(ab(at(px=12, twist=-34, spin=-34, lean=-6, py=1), fhp=90, fkn=124, fhr=10))
    nm2 = hg(leg(at(px=18, twist=-44, spin=-44, lean=-26, py=2), "f", 52, 54, bend=0))
    KV["namigeri"] = keys((4, nm0), (3, nm1), (3, nm2), (4, nm2), (4, nm1), (9, ST))
    # URA MAWASHI GERI: the lead hook kick - the leg swings out past the head and the heel
    # whips back across the jaw
    um0 = hg(ab(at(twist=-24, spin=-20, lean=-6, py=1), fhp=90, fkn=110, fhr=30))
    um1 = hg(leg(at(twist=-34, spin=-30, lean=-26, py=2, px=2), "f", 40, 76, bend=4))
    um2 = hg(leg(at(twist=-30, spin=-26, lean=-24, py=2, px=2), "f", 26, 74, bend=50))
    KV["hookkick"] = keys((4, um0), (3, um1), (2, um2), (3, um0), (8, ST))
    # LOTUS RISING KICK: the rear leg swung straight up past her own face, the anti-air
    lr0 = hg(at(py=-4, lean=6, nhp=-10, nkn=20))
    lr1 = hg(leg(at(lean=-26, py=3, px=1, fkn=10), "n", 18, 108, bend=0))
    lr2 = hg(leg(at(lean=-14, py=2, px=1), "n", 28, 88, bend=4))
    KV["lotuskick"] = keys((3, lr0), (3, lr1), (3, lr2), (3, lr2), (11, ST))
    # GEDAN GERI: the low rear kick into the shin from the crouch
    gk1 = leg(at(py=-10, lean=10, px=3, fhp=50, fkn=80, fan=-16), "n", 34, 8, bend=4)
    gk1 = arm(arm(gk1, "f", 20, 46, bend=60), "n", 12, 42, z=8, bend=80)
    KV["lowkick"] = keys((3, cr), (2, sai(gk1, FWD, FWD)), (7, cr))
    # FALLING PETAL SWEEP: she drops onto the lead leg and the rear leg scythes along the
    # floor through their ankles - a quarter turn, no more
    fp0 = sai(at(py=-20, lean=18, fhp=70, fkn=110, nhp=30, nkn=60, fan=-20, twist=10), FWD, FWD)
    fp0 = arm(arm(fp0, "f", 16, 30, bend=40), "n", 8, 28, z=8, bend=50)
    fp1 = sai(leg(at(py=-22, lean=22, spin=34, twist=16, fhp=72, fkn=116, fan=-20, px=2), "n", 34, 4, bend=0), FWD, FWD)
    fp1 = arm(arm(fp1, "f", 14, 28, bend=40), "n", 4, 26, z=8, bend=50)
    KV["sweep"] = keys((3, fp0), (3, fp1), (3, fp1), (10, ST))

    # ------------------------------------------------------------ the counter and the linkers
    # IRON LOTUS COUNTER: the sai crossed reversed in front of her face (juji uke), waiting.
    # Whatever reaches them is caught in the prongs and turned aside (MVF_PARRY); the rear
    # sai flips forward and drives straight back down the line into the throat
    il0 = sai(hg(at(twist=-6)), REV, REV)
    il1 = arm(at(lean=-2, twist=6, px=-1, head=-6), "f", 20, 74, bend=120, elbow=(20, 58))
    il1 = sai(arm(il1, "n", 18, 76, z=10, bend=120, elbow=(14, 58)), REV, REV)
    il2 = sai(hikite(arm(at(lean=8, twist=34, spin=12, px=6, fhp=10), "n", 34, 68, z=4, bend=4), "f"), FWD, REV)
    KV["counter"] = keys((2, il0), (2, il1), (10, il1), (2, il2), (4, il2), (5, sai(il1, FWD, REV)), (5, ST))
    # DRAGON GATE (Ryu Mon): the lead sai to the face, the reverse punch into the body, and
    # the rear roundhouse through the head - one line, three levels, no wasted motion
    dg1 = kz1
    dg3 = sai(hikite(arm(at(py=-5, lean=14, twist=34, spin=10, px=5, fhp=10), "n", 34, 52, z=4, bend=4), "f"), REV, REV)
    dg5 = mw1
    KV["dragongate"] = keys((2, hg(at(twist=4))), (2, dg1), (3, gz0), (2, dg3), (4, mw0), (3, dg5), (10, ST))
    # TWIN FANGS: the sai turn forward and stab, rear, lead, rear, each fist driving out as
    # the other pulls back
    tf_n = sai(hikite(arm(at(lean=6, twist=30, spin=8, px=4, fhp=8), "n", 36, 64, z=4, bend=4), "f"), FWD, FWD)
    tf_f = sai(hikite(arm(at(lean=6, twist=-10, px=4, fhp=8), "f", 38, 62, bend=4), "n"), FWD, FWD)
    tf_c = sai(hg(at(twist=8)), FWD, FWD)
    KV["fangs"] = keys((2, tf_c), (2, tf_n), (2, tf_c), (2, tf_f), (2, tf_c), (3, tf_n), (9, ST))

    # ------------------------------------------------------------ air
    TUCK = dict(nhp=50, nkn=100, fhp=70, fkn=110, nan=30, fan=30)
    # FALLING STAR: both sai reversed, the rear fist hammered down on the collarbone
    fs0 = sai(arm(at(lean=-6, **TUCK), "n", 2, 92, z=8, bend=70), REV, REV)
    fs1 = sai(arm(at(lean=20, **TUCK), "n", 26, 56, z=6, bend=20), REV, REV)
    KV["fallingstar"] = keys((2, hg(at(**TUCK))), (3, fs0), (3, fs1), (8, hg(at(**TUCK))))
    # TOBI MAE GERI: the jumping front kick, the rear foot driven out at the face
    jf1 = hg(leg(at(lean=-12, fhp=60, fkn=110, fan=30), "n", 36, 58, bend=0))
    KV["jfront"] = keys((3, hg(at(**TUCK))), (3, jf1), (3, jf1), (8, hg(at(**TUCK))))
    # TOBI MAWASHI GERI: the jumping roundhouse
    jr1 = hg(leg(at(spin=50, twist=20, lean=-20, fhp=60, fkn=110, fan=30), "n", 32, 66, bend=4))
    KV["jround"] = keys((3, hg(at(**TUCK))), (3, jr1), (3, jr1), (8, hg(at(**TUCK))))

    # ------------------------------------------------------------ the grapple: SAI TRAP
    # The lead sai's prongs catch the wrist and twist it; she steps in behind their lead
    # leg, the rear palm on the chest, and reaps it (kosoto gari); they go down flat on their
    # back and the reverse punch follows them down into the face.
    def rot(q, th):
        q = dict(q)
        q["lean"] = q.get("lean", 0) + th
        for k in ("nhp", "fhp", "nsh", "fsh"): q[k] = q.get(k, 0) - th
        return q
    VB = dict(lean=0, head=0, twist=0, spin=-4, px=0, py=0, pz=0, nsh=10, nsr=10, nel=30, fsh=-8, fsr=10, fel=30,
              nhp=0, nhr=0, nkn=12, fhp=4, fhr=0, fkn=14, nan=0, fan=0)
    def V(**kw):
        q = dict(VB); q.update(kw); return q
    st0 = sai(arm(at(lean=4, px=2), "f", 32, 66, bend=30), 170, REV)
    st1 = sai(arm(arm(at(lean=8, twist=-24, px=6), "f", 16, 58, bend=80), "n", 30, 62, z=8, bend=40), REV, REV)
    st2 = sai(arm(arm(leg(at(lean=18, twist=-20, px=8, fhp=10, fkn=14), "n", 34, 8, bend=0), "f", 18, 54, bend=80), "n", 34, 56, z=8, bend=20), REV, REV)
    st3 = sai(arm(arm(at(lean=30, py=-10, px=8, nhp=30, nkn=60, fhp=50, fkn=70), "f", 22, 40, bend=60), "n", 30, 44, z=8, bend=40), REV, REV)
    st4 = sai(hikite(arm(at(lean=40, py=-20, px=10, nhp=50, nkn=100, fhp=70, fkn=110, twist=20), "n", 40, 12, z=6, bend=4), "f"), REV, REV)
    KV["throw"] = keys((4, st0), (6, st1), (5, st2), (6, st3), (4, st4), (6, st4), (12, ST))
    HAND = (9,)
    v_st = [
        (V(lean=14, head=10, nsh=60, nel=10, fsh=10, nkn=20, fkn=24, twist=-10), ("j", 1, HAND, 10, -8)),
        (V(lean=-20, head=-24, nsh=70, nel=20, fsh=60, fel=40, nhp=40, nkn=10, fkn=20), ("j", 1, HAND, 12, -6)),
        (rot(V(head=-20, nsh=110, nel=30, fsh=130, fel=30, nkn=10, fkn=40, nhp=30), -70), ("floor", 40)),
        (rot(V(head=-10, nsh=150, nel=30, fsh=160, fel=30, nkn=20, fkn=30), -94), ("floor", 40)),
        ("down", ("floor", 40)),
        ("down", ("floor", 40)),
    ]

    # ------------------------------------------------------------ Fatality: FINAL JUDGMENT
    # She lets the beaten fighter rise and gives them one last attack.  The crossed sai catch
    # it and turn it aside; the Iron Fist into the solar plexus folds them; the roundhouse
    # drops them to their knees.  Both sai turn point-down in her raised fists - and come
    # down together, into the hollows above the collarbones.  She draws them out, flicks the
    # blood from the steel and bows.
    fr = sai(hg(at(px=-2, lean=-2, head=-2)), REV, REV)
    KV["fat_ready"] = keys((10, fr), (24, fr))
    fcat = arm(at(lean=-2, twist=6, px=-1, head=-6), "f", 22, 74, bend=120, elbow=(22, 58))
    fcat = sai(arm(fcat, "n", 20, 76, z=10, bend=120, elbow=(16, 58)), REV, REV)
    KV["fat_catch"] = keys((0, fr), (3, fcat), (6, fcat))
    fp_1 = sai(hikite(arm(at(py=-7, lean=8, twist=44, spin=14, px=7, fhp=26, fkn=26, nhp=-30, nkn=6), "n", 36, 54, z=4, bend=0), "f", dz=-2), REV, REV)
    KV["fat_punch"] = keys((0, fcat), (4, tk0), (3, fp_1), (8, fp_1), (6, ST))
    fk_1 = hg(leg(at(spin=60, twist=24, lean=-24, px=2, py=3), "n", 32, 62, bend=4))
    KV["fat_kick"] = keys((4, mw0), (3, fk_1), (3, fk_1), (3, mw0), (8, ST))
    # point-down: fists raised over her head, the forearms up, the blades hanging below the
    # fists (reversed); then down to the kneeling body (collarbones about (30, 48)),
    # forearms pointing down, the sai straight on down past the knuckles (forward)
    fu = at(px=2, py=2, lean=-6, head=4)
    fu = sai(arm(arm(fu, "f", 14, 100, bend=40, elbow=(12, 84)), "n", 10, 98, z=10, bend=40, elbow=(6, 82)), REV, REV)
    KV["fat_raise"] = keys((0, ST), (10, fu), (20, fu))
    fs_ = at(px=4, py=-10, lean=20, head=-4, nhp=20, nkn=40, fhp=40, fkn=50)
    fs_ = sai(arm(arm(fs_, "f", 26, 62, bend=20, elbow=(20, 74)), "n", 24, 60, z=10, bend=20, elbow=(18, 72)), FWD, FWD)
    KV["fat_stab"] = keys((0, fu), (3, fs_), (30, fs_))
    fo = sai(arm(arm(at(px=-2, py=-2, lean=4), "f", 22, 76, bend=70), "n", 18, 74, z=10, bend=70), FWD, FWD)
    fl = sai(arm(arm(at(px=-4, py=-1, lean=2, twist=-10), "f", 32, 50, bend=4), "n", -10, 50, z=10, bend=4), REV, REV)
    KV["fat_pull"] = keys((0, fs_), (6, fo), (8, fo), (4, fl), (12, fl))

    M = F.M
    SAI = (13, 9, 8, 8)          # around a sai's tip: a little more reach than a fist
    moves = [
        M("jab",        "Y",                KV["jab"],          19, 0,  6, 0,  3, 3, "KIZAMI", box=SAI, blade=True),
        M("reverse",    "X jab>X",          KV["reverse"],      6, 0, 13, 0, -2, 4, "GYAKU-ZUKI"),
        M("bodypunch",  "reverse>Y",        KV["bodypunch"],    9, 1, 11, 0, -2, 3, "BODY PUNCH"),
        M("tetsuken",   "fX bodypunch>X",   KV["tetsuken"],     6, 0, 18, 1, -8, 10, "TETSUKEN"),
        M("frontkick",  "B reverse>B",      KV["frontkick"],    12, 1, 11, 0, -2, 3, "MAE GERI"),
        M("roundhouse", "A bodypunch>A",    KV["roundhouse"],   12, 0, 16, 0, -6, 3, "MAWASHI GERI"),
        M("sidekick",   "fB",               KV["sidekick"],     15, 1, 13, 0, -4, 4, "YOKO GERI"),
        M("namigeri",   "fA sidekick>A",    KV["namigeri"],     15, 1, 17, 1, -10, 14, "NAMI GERI"),
        M("hookkick",   "bB",               KV["hookkick"],     15, 0, 15, 0, -6, 3, "URA MAWASHI"),
        M("lotuskick",  "bA lowkick>A",     KV["lotuskick"],    12, 0, 16, 2, -12, 2, "LOTUS RISING KICK"),
        M("counter",    "bX",               KV["counter"],      18, 1, 15, 0, -8, 2, "IRON LOTUS COUNTER", box=SAI, blade=True, parry=True,
          hits=[3]),
        M("crouchstrike", "dY",             KV["crouchstrike"], 19, 1,  8, 0, -2, 3, "GEDAN TSUKI", box=SAI, blade=True),
        M("rising",     "dX",               KV["rising"],       6, 0, 14, 2, -12, 4, "AGE-ZUKI"),
        M("lowkick",    "dB",               KV["lowkick"],      12, 2,  9, 0, -2, 2, "GEDAN GERI"),
        M("sweep",      "dA",               KV["sweep"],        12, 2, 13, 3, -12, 2, "FALLING PETAL SWEEP"),
        M("throw",      "L",                KV["throw"],        9, 9, 24, 1, 0, 0, "SAI TRAP"),
        # the combo grammar: auto-doubles (a plain button after an opener or a linker)
        F.AD("Y", KV["jab"],        19, 0, 5, "DOUBLE KIZAMI", box=SAI, blade=True),
        F.AD("X", KV["reverse"],    6, 0, 7, "DOUBLE GYAKU"),
        F.AD("B", KV["frontkick"],  12, 1, 5, "DOUBLE MAE GERI"),
        F.AD("A", KV["roundhouse"], 12, 0, 6, "DOUBLE MAWASHI"),
        # linkers: three hits each
        M("dragongate", "bY",               KV["dragongate"],   19, 0, 7, 0, -2, 4, "DRAGON GATE", kind=F.KIND_LINK,
          hits=[1, 3, 5], levels=[0, 1, 0], joints=[19, 6, 12]),
        M("fangs",      "fY",               KV["fangs"],        18, 1, 6, 0, -2, 3, "TWIN FANGS", box=SAI, blade=True, kind=F.KIND_LINK,
          hits=[1, 3, 5], joints=[18, 19, 18]),
        # air
        M("fallingstar", "jY jX",           KV["fallingstar"],  6, 1, 13, 0, 0, 0, "FALLING STAR"),
        M("jfront",     "jB",               KV["jfront"],       12, 1, 14, 0, 0, 0, "TOBI MAE GERI"),
        M("jround",     "jA",               KV["jround"],       12, 0, 15, 0, 0, 0, "TOBI MAWASHI"),
        # the Fatality's pieces: no input, the script plays them
        M("fat_ready",  "", KV["fat_ready"],  9, 9, 0, 0, 0, 0, "-"),
        M("fat_catch",  "", KV["fat_catch"],  19, 9, 0, 0, 0, 0, "-"),
        M("fat_punch",  "", KV["fat_punch"],  6, 1, 0, 0, 0, 0, "-"),
        M("fat_kick",   "", KV["fat_kick"],   12, 0, 0, 0, 0, 0, "-"),
        M("fat_raise",  "", KV["fat_raise"],  9, 9, 0, 0, 0, 0, "-"),
        M("fat_stab",   "", KV["fat_stab"],   18, 0, 0, 0, 0, 0, "-"),
        M("fat_pull",   "", KV["fat_pull"],   18, 9, 0, 0, 0, 0, "-"),
    ]
    by = {m["name"]: m for m in moves}
    by["throw"]["grab"] = dict(vkeys=v_st, impacts=[2, 4])
    for m in moves:
        if "grab" in m: assert len(m["grab"]["vkeys"]) == len(m["keys"]) - 1, m["name"]
    return A, moves, KV

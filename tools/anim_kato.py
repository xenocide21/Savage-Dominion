#!/usr/bin/env python3
"""KATO's animation set: The Phantom, ninjutsu and the kusarigama (sculpt.py standard).

Written like anim_akari.py: poses are changes from his stance; strikes place the kama
fist, the weight or a foot by target, x forward from the pelvis and y up from the floor.
Stance (low): pelvis (0, 42), chest (4, 64), head (6, 75); the kama fist (14, 52), the
lead fist (25, 53), the weight hanging under it at (25, 44).  An opponent at exchange
distance has the chin near (31, 68), ribs near (29, 50), thigh near (29, 26); one at the
chain's range (a step out) is the same 25-35 further on.

His legs: the FAR leg is the front one, the NEAR leg the rear one.  The kama is in the
rear (near) fist; the lead (far) fist works the chain.

THE KUSARIGAMA  (fighters.gun_joints "kusari") The kama rides in the near fist (part of
    the forearm: the haft rises on the thumb's side, the blade set across its head).
    The chain runs from it to the lead fist and on to the weight, joint 18.  wt(q, x, y)
    puts the weight at (x, y): it sets the angle out of the lead fist ("gunrot") and how
    far the chain is paid out ("chain").  Three ranges, used together: the kama up close,
    the chain at a step, the weight thrown out to two arms' length.
NINJUTSU  Low and economical.  Nothing spins for show; he steps in, cuts and is gone.  His
    dashes are Shadow Steps (fighters evade: the first part of a dash slips attacks, and
    he flickers through it), and he takes more damage than anyone (frail).
"""
import math

def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "KATO"][0]
    S = ch["stance"]
    J0 = F.fk(ch, S)
    REST = ch["gun"]["rest"]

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

    def wt(q, x, y):
        """the weight at (x, y): its angle out of the lead fist and the chain paid out"""
        J = F.fk(ch, q)
        el, hn = J[8], J[9]
        fa = math.atan2(hn[1] - el[1], hn[0] - el[0])
        da = math.atan2(y - hn[1], x - hn[0])
        L = math.hypot(x - hn[0], y - hn[1])
        q = dict(q)
        q["gunrot"] = math.degrees(fa - da)
        q["chain"] = max(0.0, L - REST)
        return q

    def hang(q, dx=0.0):
        """the weight hanging straight down from the lead fist (dx: swinging out a little)"""
        J = F.fk(ch, q)
        return wt(q, J[9][0] + dx, J[9][1] - REST)

    def kg(q, wx=0.0):
        """his kamae wherever the body is: the kama fist low before him, the lead fist out,
        the weight hanging ready"""
        dx = q["px"] - S["px"]; dy = q["py"] - S["py"]
        q = arm(q, "f", 25 + dx, 53 + dy, bend=40, elbow=(17 + dx, 54 + dy))
        q = arm(q, "n", 14 + dx, 52 + dy, z=12, bend=60)
        return hang(q, wx)

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]
    ST = kg(at())

    # ------------------------------------------------------------ stance, movement, reactions
    A = {}
    # breathing low, the weight swinging a little on its chain
    A["idle"] = keys((14, kg(at(py=-0.8, lean=0.6), wx=1.6)), (14, kg(at(py=0.4, lean=-0.4), wx=-1.6)))
    # light, quick steps, staying low; the weight swings behind the step
    A["walkf"] = keys((4, kg(at(px=3.0, py=-0.6, fhp=12, fkn=16, nhp=-8, nkn=12), wx=-3)), (4, kg(at(px=1.0, py=0.4, fhp=2, fkn=4, nhp=-18, nkn=18), wx=1)))
    A["walkb"] = keys((4, kg(at(px=-3.0, py=-0.6, nhp=-24, nkn=18, fhp=12), wx=3)), (4, kg(at(px=-1.0, py=0.4, nhp=-12, nkn=8, fhp=6), wx=-1)))
    A["sidestep"] = keys((3, kg(at(py=-4, pz=7))), (3, kg(at(py=-1))))
    # crouch: very low, the kama across the knee, the chain gathered short
    cr = at(py=-16, lean=18, head=-4, nhp=44, nkn=84, fhp=60, fkn=92, fan=-16)
    cr = hang(arm(arm(cr, "f", 22, 34, bend=50), "n", 16, 32, z=10, bend=60))
    A["crouch"] = keys((1, cr))
    # the guard: the kama's haft across the face, the chain drawn taut between the fists
    g = at(lean=4, head=-8, twist=2)
    g = arm(g, "f", 20, 74, bend=120, elbow=(20, 58))
    g = arm(g, "n", 12, 70, z=10, bend=120, elbow=(12, 54))
    A["guard"] = keys((1, wt(g, 22, 62)))
    cg = at(py=-16, lean=20, head=-4, nhp=44, nkn=84, fhp=60, fkn=92, fan=-16)
    cg = arm(arm(cg, "f", 18, 56, bend=130, elbow=(18, 40)), "n", 12, 52, z=10, bend=130, elbow=(12, 36))
    A["cguard"] = keys((1, wt(cg, 20, 44)))
    A["hit"] = keys((3, hang(at(lean=-18, head=-24, twist=-12, px=-3, fsh=-30, nsh=-16), 4)), (8, kg(at(lean=-6, head=-4, px=-2))))
    A["hitlow"] = keys((3, hang(at(py=-5, lean=22, head=8, px=-2, fsh=-20, nsh=-20, fhp=-10, fkn=16), -3)), (8, kg(at(py=-2, lean=6))))
    A["fall"] = keys((6, hang(at(py=-12, lean=-55, spin=20, head=-10, px=-8, nsh=80, nel=-40, fsh=40, fel=-30, nhp=50, fhp=30), 6)),
                     (8, hang(at(py=-28, lean=-92, spin=38, head=-4, px=-16, nsh=110, nel=-50, fsh=80, fel=-40, nhp=70, nkn=40, fhp=80, fkn=10), 6)))
    down = at(py=-32, lean=-94, spin=38, head=6, px=-16, nsh=120, nel=-60, fsh=90, fel=-60, nhp=78, nkn=34, fhp=86, fkn=12, nan=-20, fan=-50)
    down = hang(down, 8)
    A["down"] = keys((1, down))
    A["ko"] = keys((1, dict(down, head=S["head"] + 14, nsh=S["nsh"] + 140, fsh=S["fsh"] + 90)))
    # back up fast: a roll onto the knee and straight into the crouch, then up
    A["getup"] = keys((0, down), (7, hang(at(py=-22, lean=-20, spin=18, px=-10, nsh=30, fsh=-10, nhp=70, nkn=100, fhp=30, fkn=70))),
                      (8, hang(at(py=-12, lean=20, px=-4, nhp=40, nkn=70, fhp=40, fkn=70))), (5, kg(at())))
    A["launched"] = keys((6, hang(at(lean=-40, head=-22, spin=10, nsh=70, nel=-30, fsh=40, fel=-40, nhp=30, nkn=40, fhp=40, fkn=60), 6)),
                         (10, hang(at(lean=-75, head=-10, spin=30, nsh=100, nel=-40, fsh=70, fel=-40, nhp=50, nkn=30, fhp=60, fkn=50), 6)))
    A["thrown"] = keys((8, hang(at(py=10, lean=-60, spin=20, nsh=110, fsh=80, nhp=40, fhp=20, nkn=30, fkn=40), 6)),
                       (8, hang(at(py=0, lean=-92, spin=38, nsh=130, fsh=100, nhp=70, fhp=70, nkn=20, fkn=20), 6)))
    # win: he stands out of the crouch, flicks the blood from the kama with one cut down
    # at his side, winds the chain round the lead fist and stands still, the weight hanging
    w0 = at(py=4, lean=-2, head=-2, twist=6, nhp=6, nkn=8, fhp=8, fkn=10)
    w0 = hang(arm(arm(w0, "f", 16, 58, bend=90), "n", 22, 74, z=12, bend=90))
    w1 = hang(arm(arm(at(py=4, lean=4, head=4, twist=-6, nhp=6, nkn=8, fhp=8, fkn=10), "f", 16, 58, bend=90), "n", 8, 34, z=14, bend=10))
    w2 = at(py=4, lean=-2, head=8, twist=-10, nhp=4, nkn=6, fhp=6, fkn=8)
    w2 = arm(arm(w2, "f", 12, 58, z=-6, bend=100), "n", 2, 36, z=14, bend=10)
    w2 = wt(w2, 14, 50)
    A["win"] = keys((0, ST), (10, w0), (6, w0), (3, w1), (12, w1), (12, w2), (60, w2))
    A["jump"] = keys((2, kg(at(py=-8, lean=12, nhp=30, nkn=50, fhp=50, fkn=70))),
                     (5, kg(at(py=4, lean=6, nhp=50, nkn=110, fhp=70, fkn=120, nan=30, fan=30), wx=-4)))
    # SHADOW STEP: low and flat, gone before the eye follows; the weight trails behind
    A["dashf"] = keys((3, kg(at(py=-8, lean=24, px=6, fhp=34, fkn=40, nhp=-34, nkn=30), wx=-8)), (5, kg(at(py=-3, lean=8), wx=-3)))
    A["dashb"] = keys((3, kg(at(py=-6, lean=-4, px=-7, nhp=-36, nkn=24, fhp=12, fkn=30), wx=8)), (5, kg(at(py=-2, lean=-2), wx=3)))
    A["dizzy"] = keys((12, hang(at(py=-6, lean=-8, head=22, twist=14, fsh=-50, fel=-20, nsh=-10, nel=-50, nkn=24, fkn=14, px=-2), 3)),
                      (12, hang(at(py=-3, lean=2, head=12, twist=-10, fsh=-60, fel=-10, nsh=-20, nel=-40, nkn=14, fkn=28, px=1), -3)),
                      (10, hang(at(py=-2, fsh=-40, nsh=-10))))

    KV = {}
    # ------------------------------------------------------------ the kama
    # KAMA SLASH: a flat cut across at the throat, the blade drawn through and back
    ks0 = hang(arm(at(twist=-12, lean=6), "n", 6, 64, z=12, bend=90))
    ks1 = hang(arm(at(twist=22, lean=10, spin=8, px=4, fhp=8), "n", 30, 60, z=6, bend=20), -3)
    KV["slash"] = keys((2, ks0), (2, ks1), (6, ST))
    # REVERSE CUT: back across the other way, the haft leading, the blade trailing through
    rc0 = hang(arm(at(twist=26, lean=8, spin=8), "n", 32, 66, z=0, bend=40), -2)
    rc1 = hang(arm(at(twist=-16, lean=12, px=4, fhp=8), "n", 20, 58, z=14, bend=70), 3)
    KV["reverse"] = keys((2, ks1), (2, rc0), (3, rc1), (7, ST))
    # HOOK CUT: the point hooked in behind the neck and ripped back toward him
    hc0 = hang(arm(at(lean=10, px=4, twist=12), "n", 34, 78, z=8, bend=30), -2)
    hc1 = hang(arm(at(lean=16, px=2, twist=-14), "n", 16, 60, z=12, bend=100), 3)
    KV["hookcut"] = keys((3, hc0), (2, hc1), (2, hc1), (8, ST))
    # DESCENDING MOON: up over the head and down on a diagonal through the collarbone
    dm0 = hang(arm(at(lean=-6, twist=-6, py=2), "n", 4, 90, z=10, bend=70), 2)
    dm1 = hang(arm(at(lean=20, twist=18, px=6, py=-4, fhp=10), "n", 30, 46, z=6, bend=20), -3)
    KV["descend"] = keys((4, dm0), (3, dm1), (3, dm1), (9, ST))
    # RISING CRESCENT: from the crouch, the kama ripped up under the chin; it launches
    rs0 = hang(arm(at(py=-12, lean=20, twist=-10), "n", 14, 28, z=12, bend=60))
    rs1 = hang(arm(at(py=2, lean=-8, twist=24, px=4), "n", 26, 90, z=8, bend=30, elbow=(22, 72)), -2)
    KV["rising"] = keys((3, rs0), (3, rs1), (3, rs1), (12, ST))
    # GROUND CUT: the low kama, a cut across the ankles from the crouch
    gc1 = arm(at(py=-18, lean=24, px=4, nhp=44, nkn=84, fhp=60, fkn=92, fan=-16), "n", 36, 10, z=8, bend=10)
    gc1 = hang(arm(gc1, "f", 22, 34, bend=50))
    KV["groundcut"] = keys((2, cr), (3, gc1), (8, cr))

    # ------------------------------------------------------------ the chain and the weight
    # CHAIN SWING: the weight swung round flat at head height through the space in front
    cs0 = wt(arm(at(twist=-14, lean=-2), "f", 18, 66, bend=60), -8, 74)
    cs1 = wt(arm(at(twist=16, lean=6, px=2), "f", 30, 64, bend=10), 52, 66)
    cs2 = wt(arm(at(twist=20, lean=6, px=2), "f", 26, 62, bend=30), 30, 40)
    KV["chainswing"] = keys((3, cs0), (3, cs1), (2, cs1), (3, cs2), (8, ST))
    # FUNDO SNAP: the weight flicked straight out at the body off the lead fist, and back
    fs1 = wt(arm(at(lean=8, twist=-6, px=3, fhp=6), "f", 36, 56, bend=4), 56, 52)
    KV["fundo"] = keys((2, kg(at(twist=4))), (2, fs1), (2, fs1), (6, ST))
    # PHANTOM REAPER: the weight launched at full stretch at the face; it stops a charge
    pr0 = wt(arm(at(twist=-20, lean=-6), "f", 10, 70, bend=90), -10, 80)
    pr1 = wt(arm(at(lean=10, twist=10, px=4, fhp=8), "f", 38, 64, bend=0), 82, 68)
    pr2 = wt(arm(at(lean=8, twist=8, px=4, fhp=8), "f", 34, 60, bend=20), 60, 56)
    KV["reaper"] = keys((4, pr0), (3, pr1), (3, pr1), (4, pr2), (9, ST))
    # IRON RAIN: the weight swung up and over and brought straight down on the crown
    ir0 = wt(arm(at(lean=-10, head=-6), "f", 20, 84, bend=40), 4, 100)
    ir1 = wt(arm(at(lean=12, px=4, fhp=8), "f", 34, 66, bend=10), 50, 64)
    ir2 = wt(arm(at(lean=16, px=4, fhp=8), "f", 32, 58, bend=20), 52, 40)
    KV["ironrain"] = keys((4, ir0), (3, ir1), (2, ir2), (3, ir2), (10, ST))
    # SKY HOOK: the weight swung up from the floor in front of him: the anti-air
    sk0 = wt(arm(at(py=-6, lean=16), "f", 24, 36, bend=40), 34, 6)
    sk1 = wt(arm(at(lean=-14, px=2), "f", 30, 80, bend=20), 40, 110)
    KV["skyhook"] = keys((3, sk0), (3, sk1), (3, sk1), (11, ST))
    # SHADOW SNARE: the weight thrown low at the ankles; it wraps the leg and he yanks it out
    sn0 = wt(arm(at(py=-8, lean=16, twist=-10), "f", 16, 40, bend=60), -4, 30)
    sn1 = wt(arm(at(py=-10, lean=22, px=3, fhp=8), "f", 36, 36, bend=0), 70, 8)
    sn2 = wt(arm(at(py=-6, lean=-6, px=-3, twist=-14), "f", 14, 46, bend=80), 54, 10)
    KV["snare"] = keys((4, sn0), (3, sn1), (3, sn1), (3, sn2), (10, ST))
    # PHANTOM SWEEP: dropped to the floor, the chain spun flat round through their feet
    ps0 = wt(arm(at(py=-20, lean=26, fhp=70, fkn=110, nhp=40, nkn=80, fan=-20), "f", 20, 22, bend=40), -6, 8)
    ps1 = wt(arm(at(py=-22, lean=28, spin=24, fhp=70, fkn=114, nhp=40, nkn=84, fan=-20), "f", 34, 18, bend=10), 52, 5)
    ps2 = wt(arm(at(py=-20, lean=26, spin=30, fhp=70, fkn=110, nhp=40, nkn=80, fan=-20), "f", 28, 20, bend=30), 30, 4)
    KV["sweep"] = keys((3, ps0), (3, ps1), (2, ps1), (3, ps2), (10, ST))

    # ------------------------------------------------------------ unarmed
    # PALM STRIKE: the lead palm driven into the chin, the weight dropped short on the chain
    pm1 = hang(arm(at(lean=8, twist=-8, px=4, fhp=8), "f", 34, 70, bend=4), -3)
    KV["palm"] = keys((2, kg(at(twist=4))), (2, pm1), (6, ST))
    # SNAP KICK: the rear foot snapped up into the stomach and back, no chamber to read
    sk_0 = kg(ab(at(lean=-2, py=1), nhp=86, nkn=120, nan=20))
    sk_1 = kg(leg(at(lean=-14, px=2, py=1), "n", 40, 48, bend=0))
    KV["snapkick"] = keys((2, sk_0), (2, sk_1), (3, sk_0), (5, ST))
    # SHADOW ELBOW: a step in and the rear elbow driven across the jaw
    el1 = arm(at(lean=12, twist=34, spin=12, px=8, fhp=20, fkn=22, nhp=-28, nkn=8), "n", 22, 66, z=4, bend=150, elbow=(30, 66))
    KV["elbow"] = keys((3, kg(at(px=4, twist=-10))), (3, hang(el1)), (3, hang(el1)), (8, ST))
    # LOW EVASIVE KICK: he drops under the line and the lead foot stabs the shin
    lk1 = leg(at(py=-16, lean=26, px=3, nhp=44, nkn=84), "f", 40, 8, bend=0)
    lk1 = hang(arm(arm(lk1, "f", 18, 36, bend=50), "n", 12, 32, z=10, bend=60))
    KV["lowkick"] = keys((2, cr), (2, lk1), (6, cr))

    # ------------------------------------------------------------ the combinations (linkers)
    # THOUSAND CUTS: kama, weight, kama - alternating, each covering the other's recovery
    tc1 = ks1
    tc3 = fs1
    tc5 = dm1
    KV["thousand"] = keys((2, ks0), (2, tc1), (2, kg(at(twist=4))), (2, tc3), (2, dm0), (2, tc5), (8, ST))
    # CRESCENT EXECUTION: three cuts - across, back across, and down on the diagonal
    KV["crescent"] = keys((2, ks0), (2, ks1), (2, rc0), (2, rc1), (3, dm0), (2, dm1), (8, ST))
    # REAPER'S RETURN: the weight out at the body - and as it is yanked back he comes in
    # behind it with the kama ripping up under the chin; launches
    rr0 = wt(arm(at(lean=10, twist=10, px=4, fhp=8), "f", 38, 60, bend=0), 70, 56)
    rr1 = hang(arm(at(py=-10, lean=20, px=10, twist=-10, fhp=24, fkn=30, nhp=-24, nkn=20), "n", 18, 30, z=12, bend=60), -6)
    rr2 = hang(arm(at(py=2, lean=-8, twist=24, px=12, fhp=24, fkn=24, nhp=-26, nkn=12), "n", 34, 90, z=8, bend=30, elbow=(30, 72)), -6)
    KV["return"] = keys((3, pr0), (3, rr0), (2, rr0), (3, rr1), (3, rr2), (3, rr2), (11, ST))

    # ------------------------------------------------------------ air
    TUCK = dict(nhp=50, nkn=110, fhp=70, fkn=120, nan=30, fan=30)
    # FALLING KAMA: the kama brought down from over the head as he drops in
    fk0 = hang(arm(at(lean=-6, **TUCK), "n", 4, 92, z=10, bend=70))
    fk1 = hang(arm(at(lean=22, **TUCK), "n", 30, 50, z=8, bend=20), -3)
    KV["fallkama"] = keys((2, kg(at(**TUCK))), (3, fk0), (3, fk1), (8, kg(at(**TUCK))))
    # FLYING KNEE: the rear knee up into the face
    jk1 = hang(ab(at(lean=-6, px=2), nhp=120, nkn=130, fhp=40, fkn=100, nan=30, fan=30))
    KV["jknee"] = keys((3, kg(at(**TUCK))), (3, jk1), (3, jk1), (8, kg(at(**TUCK))))
    # FALLING WEIGHT: the weight thrown down and forward from the air
    jw1 = wt(arm(at(lean=10, **TUCK), "f", 30, 50, bend=10), 56, 20)
    KV["jweight"] = keys((3, wt(arm(at(lean=-6, **TUCK), "f", 18, 74, bend=60), 0, 84)), (3, jw1), (3, jw1), (8, kg(at(**TUCK))))

    # ------------------------------------------------------------ the grapple: CHAIN STRANGLE
    # The chain goes round the throat from in front, both fists crossing to draw it tight;
    # he drops his weight and hauls them down past him, and they go face first into the
    # floor, rolled onto their back by the fall.
    def rot(q, th):
        q = dict(q)
        q["lean"] = q.get("lean", 0) + th
        for k in ("nhp", "fhp", "nsh", "fsh"): q[k] = q.get(k, 0) - th
        return q
    VB = dict(lean=0, head=0, twist=0, spin=-4, px=0, py=0, pz=0, nsh=10, nsr=10, nel=30, fsh=-8, fsr=10, fel=30,
              nhp=0, nhr=0, nkn=12, fhp=4, fhr=0, fkn=14, nan=0, fan=0)
    def V(**kw):
        q = dict(VB); q.update(kw); return q
    cg0 = wt(arm(arm(at(lean=4, px=4), "f", 32, 70, bend=20), "n", 28, 66, z=10, bend=30), 34, 66)
    cg1 = wt(arm(arm(at(lean=8, twist=-20, px=6), "f", 22, 66, z=-8, bend=70), "n", 26, 64, z=14, bend=50), 32, 66)
    cg2 = wt(arm(arm(at(py=-8, lean=20, twist=-16, px=2, nhp=24, nkn=50, fhp=34, fkn=50), "f", 16, 44, bend=70), "n", 12, 42, z=12, bend=60), 24, 42)
    cg3 = wt(arm(arm(at(py=2, lean=-16, twist=-30, px=-4, nhp=-20, nkn=10), "f", -4, 76, bend=60), "n", -8, 72, z=12, bend=60), 10, 80)
    KV["throw"] = keys((4, cg0), (6, cg1), (6, cg2), (5, cg3), (6, cg3), (6, cg3), (12, ST))
    # the victim: choked, dragged down onto the knees, then hauled up and over onto the back
    v_cg = [
        (V(lean=10, head=-30, nsh=130, nel=40, fsh=130, fel=40, nkn=16, fkn=20), ("j", 1, (9,), 16, -2)),
        (V(lean=24, head=-24, nsh=140, nel=40, fsh=140, fel=40, nkn=24, fkn=20), ("j", 1, (9,), 14, -6)),
        (V(lean=30, head=-20, nsh=150, nel=30, fsh=150, fel=30, nhp=-2, nkn=96, fhp=-8, fkn=100, nan=-46, fan=-46), ("j", 1, (9,), 18, -10)),
        (rot(V(head=-20, nsh=150, nel=30, fsh=160, fel=30, nkn=20, fkn=30), -94), ("floor", 30)),
        ("down", ("floor", 30)),
        ("down", ("floor", 30)),
    ]

    # ------------------------------------------------------------ Fatality: PHANTOM'S LAST DANCE
    # He steps back out of reach and sets the weight circling over his head.  It goes out
    # and the chain wraps the throat; he hauls them in on it, staggering, choking - and as
    # they come he is everywhere at once, the kama cutting from one side and then the other
    # until they drop to their knees.  He winds the chain once round his fist, sets the kama's
    # point behind the neck and reaps it through.  The head comes away (v_decap).
    fr0 = wt(arm(at(px=-2, lean=-4), "f", 14, 92, bend=30), 34, 104)
    fr1 = wt(arm(at(px=-2, lean=-4), "f", 14, 92, bend=30), -4, 104)
    fr2 = wt(arm(at(px=-2, lean=-4), "f", 14, 92, bend=30), 14, 116)
    KV["fat_spin"] = keys((4, fr0), (3, fr2), (3, fr1), (3, fr0), (3, fr2), (3, fr1), (3, fr0), (3, fr2), (3, fr1), (3, fr0))
    fsn = wt(arm(at(lean=10, twist=10, px=4, fhp=8), "f", 38, 66, bend=0), 64, 64)
    KV["fat_snare"] = keys((0, fr0), (3, fsn), (10, fsn))
    fh = wt(arm(at(lean=-14, px=-4, twist=-16, nhp=-20, nkn=20), "f", 4, 62, bend=90), 34, 64)
    KV["fat_haul"] = keys((0, fsn), (6, fh), (10, fh))
    # the cuts: alternating sides, a step in and out with each (he seems to be both sides)
    c1a = hang(arm(at(twist=-14, lean=6, px=4), "n", 8, 70, z=12, bend=90))
    c1b = hang(arm(at(twist=28, lean=12, spin=10, px=10, fhp=10), "n", 34, 62, z=6, bend=20), -3)
    c2a = hang(arm(at(twist=30, lean=8, spin=12, px=-2), "n", 34, 74, z=2, bend=40), -2)
    c2b = hang(arm(at(twist=-18, lean=14, px=2, fhp=8), "n", 20, 54, z=14, bend=70), 3)
    # the reap: kama raised and drawn back behind the neck of the kneeling body (neck about
    # (32, 50)), then torn straight through toward him
    rp0 = hang(arm(at(px=2, lean=-4, twist=-10, py=2), "n", 38, 60, z=6, bend=30))
    rp1 = hang(arm(at(px=-2, lean=6, twist=-24, py=-2), "n", 8, 52, z=14, bend=100), 4)
    KV["fat_raise"] = keys((0, ST), (12, rp0), (16, rp0))
    KV["fat_reap"] = keys((0, rp0), (3, rp1), (30, rp1))
    # the win: he stands over it, flicks the blade clean and winds the chain in
    KV["fat_win"] = A["win"]

    M = F.M
    KAMA = (6, 16, 12, 12)        # around the kama fist: the blade reaches on past it
    WGT = (12, 6, 7, 7)           # around the weight: small, a long way out
    moves = [
        M("slash",      "Y",                KV["slash"],      6, 0,  5, 0,  3, 3, "KAMA SLASH", box=KAMA, blade=True),
        M("reverse",    "X slash>X",        KV["reverse"],    6, 0, 10, 0, -2, 4, "REVERSE CUT", box=KAMA, blade=True),
        M("palm",       "reverse>Y",        KV["palm"],       9, 0,  8, 0, -1, 3, "PALM STRIKE"),
        M("hookcut",    "palm>X",        KV["hookcut"],    6, 0, 13, 1, -6, 8, "HOOK CUT", box=KAMA, blade=True),
        M("snapkick",   "B reverse>B",      KV["snapkick"],  12, 1,  8, 0, -2, 3, "SNAP KICK"),
        M("chainswing", "A palm>A",         KV["chainswing"], 18, 0, 12, 0, -6, 2, "CHAIN SWING", box=WGT),
        M("fundo",      "reverse>A",               KV["fundo"],     18, 1, 10, 0, -3, 2, "FUNDO SNAP", box=WGT),
        M("elbow",      "bB",               KV["elbow"],      5, 0, 11, 0, -4, 8, "SHADOW ELBOW"),
        M("reaper",     "fX",               KV["reaper"],    18, 0, 14, 0, -10, 2, "PHANTOM REAPER", box=WGT),
        M("ironrain",   "bX",               KV["ironrain"],  18, 1, 13, 1, -8, 2, "IRON RAIN", box=WGT),
        M("skyhook",    "bA",               KV["skyhook"],   18, 0, 13, 2, -12, 0, "SKY HOOK", box=(12, 8, 10, 14)),
        M("snare",      "fB",       KV["snare"],     18, 2, 11, 3, -10, 2, "SHADOW SNARE", box=WGT),
        M("descend",    "hookcut>Y",        KV["descend"],    6, 1, 13, 1, -6, 4, "DESCENDING MOON", box=KAMA, blade=True),
        M("groundcut",  "dY",               KV["groundcut"],  6, 2,  7, 0, -2, 3, "GROUND CUT", box=KAMA, blade=True),
        M("rising",     "dX",               KV["rising"],     6, 0, 13, 2, -12, 3, "RISING CRESCENT", box=KAMA, blade=True),
        M("lowkick",    "dB",               KV["lowkick"],   15, 2,  8, 0, -2, 3, "LOW SHADOW KICK"),
        M("sweep",      "dA lowkick>A",     KV["sweep"],     18, 2, 12, 3, -12, 2, "PHANTOM SWEEP", box=(14, 10, 6, 6)),
        M("throw",      "L",                KV["throw"],      9, 9, 22, 1, 0, 0, "CHAIN STRANGLE"),
        # the combo grammar: auto-doubles (a plain button after an opener or a linker)
        F.AD("Y", KV["slash"],      6, 0, 4, "DOUBLE SLASH", box=KAMA, blade=True),
        F.AD("X", KV["reverse"],    6, 0, 6, "DOUBLE REVERSE", box=KAMA, blade=True),
        F.AD("B", KV["snapkick"],  12, 1, 5, "DOUBLE SNAP KICK"),
        F.AD("A", KV["chainswing"], 18, 0, 6, "DOUBLE SWING", box=WGT),
        # linkers: three hits each
        M("thousand",   "fY",               KV["thousand"],   6, 0, 6, 0, -2, 4, "THOUSAND CUTS", box=KAMA, blade=True, kind=F.KIND_LINK,
          hits=[1, 3, 5], joints=[6, 18, 6], levels=[0, 1, 1]),
        M("crescent",   "bY",               KV["crescent"],   6, 0, 6, 0, -2, 4, "CRESCENT EXECUTION", box=KAMA, blade=True, kind=F.KIND_LINK,
          hits=[1, 3, 5], levels=[0, 0, 1]),
        M("return",     "fA",               KV["return"],    18, 1, 8, 2, -10, 4, "REAPER'S RETURN", box=WGT, kind=F.KIND_END,
          hits=[1, 4], joints=[18, 6], levels=[1, 0]),
        # air
        M("fallkama",   "jY jX",            KV["fallkama"],   6, 1, 11, 0, 0, 0, "FALLING KAMA", box=KAMA, blade=True),
        M("jknee",      "jB",               KV["jknee"],     11, 1, 11, 0, 0, 0, "FLYING KNEE"),
        M("jweight",    "jA",               KV["jweight"],   18, 1, 11, 0, 0, 0, "FALLING WEIGHT", box=WGT),
        # the Fatality's pieces: no input, the script plays them
        M("fat_spin",   "", KV["fat_spin"],  9, 9, 0, 0, 0, 0, "-"),
        M("fat_snare",  "", KV["fat_snare"], 18, 9, 0, 0, 0, 0, "-"),
        M("fat_raise",  "", KV["fat_raise"], 6, 9, 0, 0, 0, 0, "-"),
        M("fat_reap",   "", KV["fat_reap"],  6, 9, 0, 0, 0, 0, "-"),
    ]
    by = {m["name"]: m for m in moves}
    by["throw"]["grab"] = dict(vkeys=v_cg, impacts=[1, 4])
    for n in ("chainswing", "fundo", "reaper", "ironrain", "skyhook", "snare", "sweep", "jweight", "ad_a", "return"):
        by[n]["steel"] = True             # the iron weight: a clang when it lands
    for m in moves:
        if "grab" in m: assert len(m["grab"]["vkeys"]) == len(m["keys"]) - 1, m["name"]
    return A, moves, KV

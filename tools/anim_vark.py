#!/usr/bin/env python3
"""VARK's animation set: The Apex Predator, an alien hunter (sculpt.py standard).

Written like anim_akari.py: poses are changes from his stance; strikes place a claw, a
blade tip, the jaws or the tail by target, x forward from the pelvis and y up from the
floor.  Stance (hunched, coiled): pelvis (0, 46), chest (10, 70), head (13, 83); the near
claw (24, 60), the far claw (42, 65); the tail trailing to (-33, 37).  An opponent at
exchange distance has the chin near (38, 70), ribs near (36, 52), thigh near (36, 28).

His legs: the FAR leg is the front one, the NEAR leg the rear one; the far arm leads.

THE BONE BLADES  (fighters.gun_joints "blades") One grows out of each forearm past the
    claws: joint 18 the near blade's tip, 19 the far one's.  "gun" is how far out they are
    (0 drawn in: not drawn; 1 full length), so a strike that starts from the stance grows
    them out over its first key and the stance draws them back in; "gunrot" / "gunrot2" each
    blade's angle from its forearm.  Blade strikes hit at the tips (18 / 19).
THE TAIL  (fighters tail: joints 16-17) "chain" swings it: 0 trailing, + up and over.
    The Tail Lash and the Tail Sweep hit with its barb (17).
PREDATOR  Never upright for long: he prowls on all fours, springs back on his legs rather
    than walking backward, pounces, and bites.  Hunter's Ambush (engine: inter.s) takes him
    off the top of the screen and drops him in behind the opponent.
"""
import math

def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "VARK"][0]
    S = ch["stance"]
    J0 = F.fk(ch, S)

    def at(**kw):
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

    def bl(q, g=1.0, n=0.0, f=0.0):
        """the blades: g how far out, n / f each one's angle off its forearm"""
        q = dict(q); q["gun"] = g; q["gunrot"] = float(n); q["gunrot2"] = float(f); return q

    def tl(q, a):
        q = dict(q); q["chain"] = float(a); return q

    def cl(q, wx=0.0, wy=0.0):
        """his claws ready wherever the body is"""
        dx = q["px"] - S["px"] + wx; dy = q["py"] - S["py"] + wy
        q = arm(q, "f", 42 + dx, 65 + dy, bend=34)
        return arm(q, "n", 24 + dx, 60 + dy, bend=56)

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]
    ST = cl(at())
    FOURS = dict(py=-16, lean=34, head=-24, nhp=10, nkn=80, fhp=60, fkn=100)

    # ------------------------------------------------------------ stance, movement, reactions
    A = {}
    # breathing, the head working, the tail swaying, the claws flexing
    A["idle"] = keys((12, tl(cl(at(py=-1.0, head=6, lean=2), wy=-2), 16)), (10, tl(cl(at(py=0.4, head=-4), wx=2), 2)),
                     (12, tl(cl(at(py=-0.6, head=2, twist=4), wy=1), 12)))
    # forward: he drops onto all fours and prowls, claws reaching ahead in turn
    p0 = cl(at(**FOURS))
    p0 = tl(arm(arm(p0, "f", 46, 6, bend=10), "n", 24, 8, bend=20), 20)
    p1 = tl(arm(arm(at(px=3, **FOURS), "f", 38, 8, bend=20), "n", 34, 6, bend=10), 4)
    A["walkf"] = keys((5, p0), (5, p1))
    # back: short springing hops on the legs, never a walk
    A["walkb"] = keys((4, tl(cl(at(py=-6, px=-2, nhp=10, nkn=70, fhp=60, fkn=90)), 24)), (4, tl(cl(at(py=3, px=-4, nkn=40, fkn=60)), 6)))
    A["sidestep"] = keys((3, cl(at(py=-6, pz=7))), (3, cl(at(py=-2))))
    cr = tl(arm(arm(at(**FOURS), "f", 40, 10, bend=20), "n", 26, 10, bend=30), 6)
    A["crouch"] = keys((1, cr))
    # guard: the plated forearms up across the face and chest, blades half out
    g = at(lean=-4, head=-10, twist=4)
    g = bl(arm(arm(g, "f", 32, 84, bend=130, elbow=(32, 62)), "n", 26, 78, z=12, bend=130, elbow=(26, 58)), 0.4, 170, 170)
    A["guard"] = keys((1, g))
    cg = bl(arm(arm(at(**FOURS), "f", 30, 40, bend=130, elbow=(32, 24)), "n", 24, 36, z=12, bend=130, elbow=(26, 20)), 0.4, 170, 170)
    A["cguard"] = keys((1, cg))
    A["hit"] = keys((3, tl(at(lean=-14, head=-30, twist=-12, px=-3, fsh=-30, nsh=-16), 30)), (8, tl(cl(at(lean=-4, head=-6, px=-2)), 10)))
    A["hitlow"] = keys((3, tl(at(py=-6, lean=16, head=10, px=-2, fsh=-20, nsh=-20, fhp=-10, fkn=16), 20)), (8, cl(at(py=-2, lean=6))))
    A["fall"] = keys((6, tl(at(py=-10, lean=-60, spin=20, head=-14, px=-8, nsh=80, nel=-40, fsh=40, fel=-30, nhp=50, fhp=30), 50)),
                     (8, tl(at(py=-28, lean=-96, spin=38, head=-6, px=-16, nsh=110, nel=-50, fsh=80, fel=-40, nhp=70, nkn=40, fhp=80, fkn=10), 70)))
    down = tl(at(py=-32, lean=-98, spin=38, head=8, px=-16, nsh=120, nel=-60, fsh=90, fel=-60, nhp=78, nkn=34, fhp=86, fkn=12, nan=-20, fan=-50), 70)
    A["down"] = keys((1, down))
    A["ko"] = keys((1, dict(down, head=S["head"] + 20, nsh=S["nsh"] + 140, fsh=S["fsh"] + 90)))
    # up like an animal: rolled onto all fours and straight up into the crouch
    A["getup"] = keys((0, down), (7, tl(at(py=-24, lean=10, spin=18, px=-8, nhp=60, nkn=100, fhp=40, fkn=80), 30)),
                      (8, cr), (5, ST))
    A["launched"] = keys((6, tl(at(lean=-44, head=-26, spin=10, nsh=70, nel=-30, fsh=40, fel=-40, nhp=30, nkn=40, fhp=40, fkn=60), 60)),
                         (10, tl(at(lean=-80, head=-12, spin=30, nsh=100, nel=-40, fsh=70, fel=-40, nhp=50, nkn=30, fhp=60, fkn=50), 80)))
    A["thrown"] = keys((8, tl(at(py=10, lean=-60, spin=20, nsh=110, fsh=80, nhp=40, fhp=20, nkn=30, fkn=40), 60)),
                       (8, tl(at(py=0, lean=-96, spin=38, nsh=130, fsh=100, nhp=70, fhp=70, nkn=20, fkn=20), 70)))
    # win: up to his full height, the blades out, the head thrown back in a roar; then he
    # drops back onto all fours, the blades sliding in
    w0 = bl(tl(arm(arm(at(py=8, lean=-24, head=-36, nhp=-6, nkn=10, fhp=10, fkn=14), "f", 46, 92, bend=40), "n", 30, 90, z=14, bend=40), 80), 1.0, -10, -10)
    w1 = bl(tl(arm(arm(at(py=8, lean=-30, head=-50, nhp=-6, nkn=10, fhp=10, fkn=14), "f", 50, 98, bend=20), "n", 34, 96, z=14, bend=20), 100), 1.0, -20, -20)
    A["win"] = keys((0, ST), (10, w0), (6, w1), (30, w1), (10, w0), (12, cr), (50, cr))
    A["jump"] = keys((2, tl(cl(at(py=-12, lean=24, nhp=30, nkn=80, fhp=60, fkn=100)), 0)),
                     (5, tl(cl(at(py=6, lean=30, nhp=60, nkn=120, fhp=80, fkn=130, nan=30, fan=30), wy=-6), 40)))
    # dashes: a low pounce in, a spring back on the legs
    A["dashf"] = keys((3, tl(arm(arm(at(py=-10, lean=46, px=6, fhp=40, fkn=40, nhp=-30, nkn=40), "f", 52, 30, bend=10), "n", 40, 26, bend=10), 30)), (5, cr))
    A["dashb"] = keys((3, tl(cl(at(py=4, lean=-10, px=-8, nhp=-30, nkn=10, fhp=20, fkn=30)), 40)), (5, cl(at(py=-6, lean=10, nkn=60, fkn=80))))
    A["dizzy"] = keys((12, tl(at(py=-6, lean=-8, head=22, twist=14, fsh=-50, fel=-20, nsh=-10, nel=-50, nkn=24, fkn=14, px=-2), 40)),
                      (12, tl(at(py=-3, lean=2, head=12, twist=-10, fsh=-60, fel=-10, nsh=-20, nel=-40, nkn=14, fkn=28, px=1), -10)),
                      (10, at(py=-2, fsh=-40, nsh=-10)))

    KV = {}
    # ------------------------------------------------------------ the blades
    # CLAW SWIPE: the near blade out and across, fast; it snaps back in on the way home
    sw0 = bl(arm(at(twist=-14, lean=-2), "n", 14, 80, z=14, bend=90), 0.6, 30)
    sw1 = bl(arm(at(twist=24, lean=8, spin=8, px=3), "n", 44, 68, z=8, bend=20), 1.0, -10)
    KV["swipe"] = keys((2, sw0), (2, sw1), (6, ST))
    # CROSS SLASH: the far blade swept back across the body the other way
    cx0 = bl(arm(at(twist=20, lean=0), "f", 52, 80, bend=30), 0.6, 0, 40)
    cx1 = bl(arm(at(twist=-24, lean=12, px=3), "f", 34, 56, bend=40), 1.0, 0, -20)
    KV["cross"] = keys((2, cx0), (3, cx1), (7, ST))
    # DOUBLE BLADE STRIKE: both blades driven straight in together
    db0 = bl(arm(arm(at(lean=-4, twist=-6), "f", 30, 76, bend=90), "n", 18, 74, z=14, bend=90), 0.7, 30, 30)
    db1 = bl(arm(arm(at(lean=16, twist=8, px=5, fhp=10), "f", 56, 60, bend=4), "n", 50, 58, z=10, bend=8), 1.0, 0, 0)
    KV["dblstrike"] = keys((3, db0), (3, db1), (3, db1), (9, ST))
    # DOUBLE BLADE LUNGE: he throws himself forward, both blades leading - a long reach and
    # a long way to come back from
    ln0 = bl(arm(arm(at(py=-10, lean=30, twist=-6, nkn=70, fkn=90), "f", 30, 50, bend=90), "n", 20, 48, z=14, bend=90), 0.7, 20, 20)
    ln1 = bl(arm(arm(at(py=-4, lean=40, px=14, fhp=30, fkn=24, nhp=-40, nkn=10), "f", 70, 58, bend=0), "n", 64, 56, z=10, bend=4), 1.0, 0, 0)
    KV["lunge"] = keys((4, ln0), (3, ln1), (4, ln1), (12, ST))
    # SKY RAKE: from low, both blades ripped up past the face; the anti-air, it launches
    sk0 = bl(arm(arm(at(py=-12, lean=34, nkn=80, fkn=100), "f", 36, 24, bend=40), "n", 24, 22, z=14, bend=40), 0.7, 20, 20)
    sk1 = bl(arm(arm(at(py=4, lean=-10, twist=10, px=4), "f", 46, 102, bend=20), "n", 36, 98, z=12, bend=30), 1.0, -20, -20)
    KV["skyrake"] = keys((3, sk0), (3, sk1), (3, sk1), (12, ST))
    # GUT RIP: from the crouch, the near blade hooked up into the belly
    gr1 = bl(arm(at(py=-10, lean=30, px=4, nkn=70, fkn=90), "n", 46, 46, z=10, bend=50), 1.0, -40)
    KV["guts"] = keys((2, cr), (3, gr1), (8, cr))
    # LOW CLAW RAKE: down on all fours, the lead claws raked through the ankles
    rk1 = arm(at(px=4, **FOURS), "f", 56, 6, bend=0)
    KV["rake"] = keys((2, cr), (3, rk1), (8, cr))

    # ------------------------------------------------------------ the jaws, the feet, the tail
    # LUNGING BITE: the head thrown forward, the jaws snapping shut on the face
    lb0 = cl(at(lean=-8, head=-20, px=-2))
    lb1 = cl(at(lean=28, head=-40, px=10, fhp=20, fkn=30, nhp=-30, nkn=30), wx=-8, wy=-10)
    KV["bite"] = keys((3, lb0), (3, lb1), (2, lb1), (10, ST))
    # SNAP BITE: short and close, the head darting in and out
    sb1 = cl(at(lean=20, head=-40, px=3), wx=-4, wy=-6)
    KV["snapbite"] = keys((2, cl(at(lean=-4, head=-14))), (2, sb1), (6, ST))
    # RAKING TALON: the rear foot's claws slashed up into the body
    tk0 = ab(at(lean=10), nhp=60, nkn=120, nan=30)
    tk1 = leg(at(lean=-4, px=3), "n", 44, 46, bend=20)
    KV["talon"] = keys((3, cl(tk0)), (2, cl(tk1)), (3, cl(tk0)), (6, ST))
    # TAIL LASH: a turn of the hips and the tail whips up and over at the head
    ta0 = tl(cl(at(twist=-30, spin=-20, lean=10)), -20)
    ta1 = tl(cl(at(twist=30, spin=40, lean=16, px=2)), 200)
    ta2 = tl(cl(at(twist=20, spin=30, lean=14, px=2)), 150)
    KV["tail"] = keys((3, ta0), (3, ta1), (3, ta2), (10, ST))
    # TAIL SWEEP: low, the tail scythed round along the floor; it knocks them down
    ts0 = tl(arm(arm(at(twist=-30, spin=-20, **FOURS), "f", 40, 8, bend=20), "n", 26, 8, bend=30), -30)
    ts1 = tl(arm(arm(at(twist=30, spin=70, **FOURS), "f", 40, 8, bend=20), "n", 26, 8, bend=30), 140)
    KV["tailsweep"] = keys((3, ts0), (3, ts1), (3, ts1), (11, cr))
    # POUNCE: a short spring forward, both claws coming down on the shoulders
    po0 = cl(at(py=-14, lean=30, nkn=80, fkn=100))
    po1 = bl(arm(arm(at(py=12, lean=20, px=10, nhp=40, nkn=90, fhp=60, fkn=100), "f", 50, 90, bend=40), "n", 40, 88, z=12, bend=40), 0.8, 60, 60)
    po2 = bl(arm(arm(at(py=-6, lean=40, px=16, nkn=60, fkn=80), "f", 54, 52, bend=20), "n", 46, 50, z=12, bend=20), 1.0, 20, 20)
    KV["pounce"] = keys((3, po0), (4, po1), (3, po2), (3, po2), (10, ST))

    # ------------------------------------------------------------ combinations (linkers)
    # FERAL FLURRY: the blades alternating, near, far, near - claws everywhere
    KV["flurry"] = keys((2, sw0), (2, sw1), (2, cx0), (2, cx1), (2, sw0), (2, sw1), (8, ST))
    # REND: both blades crossed through the body, then the jaws
    KV["rend"] = keys((2, db0), (2, db1), (2, cx0), (2, cx1), (2, lb0), (3, lb1), (9, ST))
    # CRAWLING LUNGE: flat on all fours he shoots in under the guard, rakes the legs and comes
    # up with both blades through the chin; it launches
    cl0 = arm(arm(at(px=8, **FOURS), "f", 60, 8, bend=0), "n", 40, 8, bend=10)
    cl1 = bl(arm(arm(at(py=4, lean=-6, px=14), "f", 60, 100, bend=20), "n", 50, 96, z=12, bend=30), 1.0, -20, -20)
    KV["crawl"] = keys((3, cr), (3, cl0), (3, cl0), (3, cl1), (3, cl1), (12, ST))

    # ------------------------------------------------------------ HUNTER'S AMBUSH
    # Departure: he sinks and springs up and back off the top of the screen (the engine
    # carries him away and keeps him hidden); this anim is the crouch and the leap
    am0 = tl(cl(at(py=-18, lean=40, head=-30, nkn=90, fkn=110)), 0)
    am1 = tl(cl(at(py=10, lean=-30, head=-10, px=-6, nhp=-40, nkn=10, fhp=10, fkn=20), wy=10), 60)
    am2 = tl(cl(at(py=10, lean=-60, head=0, px=-8, nhp=40, nkn=120, fhp=60, fkn=130), wy=14), 80)
    KV["ambush"] = keys((6, am0), (3, am1), (6, am2), (60, am2))   # (he is gone long before the end: the engine drops him in at AMB_LEN)
    # The opener, dropping in behind them: a back-handed rake of both blades as he lands,
    # then the lead claw driven forward through them.  A combo opener.
    ao0 = bl(arm(arm(at(py=-12, lean=30, nkn=80, fkn=100, twist=-20), "f", 20, 84, bend=60), "n", 10, 80, z=14, bend=60), 1.0, 40, 40)
    ao1 = bl(arm(arm(at(py=-8, lean=26, twist=24, px=4), "f", 50, 46, bend=10), "n", 44, 44, z=10, bend=20), 1.0, -10, -10)
    ao2 = bl(arm(at(lean=20, twist=-20, px=8, fhp=10), "f", 60, 64, bend=0), 1.0, 0, 0)
    KV["ambhit"] = keys((3, ao0), (3, ao1), (3, ao0), (3, ao2), (10, ST))

    # ------------------------------------------------------------ air
    AIR = dict(nhp=60, nkn=120, fhp=80, fkn=130, nan=30, fan=30, lean=30)
    # AERIAL CLAW: both blades brought down from over the head as he drops
    jc0 = bl(arm(arm(at(**AIR), "f", 40, 100, bend=60), "n", 30, 98, z=12, bend=60), 0.8, 40, 40)
    jc1 = bl(arm(arm(at(**dict(AIR, lean=44)), "f", 54, 40, bend=10), "n", 46, 38, z=12, bend=20), 1.0, 0, 0)
    KV["jclaw"] = keys((2, cl(at(**AIR))), (3, jc0), (3, jc1), (8, cl(at(**AIR))))
    # JUMPING BITE: the jaws out ahead of him in the air
    jb1 = cl(at(**dict(AIR, lean=50, head=-40)), wx=-10, wy=-10)
    KV["jbite"] = keys((3, cl(at(**AIR))), (3, jb1), (3, jb1), (8, cl(at(**AIR))))
    # DIVING BLADES: arms out ahead like a stooping hawk, both blades leading
    jd1 = bl(arm(arm(at(**dict(AIR, lean=60)), "f", 64, 30, bend=0), "n", 58, 28, z=10, bend=4), 1.0, 0, 0)
    KV["jblades"] = keys((3, cl(at(**AIR))), (3, jd1), (3, jd1), (8, cl(at(**AIR))))

    # ------------------------------------------------------------ grapples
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
    # SAVAGE HURL: both claws hooked into the shoulders, he heaves them up over his head
    # and hurls them down behind him
    hu0 = arm(arm(at(lean=10, px=4), "f", 52, 74, bend=20), "n", 46, 72, z=12, bend=30)
    hu1 = arm(arm(at(lean=-10, py=4, nkn=30, fkn=40), "f", 40, 100, bend=30), "n", 34, 98, z=12, bend=30)
    hu2 = arm(arm(at(lean=-40, py=6, head=-20, nkn=20, fkn=30), "f", 10, 112, bend=30), "n", 4, 110, z=12, bend=30)
    hu3 = arm(arm(at(lean=30, py=-8, head=10, nkn=60, fkn=70), "f", -20, 40, bend=40), "n", -24, 38, z=12, bend=40)
    KV["hurl"] = keys((4, hu0), (6, hu1), (5, hu2), (5, hu3), (6, hu3), (12, ST))
    v_hu = [
        (V(lean=-10, head=-20, nsh=40, nel=40, fsh=40, fel=40, nkn=16, fkn=20), ("j", 1, HANDS, 4, -2)),
        (rot(V(head=-20, nsh=80, nel=20, fsh=80, fel=20, nkn=20, fkn=30), -40), ("j", 1, HANDS, 2, 4)),
        (rot(V(head=-20, nsh=120, nel=20, fsh=120, fel=20, nkn=20, fkn=30), -150), ("j", 1, HANDS, 0, 8)),
        (rot(V(head=-10, nsh=150, nel=30, fsh=160, fel=30, nkn=20, fkn=30), -94), ("floor", -40)),
        ("down", ("floor", -40)),
    ]
    # PREDATOR'S FEAST: a lunge; the claws catch the shoulders, the blades rake the chest
    # twice, the jaws close on the neck and he tears loose and throws them down
    fe0 = bl(arm(arm(at(py=-6, lean=36, px=12, fhp=30, fkn=24, nhp=-40, nkn=10), "f", 66, 70, bend=10), "n", 60, 68, z=10, bend=10), 0.5, 40, 40)
    fe1 = bl(arm(arm(at(lean=16, px=6), "f", 50, 72, bend=40), "n", 44, 70, z=12, bend=40), 1.0, 60, 60)
    fe2 = bl(arm(arm(at(lean=20, px=6, twist=20), "f", 46, 56, bend=60), "n", 40, 74, z=12, bend=40), 1.0, 30, 60)
    fe3 = bl(arm(arm(at(lean=20, px=6, twist=-20), "f", 50, 74, bend=40), "n", 38, 54, z=12, bend=60), 1.0, 60, 30)
    fe4 = bl(arm(arm(at(lean=36, head=-44, px=10), "f", 50, 70, bend=40), "n", 44, 68, z=12, bend=40), 0.6, 60, 60)
    fe5 = bl(arm(arm(at(lean=-10, head=-10, px=4, twist=-30), "f", 20, 60, bend=60), "n", 10, 56, z=12, bend=60), 0.3, 60, 60)
    KV["feast"] = keys((5, cl(at(py=-12, lean=30, nkn=80, fkn=100))), (4, fe0), (4, fe1), (4, fe2), (4, fe3), (6, fe4), (6, fe4), (5, fe5), (12, ST))
    VF = dict(nsh=30, nel=60, fsh=30, fel=60, nkn=20, fkn=24)
    v_fe = [
        (V(lean=-10, head=-14, **VF), ("j", 1, HANDS, 6, -4)),
        (V(lean=-14, head=-24, **VF), ("j", 1, HANDS, 6, -4)),
        (V(lean=-4, head=10, twist=-14, **VF), ("j", 1, HANDS, 6, -4)),
        (V(lean=-4, head=10, twist=14, **VF), ("j", 1, HANDS, 6, -4)),
        (V(lean=-20, head=-40, **VF), ("j", 1, HANDS, 6, -2)),
        (V(lean=-20, head=-44, **VF), ("j", 1, HANDS, 6, -2)),
        (rot(V(head=-10, nsh=150, nel=30, fsh=160, fel=30, nkn=20, fkn=30), -94), ("floor", 34)),
        ("down", ("floor", 34)),
    ]

    # ------------------------------------------------------------ Fatality: PREDATOR'S DOMINION
    # He stalks low around the beaten fighter, the blades sliding out.  He springs onto them
    # and drives them to their knees; the blades go in and out of the body from both sides;
    # he takes the head in both claws, the jaws open over the neck - and close.  He tears
    # the head away (v_decap) and rears up to his full height and roars.
    fs0 = bl(cl(at(**FOURS), wx=-6), 0.0)
    fs1 = bl(tl(cl(at(px=-4, **FOURS), wx=-6), 30), 1.0, 30, 30)
    KV["fat_stalk"] = keys((10, fs0), (10, fs1), (10, fs0), (10, fs1))
    KV["fat_pounce"] = keys((0, fs1), (4, bl(po1, 1.0, 60, 60)), (4, bl(po2, 1.0, 20, 20)), (8, bl(po2, 1.0, 20, 20)))
    fg = bl(arm(arm(at(lean=24, head=-30, px=6), "f", 44, 64, bend=40), "n", 38, 62, z=12, bend=40), 1.0, 60, 60)
    KV["fat_grip"] = keys((0, po2), (8, fg), (14, fg))
    fbt = bl(arm(arm(at(lean=46, head=-50, px=10), "f", 46, 60, bend=40), "n", 40, 58, z=12, bend=40), 1.0, 60, 60)
    fbt2 = bl(arm(arm(at(lean=-10, head=-20, px=0, twist=-20), "f", 30, 90, bend=40), "n", 24, 88, z=12, bend=40), 1.0, 60, 60)
    KV["fat_bite"] = keys((0, fg), (4, fbt), (10, fbt), (6, fbt2), (20, fbt2))
    KV["fat_roar"] = A["win"]

    M = F.M
    BLADE = (12, 6, 9, 9)          # around a blade's tip
    CLAW = (10, 10, 9, 9)          # around the claws: wide arcs
    JAWS = (6, 12, 6, 6)           # the jaws: small, out in front of the head
    TAIL = (12, 10, 10, 10)        # the barb
    moves = [
        M("swipe",      "Y",                KV["swipe"],     18, 0,  6, 0,  3, 3, "CLAW SWIPE", box=BLADE, blade=True),
        M("cross",      "X swipe>X",        KV["cross"],     19, 0, 11, 0, -2, 4, "CROSS SLASH", box=BLADE, blade=True),
        M("dblstrike",  "cross>Y",          KV["dblstrike"], 18, 1, 13, 1, -6, 6, "DOUBLE BLADE STRIKE", box=BLADE, blade=True),
        M("talon",      "B cross>B",        KV["talon"],     12, 1,  9, 0, -2, 3, "RAKING TALON", box=CLAW),
        M("tail",       "A dblstrike>A",    KV["tail"],      17, 0, 13, 0, -6, 2, "TAIL LASH", box=TAIL),
        M("lunge",      "fX rake>X",        KV["lunge"],     18, 1, 15, 0, -12, 16, "DOUBLE BLADE LUNGE", box=BLADE, blade=True),
        M("bite",       "fY",               KV["bite"],       3, 0, 13, 0, -8, 10, "LUNGING BITE", box=JAWS),
        M("pounce",     "fB",               KV["pounce"],    18, 1, 12, 0, -6, 12, "POUNCE", box=BLADE, blade=True),
        M("flurry",     "fA",               KV["flurry"],    18, 0, 5, 0, -2, 4, "FERAL FLURRY", box=BLADE, blade=True, kind=F.KIND_LINK,
          hits=[1, 3, 5], joints=[18, 19, 18]),
        M("snapbite",   "bY",               KV["snapbite"],   3, 0,  8, 0, -1, 3, "SNAP BITE", box=JAWS),
        M("skyrake",    "bX",               KV["skyrake"],   18, 0, 13, 2, -12, 2, "SKY RAKE", box=(12, 10, 10, 14), blade=True),
        M("rend",       "bB",               KV["rend"],      18, 1, 5, 0, -2, 4, "REND", box=BLADE, blade=True, kind=F.KIND_LINK,
          hits=[1, 3, 5], joints=[18, 19, 3], levels=[1, 0, 0]),
        M("ambush",     "bA",               KV["ambush"],     0, 0,  0, 0, -20, 0, "HUNTER'S AMBUSH"),
        M("ambhit",     "",                 KV["ambhit"],    18, 1,  9, 0, -2, 6, "AMBUSH RAKE", box=CLAW, blade=True, kind=F.KIND_OPEN,
          hits=[1, 3], joints=[18, 19]),
        M("rake",       "dY",               KV["rake"],       9, 2,  8, 0, -2, 4, "LOW CLAW RAKE", box=CLAW),
        M("guts",       "dX",               KV["guts"],      18, 1, 11, 0, -4, 3, "GUT RIP", box=BLADE, blade=True),
        M("tailsweep",  "dB",               KV["tailsweep"], 17, 2, 11, 3, -12, 0, "TAIL SWEEP", box=(14, 12, 6, 6)),
        M("crawl",      "dA",               KV["crawl"],     18, 2, 9, 2, -12, 10, "CRAWLING LUNGE", box=BLADE, blade=True, kind=F.KIND_END,
          hits=[2, 4], joints=[9, 18], levels=[2, 0]),
        M("hurl",       "L",                KV["hurl"],       9, 9, 20, 1, 0, 0, "SAVAGE HURL"),
        M("feast",      "fL",               KV["feast"],      9, 9, 26, 1, 0, 14, "PREDATOR'S FEAST"),
        # the combo grammar: auto-doubles
        F.AD("Y", KV["swipe"],     18, 0, 4, "DOUBLE SWIPE", box=BLADE, blade=True),
        F.AD("X", KV["cross"],     19, 0, 7, "DOUBLE CROSS", box=BLADE, blade=True),
        F.AD("B", KV["talon"],     12, 1, 5, "DOUBLE TALON", box=CLAW),
        F.AD("A", KV["tail"],      17, 0, 6, "DOUBLE LASH", box=TAIL),
        # air
        M("jclaw",      "jY",               KV["jclaw"],     18, 1, 12, 0, 0, 0, "AERIAL CLAW", box=BLADE, blade=True),
        M("jbite",      "jX",               KV["jbite"],      3, 1, 11, 0, 0, 0, "JUMPING BITE", box=JAWS),
        M("jblades",    "jB jA",            KV["jblades"],   18, 1, 12, 0, 0, 0, "DIVING BLADES", box=BLADE, blade=True),
        # the Fatality's pieces
        M("fat_stalk",  "", KV["fat_stalk"],  9, 9, 0, 0, 0, 0, "-"),
        M("fat_pounce", "", KV["fat_pounce"], 18, 1, 0, 0, 0, 0, "-"),
        M("fat_grip",   "", KV["fat_grip"],   9, 9, 0, 0, 0, 0, "-"),
        M("fat_bite",   "", KV["fat_bite"],   3, 9, 0, 0, 0, 0, "-"),
        M("fat_roar",   "", KV["fat_roar"],   9, 9, 0, 0, 0, 0, "-"),
    ]
    by = {m["name"]: m for m in moves}
    by["hurl"]["grab"] = dict(vkeys=v_hu, impacts=[3])
    by["feast"]["grab"] = dict(vkeys=v_fe, impacts=[2, 3, 4, 7])
    by["ambush"]["ambush"] = True
    for m in moves:
        if "grab" in m: assert len(m["grab"]["vkeys"]) == len(m["keys"]) - 1, m["name"]
    return A, moves, KV

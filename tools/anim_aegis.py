#!/usr/bin/env python3
"""AEGIS-09's animation set: The Machine, a purpose-built combat android (sculpt.py standard).

Written like anim_vark.py: poses are changes from her stance; strikes place a fist, a
blade tip or a foot by target, x forward from the pelvis and y up from the floor.  Stance
(upright, still): pelvis (0, 49), chest (1, 71), head (2, 83); the near hand guarding the
body (8, 68), the far hand out front (25, 76).  An opponent at exchange distance has the
chin near (38, 72), ribs near (36, 54), thigh near (36, 28).

Her legs: the FAR leg is the front one, the NEAR leg the rear one; the far arm leads.

THE PLASMA BLADES  (fighters.gun_joints "blades") one out of each forearm housing past the
    fist: joint 18 the near blade's tip, 19 the far one's.  "gun" is how far out they are
    (0 retracted: not drawn; 1 full length).  Both deploy together (the model has one
    extension for both), so a move that wants one blade turns the other one away
    (gunrot / gunrot2: each blade's angle off its forearm).  Blade strikes hit at the tips.
THE RHYTHM  Precision then force: blade work is fast and exact (short keys, the blades out
    for the cut and back in after it), hydraulic blows are wound up with a visible hitch and
    released all at once (a held key, then one very short one), with the blades retracted.
THE MACHINE AT REST  Her idle is near-stillness broken by tiny, unnaturally precise head
    adjustments (snaps of a few degrees between holds), the hands closing and opening, and
    now and then a blade emitter cycling (the blades flick a fraction out and back in).
SYSTEM OVERRIDE  bA: the activation (engine: src/inter.s ovr*) - she locks rigid, arms
    spread, head back, the energy flaring through her (palette), then snaps back to guard.
    While it lasts some strings get extra follow-ups (moves marked ovr: only in the
    override input table).
"""
import math

def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "AEGIS-09"][0]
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
        """the blades: g how far out, n / f each one's angle off its forearm (drawn in, both
        turn right back, as in her stance: so they never sweep through her on the way in)"""
        if g <= 0.0: n = f = 170.0
        q = dict(q); q["gun"] = g; q["gunrot"] = float(n); q["gunrot2"] = float(f); return q

    def gd(q, wx=0.0, wy=0.0):
        """her guard wherever the body is: the lead hand out, the rear hand at the body"""
        dx = q["px"] - S["px"] + wx; dy = q["py"] - S["py"] + wy
        q = arm(q, "f", 25 + dx, 76 + dy, bend=64)
        return arm(q, "n", 8 + dx, 68 + dy, bend=108)

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]
    ST = gd(at())
    # a blade turned right back (160 degrees or more) stays retracted (fighters.gun_joints): so a
    # move can deploy one blade alone
    AWAY = 170.0

    # ------------------------------------------------------------ stance, movement, reactions
    A = {}
    # near-stillness: a hold, a tiny exact snap of the head, a hold; the hands close and
    # open; once a cycle the emitters flick the blades a fraction out and back in
    h0 = ST
    h1 = gd(at(head=3))
    h2 = gd(at(head=-2, twist=1))
    h3 = gd(at(head=1), wx=0.5, wy=0.5)
    fl = bl(gd(at(head=1)), 0.18, 0, 0)
    A["idle"] = keys((16, h0), (1, h1), (14, h1), (1, h2), (12, h2), (1, h3), (6, h3), (1, fl), (2, fl), (1, h3), (10, h3), (1, h0))
    # forward: a precise, even glide - short steps, no bounce, the guard dead still
    w0 = gd(at(px=1.0, py=-0.4, nhp=-14, nkn=14, fhp=24, fkn=20))
    w1 = gd(at(px=2.0, py=-0.4, nhp=-4, nkn=20, fhp=14, fkn=26))
    A["walkf"] = keys((6, w0), (6, w1))
    A["walkb"] = keys((6, gd(at(px=-1.0, py=-0.4, nhp=-8, nkn=20, fhp=26, fkn=20))), (6, gd(at(px=-2.0, py=-0.4, nhp=-14, nkn=12, fhp=18, fkn=28))))
    A["sidestep"] = keys((3, gd(at(py=-3, pz=7))), (3, gd(at(py=-1))))
    cr = gd(at(py=-16, lean=10, nhp=34, nkn=70, fhp=60, fkn=80), wy=-12)
    A["crouch"] = keys((1, cr))
    # guard: both housings up across the head and body, edge on
    g = at(lean=-2, head=-6, twist=6)
    g = arm(arm(g, "f", 26, 84, bend=130, elbow=(26, 64)), "n", 22, 76, z=12, bend=130, elbow=(20, 58))
    A["guard"] = keys((1, g))
    cg = arm(arm(cr, "f", 24, 64, bend=130, elbow=(24, 46)), "n", 20, 58, z=12, bend=130, elbow=(18, 42))
    A["cguard"] = keys((1, cg))
    # hit: no flinch, a hard mechanical jolt back, then a precise return
    A["hit"] = keys((2, at(lean=-12, head=-24, twist=-10, px=-3, fsh=-24, nsh=-14)), (2, at(lean=-12, head=-24, twist=-10, px=-3, fsh=-24, nsh=-14)),
                    (7, gd(at(lean=-3, head=-4, px=-2))))
    A["hitlow"] = keys((2, at(py=-5, lean=14, head=8, px=-2, fsh=-18, nsh=-18, fhp=-10, fkn=16)), (2, at(py=-5, lean=14, head=8, px=-2, fsh=-18, nsh=-18, fhp=-10, fkn=16)),
                       (7, gd(at(py=-2, lean=4))))
    A["fall"] = keys((6, at(py=-10, lean=-60, spin=20, head=-14, px=-8, nsh=80, nel=-40, fsh=40, fel=-30, nhp=50, fhp=30)),
                     (8, at(py=-28, lean=-96, spin=38, head=-6, px=-16, nsh=110, nel=-50, fsh=80, fel=-40, nhp=70, nkn=40, fhp=80, fkn=10)))
    down = at(py=-32, lean=-98, spin=38, head=8, px=-16, nsh=120, nel=-60, fsh=90, fel=-60, nhp=78, nkn=34, fhp=86, fkn=12, nan=-20, fan=-50)
    A["down"] = keys((1, down))
    A["ko"] = keys((1, dict(down, head=S["head"] + 22, nsh=S["nsh"] + 140, fsh=S["fsh"] + 90)))
    # up like a machine: straight up from the floor with no effort, as if hauled by a wire
    A["getup"] = keys((0, down), (6, at(py=-26, lean=-40, spin=10, px=-8, nhp=70, nkn=110, fhp=60, fkn=100)),
                      (8, at(py=-12, lean=6, nhp=40, nkn=60, fhp=40, fkn=60)), (6, ST))
    A["launched"] = keys((6, at(lean=-44, head=-26, spin=10, nsh=70, nel=-30, fsh=40, fel=-40, nhp=30, nkn=40, fhp=40, fkn=60)),
                         (10, at(lean=-80, head=-12, spin=30, nsh=100, nel=-40, fsh=70, fel=-40, nhp=50, nkn=30, fhp=60, fkn=50)))
    A["thrown"] = keys((8, at(py=10, lean=-60, spin=20, nsh=110, fsh=80, nhp=40, fhp=20, nkn=30, fkn=40)),
                       (8, at(py=0, lean=-96, spin=38, nsh=130, fsh=100, nhp=70, fhp=70, nkn=20, fkn=20)))
    # win: the blades out, a precise flourish crossing them, then they retract and she
    # turns her head a few exact degrees toward the beaten fighter
    w0 = bl(arm(arm(at(lean=-2), "f", 40, 80, bend=20), "n", 34, 78, z=12, bend=20), 1.0, -30, 30)
    w1 = bl(arm(arm(at(lean=-2, twist=10), "f", 18, 60, bend=60), "n", 14, 58, z=12, bend=60), 1.0, 60, -60)
    wr = arm(arm(at(lean=0, head=10), "f", 10, 46, bend=10), "n", 0, 46, z=10, bend=10)
    A["win"] = keys((0, ST), (6, w0), (4, w1), (20, w1), (1, bl(w1, 0.0, 60, -60)), (8, wr), (1, ab(wr, head=S["head"] + 4)),
                    (20, ab(wr, head=S["head"] + 4)), (1, ab(wr, head=S["head"] + 14)), (60, ab(wr, head=S["head"] + 14)))
    A["jump"] = keys((2, gd(at(py=-10, lean=10, nhp=30, nkn=60, fhp=50, fkn=70))),
                     (5, gd(at(py=6, lean=12, nhp=60, nkn=110, fhp=70, fkn=120, nan=30, fan=30), wy=-4)))
    # dashes: a thruster-straight glide forward, a snap back
    A["dashf"] = keys((3, gd(at(py=-6, lean=24, px=6, fhp=30, fkn=30, nhp=-30, nkn=40))), (5, ST))
    A["dashb"] = keys((3, gd(at(py=2, lean=-14, px=-8, nhp=-30, nkn=10, fhp=20, fkn=30))), (5, gd(at(py=-4, lean=4, nkn=40, fkn=50))))
    # dizzy: a malfunction - the head jerking, an arm dropping dead, the optics stuttering
    A["dizzy"] = keys((6, at(py=-4, lean=-6, head=26, twist=14, fsh=-60, fel=-20, nsh=-10, nel=-50, nkn=20, fkn=14, px=-2)),
                      (1, at(py=-4, lean=-6, head=-10, twist=14, fsh=-60, fel=-20, nsh=-10, nel=-50, nkn=20, fkn=14, px=-2)),
                      (10, at(py=-3, lean=2, head=-6, twist=-10, fsh=-70, fel=-10, nsh=-20, nel=-40, nkn=14, fkn=24, px=1)),
                      (1, at(py=-3, lean=2, head=18, twist=-10, fsh=-70, fel=-10, nsh=-20, nel=-40, nkn=14, fkn=24, px=1)),
                      (10, at(py=-2, fsh=-40, nsh=-10)))

    KV = {}
    # ------------------------------------------------------------ the blades: precision
    # DEPLOY SLASH: the far blade snaps out of the housing and cuts flat across, fast
    ds0 = bl(arm(at(twist=14), "f", 34, 84, bend=40), 0.5, AWAY, 30)
    ds1 = bl(arm(at(twist=-20, lean=6, px=3), "f", 44, 66, bend=6), 1.0, AWAY, -6)
    KV["slash"] = keys((1, ds0), (2, ds1), (1, ds1), (5, bl(ST, 0.0)))
    # RETURN CUT: the near blade, backhand, the other way
    rc0 = bl(arm(at(twist=-16), "n", 10, 82, z=14, bend=110), 0.6, 30, AWAY)
    rc1 = bl(arm(at(twist=22, lean=8, px=3), "n", 46, 64, z=8, bend=10), 1.0, -10, AWAY)
    KV["rcut"] = keys((1, rc0), (2, rc1), (1, rc1), (6, bl(ST, 0.0)))
    # TWIN CUT: both blades out at once and crossed through in an X
    tc0 = bl(arm(arm(at(lean=-4), "f", 30, 90, bend=60), "n", 24, 88, z=12, bend=60), 1.0, 40, 40)
    tc1 = bl(arm(arm(at(lean=14, px=4), "f", 44, 52, bend=10), "n", 40, 50, z=10, bend=10), 1.0, -20, -20)
    KV["twincut"] = keys((2, tc0), (2, tc1), (2, tc1), (9, bl(ST, 0.0)))
    # BLADE CASCADE (linker): the far blade across, the near one back, then both crossed through
    KV["cascade"] = keys((1, ds0), (2, ds1), (1, rc0), (2, rc1), (1, tc0), (2, tc1), (8, bl(ST, 0.0)))
    # EXTENDED THRUST: the signature - thrusters in her back fire, she shoots forward the length
    # of the arm and the far blade drives straight through
    et0 = bl(arm(at(py=-6, lean=10, twist=-10, nkn=40, fkn=50), "f", 14, 70, bend=100), 0.3, AWAY, 0)
    et1 = bl(arm(at(py=-4, lean=24, px=16, twist=14, fhp=34, fkn=26, nhp=-40, nkn=10), "f", 62, 70, bend=0), 1.0, AWAY, 0)
    KV["thrust"] = keys((4, et0), (2, et1), (4, et1), (10, bl(ST, 0.0)))
    # LOW BLADE SWEEP: she drops and the far blade sweeps the legs (trips)
    lb0 = bl(arm(at(py=-14, lean=20, twist=-20, nkn=60, fkn=70), "f", 20, 30, bend=60), 0.6, AWAY, 30)
    lb1 = bl(arm(at(py=-16, lean=24, twist=24, px=4, nkn=70, fkn=80), "f", 50, 10, bend=6), 1.0, AWAY, -10)
    KV["sweep"] = keys((2, lb0), (3, lb1), (2, lb1), (10, bl(cr, 0.0)))
    # SPINNING SWEEP: down on one knee, a full turn with both blades out low
    sp0 = bl(arm(arm(at(py=-18, twist=-40, spin=-30, nkn=80, fkn=90), "f", 20, 16, bend=30), "n", 0, 16, z=10, bend=30), 0.8, 0, 0)
    sp1 = bl(arm(arm(at(py=-18, twist=40, spin=90, nkn=80, fkn=90), "f", 46, 12, bend=4), "n", 36, 12, z=10, bend=4), 1.0, 0, 0)
    KV["spin"] = keys((3, sp0), (3, sp1), (3, sp1), (11, bl(cr, 0.0)))
    # RISING BLADES: from low, both blades swept up past her face (the anti-air: launches)
    rb0 = bl(arm(arm(at(py=-12, lean=16, nkn=50, fkn=60), "f", 30, 24, bend=40), "n", 22, 22, z=12, bend=40), 0.8, 20, 20)
    rb1 = bl(arm(arm(at(py=2, lean=-10, twist=8, px=3), "f", 42, 104, bend=20), "n", 34, 100, z=12, bend=30), 1.0, -20, -20)
    KV["rising"] = keys((3, rb0), (2, rb1), (3, rb1), (12, bl(ST, 0.0)))
    # BLADE PARRY: the far blade snaps up across her, edge out: catches a strike and cuts back
    bp = bl(arm(at(lean=-4, twist=10), "f", 26, 86, bend=120, elbow=(26, 66)), 1.0, AWAY, 70)
    bp1 = bl(arm(at(lean=8, twist=-16, px=3), "f", 46, 70, bend=10), 1.0, AWAY, -10)
    KV["parry"] = keys((1, bp), (8, bp), (2, bp1), (8, bl(ST, 0.0)))

    # ------------------------------------------------------------ the hydraulics: force
    # PISTON JAB: the lead fist straight out like a piston, blades in
    pj0 = arm(at(twist=-6), "f", 20, 74, bend=90)
    pj1 = arm(at(twist=10, lean=4, px=2), "f", 46, 74, bend=0)
    KV["jab"] = keys((1, pj0), (2, pj1), (5, ST))
    # HYDRAULIC CROSS: the rear fist; the elbow piston hitches, then fires
    hc0 = arm(at(twist=-20, lean=-4), "n", 0, 72, z=12, bend=120)
    hc1 = arm(at(twist=30, lean=8, px=4, spin=10), "n", 48, 72, z=6, bend=0)
    KV["cross"] = keys((3, hc0), (1, hc1), (3, hc1), (8, ST))
    # PISTON BARRAGE (linker): lead piston, rear piston, lead again - each one snapped out
    # straight and back, exact and even
    KV["barrage"] = keys((1, pj0), (2, pj1), (1, hc0), (2, hc1), (1, pj0), (2, pj1), (8, ST))
    # PISTON FIST: the heavy one - a held windup, the arm drawn right back, then a straight
    # piston punch that knocks them across the arena; the blades flick in for it
    pf0 = bl(arm(at(twist=-30, lean=-8, px=-2, nkn=20), "n", -10, 70, z=12, bend=110), 0.0)
    pf1 = arm(at(twist=36, lean=14, px=8, spin=12, fhp=30, fkn=24, nhp=-30, nkn=10), "n", 56, 70, z=6, bend=0)
    KV["pfist"] = keys((4, pf0), (1, pf1), (5, pf1), (12, ST))
    # PISTON UPPERCUT: the anti-air launcher - she sinks, the leg and arm pistons fire together
    pu0 = arm(at(py=-14, lean=14, twist=-10, nkn=50, fkn=60), "n", 14, 40, z=12, bend=100)
    pu1 = arm(at(py=6, lean=-8, twist=24, px=4, nkn=-6, fkn=0), "n", 38, 104, z=8, bend=20)
    KV["upper"] = keys((3, pu0), (1, pu1), (5, pu1), (12, ST))
    # PISTON GUT: low, the rear fist driven into the stomach
    pg0 = arm(cr, "n", 6, 40, z=12, bend=110)
    pg1 = arm(at(py=-12, lean=20, twist=24, px=4, nkn=50, fkn=60), "n", 44, 44, z=8, bend=0)
    KV["gut"] = keys((2, pg0), (1, pg1), (4, pg1), (8, cr))
    # PISTON KICK: a side kick fired straight from the hip
    pk0 = gd(ab(at(lean=-10, twist=-10), fhp=90, fkn=120))
    pk1 = gd(leg(at(lean=-16, px=4, twist=-14), "f", 52, 44, bend=0))
    KV["kick"] = keys((3, pk0), (1, pk1), (4, pk1), (8, ST))
    # AXE KICK: the far leg straight up past her head and down on the skull (overhead)
    ax0 = gd(leg(at(lean=-14, py=2), "f", 30, 104, bend=6))
    ax1 = gd(leg(at(lean=6, px=4), "f", 44, 46, bend=10))
    KV["axe"] = keys((4, ax0), (2, ax1), (2, ax1), (10, ST))
    # RAM DRIVE: the thrusters again - she shoots in shoulder first and the housing slams them
    rd0 = gd(at(py=-6, lean=24, twist=-30, px=-2, nkn=40, fkn=50))
    rd1 = arm(at(py=-4, lean=30, twist=-40, px=18, fhp=30, fkn=30, nhp=-40, nkn=10), "f", 34, 60, bend=120)
    KV["ram"] = keys((4, rd0), (2, rd1), (4, rd1), (12, ST))

    # ------------------------------------------------------------ System Override
    # She locks: arms out and rigid, head tipped back, the energy flaring through her;
    # a held shudder (two alternating near-identical poses), then a snap back to guard.
    # The engine starts the override at the end of the shudder (OVR_ARM ticks in).
    # (kept inside the Super FX strip: nothing much further back than her hair, or it is clipped)
    so0 = bl(arm(arm(at(lean=-4, head=-14), "f", 36, 76, bend=10), "n", 18, 58, z=16, bend=40), 0.4, 0, 0)
    so1 = bl(arm(arm(at(lean=-6, head=-20, py=2), "f", 38, 88, bend=6), "n", 22, 50, z=18, bend=30), 1.0, -20, 30)
    so2 = bl(arm(arm(at(lean=-5, head=-18, py=2, twist=2), "f", 38, 87, bend=6), "n", 22, 51, z=18, bend=30), 1.0, -18, 28)
    KV["override"] = keys((6, so0), (4, so1), (2, so2), (2, so1), (2, so2), (2, so1), (2, so2), (4, so1), (3, bl(ST, 0.6)), (5, bl(ST, 0.0)))

    # ------------------------------------------------------------ override-only follow-ups
    # OVERLOAD STRIKE (after the Piston Fist): the other arm's piston fires too - a second
    # straight blow that launches them
    ol0 = arm(at(twist=36, lean=14, px=8, spin=12, fhp=30, fkn=24, nhp=-30, nkn=10), "f", 30, 64, bend=110)
    ol1 = arm(at(twist=-10, lean=18, px=14, fhp=30, fkn=24, nhp=-30, nkn=10), "f", 64, 90, bend=10)
    KV["overload"] = keys((2, ol0), (1, ol1), (5, ol1), (12, ST))
    # BURST CUTS (after the Extended Thrust): the blades a blur - three cuts, alternating
    KV["burst"] = keys((1, bl(ds0, 1.0, AWAY, 30)), (2, ds1), (1, bl(rc0, 1.0, 30, AWAY)), (2, rc1),
                       (1, bl(ds0, 1.0, AWAY, 30)), (2, ds1), (8, bl(ST, 0.0)))
    # FLASH RISE (after the Low Blade Sweep): up from the floor with both blades (launches)
    KV["flash"] = keys((1, rb0), (2, rb1), (3, rb1), (10, bl(ST, 0.0)))

    # ------------------------------------------------------------ air
    AIR = dict(nhp=60, nkn=110, fhp=70, fkn=120, nan=30, fan=30, lean=14)
    # AERIAL CUT: the far blade out and down across as she drops
    ac0 = bl(arm(at(**AIR), "f", 30, 100, bend=60), 0.6, AWAY, 40)
    ac1 = bl(arm(at(**dict(AIR, lean=30)), "f", 48, 44, bend=10), 1.0, AWAY, 0)
    KV["jcut"] = keys((2, gd(at(**AIR))), (2, ac0), (3, ac1), (8, bl(gd(at(**AIR)), 0.0)))
    # DIVING PISTON: both fists driven down
    dp1 = arm(arm(at(**dict(AIR, lean=40)), "f", 50, 30, bend=0), "n", 44, 28, z=10, bend=4)
    KV["jpiston"] = keys((3, gd(at(**AIR))), (1, dp1), (4, dp1), (8, gd(at(**AIR))))
    # AERIAL KICK: the far leg straight out
    ak1 = gd(leg(at(**dict(AIR, lean=-10)), "f", 54, 40, bend=0))
    KV["jkick"] = keys((3, gd(at(**AIR))), (2, ak1), (3, ak1), (8, gd(at(**AIR))))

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
    HAND = (6,)
    # COMPRESSION SLAM: the hydraulic hand closes on the throat, lifts them off the floor at
    # arm's length, holds a moment, and slams them down
    cs0 = arm(at(lean=6, px=4), "n", 40, 74, z=8, bend=20)
    cs1 = arm(at(lean=-6, py=2), "n", 36, 96, z=8, bend=20)
    cs2 = arm(at(lean=-6, py=2, head=-6), "n", 36, 98, z=8, bend=20)
    cs3 = arm(at(lean=34, py=-14, nkn=50, fkn=60), "n", 40, 20, z=8, bend=20)
    KV["slam"] = keys((4, cs0), (6, cs1), (6, cs2), (2, cs3), (6, cs3), (12, ST))
    VT = dict(nsh=56, nel=120, fsh=50, fel=128)
    v_sl = [
        (V(lean=-6, head=-20, **VT), ("j", 1, HAND, 4, -4)),
        (V(lean=-8, head=-26, nkn=6, fkn=10, nan=-30, fan=-30, **VT), ("j", 1, HAND, 4, -6)),
        (V(lean=-8, head=-28, nkn=10, fkn=16, nan=-36, fan=-36, **VT), ("j", 1, HAND, 4, -6)),
        (rot(V(head=-10, nsh=150, nel=30, fsh=160, fel=30, nkn=20, fkn=30), -94), ("floor", 34)),
        ("down", ("floor", 34)),
    ]
    # PISTON BREAKER: grabs both shoulders, drives a piston knee into the body twice and
    # throws them away over her hip
    pb0 = arm(arm(at(lean=8, px=4), "f", 44, 76, bend=30), "n", 40, 74, z=10, bend=30)
    pb1 = arm(arm(ab(at(lean=12, px=6), nhp=80, nkn=90), "f", 44, 74, bend=30), "n", 40, 72, z=10, bend=30)
    pb2 = arm(arm(at(lean=-10, twist=-40, spin=-30, px=4), "f", 10, 80, bend=40), "n", 4, 78, z=10, bend=40)
    KV["breaker"] = keys((4, pb0), (3, pb1), (3, pb0), (3, pb1), (6, pb2), (6, pb2), (12, ST))
    VB2 = dict(nsh=30, nel=60, fsh=30, fel=60, nkn=20, fkn=24)
    v_pb = [
        (V(lean=-8, head=-14, **VB2), ("j", 1, (6, 9), 6, -4)),
        (V(lean=24, head=20, px=-2, **VB2), ("j", 1, (6, 9), 6, -4)),
        (V(lean=-8, head=-14, **VB2), ("j", 1, (6, 9), 6, -4)),
        (V(lean=26, head=22, px=-2, **VB2), ("j", 1, (6, 9), 6, -4)),
        (rot(V(head=-10, nsh=120, nel=20, fsh=120, fel=20, nkn=20, fkn=30), -150), ("j", 1, (6, 9), -4, 8)),
        (rot(V(head=-10, nsh=150, nel=30, fsh=160, fel=30, nkn=20, fkn=30), -94), ("floor", -40)),
    ]

    # ------------------------------------------------------------ Fatality: TERMINATION PROTOCOL
    # The blades slide out with a precise head tilt; she closes the distance in one glide,
    # the hydraulic hand locks on the throat; piston blows to the body; the far blade
    # through the chest; then both blades scissor through the neck.  She retracts the
    # blades and tilts her head, exactly, toward what is left.
    ft0 = bl(gd(at(head=8)), 1.0, -10, -10)
    ft1 = bl(gd(at(head=-2)), 1.0, -10, -10)
    KV["fat_deploy"] = keys((0, ST), (6, bl(ST, 0.4)), (6, ft0), (1, ft1), (20, ft1))
    fs = bl(arm(arm(at(lean=8, px=6), "n", 40, 76, z=8, bend=20), "f", 20, 70, bend=90), 1.0, 0, AWAY)
    KV["fat_seize"] = keys((0, ft1), (4, fs), (14, fs))
    fi0 = bl(arm(arm(at(lean=8, px=6), "n", 40, 76, z=8, bend=20), "f", 10, 66, bend=110), 1.0, 0, 0)
    fi1 = bl(arm(arm(at(lean=14, px=8, twist=10), "n", 40, 76, z=8, bend=20), "f", 46, 62, bend=0), 1.0, 0, 0)
    KV["fat_impale"] = keys((0, fs), (6, fi0), (2, fi1), (16, fi1))
    # the chopping: four cuts timed to the victim's pieces (fighters.CHOP: frames 6, 16, 28, 44):
    # the near blade down through the near shoulder, the far blade back through the far one,
    # a low spin through both hips, both blades scissored through the neck; then the blades in
    # and the exact head tilt
    c1a = bl(arm(arm(at(lean=-6), "n", 26, 100, z=12, bend=60), "f", 20, 70, bend=90), 1.0, 30, AWAY)
    c1b = bl(arm(arm(at(lean=12, px=4, twist=14), "n", 40, 50, z=8, bend=10), "f", 20, 70, bend=90), 1.0, -10, AWAY)
    c2a = bl(arm(arm(at(lean=-4, twist=16), "f", 22, 96, bend=60), "n", 14, 66, z=12, bend=100), 1.0, AWAY, 30)
    c2b = bl(arm(arm(at(lean=12, px=4, twist=-16), "f", 46, 56, bend=10), "n", 14, 66, z=12, bend=100), 1.0, AWAY, -10)
    c3a = bl(arm(arm(at(py=-12, twist=-40, spin=-30, nkn=50, fkn=60), "f", 20, 40, bend=30), "n", 4, 40, z=10, bend=30), 1.0, 0, 0)
    c3b = bl(arm(arm(at(py=-12, twist=40, spin=60, nkn=50, fkn=60), "f", 48, 44, bend=4), "n", 38, 44, z=10, bend=4), 1.0, 0, 0)
    KV["fat_chop"] = keys((0, fi1), (4, c1a), (2, c1b), (6, c1b), (2, c2a), (2, c2b), (8, c2b), (2, c3a), (2, c3b), (8, c3b),
                          (6, bl(arm(arm(at(py=-6, lean=10, px=6), "f", 20, 60, bend=60), "n", 14, 58, z=12, bend=60), 1.0, 60, -60)),
                          (2, bl(arm(arm(at(py=-10, lean=24, px=8), "f", 30, 30, bend=40), "n", 26, 30, z=12, bend=40), 1.0, -50, 50)),
                          (10, bl(arm(arm(at(py=-10, lean=24, px=8), "f", 30, 30, bend=40), "n", 26, 30, z=12, bend=40), 1.0, -50, 50)),
                          (6, bl(ST, 0.0)), (1, ab(ST, head=S["head"] + 12)), (40, ab(ST, head=S["head"] + 12)))

    M = F.M
    BLADE = (12, 6, 8, 8)          # around a blade's tip
    FIST = (8, 8, 8, 8)            # a piston fist
    FOOT = (8, 8, 8, 8)
    moves = [
        M("slash",     "Y",               KV["slash"],     19, 0,  6, 0,  3, 3, "DEPLOY SLASH", box=BLADE, blade=True),
        M("pfist",     "fA jab>B",        KV["pfist"],      6, 1, 15, 1, -8, 8, "PISTON FIST", box=FIST),
        M("jab",       "X",               KV["jab"],        9, 0,  5, 0,  3, 2, "PISTON JAB", box=FIST),
        M("twincut",   "slash>X jab>Y",   KV["twincut"],   19, 1, 12, 0, -4, 5, "TWIN CUT", box=BLADE, blade=True, hits=[1, 2], joints=[19, 18]),
        M("cascade",   "fB",              KV["cascade"],   19, 1,  5, 0, -2, 4, "BLADE CASCADE", box=BLADE, blade=True, kind=F.KIND_LINK,
          hits=[1, 3, 5], joints=[19, 18, 19]),
        M("barrage",   "fY",              KV["barrage"],    9, 1,  5, 0, -2, 3, "PISTON BARRAGE", box=FIST, kind=F.KIND_LINK,
          hits=[1, 3, 5], joints=[9, 6, 9]),
        M("kick",      "B",               KV["kick"],      15, 1,  9, 0, -2, 3, "PISTON KICK", box=FOOT),
        M("axe",       "A",               KV["axe"],       15, 0, 11, 0, -5, 3, "AXE KICK", box=FOOT),
        M("thrust",    "fX",              KV["thrust"],    19, 1, 14, 0, -10, 18, "EXTENDED THRUST", box=BLADE, blade=True),
        M("upper",     "bX",              KV["upper"],      6, 0, 13, 2, -12, 2, "PISTON UPPERCUT", box=(8, 8, 8, 14)),
        M("rising",    "bY",              KV["rising"],    19, 0, 12, 2, -12, 2, "RISING BLADES", box=(12, 8, 8, 14), blade=True, hits=[1, 2], joints=[19, 18]),
        M("parry",     "bB",              KV["parry"],     19, 0, 10, 0, -6, 2, "BLADE PARRY", box=BLADE, blade=True, parry=True),
        M("override",  "bA",              KV["override"],   0, 0,  0, 0, -20, 0, "SYSTEM OVERRIDE"),
        M("sweep",     "dY",              KV["sweep"],     19, 2,  9, 3, -10, 4, "LOW BLADE SWEEP", box=(14, 8, 6, 6), blade=True),
        M("gut",       "dX",              KV["gut"],        6, 1, 10, 0, -3, 3, "PISTON GUT", box=FIST),
        M("spin",      "dA",              KV["spin"],      19, 2, 11, 3, -12, 0, "SPINNING SWEEP", box=(16, 10, 6, 6), blade=True, hits=[1, 2], joints=[19, 18]),
        M("slam",      "L",               KV["slam"],       9, 9, 20, 1, 0, 0, "COMPRESSION SLAM"),
        M("breaker",   "fL",              KV["breaker"],    9, 9, 22, 1, 0, 6, "PISTON BREAKER"),
        # System Override follow-ups: only in the override input table (ovr)
        M("overload",  "pfist>X",         KV["overload"],   9, 0, 14, 2, -10, 6, "OVERLOAD STRIKE", box=FIST),
        M("burst",     "thrust>Y",        KV["burst"],     19, 0,  4, 0, -2, 2, "BURST CUTS", box=BLADE, blade=True, kind=F.KIND_LINK,
          hits=[1, 3, 5], joints=[19, 18, 19]),
        M("flash",     "sweep>Y",         KV["flash"],     19, 0, 11, 2, -10, 2, "FLASH RISE", box=(12, 8, 8, 14), blade=True),
        # the combo grammar: auto-doubles
        F.AD("Y", KV["slash"],  19, 0, 4, "DOUBLE SLASH", box=BLADE, blade=True),
        F.AD("X", KV["jab"],     9, 0, 3, "DOUBLE JAB", box=FIST),
        F.AD("B", KV["kick"],   15, 1, 6, "DOUBLE KICK", box=FOOT),
        F.AD("A", KV["axe"],    15, 0, 7, "DOUBLE AXE KICK", box=FOOT),
        # air
        M("jcut",      "jY",              KV["jcut"],      19, 1, 11, 0, 0, 0, "AERIAL CUT", box=BLADE, blade=True),
        M("jpiston",   "jX",              KV["jpiston"],    9, 1, 12, 0, 0, 0, "DIVING PISTON", box=FIST),
        M("jkick",     "jB jA",           KV["jkick"],     15, 1, 10, 0, 0, 0, "AERIAL KICK", box=FOOT),
        # the Fatality's pieces
        M("fat_deploy",  "", KV["fat_deploy"],  9, 9, 0, 0, 0, 0, "-"),
        M("fat_seize",   "", KV["fat_seize"],   9, 9, 0, 0, 0, 0, "-"),
        M("fat_impale",  "", KV["fat_impale"], 19, 1, 0, 0, 0, 0, "-"),
        M("fat_chop",    "", KV["fat_chop"],    19, 0, 0, 0, 0, 0, "-"),
    ]
    by = {m["name"]: m for m in moves}
    by["slam"]["grab"] = dict(vkeys=v_sl, impacts=[3])
    by["breaker"]["grab"] = dict(vkeys=v_pb, impacts=[1, 3, 5])
    by["override"]["override"] = True
    for nm in ("overload", "burst", "flash"): by[nm]["ovr"] = True
    for nm in ("pfist", "barrage", "upper", "gut", "kick", "axe", "overload", "jpiston", "slam", "breaker"):
        by[nm]["hydraulic"] = True
    for m in moves:
        if "grab" in m: assert len(m["grab"]["vkeys"]) == len(m["keys"]) - 1, m["name"]
    return A, moves, KV

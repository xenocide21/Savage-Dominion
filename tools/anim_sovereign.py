#!/usr/bin/env python3
"""THE SOVEREIGN's animation set: Emperor Beyond Reality, the final boss (sculpt.py standard).

Written like anim_malachi.py: poses are changes from his stance; strikes place a hand, the
scepter's head or a foot by target, x forward from the pelvis and y up from the floor.
Stance (upright, imperial): pelvis (0, 54), chest (-1, 82), head (-2, 94); the lead (far)
hand raised and open in front (24, 62); the rear (near) fist low at his side holding the
scepter upright, its butt on the floor (-9, 3), its trident head above his crown (-15, 98).
An opponent at exchange distance stands ~36 in front: chin near (42, 76), ribs near (40, 58).

THE SCEPTER (fighters.gun_joints "staff") in the rear fist: 18 its butt, 19 its trident head
    (where a Rift Lance flashes out).  "gunrot" is a WORLD angle in the side view: 0 upright,
    90 levelled straight forward, -90 straight back.
THE CAPE (style cape: joints 16-17): "cape" lifts its hem out behind him - 0 hanging, 90
    straight out behind; it floats up when he exerts his power.
NEVER HURRIED  Short, deliberate, economical motions; the open lead hand does the work - a
    palm, a backhand, a gesture that throws force - while the scepter stays planted or sweeps
    once.  Between holds a hand drifts behind his back.
THE SPECIALS (fighters.py tables, inter.s fx*):
    RIFT LANCE (-> Y)       the trident flashes (a rift opens) and the lance comes out of a
                            second rift at the opponent: a long hitscan, blockable, mid height
                            (a jump goes over it).  In Absolute Dominion two lances.
    IMPERIAL GRASP (L, -> L) a grapple at range: the open hand closes and they hang in the air
                            before him - pulled in and driven down (L), or flung away behind him
                            (-> L, sides swapped).
    FRACTURE (<- Y)         a tear opens under them: on a hit they drop out of sight and fall
                            out of a second tear in the air in front of him, open to a juggle.
    GRAVITATIONAL EDICT (Down A)  his hand closes: a grounded opponent is dragged toward him
                            through the wind-up, then a shockwave throws them away.
    SOVEREIGN PASSAGE (<- A) he folds space: gone, and out again behind them, the Passage
                            Strike (a palm in the back) already coming.
    ABSOLUTE RUIN (<- B)    a long gather in the lead palm (the floor shakes), then a massive
                            blast: heavy damage, knocks them across the arena, a long recovery.
    ABSOLUTE DOMINION (<- L) the System Override machinery: a limited spell of power - faster,
                            heavier, the cape floating, the enhanced Lance / Edict / Ruin.
"""
import math

def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "SOVEREIGN"][0]
    S = ch["stance"]
    J0 = F.fk(ch, S)
    FLOOR = min(j[1] for j in J0)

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

    def sc(q, rot, cape=None):
        """the scepter's world angle (0 upright, 90 levelled forward) and the cape's lift"""
        q = dict(q); q["gunrot"] = float(rot)
        if cape is not None: q["cape"] = float(cape)
        return q

    def gd(q, wx=0.0, wy=0.0, rot=None, cape=None):
        """his guard wherever the body is: the lead hand open in front, the scepter at his side"""
        dx = q["px"] - S["px"] + wx; dy = q["py"] - S["py"] + wy
        q = arm(q, "f", 24 + dx, 62 + dy, bend=40)
        q = arm(q, "n", -12 + dx, 53 + dy, bend=20)
        return sc(q, S["gunrot"] if rot is None else rot, S["cape"] if cape is None else cape)

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]
    ST = gd(at())

    # ------------------------------------------------------------ stance, movement, reactions
    A = {}
    # imperial calm: barely a breath; the lead hand drifts, turns over, and goes behind his
    # back for a while; the cape stirs on no wind
    i0 = gd(at(py=-0.4), cape=4)
    i1 = gd(at(py=0.2, head=-2), wy=1.0, cape=9)
    bk = arm(at(py=0.0, head=-4, twist=-2), "f", -6, 58, z=-4, bend=120, elbow=(4, 64))      # the hand behind his back
    bk = sc(bk, S["gunrot"], 7)
    tn = gd(at(head=4), wx=2, wy=4, cape=12)                                                  # the hand turns over, idly
    A["idle"] = keys((20, i0), (20, i1), (16, i0), (10, tn), (14, i1), (10, bk), (60, bk), (12, i1), (20, i0))
    # walk: unhurried, a measured stride, the scepter's butt planted with each step
    w0 = gd(at(px=1.4, py=-1.0, nhp=-18, nkn=10, fhp=22, fkn=10), rot=-8, cape=12)
    w1 = gd(at(px=2.8, py=0.0, nhp=6, nkn=18, fhp=-6, fkn=14), rot=2, cape=8)
    A["walkf"] = keys((9, w0), (9, w1))
    # THE THRONE OF ETERNITY: seated facing the hall (the camera), the hands on the armrests;
    # he rises without hurry, walks down toward them, and raises one hand to still the hall
    SPIN = -90
    sit = gd(at(spin=SPIN, py=-26, lean=-6, head=-2, nhp=88, fhp=86, nkn=92, fkn=90, nhr=8, fhr=-8,
                nsh=24, nsr=26, nel=70, fsh=24, fsr=26, fel=70), cape=0)
    A["throne_sit"] = keys((40, sit), (40, ab(sit, py=sit["py"] - 0.4)))
    r1 = gd(at(spin=SPIN, py=-18, lean=24, head=-10, nhp=60, fhp=58, nkn=70, fkn=68, nsh=30, nsr=24, nel=60, fsh=30, fsr=24, fel=60), cape=10)
    r2 = gd(at(spin=SPIN, py=-4, lean=6, head=-2, nhp=10, fhp=10, nkn=12, fkn=12), cape=16)
    r3 = gd(at(spin=SPIN), cape=8)
    A["throne_rise"] = keys((0, sit), (26, r1), (22, r2), (16, r3), (40, r3))
    tw0 = gd(at(spin=SPIN, px=1.4, py=-1.0, nhp=-16, nkn=10, fhp=20, fkn=10), rot=-6, cape=12)
    tw1 = gd(at(spin=SPIN, px=2.8, py=0.0, nhp=6, nkn=18, fhp=-6, fkn=14), rot=2, cape=8)
    A["throne_walk"] = keys((14, tw0), (14, tw1))
    hd0 = sc(arm(at(head=-4, lean=-2), "f", 18, 112, bend=10), S["gunrot"], 40)
    hd1 = sc(arm(at(head=-6, lean=-3), "f", 16, 120, bend=4), S["gunrot"], 50)
    A["throne_hand"] = keys((0, ST), (16, hd0), (30, hd1), (20, hd1), (24, gd(at(), cape=10)))
    A["walkb"] = keys((9, gd(at(px=-1.4, py=-0.8, nhp=-12, nkn=12, fhp=16, fkn=8), rot=6, cape=4)),
                      (9, gd(at(px=-2.8, py=0.0, nhp=4, nkn=10, fhp=-2, fkn=16), rot=-2, cape=6)))
    A["sidestep"] = keys((4, gd(at(py=-2, pz=6), cape=16)), (4, gd(at(py=-1), cape=8)))
    cr = gd(at(py=-16, lean=10, nhp=40, nkn=70, fhp=54, fkn=76), wy=-12, rot=-10, cape=4)
    A["crouch"] = keys((1, cr))
    # guard: the open hand up, a ward; the scepter brought across in front
    g = at(lean=-2, head=-6)
    g = arm(arm(g, "f", 22, 80, bend=90), "n", 8, 64, z=10, bend=70)
    A["guard"] = keys((1, sc(g, 20, 6)))
    cg = arm(arm(cr, "f", 22, 62, bend=90), "n", 8, 48, z=10, bend=70)
    A["cguard"] = keys((1, sc(cg, 24, 4)))
    hj = at(lean=-10, head=-16, px=-2, fsh=-16)
    A["hit"] = keys((2, sc(hj, -14, 20)), (2, sc(hj, -10, 16)), (7, gd(at(lean=-3, head=-4, px=-1))))
    hl = at(py=-4, lean=12, head=10, px=-2, fsh=-12, fhp=-8, fkn=14)
    A["hitlow"] = keys((2, sc(hl, 10, 14)), (2, sc(hl, 8, 12)), (7, gd(at(py=-2, lean=4))))
    A["fall"] = keys((6, sc(at(py=-6, lean=-40, spin=10, head=-12, px=-6, nsh=50, fsh=60, fel=-20, nhp=30, fhp=40), -40, 60)),
                     (8, sc(at(py=-34, lean=-92, spin=20, head=-4, px=-14, nsh=80, fsh=100, fel=-30, nhp=86, nkn=6, fhp=90, fkn=6), -80, 80)))
    down = at(py=-38, lean=-96, spin=20, head=8, px=-14, nsh=90, fsh=110, fel=-40, nhp=90, nkn=6, fhp=94, fkn=4, nan=-10, fan=-30)
    A["down"] = keys((1, sc(down, -84, 84)))
    A["ko"] = keys((1, sc(dict(down, head=S["head"] + 24, fsh=S["fsh"] + 130), -84, 88)))
    # he does not scramble up: he rises, upright, as if the floor let go of him
    r1 = at(py=-26, lean=-60, head=-10, spin=10, px=-10, nhp=60, nkn=10, fhp=64, fkn=10, nsh=40, fsh=50)
    A["getup"] = keys((0, sc(down, -84, 84)), (6, sc(r1, -50, 70)), (8, sc(at(py=-8, lean=-10, head=-8), -10, 40)), (6, ST))
    A["launched"] = keys((6, sc(at(lean=-40, head=-22, spin=10, nsh=40, fsh=60, fel=-30, nhp=30, nkn=30, fhp=40, fkn=40), -30, 70)),
                         (10, sc(at(lean=-80, head=-10, spin=24, nsh=60, fsh=90, fel=-30, nhp=50, nkn=20, fhp=60, fkn=30), -60, 90)))
    A["thrown"] = keys((8, sc(at(py=10, lean=-60, spin=20, nsh=80, fsh=100, nhp=40, fhp=20, nkn=30, fkn=30), 40, 80)),
                       (8, sc(at(py=0, lean=-96, spin=30, nsh=100, fsh=120, nhp=80, fhp=80, nkn=10, fkn=10), -60, 90)))
    # win: he turns away; the cape lifts; a small gesture of the hand - and he is done
    wv0 = sc(arm(at(spin=50, head=10), "f", 20, 70, bend=60), 0, 30)
    wv1 = sc(arm(at(spin=110, head=20), "f", 30, 90, bend=30), 0, 70)
    wv2 = sc(arm(at(spin=150, head=20), "f", 14, 60, bend=90), 0, 80)
    A["win"] = keys((0, ST), (14, wv0), (12, wv1), (10, wv1), (14, wv2), (90, wv2))
    A["jump"] = keys((2, gd(at(py=-8, lean=6, nhp=24, nkn=40, fhp=40, fkn=50), cape=30)),
                     (5, gd(at(py=4, lean=4, nhp=40, nkn=70, fhp=50, fkn=80, nan=20, fan=20), wy=-4, cape=70)))
    # dashes: he glides - no stride, the cape streaming
    A["dashf"] = keys((3, gd(at(py=-2, lean=8, px=6), cape=70)), (5, gd(at(), cape=30)))
    A["dashb"] = keys((3, gd(at(py=-2, lean=-6, px=-8), cape=20)), (5, gd(at(), cape=10)))
    A["dizzy"] = keys((6, sc(at(py=-4, lean=-6, head=24, twist=10, fsh=-40, fel=-20, nkn=14, fkn=12, px=-2), -10, 10)),
                      (10, sc(at(py=-3, lean=4, head=-10, twist=-10, fsh=-50, fel=-10, nkn=10, fkn=20, px=1), 10, 20)),
                      (10, sc(at(py=-2, fsh=-30), 0, 8)))

    KV = {}
    # ------------------------------------------------------------ the open hand
    # IMPERIAL PALM: a short, flat strike of the open palm into the face
    pa0 = arm(at(twist=8), "f", 18, 74, bend=90)
    pa1 = arm(at(twist=-10, lean=6, px=3), "f", 44, 76, bend=6)
    KV["palm"] = keys((2, sc(pa0, 0, 8)), (2, sc(pa1, 0, 14)), (2, sc(pa1, 0, 14)), (7, ST))
    # DISDAIN: the back of the hand across the face
    bh0 = arm(at(twist=16, lean=-2), "f", 10, 80, z=-10, bend=100)
    bh1 = arm(at(twist=-24, lean=4, px=3, spin=-10), "f", 44, 80, z=4, bend=10)
    KV["backhand"] = keys((3, sc(bh0, 0, 6)), (2, sc(bh1, 0, 16)), (2, sc(bh1, 0, 16)), (8, ST))
    # ROYAL KICK: an economical front kick, upright
    rk0 = gd(ab(at(lean=-4), fhp=70, fkn=100))
    rk1 = gd(leg(at(lean=-10, px=3), "f", 46, 42, bend=0), cape=20)
    KV["kick"] = keys((3, rk0), (2, rk1), (2, rk1), (8, ST))
    # SCEPTER STRIKE: the trident brought down and across in front of him
    ss0 = sc(arm(at(twist=-12, lean=-2), "n", -4, 76, z=10, bend=60), -30, 8)
    ss1 = sc(arm(at(twist=14, lean=8, px=3), "n", 28, 64, z=10, bend=10), 66, 18)
    KV["scepter"] = keys((3, ss0), (2, ss1), (2, ss1), (8, ST))
    # EDICT OF HANDS (linker): three palms, the open hand never closing - face, chest, face
    eh0 = arm(at(twist=4), "f", 22, 70, bend=80)
    eh1 = arm(at(twist=-10, lean=6, px=3), "f", 44, 76, bend=6)
    eh2 = arm(at(twist=-8, lean=8, px=3), "f", 44, 60, bend=6)
    KV["hands"] = keys((2, sc(eh0, 0, 8)), (2, sc(eh1, 0, 14)), (2, sc(eh0, 0, 10)), (2, sc(eh2, 0, 14)),
                       (2, sc(eh0, 0, 10)), (2, sc(eh1, 0, 16)), (9, ST))
    # SCEPTER FLOURISH (linker): the trident struck, reversed, struck again, and driven in
    sf0 = sc(arm(at(twist=-10), "n", -4, 76, z=10, bend=60), -30, 8)
    sf1 = sc(arm(at(twist=14, lean=6, px=2), "n", 26, 66, z=10, bend=10), 70, 16)
    sf2 = sc(arm(at(twist=10, lean=2), "n", 12, 70, z=10, bend=40), 130, 12)
    sf3 = sc(arm(at(twist=-6, lean=6, px=2), "n", 24, 76, z=10, bend=10), 50, 16)
    sf4 = sc(arm(at(twist=4, lean=12, px=4), "n", 30, 62, z=10, bend=6), 90, 20)
    KV["flourish"] = keys((3, sf0), (2, sf1), (3, sf2), (2, sf3), (2, sf0), (2, sf4), (10, ST))
    # BANISHING PALM: the palm set against them and a burst of force behind it (knocks away)
    bp0 = arm(at(twist=14, lean=-4), "f", 10, 70, bend=110)
    bp1 = arm(at(twist=-14, lean=10, px=4), "f", 46, 68, bend=2)
    KV["banish"] = keys((5, sc(bp0, 0, 10)), (2, sc(bp1, 0, 50)), (4, sc(bp1, 0, 60)), (11, ST))
    # SCEPTER SWEEP: down low, the shaft swept through the ankles (trips)
    sw0 = sc(arm(at(py=-14, lean=16, twist=-14, nhp=40, nkn=70, fhp=54, fkn=76), "n", -6, 50, z=10, bend=40), -100, 6)
    sw1 = sc(arm(at(py=-16, lean=20, twist=16, px=2, nhp=40, nkn=74, fhp=56, fkn=80), "n", 18, 34, z=10, bend=10), 100, 10)
    KV["sweep"] = keys((4, sw0), (2, sw1), (3, sw1), (10, cr))
    # LOW KICK: a short stamp at the shin
    lk0 = gd(ab(at(lean=-2), fhp=50, fkn=70))
    lk1 = gd(leg(at(lean=4, px=2), "f", 42, 10, bend=8))
    KV["lowkick"] = keys((3, lk0), (2, lk1), (2, lk1), (8, ST))
    # ASCENSION: the hand comes up from below and lifts them off the floor (launches)
    as0 = arm(at(py=-6, lean=10), "f", 30, 34, bend=40)
    as1 = arm(at(py=2, lean=-6, px=2), "f", 40, 104, bend=10)
    KV["ascend"] = keys((4, sc(as0, -6, 10)), (2, sc(as1, 0, 40)), (4, sc(as1, 0, 46)), (12, ST))
    # REBUKE: a parry - the hand raised palm-out; anything that meets it is turned aside and
    # the palm comes straight back
    rb0 = arm(at(lean=-4, head=-8), "f", 26, 82, bend=60)
    rb1 = arm(at(twist=-10, lean=8, px=3), "f", 46, 72, bend=6)
    KV["rebuke"] = keys((2, sc(rb0, 0, 16)), (8, sc(rb0, 0, 20)), (2, sc(rb1, 0, 30)), (2, sc(rb1, 0, 30)), (10, ST))
    # DESCENT (air): the palm turned down at them from above
    AIR = dict(nhp=40, nkn=70, fhp=50, fkn=80, nan=20, fan=20, lean=8)
    ds0 = arm(at(**AIR), "f", 20, 84, bend=60)
    ds1 = arm(at(**dict(AIR, lean=20)), "f", 40, 44, bend=6)
    KV["descent"] = keys((2, sc(ds0, -10, 60)), (2, sc(ds1, 10, 70)), (4, sc(ds1, 10, 70)), (8, gd(at(**AIR), cape=60)))

    # ------------------------------------------------------------ the specials
    # RIFT LANCE: the scepter levelled - its trident flashes (a rift opens) - and the lance
    # comes out of a second rift at the opponent (fx: the flash at 19, then on them)
    rl0 = sc(arm(at(twist=10, lean=-2), "n", 8, 80, z=10, bend=60), 40, 10)
    rl1 = sc(arm(at(twist=-6, lean=4, px=2), "n", 24, 76, z=10, bend=10), 88, 30)
    KV["lance"] = keys((5, rl0), (3, rl1), (4, rl1), (3, rl1), (10, ST))
    # (Absolute Dominion) RIFT LANCE II: two lances, the second out of the rift behind it
    KV["lance2"] = keys((4, rl0), (3, rl1), (4, rl1), (2, ab(rl1, gunrot=80.0)), (4, rl1), (10, ST))
    # IMPERIAL GRASP: the open hand thrust out and closed - they hang in the air before him
    ig0 = sc(arm(at(lean=4, twist=-6), "f", 40, 78, bend=6), 0, 30)
    ig1 = sc(arm(at(lean=6, twist=-6, px=1), "f", 42, 82, bend=4), 0, 40)
    ig2 = sc(arm(at(lean=-2, twist=6), "f", 26, 98, bend=40), 0, 50)                 # drawn in, up ...
    ig3 = sc(arm(at(lean=20, py=-10, twist=-4, nkn=40, fkn=50), "f", 40, 30, bend=10), 0, 60)  # ... and driven down
    KV["grasp"] = keys((4, ig0), (6, ig1), (6, ig1), (6, ig2), (2, ig3), (6, ig3), (12, ST))
    ih2 = sc(arm(at(lean=-6, twist=30, spin=40), "f", 20, 104, bend=30), 0, 70)       # raised up and over ...
    ih3 = sc(arm(at(lean=-4, twist=40, spin=90), "f", -10, 90, bend=20), 0, 80)       # ... and flung away behind him
    KV["fling"] = keys((4, ig0), (6, ig1), (6, ig1), (6, ih2), (2, ih3), (6, ih3), (12, ST))
    # FRACTURE: the hand turned palm-down and dragged open - a tear opens under them
    fr0 = sc(arm(at(lean=-6, twist=8), "f", 28, 96, bend=30), 0, 20)
    fr1 = sc(arm(at(lean=16, twist=-8, py=-8, px=3), "f", 42, 46, bend=6), 0, 40)
    KV["fracture"] = keys((5, fr0), (3, fr1), (6, fr1), (12, ST))
    # GRAVITATIONAL EDICT: the hand out, fingers spread, slowly closing - they are dragged in -
    # then thrown open: a shockwave all round him
    ge0 = sc(arm(at(lean=4, twist=-6), "f", 40, 72, bend=8), 0, 30)
    ge1 = sc(arm(at(lean=-2, twist=0), "f", 30, 70, bend=40), 0, 50)
    ge2 = sc(arm(at(lean=-6, twist=10, py=2), "f", 20, 90, bend=60), 0, 90)
    KV["edict"] = keys((4, ge0), (8, ge0), (8, ge1), (2, ge2), (4, ge2), (12, ST))
    KV["edict2"] = keys((3, ge0), (6, ge0), (6, ge1), (2, ge2), (4, ge2), (12, ST))
    # SOVEREIGN PASSAGE: he draws the cape round him and is gone (inter.s amb*) - then the
    # PASSAGE STRIKE out of nowhere behind them, a palm in the back
    sp0 = sc(arm(at(lean=4, twist=20, spin=30), "f", 0, 80, z=-6, bend=110), 0, 80)
    KV["passage"] = keys((4, sp0), (44, sp0), (4, ST))
    ps0 = arm(at(twist=10), "f", 16, 72, bend=100)
    ps1 = arm(at(twist=-12, lean=10, px=4), "f", 44, 70, bend=4)
    KV["pstrike"] = keys((2, sc(ps0, 0, 60)), (2, sc(ps1, 0, 40)), (3, sc(ps1, 0, 30)), (9, ST))
    # ABSOLUTE RUIN: the lead palm drawn back to his side and filled - a long, visible gather
    # (the floor shakes, the cape lifts) - then the palm thrust out and the blast released
    ar0 = sc(arm(at(lean=-6, twist=24, py=-4, nkn=16, fkn=20), "f", -2, 66, z=-4, bend=110), -10, 40)
    ar1 = ab(ar0, py=ar0["py"] - 1.0, cape=70.0)
    ar2 = sc(arm(at(lean=12, twist=-20, py=-6, px=6, nkn=20, fkn=30), "f", 48, 68, bend=0), 20, 90)
    KV["ruin"] = keys((8, ar0), (8, ar1), (6, ar0), (6, ar1), (2, ar2), (4, ar2), (8, ar2), (16, ST))
    KV["ruin2"] = keys((6, ar0), (6, ar1), (6, ar0), (2, ar2), (4, ar2), (8, ar2), (14, ST))
    # ABSOLUTE DOMINION: both arms opened wide, the scepter raised, the cape rising behind him -
    # the arena around him starts to come apart
    ad0 = sc(arm(arm(at(lean=-6, head=-14), "f", 24, 96, bend=40), "n", -12, 92, z=12, bend=40), 0, 40)
    ad1 = sc(arm(arm(at(lean=-10, head=-20, py=2), "f", 30, 110, bend=20), "n", -18, 104, z=12, bend=20), 0, 90)
    KV["dominion"] = keys((8, ad0), (8, ad1), (10, ad1), (8, gd(at(), cape=60)))

    # ------------------------------------------------------------ BEYOND THE FOURTH WALL (Fatality)
    # he takes them by the throat with the open hand and lifts them off their feet ...
    fs0 = sc(arm(at(lean=6, px=3, twist=-6), "f", 34, 86, bend=10), S["gunrot"], 20)
    fs1 = sc(arm(at(lean=-2, head=-8, px=2), "f", 30, 106, bend=4), S["gunrot"], 28)
    KV["fat_seize"] = keys((0, ST), (8, fs0), (6, fs1), (50, ab(fs1, py=fs1["py"] - 0.6)))
    # ... holds them there while they kick, and turns his head to the camera: a pause
    fl0 = sc(arm(at(lean=-2, head=-2, px=2, twist=-42), "f", 30, 106, bend=4), S["gunrot"], 30)
    KV["fat_look"] = keys((0, fs1), (14, fl0), (60, fl0))
    # ... draws them back and up, and hurls them at the screen
    ft0 = sc(arm(at(lean=-10, head=-4, px=-2, twist=24, py=1), "f", 6, 110, z=-10, bend=20), S["gunrot"], 40)
    ft1 = sc(arm(at(lean=12, head=4, px=5, twist=-56, py=-3, nkn=16, fkn=20), "f", 26, 84, z=34, bend=0), S["gunrot"], 70)
    KV["fat_throw"] = keys((0, fl0), (8, ft0), (3, ft1), (24, ft1), (14, ab(ft1, cape=40.0)))
    # behind the blood on the glass: he settles his armour, looks out at the audience, and
    # turns his back and walks away
    aa0 = sc(arm(at(head=-10, twist=-6), "f", 4, 84, z=8, bend=100), S["gunrot"], 14)
    aa1 = sc(arm(at(head=-12, twist=-10, lean=2), "f", 8, 88, z=6, bend=90), S["gunrot"], 12)
    lk0 = gd(at(head=-4, twist=-44), cape=10)
    tr0 = gd(at(twist=-90, spin=-80), cape=12)
    wk0 = gd(at(spin=-180, px=1.4, py=-1.0, nhp=-18, nkn=10, fhp=22, fkn=10), rot=-8, cape=12)
    wk1 = gd(at(spin=-180, px=2.8, py=0.0, nhp=6, nkn=18, fhp=-6, fkn=14), rot=2, cape=8)
    KV["fat_leave"] = keys((0, ft1), (14, aa0), (10, aa1), (8, aa0), (10, aa1), (16, lk0), (40, lk0), (12, tr0),
                           *[(10, (wk0, wk1)[i % 2]) for i in range(10)])

    M = F.M
    PALM = (9, 9, 9, 9)
    SCEP = (12, 10, 10, 10)
    FOOT = (9, 9, 9, 9)
    moves = [
        M("palm",      "Y",   KV["palm"],      9, 0,  7, 0,  2, 3, "IMPERIAL PALM", box=PALM),
        M("backhand",  "X",   KV["backhand"],  9, 0,  8, 0,  1, 3, "DISDAIN", box=PALM),
        M("kick",      "B",   KV["kick"],     15, 1,  9, 0, -1, 3, "ROYAL KICK", box=FOOT),
        M("scepter",   "A",   KV["scepter"],  19, 1, 10, 0, -2, 3, "SCEPTER STRIKE", box=SCEP),
        M("hands",     "fX",  KV["hands"],     9, 1,  6, 0, -2, 3, "EDICT OF HANDS", box=PALM, kind=F.KIND_LINK,
          hits=[1, 3, 5], levels=[0, 1, 0]),
        M("flourish",  "fB",  KV["flourish"], 19, 1,  6, 0, -2, 3, "SCEPTER FLOURISH", box=SCEP, kind=F.KIND_LINK,
          hits=[1, 3, 5]),
        M("banish",    "fA",  KV["banish"],    9, 1, 18, 1, -10, 4, "BANISHING PALM", box=(10, 16, 12, 12)),
        M("sweep",     "dY",  KV["sweep"],    19, 2, 11, 3, -10, 3, "SCEPTER SWEEP", box=(16, 12, 8, 8)),
        M("lowkick",   "dB",  KV["lowkick"],  15, 2,  8, 0, -2, 2, "LOW KICK", box=FOOT),
        M("ascend",    "bX",  KV["ascend"],    9, 0, 13, 2, -12, 2, "ASCENSION", box=(10, 10, 12, 18)),
        M("rebuke",    "dX",  KV["rebuke"],    9, 0, 12, 0, -6, 2, "REBUKE", box=PALM, parry=True),
        M("descent",   "jY jX jB jA", KV["descent"], 9, 1, 12, 0, 0, 0, "DESCENT", box=PALM),
        M("lance",     "fY",  KV["lance"],    19, 1, 14, 0, -12, 0, "RIFT LANCE", box=(64, 120, 10, 10), hits=[2]),
        M("grasp",     "L",   KV["grasp"],     9, 9, 20, 1, 0, 0, "IMPERIAL GRASP"),
        M("fling",     "fL",  KV["fling"],     9, 9, 18, 1, 0, 0, "IMPERIAL GRASP - CAST AWAY"),
        M("fracture",  "bY",  KV["fracture"],  9, 2, 12, 2, -14, 2, "FRACTURE", box=(14, 18, 10, 6)),
        M("edict",     "dA",  KV["edict"],     1, 1, 16, 1, -14, 0, "GRAVITATIONAL EDICT", box=(40, 40, 30, 50), hits=[3]),
        M("passage",   "bA",  KV["passage"],   9, 9,  0, 0, -14, 0, "SOVEREIGN PASSAGE"),
        M("pstrike",   "",    KV["pstrike"],   9, 1, 12, 0, 0, 2, "PASSAGE STRIKE", box=(10, 14, 12, 12)),
        M("ruin",      "bB",  KV["ruin"],      9, 1, 32, 1, -24, 2, "ABSOLUTE RUIN", box=(6, 70, 20, 20)),
        M("dominion",  "bL",  KV["dominion"],  0, 0,  0, 0, -20, 0, "ABSOLUTE DOMINION"),
        M("lance2",    "fY",  KV["lance2"],   19, 1,  9, 0, -10, 0, "RIFT LANCE (DOMINION)", box=(64, 120, 10, 10),
          hits=[2, 4]),
        M("edict2",    "dA",  KV["edict2"],    1, 1, 18, 1, -12, 0, "GRAVITATIONAL EDICT (DOMINION)", box=(56, 56, 30, 60), hits=[3]),
        M("ruin2",     "bB",  KV["ruin2"],     9, 1, 34, 1, -20, 2, "ABSOLUTE RUIN (DOMINION)", box=(10, 96, 30, 30)),
        F.AD("Y", KV["palm"],     9, 0, 5, "DOUBLE PALM", box=PALM),
        F.AD("X", KV["backhand"], 9, 0, 5, "DOUBLE DISDAIN", box=PALM),
        F.AD("B", KV["kick"],    15, 1, 6, "DOUBLE KICK", box=FOOT),
        F.AD("A", KV["scepter"], 19, 1, 7, "DOUBLE SCEPTER", box=SCEP),
        M("fat_seize", "", KV["fat_seize"], 9, 9, 0, 0, 0, 0, "-"),
        M("fat_look",  "", KV["fat_look"],  9, 9, 0, 0, 0, 0, "-"),
        M("fat_throw", "", KV["fat_throw"], 9, 9, 0, 0, 0, 0, "-"),
        M("fat_leave", "", KV["fat_leave"], 9, 9, 0, 0, 0, 0, "-"),
    ]
    by = {m["name"]: m for m in moves}
    HAND = (9,)
    # the grasps: they hang in the air in front of his open hand, then ...
    def rot(q, th):
        q = dict(q); q["lean"] = q.get("lean", 0) + th
        for k in ("nhp", "fhp", "nsh", "fsh"): q[k] = q.get(k, 0) - th
        return q
    VB = dict(lean=0, head=0, twist=0, spin=-4, px=0, py=0, pz=0, nsh=10, nsr=10, nel=30, fsh=-8, fsr=10, fel=30,
              nhp=0, nhr=0, nkn=12, fhp=4, fhr=0, fkn=14, nan=0, fan=0)
    def V(**kw):
        q = dict(VB); q.update(kw); return q
    HANG = dict(nsh=40, nel=90, fsh=30, fel=100, nkn=20, fkn=30, nan=-30, fan=-30)
    v_gr = [
        (V(lean=-6, head=-24, **HANG), ("j", 1, HAND, 20, -6)),
        (V(lean=-10, head=-30, **HANG), ("j", 1, HAND, 22, -4)),
        (V(lean=-12, head=-34, **dict(HANG, nkn=30, fkn=10)), ("j", 1, HAND, 22, -4)),
        (V(lean=-8, head=-26, **HANG), ("j", 1, HAND, 14, -2)),                          # drawn in ...
        (rot(V(head=-10, nsh=150, nel=30, fsh=160, fel=30, nkn=20, fkn=30), -94), ("floor", 40)),   # ... driven down
        ("down", ("floor", 40)),
    ]
    v_fl = list(v_gr[:3]) + [
        (rot(V(head=-20, **HANG), -60), ("j", 1, HAND, 10, 10)),                        # lifted over ...
        (rot(V(head=-10, nsh=150, nel=30, fsh=160, fel=30, nkn=20, fkn=30), -150), ("floor", -70)),   # ... flung behind him
        ("down", ("floor", -70)),
    ]
    by["grasp"]["grab"] = dict(vkeys=v_gr, impacts=[4])
    by["fling"]["grab"] = dict(vkeys=v_fl, impacts=[4])
    for nm in ("grasp", "fling"): by[nm]["fargrab"] = True                 # (inter.s grabReach: at range)
    by["dominion"]["override"] = True                                      # (the System Override machinery)
    for nm in ("lance2", "edict2", "ruin2"): by[nm]["ovr"] = True
    by["passage"]["ambush"] = True                                          # (Vark's ambush: out behind them, then the next move)
    for nm in ("ruin", "ruin2", "edict", "edict2", "banish"): by[nm]["armor"] = True
    by["fracture"]["fracture"] = True
    by["edict"]["pull"] = (1, 2)                                            # dragged in through keys 1..2 (the wind-up)
    by["edict2"]["pull"] = (1, 2)
    # effects: (key index whose end it fires on, kind) - 1 a flash at the trident, 2 a flash
    # on the opponent, 3 the floor shakes (a flash at the trident), 4 shake + a flash at his palm
    by["lance"]["fx"] = [(0, 1), (2, 2)]                                   # (the trident, then on them as it lands)
    by["lance2"]["fx"] = [(0, 1), (2, 2), (4, 2)]
    by["ruin"]["fx"] = [(1, 4), (4, 4)]
    by["ruin2"]["fx"] = [(1, 4), (3, 4)]
    by["edict"]["fx"] = [(3, 4)]
    by["edict2"]["fx"] = [(3, 4)]
    by["fracture"]["fx"] = [(1, 2)]
    by["dominion"]["fx"] = [(1, 4)]
    for m in moves:
        if "grab" in m: assert len(m["grab"]["vkeys"]) == len(m["keys"]) - 1, m["name"]
    assert len(moves) <= 32
    return A, moves, KV

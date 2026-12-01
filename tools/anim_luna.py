#!/usr/bin/env python3
"""LUNA REYES, the capoeirista: ginga, spinning kicks and the navalha (sculpt.py standard).

Written like anim_vera.py: poses are changes from her stance; hands and feet of strikes
are placed by target with arm(q, side, x, y) / leg(...), x forward from the pelvis, y
up from the floor.  Reference points in the stance: head (3, 77), chest (2, 65), pelvis
(0, 44); an opponent at the usual exchange distance has their chin near (31, 68), ribs
near (29, 50), knees near (30, 20).

The navalha lives on joints 18-19 (fighters.gun_joints).  Pose key "gun": 0 folded in
her thigh pocket, 1 open in the near (rear) hand, blade along the forearm.  Her kicks keep
it hidden; the three blade moves open it on the way in and fold it back afterwards.
Capoeira is about rhythm: the ginga keeps her moving between moves, and her kicks are
spinning, so most of them turn the body away from the opponent before they land.
"""

def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "LUNA"][0]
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

    def fold(q):
        """near hand on the blade's handle, folding it back into the thigh pocket"""
        dx = q["px"] - S["px"]; dy = q["py"] - S["py"]
        return gun(arm(q, "n", -5.6 + dx, 37.6 + dy, bend=20), 0.0)

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]

    # ------------------------------------------------------------ ginga and movement
    A = {}
    # the ginga: a rocking step that never stops; hands low and loose, weight moving
    gi0 = at(py=-2, lean=3, px=2, twist=-4, nsh=10, nel=60, fsh=10, fel=60, nhp=-6, fhp=8)
    gi1 = at(py=-2, lean=-3, px=-2, twist=6, nsh=24, nel=70, fsh=-8, fel=70, nhp=8, fhp=-6)
    A["idle"] = keys((9, gi0), (9, gi1))
    A["walkf"] = keys((4, at(px=2.6, py=-1, fhp=12, fkn=24, nhp=-18, nkn=14, lean=2)),
                      (4, at(px=0.6, py=0.4, fhp=-4, fkn=30, nhp=-4, nkn=8)))
    A["walkb"] = keys((5, at(px=-2.4, py=-1, nhp=-18, nkn=14, fhp=14, fkn=22)),
                      (5, at(px=-0.4, py=0.4, nhp=-6, nkn=8, fhp=18, fkn=24)))
    A["sidestep"] = keys((4, at(py=-3, pz=6)), (4, at(py=-1)))
    cr = at(py=-13, lean=14, head=-2, nhp=28, nkn=66, fhp=50, fkn=84, nan=0)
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
    # gets up the way she was taught: rolls onto the hands and comes up into the ginga
    A["getup"] = keys((0, down), (7, at(py=-26, lean=-28, spin=18, px=-10, nsh=30, nel=-10, fsh=-10, nhp=70, nkn=100, fhp=30, fkn=70)),
                      (8, at(py=-10, lean=16, px=-4, nhp=40, nkn=60, fhp=30, fkn=50, fsh=-20)), (5, at()))
    A["launched"] = keys((6, at(lean=-40, head=-22, spin=10, nsh=70, nel=-30, fsh=40, fel=-40, nhp=30, nkn=40, fhp=40, fkn=60)),
                         (10, at(lean=-75, head=-10, spin=30, nsh=100, nel=-40, fsh=70, fel=-40, nhp=50, nkn=30, fhp=60, fkn=50)))
    A["thrown"] = keys((8, at(py=10, lean=-60, spin=20, nsh=110, fsh=80, nhp=40, fhp=20, nkn=30, fkn=40)),
                       (8, at(py=0, lean=-92, spin=38, nsh=130, fsh=100, nhp=70, fhp=70, nkn=20, fkn=20)))
    # win: folds the navalha, rolls the blade shut in her hand, and stands with the sash loose
    stand = at(py=2, lean=-2, head=4, twist=4, nhp=-4, nkn=4, fhp=4, fkn=6)
    stand = arm(arm(stand, "f", 4, 44, bend=20), "n", -2, 42, bend=20)
    w_open = gun(arm(at(py=2, lean=-4, head=8, twist=10), "n", 12, 72, z=10, bend=130), 1.0)
    w_fold = fold(stand)
    A["win"] = keys((0, stand), (10, stand), (4, w_open), (6, w_open), (5, w_fold), (5, stand), (60, stand))
    A["jump"] = keys((2, at(py=-8, lean=12, nhp=30, nkn=50, fhp=50, fkn=70)),
                     (5, at(py=4, lean=6, nhp=50, nkn=100, fhp=70, fkn=110, nan=30, fan=30)))
    A["dashf"] = keys((3, at(py=-4, lean=24, px=5, fhp=30, fkn=30, nhp=-34, nkn=24, nan=20)), (5, at(py=-2, lean=10)))
    A["dashb"] = keys((3, at(py=2, lean=-6, px=-5, nhp=-30, nkn=10, fhp=10, fkn=20)), (5, at(py=-2, lean=2)))
    A["dizzy"] = keys((12, at(py=-6, lean=-8, head=22, twist=14, fsh=-60, fel=-20, nsh=-20, nel=-50, nkn=24, fkn=14, px=-2)),
                      (12, at(py=-3, lean=2, head=12, twist=-10, fsh=-70, fel=-10, nsh=-30, nel=-40, nkn=14, fkn=28, px=1)),
                      (10, at(py=-2, fsh=-50, nsh=-20)))

    # ------------------------------------------------------------ strikes (capoeira)
    # Her legs: the NEAR leg is the front one in the ginga, the FAR leg the rear one; her lead
    # hand is the far arm, the near (rear) hand carries the navalha.  Spinning kicks turn the
    # whole body through a full circle with the kicking leg already raised (hip pitch raises
    # a leg toward the opponent at any turn), so the foot sweeps round and the hit lands where
    # it passes furthest forward; they end at spin -360 / +360, the same as the stance.
    KV = {}
    def ab(q, **kw):
        """set joint angles absolutely (legs / arms posed outright, not as a change)"""
        q = dict(q); q.update(kw); return q
    pel = J0[0]
    fl = lambda q, x, y: arm(q, "f", x, y, bend=120)          # lead hand back in guard
    # GALOPANTE: the lead hand winds up high beside the head and claps down on the ear
    g0 = arm(at(twist=-16, lean=2, px=-1), "f", 2, 86, bend=80)
    g1 = arm(at(twist=18, lean=8, px=2), "f", 31, 66, z=2, bend=30)
    KV["slap"] = keys((3, g0), (2, g1), (6, at()))
    # COTOVELADA: the hips whip round and the rear elbow comes across at head height
    e0 = arm(at(twist=-22, lean=4), "n", -6, 58, bend=110)
    e1 = arm(at(twist=56, spin=22, lean=14, px=7, py=-2, nan=30), "n", 18, 70, elbow=(28, 67))
    e1 = fl(e1, 12, 62)
    KV["elbow"] = keys((3, e0), (3, e1), (9, at()))
    # MARTELO: the rear knee comes up and the shin whips round flat into the ribs
    m0 = fl(ab(at(twist=24, spin=-30, lean=-2, py=1), fhp=78, fkn=118, fhr=34), 10, 64)
    m1 = arm(fl(leg(at(twist=40, spin=-58, lean=-18, px=3, py=2), "f", 35, 54, bend=2), 4, 62), "n", -8, 52, bend=60)
    KV["martelo"] = keys((4, m0), (3, m1), (3, m1), (9, at()))
    # ARMADA: she turns her back, and the straight rear leg sweeps round through a full
    # circle at head height, arms flung out for balance
    a0 = arm(at(spin=-150, twist=-10, lean=6, py=-2, head=10), "f", -4, 60, bend=60)
    a1 = ab(at(spin=-240, lean=-6, py=1), fhp=80, fkn=40, fhr=26)
    a2 = ab(at(spin=-318, lean=-20, py=3, px=2), fhp=112, fkn=4, fhr=24)
    a3 = ab(at(spin=-372, lean=-16, py=2, px=2), fhp=96, fkn=10, fhr=20)
    for q_ in (a1, a2, a3): q_.update(nsh=S["nsh"] + 60, nel=20, fsh=S["fsh"] + 20, fel=20)
    KV["armada"] = keys((4, a0), (3, a1), (3, a2), (3, a3), (9, at(spin=-360)))
    # CHAPA BAIXA: she leans away, the rear hand drops toward the floor, and the front
    # sole drives straight into the shin
    c0 = ab(at(lean=-6, py=-2), nhp=78, nkn=118)
    c1 = arm(leg(at(lean=-26, py=-6, px=2, twist=-10), "n", 34, 12, bend=4), "n", -14, 18, bend=30)
    KV["chapa"] = keys((3, c0), (3, dict(c1, nan=S["nan"] - 20)), (3, c1), (8, at()))
    # PONTEIRA: the front knee snaps up and the ball of the foot spears the stomach
    p0 = ab(at(lean=-4, py=1), nhp=96, nkn=124)
    p1 = leg(at(lean=-14, px=5, py=2), "n", 41, 42, bend=0)
    KV["ponteira"] = keys((3, p0), (2, p1), (2, p1), (8, at()))
    # RASTEIRA: drops onto the lead hand, the front leg sweeps along the floor behind their heels
    r0 = arm(at(py=-20, lean=34, twist=-10, nhp=30), "f", 14, 2, bend=10)
    r1 = arm(leg(at(py=-23, lean=38, twist=-24, spin=-20, px=2), "n", 36, 2, bend=4), "f", 12, 2, bend=10)
    r1 = arm(r1, "n", -2, 26, bend=80)
    KV["sweep"] = keys((3, r0), (3, dict(r1, nan=S["nan"] + 30)), (3, r1), (10, at(py=-8, lean=10)))
    # BENCAO: the blessing, a push kick: rear knee chambered high, then the sole shoves the
    # body away with her weight leaning back behind it
    b0 = fl(ab(at(lean=-4, px=2, py=1), fhp=104, fkn=122), 12, 66)
    b1 = fl(leg(at(lean=-22, px=7, py=2), "f", 40, 46, bend=0), 8, 64)
    KV["bencao"] = keys((4, b0), (3, b1), (3, b1), (9, at()))
    # MEIA LUA DE COMPASSO: both hands down on the floor, the body folded low, and the
    # straight rear leg wheels over the top in a full turn, the heel into the head
    mh = lambda q: arm(arm(q, "f", 10, 1, bend=10), "n", 2, 1, bend=10)
    ML = dict(py=-14, lean=56, head=-12)
    ml0 = mh(at(spin=-20, **ML))
    ml1 = mh(ab(at(spin=-70, **ML), fhp=-90, fkn=30, fhr=24))
    ml2 = mh(ab(at(spin=-122, px=2, **ML), fhp=-125, fkn=4, fhr=20))      # the heel passes furthest forward
    ml3 = mh(ab(at(spin=-200, px=2, **ML), fhp=-110, fkn=10, fhr=20))
    ml4 = mh(ab(at(spin=-290, py=-10, lean=40, head=-8), fhp=-40, fkn=40))
    KV["meialua"] = keys((4, ml0), (3, ml1), (3, ml2), (3, ml3), (4, ml4), (8, at(spin=-360)))
    # QUEIXADA: the other way round: she turns her back, and the straight front leg swings in
    # from the outside across the jaw
    q0 = arm(at(spin=170, twist=10, lean=4, py=-2, head=-8), "f", 8, 58, bend=60)
    q1 = ab(at(spin=300, lean=-8, py=1), nhp=86, nkn=40, nhr=26)
    q2 = ab(at(spin=405, lean=-18, py=3, px=2), nhp=110, nkn=4, nhr=22)
    q3 = ab(at(spin=440, lean=-12, py=2, px=2), nhp=90, nkn=14, nhr=18)
    for q_ in (q1, q2, q3): q_.update(nsh=S["nsh"] + 40, nel=30, fsh=S["fsh"] + 30, fel=20)
    KV["queixada"] = keys((4, q0), (3, q1), (3, q2), (3, q3), (9, at(spin=360)))
    # MARTELO TRIPLO (linker): the rear shin whips in three times without the foot touching
    # down, climbing from the thigh to the ribs to the head
    mlo = arm(fl(leg(at(twist=34, spin=-50, lean=-6, px=3, py=1), "f", 34, 26, bend=4), 4, 62), "n", -8, 50, bend=60)
    mhi = arm(fl(leg(at(twist=44, spin=-62, lean=-26, px=3, py=3), "f", 33, 70, bend=2), 4, 62), "n", -10, 48, bend=60)
    KV["martelos"] = keys((4, m0), (3, mlo), (3, m0), (3, m1), (3, m0), (3, mhi), (10, at()))
    # BALAO: the clinch throw, both arms wrap the body and turn it over the hip
    t0 = arm(arm(at(lean=8, px=5), "f", 28, 70, bend=60), "n", 24, 64, bend=60)
    t1 = at(lean=30, twist=70, spin=30, py=-8, nhp=20, nkn=40, fhp=30, fkn=50)
    t1 = arm(arm(t1, "f", 12, 82, bend=60), "n", 8, 76, bend=60)
    KV["throw"] = keys((4, t0), (20, t1), (12, at()))
    # VOO KICK: tucked in the air, then the front leg snaps out straight and down at the head
    TUCK = dict(nhp=50, nkn=100, fhp=70, fkn=110, nan=30, fan=30)
    jk0 = at(lean=-6, nsh=40, nel=150, **TUCK)
    jk1 = leg(at(lean=6, fhp=70, fkn=110, fan=30), "n", pel[0] + 32, pel[1] - 4, bend=0)
    jk1 = dict(jk1, nsh=S["nsh"] + 60, nel=150)
    KV["jkick"] = keys((3, jk0), (3, jk1), (3, jk1), (10, at(**TUCK)))

    # ------------------------------------------------------------ the navalha
    # The navalha cuts in arcs, never thrusts: the hand flicks it open off the strap and the
    # wrist carries the edge across the target, the body turning behind it.
    gh = lambda q: guard(q, "f", 14, 64)
    # SLASH: drawn off the thigh, raised high outside, then cut down and across the face
    n0 = gun(fold(at(twist=-14, px=-1, lean=2)), 0.4)
    n1 = gh(gun(arm(at(twist=-6, lean=0, px=2), "n", 12, 80, z=12, bend=70), 1.0))
    n2 = gh(gun(arm(at(twist=30, spin=8, lean=12, px=6), "n", 34, 66, z=4, bend=14), 1.0))
    n3 = gh(gun(arm(at(twist=44, spin=12, lean=14, px=6), "n", 28, 46, z=-6, bend=40), 1.0))
    # NAVALHA (linker): three cuts: down across the face, backhand up through the
    # stomach, and down across the face again
    nb = gh(gun(arm(at(twist=-12, lean=8, px=5), "n", 34, 54, z=4, bend=14), 1.0))
    KV["slash"] = keys((3, n0), (3, n1), (2, n2), (2, n3), (2, nb), (2, n1), (2, n2), (3, n3), (6, fold(at())))
    # FLICK: the backhand on the way back, from low across to high outside
    f0 = gh(gun(arm(at(twist=40, spin=10, lean=12, px=4), "n", 26, 46, z=-6, bend=40), 1.0))
    f1 = gh(gun(arm(at(twist=-10, lean=4, px=5), "n", 34, 66, z=6, bend=14), 1.0))
    f2 = gh(gun(arm(at(twist=-24, lean=0, px=3), "n", 18, 80, z=12, bend=60), 1.0))
    KV["flick"] = keys((2, f0), (2, f1), (2, f2), (4, f2), (7, fold(at())))
    # SHIN CUT: a low lunge on the front leg, the blade sweeping across the knees
    lunge = dict(py=-15, lean=28, px=5)
    k0 = gun(fold(at(py=-8, lean=12)), 0.4)
    k1 = guard(gun(arm(at(twist=-10, **lunge), "n", 10, 30, z=10, bend=60), 1.0), "f", 16, 52)
    k2 = guard(gun(arm(at(twist=30, **lunge), "n", 36, 16, z=0, bend=14), 1.0), "f", 16, 52)
    k3 = guard(gun(arm(at(twist=40, **lunge), "n", 26, 10, z=-6, bend=40), 1.0), "f", 16, 52)
    KV["shincut"] = keys((3, k0), (3, k1), (2, k2), (2, k3), (4, k3), (8, fold(at())))

    # ------------------------------------------------------------ Fatality: NAVALHA DE SANGUE
    # A meia lua de compasso drops them to their knees.  She flicks the razor open and shows it
    # beside her face, opens their face with a flurry of cuts, takes a fistful of hair, wrenches
    # the head back to bare the throat, holds it, and draws the blade slowly across.  She lets
    # go, they pitch face first into the blood, and she snaps it off the blade before folding it.
    # (kneeling victim at close range: head about (32, 54), throat about (31, 47))
    KV["fat_grab"] = keys((4, at(px=4)), (4, at(px=5)))                  # (kept for the table)
    fo0 = gun(fold(at(px=4, lean=4, twist=-10)), 0.3)
    fo1 = guard(gun(arm(at(px=4, lean=-2, twist=-14, head=-4), "n", 10, 80, z=8, bend=120), 1.0), "f", 16, 60)
    fo2 = guard(gun(arm(at(px=5, lean=6, twist=10), "n", 26, 64, z=8, bend=30), 1.0), "f", 16, 60)
    KV["fat_open"] = keys((4, fo0), (5, fo1), (16, fo1), (5, fo2), (6, fo2))
    # the flurry: forehand and backhand cuts across the kneeling victim's face
    fh = lambda q: guard(q, "f", 14, 60)
    sa0 = fh(gun(arm(at(px=6, lean=2, twist=-6, py=-1), "n", 14, 76, z=10, bend=90), 1.0))
    sa1 = fh(gun(arm(at(px=8, lean=12, twist=36, py=-2), "n", 34, 46, z=-4, bend=14), 1.0))
    KV["fat_slash"] = keys((0, sa0), (2, sa1), (2, sa1))
    sb0 = fh(gun(arm(at(px=7, lean=10, twist=36, py=-2), "n", 30, 42, z=-4, bend=30), 1.0))
    sb1 = fh(gun(arm(at(px=8, lean=4, twist=-4, py=-1), "n", 36, 68, z=8, bend=12), 1.0))
    KV["fat_back"] = keys((0, sb0), (2, sb1), (2, sb1))
    # the hair: the lead hand reaches over the crown, takes a fistful and wrenches it back; the
    # razor hand cocks high and wide, the edge turned to the throat
    hr0 = gun(arm(arm(at(px=8, lean=10, twist=10), "f", 36, 62, bend=40), "n", 20, 70, z=10, bend=90), 1.0)
    hr1 = gun(arm(arm(at(px=6, lean=-4, twist=-6, py=1), "f", 26, 60, bend=70), "n", 18, 66, z=12, bend=80), 1.0)
    KV["fat_hair"] = keys((0, sb1), (4, hr0), (3, hr1), (6, hr1))
    # the throat: one slow draw, the edge laid in under the jaw and pulled all the way across
    tc0 = gun(arm(arm(dict(hr1), "f", 26, 60, bend=70), "n", 36, 50, z=10, bend=30), 1.0)
    tc1 = gun(arm(arm(at(px=6, lean=2, twist=20, py=0), "f", 26, 60, bend=70), "n", 30, 46, z=0, bend=40), 1.0)
    tc2 = gun(arm(arm(at(px=6, lean=6, twist=40, py=0), "f", 26, 60, bend=70), "n", 22, 48, z=-10, bend=70), 1.0)
    tc3 = gun(arm(arm(at(px=5, lean=4, twist=44), "f", 18, 66, bend=90), "n", 12, 56, z=-8, bend=100), 1.0)
    KV["fat_cut"] = keys((0, hr1), (4, tc0), (6, tc1), (6, tc2), (5, tc3), (10, tc3))
    # the blood flicked off the blade with a snap of the wrist, then folded and back into the ginga
    bs0 = gun(arm(at(px=4, lean=2, twist=10, head=14), "n", 24, 52, z=8, bend=40), 1.0)
    bs1 = gun(arm(at(px=4, lean=4, twist=-8, head=16), "n", 30, 26, z=8, bend=10), 1.0)
    KV["fat_shake"] = keys((0, tc3), (6, bs0), (2, bs1), (8, bs1))
    fw_s = arm(arm(at(px=4, py=1, lean=-2, head=12), "f", 4, 44, bend=20), "n", -2, 42, bend=20)
    KV["fat_win"] = keys((0, bs1), (6, fold(at(px=4, lean=2, head=16))), (8, fw_s), (14, fw_s),
                         (8, arm(at(px=2, head=4), "f", 18, 68, bend=120)), (40, at()))

    M = F.M
    BLADE = (16, 14, 9, 9)     # around the blade tip: the blade itself plus a little more than a fist's reach
    moves = [
        M("slap",      "Y",                  KV["slap"],     9, 0,  6, 0,  2, 2, "GALOPANTE"),
        M("elbow",     "X slap>X",           KV["elbow"],    5, 0, 13, 0, -3, 4, "COTOVELADA"),
        M("martelo",   "B slap>B",           KV["martelo"],  15, 0, 15, 0, -4, 2, "MARTELO"),
        M("armada",    "A martelo>A",        KV["armada"],   15, 0, 18, 1, -8, 3, "ARMADA"),
        M("chapa",     "dB",                 KV["chapa"],    12, 2,  9, 0, -2, 3, "CHAPA BAIXA"),
        M("ponteira",  "dX",                 KV["ponteira"], 12, 1, 15, 2, -12, 3, "PONTEIRA"),
        M("sweep",     "dA",                 KV["sweep"],    12, 2, 14, 3, -14, 0, "RASTEIRA"),
        M("bencao",    "fB elbow>B",         KV["bencao"],   15, 1, 14, 0, -4, 5, "BENCAO"),
        M("meialua",   "fA bencao>A",        KV["meialua"],  15, 0, 20, 1, -12, 4, "MEIA LUA"),
        M("queixada",  "bA",                 KV["queixada"], 12, 0, 17, 1, -8, 2, "QUEIXADA"),
        M("throw",     "L",                  KV["throw"],    6, 9, 22, 1, 0, 0, "BALAO"),
        M("jpunch",    "jY jX",              KV["slap"],     9, 1, 11, 0, 0, 0, "AIR SLAP"),
        M("jkick",     "jB jA",              KV["jkick"],    12, 1, 15, 0, 0, 0, "VOO KICK"),
        # the navalha: a little more reach than the kicks, and the blade is out for all three
        M("slash",     "bY",                 KV["slash"],    19, 1, 6, 0, -2, 0, "NAVALHA", box=BLADE, kind=F.KIND_LINK,
          hits=[2, 4, 6], levels=[0, 1, 0]),
        # the combo grammar: auto-doubles (a plain button after an opener or a linker)
        F.AD("Y", KV["slap"],    9, 0, 5, "DOUBLE GALOPANTE"),
        F.AD("X", KV["elbow"],   5, 0, 6, "DOUBLE COTOVELADA"),
        F.AD("B", KV["martelo"], 15, 0, 6, "DOUBLE MARTELO"),
        F.AD("A", KV["chapa"],   12, 2, 5, "DOUBLE CHAPA"),
        M("martelos",  "bB",                 KV["martelos"], 15, 1, 5, 0, -2, 3, "MARTELO TRIPLO", kind=F.KIND_LINK,
          hits=[1, 3, 5], levels=[2, 1, 0]),
        M("shincut",   "dY",                 KV["shincut"],  19, 2, 10, 0, -6, 0, "SHIN CUT", box=BLADE),
        # the Fatality's pieces: no input, the script plays them
        M("fat_grab",  "", KV["fat_grab"],  9, 9, 0, 0, 0, 0, "-"),
        M("fat_open",  "", KV["fat_open"],  19, 9, 0, 0, 0, 0, "-"),
        M("fat_slash", "", KV["fat_slash"], 19, 0, 0, 0, 0, 0, "-", box=BLADE),
        M("fat_back",  "", KV["fat_back"],  19, 0, 0, 0, 0, 0, "-", box=BLADE),
        M("fat_hair",  "", KV["fat_hair"],  9, 9, 0, 0, 0, 0, "-"),
        M("fat_cut",   "", KV["fat_cut"],   19, 0, 0, 0, 0, 0, "-", box=BLADE),
        M("fat_shake", "", KV["fat_shake"], 19, 9, 0, 0, 0, 0, "-"),
        M("fat_win",   "", KV["fat_win"],   6, 9, 0, 0, 0, 0, "-"),
    ]
    return A, moves, KV

#!/usr/bin/env python3
"""DIEGO SANTOS's animation set: pro wrestling, the heavyweight (sculpt.py standard).

Written like anim_jack.py: poses are changes from his stance, and the hands and feet
of strikes are placed by target with arm(q, side, x, y) / leg(...), x forward from
the pelvis, y up from the floor.  Reference points in the stance: head (8, 82),
chest (4, 72), pelvis (0, 42).  An opponent at the usual exchange distance (his
radius is the biggest) has the chin near (35, 70), ribs near (35, 52), knees near
(34, 20).

WEIGHT  Nothing he does is quick.  Every strike loads first (the weight goes back or
    down, the knees give), moves the whole body through it, and the body keeps going
    after the blow lands; the recovery is long and the feet resettle.  The walk is a
    lumber: each step drops the body onto the leg and rolls the shoulders.
GRAPPLES  His throws hold the opponent through the whole move (fighters.GRABS): each
    one describes, key by key after the grab, the opponent's whole-body pose and which
    of their joints sits in which of his hands, so the opponent is lifted, turned over,
    carried and slammed with him, and lands where the move puts them.
THE CHAIR  A steel folding chair summoned into his near (rear) hand for the moves that
    use it (pose key "gun": 0 = not there, 1 = in the hand; "gunrot" turns it in the
    hand).  It appears with a flash on the frame it is needed, and is gone again before
    the stance.
"""
import math

def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "DIEGO"][0]
    S = ch["stance"]
    J0 = F.fk(ch, S)

    def at(**kw):
        """absolute pose from stance + changes; legs the changes leave alone stay planted"""
        q = dict(S)
        for k, v in kw.items(): q[k] = S[k] + v
        for side, keys_, aj in (("n", ("nhp", "nkn", "nhr"), 12), ("f", ("fhp", "fkn", "fhr"), 15)):
            if not any(k in kw for k in keys_) and any(k in kw for k in ("py", "px", "pz", "spin")):
                q = F.solve_leg(ch, q, side, J0[aj])
        return q

    def arm(q, side, x, y, z=None, bend=None, elbow=None):
        return F.solve_arm(ch, q, side, (x, y) if z is None else (x, y, z), bend, elbow)

    def guard(q, side, x, y, bend=120):     # a hand kept up, placed relative to the body as it moves
        dx = q["px"] - S["px"]
        return F.solve_arm(ch, q, side, (x + dx, y + q["py"] - S["py"]), bend)

    def leg(q, side, x, y, z=None, bend=None):
        return F.solve_leg(ch, q, side, (x, y) if z is None else (x, y, z), bend)

    def chair(q, rot=0.0):
        return dict(q, gun=1.0, gunrot=rot)

    def grip2(q, t=0.18):
        """the far hand joins the near one on the chair, t of the way up its legs"""
        J = F.fk(ch, q)
        a, b = J[18], J[19]
        p = tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
        return arm(q, "f", p[0], p[1], bend=60)

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]

    # ================================================================ movement and reactions
    A = {}
    # breathing: the chest heaves, the shoulders roll forward, the hands open and close
    A["idle"] = keys((18, at(py=-1.6, lean=2.0, head=2, nsh=4, fsh=4, nel=6, fel=6)), (18, at(py=0.4, lean=-0.5)))
    # the lumber: each step the body drops onto the planted leg and the shoulders roll
    A["walkf"] = keys((6, at(px=3.0, py=-2.4, twist=6, lean=3, fhp=8, fkn=26, nhp=-22, nkn=20, nan=10, nsh=-4, fsh=8)),
                      (6, at(px=0.5, py=0.6, twist=-6, lean=0, fhp=0, fkn=38, nhp=-8, nkn=8, nsh=6, fsh=-4)))
    A["walkb"] = keys((7, at(px=-3.0, py=-2.4, twist=-6, nhp=-26, nkn=16, fhp=16, fkn=32, lean=-1)),
                      (7, at(px=-0.5, py=0.6, twist=6, nhp=-10, nkn=8, fhp=28, fkn=30)))
    cr = at(py=-14, lean=14, head=-2, nhp=24, nkn=62, fhp=50, fkn=84, nan=0)
    A["crouch"] = keys((1, cr))
    # guard: forearms up across the face, the bracers take it
    g = at(lean=8, head=-6, twist=6, py=-2)
    g = arm(g, "f", 24, 74, bend=140); g = arm(g, "n", 18, 70, bend=145)
    A["guard"] = keys((1, g))
    cg = dict(cr, lean=S["lean"] + 16)
    cg = arm(cg, "f", 22, 58, bend=140); cg = arm(cg, "n", 16, 54, bend=145)
    A["cguard"] = keys((1, cg))
    # hit high: the head goes back, the body barely moves (he is heavy)
    A["hit"] = keys((3, at(lean=-12, head=-20, twist=-6, px=-2, fsh=-18, fel=-10, nsh=-8)),
                    (8, at(lean=-4, head=-4, px=-1.5, fsh=-6)))
    A["hitlow"] = keys((3, at(py=-5, lean=20, head=8, px=-2, fsh=-16, nsh=-18, nel=16, nhp=-4, nkn=14)),
                       (8, at(py=-2, lean=6)))
    # knocked down: he topples like a tree, the floor takes it
    A["fall"] = keys((6, at(py=-10, lean=-50, spin=20, head=-12, px=-6, nsh=80, nel=-30, fsh=60, fel=-30, nhp=46, fhp=30)),
                     (8, at(py=-35, lean=-92, spin=40, head=-4, px=-15, nsh=118, nel=-40, fsh=104, fel=-40, nhp=70, nkn=40, fhp=78, fkn=12)))
    down = at(py=-38, lean=-94, spin=40, head=6, px=-15, nsh=124, nel=-46, fsh=110, fel=-40, nhp=78, nkn=34, fhp=84, fkn=12, nan=-20, fan=-30)
    A["down"] = keys((1, down))
    A["ko"] = keys((1, dict(down, head=S["head"] + 14, nsh=S["nsh"] + 140, fsh=S["fsh"] + 118)))
    # getting up is work: rolls to a knee, pushes off it, stands
    A["getup"] = keys((0, down), (8, at(py=-26, lean=-26, spin=20, px=-9, nsh=36, nel=-10, fsh=20, nhp=72, nkn=102, fhp=30, fkn=72)),
                      (8, at(py=-12, lean=30, px=-4, nhp=44, nkn=64, fhp=34, fkn=56, fsh=-30, nsh=-20)), (4, at(py=-2)))
    A["launched"] = keys((6, at(lean=-36, head=-22, spin=10, nsh=70, nel=-30, fsh=60, fel=-40, nhp=30, nkn=40, fhp=40, fkn=60)),
                         (10, at(lean=-72, head=-10, spin=30, nsh=100, nel=-40, fsh=90, fel=-40, nhp=50, nkn=30, fhp=60, fkn=50)))
    A["thrown"] = keys((8, at(py=10, lean=-60, spin=20, nsh=110, fsh=100, nhp=40, fhp=20, nkn=30, fkn=40)),
                       (8, at(py=0, lean=-92, spin=40, nsh=130, fsh=120, nhp=70, fhp=70, nkn=20, fkn=20)))
    # win: both arms up, then he beats his chest - the champion
    w1 = at(py=1, lean=-6, head=14, twist=14); w1 = arm(w1, "n", 0, 112, bend=20); w1 = arm(w1, "f", 22, 112, bend=20)
    w2 = at(py=-1, lean=4, head=6, twist=4); w2 = arm(w2, "n", 14, 74, bend=150); w2 = arm(w2, "f", 18, 72, bend=150)
    A["win"] = keys((16, w1), (10, w1), (8, w2), (6, w1))
    # jump: a heavy squat, then not very high
    A["jump"] = keys((2, at(py=-10, lean=14, nhp=30, nkn=50, fhp=50, fkn=70)),
                     (5, at(py=2, lean=6, nhp=46, nkn=90, fhp=60, fkn=100, nan=30, fan=30)))
    A["dashf"] = keys((3, at(py=-5, lean=24, px=5, fhp=30, fkn=30, nhp=-30, nkn=24, nan=20)), (5, at(py=-2, lean=8)))
    A["dashb"] = keys((3, at(py=1, lean=-4, px=-4, nhp=-26, nkn=12, fhp=12, fkn=26)), (5, at(py=-2, lean=2)))
    A["dizzy"] = keys((12, at(py=-6, lean=-6, head=22, twist=14, fsh=-50, fel=-20, nsh=-30, nel=-30, nkn=26, fkn=14, px=-2)),
                      (12, at(py=-3, lean=4, head=12, twist=-10, fsh=-56, fel=-14, nsh=-36, nel=-24, nkn=14, fkn=30, px=1)),
                      (10, at(py=-2, fsh=-40, nsh=-30)))
    A["sidestep"] = keys((5, at(py=-3, pz=6)), (5, at(py=-1)))

    # ================================================================ strikes (bare fists)
    KD = {}
    # HEAVY JAB: the lead fist, the shoulder behind it, a short step
    j0 = at(twist=6, px=-1, py=-1, lean=14); j0 = arm(j0, "f", 22, 70, bend=110)
    j1 = at(lean=22, twist=-10, px=3, py=-2, fhp=32, fkn=34); j1 = arm(j1, "f", 40, 72, z=0, bend=10)
    KD["jab"] = keys((3, j0), (3, j1), (7, at(py=-1)))
    # HAYMAKER: the rear hand loads way back, the weight swings through and the fist comes
    # round at the jaw; he keeps turning after it lands
    h0 = at(twist=-30, spin=-6, lean=6, py=-3, px=-2, nhp=-20, nkn=22); h0 = arm(h0, "n", -14, 74, bend=90)
    h1 = at(twist=34, spin=10, lean=20, py=-4, px=5, nan=40, nhp=-10, nkn=16)
    h1 = dict(h1, nsh=92, nsr=70, nel=70); h1 = guard(h1, "f", 22, 64)
    h2 = at(twist=44, spin=14, lean=24, py=-5, px=6, nan=40); h2 = dict(h2, nsh=84, nsr=80, nel=100); h2 = guard(h2, "f", 20, 62)
    KD["haymaker"] = keys((6, h0), (4, h1), (4, h2), (10, at(py=-1)))
    # LEAD HOOK: shorter, the elbow up level
    k0 = arm(at(twist=-22, lean=10, py=-2), "f", 18, 74, bend=110)
    k1 = at(twist=26, spin=6, lean=16, py=-3, px=3, fan=20); k1 = dict(k1, fsh=92, fsr=72, fel=92); k1 = guard(k1, "n", 16, 62)
    KD["hook"] = keys((4, k0), (3, k1), (10, at()))
    # UPPERCUT: sinks under, then the whole body rises up through the rear fist
    u0 = at(py=-12, lean=28, twist=-14); u0 = arm(u0, "n", 12, 44, bend=100)
    u1 = at(py=2, lean=4, twist=30, spin=8, px=8, nan=30); u1 = arm(u1, "n", 26, 74, z=4, elbow=(22, 52)); u1 = guard(u1, "f", 22, 66)
    u2 = dict(u1, py=S["py"] + 3, lean=S["lean"] - 16); u2 = arm(u2, "n", 22, 92, bend=40)
    KD["uppercut"] = keys((7, u0), (4, u1), (3, u2), (12, at()))
    # BODY HOOK: drops the level, the lead fist digs into the ribs
    b0 = at(py=-10, lean=28, twist=-22)
    b1 = at(py=-13, lean=32, twist=24, px=3); b1 = dict(b1, fsh=72, fsr=60, fel=76); b1 = arm(b1, "f", 38, 52, z=0, bend=70)
    b1 = guard(b1, "n", 14, 58)
    KD["bodyhook"] = keys((5, b0), (3, b1), (10, at(py=-2)))
    # CLOTHESLINE: two heavy steps in with the lead arm straight out at neck height;
    # it hits like a gate swinging shut, and he follows through past the body
    c0 = at(py=-4, lean=6, twist=-24, px=-2); c0 = arm(c0, "f", -2, 82, bend=40)
    c1 = at(py=-6, lean=14, twist=-8, px=8, fhp=34, fkn=30, nhp=-34, nkn=12, nan=30); c1 = arm(c1, "f", 34, 76, z=-4, bend=5)
    c2 = at(py=-6, lean=22, twist=20, spin=10, px=14, fhp=30, fkn=34, nhp=-30, nkn=14, nan=30); c2 = arm(c2, "f", 40, 72, z=4, bend=5)
    c3 = at(py=-5, lean=20, twist=40, spin=20, px=14, fhp=30, fkn=34, nhp=-30, nkn=14); c3 = arm(c3, "f", 28, 70, z=12, bend=20)
    KD["clothesline"] = keys((8, c0), (5, c1), (3, c2), (5, c3), (14, at()))
    # BIG BOOT: the lead leg comes up flat-footed into the face
    t0 = at(lean=-6, fhp=70, fkn=96, py=1, fan=-10); t0 = guard(t0, "f", 14, 70)
    t1 = at(lean=-18, px=4, py=2, fhp=100, fkn=4, fan=-30); t1 = guard(t1, "f", 10, 70)
    KD["bigboot"] = keys((6, t0), (4, t1), (3, t1), (12, at()))
    # KNEE LIFT: grabs the neck and drives the rear knee up into the gut
    q0 = arm(arm(at(lean=8, px=2), "f", 36, 72, bend=40), "n", 32, 70, bend=40)
    q1 = at(lean=-6, px=6, py=2, nhp=104, nkn=118, nan=40, fkn=12)
    q1 = arm(arm(q1, "f", 34, 66, bend=50), "n", 32, 64, bend=50)
    KD["kneelift"] = keys((4, q0), (3, q1), (11, at()))
    # STOMP: the lead foot raised high and brought down onto the opponent's foot
    s0 = at(fhp=64, fkn=96, lean=-4, py=3, fan=-20)
    s1 = leg(at(lean=14, py=-5, px=4), "f", 32, 4, bend=30)
    KD["stomp"] = keys((6, s0), (3, s1), (12, at(py=-1)))
    # SHOULDER TACKLE: drops his shoulder and drives in with everything
    a0 = at(py=-12, lean=34, twist=-20, nhp=-10, nkn=40, fhp=40, fkn=60)
    a0 = guard(guard(a0, "f", 8, 56), "n", 4, 52)
    a1 = at(py=-10, lean=38, twist=-30, px=12, fhp=40, fkn=30, nhp=-40, nkn=20, nan=40)
    a1 = guard(guard(a1, "f", 14, 56), "n", 8, 52)
    KD["tackle"] = keys((6, a0), (5, a1), (4, a1), (12, at()))

    # ---- linkers
    # CHOP FLURRY: knife-edge chops to the chest, the arms alternating, the last one biggest
    cw_f = arm(at(twist=-16, lean=8), "f", 8, 86, bend=70)
    ch_f = arm(at(twist=16, lean=18, px=3, py=-2), "f", 38, 60, z=0, bend=30)
    cw_n = arm(at(twist=-26, lean=6), "n", -6, 84, bend=70)
    ch_n = arm(at(twist=30, spin=8, lean=20, px=4, py=-2, nan=30), "n", 38, 62, z=0, bend=30)
    cw_b = arm(at(twist=-34, lean=0, py=-2), "f", -4, 92, bend=60)
    ch_b = arm(at(twist=22, spin=6, lean=24, px=5, py=-4, fan=20), "f", 40, 58, z=0, bend=20)
    KD["chops"] = keys((4, cw_f), (3, ch_f), (3, cw_n), (3, ch_n), (4, cw_b), (3, ch_b), (12, at()))
    # HEADBUTTS: both hands take the head, and the forehead comes down three times
    HB = (34, 70)
    def holdhead(q):
        return arm(arm(q, "f", HB[0], HB[1] + 2, bend=60), "n", HB[0] - 2, HB[1] - 2, bend=60)
    hb0 = holdhead(at(lean=6, px=2, head=-14))
    hbb = holdhead(at(lean=-8, px=1, head=-24, py=1))
    hbh = holdhead(at(lean=26, px=4, head=20, py=-3))
    hbH = holdhead(at(lean=32, px=5, head=26, py=-5, nkn=24, fkn=44))
    KD["headbutts"] = keys((4, hb0), (4, hbb), (3, hbh), (3, hbb), (3, hbh), (5, hbb), (3, hbH), (12, at()))

    # ---- air
    TUCK = dict(nhp=40, nkn=90, fhp=60, fkn=100, nan=30, fan=30)
    # FLYING ELBOW: the near elbow driven down out of the jump
    e0 = at(lean=-6, **TUCK); e0 = dict(e0, nsh=150, nsr=40, nel=150)
    e1 = at(lean=30, **TUCK); e1 = dict(e1, nsh=60, nsr=40, nel=150)
    KD["jelbow"] = keys((3, e0), (3, e1), (10, at(**TUCK)))
    # BIG SPLASH: the whole belly, arms and legs spread
    p0 = at(lean=10, **TUCK)
    p1 = at(lean=60, nhp=-20, nkn=10, fhp=-10, fkn=10, nsh=130, nel=10, fsh=140, fel=10)
    KD["jsplash"] = keys((3, p0), (4, p1), (10, at(**TUCK)))

    # ================================================================ the chair
    # CHAIR SHOT: the chair appears in his hand, goes up over his head in both hands, and
    # comes down flat on the skull with everything he has
    cs0 = at(lean=4, twist=-10, py=-1); cs0 = arm(cs0, "n", 10, 70, bend=90)
    cs1 = chair(arm(at(lean=-12, twist=-14, py=1, head=8), "n", 2, 104, bend=60), rot=-20)
    cs1 = grip2(cs1)
    cs2 = chair(arm(at(lean=34, twist=10, py=-10, px=6, head=-4, nhp=-24, nkn=30, fhp=34, fkn=40), "n", 36, 70, bend=20), rot=10)
    cs2 = grip2(cs2)
    cs3 = chair(arm(at(lean=40, twist=12, py=-12, px=6, head=-2, nhp=-24, nkn=34, fhp=34, fkn=44), "n", 38, 54, bend=20), rot=20)
    cs3 = grip2(cs3)
    cs4 = chair(arm(at(lean=16, py=-4, px=2), "n", 24, 46, bend=60), rot=30)
    KD["chairshot"] = keys((4, cs0), (1, dict(cs0, gun=1.0, gunrot=-20)), (9, cs1), (4, cs2), (3, cs3), (6, cs4), (1, dict(cs4, gun=0.0)), (8, at()))

    # ================================================================ grapples
    # Victim poses are written whole (absolute angles, as fighters.VICTIM) in the
    # victim's own frame (forward = toward him).  rot() turns a pose rigidly about the
    # pelvis: + pitches it forward (face down), - back (face up).
    def rot(q, th):
        q = dict(q)
        q["lean"] = q.get("lean", 0) + th
        for k in ("nhp", "fhp", "nsh", "fsh"): q[k] = q.get(k, 0) - th
        return q
    VB = dict(lean=0, head=0, twist=0, spin=-4, px=0, py=0, pz=0, nsh=10, nsr=10, nel=30, fsh=-8, fsr=10, fel=30,
              nhp=0, nhr=0, nkn=12, fhp=4, fhr=0, fkn=14, nan=0, fan=0)
    def V(**kw):
        q = dict(VB); q.update(kw); return q
    HANDS = (6, 9)          # anchor on the midpoint of both his hands

    # ---------------- BODY SLAM (L): scoop, up over the head, and down on the back
    bs0 = at(lean=24, py=-6, px=3); bs0 = arm(arm(bs0, "f", 34, 60, bend=60), "n", 32, 50, bend=60)
    bs1 = at(lean=36, py=-16, px=4, nhp=-10, nkn=44, fhp=40, fkn=66)            # dips under, arms in low
    bs1 = arm(arm(bs1, "f", 32, 56, bend=80), "n", 30, 34, bend=60)
    bs2 = at(lean=6, py=-4, px=2, twist=-6)                                       # stands, the weight on his chest
    bs2 = arm(arm(bs2, "f", 20, 82, bend=100), "n", 18, 64, bend=90)
    bs3 = at(lean=-8, py=1, px=1, twist=-4, head=10)                               # pressed up over the head
    bs3 = arm(arm(bs3, "f", 16, 104, bend=40), "n", 10, 100, bend=40)
    bs4 = dict(bs3, lean=S["lean"] - 10); bs4 = arm(arm(bs4, "f", 18, 106, bend=36), "n", 12, 102, bend=36)
    bs5 = at(lean=40, py=-14, px=6, head=-10, nhp=-20, nkn=36, fhp=40, fkn=50)     # SLAM
    bs5 = arm(arm(bs5, "f", 40, 34, bend=40), "n", 34, 30, bend=40)
    bs6 = at(lean=30, py=-8, px=4, head=-4); bs6 = arm(arm(bs6, "f", 34, 44, bend=60), "n", 28, 40, bend=60)
    KD["bodyslam"] = keys((5, bs0), (6, bs1), (8, bs2), (8, bs3), (5, bs4), (5, bs5), (6, bs6), (14, at()))
    v_bs = [
        (V(lean=-14, head=-10, nsh=40, nel=60, fsh=30, fel=60, nkn=24, fkn=20), ("j", 0, HANDS, 2, 0)),
        (rot(V(head=-20, nsh=110, nel=40, fsh=140, fel=30, nkn=30, fkn=40, nhp=10), -60), ("j", 0, HANDS, 0, -6)),
        (rot(V(head=-14, nsh=120, nel=30, fsh=150, fel=20, nkn=24, fkn=36, nhp=10), -88), ("j", 0, HANDS, -4, -8)),
        (rot(V(head=-10, nsh=100, nel=50, fsh=160, fel=30, nkn=30, fkn=44, nhp=14), -92), ("j", 0, HANDS, -4, -8)),
        (rot(V(head=10, nsh=170, nel=20, fsh=160, fel=20, nkn=20, fkn=30), -94), ("floor", 34)),
        ("down", ("floor", 34)),
        ("down", ("floor", 34)),
    ]

    # ---------------- VERTICAL SUPLEX (bL): front facelock, straight up and held
    # upside down, then he falls back and drives them down on their back behind him
    su0 = at(lean=20, px=3); su0 = arm(arm(su0, "f", 34, 70, bend=50), "n", 32, 56, bend=60)
    su1 = at(lean=30, py=-6, px=2, head=-6)                                       # the head under his arm
    su1 = arm(arm(su1, "f", 18, 70, bend=150, elbow=(12, 80)), "n", 28, 50, bend=70)
    su2 = at(lean=20, py=-14, px=1, nhp=-14, nkn=40, fhp=38, fkn=62)             # sets his base
    su2 = arm(arm(su2, "f", 16, 66, bend=150, elbow=(10, 76)), "n", 26, 46, bend=70)
    su3 = at(lean=-14, py=1, px=-1, head=6)                                       # straight up
    su3 = arm(arm(su3, "f", 10, 80, bend=150, elbow=(4, 88)), "n", 20, 96, bend=40)
    su4 = dict(su3, lean=S["lean"] - 34, py=S["py"] + 2); su4 = arm(arm(su4, "f", 8, 82, bend=150, elbow=(2, 90)), "n", 18, 98, bend=40)
    su5 = at(lean=-60, py=-18, px=-8, head=-12, nhp=50, nkn=70, fhp=60, fkn=60)   # falls back
    su5 = arm(arm(su5, "f", -10, 76, bend=120), "n", -6, 86, bend=60)
    su6 = at(lean=-96, py=-37, px=-16, spin=20, head=-4, nhp=72, nkn=60, fhp=80, fkn=40)  # flat on the mat
    su6 = dict(su6, nsh=S["nsh"] + 130, nel=-10, fsh=S["fsh"] + 110, fel=-10)
    su7 = dict(down)
    KD["suplex"] = keys((5, su0), (6, su1), (6, su2), (8, su3), (14, su4), (5, su5), (4, su6), (10, su7),
                        (8, F.add(S, A["getup"][1][1])), (8, F.add(S, A["getup"][2][1])), (5, at()))
    v_su = [
        (V(lean=46, head=36, nsh=-30, nel=20, fsh=-20, fel=20, nkn=16, fkn=20), ("j", 3, (8,), 4, -6)),
        (V(lean=56, head=40, nsh=-40, nel=20, fsh=-30, fel=20, nkn=22, fkn=26), ("j", 3, (8,), 4, -8)),
        (rot(V(head=30, nsh=40, nel=10, fsh=50, fel=10, nkn=2, fkn=4, nhp=6, fhp=-2), 176), ("j", 0, (6,), 0, 8)),
        (rot(V(head=28, nsh=44, nel=10, fsh=46, fel=10, nkn=0, fkn=2, nhp=4, fhp=-2), 180), ("j", 0, (6,), 0, 8)),
        (rot(V(head=20, nsh=60, nel=30, fsh=70, fel=20, nkn=10, fkn=20, nhp=10), 225), ("j", 0, (6,), -4, 4)),
        (rot(V(head=-6, nsh=150, nel=30, fsh=160, fel=20, nkn=20, fkn=40), 266), ("floor", -86)),
        ("down", ("floor", -86)),
        ("down", ("floor", -86)), ("down", ("floor", -86)), ("down", ("floor", -86)),
    ]

    # ---------------- SPINEBUSTER (fL): catches them round the waist, lifts, turns,
    # and falls forward driving them into the mat with all his weight on top
    sp0 = at(lean=30, py=-8, px=5); sp0 = arm(arm(sp0, "f", 34, 52, bend=60), "n", 32, 46, bend=60)
    sp1 = at(lean=18, py=-4, px=3, twist=-14); sp1 = arm(arm(sp1, "f", 24, 62, bend=90), "n", 22, 54, bend=90)
    sp2 = at(lean=-2, py=0, px=2, twist=-34, spin=-14, head=6); sp2 = arm(arm(sp2, "f", 20, 72, bend=90), "n", 16, 66, bend=90)
    sp3 = at(lean=50, py=-20, px=12, head=-8, nhp=-30, nkn=50, fhp=50, fkn=96, nan=20)   # falls forward on them
    sp3 = arm(arm(sp3, "f", 44, 26, bend=60), "n", 38, 22, bend=60)
    sp4 = at(lean=64, py=-28, px=14, head=-10, nhp=-20, nkn=90, fhp=40, fkn=110)
    sp4 = arm(arm(sp4, "f", 44, 18, bend=90), "n", 38, 16, bend=90)
    sp5 = at(lean=36, py=-14, px=8, nhp=10, nkn=50, fhp=40, fkn=70)
    KD["spinebuster"] = keys((5, sp0), (6, sp1), (6, sp2), (5, sp3), (6, sp4), (8, sp5), (12, at()))
    v_sp = [
        (V(lean=-10, head=-14, nsh=40, nel=50, fsh=50, fel=40, nkn=20, fkn=16), ("j", 0, HANDS, 2, 2)),
        (rot(V(head=-20, nsh=90, nel=40, fsh=110, fel=40, nkn=40, fkn=60, nhp=30, fhp=20), -40), ("j", 0, HANDS, 0, 4)),
        (rot(V(head=-6, nsh=140, nel=30, fsh=150, fel=30, nkn=30, fkn=40, nhp=20), -92), ("floor", 32)),
        ("down", ("floor", 32)),
        ("down", ("floor", 32)), ("down", ("floor", 32)),
    ]

    # ---------------- BEAR HUG (dL): wraps them up, lifts them off their feet and
    # crushes the ribs three times; they arch and kick; then he dumps them down
    bh0 = at(lean=16, px=4); bh0 = arm(arm(bh0, "f", 36, 56, bend=60), "n", 34, 52, bend=60)
    def hug(q, sq):
        q = arm(q, "f", 28 - sq, 56, bend=120 + sq * 4); return arm(q, "n", 26 - sq, 50, bend=120 + sq * 4)
    bh1 = hug(at(lean=-4, py=-4, px=4, head=-6, nhp=-20, nkn=20, fhp=30, fkn=40), 0)     # lifts
    bhs = hug(at(lean=-14, py=0, px=3, head=-12, twist=-6), 4)                             # squeeze
    bhr = hug(at(lean=-6, py=-2, px=3, head=-4, twist=4), 0)                               # breath
    bh5 = at(lean=30, py=-10, px=6, head=-6); bh5 = arm(arm(bh5, "f", 40, 30, bend=60), "n", 36, 28, bend=60)
    KD["bearhug"] = keys((5, bh0), (6, bh1), (4, bhs), (5, bhr), (4, bhs), (5, bhr), (5, bhs), (5, bhr), (6, bh5), (12, at()))
    VH = dict(nsh=30, nel=80, fsh=40, fel=80)
    v_bh = [
        (V(lean=-10, head=-10, nkn=20, fkn=24, nhp=6, fhp=12, nan=-30, fan=-30, **VH), ("j", 0, HANDS, 4, 2)),
        (V(lean=-30, head=-36, nkn=30, fkn=50, nhp=10, fhp=30, nan=-40, fan=-40, nsh=120, nel=40, fsh=150, fel=30), ("j", 0, HANDS, 6, 2)),
        (V(lean=-14, head=-10, nkn=20, fkn=24, nhp=6, fhp=12, nan=-30, fan=-30, **VH), ("j", 0, HANDS, 4, 2)),
        (V(lean=-34, head=-40, nkn=40, fkn=20, nhp=20, fhp=6, nan=-40, fan=-40, nsh=140, nel=30, fsh=120, fel=40), ("j", 0, HANDS, 6, 2)),
        (V(lean=-14, head=-10, nkn=20, fkn=24, nhp=6, fhp=12, nan=-30, fan=-30, **VH), ("j", 0, HANDS, 4, 2)),
        (V(lean=-38, head=-44, nkn=50, fkn=50, nhp=24, fhp=24, nan=-40, fan=-40, nsh=160, nel=20, fsh=160, fel=20), ("j", 0, HANDS, 6, 2)),
        (V(lean=-20, head=-20, nkn=20, fkn=24, nhp=6, fhp=12, nan=-30, fan=-30, nsh=60, nel=40, fsh=70, fel=40), ("j", 0, HANDS, 4, 0)),
        (rot(V(head=-10, nsh=140, nel=30, fsh=150, fel=30, nkn=40, fkn=30, nhp=20), -94), ("floor", 30)),
        ("down", ("floor", 30)),
    ]

    # ================================================================ Fatality: STEEL CHAIR DECAPITATION
    # The opponent stands dazed in front of him (head near (35, 74)).  He takes the head
    # in both hands and drives his forehead through it: they drop to their knees (head
    # about (30, 52)).  He steps back, his hand opens, and the chair is there.  He takes
    # it in both hands, winds it back over his rear shoulder, and swings the edge of the
    # seat flat through the neck.  The head goes; he stands over the body with the chair,
    # lets it fall from his hand - gone - and raises both arms.
    fg0 = holdhead(at(lean=8, px=1, head=-10))
    fg1 = holdhead(at(lean=-10, px=0, head=-28, py=1))
    KD["fat_grab"] = keys((8, fg0), (10, fg1))
    fb1 = holdhead(at(lean=34, px=5, head=28, py=-6, nkn=26, fkn=46))
    fb2 = arm(arm(at(lean=16, px=2, head=10, py=-3), "f", 30, 54, bend=90), "n", 22, 50, bend=90)
    KD["fat_butt"] = keys((0, fg1), (4, fg1), (3, fb1), (8, fb2), (10, at(py=-1)))
    # the summoning: a step back, the rear hand opens low at his side ... and closes on steel
    fs0 = at(px=-18, py=-2, lean=10, twist=-10, head=6); fs0 = arm(fs0, "n", -4, 40, bend=40)
    fs1 = chair(arm(at(px=-18, py=-2, lean=10, twist=-10, head=6), "n", -2, 38, bend=40), rot=-170)
    fs2 = chair(arm(at(px=-18, py=-3, lean=6, twist=-14, head=4), "n", 2, 44, bend=60), rot=-150)
    KD["fat_summon"] = keys((10, fs0), (1, fs1), (14, fs2))
    # the wind-up: both hands on the chair, back over the rear shoulder, the seat edge-on
    fr = chair(arm(at(px=-18, py=-6, lean=-4, twist=-44, spin=-14, head=10, nhp=-24, nkn=26, fhp=30, fkn=40), "n", -22, 76, bend=70), rot=100)
    fr = grip2(fr)
    KD["fat_raise"] = keys((0, fs2), (12, fr), (10, fr))
    # the swing: level with the neck, through it, and on round
    fw1 = chair(arm(at(px=-14, py=-10, lean=24, twist=10, spin=0, head=-2, nhp=-34, nkn=24, fhp=40, fkn=50, nan=30), "n", 8, 56, bend=30), rot=0)
    fw1 = grip2(fw1)
    fw2 = chair(arm(at(px=-12, py=-11, lean=28, twist=40, spin=14, head=-4, nhp=-34, nkn=24, fhp=40, fkn=50, nan=30), "n", 18, 50, bend=10), rot=-30)
    fw2 = grip2(fw2)
    fw3 = chair(arm(at(px=-12, py=-9, lean=24, twist=60, spin=22, head=0, nhp=-34, nkn=24, fhp=40, fkn=50, nan=30), "n", 6, 46, bend=30), rot=-60)
    fw3 = grip2(fw3)
    KD["fat_swing"] = keys((0, fr), (4, fw1), (2, fw2), (6, fw3), (12, fw3))
    # over the body: the chair hangs from his hand, drops - gone - and both arms go up
    fo1 = chair(arm(at(px=-16, py=-2, lean=10, head=20, twist=10), "n", 0, 30, bend=10), rot=-10)
    fo2 = arm(at(px=-16, py=-2, lean=10, head=20, twist=10), "n", 0, 30, bend=10)
    fo3 = at(px=-16, py=1, lean=-6, head=14, twist=12); fo3 = arm(arm(fo3, "n", -10, 112, bend=20), "f", 12, 112, bend=20)
    KD["fat_win"] = keys((0, fw3), (14, fo1), (10, fo1), (1, fo2), (12, fo2), (14, fo3), (30, fo3))

    M = F.M
    moves = [   # heavy hands, heavy feet, and the grapples are the point
        M("jab",         "Y",          KD["jab"],         9, 0,  9, 0,  2, 2, "HEAVY JAB"),
        M("haymaker",    "X jab>X",    KD["haymaker"],    6, 0, 18, 0, -6, 3, "HAYMAKER"),
        M("hook",        "haymaker>Y", KD["hook"],        9, 0, 14, 0, -4, 2, "LEAD HOOK"),
        M("uppercut",    "dX hook>X",  KD["uppercut"],    6, 1, 18, 2, -14, 3, "UPPERCUT"),
        M("bodyhook",    "dY",         KD["bodyhook"],    9, 1, 13, 0, -3, 2, "BODY HOOK"),
        M("clothesline", "fX",         KD["clothesline"], 9, 0, 22, 1, -12, 7, "CLOTHESLINE"),
        M("bigboot",     "B",          KD["bigboot"],     15, 0, 16, 1, -10, 3, "BIG BOOT"),
        M("kneelift",    "fB",         KD["kneelift"],    11, 1, 13, 0, -3, 2, "KNEE LIFT"),
        M("stomp",       "dB",         KD["stomp"],       15, 2, 12, 0, -4, 1, "STOMP"),
        M("tackle",      "A",          KD["tackle"],      1, 1, 14, 0, -6, 9, "SHOULDER TACKLE"),
        M("chairshot",   "bX",         KD["chairshot"],   19, 0, 26, 1, -14, 2, "CHAIR SHOT"),
        M("bodyslam",    "L",          KD["bodyslam"],    6, 9, 22, 1, 0, 0, "BODY SLAM"),
        M("suplex",      "bL",         KD["suplex"],      6, 9, 26, 1, 0, 0, "VERTICAL SUPLEX"),
        M("spinebuster", "fL",         KD["spinebuster"], 6, 9, 24, 1, 0, 0, "SPINEBUSTER"),
        M("bearhug",     "dL",         KD["bearhug"],     6, 9, 24, 1, 0, 0, "BEAR HUG"),
        F.AD("Y", KD["jab"],      9, 0, 6, "DOUBLE JAB"),
        F.AD("X", KD["haymaker"], 6, 0, 8, "ONE-TWO HAYMAKER"),
        F.AD("B", KD["kneelift"], 11, 1, 6, "DOUBLE KNEE"),
        F.AD("A", KD["stomp"],    15, 2, 5, "DOUBLE STOMP"),
        M("chops",       "fY",         KD["chops"],       9, 1, 6, 0, -2, 2, "CHOP FLURRY", kind=F.KIND_LINK, hits=[1, 3, 5]),
        M("headbutts",   "bY",         KD["headbutts"],   3, 0, 6, 0, -2, 1, "HEADBUTTS", kind=F.KIND_LINK, hits=[2, 4, 6]),
        M("jelbow",      "jY jX",      KD["jelbow"],      5, 1, 15, 0, 0, 0, "FLYING ELBOW"),
        M("jsplash",     "jB jA",      KD["jsplash"],     1, 1, 16, 0, 0, 0, "BIG SPLASH"),
        M("fat_grab",    "", KD["fat_grab"],   9, 9, 0, 0, 0, 0, "-"),
        M("fat_butt",    "", KD["fat_butt"],   3, 0, 0, 0, 0, 0, "-"),
        M("fat_summon",  "", KD["fat_summon"], 6, 0, 0, 0, 0, 0, "-"),
        M("fat_raise",   "", KD["fat_raise"],  6, 0, 0, 0, 0, 0, "-"),
        M("fat_swing",   "", KD["fat_swing"],  19, 0, 0, 0, 0, 0, "-"),
        M("fat_win",     "", KD["fat_win"],    6, 9, 0, 0, 0, 0, "-"),
    ]
    by = {m["name"]: m for m in moves}
    by["chairshot"]["steel"] = True
    # the grapples: victim keys follow his keys one for one after the grab (key 0)
    by["bodyslam"]["grab"] = dict(vkeys=v_bs, impacts=[4])
    by["suplex"]["grab"] = dict(vkeys=v_su, impacts=[5])
    by["spinebuster"]["grab"] = dict(vkeys=v_sp, impacts=[2])
    by["bearhug"]["grab"] = dict(vkeys=v_bh, impacts=[1, 3, 5, 7])
    for m in moves:
        if "grab" in m: assert len(m["grab"]["vkeys"]) == len(m["keys"]) - 1, m["name"]
    return A, moves, KD

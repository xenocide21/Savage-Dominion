#!/usr/bin/env python3
"""MALACHI's animation set: The Hollow, an ancient undead executioner (sculpt.py standard).

Written like anim_aegis.py: poses are changes from his stance; strikes place a fist, the
flail's head or a foot by target, x forward from the pelvis and y up from the floor.
Stance (hunched, heavy): pelvis (0, 48), chest (7, 76), head (8, 88); the rear (near) fist
low at the body (14, 59), the lead (far) fist out front holding the flail (36, 65), its
head hanging below it to (38, 32).  An opponent at exchange distance stands ~40 in front:
chin near (46, 74), ribs near (44, 56), thigh near (42, 28), a fallen body along the floor
from x 30 to 75 at y 0..12.

His legs: the FAR leg is the front one, the NEAR leg the rear one; the far arm leads and
holds the flail; the near (rear) fist is free for punches and grabs.

THE EXECUTIONER'S FLAIL  (fighters.gun_joints "flail") in the lead fist: the haft and chain
    run to joint 18, the iron head on 18 -> 19.  "gunrot" is a WORLD angle in the side view
    (0 hanging straight down, 90 straight out in front, 180 overhead, -90 straight back);
    "chain" lengthens (+) or shortens (-) the chain.  fighters.bake runs the head on a spring,
    so it trails the arm, carries through and settles: keys say where the swing is going,
    the chain gets there a little late (hold a strike key 2+ frames so it arrives).
WEIGHT  Everything is slow to start and slow to stop: a visible gather before each blow, the
    whole body thrown behind it, a heavy recovery.  The heavy blows carry armor (they walk
    through two hits) and his dead hide takes less damage (defTab).
UNDEAD  Unnatural joint movement: the head snaps to odd angles between holds (a neck that
    no longer works right), the shoulders roll out of step, and he rises from the floor
    rigid, pivoting up on his heels like a corpse lifted by the chest.
GROUNDED FOLLOW-UPS  Moves marked otg also hit an opponent lying on the floor (once per
    knockdown: inter.s otg*): the Grave Stomp, the Low Hammer, the Low Chain Sweep and Grave
    Judgement.  GRAVE JUDGEMENT (bY) also shakes the floor where it lands (quakeTab).
"""
import math

def build(F):
    ch = [c for c in F.ROSTER if c["name"] == "MALACHI"][0]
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

    def fl(q, rot, chain=None):
        """the flail: its head's world angle (0 down, 90 forward, 180 up, -90 back) and chain"""
        q = dict(q); q["gunrot"] = float(rot)
        if chain is not None: q["chain"] = float(chain)
        return q

    def gd(q, wx=0.0, wy=0.0, rot=None):
        """his guard wherever the body is: the flail out in the lead fist, the rear fist low"""
        dx = q["px"] - S["px"] + wx; dy = q["py"] - S["py"] + wy
        q = arm(q, "f", 36 + dx, 65 + dy, bend=30)
        q = arm(q, "n", 14 + dx, 59 + dy, bend=64)
        return fl(q, S["gunrot"] if rot is None else rot, S["chain"])

    def plant(q):
        """lift / lower the pose so the lower foot stands on the floor"""
        Jq = F.fk(ch, q)
        q = dict(q); q["py"] -= min(Jq[12][1], Jq[15][1], Jq[20][1], Jq[21][1]) - FLOOR
        return q

    D = lambda q: F.delta(ch, q)
    keys = lambda *ks: [(d, D(q)) for d, q in ks]
    ST = gd(at())

    # ------------------------------------------------------------ stance, movement, reactions
    A = {}
    # heavy, slow breath; between holds the head snaps to an odd angle and back (the neck
    # cracks), a shoulder rolls out of step; the flail sways and settles
    b0 = gd(at(py=-1.0, lean=1), rot=0)
    b1 = gd(at(py=0.4, lean=-1, head=2), rot=8)
    ck = gd(at(py=-0.6, head=16, twist=-4), rot=4)               # the neck cracks over ...
    ck2 = gd(at(py=-0.6, head=-10, twist=3), rot=2)              # ... and back, too far
    sh = gd(at(py=-1.0, lean=2, twist=6), wy=2, rot=-4)          # a shoulder rolls out of step
    A["idle"] = keys((14, b0), (14, b1), (12, b0), (1, ck), (8, ck), (1, ck2), (5, ck2), (10, b1),
                     (8, sh), (10, b0))
    # walk: a slow, lurching march - the whole weight thrown onto each step, the head
    # nodding a beat late, the flail swinging with it
    w0 = gd(at(px=1.2, py=-2.0, lean=4, head=4, twist=4, nhp=-24, nkn=22, fhp=36, fkn=30), rot=-10)
    w1 = gd(at(px=2.4, py=-0.6, lean=0, head=-2, twist=-4, nhp=-4, nkn=30, fhp=16, fkn=36), rot=12)
    A["walkf"] = keys((8, w0), (8, w1))
    A["walkb"] = keys((8, gd(at(px=-1.2, py=-1.4, lean=2, twist=-3, nhp=-8, nkn=28, fhp=30, fkn=22), rot=10)),
                      (8, gd(at(px=-2.4, py=-0.4, lean=6, twist=3, nhp=-20, nkn=16, fhp=22, fkn=32), rot=-6)))
    A["sidestep"] = keys((4, gd(at(py=-3, pz=6), rot=6)), (4, gd(at(py=-1), rot=-4)))
    cr = gd(at(py=-14, lean=16, nhp=34, nkn=64, fhp=56, fkn=74), wy=-10, rot=10)
    A["crouch"] = keys((1, cr))
    # guard: the vambraces crossed up in front of the hood, the flail's chain hanging off them
    g = at(lean=4, head=-10, twist=4)
    g = arm(arm(g, "f", 28, 84, bend=120, elbow=(30, 64)), "n", 24, 76, z=16, bend=120, elbow=(20, 58))
    A["guard"] = keys((1, fl(g, 10, 0)))
    cg = arm(arm(cr, "f", 26, 64, bend=120, elbow=(28, 46)), "n", 22, 58, z=16, bend=120, elbow=(18, 42))
    A["cguard"] = keys((1, fl(cg, 14, 0)))
    # hit: he barely gives - the head jerks round at a wrong angle and comes back
    hj = at(lean=-8, head=-20, twist=-10, px=-2, fsh=-14, nsh=-10)
    A["hit"] = keys((2, fl(hj, -20)), (2, fl(ab(hj, head=S["head"] + 6), -14)), (7, gd(at(lean=-2, head=-6, px=-1))))
    hl = at(py=-4, lean=12, head=10, px=-2, fsh=-12, nsh=-12, fhp=-8, fkn=14)
    A["hitlow"] = keys((2, fl(hl, 20)), (2, fl(hl, 14)), (7, gd(at(py=-2, lean=4))))
    # falls like a felled tree, straight over backwards
    A["fall"] = keys((6, fl(at(py=-6, lean=-46, spin=10, head=-10, px=-6, nsh=60, nel=-30, fsh=50, fel=-20, nhp=40, fhp=30), -60)),
                     (8, fl(at(py=-30, lean=-94, spin=20, head=-4, px=-14, nsh=100, nel=-40, fsh=90, fel=-30, nhp=80, nkn=10, fhp=86, fkn=6), -80)))
    down = at(py=-34, lean=-96, spin=20, head=10, px=-14, nsh=110, nel=-50, fsh=100, fel=-50, nhp=88, nkn=8, fhp=92, fkn=4, nan=-10, fan=-30)
    A["down"] = keys((1, fl(down, -80, 6)))
    A["ko"] = keys((1, fl(dict(down, head=S["head"] + 30, nsh=S["nsh"] + 150, fsh=S["fsh"] + 100, nel=S["nel"] - 10), -90, 8)))
    # up like a corpse: rigid, legs straight, pivoting up on his heels as if lifted by the chest
    r1 = plant(at(lean=-70, head=0, spin=10, px=-10, nhp=70, nkn=0, fhp=74, fkn=0, nsh=80, nel=-30, fsh=70, fel=-20))
    r2 = plant(at(lean=-34, head=-14, spin=4, px=-6, nhp=34, nkn=0, fhp=38, fkn=0, nsh=30, nel=-20, fsh=20, fel=-10))
    A["getup"] = keys((0, fl(down, -80, 6)), (6, fl(r1, -60)), (8, fl(r2, -20)), (6, ST))
    A["launched"] = keys((6, fl(at(lean=-40, head=-22, spin=10, nsh=60, nel=-20, fsh=40, fel=-30, nhp=30, nkn=30, fhp=40, fkn=40), -40)),
                         (10, fl(at(lean=-80, head=-10, spin=24, nsh=90, nel=-30, fsh=70, fel=-30, nhp=50, nkn=20, fhp=60, fkn=30), -70)))
    A["thrown"] = keys((8, fl(at(py=10, lean=-60, spin=20, nsh=100, fsh=80, nhp=40, fhp=20, nkn=30, fkn=30), 60)),
                       (8, fl(at(py=0, lean=-96, spin=30, nsh=120, fsh=100, nhp=80, fhp=80, nkn=10, fkn=10), -60)))
    # win: the flail swung up and round overhead, then let fall so its head hits the floor at
    # his side; he stands over it, head cocked at a broken angle
    wv0 = fl(arm(at(lean=-6, head=-14), "f", 30, 116, bend=20), 160, 2)
    wv1 = fl(arm(at(lean=-6, head=-16), "f", 28, 118, bend=20), 220, 2)
    wv2 = fl(arm(at(lean=10, head=12, twist=8), "f", 36, 50, bend=10), 20, 14)
    wv3 = ab(wv2, head=S["head"] + 28, twist=S["twist"] - 4)
    A["win"] = keys((0, ST), (8, wv0), (6, wv1), (6, wv0), (6, wv1), (5, wv2), (16, wv2), (1, wv3), (90, wv3))
    A["jump"] = keys((2, gd(at(py=-10, lean=12, nhp=30, nkn=50, fhp=50, fkn=60), rot=-20)),
                     (5, gd(at(py=4, lean=10, nhp=50, nkn=90, fhp=60, fkn=100, nan=20, fan=20), wy=-4, rot=-30)))
    # dashes: a heavy lurch forward with the shoulder, a dragging step back
    A["dashf"] = keys((3, gd(at(py=-6, lean=24, px=6, fhp=34, fkn=30, nhp=-30, nkn=36), rot=-40)), (5, ST))
    A["dashb"] = keys((3, gd(at(py=-2, lean=-8, px=-8, nhp=-24, nkn=10, fhp=20, fkn=26), rot=30)),
                      (5, gd(at(py=-4, lean=6, nkn=30, fkn=40), rot=-10)))
    # dizzy: the dead weight sways; the head lolls over and snaps back, an arm hangs
    A["dizzy"] = keys((6, fl(at(py=-4, lean=-4, head=30, twist=14, fsh=-40, fel=-20, nsh=-12, nel=-40, nkn=16, fkn=14, px=-2), 0, 8)),
                      (1, fl(at(py=-4, lean=-4, head=-14, twist=14, fsh=-40, fel=-20, nsh=-12, nel=-40, nkn=16, fkn=14, px=-2), 0, 8)),
                      (10, fl(at(py=-3, lean=6, head=-8, twist=-10, fsh=-50, fel=-10, nsh=-20, nel=-30, nkn=12, fkn=22, px=1), 10, 8)),
                      (1, fl(at(py=-3, lean=6, head=24, twist=-10, fsh=-50, fel=-10, nsh=-20, nel=-30, nkn=12, fkn=22, px=1), 10, 8)),
                      (10, fl(at(py=-2, fsh=-30, nsh=-10), 0, 6)))

    KV = {}
    # ------------------------------------------------------------ the flail
    # SHORT CHAIN STRIKE: the chain taken up short, a fast flick of the head into the face
    cs0 = fl(arm(at(twist=8, lean=0, py=-3), "f", 30, 78, bend=70), 140, -10)
    cs1 = fl(arm(at(twist=-10, lean=8, px=3), "f", 46, 72, bend=8), 90, -8)
    KV["chain"] = keys((2, cs0), (2, cs1), (2, cs1), (7, gd(at(), rot=40)))
    # SWEEPING FLAIL: wound right back, the whole body turns behind a wide flat swing at
    # chest height on the full chain - knocks them across the arena
    sw0 = fl(arm(at(py=-8, lean=4, twist=30, spin=16), "f", 4, 70, bend=40), -100, 0)
    sw1 = fl(arm(at(py=-12, lean=18, twist=-26, spin=-16, px=4), "f", 44, 64, bend=4), -264, 0)   # (over the top: -100 back through overhead to 96 in front)
    sw2 = fl(arm(at(py=-10, lean=18, twist=-40, spin=-30, px=4), "f", 30, 60, bend=20), -330, 0)
    KV["sweepflail"] = keys((7, sw0), (2, sw1), (3, sw1), (5, sw2), (12, ab(ST, gunrot=S["gunrot"] - 360.0)))
    # LOW CHAIN SWEEP: down on one knee, the head skims the floor through the ankles
    ls0 = fl(arm(at(py=-18, lean=26, twist=24, nhp=40, nkn=80, fhp=60, fkn=84), "f", 14, 30, bend=40), -70, 8)
    ls1 = fl(arm(at(py=-20, lean=30, twist=-24, px=3, nhp=44, nkn=86, fhp=62, fkn=90), "f", 44, 26, bend=6), 76, 8)
    KV["lowsweep"] = keys((5, ls0), (2, ls1), (3, ls1), (12, cr))
    # GRAVE JUDGEMENT: both hands on the haft, the flail raised high overhead, the chain hanging
    # back behind him - a held gather, a shudder of grave-light - then the whole dead weight
    # brought straight down in front: the head buries itself in the floor (the floor shakes)
    gj0 = fl(arm(arm(at(py=-2, lean=-14, head=-12, twist=-6), "f", 16, 114, bend=30), "n", 14, 112, z=10, bend=40), -174, -10)
    gj1 = fl(arm(arm(at(py=-1, lean=-16, head=-14, twist=-6), "f", 14, 116, bend=30), "n", 12, 114, z=10, bend=40), -168, 2)
    gj2 = fl(arm(arm(at(py=-14, lean=34, head=6, px=6, nhp=-24, nkn=20, fhp=56, fkn=60), "f", 48, 40, bend=6), "n", 42, 38, z=10, bend=8), -320, 2)
    gj3 = ab(gj2, gunrot=-300.0)
    KV["judgement"] = keys((8, gj0), (6, gj1), (2, gj0), (2, gj1), (3, gj2), (4, gj3), (8, gj3), (12, ab(ST, gunrot=S["gunrot"] - 360.0)))
    # CHAIN LASH (linker): a figure-eight - down across the ribs, back up and over into the head,
    # down across the ribs again
    cl0 = fl(arm(at(twist=10, py=-4), "f", 32, 76, bend=50), 160, -6)
    cl1 = fl(arm(at(twist=-12, lean=8, px=2), "f", 46, 60, bend=8), 70, 0)
    cl2 = fl(arm(at(twist=4, lean=-2, py=-4), "f", 32, 76, bend=40), 196, -6)
    cl3 = fl(arm(at(twist=-14, lean=12, px=4), "f", 48, 62, bend=8), 88, -2)
    KV["lash"] = keys((3, cl0), (2, cl1), (3, cl2), (2, cl3), (3, cl0), (2, cl1), (10, ST))

    # ------------------------------------------------------------ the fists: pankration
    # HOLLOW BACKHAND: the rear arm swung round across the face
    bh0 = fl(arm(at(twist=-24, lean=-4), "n", -2, 70, z=14, bend=110), 0)
    bh1 = fl(arm(at(twist=30, lean=8, px=3, spin=8), "n", 48, 76, z=8, bend=10), -20)
    KV["backhand"] = keys((3, bh0), (2, bh1), (2, bh1), (8, ST))
    # HAMMER FIST: the rear fist raised high and dropped onto the collarbone
    hm0 = fl(arm(at(lean=-6, head=-6, py=-2), "n", 8, 104, z=12, bend=40), -10)
    hm1 = fl(arm(at(lean=16, py=-4, px=3), "n", 46, 70, z=8, bend=10), 20)
    KV["hammer"] = keys((4, hm0), (2, hm1), (2, hm1), (8, ST))
    # GRAVE KICK: a pankration push kick, the lead heel driven into the belly
    gk0 = gd(ab(at(lean=-6), fhp=80, fkn=110), rot=-20)
    gk1 = gd(leg(at(lean=-14, px=3), "f", 48, 40, bend=0), rot=-30)
    KV["kick"] = keys((4, gk0), (2, gk1), (2, gk1), (8, ST))
    # GRAVE FISTS (linker): rear backhand, the lead fist's haft butt into the jaw, rear hammer
    gp1 = fl(arm(at(twist=-14, lean=10, px=3), "f", 48, 72, bend=8), 70, -4)
    gp0 = fl(arm(at(twist=10), "f", 26, 66, bend=100), 20, -4)
    KV["pound"] = keys((3, bh0), (2, bh1), (2, gp0), (2, gp1), (3, hm0), (2, hm1), (10, ST))
    # SHOULDER CHARGE: head down, he drives in behind the lead shoulder
    sc0 = gd(at(py=-8, lean=26, twist=-26, px=-2, nkn=30, fkn=40), rot=-30)
    sc1 = fl(arm(at(py=-6, lean=32, twist=-40, px=16, fhp=30, fkn=26, nhp=-36, nkn=10), "f", 30, 60, bend=110), -50)
    KV["charge"] = keys((6, sc0), (3, sc1), (4, sc1), (12, ST))
    # GRAVE UPPERCUT: sinks, then the rear fist comes up through the jaw (launches)
    gu0 = fl(arm(at(py=-14, lean=18, twist=-12, nkn=46, fkn=56), "n", 16, 40, z=12, bend=110), 10)
    gu1 = fl(arm(at(py=4, lean=-8, twist=26, px=4, nkn=-6, fkn=0), "n", 40, 106, z=8, bend=20), -20)
    KV["upper"] = keys((4, gu0), (2, gu1), (4, gu1), (12, ST))
    # EXECUTIONER'S KNEE: the rear knee driven up into the body
    kn0 = gd(ab(at(lean=-4), nhp=60, nkn=100), rot=-10)
    kn1 = gd(ab(at(lean=-12, px=4), nhp=104, nkn=120), rot=-20)
    KV["knee"] = keys((3, kn0), (2, kn1), (3, kn1), (8, ST))
    # GRAVE HEADBUTT: the hooded skull driven forward into the face
    hb0 = gd(at(lean=-14, head=-20, py=1), rot=-10)
    hb1 = gd(at(lean=26, head=16, px=6, py=-4), rot=20)
    KV["headbutt"] = keys((4, hb0), (2, hb1), (2, hb1), (10, ST))
    # LOW HAMMER: crouched, the rear fist hammered down at knee height - onto a fallen body too
    lh0 = fl(arm(cr, "n", 6, 80, z=12, bend=40), 10)
    lh1 = fl(arm(at(py=-26, lean=52, px=6, nhp=50, nkn=96, fhp=70, fkn=100), "n", 46, 4, z=8, bend=10), 20)
    KV["lowhammer"] = keys((4, lh0), (2, lh1), (3, lh1), (9, cr))
    # SHIN STOMP: the lead foot stamped down the shin
    ss0 = gd(ab(at(lean=-4), fhp=70, fkn=90), rot=-10)
    ss1 = gd(leg(at(lean=6, px=2), "f", 46, 10, bend=10), rot=-20)
    KV["shin"] = keys((3, ss0), (2, ss1), (2, ss1), (8, ST))
    # GRAVE STOMP: the lead knee hauled up high, the iron boot driven down through the floor
    gs0 = gd(ab(at(lean=-10, py=2), fhp=110, fkn=120), rot=-20)
    gs1 = gd(leg(at(lean=10, py=-4, px=6), "f", 44, 2, bend=4), rot=10)
    KV["stomp"] = keys((5, gs0), (2, gs1), (3, gs1), (10, ST))

    # ------------------------------------------------------------ air
    AIR = dict(nhp=50, nkn=90, fhp=60, fkn=100, nan=20, fan=20, lean=10)
    # AERIAL FLAIL: the flail brought over and down as he drops
    af0 = fl(arm(at(**AIR), "f", 28, 104, bend=40), 190, 0)
    af1 = fl(arm(at(**dict(AIR, lean=28)), "f", 44, 50, bend=8), 70, 0)
    KV["jflail"] = keys((3, gd(at(**AIR), rot=-20)), (2, af0), (2, af1), (3, af1), (8, gd(at(**AIR), rot=40)))
    # GRAVE DROP: both iron boots driven down under him
    gdp = gd(at(**dict(AIR, nhp=40, nkn=10, fhp=60, fkn=10, lean=16)), rot=-30)
    KV["jkick"] = keys((3, gd(at(**AIR), rot=-20)), (2, gdp), (4, gdp), (8, gd(at(**AIR), rot=-20)))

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
    # GRAVE LIFT: the dead hand closes on the throat, hauls them up off the floor at arm's
    # length - and drives them down onto their back
    gl0 = fl(arm(at(lean=6, px=4), "n", 42, 74, z=8, bend=20), 0)
    gl1 = fl(arm(at(lean=-8, py=2), "n", 36, 104, z=8, bend=20), -10)
    gl2 = fl(arm(at(lean=-8, py=2, head=12), "n", 36, 106, z=8, bend=20), -10)
    gl3 = fl(arm(at(lean=36, py=-16, nkn=50, fkn=60), "n", 42, 18, z=8, bend=20), 30)
    KV["lift"] = keys((4, gl0), (8, gl1), (8, gl2), (2, gl3), (6, gl3), (12, ST))
    VT = dict(nsh=56, nel=120, fsh=50, fel=128)
    v_gl = [
        (V(lean=-6, head=-20, **VT), ("j", 1, HAND, 4, -4)),
        (V(lean=-8, head=-26, nkn=6, fkn=10, nan=-30, fan=-30, **VT), ("j", 1, HAND, 4, -6)),
        (V(lean=-8, head=-30, nkn=12, fkn=18, nan=-36, fan=-36, **VT), ("j", 1, HAND, 4, -6)),
        (rot(V(head=-10, nsh=150, nel=30, fsh=160, fel=30, nkn=20, fkn=30), -94), ("floor", 36)),
        ("down", ("floor", 36)),
    ]
    # PANKRATION HIP THROW: both hands on them, turns in and heaves them over his hip to land
    # behind him - they end up on the other side
    ht0 = fl(arm(arm(at(lean=8, px=4), "f", 44, 76, bend=30), "n", 40, 72, z=10, bend=30), 20)
    ht1 = fl(arm(arm(at(lean=20, twist=-40, spin=-60, py=-8, px=2, nkn=30, fkn=30), "f", 30, 90, bend=40), "n", 24, 88, z=10, bend=40), 60)
    ht2 = fl(arm(arm(at(lean=30, twist=-40, spin=-150, py=-10, px=0, nkn=30, fkn=30), "f", 20, 40, bend=40), "n", 16, 40, z=10, bend=40), 120)
    KV["hipthrow"] = keys((4, ht0), (6, ht1), (6, ht2), (4, ht2), (14, ST))
    VB2 = dict(nsh=30, nel=60, fsh=30, fel=60, nkn=20, fkn=24)
    v_ht = [
        (V(lean=-8, head=-14, **VB2), ("j", 1, (6, 9), 6, -4)),
        (rot(V(head=-10, nsh=120, nel=20, fsh=120, fel=20, nkn=20, fkn=30), -120), ("j", 0, (6, 9), 0, 6)),
        (rot(V(head=-10, nsh=150, nel=30, fsh=160, fel=30, nkn=20, fkn=30), -200), ("floor", -40)),
        ("down", ("floor", -40)),
    ]

    # ------------------------------------------------------------ Fatality: THE EXECUTION
    # He drags himself up to the beaten fighter and takes the chain up short; drives the flail's
    # head straight through the chest and holds it there; wrenches it back out - they pitch
    # forward onto their face; raises it high overhead with both hands and brings it down on
    # the skull; and stands over them while the chain settles on the floor.
    fd0 = fl(arm(arm(at(lean=4, head=10), "f", 34, 70, bend=60), "n", 22, 66, z=12, bend=60), 60, -10)
    fd1 = fl(arm(arm(at(lean=-6, twist=20, px=-2, head=-4), "f", 12, 76, bend=90), "n", 6, 72, z=12, bend=90), 90, -10)
    KV["fat_draw"] = keys((0, ST), (10, fd0), (8, fd1), (12, fd1))
    fi0 = fl(arm(arm(at(lean=22, twist=-24, px=10, fhp=36, fkn=30, nhp=-30, nkn=12), "f", 50, 66, bend=6), "n", 40, 64, z=12, bend=20), 90, -6)
    fi1 = ab(fi0, head=S["head"] + 10)
    KV["fat_impale"] = keys((0, fd1), (3, fi0), (2, fi0), (20, fi1))
    fr0 = fl(arm(arm(at(lean=-14, twist=20, px=-4, head=-6, nkn=24, fkn=30), "f", 8, 74, bend=90), "n", 2, 70, z=12, bend=90), 120, 0)
    fr1 = fl(arm(at(lean=-4, head=8), "f", 22, 58, bend=40), 30, 8)
    KV["fat_rip"] = keys((0, fi1), (2, fr0), (4, fr0), (10, fr1), (14, fr1))
    fh0 = fl(arm(arm(at(py=-2, lean=-14, head=-14, twist=-6), "f", 16, 114, bend=30), "n", 14, 110, z=10, bend=40), -164, -8)
    fh1 = fl(arm(arm(at(py=-1, lean=-16, head=-18, twist=-6), "f", 14, 116, bend=30), "n", 12, 112, z=10, bend=40), -160, 6)
    KV["fat_raise"] = keys((0, fr1), (10, fh0), (8, fh1), (12, fh1))
    fc0 = fl(arm(arm(at(py=-14, lean=36, head=8, px=6, nhp=-24, nkn=20, fhp=56, fkn=60), "f", 46, 30, bend=6), "n", 40, 28, z=10, bend=8), -330, 10)
    KV["fat_crush"] = keys((0, fh1), (3, fc0), (4, ab(fc0, gunrot=-315.0)), (14, ab(fc0, gunrot=-315.0)), (12, ab(fc0, py=fc0["py"] + 2, gunrot=-320.0)))
    fs0 = fl(arm(arm(at(lean=12, head=18, py=-2), "f", 36, 44, bend=10), "n", 16, 54, z=12, bend=60), -340, 14)
    fs1 = ab(fs0, head=S["head"] + 30, twist=S["twist"] - 6)
    KV["fat_stand"] = keys((0, fc0), (12, fs0), (10, fs0), (1, fs1), (60, fs1))

    M = F.M
    FLAIL = (12, 10, 10, 10)       # around the flail's head
    FIST = (9, 9, 9, 9)
    FOOT = (9, 9, 9, 9)
    moves = [
        M("chain",      "Y",          KV["chain"],      19, 0,  7, 0,  2, 3, "SHORT CHAIN STRIKE", box=FLAIL),
        M("backhand",   "X",          KV["backhand"],    6, 0,  8, 0,  1, 3, "HOLLOW BACKHAND", box=FIST),
        M("kick",       "B",          KV["kick"],       15, 1,  9, 0, -1, 3, "GRAVE KICK", box=FOOT),
        M("hammer",     "A",          KV["hammer"],      6, 0, 10, 0, -2, 3, "HAMMER FIST", box=FIST),
        M("sweepflail", "fY",         KV["sweepflail"], 19, 1, 22, 1, -14, 6, "SWEEPING FLAIL", box=(16, 14, 12, 12)),
        M("lowsweep",   "dY",         KV["lowsweep"],   19, 2, 12, 3, -12, 3, "LOW CHAIN SWEEP", box=(16, 12, 8, 8)),
        M("judgement",  "bY",         KV["judgement"],  19, 1, 30, 1, -20, 4, "GRAVE JUDGEMENT", box=(10, 34, 10, 16)),
        M("pound",      "fX",         KV["pound"],       6, 1,  6, 0, -2, 3, "GRAVE FISTS", box=FIST, kind=F.KIND_LINK,
          hits=[1, 3, 5], joints=[6, 9, 6]),
        M("lash",       "fB",         KV["lash"],       19, 1,  6, 0, -2, 3, "CHAIN LASH", box=FLAIL, kind=F.KIND_LINK,
          hits=[1, 3, 5], joints=[19, 19, 19]),
        M("charge",     "fA",         KV["charge"],      7, 1, 16, 1, -8, 12, "SHOULDER CHARGE", box=(12, 12, 14, 14)),
        M("upper",      "bX",         KV["upper"],       6, 0, 14, 2, -12, 2, "GRAVE UPPERCUT", box=(9, 9, 9, 16)),
        M("knee",       "bB",         KV["knee"],       11, 1, 10, 0, -2, 3, "EXECUTIONER'S KNEE", box=FOOT),
        M("headbutt",   "bA",         KV["headbutt"],    3, 0, 13, 0, -4, 4, "GRAVE HEADBUTT", box=(10, 10, 10, 10)),
        M("lowhammer",  "dX",         KV["lowhammer"],   6, 2,  9, 0, -3, 2, "LOW HAMMER", box=(10, 12, 20, 8)),
        M("shin",       "dB",         KV["shin"],       15, 2,  8, 0, -2, 2, "SHIN STOMP", box=FOOT),
        M("stomp",      "dA",         KV["stomp"],      15, 2, 14, 0, -6, 4, "GRAVE STOMP", box=(10, 12, 8, 10)),
        M("lift",       "L",          KV["lift"],        6, 9, 22, 1, 0, 0, "GRAVE LIFT"),
        M("hipthrow",   "fL",         KV["hipthrow"],    6, 9, 20, 1, 0, 4, "PANKRATION HIP THROW"),
        # the combo grammar: auto-doubles
        F.AD("Y", KV["chain"],    19, 0, 5, "DOUBLE CHAIN", box=FLAIL),
        F.AD("X", KV["backhand"],  6, 0, 5, "DOUBLE BACKHAND", box=FIST),
        F.AD("B", KV["kick"],     15, 1, 6, "DOUBLE KICK", box=FOOT),
        F.AD("A", KV["hammer"],    6, 0, 7, "DOUBLE HAMMER", box=FIST),
        # air
        M("jflail",     "jY jX",      KV["jflail"],     19, 1, 13, 0, 0, 0, "AERIAL FLAIL", box=FLAIL),
        M("jkick",      "jB jA",      KV["jkick"],      15, 1, 12, 0, 0, 0, "GRAVE DROP", box=FOOT),
        # the Fatality's pieces
        M("fat_draw",   "", KV["fat_draw"],   9, 9, 0, 0, 0, 0, "-"),
        M("fat_impale", "", KV["fat_impale"], 19, 1, 0, 0, 0, 0, "-"),
        M("fat_rip",    "", KV["fat_rip"],   19, 1, 0, 0, 0, 0, "-"),
        M("fat_raise",  "", KV["fat_raise"],  9, 9, 0, 0, 0, 0, "-"),
        M("fat_crush",  "", KV["fat_crush"], 19, 1, 0, 0, 0, 0, "-"),
        M("fat_stand",  "", KV["fat_stand"],  9, 9, 0, 0, 0, 0, "-"),
    ]
    by = {m["name"]: m for m in moves}
    by["lift"]["grab"] = dict(vkeys=v_gl, impacts=[3])
    by["hipthrow"]["grab"] = dict(vkeys=v_ht, impacts=[2])
    for nm in ("chain", "sweepflail", "lowsweep", "judgement", "lash", "jflail", "ad_y"): by[nm]["steel"] = True
    for nm in ("sweepflail", "judgement", "charge", "headbutt"): by[nm]["armor"] = True
    for nm in ("stomp", "lowhammer", "lowsweep", "judgement"): by[nm]["otg"] = True
    by["judgement"]["quake"] = True
    for m in moves:
        if "grab" in m: assert len(m["grab"]["vkeys"]) == len(m["keys"]) - 1, m["name"]
    return A, moves, KV

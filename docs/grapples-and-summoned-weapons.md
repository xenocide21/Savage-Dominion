# Grapples and summoned weapons

Diego Santos brought two new mechanisms into the engine.  Both are general: any fighter
can use them.

## Held grapples

An ordinary throw (lvl 9) knocks the opponent down with the generic `thrown` reaction.  A
**grapple** holds them for the whole move instead: they are lifted, turned over, carried
and slammed with the thrower, and land where the move puts them.

### Authoring (Python)

A grapple is a normal move with `lvl = 9` and a `grab` entry (see `tools/anim_diego.py`):

```python
by["suplex"]["grab"] = dict(vkeys=v_su, impacts=[5])
```

- `vkeys` follows the thrower's keyframes one for one **after the grab** (his key 0 is the
  reach).  Each entry is `(pose, anchor)`:
  - `pose`: the opponent's whole body, as absolute angles in **their own** frame (forward =
    toward the thrower), like the Fatality victims in `fighters.VICTIM`; or `"down"` for
    lying as that fighter lies when knocked down.  `rot(q, deg)` in `anim_diego.py` turns a
    pose rigidly about the pelvis (+ pitches it face down, - face up), which is how bodies
    are turned upside down and laid flat.
  - `anchor`: where they are.  `("j", their_joint, his_joints, dx, dy)` puts that joint of
    theirs on the mean of those joints of his (+ dx forward, dy up), so the hands stay on
    the body; `("floor", x)` lays them on the floor with their root x in front of him
    (negative: behind him).
- `impacts`: victim key indices whose last frame lands (thud, hit stop, floor shake, spark).

`fighters.grab_victim(ch, "g_<move>")` fits a grapple to each fighter: the opponent's
poses become a base anim `g_<move>` in **every** fighter's frame file (so the grapple works
on whoever it catches), and a per-frame table of where their root is relative to the
thrower: how far forward along his facing and how high off the floor (in half-texels).
Key poses whose anchor would sink the body below the floor are shifted down and the
table keeps the root at floor level or above.  The anchors are blended between keys with
the same easing as the poses.

`tools/fighters.py` writes `grapPtr` (one long pointer per grapple × fighter) and each
table: victim anim, frame count, up to 4 impact frames, then (forward, up) per frame.
The move record's byte 30 (`MR_GRAB`) is the grapple's id + 1.

### Engine (`src/engine.s`)

- On a throw that connects, `resolveHit` checks `MR_GRAB` and calls `grabStart`: the
  victim enters `ST_THROWN` with `fGrab` set, faces the thrower, plays its `g_<move>` anim
  from frame 0, and the thrower's move is snapped to its grab frame so the two stay in step.
- Each tick `grabTick` puts the victim where the table says for its current frame
  (`grabPlace`: the thrower's position at the grab + forward along his facing, fY = up),
  plays any impact, and at the end lays them down (`toDown`, KO if the grapple emptied the
  bar).
- `collide` leaves both alone while either is held.
- A grapple that catches nothing ends at its active window: he stumbles out of it
  (`toLand`, 18 ticks) instead of playing the whole lift on thin air.
- The floor shake: `shakeT` ticks, `shakeV` is the BG1/BG2 v-scroll the NMI writes.

### Previewing

`/tmp`-style preview scripts used while authoring composite the thrower and the victim
with the engine's depth order; the essential call is
`F.grab_victim(victim, "g_<move>")` → (keys, [(forward, up)], impacts).

## Summoned weapons

`fighter(gun=dict(summon=True, grip, barrel))` puts the weapon on joints 18-19 like the
holstered sidearms, but there is no holster: while the pose key `gun` is 0 both joints
sit on the near hand and the weapon **is not drawn** (`render.s fighterParts` skips any
part on a zero-length bone; the preview renderer does the same).  With `gun` > 0 it is in
the near hand along the forearm, kept in the side view (never foreshortened), turned by
the pose key `gunrot` (degrees).  Its length is fixed (`barrel`), so the part is authored
on a nominal bone of that length (`sculpt.chair_part`).

`render.s weaponFlash` notices a weapon appearing or vanishing (joints 18-19 coming apart
or together) and gives it a flash at the hand and the DRAW whoosh (not on a round's first
frame).

A move flagged `steel` (MVF_STEEL) plays a CLANG when it lands.

## Decapitation

`VICTIM["v_decap"]` is the body (kneeling, it jolts, holds, sags back and goes over);
`fighters.decap_head` replaces the head's joints (2, 3 and anything hung on the head) with a
thrown, spinning, bouncing and rolling head in the baked frames.  The Fatality script's
`("spray", 2)` makes the kill's blood spray a fountain straight up (`sprayUpTab`, drawn in
a box raised to fit it) and `("vjoint", 2)` makes the neck bleed, so the splatter rides on
the severed head.

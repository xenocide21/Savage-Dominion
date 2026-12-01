# TODO / known issues

## Next

- The remaining eight fighters, each to the Jack / Vera standard: sculpted
  model, full move set, signature weapon in the chains, Fatality and victory pose.
- The Sovereign: larger than the 64×96 fighter box; needs a display experiment (a background-layer bitmap or a
  second box).
- Combat milestone: authored chain lists per fighter (cancels only into specials), one special meter (enhanced
  specials, combo breaker), aerial follow-ups, grapple chains, true counters, one distinct mechanic per fighter.
- Seven more arenas, each with its own animation and music.
- Modes: tournament ladder up to the boss with endings, 12-way select, full training options, damage stats.
- New menu screens beyond the title (victory, defeat, endings) and a fight HUD with the meter.
- Character select screen: arcade-style, large 3D previews, portrait grid, independent P1/P2 lock-in, then arena
  select. Tournament arenas random, final boss on the boss arena. See `docs/character-select.md`.
- Fighter voices and new music.

## Known issues

- **Frame rate:** about 18 fps in long fights on snes9x's cycle-accurate Super FX timing; the target is 20.
  Most Super FX time is per vertex. Measure with `FXDBG=<frame> test/snesrun.py ...` on the patched core
  (`test/snes9x_fxdbg.patch`).
- **Splash edge glitch (old):** after a Fatality and reset to the title, a sliver of a fighter could show at the
  screen edges. Not seen since the new title screen; recheck.
- Throw escapes; CPU dashing.
- Records persistence is untested on real hardware and other emulators (battery RAM header: RAM size $06,
  type $15).
- Nothing has run on a real console yet.
- `model.build`'s old limb and torso code can go now that all three fighters are sculpted (`tools/anatomy.py` stays: `sculpt.py` imports its profile helpers).

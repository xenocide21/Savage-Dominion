# TODO / known issues

## Next

Roadmap (in order; details in `docs/audio-and-presentation.md`):

1. Audio manager: game contexts -> tracks from data (fighter themes, arena themes, stingers), transitions,
   looping, priority, volume; SPC driver upgrade (more music voices, shared instrument bank, song upload per
   context, layer mute mask for dynamic music).
2. Original soundtrack (industrial / thrash / cinematic metal, replacing the Arena Fighter FX songs): menu,
   select, character themes, The Pit, boss; soundtrack spec first.
3. Diego Santos, with his theme and stingers. His chair appears from thin air (first summoned weapon; Vark
   and AEGIS-09 will use the same mechanism).
4. Endings (victory, defeat) and credits.
5. Match statistics recorded during the fight.
6. Tournament results screen (last fight's stats, next opponent's model, CONTINUE, progress).

- The remaining eight fighters, each to the Jack / Vera standard: sculpted
  model, full move set, signature weapon in the chains, Fatality and victory pose.
- The Sovereign: larger than the 64×96 fighter box; needs a display experiment (a background-layer bitmap or a
  second box).
- Combat milestone: authored chain lists per fighter (cancels only into specials), one special meter (enhanced
  specials, combo breaker), aerial follow-ups, grapple chains, true counters, one distinct mechanic per fighter.
- Seven more arenas, each with its own animation and music.
- Modes: tournament ladder up to the boss with endings, 12-way select, full training options, damage stats.
- New menu screens beyond the title (victory, defeat, endings) and a fight HUD with the meter.
- Character select: done (`docs/character-select.md`). Left: preview turntable, the boss arena for the
  tournament's last fight.
- Fighter voices.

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

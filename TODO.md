# TODO / known issues

## Next

Roadmap (in order; details in `docs/audio-and-presentation.md`):

1. ~~Audio manager~~ (done: `src/sound.s`, `tools/spc.py`, `tools/music.py`; placeholder tunes).
2. ~~Original soundtrack~~ (first pass: 15 tracks and 15 stingers, `tools/songs.py`; OPTIONS → SOUND TEST).
   Revise from listening notes; themes for the six fighters still to build come with them.
3. ~~Diego Santos~~ (done: heavyweight model, four held grapples, summoned chair, Steel Chair Decapitation;
   `docs/grapples-and-summoned-weapons.md`).  Left: listen-and-tune pass on his slams (a dedicated slam
   sound), the fountain is small at SNES scale, and his chair could get a second strike (a jab with the legs).
   Bjorn Halvorsen done too: model, axe from the belt in seven moves, four held grapples, armor and rage,
   Skull Splitter, theme and stingers.  Left: listen to his theme and the roar; tune armor (2 hits) and rage
   (+25% under 1/3 health) from play.
   Akari Kenji done: model with a sai in each fist (gun_joints "twin"), karate move set, Iron Lotus
   Counter (MVF_PARRY), punish bonus (punishTab), CPU tactics (aiTacTab), Final Judgment, theme and
   stingers.  Every fighter now has a synthesized voice (voiceTab, spc.VOICES).  Left: listen to the
   theme and the voices; tune the punish bonus (3/8) and the CPU's counter rates from play.
   Kato done: model with the kama in the fist and the chain to the weight (gun_joints "kusari", joints 18-19,
   pose key "chain"), 27 moves across the three ranges, Shadow Step (evadeTab: dashes slip attacks early,
   +25% speed, a flicker), fragile (fragTab 19/16), Chain Strangle, Phantom's Last Dance, voice, theme and
   stingers.  The intermission pole is a window of 8 on the ladder.  The move list squeezes its header and
   footers for long lists.  Left: listen to his theme and voice; tune the Shadow Step window (evade 5) and his
   fragility from play.  The chain keeps one fixed bow (no free swing); the kama keeps one grip.
   Bank 0 is nearly full again (about 600 bytes): each new fighter adds ~250 bytes of tables there (chN_inputs,
   chN_fin); move those to a bank (read long) before the next fighter or two.
4. Endings (victory, defeat) and credits.
5. Match statistics recorded during the fight: done (time, rounds, combos, best combo, damage both ways,
   perfect rounds; `statReset` / `statCombo` / `statRound`).
6. Tournament results screen: done (the intermission, `src/inter.s`: stats, both models, the ladder pole,
   countdown, CONTINUE / RETRY / FORFEIT).  Difficulty in OPTIONS: done (1-6 stars, `aiParam`).
   The ladder is every playable fighter (mirror match last).  Left: tune the star levels from play; show
   the difficulty on the records table; past 8 fighters (and with the boss) the pole needs a scrolling
   window (BG1 VOFS plus rewriting rows as it moves); add the boss as the last stage.

- Grapples for the other fighters on the held-grapple system (Vera's hip throw and ankle lock are the first
  candidates); Vark and AEGIS-09's blades use the summoned-weapon mechanism.
- The remaining four fighters, each to the Jack / Vera standard: sculpted
  model, full move set, signature weapon in the chains, Fatality and victory pose.
- The Sovereign: fighter boxes now go up to 64×160 (letterbox upload, `fxUpload`); a boss wider than 64 px
  standing needs a 3-wide tall box: 96×160 is 240 tiles, so his strip takes the effects' rows and the
  upload would need trimming (empty blocks skipped, or a deeper letterbox).
- Combat milestone: authored chain lists per fighter (cancels only into specials), one special meter (enhanced
  specials, combo breaker), aerial follow-ups, grapple chains, true counters, one distinct mechanic per fighter.
- Arenas: The Pit, The Caldera and The Cathedral done; four more (industrial facility, futuristic
  laboratory, ...) and the boss arena, each with its own animation and music (`tools/stage_*.py`, `STAGES`).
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

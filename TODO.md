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
   Vark done: model with a tail (joints 16-17, pose key "chain") and forearm bone blades (gun_joints "blades",
   "gun" 0..1 slides them out), 32 moves with claws, bites, tail and all-fours movement, Hunter's Ambush
   (MVF_AMBUSH; ambStart / ambTick / ambTurn / hitFace in src/inter.s: AMB_LEN 64 ticks, gone after 8, a growl
   22 ticks before the drop, AMB_COOL 420), rear hits x1.25 for everyone (REAR_MUL, rearHit), Savage Hurl,
   Predator's Feast, Predator's Dominion, growl voice (the ROAR sample at three pitches), theme and stingers.
   The fighters' input tables moved to BANK3 (findMove reads them through inP), freeing ~1.3 KB of bank 0.
   Left / limits: listen to his theme; tune the ambush timing and cooldown and the CPU's use of it from play
   (the CPU uses it as a counter, which it often loses to a fast jab while he crouches to spring); while he is
   gone the camera still frames the spot he left and the opponent's CPU doesn't know where he is; the opponent
   turns to face the Ambush Rake as its first blow lands (only that blow gets the rear bonus); no blade-retract
   animation of its own (the blades just scale in and out); he doesn't hold the severed head after the bite.
4. Endings (victory, defeat) and credits.
5. Match statistics recorded during the fight: done (time, rounds, combos, best combo, damage both ways,
   perfect rounds; `statReset` / `statCombo` / `statRound`).
6. Tournament results screen: done (the intermission, `src/inter.s`: stats, both models, the ladder pole,
   countdown, CONTINUE / RETRY / FORFEIT).  Difficulty in OPTIONS: done (1-6 stars, `aiParam`).
   The ladder is every playable fighter (mirror match last).  Left: tune the star levels from play; show
   the difficulty on the records table; past 8 fighters (and with the boss) the pole needs a scrolling
   window (BG1 VOFS plus rewriting rows as it moves); add the boss as the last stage.

- Grapples for the other fighters on the held-grapple system (Vera's hip throw and ankle lock are the first
  candidates).
- AEGIS-09 done: sculpted android (shell, mechanics, red light, long hair on joints 16-17), plasma blades
  (gun_joints "blades"; a blade turned 160+ degrees back stays in, so one can deploy alone), 32 moves,
  System Override (src/inter.s ovr*: OVR_LEN 420, vent 120, recharge 600; palette variants from fighters.py
  ovrpal uploaded in the NMI; ovrAnim speed-up; MVF_HYD damage; the override input table inTabO and ovrKeep so
  its follow-ups beat the auto-doubles), Termination Protocol (VICTIM v_chop: rigid pieces, fly_piece /
  chop_pieces), theme and stingers, a voice from Vera's pitched up.  Limits: the hair is one ribbon on two
  joints, so in some turns it reads as a flat panel; her walk is not faster under the override (only anims and
  dashes); severed limbs come off whole (shoulder, hip) - a joint can't be split mid-limb; no special idle for
  the fingers (the hand is one piece).
- Malachi done: sculpted undead executioner (hood, skull face, rusted iron, the flail in the lead fist),
  gun_joints "flail" (a world angle: the head hangs with gravity; fighters.bake runs it on a spring so it
  trails, carries through and settles; joint 19 sits 30% past the head's tip so the render box takes it in),
  30 moves (tools/anim_malachi.py), armor on the heavy blows, hide 216, grounded follow-ups (inter.s otg*:
  otgMask, once per knockdown, the victim stays down), Grave Judgement's floor shake (quakeTab, quakeTick),
  The Execution (VICTIM v_impaled, v_collapse, v_skull), a funeral-doom theme (song 25) and stingers, a growl
  voice.  The render box gained a 96x96 shape (3x3 blocks; fx.gsu maps the third column below row H) for
  wide poses up to 100 px tall.  Limits: his standing height is right at the 96 px line, so a flail swung
  wide on a raised arm can still lose a couple of pixels; no hood tail (it read as a panel on the back).
- The Sovereign (final boss): done - model (cape, trident scepter), 32 moves (tools/anim_sovereign.py), six
  specials on generic per-move tables (fxList, pullList, fracList, farMask), Absolute Dominion on the System
  Override machinery, three phases (bossTick / bossShift; phase III music SONG_SOVEREIGN3), the entrance
  (bossIntro, the portal), victory through the portal (bossWin), the destabilising defeat (bossLose), and
  BEYOND THE FOURTH WALL: finisher op "ext" (engine.s fopExt -> inter.s finExt), the body thrown off the
  fighting plane at the camera, the pink-red mist (domTint 3-5, math_mist*), the blood on the glass as BG3
  overlays (tools/splat.py, uploaded over the title logo's tiles, which the title reloads).  The CPU boss
  always takes his Fatality.  Left: his arena; the select screen's SELECT test hook (bossDbg) still shows
  Jack's text in the preview; the overlay tiles are merged down to 183 (from ~600), so some edges repeat.
- Combat milestone: authored chain lists per fighter (cancels only into specials), one special meter (enhanced
  specials, combo breaker), aerial follow-ups, grapple chains, true counters, one distinct mechanic per fighter.
- Arenas: all done - The Pit, The Caldera, The Cathedral, The Laboratory, The Foundry, The Rooftop and The
  Graveyard (the Rooftop with its stage Fatality and the hidden arena THE DROP), and The Sovereign's hidden
  arena, THE THRONE OF ETERNITY, with its introduction (src/throne.s: the Mode 7 castle, the Great Hall,
  the dialogue, the surge; skippable once seen).  Its limits: the castle is 255 Mode 7 tiles, merged down
  from ~640, so some small details (the guards' edges, the spires' tips) are approximate; the 3D-to-2D
  step goes through the dark of the doorway rather than turning the camera; his seated pose is small at
  the throne's distance; no character portraits in the dialogue (names instead).  The drop's pool is the Fatality pool drawn four times (`poolWide`); a real splash of its own
  would read better.  The Graveyard's theme isn't in the credits medley (the credits song is at its size
  limit, like the Sovereign's).
  Each arena has its own animation and music (`tools/stage_*.py`, `STAGES`).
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

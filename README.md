# SAVAGE DOMINION

*A mature-rated side-view fighting game for the Super Nintendo, with polygon fighters drawn by the Super FX chip.*

![title screen](preview/title.png)

![menu, fight and Fatality](preview/screens.png)

- **In development.** All twelve fighters are finished (Jack Mercer, Vera Volkova, Luna Reyes, Nalin Soraya, Min-jae Park, Diego Santos, Bjorn Halvorsen, Akari Kenji, Kato, Vark, AEGIS-09 and Malachi), and the final boss, **The Sovereign**, is built: model, move set, three phases, Fatality, entrance, victory and defeat. Seven arenas, **The Pit**, **The Caldera**, **The Cathedral**, **The Laboratory**, **The Foundry**, **The Rooftop** and **The Graveyard**, plus The Sovereign's own, **The Throne of Eternity**, with its introduction.
- **Mature content:** every hit draws blood, and matches end in on-screen Fatalities.
- Concept and direction by Xenocide21. Code, art, sound and documents written with
  [Claude](https://claude.ai) (Claude Opus 5.5 and Claude Haiku 5.5), AI models made by Anthropic;
  the detailed prompts and design documents drafted with ChatGPT (GPT-6) by OpenAI.
- **Runs in snes9x.** A 4 MB Super FX cartridge, larger than any released one: see
  [Emulator compatibility](#emulator-compatibility).
- MIT License (see [LICENSE](LICENSE)). Not affiliated with or endorsed by Nintendo.
- Build it with `./build.sh` (needs cc65 and Python 3 with Pillow) → `savage_dominion.sfc`.
- Move lists: [MOVELIST.md](MOVELIST.md). Known issues and plans: [TODO.md](TODO.md).

## Playing

`savage_dominion.sfc` is a 4 MB Super FX (GSU-2) cartridge: LoROM, 64 KB Game Pak RAM with battery. Play it in
**snes9x** (or a RetroArch core based on it); see [Emulator compatibility](#emulator-compatibility) below.

### Emulator compatibility

No Super FX game was ever released above 2 MB, and Savage Dominion is 4 MB: the fighters' animations are kept
at full rate rather than cut to fit. The chip's own design allows more ROM (up to 8 MB, of which only the first
2 MB is shared with the Super FX), and the game keeps to that: everything the Super FX reads is in the first
2 MB, and the upper 2 MB is fighter data read by the SNES CPU alone. Whether a setup maps that upper half
decides where the game runs:

| Emulator | Status |
| --- | --- |
| **snes9x** (standalone or the RetroArch core) | **Supported.** Every build is developed and tested here. |
| **Mesen / Mesen2** | **Does not run.** It maps only the first 2 MB of a Super FX cartridge (as the real hardware does), so the game can't start. |
| bsnes / ares / higan | Untested. |
| **FXPAK Pro** (formerly SD2SNES) on original hardware | **Untested, the one to try.** It runs the Super FX itself and loads ROMs well past 4 MB, but it isn't known whether its Super FX mode maps the upper 2 MB for the CPU or only mirrors the first 2 MB. Reports welcome. |
| Super EverDrive (X5, X6) and other flash carts | **Does not run:** they have no Super FX support. |

On a multi-emulator front end, set **snes9x** as this game's default emulator.

**Title.** The fighters stand in a ruined city under a blood moon, the blood-red SAVAGE DOMINION logo drips,
and PRESS START opens the main menu.

**Main menu:**
- **TOURNAMENT:** pick a fighter and fight every playable character in turn, the last a mirror match
  against yourself, then the final boss, The Sovereign. Beat him for the ending, your results, the
  leaderboard and the end credits; lose to him and you can RETRY the fight or FORFEIT.
  Between fights an **intermission** shows the last fight's stats and the ladder (below).
- **PRACTICE:** pick a fighter, then a sparring dummy. The dummy never fights back and there's no clock.
  SELECT leaves it dizzy so you can practise your Fatality.
- **2 PLAYER:** both players pick a fighter.
- **OPTIONS:** music and effects volume, **DIFFICULTY** (1 to 6 stars in half stars: EASY, NORMAL, HARD,
  BRUTAL, IMPOSSIBLE; default 3 stars, saved with the records), and a **SOUND TEST** (every song and
  stinger). **RECORDS:** the five best tournament clears (scored on difficulty, time, perfect rounds,
  Fatalities and continues) and, on L / R, each fighter's clears, fastest time and best score.

**Difficulty.** The stars set where the CPU starts and each tournament opponent adds a half step, rounded up (16 CPU levels,
`aiParam` in `src/inter.s`). 1 star is slow and passive: long reactions, few attacks, no parries or combo
breakers, and its blows do 3/4 damage. 3 stars is the old ladder. 6 stars reacts almost at once to an
attack coming, guards nearly everything, parries and punishes every opening, strings long combos, never
runs out of combo breakers, hits 25-100% harder and takes 25-50% less.

**Intermission (tournament).** After each fight: your fighter in the red panel, the next opponent in the
blue one, and between them a stone pole stacked with the ladder's portraits (first opponent at the bottom,
beaten ones shaded). Your portrait stands beside the pole and climbs level with your next opponent. Under
the panels: the last fight's time, rounds, combos, best combo, damage dealt and taken (and PERFECT! for a
flawless round). FIGHT IN 10 counts down; CONTINUE (A skips the wait) or FORFEIT. After a defeat it is
CONTINUE? 10 with RETRY (the same opponent again) or FORFEIT; when the count runs out it's game over.

![Intermission](preview/intermission_win.png)

**Character select.** All twelve fighters in a 6 × 2 portrait grid, with a panel per player: the fighter's
real model in its idle stance, full name, origin, fighting style, signature weapon and a short biography.
Each player has their own cursor and pad. D-pad moves (the grid wraps), A / X / Y / START locks in (the
fighter takes a victory pose), B takes the lock back until both players are in; B before locking in returns
to the main menu. Fighters not built yet show as locked "coming soon" slots. In the tournament the right
panel is your CPU opponent; in practice your pad picks the dummy after your own fighter. Then **arena
select** (2 player and practice): left / right chooses the arena (The Pit, The Caldera or The Cathedral), A fights, B goes
back. The tournament skips it and picks the arena at random.

**Pause (START in a fight):** RESUME, MOVE LIST, FORFEIT (or EXIT PRACTICE). The move list is locked out in
2 player matches.

### Controls

| Input | Action |
|---|---|
| Left / Right | Walk (holding away from the opponent also guards) |
| Up | Jump (Up+toward / Up+away jumps in / out). A jump can clear a nearby opponent for a cross-up |
| Down | Crouch (high attacks pass over you) |
| Double-tap toward / away | Dash in / backdash |
| R | Guard; Down + R is crouch guard |
| Y / X / B / A | Punch / power punch / kick / power kick |
| Toward, Away or Down + a button | Each fighter's special and weapon moves |
| Button in the air | Air attack |
| L | Throw (unblockable, close range) |

Arrows in the move lists are relative to your opponent: -> is toward.

### Weapons

Every fighter carries a signature weapon that is part of them. It can't be dropped, knocked away or stolen.
Weapon moves sit in the normal combo chains and reach a little further than punches and kicks.

Vera's pistol is the first one built. She visibly draws it, fires and holsters it again, fast enough to keep a
combo going. A shot does about what a punch does at the same point in a combo and scales with the combo the same
way. Its range is medium-close, so an opponent can dash in and close the gap. There's no ammo or reloading.

Bjorn's bearded axe hangs head-up from his belt. He pulls it for his axe moves (the haft-butt Axe Handle, the
forward Axe Chop, the Low Axe Sweep, the Axe Flurry, the Axe Drop from the air, the Axe Trip grapple and the
Ragnarok overhead) and hangs it back after, and it ends his Fatality.

### The Berserker

Bjorn has two mechanics of his own:

- **Armor:** the Ragnarok, the Axe Chop, the Elbow Smash, the Headbutt and the Shoulder Charge take up to two
  blows (three in a rage) during their wind-up and active frames without flinching. He still takes the damage,
  his hide only lets through about 83% of any blow, and throws and the blow that would finish him still land.
- **Rage:** below a third of his health he goes **BERSERK!**: a roar, a red flash, and 25% more damage on
  everything for the rest of the round.

### Voices

Every fighter has their own voice: a cry on their strikes (every heavy one, about half the light ones), a yell
on the heavy blows and when they win, and a cry when they go down. Jack grunts "HUH!", Luna calls "Ê-AH!", Nalin
hisses out "TSS-HAH" the Muay Thai way, Vera barks "HAH!", Min-jae yells "HYAH!", Diego bellows "RAAH!", Bjorn
growls "HRAAGH", Akari gives a sharp kiai, Kato only breathes out a short, hissed "TSSH" and Vark has no words at all, only a snarl and a growl. Each is synthesized (a glottal buzz through vowel formants, with
breath, hiss or rasp) into one short sample, played at three pitches (`voiceTab`, `spc.VOICES`).

### The Phantom

Kato is the fastest fighter and the most fragile: he takes 19/16 of every blow. The kusarigama works at three
ranges. The kama in his rear fist cuts up close (Kama Slash, Reverse Cut, Hook Cut, Descending Moon, Ground Cut,
Rising Crescent). The chain runs from it to his lead fist and on to an iron weight, which reaches a step out
(Chain Swing, Fundo Snap) or two arms' length when thrown (Phantom Reaper, Iron Rain, Sky Hook, Shadow Snare,
Phantom Sweep). The chain bows as it runs between his fists and out to the weight, and the weight clangs when
it lands.

- **Shadow Step:** his dashes (double-tap forward or back) are a quarter faster than anyone's, and for their
  first part he slips through attacks and throws, flickering as he goes. The end of the step can be hit.
- **Linkers:** Thousand Cuts (-> Y: kama, weight, kama) and Crescent Execution (<- Y: three kama cuts).
  Reaper's Return (-> A) throws the weight into the body and comes in behind it with a rising cut that launches.
- **CPU:** the weight stops a charge (Phantom Reaper), the Sky Hook takes jumpers, Reaper's Return punishes.

![Kato](preview/kato_model.png)

### The Apex Predator

Vark is an alien hunter: tall, hunched and plated, with digitigrade legs, a crested skull full of teeth and a
heavy tail. A bone blade grows out of each forearm; the blades slide out for his strikes and draw back in
between them. He fights with claws and blades (Claw Swipe, Cross Slash, Double Blade Strike, Gut Rip, Sky
Rake), his jaws (Lunging Bite, Snap Bite, Jumping Bite), his talons and his tail (Tail Lash, Tail Sweep), and
he drops onto all fours to prowl forward and for the Low Claw Rake and Crawling Lunge. He springs backward
rather than walking. He is big, strong and heavy (power 1.12, weight 1.2), a little faster than average;
Kato is still the fastest fighter.

- **Double Blade Lunge (-> X):** both blades thrown forward at full stretch, the longest reach he has, and a
  long way to come back from if it misses. The Low Claw Rake (Down Y) chains straight into it.
- **Predator's Feast (-> L):** a lunging grab. The claws catch the shoulders, the blades rake the chest twice
  and the jaws close on the neck before he throws them down. If it catches nothing he stumbles.
- **Hunter's Ambush (<- A):** he springs off the top of the screen and is gone: he can't be hit (and doesn't
  hit or block the way) for about a second. Then he drops in behind the opponent with the Ambush Rake, a combo
  opener. They are still facing the way they were when it lands. A growl gives it away just before he drops,
  and a fighter who guards in time blocks it. Getting hit while he crouches to spring cancels it. He can use
  it once every 7 seconds; until then <- A is only the leap.
- **From behind:** any blow, by anyone, that lands on an opponent's back does 1.25x damage (`REAR_MUL`).
- **CPU:** vanishes when it reads an attack coming (the ambush), rakes jumpers out of the air with the Sky
  Rake, lunges into a whiffed move; aggressive (it presses).

![Vark](preview/vark_model.png)

![Vark's Hunter's Ambush](preview/vark_ambush.gif)

### The Machine

AEGIS-09 is a purpose-built combat android: slim, upright and almost human at rest, with long silver-white
hair, a white synthetic shell over black mechanics, red optical sensors, a red core and energy channels.
Standing still she never quite is still: her head makes tiny, exact adjustments between holds and now and
then a blade emitter cycles. A plasma blade projects from each forearm housing past the fist, red light
with a white-hot core; the blades deploy one at a time or both together and retract after every cut.

Her rhythm alternates precision and force: fast, exact blade work (Deploy Slash, Twin Cut, Extended
Thrust - thrusters drive her forward the length of the arm - Low Blade Sweep, Spinning Sweep, Rising Blades,
a Blade Parry) broken by sudden hydraulic blows, each wound up with a visible hitch and released all at once
(Piston Jab, the knockback Piston Fist, the Piston Uppercut launcher, Piston Gut, Piston Kick, Axe Kick).
Her combos run on two linkers, one of each kind: **Blade Cascade (-> B)**, far blade, near blade, both
crossed, and **Piston Barrage (-> Y)**, lead, rear, lead pistons - between auto-doubles on all four buttons,
e.g. Y, Y, -> B, X, -> Y, B, -> B, A, -> Y ... then an ender (Piston Uppercut, Rising Blades, Piston Fist,
Low Blade Sweep).

- **System Override (<- A):** she locks rigid, arms spread, and the energy floods through her: her whole
  body glows red, pulsing. For about 7 seconds her animations run a third faster, her dashes a quarter
  faster, hydraulic blows do 1.5x damage and blade work 1.2x, and three strings gain follow-ups: Overload
  Strike after the Piston Fist, Burst Cuts after the Extended Thrust, Flash Rise after the Low Blade Sweep.
  Then she vents for 2 seconds (grey and dimmed; blows on her do 1.25x) and needs 10 more before she can
  override again. Getting hit during the activation cancels it.
- **Grapples:** Compression Slam (L: lifts them by the throat at arm's length and slams them down), Piston
  Breaker (-> L: two piston knees to the body, then over her hip).
- **CPU:** parries a read attack, uppercuts jumpers, thrusts into a whiffed move, and overrides.

![AEGIS-09](preview/aegis_model.png)

![AEGIS-09's System Override](preview/aegis_override.gif)

### The Hollow

Malachi is an ancient executioner raised from the grave: the biggest frame in the game, hunched and heavy, in
a ragged black executioner's hood over a skull of dried grey flesh with green grave-light burning in the
sockets. Rusted iron armour - spiked pauldrons, a breastplate, vambraces, knee plates, greaves - over ash-grey
dead flesh cracked with the same light; the belly rotted open to the ribs; chains bound across the chest and
a skirt of leather straps. Standing still, his head snaps to wrong angles and back, and he gets up off the
floor rigid, pivoting up on his heels like a corpse lifted by the chest.

He carries the **executioner's flail** in his lead fist: an iron-bound haft, a heavy chain and an oversized
spiked iron head. The head swings on its chain - it trails his arm, carries through and settles - so every
flail blow has a wind-up you can read and a weight you can see. His rear fist is free for pankration:
backhands, hammer fists, knees, headbutts, stomps and throws.

He is slow, hits hardest of anyone, takes 84% damage, and his heavy blows (Sweeping Flail, Grave Judgement,
Shoulder Charge, Grave Headbutt) carry **armor**: they walk through two hits. His combos are short and
brutal, run on two linkers - **Grave Fists (-> X)**, rear backhand, the haft's butt, rear hammer fist, and
**Chain Lash (-> B)**, the flail in a figure-eight - between auto-doubles on all four buttons, e.g. Y, Y,
-> X, B, B, -> B, A, A, -> Y: fourteen hits and over a third of a life bar, ending in the Sweeping Flail
that knocks them across the arena.

- **Grounded follow-ups:** the Grave Stomp (Down A), Low Hammer (Down X), Low Chain Sweep (Down Y) and Grave
  Judgement also hit an opponent lying on the floor, once per knockdown. The body jumps under the blow and
  stays down a little longer; teching up early is the way out.
- **Grave Judgement (<- Y):** the flail raised high overhead in both hands, a held gather, then the whole
  dead weight brought straight down: the floor shakes and light bursts where the head lands. Slow to start
  and slow to recover, armored, and the best thing to land on a fallen opponent.
- **Grapples:** Grave Lift (L: the dead hand on the throat, hauled up at arm's length and driven down onto
  their back), Pankration Hip Throw (-> L: over his hip to land behind him, sides swapped).
- **CPU:** headbutts through a read attack, uppercuts jumpers, swings the flail into a whiffed move.

![Malachi](preview/malachi_model.png)

### The Sovereign

The final boss, the **Emperor Beyond Reality**: tall and regal in violet-black armour trimmed in aged gold,
a crown of spikes, a pale face, asymmetric pauldrons and a long cape that floats up when he exerts his power.
He carries **the Scepter**, a trident-headed staff, planted at his side; the open lead hand does most of the
work - a palm, a backhand, a gesture that throws force. He is fought last in the tournament, alone, and isn't
on the select screen (on the select screen SELECT is a test shortcut that opens the tournament on him).

**Entrance.** He is only ever fought in his Great Hall, and the first fight there opens with his introduction (see The Throne of Eternity under Arenas): the castle, the hall, his rise from the throne, words, and the surge of his power.

**Six specials:**
- **Rift Lance (-> Y):** the trident flashes and a lance comes out of a second rift at them: a long hitscan,
  blockable, mid height (jump it). Two lances in Absolute Dominion.
- **Imperial Grasp (L, -> L):** a grapple at range; they hang in the air before his open hand, then are
  driven down (L) or cast away behind him (-> L).
- **Fracture (<- Y):** a tear opens under them; on a clean hit they drop out of sight and fall out of a
  second tear in front of him, open to a juggle.
- **Gravitational Edict (Down A):** his hand closes and a grounded opponent is dragged toward him through the
  wind-up, then a shockwave throws them away.
- **Sovereign Passage (<- A):** he folds space - gone, and out again behind them with the Passage Strike.
- **Absolute Ruin (<- B):** a long, visible gather in the palm (the floor shakes), then a massive blast:
  heavy damage, armored, a long recovery.

**Absolute Dominion (<- L)** is his power state: his colours change, the cape floats, the arena turns
magenta, his moves get faster and heavier and the Lance, Edict and Ruin become their enhanced versions. It
runs out and has to recharge.

**Three phases** by his health, each announced on screen with a hit-stop and a shake:
- **I, The Emperor (100-65%):** measured and economical; the processional theme.
- **II, Dominion Unleashed (65-30%):** the CPU calls up Absolute Dominion whenever it's ready and folds space
  now and then; the music turns to the full metal boss theme.
- **III, Beyond Reality (30-0%):** faster; his incarnation flickers; more Passages, Rift Lances from range;
  the music becomes an overwhelming metal onslaught. Nothing he does is unblockable or unavoidable, and the
  Passage has a cooldown.

**Victory:** he turns away, the cape lifts, a gesture of the hand opens a portal behind him and he walks
through it and is gone. **Defeat:** no ordinary fall - lying there, his incarnation destabilises, flickering
between the physical and nothing, faster and faster, flares breaking out of him.

![The Sovereign](preview/sovereign_model.png)

### The Iron Lotus

Akari carries a sai in each fist. The rear one usually lies reversed along her forearm, blocking and backing up
her punches; the lead one points at the opponent's eyes. They flip forward for the thrusts (Kizami, Gedan Tsuki,
Twin Fangs, the counter) and back again. Her karate is exact: every punch chambers at the hip and the other fist
pulls back as it lands; every kick chambers the knee first.

- **Iron Lotus Counter (<- X):** the sai cross in front of her face. Anything that reaches them is caught and
  turned aside, and the rear sai drives straight back into the throat. Throws aren't caught.
- **Punish:** a blow into an opponent who is still recovering from their own attack, whiffed or blocked, lands
  3/8 harder: **PUNISH!**
- **As the CPU** she fights like it: parries attacks as they start, kicks jump-ins out of the air with the Lotus
  Rising Kick, lunges into openings with Tetsuken, and presses harder once you're under a third of your health.
  The higher the difficulty, the more often she does all of it.

### Combos

Combos follow the Killer Instinct structure:

- **Openers:** any basic strike. Strings (press the next button while the hit is still out) work on a whiff or a block.
- **Auto-doubles:** once an opener or a linker connects, a plain button (Y, X, B or A) cancels into that button's
  two-hit auto-double. Vera's Y auto-double is a pistol double tap: two shots.
- **Linkers:** each fighter's three-hit specials (Jack's brass-knuckle flurry, Vera's triple burst sweeping
  low to mid to high, Luna's razor cuts, Nalin's steel-guard elbows, Min-jae's Gumdo Combination and Dragon's
  Edge (kicks and the sword together), Diego's chop flurry and headbutts, plus a knee or kick barrage each).
  Doubles and linkers cancel into each other in any order.
- **Enders:** knockdowns, launchers and sweeps finish the combo. Enders knock down and launchers launch from
  the 4th hit of a combo on; sweeps, throws, K.O.s and hits on an airborne fighter always do.
- **No hard limits, but mashing runs dry:** a move can't cancel into itself, and each repeat of a move in the
  same combo hits softer (3/4, 1/2, then 1/4 damage) and staggers for less, so the opponent recovers from
  the 4th or 5th repeat. Mashing one button gets about 7 hits; switching buttons and mixing in linkers
  keeps going, past 30 hits for a clean chain. Inputs are buffered, so press early.
- Single hits are weak; every extra hit adds damage, up to 2.5x. Big combos are where the damage is.
- **COMBO BREAKER:** press L while caught in an auto-double or a linker (openers and enders can't be broken),
  once per round.
- Highs whiff on crouchers; lows beat standing guard; mids beat crouch guard. Juggles are capped at 4 hits.
- Rounds last 60 seconds; win 2 rounds to take the match. Both ends of the stage are walls.

### Grapples

Throws are on L (close, unblockable). Diego's and Bjorn's are real held grapples: his opponent is held through the whole
move, lifted, turned over, carried and slammed, and lands where the move puts them, with the floor shaking on
impact. Each grapple is written once (his keyframes plus, key by key, the opponent's whole-body pose and which of
their joints sits in which of his hands); `tools/fighters.py` fits it to every fighter's body and the engine
follows it frame by frame. See [docs/grapples-and-summoned-weapons.md](docs/grapples-and-summoned-weapons.md).

| Grapple | Input | What happens |
|---|---|---|
| Body Slam | L | Scoops them up, presses them over his head, and slams them down on their back |
| Vertical Suplex | <- L | Front facelock, lifts them straight up and holds them upside down, then falls back and drives them down behind him |
| Spinebuster | -> L | Catches them round the waist, lifts and turns, and falls forward driving them into the mat |
| Bear Hug | Down L | Lifts them off their feet and crushes the ribs three times, then dumps them |

Bjorn's:

| Grapple | Input | What happens |
|---|---|---|
| Shoulder Toss | L | Hauls them up onto his shoulder and hurls them down behind him |
| Headbutt Clinch | -> L | Grabs them by the head and smashes his forehead into their face three times, then shoves them off |
| Axe Trip | <- L | Hooks the axe's beard behind their knee, rips their leg out and they crash down on their back |
| Backbreaker | Down L | Lifts them overhead and brings them down across his knee, then throws them off |

Akari's:

| Grapple | Input | What happens |
|---|---|---|
| Sai Trap | L | The lead sai's prongs catch the wrist; she steps in, reaps the leg (kosoto gari) and follows them down with a reverse punch to the face |

Kato's:

| Grapple | Input | What happens |
|---|---|---|
| Chain Strangle | L | The chain round the throat, both fists drawing it tight; he drags them down onto their knees, then hauls them up and over onto their back |

Vark's:

| Grapple | Input | What happens |
|---|---|---|
| Savage Hurl | L | Claws hooked into the shoulders, he heaves them up over his head and hurls them down behind him |
| Predator's Feast | -> L | A lunge: the claws catch the shoulders, the blades rake the chest twice, the jaws close on the neck and he throws them down |

AEGIS-09's:

| Grapple | Input | What happens |
|---|---|---|
| Compression Slam | L | The hydraulic hand closes on the throat and lifts them off the floor at arm's length, holds, and slams them down |
| Piston Breaker | -> L | Both shoulders seized; two piston knees to the body; thrown away over her hip |

Malachi's:

| Grapple | Input | What happens |
|---|---|---|
| Grave Lift | L | The dead hand closes on the throat and hauls them up off the floor at arm's length, then drives them down onto their back |
| Pankration Hip Throw | -> L | Both hands on them; he turns in and heaves them over his hip to land behind him |

### Blood

Every hit draws blood from where it lands: the head, chest or legs depending on the attack height. Heavy hits
leave splatter that stays on the fighter, and a pool of blood spreads under a Fatality victim.

### Fatalities

When a K.O. would decide the match, the loser is left **dizzy** at a sliver of health for 5 seconds
("FINISH THEM!"). Get close and enter your fighter's code, one press per step, quickly. The victim takes part
in their own death on screen, blood pools under the body, and the winner strikes a victory pose. Any ordinary
hit just knocks them out.

**SECOND WIND.** The dizzy fighter isn't done yet: mash any buttons and the D-pad to shake it off. About
3 seconds of steady mashing (24 presses, `REC_NEED` in `src/inter.s`) breaks them free with a sliver of
health (5%) and the round goes on, so a winner who fumbles the code can still lose. The CPU mashes too, by
its level: barely at 1 star, nearly always in time at IMPOSSIBLE and in the late tournament. The practice
dummy never gets up. If nobody acts at all, the dizzy fighter drops when the 5 seconds run out.

| Fighter | Fatality | Code | What happens |
|---|---|---|---|
| Jack Mercer | Ten Count | -> -> -> Y | Drops them to their knees, beats the face in with the brass knuckles, and one overhand caves the skull |
| Vera Volkova | Execution | <- -> <- Y | Spins them round, stamps them down to their knees and empties the magazine into the back of the head |
| Luna Reyes | Navalha de Sangue | <- Down -> A | A meia lua drops them to their knees, six razor cuts to the face, a fistful of hair wrenches the head back and one slow cut opens the throat |
| Nalin Soraya | The Eighth Limb | Down Down -> B | A head kick drops them to their knees, the plum clinch drives knee after knee into the face, then a leaping elbow comes down through the skull |
| Diego Santos | Steel Chair Decapitation | -> <- -> X | A headbutt drops them to their knees. He steps back, opens his hand and the steel chair is in it; he winds it back over his shoulder and swings the edge of the seat through the neck. The head flies off and rolls away across the floor, the neck fountains straight up, the body sags back and goes over. The chair drops from his hand and is gone; he raises both arms over them |
| Akari Kenji | Final Judgment | -> <- -> X | She lets them rise and gives them one last attack. The crossed sai catch it and turn it aside; the Iron Fist folds them, the roundhouse drops them to their knees. Both sai turn point-down in her raised fists and come down together above the collarbones; blood sprays up and the body pitches forward. She draws them out and bows |
| Kato | Phantom's Last Dance | <- -> <- Y | He sets the weight circling over his head and throws it; the chain wraps the throat and he hauls them in, choking, cutting with the kama from one side and the other until they drop to their knees. He sets the kama's point behind the neck and reaps it through; the head comes away |
| AEGIS-09 | Termination Protocol | -> Down -> X | The blades slide out with a precise head tilt. One glide in, the hydraulic hand on the throat, piston blows to the body, a blade through it; then she takes them apart where they stand: the near arm off at the shoulder, the far arm, a low cut through both hips drops the trunk while the legs stand a moment and topple, and last the head off the fallen trunk. She retracts the blades and turns her head a few exact degrees toward the pieces |
| Malachi | The Execution | Down <- Down Y | He drags himself up to them and takes the chain up short, drives the flail's head straight through the chest and holds it there, then wrenches it out and they pitch forward onto their face. Both hands raise it high overhead and bring it down on the skull. He stands over them while the chain settles on the floor |
| Vark | Predator's Dominion | Down -> Down Y | He circles low on all fours, the blades sliding out, then springs onto them and drives them to their knees. The blades rake them through, he takes the head in both claws, and he bites it off: the jaws close with a crunch, he wrenches back and the head is gone, blood fountaining from the neck. He rears up to his full height and roars |
| Bjorn Halvorsen | Skull Splitter | Down Down <- X | A boot to the gut drops them to their knees. He pulls the axe from his belt, raises it high over his head and brings it straight down through the skull; blood fountains up and the body topples forward. He raises the axe in triumph |
| Min-jae Park | The Last Lesson | <- <- -> X | He steps back, draws and gives them one last chance. They charge; a flick of the sword knocks the blow aside, one thrust to the throat and time stands still, the blood hanging in the air. He draws the sword out, they fall, and he bows to them before sheathing it |
| The Sovereign | Beyond the Fourth Wall | <- -> <- Y | He takes them by the throat and lifts them off their feet; they kick and claw at his wrist. He turns his head to the camera and pauses. Then he draws them back and hurls them at the screen: the body grows until it fills the display and bursts on the glass in a pink-red mist, leaving the blood running down the screen in streaks and droplets. Behind it he settles his armour, looks out at the audience, turns and walks away. *"...You were never beyond my reach."* The blood lingers, then everything fades to black. (The CPU always performs it.) |

![Bjorn's Skull Splitter](preview/bjorn_fatality.gif)

![Akari's Final Judgment](preview/akari_fatality.gif)

![Kato's Phantom's Last Dance](preview/kato_fatality.gif)

![Vark's Predator's Dominion](preview/vark_fatality.gif)

![Malachi's The Execution](preview/malachi_fatality.gif)

![The Sovereign's Beyond the Fourth Wall](preview/sovereign_fatality.gif)

![AEGIS-09's Termination Protocol](preview/aegis_fatality.gif)

## Arenas

| Arena | Where | Animation | Theme |
|---|---|---|---|
| **The Pit** | An underground fight club: brick walls, a crowd in the half dark, hanging lamps, a roped-off concrete floor stained with old blood | | Underground thrash, 176 BPM |
| **The Caldera** | A basalt shelf over a lava sea under an erupting volcano, fire braziers on basalt columns, a cracked floor | The lava runs down the volcano and rolls across the sea, the crater and the floor's cracks glow and breathe, the braziers flicker | Cinematic doom, 100 BPM: war drums, choir, a crushing riff |
| **The Cathedral** | The roofless nave of a ruined gothic cathedral at night in a storm: clustered pillars broken off where the roof fell, iron candle stands, lancet windows and a rose window of stained glass, a cracked checkered marble floor with rain puddles | The rain falls through the broken roof and windows, lightning flashes over the whole nave (a double strike every five seconds) and catches the puddles, the candles flicker | Gothic metal, 120 BPM: organ and choir, a galloping riff with an organ toccata, tolling bells in the breakdown |
| **The Laboratory** | A sealed sublevel research lab: steel wall panels, glass specimen tanks of glowing green fluid (one holds a dark clawed shape, one is smashed open and empty), monitor banks, hazard-striped columns with warning beacons, a diamond-plate floor with a coolant spill | Bubbles rise in the tanks and the fluid pulses, the monitors and status lights blink, the beacons turn, the spill glows; once every five seconds the power browns out and flickers back | Electronic industrial, 130 BPM: a sequencer arpeggio, a sixteenth-note bass pulse, four-on-the-floor kicks, a power-down breakdown |
| **The Foundry** | A steelworks casting hall on the night shift: a blast furnace's glowing tapping hole and runner, a ladle on a gantry crane pouring molten steel into a mould, a conveyor of glowing ingots, smokestacks through the roof trusses, riveted I-beams with chains and hooks, a steam pipe, soot-black deck plates with a rail | The pour flows and throws sparks, the ingots roll along the conveyor, the furnace and the walls' warm light breathe, the steam pipe's joint glows, the heat flickers across the floor; every five seconds the furnace surges | Mechanical industrial metal, 110 BPM: toms and kicks hammering like a press, anvil clangs, a grinding half-time riff |
| **The Rooftop** | The roof of a skyscraper in a neon city at night: towers with lit windows, a magenta chevron and a cyan ring sign, an elevated highway, lattice antenna masts with aircraft lights, an AC unit, a tar roof with a helipad stripe and rain-wet patches.  The roof ends: its two edges are drops, and from the middle of the stage neither edge is in view | Traffic streams along the highway, the neon buzzes (one sign stutters out and back), windows twinkle, the aircraft lights blink, the fan turns, the wet patches shimmer | Synthwave metal, 143 BPM: a bright arpeggio, a driving bass, a soaring lead |
| **The Graveyard** | An old cemetery on a hill at night, the full moon breaking through the storm clouds: a chapel and dead trees on the far hills, a pillared mausoleum behind an iron gate, rows of leaning headstones in a low fog, tall celtic crosses and iron lamp posts with lanterns, a muddy path through wet grass with puddles, and an open grave in the foreground | The rain falls, the fog swells and thins, lightning strikes twice every five seconds and shows the chapel and the trees on the hills, the lanterns flicker, the puddles catch the flash | Horror-punk / deathrock, 160 BPM: a music box in the rain, a down-picked riff, a gang "whoa" on the choir, a wavering theremin lead, a half-time bridge with a tolling bell |
| **The Throne of Eternity** (The Sovereign's) | His Great Hall: black marble and gold under gothic vaults, four stained-glass windows of the Emperor's victories and a great rose window, statues of past emperors in niches, the black-and-gold throne on its stepped platform at the far end, gold braziers, a polished floor with the long crimson carpet running to the throne | The light through the glass breathes, the braziers flicker and their light plays on the marble; in his introduction the glass cracks, energy runs down the walls and rings the throne, the far wall ripples | His own themes, by phase |

![The Caldera](preview/stage_caldera.png)

![The Cathedral](preview/cathedral.gif)

![The Laboratory](preview/laboratory.gif)

![The Foundry](preview/foundry.gif)

![The Rooftop's drop](preview/rooftop_drop.gif)

![The Graveyard](preview/graveyard.gif)

### The Throne of Eternity

The last fight of the tournament, against The Sovereign, always takes place in his Great Hall, and the
first time you get there it opens with an introduction that plays in the game engine itself, straight into
the fight:

1. **The castle.** In a storm, the Emperor's castle stands black and gold above a long crimson carpet:
   spired towers, a crowned crest, colossal statues of past emperors flanking a great stair, two guards with
   halberds either side of the doors. The camera drifts in and tilts down as lightning breaks; your fighter
   steps into view from below it and walks up the carpet, seen from behind. The guards step aside and the
   doors swing open on darkness; the camera follows you in. (Mode 7: the castle's front scales with the
   camera's distance and the ground is in perspective line by line, three HDMA channels built every frame;
   the guards and the doors change in the Mode 7 map itself.)
2. **The Great Hall.** Out of the dark, the side view: you walk the length of the hall, black marble and
   gold under gothic vaults, stained glass of the Emperor's victories, statues of past emperors, braziers.
   He sits on the throne at the far end, motionless. Silence. He rises (his theme begins), steps down off
   the platform and walks the length of the hall to you.
3. **Words.** *"So... you have finally arrived."* ... *"Tell me... do you truly believe you have the power to
   end my reign?"* Each fighter answers in their own voice, then: *"Then let eternity bear witness... I AM THE
   SOVEREIGN. AND THIS IS WHERE YOU END."* (A or B hurries the text.)
4. **The surge.** The hall answers his power: the light turns magenta, cracks spread through the stained glass,
   violet energy runs down the walls and rings the throne, the far wall ripples, debris drifts up, the braziers
   flare. He raises one hand and it all stills.
5. **The fight.** You step in, the camera settles on the usual framing, the HUD returns: THE SOVEREIGN,
   ROUND 1, FIGHT!, in the same hall, the throne behind you both.

After you've seen it once (remembered in the battery RAM with the records), START skips it straight to the
fight. (`src/throne.s`, `tools/stage_throne.py`, `tools/castle_m7.py`, `tools/throne_text.py`.)

![The castle and the Great Hall](preview/throne_intro.gif)

Each arena is a generator in `tools/stage_*.py` (procedural, original art) listed in `tools/gen_assets.py`
`STAGES`; the build exports its tiles, maps, palette and palette animations, and the game loads the chosen one
(`loadStage`, `src/main.s`).  One more is planned, plus the boss arena.

**The Rooftop's drop (a stage Fatality):** on the Rooftop, if the match-deciding KO lands on an opponent in
the air during an ULTRA COMBO (21 hits or more), they don't go dizzy: they are knocked clean off the building.
They fly out over the nearer edge and drop out of sight; the view cuts to the street at the tower's foot
(a hidden arena, THE DROP), they fall the height of the screen into the road and a wide pool of blood spreads
under them: FATALITY.  Then back on the roof for the winner's pose.  Any other match-deciding KO there is the
usual FINISH THEM!.  (`roofCheck` / `roofTick` in `src/inter.s`; `tools/stage_rooffall.py`.)

## The roster

Twelve fighters, plus The Sovereign as the final boss. Each has their own build, stance, speed, power, fighting
style and a permanent signature weapon.

| Fighter | Style | Weapon | Status |
|---|---|---|---|
| **Jack Mercer** | Boxing (dirty) | Weighted brass knuckles | Done: model, move set, Fatality |
| **Vera Volkova, The Red Wolf** | Combat Sambo, military grappling | SIG P226-style pistol | Done: model, move set with the pistol in her chains, Fatality |
| **Luna Reyes** | Capoeira | Concealed navalha (straight razor) | Done: model, move set with three blade moves in her chains, Fatality |
| **Bjorn Halvorsen, The Berserker** | Viking brawling and grappling | Bearded battle axe | Done: the biggest model yet, axe drawn from the belt for seven moves, four held grapples, armor on his heavy moves and a rage below a third of his health, Skull Splitter Fatality, a Viking metal theme |
| **Akari Kenji, The Iron Lotus** | Traditional karate | Twin sai | Done: a sai in each fist that flip between grips, chambered karate strikes and kicks, the Iron Lotus Counter parry, a punish bonus, counter-fighter CPU tactics, her own voice, Final Judgment Fatality, a theme in the Japanese in-scale |
| **Diego Santos** | Pro wrestling | Steel folding chair (summoned) | Done: heavyweight model, slow heavy strikes, four real grapples (body slam, vertical suplex, spinebuster, bear hug), the chair summoned for the Chair Shot and the Fatality |
| **Nalin Soraya, The Eight Limbs** | Muay Thai | Reinforced forearm guards | Done: model, move set with guard-loaded elbows, Fatality |
| **Kato, The Phantom** | Ninjutsu | Kusarigama | Done: the kama in his fist, the chain and weight thrown out to two arms' length, Shadow Step dashes that slip attacks, the fastest and most fragile fighter, Chain Strangle, Phantom's Last Dance Fatality, his own voice, a ninja metal theme |
| **Vark, The Apex Predator** | Primal combat | Bone blades from his own body | Done: an alien hunter with a tail, blades that slide out of his forearms, claws, bites and all-fours movement, Hunter's Ambush (vanish, drop in behind) and a 1.25x bonus for rear hits, Savage Hurl and Predator's Feast, Predator's Dominion Fatality, a growl for a voice, an alien industrial theme |
| **AEGIS-09, The Machine** | Mechanical combat system | Integrated plasma blades | Done: a combat android, almost human at rest; independent plasma blades, hydraulic blows, System Override (a palette-glow power state with speed, damage and extra follow-ups, a vent and a recharge), Compression Slam and Piston Breaker, the dismembering Termination Protocol, a synthetic voice, a machine-metal theme |
| **Min-jae Park, The Last Lesson** | Taekwondo and Korean Gumdo | Hwando (Korean sword) | Done: model, kick-based move set with the sword drawn and sheathed in his moves, a parrying sword counter, Fatality |
| **Malachi, The Hollow** | Brutal pankration | Executioner's flail | Done: an undead executioner, the biggest frame; a flail on a swinging chain (its head trails, carries through and settles), armored heavy blows and a tough hide, grounded follow-ups on a fallen opponent, Grave Judgement (the floor shakes), Grave Lift and Pankration Hip Throw, The Execution, a funeral-doom theme |
| **The Sovereign, Emperor Beyond Reality** (boss) | Imperial dominion | The Scepter | Done: a regal model with a floating cape and a trident scepter; six specials (Rift Lance, Imperial Grasp, Fracture, Gravitational Edict, Sovereign Passage, Absolute Ruin), Absolute Dominion, three phases with their own music, Beyond the Fourth Wall, a portal entrance and exit, a destabilising defeat |

![models](preview/models.png)

## How it's drawn

Each fighter is a 3D skeleton (16 body joints, 2 toe joints and 4 more for hair, cloth or the weapon), held on
one plane and seen from the side. Poses are worked out when the game is built, at 30 per second, not on the
console.

**Models.** Jack and Vera are sculpted in `tools/sculpt.py`: convex polygon pieces in bone space, with painted-in
shading bands and an ink outline around every main shape. Fighters stand bladed, chest turned three-quarters to
the camera, like hand-drawn fighting-game characters. One 15-colour palette per fighter. Vera's pistol rides on
two of the extra joints and blends between the holster and her hand.

**Each frame:**
1. **The 65816** projects the joints and emits one display-list entry per part, sorted by depth, and picks a
   sprite box per fighter as tall as the pose needs: 64×96, 64×128 or 64×160 upright (a raised axe or chair),
   96×64 for knockdowns and sweeps.
2. **The Super FX** fills the polygons with ink borders straight into sprite tiles, each fighter in its own
   64-pixel strip of its OBJ-mode screen, with a fast path for the common boxes.
3. **The upload** goes to VRAM under a fixed letterbox: the last 24 lines of a fight are blanked (a V-IRQ at
   line 200), which with vblank gives room for two tall fighters (up to 10 KB). Only the block rows each pose
   reaches go up, and rows both fighters use go in one long DMA. The fighters fill all of OBJ name table 0 and
   the top of table 1; blood, sparks, shadows and the select cursors share the rest.

The 65816 builds frame N+1 while the Super FX draws frame N. Effects: blood sprays and splatter, blood pools,
muzzle flashes, motion trails, hit flashes, KO slow motion.

**Speed:** about 18 fps in a long fight on snes9x's cycle-accurate Super FX timing (Jack vs Jack 18.3,
Vera vs Jack 17.9), including Fatalities.

## Building

Requirements: cc65 (`ca65` / `ld65`) and Python 3 with Pillow.

```
./build.sh          # -> savage_dominion.sfc
```

### Tools

| File | Contents |
|---|---|
| `tools/fighters.py` | Roster, proportions, stances, move data, Fatality scripts, shared victim animations; writes `build/movelist.md` |
| `tools/anim_jack.py`, `tools/anim_vera.py` | Each finished fighter's animations and moves |
| `tools/sculpt.py` | Sculpted polygon models (Jack, Vera); `tools/model.py` renders `preview/models.png` |
| `tools/anatomy.py` | The older two-layer anatomy builder (its profile helpers are still used by the sculpted fighters) |
| `tools/gen_assets.py` | Stage, HUD, font, blood and muzzle sprites, palettes, maths tables |
| `tools/menu_art.py` | Title logo, title scenery and lineup, in-game move list screens |
| `tools/stage_pit.py` | The Pit |
| `tools/spc.py` | SPC700 assembler, the sound driver (5-voice music sequencer with patterns, instruments, drum kits, layers and fades; 3-voice stinger player; sound effects), synthesized samples, song compiler |
| `tools/music.py` | Music data and song notation: instruments, drum kit, and which track plays for each context, fighter and arena |
| `tools/songs.py` | The soundtrack (to `docs/soundtrack-spec.md`) |
| `tools/sound_bank.py` | The synthesized instrument bank (guitars, bass, drums, pad, choir, orchestra hit, pluck, bell, brass, reed, organ...) |
| `tools/midi_export.py` | Writes every song and stinger as a MIDI file |
| `tools/gsu.py` | Super FX assembler; `src/fx.gsu` is the renderer |
| `test/snesrun.py` | Headless snes9x (libretro) runner for input scripts, screenshots and frame stats |

### Sources (`src/`)

| File | Contents |
|---|---|
| `main.s` | Boot, hardware setup, HDMA, NMI, main loop |
| `render.s` | Camera, joint projection, depth sort, Super FX display lists, blood and effect sprites |
| `engine.s` | Fighting engine: states, hits, guard, juggles, throws, rounds, Fatalities, HUD, CPU |
| `menu.s` | Title, menus, records, options |
| `game.s` | Pads, palettes, animation pointers |
| `sound.s` | SPC upload and the audio manager: contexts to tracks, song uploads, layers, stingers |
| `fx.gsu` | Super FX polygon filler and effects |

## History

Savage Dominion started from the code of an earlier homebrew by the same author, a 3D arena fighter
(MIT License). Its engine, tools and sound driver were the starting point; its fighters, arena and art have been
replaced.

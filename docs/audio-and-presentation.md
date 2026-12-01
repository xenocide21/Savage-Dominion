# Soundtrack, Audio Manager, Match Statistics and Results Screen

Status: **audio manager built** (section 3a). Soundtrack, statistics and the results screen still to do.
They come before Diego, so he can use these systems as soon as he's built: his theme, his entrance stinger
and his match statistics.

## 1. Musical identity

Industrial heavy metal / dark thrash / cinematic metal. The goal is a lost 1995 arcade fighter with a far
more ambitious metal soundtrack than the hardware should be able to handle.

- Aggressive, fast drums with double-kick patterns.
- Heavy distorted rhythm guitars, palm-muted riffs.
- Strong melodic lead hooks: memorable melodies, not endless distortion.
- Dark synth pads and orchestral accents; deep, punchy bass.
- Occasional choir, metallic impacts and cinematic hits.

Every track should clearly belong to Savage Dominion, but each needs its own personality. Character themes
must be recognisable within 5-10 seconds. All music is original. Killer Instinct is a reference for energy,
layering and pacing only. No tracks are recreated, and no Arena Fighter FX music is kept.

Each song is composed in sections: intro, main riff, melodic hook, secondary section, heavy breakdown, return
to the main riff, and a loop-ready ending. Songs are composed and arranged on a PC first, then adapted to
the SPC700. They are never one long recording.

## 2. Soundtrack inventory

### Core

| Track | Purpose |
|---|---|
| Main Menu | Establishes the game's identity |
| Character Select | Aggressive, energetic selection music |
| Tournament Introduction | Short cinematic piece that opens a tournament run |
| Fight Results | Short quiet loop or transition between tournament fights |
| Final Boss | The Sovereign's fight (the boss arena may share it) |
| Victory Ending | After defeating the final boss |
| Defeat Ending / Game Over | After losing the tournament |
| Credits | Full-length closing composition |
| Character preview / showcase | Optional |

### Character themes (one per fighter)

In tournament mode the CPU opponent's theme plays automatically.

| Fighter | First direction (not final) |
|---|---|
| Jack Mercer | Dirty, swaggering thrash; brawling boxer energy |
| Luna Reyes | Dark, mysterious, melodic metal; capoeira rhythm |
| Bjorn Halvorsen | Heavy, pounding Viking metal |
| Akari Kenji | Precise, disciplined; Japanese melodic accents |
| Diego Santos | Aggressive metal with Latin influences, if they suit him |
| Nalin Soraya | Driving, percussive; Thai melodic accents |
| Kato | Fast, tense, stealthy |
| Vera Volkova | Cold, militaristic industrial metal |
| Vark | Predatory, alien, unsettling |
| AEGIS-09 | Electronic industrial metal, mechanical precision |
| Min-jae Park | Composed, building to explosive; Korean melodic accents |
| Malachi | Gothic, funereal, undead |

### Arena themes (one per arena, used in 1v1)

The environment shapes each theme. Examples: industrial facility (mechanical percussion, industrial metal),
ruined cathedral (gothic metal, choir), **underground fighting pit (thrash, aggressive percussion: The
Pit, the only arena so far)**, volcanic arena (dark cinematic metal), futuristic laboratory (electronic
industrial).

### Stingers and dynamic touches

| Situation | Treatment |
|---|---|
| Fighter introduction | Character-specific stinger (a short signature phrase) |
| Character victory pose | Character-specific victory stinger |
| Perfect victory | Short victory stinger |
| Final round | More aggressive variation / extra layer |
| Final 10 seconds, low health | Optional intensity layer |
| Game over | Defeat theme |

## 3. Audio manager

Game modes never choose songs directly. They report a **context**, and the audio manager turns it into a
track with data tables. Adding a fighter or an arena then means adding a table entry, not new logic.

```
GAME CONTEXT
  Main menu ............ menu theme
  Character select ..... select theme
  Tournament match ..... CPU opponent's character theme
  1v1 / practice match . arena theme
  Boss encounter ....... boss theme
  Results / endings .... their own tracks
        |
        v
AUDIO PLAYBACK ENGINE
  track selection, looping, transitions (fade / cut / stinger then song),
  volume (OPTIONS music level), priority (stingers duck or wait for the song)
```

- Per-fighter data, next to the fighter in `tools/fighters.py`: theme song, intro stinger, victory stinger.
- Per-arena data: arena theme.
- One entry point on the 65816 side, for example `audioContext(ctx, param)`, replaces the scattered
  `playSong` calls.
- Priorities: the song is the base; stingers and jingles play over it or briefly duck it; sound effects
  never cut the music.
- Transitions: fade out, cut on a beat, or stinger into the song; loop points are marked in the song data.

### 3a. As built

- **Driver** (`tools/spc.py`): voices 0-4 play the song, a 5-channel event sequencer (notes with
  durations, ties, rests, instruments, drum kits, volume, pan, transpose, pattern calls with repeats,
  loop jumps); voices 5-7 are shared by a 3-channel stinger player and the sound effects. 200 Hz timer,
  speed in ticks per row. A layer number per channel, a fade, ducking under stingers, the OPTIONS level.
- **Data** (`tools/music.py`): instruments (sample, ADSR, volume, tune, kit flag), the drum kit, songs,
  stingers, `CONTEXT_SONG`, `ARENA_THEME`, and the fighters' `music=dict(theme=, intro=, win=)` (on each
  `fighter()`, defaulting to placeholders). The compiler turns songs into bytecode; songs go into ROM
  (bank 19 on), stingers into the resident image.
- **Manager** (`src/sound.s`): `audioContext(CTX_*)` (menu, select, match = CPU's theme in the tournament
  / arena's theme otherwise, and the planned contexts), `musicPlay` (uploads the song only when the track
  changes), `musicStop` (fade or cut), `audioLayers`, `audioSting`, `audioIntro` / `audioWin` (a fighter's
  stingers), `audioLayerTick`. Every command waits for the driver's echo, so none are lost.
- **In the game now:** menu and select music; the match theme by mode; the tournament opponent's intro
  stinger at round 1; the winner's victory stinger as the song fades at match end; layers building through
  each fight (practice has everything on). The tunes themselves are the old Arena Fighter FX ones ported as
  placeholders, until the soundtrack replaces them.
- **ARAM:** driver about 1.4 KB, samples about 29 KB, stingers resident after them (all below $8000); the
  song buffer is $C000-$FDFF (15.5 KB per song). Echo is still off and has room for a buffer.

### Dynamic layers

Some tracks are written in layers: (1) drums and percussion, (2) bass, (3) rhythm guitars, (4) lead and
melody, (5) atmosphere and accents. The manager turns layers on as a fight heats up. For example, a round
opens on drums and bass, the guitars come in, and the final round gets the full arrangement. On the SPC700
this can be cheap: each layer is a voice or group of voices, and the driver keeps a per-song mute mask, so
there is no second copy of the music. This needs a budget check before committing to it.

## 4. SNES audio budget (to settle before composing)

- **Current state:** `tools/spc.py` is the Arena Fighter FX driver: a 4-channel music sequencer plus
  sound effects, with synthesized BRR samples (about 29 KB). The whole SPC image is about 32 KB of the
  SPC700's 64 KB. Three songs (fight, title, victory) are all being replaced.
- **Voices:** the S-DSP has 8. Today it's 4 for music and 4 for effects. Metal with drums, bass, two
  guitars and a lead likely needs 5-6 music voices, so the effects have to share a smaller pool with
  priorities.
- **Samples:** a shared instrument bank (kick, snare, toms, cymbals, palm-muted and open distorted guitar,
  bass, synth pad, choir "ah", orchestra hit, metal impact) is used by every song. Per-song extras are
  uploaded when the context changes (screen loads are already blanked, so there's time).
- **Song data:** sequenced, with loop points and section markers. Only the current song (plus
  stingers) needs to be in audio RAM.
- **Echo:** echo/reverb would help a lot ("cinematic"), but its buffer takes audio RAM (up to 30 KB).
  Size it deliberately.
- The ROM has plenty of space, so songs and samples can stay in ROM and be streamed into audio RAM per
  context.

## 5. Match statistics

A statistics record, filled in **during** the fight by the engine, so the results screen reads real data
instead of reconstructing it afterwards. Per player per match:

| Field | Notes |
|---|---|
| Fighter, opponent | fChar of each |
| Winner, rounds won | |
| Time elapsed | match total (tournament time already exists: `tTime`) |
| Damage dealt, damage received | from resolveHit |
| Attacks landed, attacks missed | a move whose hit windows all pass without connecting counts as a miss |
| Specials / weapon moves performed | move kind / MVF_BLADE / MVF_SHOT |
| Longest combo, combos (3+) | `tCombos` already counts these |
| Perfect rounds | a round won without taking damage |
| Fatality performed | |

Plus tournament totals (sums across the ladder) for the ending and the records table.

## 6. Tournament results screen

Shown between tournament fights instead of going back to character select.

- **Left: your last fight.** Your fighter and the opponent, winner, rounds, time, damage dealt and
  received, attacks landed and missed, specials, perfect rounds.
- **Right: next opponent.** The full-size 3D model (the select screen's preview technique), full name, and
  an optional entrance animation. No grid, no descriptions, no selection controls.
- **Bottom:** CONTINUE, and a small tournament progress indicator (fights won / to go, then the boss).
- **Music:** its own short track, or a quiet loop / transition.

Built on the select display: the same Super FX preview panel, BG3 text, and a different backdrop.

## 7. Development order

1. ~~Character select UI~~ (done, see `docs/character-select.md`; waiting on a play test and merge).
2. ~~Audio manager~~ (done, section 3a).
3. **Compose the soundtrack:** main menu, character select and a couple of character themes first, then
   the arena (The Pit) and the boss. A dedicated soundtrack specification (identity, per-track briefs,
   instrumentation, structure, SNES requirements) is written for this step.
4. **Diego Santos:** model, animations, attacks, select entry, theme and stingers, tournament integration.
   His chair appears out of thin air for chair moves and vanishes after, instead of being carried. This is
   the first hidden / summoned weapon. Vark and AEGIS-09 will use the same mechanism, with weapons that come
   out of their arms.
5. **Endings and credits:** victory ending, defeat ending, credits.
6. **Match statistics:** the structure above, filled in by the engine.
7. **Tournament results screen.**

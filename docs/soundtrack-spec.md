# Savage Dominion — Soundtrack Specification

Status: **first full pass composed** (`tools/songs.py`), waiting on listening notes. Instruments are in
`tools/sound_bank.py`, music data and notation in `tools/music.py`, the driver in `tools/spc.py`, the audio
manager in `src/sound.s` (see `docs/audio-and-presentation.md`). Every track can be played from
**OPTIONS → SOUND TEST**; `tools/midi_export.py` writes them all as MIDI files.

| # | Track | Tempo, key | Length |
|---|---|---|---|
| 1 | Main Menu | 150, E minor | 77 s loop |
| 2 | Character Select | 176, A minor | 44 s loop |
| 3 | The Pit (arena) | 176, E minor | 60 s loop |
| 4 | Diego Santos | 150, G Phrygian dominant | 70 s loop |
| 5 | Jack Mercer | 167 shuffle, E blues | 61 s loop |
| 6 | Vera Volkova | 143, D harmonic minor | 74 s loop |
| 7 | Luna Reyes | 136, D Phrygian dominant | 77 s loop |
| 8 | Nalin Soraya | 158, B minor | 67 s loop |
| 9 | Min-jae Park | 143, A minor (gugak pentatonic) | 74 s loop |
| 10 | The Sovereign, phase II (the boss metal theme) | 143, E Phrygian | 74 s loop |
| 11 | Tournament Introduction | 120 → 167, D minor | 14 s |
| 12 | Fight Results | 100, C minor | 38 s loop |
| 13 | Victory Ending | 120 → 150, E major | 58 s |
| 14 | Defeat Ending | 90, E minor | 21 s |
| 15 | Credits (medley) | each theme's own | 2 min |
| 16 | The Caldera (arena) | 100, D harmonic minor | 77 s loop |
| 17 | Bjorn Halvorsen | 136, A minor with the Dorian sixth | 56 s loop |
| 18 | Akari Kenji | 143, D in-scale (D Eb G A Bb) | 54 s loop |
| 19 | The Cathedral (arena) | 120, C harmonic minor | 64 s loop |
| 20 | Kato | 150, A in-scale (A Bb D E F) | 51 s loop |
| 21 | Vark | 158, E phrygian dominant | 49 s loop |
| 22 | The Laboratory (arena) | 130, D minor | 59 s loop |
| 23 | The Foundry (arena) | 111, C# minor (flat second) | 69 s loop |
| 24 | The Rooftop (arena) | 143, F minor | 54 s loop |
| 25 | AEGIS-09 | 136, B minor (flat second) | 56 s loop |
| 26 | Malachi | 100 (half time), D phrygian | 77 s loop |
| 27 | The Sovereign, phase I (The Emperor) | 115, D harmonic minor | about 70 s loop |
| 28 | The Sovereign, phase III (Beyond Reality) | 170, D harmonic minor | about 45 s loop |
| 29 | The Graveyard (arena) | 160, G minor | about 55 s loop |

Stingers: intro and victory for Diego, Jack, Vera, Luna, Nalin, Min-jae, Bjorn, Akari, Kato, Vark, AEGIS-09, Malachi and The Sovereign; perfect, final round, game over.
Still to write: the boss arena's theme. The Graveyard and The Sovereign's themes aren't in the credits medley, which is at its size limit. The credits run about 2 minutes, not 3; they grow as more themes are written.

## 1. Identity

**A lost 1995 arcade fighter with a far more ambitious metal soundtrack than the hardware should allow.**

- Industrial heavy metal, dark thrash, cinematic metal.
- Fast, aggressive drums: double-kick runs, snare on 2 and 4 or blast beats for the fastest tracks.
- Palm-muted, distorted rhythm guitar riffs; open power chords for the big moments.
- A strong **melodic lead hook** in every track. Melody first: a track is never just distortion.
- Deep, punchy picked bass, locked to the kick.
- Dark synth pads, choir, orchestra hits and metallic impacts as accents, not wallpaper.
- All original. Killer Instinct and other 90s fighters are references for energy, layering and pacing
  only; no melody, riff or progression is borrowed.

### The Dominion motif

One four-note motif ties the whole soundtrack together: **E – F – B – A** (a rising minor second, a tritone
leap, a falling step). It's dark and unresolved, with a tritone in the middle.

- The main menu states it plainly.
- The final boss turns it into his riff.
- The credits resolve it at last.
- Other tracks quote it once at most, as a fill, a breakdown accent or a choir hit, so it means "Savage
  Dominion" without making every track sound alike.

## 2. The sound chip and the rules it sets

**Voices.** The song has 5 voices. Stingers and sound effects share the other 3. Standard voice roles:

| Voice | Role | Layer |
|---|---|---|
| 0 | Drums: kick, snare, toms (one kit voice, so one hit at a time) | 0 |
| 1 | Bass guitar | 0 |
| 2 | Rhythm guitar: chugs and power chords | 1 |
| 3 | Lead: guitar, or a synth or choir lead | 2 |
| 4 | Colour: cymbals and hats, a second guitar, pad, choir, orchestra hits, arpeggio | 3, or 0 when it is cymbals |

**Layers.** In a fight the song builds. Round intro: layer 0. "FIGHT!": + layer 1. After 15 seconds, below
two-thirds health or from round 2: + layer 2. Match point, the last 10 seconds or low health: + layer 3.
**Every fight theme must sound complete on drums and bass alone** for the first seconds, sound like a full
band once the rhythm guitar joins, and save its hook for the lead.

**Time grid.** One row is a 16th note (a triplet 8th for shuffle tracks). Tempo is 200 ÷ speed rows per
second, so 16th-row tempos are 3000 ÷ speed BPM (triplet rows: 4000 ÷ speed):

| Speed | BPM | | Speed | BPM | | Speed | BPM |
|---|---|---|---|---|---|---|---|
| 16 | 188 | | 20 | 150 | | 25 | 120 |
| 17 | 176 | | 21 | 143 | | 28 | 107 |
| 18 | 167 | | 22 | 136 | | 30 | 100 |
| 19 | 158 | | 23 | 130 | | 33 | 91 |

**Size.** A song must compile to **8 KB or less** (it is uploaded when the track changes). Repeated riffs are
written once as patterns and called. Each theme runs 60–90 seconds before its loop.

**Structure.** Every looping track: **intro** (played once) → **main riff** → **melodic hook** → **second
section** → **heavy breakdown** → **main riff returns** → **loop-ready ending**, which leads back into the
main riff (the loop point sits after the intro). Short pieces (stingers, the tournament intro, endings) don't
loop.

**Recognisable in 5 seconds.** Every character theme opens with its own signature: a rhythm, a scale or an
instrument nobody else uses.

## 3. Instrument bank

All samples are synthesized in `tools/spc.py`, as the current sounds are: distortion by waveshaping
detuned saws through a cabinet-style filter, drums by modelled noise and sine bursts. No sampled recordings
from elsewhere.

| Instrument | Use | Notes | Budget |
|---|---|---|---|
| Rhythm guitar, power chord | open chords, sustained | root, 5th, octave; looped | 2.0 KB |
| Rhythm guitar, palm-muted chug | 16th chugs, gallops | short one-shot | 1.4 KB |
| Lead guitar | melodies, solos | single note, looped sustain, bright | 1.5 KB |
| Bass guitar | picked bass | punchy attack, looped body | 1.5 KB |
| Kick | double-kick | click on top of the thump | 1.2 KB |
| Snare | backbeat | tight crack | 1.4 KB |
| Tom | fills, war drums (Bjorn, Nalin) | pitched across 3–4 toms | 1.2 KB |
| Crash | accents | noise tail looped down to save room | 2.5 KB |
| China | thrash accents | short, trashy | 1.2 KB |
| Hat (closed and open) | time keeping | | 0.8 KB |
| Synth pad | atmosphere | looped saw ensemble | 1.0 KB |
| Choir "ah" | gothic, boss, Bjorn, Malachi | looped formant | 1.5 KB |
| Orchestra hit | stabs, stingers | | 2.0 KB |
| Metal impact | industrial hits (Vera, AEGIS-09) | can share the sword clang effect | 0 |
| Pluck | koto/gayageum colour (Akari, Min-jae) | short decay | 0.8 KB |
| Synth arpeggio | AEGIS-09, the menu | square or pulse wave, tiny loop | 0.1 KB |
| Bell | Malachi, the ring bell for Jack | inharmonic, long decay | 1.5 KB |
| **Total** | | | **about 22 KB** |

### Audio RAM budget (64 KB)

| Area | Size |
|---|---|
| Driver, tables, stack | 3.5 KB |
| Sound effects (re-made at a lower rate: the gong and splash are 11 KB today) | about 20 KB |
| Instrument bank | about 22 KB |
| Stingers (resident) | about 2.5 KB |
| Song buffer (one song) | 8 KB |
| Echo buffer (reverb; 48 ms) | 6 KB |
| **Total** | **about 62 KB** |

### Driver features the soundtrack needs

All added: vibrato with a delay, pitch slides and bends (on a new note or a held one), accents, echo on or off
per channel (48 ms, a gentle low-pass, light feedback; each song sets its echo level), tempo changes within a
song, and fade-ins.

## 4. Track briefs

Each brief gives the purpose, tempo, key, signature, layers and form. Bars are 4/4 unless noted. Lengths are
for the first time through, before the loop.

### Core

**Main Menu — "Savage Dominion"** · 150 BPM · E minor · loops · about 70 s
- The identity piece. A slow synth and choir swell states the Dominion motif.
- The band crashes in on the motif as a palm-muted riff.
- Lead hook: the motif extended into a full 8-bar melody.
- Breakdown with orchestra hits on the tritone.
- Played as a song (no layers; everything on).

**Character Select** · 176 BPM · A minor · loops · about 40 s
- Aggressive, restless, built to be heard on repeat: a 2-bar galloping riff, double kick throughout.
- A short lead call-and-response.
- No long intro: it starts at full energy.

**Tournament Introduction** · 120 BPM, then 167 · D minor · about 10 s, no loop
- Cinematic: choir and pad rise, three orchestra hits, a drum roll.
- One bar of full band, then it hands over to the fight.

**Fight Results** · 100 BPM · relative major of the last theme, or C minor · loops · about 20 s
- Quiet: clean guitar arpeggio on the colour voice, bass, pad.
- No distortion and no drums until a soft ride on the second pass.
- Lets the player read the stats.

**Final Boss — The Sovereign** · 143 BPM, with a half-time phase · E Phrygian (the motif's own colour)
- The motif as a crushing low riff.
- Choir and orchestra hits on every phrase end.
- As built, his music follows his three phases with three tracks: phase I a processional in D harmonic
  minor (organ, choir, industrial hits, a cold fanfare: `sovereign`), phase II the full metal boss theme
  (`boss`), phase III an overwhelming metal onslaught (`sovereign3`: blast beats, tremolo guitars, the choir
  at full voice, his fanfare shrieked an octave up).  Once phase III has begun the onslaught never lets up
  for the rest of the match.

**Victory Ending** · 120, building to 150 BPM · E major (the motif rewritten in major: E – F# – B – A,
resolving home) · about 60 s, no loop
- Triumphant; the main menu hook in major, then a big final chord.

**Defeat Ending / Game Over** · 90 BPM · E minor · about 15 s, no loop
- The motif slowed down on pad and choir; one last low power chord.

**Credits** · 150 BPM · E minor to E major · about 3 minutes, no loop
- A medley: the menu theme, then each character's hook for 8 bars in roster order, then the motif
  resolved, the full band, the end.

### Character themes

(Tournament: the opponent's theme plays. Each needs its intro and victory stingers too: see the stingers
section.)

| Fighter | Tempo | Key and scale | Signature (heard in the first 5 s) | Feel |
|---|---|---|---|---|
| **Jack Mercer** | 167, triplet shuffle (rows = triplet 8ths: speed 24) | E minor pentatonic, blues 5th | ring-bell hit, then a swinging chug | bar-room brawl, dirty swagger, a bluesy bending lead |
| **Luna Reyes** | 136 | D Phrygian dominant | berimbau-like 3-3-2 rhythm on muted guitar | dark, mysterious, hypnotic; a sliding lead, building to a frenzy |
| **Bjorn Halvorsen** | 100 (half-time; double-time breakdown) | C# minor | war-drum toms and a choir chant | huge and slow, a battle march; unison guitar and choir hook |
| **Akari Kenji** | 158 | A minor with the in scale (A B C E F) | pluck phrase, then staccato riffs | precise, disciplined, sharp stops; every hit lands |
| **Diego Santos** | 150 | G Phrygian dominant (Spanish) | brass-like orchestra stabs | arena wrestling energy with Latin metal: tom grooves, a trumpet-like lead, a crowd-chant riff |
| **Nalin Soraya** | 158 | B minor with a Thai pentatonic lead | driving tom groove, a reedy lead | relentless pressure: knees, elbows, no let-up |
| **Kato** | 188 | F# minor, hirajoshi | tremolo-picked riff out of silence | fast, tense, stealthy; sudden stops, blast-beat bursts |
| **Vera Volkova** | 143 | D harmonic minor | mechanical marching snare and a metal impact | cold, militaristic industrial; a stern, anthem-like lead |
| **Vark** | 120, in 7/8 | B♭ Locrian, tritones | dissonant pitch-bent synth growl | predatory, alien, unsettling; lurching riffs |
| **AEGIS-09** | 136 | B minor (flat second) | a bell arpeggio in threes against the bar, staccato sixteenth bass, stop-start chugs locked to the kick | cold, precise machine metal; a clean high lead with almost no vibrato; the override section in double time (built) |
| **Min-jae Park** | 143 | A minor, Korean pentatonic (gugak) | calm pluck phrase on its own | composed at first, building to explosive; the lead enters like a drawn sword |
| **Malachi** | 100, half time | D phrygian | a death knell tolling over an organ; riffs that land like the flail - a crushing chord, a long ring, a slow drag down a semitone | funeral doom: a chanted choir, a slow wide-vibrato dirge on lead, a near-silent "scaffold" section (knell, heartbeat kick, the chain dragging on toms), then a gallop under the riff (built) |

### Arena themes

Used in 1v1 and practice.

**The Pit** (the only arena built so far) · 176 BPM · E minor
- Underground thrash: a fast street-fight riff, crowd-chant gang vocals implied by the choir, china-heavy
  drums.
- The rawest track in the game.

**Akari Kenji** · 143 BPM · D in-scale (D Eb G A Bb), the miyako-bushi colour · exact, staccato metal.  Taiko
and a shakuhachi call (the reed); a clipped riff with koto (the pluck) arpeggios over it; the hook on lead guitar
over i - bII - i - bII - iv - bVI - V - i; the kata, half time, a koto run over the choir; the riff again with the
call over it.  Intro stinger: the call over taiko.  Victory: a rising lead figure to a held high D.

**Kato** · 150 BPM · A in-scale (A Bb D E F) · ninja industrial.  A reed call bending over a low drone and ticking
hats; a skittering palm-muted riff with the koto pluck answering; the theme on lead over i - bII - iv - v; a
near-silent breakdown (only the reed, a bell and circling toms: the phantom in the room); the riff over blast
beats with a lead running the scale down.  Intro stinger: the reed call over a koto run.  Victory: a lead figure
up to a held high E.

**Vark** · 158 BPM · E phrygian dominant (E F G# A B C D) · alien industrial.  A pulse in the dark: toms, a far
choir and a bent reed over a low E; the machine (a stop-start chug riff with a tritone stab, the bell clanking on
the offbeats); the hunt, the lead snarling over E - F - G# - F; a breakdown of breath, pulse and the bell; then a
frenzy of blast beats with the lead tearing up and down the scale.  Intro stinger: the reed over a chug and a
tom run.  Victory: a lead figure up to a held B.

**Bjorn Halvorsen** · 136 BPM · A minor with the Dorian sixth (F#) · Viking melodic death metal.  A war
horn (low brass, A up to E) over war drums; a galloping riff under orchestra "hey" hits; the hook, a battle
hymn on lead guitar over i - VII - VI - VII; the shield wall, half time with the choir chanting over
orchestra hits; the riff again with the horn over it.  Intro stinger: the horn call.  Victory: the hymn's
opening phrase up to a held high E.

**The Caldera** · 100 BPM · D harmonic minor
- Cinematic doom over a lava sea: war drums and the choir's Dominion motif (D - Eb - A - G), a slow crushing
  riff, the theme over i - VI - VII - V, a tom-and-orchestra breakdown, the riff again over double kick.

**The Cathedral** · 120 BPM · C harmonic minor
- Gothic metal in a ruined nave: the choir sings the Dominion motif (C - Db - G - F) over the organ; a
  galloping riff with an organ toccata over its second half; the theme on lead guitar over i - VI - III - VII;
  a half-time breakdown where the organ takes the motif and bells toll; the riff over double kick with a
  lead through the harmonic minor.

**The Laboratory** · 130 BPM · D minor
- Electronic industrial in a sealed research lab: a plucked arpeggio cycling like a sequencer, then a
  sixteenth-note bass pulse; a stop-start chug riff over four-on-the-floor kicks; a cold high lead over
  i - VI - iv - V; a power-down breakdown (a heartbeat kick, a bell pinging like a monitor, the choir in the
  dark); then everything slams back over double kick with the sequencer and the lead together.

**The Foundry** · 111 BPM · C# minor with the flat second
- Mechanical industrial metal in a steelworks: toms and kicks hammering like a press, anvil clangs (the bell,
  low) on the off-beats, a grinding half-time riff; the lead hot and wide over i - bII - VI - V; a breakdown
  where only the press and the anvils keep time under the choir; the riff again over double kick.

**The Rooftop** · 143 BPM · F minor
- Synthwave metal over a neon city: a bright plucked arpeggio and a pad, a driving eighth-note bass, the riff
  palm-muted on the off-beats; the lead soaring over i - VI - III - VII; a breakdown of only the arpeggio, a
  heartbeat and the bell; the riff over double kick with the lead an octave up.

Future arenas get the same brief format when they are designed.

### Stingers

(Resident; 3 voices; they play over the ducked song.)

| Stinger | Length | Content |
|---|---|---|
| Character intro (x12) | 1.5–2 s | the first phrase of that fighter's theme hook, on its signature sound |
| Character victory (x12) | 2–3 s | the hook resolved, ending on a held chord |
| Perfect victory | 2 s | the Dominion motif in major, bright |
| Final round | 1 s | orchestra hit, snare roll |
| Game over | 2 s | the motif, falling, low |

## 5. How each track is made and reviewed

1. Written as data in `tools/music.py`, using patterns, with the voice roles and layers above.
2. Checked by the build: size of 8 KB or less, voice roles, a loop point after the intro.
3. **Delivered for review** as a WAV recorded from the emulator (the real sound chip, so it sounds exactly
   as in the game), plus a MIDI export of the same data so it can be opened in any music program. Fight
   themes come with a second WAV of the layers building.
4. Approved, then wired in. A fighter's track is one line in its `music=dict(...)`.

## 6. Order of work

1. Driver features (section 3) and the instrument bank, reviewed as a short demo of every instrument.
2. **Main Menu** (establishes the identity and the motif).
3. **Character Select** and **The Pit**.
4. **Diego Santos's** theme and stingers (ready for his build), then the five finished fighters: Jack,
   Vera, Luna, Nalin, Min-jae.
5. Final Boss, Tournament Introduction, Fight Results.
6. Endings and credits (with the endings work).
7. The remaining six themes as those fighters are built.

## 7. Open decisions

- **Echo.** 48 ms of reverb (6 KB) is the recommendation; it adds a lot of "cinematic" for its size.
- **Sound effects.** Re-make them at a lower rate to free about 7 KB (the gong and splash are the big
  ones), so there's room for the instruments.
- **The motif.** E – F – B – A is a proposal, to be changed before the menu theme is written.

# Character Select Screen

Status: **built** (branch `character-select`). See `preview/select_screen.png` and `preview/arena_select.png`.

## As built

- **Display:** a select-only layout on the fight display: BG2 backdrop (red player 1 panel, blue player 2
  panel, matching the fight HUD; spotlight and floor disc behind each fighter; dark band behind the text),
  BG1 the 6 × 2 portrait grid, BG3 text, OBJ the two fighters and the cursor frames. Art from
  `tools/select_art.py`; code in `src/select.s`.
- **Previews:** the real Super FX models, idle animation, weapon in its resting place, raised and spaced into
  the panels (no second model, no new renderer). Locking in plays the victory pose. A fighter's palette is
  uploaded with the first frame drawn for it, so a switch never flashes the old frame in new colours.
- **Portraits:** 24 × 24 headshots rendered from each model in its own palette (4× supersampled, majority
  vote, outline), packed into BG palettes 1-5; new fighters get theirs automatically.
- **Data:** `fighter(info=...)` in `tools/fighters.py` (full name, origin, style, weapon, bio) for built
  fighters, `PLANNED` for the seven still to build, `SELECT_GRID` for the order. Bios are wrapped at build
  time (15 characters, 3 lines, checked).
- **Unbuilt fighters:** shown as locked silhouettes with their full info and "COMING SOON" in the panel;
  they can be browsed but not picked.
- **Input:** one step per press (no repeat), wrapping grid, A / X / Y / START lock, B cancels until both are
  in (B before locking: player 1 back to the menu; practice dummy back to your own pick).
- **Modes:** tournament = player 1 cursor plus the CPU's pick (`oppChar`), then straight into the fight in a
  random arena; practice = your pick, then the same pad picks the dummy, then arena select; 2 player = both
  pads at once, then arena select. After a 2 player or practice match you return here with the last picks.
- **Arena select:** the old select view (both fighters idle in the arena), left / right through the arenas
  (`NARENA` from `tools/gen_assets.py STAGES`: The Pit, The Caldera; switching reloads the backdrop), A fights, B returns to the grid.
- **Fix on the way:** after a screen load the game no longer replays stale pad samples (one press could
  run through title, menu and select).

## Still open

- Turntable / presentation rotation of the previews (the cut-out models only look right side-on).
- Boss arena for the tournament's last fight: done (THE THRONE OF ETERNITY, a hidden arena; src/throne.s).
- About 8 frames between a cursor move and the new model appearing (the Super FX frame latency).

## Original specification


Replaces the current fighter grid with an arcade-style select screen (Killer Instinct / Mortal Kombat
inspired). It is built from the game's real polygon models and SNES graphics, not a separate mockup.

## Layout (from the design sketch)

The sketch is a placeholder: the real screen uses the game's Super FX models and SNES backgrounds, scaled to
the native resolution.

- **Top bar:** `SELECT YOUR FIGHTER` centred. A `PLAYER 1` tag at the left and a `PLAYER 2` tag at the right,
  each in that player's colour.
- **Two preview panels, side by side:** one per player, each holding the large character preview, the full
  name, and the style line (for example `Taekwondo / Gumdo`) with a short bio underneath.
  - Each panel is tinted in its player's colour.
  - The panel updates as that player's cursor moves.
- **Divider**, then `CHOOSE YOUR FIGHTER`.
- **Portrait grid:** 6 columns by 2 rows, showing all 12 fighters as headshot tiles. Each tile has a small
  label (for example `JM`, `LR`, `BH`, `AK`, `DS`, `NS`, `KA`, `VV`, `VK`, `AE`, `MP`, `MA`) in the sketch;
  the real tiles show headshots.
- **Status line** under the grid: `P1: SELECTED` at the left, `P2: SELECTED` at the right. This is the ready
  indicator for each player.
- **Footer panel:** `ARENA SELECTION`, with the line `Choose arena after both fighters are locked in`.

## Flow

1. Both players browse the grid at the same time. Each cursor is independent.
2. Each player locks in separately. Locking in one does not lock the other.
3. A locked-in player can cancel and change their choice until both players have confirmed.
4. When both are locked in, the game moves to **arena selection**. The existing arena screen is reused.
5. The match begins.

### Arena rules

- Normal modes: the players choose the arena from the existing arena screen, under the current mode rules.
- **Tournament mode:** the arena is random, as it is now. The **final boss fight always takes place on the
  boss arena.**

## Requirements

### Screen and presentation

- Large previews use the actual playable models and their idle animations. Do not build separate
  selection-only models.
- Each preview shows the signature weapon in its resting position, with the game's lighting and shading.
- Optional: a subtle automatic turntable or presentation motion, if performance allows.
- The preview updates immediately when the selection changes.
- Portraits are consistent in size and border, and are recognisable at native SNES resolution.
- Do not use initials, generic symbols or placeholder art in the finished screen. The sketch's initials are
  placeholders only.
- Portraits must show the face and head/shoulders. Reuse existing model or character artwork where possible.

### Character information

Every fighter needs complete data:

- Full display name. Never an abbreviation or a first name alone.
- Nationality or origin, where it applies.
- Fighting style.
- Signature weapon.
- Short biography, one or two sentences.

This comes from the shared character data, not from hardcoded interface text.

### Two-player rules

- Each player has independent selection state. One player's cursor never moves the other's.
- Each player's preview and information panel update independently.
- Both players may highlight the same fighter. Duplicate-fighter rules follow the existing game rules.
- Each controller uses the existing input assignments. Do not assume both players share one input source.
- Held directions must not repeat cursor moves unless the existing input system already handles repeat.
- Confirm and cancel use the existing button mapping, unless there is a strong technical reason to change it.
- Grid wraparound is consistent and intentional.

### Single-player

- The second panel shows the CPU opponent, chosen by the existing mode and opponent logic.
- The player does not operate a second cursor.
- The CPU fighter shows the same information and preview.
- Existing restrictions and campaign progression stay as they are.

### Character data

- Create or extend the shared character table. Do not add a second set of definitions for the select screen.
- Per fighter: unique ID, display name, portrait reference, model reference, idle animation reference, style,
  signature weapon, biography, and any existing unlock or availability state.
- The unplayable final boss, **The Sovereign**, does not appear in the grid unless the game design adds an
  explicit unlock.

Roster (12 playable):

1. Jack Mercer
2. Luna Reyes
3. Bjorn Halvorsen
4. Akari Kenji
5. Diego Santos
6. Nalin Soraya
7. Kato
8. Vera Volkova
9. Vark
10. AEGIS-09
11. Min-jae Park
12. Malachi

### Idle animations

Each fighter uses its own idle, built from the existing animation system (no new animation engine).

| Fighter | Idle |
| --- | --- |
| Jack Mercer | Boxing stance, subtle footwork, hands raised |
| Luna Reyes | Relaxed capoeira, rhythmic sway |
| Bjorn Halvorsen | Heavy, imposing stance |
| Akari Kenji | Disciplined martial-arts stance |
| Diego Santos | Confident wrestler's posture |
| Nalin Soraya | Muay Thai guard, subtle movement |
| Kato | Controlled ninja stance |
| Vera Volkova | Disciplined tactical combat stance |
| Vark | Predatory, unsettling organic movement |
| AEGIS-09 | Precise mechanical idle |
| Min-jae Park | Calm taekwondo stance, balanced, sword properly positioned |
| Malachi | Slow, unsettling undead movement |

## Technical notes

- Check before coding: VRAM, WRAM and Super FX RAM use, model storage, sprite and tile allocation, palette
  limits, render cost per frame, animation memory, and ROM size. The ROM bank layout is already tight (BANK14
  overflowed once while adding samples).
- Two large Super FX models on screen at once may be too heavy. Options to test first:
  - Render one large model at a time and swap it when the cursor moves.
  - Cache the highlighted models, and release them when the highlight changes.
  - Use a lower-cost preview render for the inactive panel.
- Portraits should be efficient SNES tiles or sprites, generated from the models if no artwork exists.
- The select screen may use its own rendering state. Do not slow down combat to improve it.

## Implementation phases

1. Screen layout and independent player selection state.
2. Portrait grid and selection indicators.
3. Large 3D previews using the playable models.
4. Character information from the shared data.
5. Simultaneous navigation and independent confirmation.
6. Single-player CPU panel.
7. Hand-off to the existing arena selection.
8. Test every mode and all 12 fighters.

Before coding, inspect and document the current selection state, input handling, character data, model
loading, portrait assets, arena logic, and memory budget.

## Acceptance criteria

The work is not complete until all of the following are verified on the running game (a successful build is
not enough):

- All 12 fighters have recognisable headshot portraits.
- Each fighter shows its full name, style, signature weapon, and biography.
- Large previews use the real playable models, with their idle animations.
- The two players browse, lock in and cancel independently.
- Single-player modes show the CPU selection correctly.
- Arena selection still works. Tournament arenas are random, and the final boss fight is on the boss arena.
- All game modes still work, and no existing character or gameplay feature is broken.
- The game builds and runs. Memory and rendering stay within hardware limits.

## Goal

The result should feel like a proper arcade fighting-game select screen: each fighter has a clear identity,
and choosing a fighter is part of the fun.

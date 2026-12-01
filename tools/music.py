#!/usr/bin/env python3
"""Savage Dominion's music data: instruments, the drum kit, songs, stingers, and which
track goes with which game context, fighter and arena (compiled by tools/spc.py).

Everything here is DATA for the audio manager: a new fighter or arena is a table entry.
The songs below are PLACEHOLDERS (the old Arena Fighter FX tunes, ported to the new
sequencer) until the original soundtrack is written: docs/audio-and-presentation.md.

Instruments (up to 32): name -> (sample, ADSR1, ADSR2, volume 0-127, tune in semitones,
kit).  A kit instrument plays the kit table: the note number picks the drum.
Channel layers: 0 always on; 1-3 come in as the fight builds (see src/audio.s).
"""
import spc
from spc import Chan, nn

INSTRUMENTS = [
    ("bass", "saw", 0xDF, 0x70, 58, 0, False),
    ("lead", "square", 0xCE, 0xB0, 40, 0, False),
    ("kit", None, 0x00, 0x00, 127, 0, True),
    ("arp", "tri", 0xDF, 0x60, 30, 0, False),
]
I = {n[0]: i for i, n in enumerate(INSTRUMENTS)}
# drum kit: note -> (sample, pitch, volume)
KIT = {1: ("kick", 0x0800, 60), 2: ("snare", 0x0800, 60), 3: ("hat", 0x0800, 60)}
KICK, SNARE, HAT = 1, 2, 3

# ------------------------------------------------------------------ placeholder songs
def from_rows(rows, col, ch):
    """old 4-column row data (16th rows; note numbers, $80 key off, 0 nothing) -> channel events"""
    evs = [(i, r[col]) for i, r in enumerate(rows) if r[col]]
    if not evs: ch.rest(len(rows)); return ch
    if evs[0][0] > 0: ch.rest(evs[0][0])
    for j, (i, v) in enumerate(evs):
        d = (evs[j + 1][0] if j + 1 < len(evs) else len(rows)) - i
        if v == 0x80: ch.rest(d)
        else: ch.n(v, d)
    return ch

def old_fight_rows():
    rows = []
    prog = ["A", "F", "G", "E"]
    lead = [[(0, "E5"), (3, "D5"), (6, "C5"), (8, "D5"), (10, "E5"), (12, "A4"), (15, 0)],
            [(0, "F5"), (3, "E5"), (6, "C5"), (8, "A4"), (12, "C5"), (14, "D5")],
            [(0, "D5"), (3, "B4"), (6, "G4"), (8, "B4"), (10, "D5"), (12, "G5"), (15, 0)],
            [(0, "E5"), (2, "B4"), (4, "G#4"), (6, "B4"), (8, "E5"), (10, "G#5"), (12, "B5"), (14, 0)]]
    lead2 = [[(0, "A5"), (2, "G5"), (4, "E5"), (6, "G5"), (8, "A5"), (11, "C6"), (14, "B5")],
             [(0, "A5"), (4, "F5"), (6, "A5"), (8, "C6"), (12, "A5"), (14, "F5")],
             [(0, "G5"), (2, "D5"), (4, "B4"), (6, "D5"), (8, "G5"), (12, "B5"), (14, "D6")],
             [(0, "B5"), (4, "G#5"), (8, "E5"), (12, "B4"), (15, 0)]]
    for part in range(4):
        L = lead if part % 2 == 0 else lead2
        for bar in range(4):
            root = prog[bar]
            for st in range(16):
                r = [0, 0, 0, 0]
                if st % 2 == 0: r[0] = nn(root + "2") + (12 if st in (6, 14) else 0)
                for s, note in L[bar]:
                    if s == st and not (part == 0 and bar < 2): r[1] = 0x80 if note == 0 else nn(note)
                if st in (0, 6, 8, 11) or (part == 3 and bar == 3 and st in (12, 13, 14, 15)): r[2] = KICK
                elif st in (4, 12): r[2] = SNARE
                elif st % 2 == 0: r[2] = HAT
                if part == 3 and bar == 3 and st >= 12: r[2] = SNARE
                chord = {"A": ["A3", "C4", "E4"], "F": ["F3", "A3", "C4"], "G": ["G3", "B3", "D4"], "E": ["E3", "G3", "B3"]}[root]
                if part >= 1 and st % 4 == 2: r[3] = nn(chord[(st // 4) % 3])
                rows.append(r)
    return rows

def old_title_rows():
    rows = []
    prog = [("A", ["A3", "C4", "E4"]), ("F", ["F3", "A3", "C4"]), ("C", ["C4", "E4", "G4"]), ("G", ["G3", "B3", "D4"])]
    for rep in range(2):
        for root, ch in prog:
            for st in range(16):
                r = [0, 0, 0, 0]
                if st == 0: r[0] = nn(root + "2")
                if st == 8: r[0] = nn(root + "2") + 7 if root != "A" else nn("E2")
                arp = ch + [ch[1]]
                if st % 2 == 0: r[3] = nn(arp[(st // 2) % 4])
                if rep == 1:
                    if st in (0, 8): r[2] = KICK
                    elif st == 12: r[2] = SNARE
                    elif st % 4 == 2: r[2] = HAT
                rows.append(r)
    return rows

def song4(rows, speed, layers=(0, 0, 0, 0), pans=(8, 8, 8, 8)):
    insts = [I["bass"], I["lead"], I["kit"], I["arp"]]
    return dict(speed=speed, ch=[from_rows(rows, c, Chan(insts[c], pan=pans[c], layer=layers[c])) for c in range(4)])

SONGS = {
    # the old fight theme: drums and bass always, the arpeggio (layer 1) and lead (layer 2) build up
    "placeholder_fight": song4(old_fight_rows(), 12, layers=(0, 2, 0, 1), pans=(8, 6, 8, 11)),
    "placeholder_title": song4(old_title_rows(), 18, pans=(8, 8, 8, 10)),
}

# ------------------------------------------------------------------ stingers (resident, 3 channels)
def win_stinger():
    lead, bass, drums = Chan(I["lead"]), Chan(I["bass"]), Chan(I["kit"])
    for note, ln in [("A4", 2), ("C5", 2), ("E5", 2), ("A5", 6), ("G5", 2), ("A5", 10)]:
        lead.n(note, ln); bass.n("A2", ln); drums.k(KICK, ln)
    return dict(speed=14, ch=[lead, bass, drums])

def intro_stinger():
    lead, bass, drums = Chan(I["lead"]), Chan(I["bass"]), Chan(I["kit"])
    for note, ln in [("E4", 2), ("G4", 2), ("A4", 2), ("E5", 6)]:
        lead.n(note, ln); bass.n("E2", ln); drums.k(KICK if ln < 6 else SNARE, ln)
    return dict(speed=12, ch=[lead, bass, drums])

STINGERS = {"placeholder_win": win_stinger(), "placeholder_intro": intro_stinger()}

# ------------------------------------------------------------------ what plays where
# fixed contexts (the match context is worked out at run time: the tournament plays the CPU
# opponent's theme, 1v1 and practice the arena's, the final bout the boss theme)
CONTEXTS = ["MENU", "SELECT", "MATCH", "TOURN_INTRO", "RESULTS", "BOSS", "END_WIN", "END_LOSE", "CREDITS"]
CONTEXT_SONG = {"MENU": "placeholder_title", "SELECT": "placeholder_title", "TOURN_INTRO": "placeholder_title",
                "RESULTS": "placeholder_title", "BOSS": "placeholder_fight", "END_WIN": "placeholder_title",
                "END_LOSE": "placeholder_title", "CREDITS": "placeholder_title"}
# arenas, in the order of src/select.s arenaNames
ARENA_THEME = ["placeholder_fight"]                  # THE PIT
# a fighter's music: fighter(music=dict(theme=, intro=, win=)) in tools/fighters.py; these until then
DEFAULT_MUSIC = dict(theme="placeholder_fight", intro="placeholder_intro", win="placeholder_win")

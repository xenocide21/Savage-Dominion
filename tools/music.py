#!/usr/bin/env python3
"""Savage Dominion's music data: instruments, the drum kit, songs, stingers, and which
track goes with which game context, fighter and arena (compiled by tools/spc.py).
The soundtrack itself is written in tools/songs.py to the brief in docs/soundtrack-spec.md.

Everything here is DATA for the audio manager: a new fighter or arena is a table entry.

Instruments (up to 32): (name, sample, ADSR1, ADSR2, volume 0-127, tune in semitones, kit).
A kit instrument plays the kit table: the note number picks the drum.

Song text (one channel per string; tokens separated by spaces, '|' bar lines ignored):
  E2  F#3  Bb4       a note (flats allowed) with the current duration
  E2:3               ... and set the duration to 3 rows (a row is a 16th unless the song says)
  r  r:4             rest (key off)          -  -:4   tie (hold the last note)
  >E2                accent: this note at full volume
  E5:4~G5:2          slide to G5 over the first 2 rows of the note   -:4~F#5:2  bend a held note
  k s h o t1-t4 c x m sr     drums (kit channels): kick snare hat open-hat toms crash china metal rim
  [riff]  [riff]*4   play pattern 'riff' (once / 4 times)
  @i:name @v:96 @p:8 @t:-2 @vib:depth,rate,delay @vib:0 @e:1 @spd:18 @loop
"""
import re
import spc
import sound_bank
from spc import Chan, nn

def inst(name, smp, adsr1, adsr2, vol, kit=False):
    tune = sound_bank.TONAL[smp][1] if smp in sound_bank.TONAL else 0
    return (name, smp, adsr1, adsr2, vol, tune, kit)

INSTRUMENTS = [
    inst("kit", None, 0xFF, 0xEC, 127, kit=True),       # drums: one-shots; the crash tail decays on SR
    inst("power", "gtr_power", 0xFF, 0xA6, 96),         # distorted power chord
    inst("chug", "gtr_chug", 0xFF, 0xE0, 112),          # palm-muted chug
    inst("lead", "gtr_lead", 0xFF, 0xC3, 92),           # lead guitar
    inst("bass", "bass", 0xFF, 0xE6, 118),              # picked bass
    inst("pad", "pad", 0x8A, 0xE0, 64),                 # synth pad (slow attack)
    inst("choir", "choir", 0x8B, 0xE0, 78),             # choir 'ah'
    inst("orch", "orch_hit", 0xFF, 0x72, 104),          # orchestra hit
    inst("pluck", "pluck", 0xFF, 0xEE, 96),             # plucked string
    inst("bell", "bell", 0xFF, 0x8A, 84),               # bell
    inst("brass", "brass", 0xFC, 0xC2, 84),             # brass synth
    inst("reed", "reed", 0xFE, 0xE2, 76),               # reed
    inst("organ", "organ", 0xFE, 0xE0, 70),             # organ
    inst("growl", "growl", 0xFF, 0xE4, 90),             # alien growl
    inst("pulse", "pulse", 0xFF, 0xC6, 60),             # pulse arpeggio
    inst("clean", "pluck", 0xFF, 0xEA, 80),             # clean picked guitar (the pluck, gentler)
]
I = {n[0]: i for i, n in enumerate(INSTRUMENTS)}
KIT = sound_bank.KIT
DRUM = sound_bank.KIT_NAMES

# ------------------------------------------------------------------ song text
FLAT = {"Bb": "A#", "Eb": "D#", "Ab": "G#", "Db": "C#", "Gb": "F#", "Cb": "B", "Fb": "E"}
TOK = re.compile(r"^(>)?([A-Ga-g][#b]?\d|r|-|[a-z]+\d?)(?::(\d+))?(?:~([A-G][#b]?\d):(\d+))?$")

def note_num(s):
    s = s[0].upper() + s[1:]
    if s[:2] in FLAT: s = FLAT[s[:2]] + s[2:]
    return nn(s)

def parse(text, kit=False):
    """song text -> event list (see the module notes)"""
    evs, dur = [], 1
    for t in text.split():
        if t == "|": continue
        if t.startswith("@"):
            k, _, v = t[1:].partition(":")
            if k == "i": evs.append(("inst", I[v]))
            elif k == "v": evs.append(("vol", int(v)))
            elif k == "p": evs.append(("pan", int(v)))
            elif k == "t": evs.append(("tr", int(v)))
            elif k == "e": evs.append(("echo", int(v)))
            elif k == "spd": evs.append(("tempo", int(v)))
            elif k == "loop": evs.append(("loop",))
            elif k == "vib":
                p = [int(x) for x in v.split(",")] if v != "0" else [0, 0, 0]
                evs.append(("vib", p[0], p[1] if len(p) > 1 else 0, p[2] if len(p) > 2 else 0))
            else: raise ValueError(t)
            continue
        if t.startswith("["):
            m = re.match(r"^\[(\w+)\](?:\*(\d+))?$", t)
            evs.append(("call", m.group(1), int(m.group(2) or 1))); continue
        m = TOK.match(t)
        if not m: raise ValueError("bad token %r" % t)
        acc, body, d, sl, slr = m.groups()
        if d: dur = int(d)
        if acc: evs.append(("acc", 127))
        if sl: evs.append(("slide", note_num(sl), int(slr)))
        if body == "r": evs.append(("rest", dur))
        elif body == "-": evs.append(("tie", dur))
        elif kit and body in DRUM: evs.append(("note", DRUM[body], dur))
        else: evs.append(("note", note_num(body), dur))
    return evs

def rows(text, kit=False):
    """length of a phrase in rows (for checking that parts line up)"""
    return sum(e[-1] for e in parse(text, kit) if e[0] in ("note", "rest", "tie"))

def chan(text, layer=0, kit=None):
    c = Chan.__new__(Chan)
    if kit is None: kit = "@i:kit" in text
    c.ev = parse(text, kit); c.layer = layer
    return c

def song(speed, chans, pats=None, echo=0, loop=True):
    """chans: [(text, layer)]; pats: {name: text} (a pattern is a kit pattern if it uses drum names)"""
    P = {}
    for k, v in (pats or {}).items():
        isk = any(tok.lstrip(">").split(":")[0] in DRUM for tok in v.split() if not tok.startswith("@"))
        P[k] = parse(v, isk)
    return dict(speed=speed, ch=[chan(t, l) for t, l in chans], pats=P, echo=echo, loop=loop)

def sting(speed, chans):
    return dict(speed=speed, ch=[chan(t) for t in chans])

# ------------------------------------------------------------------ the tracks
import songs
SONGS = songs.SONGS
STINGERS = songs.STINGERS

# ------------------------------------------------------------------ what plays where
# fixed contexts (the match context is worked out at run time: the tournament plays the CPU
# opponent's theme, 1v1 and practice the arena's, the final bout the boss theme)
CONTEXTS = ["MENU", "SELECT", "MATCH", "TOURN_INTRO", "RESULTS", "BOSS", "END_WIN", "END_LOSE", "CREDITS"]
CONTEXT_SONG = songs.CONTEXT_SONG
TITLES = songs.TITLES
ARENA_THEME = songs.ARENA_THEME              # in the order of src/select.s arenaNames
DEFAULT_MUSIC = songs.DEFAULT_MUSIC          # fighter(music=dict(theme=, intro=, win=)) overrides

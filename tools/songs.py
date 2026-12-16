#!/usr/bin/env python3
"""The Savage Dominion soundtrack, written to docs/soundtrack-spec.md in the song text of
tools/music.py.

Voice roles: 0 drums (kick, snare, toms, hats: one hit at a time), 1 bass, 2 rhythm guitar,
3 lead, 4 colour (cymbals, pad, choir, hits).  Fight layers: 0 drums and bass, 1 rhythm,
2 lead, 3 colour.  A bar is 16 rows (16ths) unless a song says otherwise.
The Dominion motif: E - F - B - A.
"""
from music import song, sting, rows, parse, DRUM

SONGS, STINGERS = {}, {}
PARTS = {}            # each theme's hook section (speed, [drums, bass, rhythm, lead, colour], patterns, lead instrument): the credits

# ------------------------------------------------------------------ helpers
def J(*parts):
    return " ".join(p for p in parts if p)

def x(s, n):
    return " ".join([s] * n)

def notes(seq, dur):
    """'E2 F2 G2' with one duration -> 'E2:d F2:d G2:d'"""
    return " ".join("%s:%d" % (t, dur) for t in seq.split())

def eighths(roots, per=8):
    """bass / chug lines: each root repeated as 8ths for a bar (per = notes per bar)"""
    return " ".join(x("%s:%d" % (r, 16 // per), per) for r in roots.split())

# drum bars (one voice; 16 rows each)
D = {
    "beat":   "k:2 h:2 s:2 h:2 k:2 k:2 s:2 h:2",
    "beat2":  "k:2 h:2 s:2 k:2 k:2 k:2 s:2 h:2",
    "dbl":    "k:1 k k k s k k k k k k k s k k k",
    "dbl2":   "k:1 k k k s k k k k k k k s k s s",
    "gallop": "k:2 k:1 k:1 s:2 k:1 k:1 k:2 k:1 k:1 s:2 k:1 k:1",
    "thrash": "k:2 s:2 k:2 s:2 k:2 s:2 k:2 s:2",
    "blast":  "k:1 s k s k s k s k s k s k s k s",
    "half":   "k:2 h:2 k:2 h:2 s:4 h:2 k:2",
    "halfb":  "k:2 k:2 h:2 k:2 s:4 k:2 h:2",
    "march":  "s:2 s:1 s:1 s:2 k:2 s:2 s:1 s:1 s:2 k:2",
    "tribal": "t4:2 t4:2 t3:2 k:2 t4:2 t4:2 t2:2 t3:2",
    "fill":   "s:1 s s s t1 t1 t2 t2 t3 t3 t4 t4 s s s s",
    "roll":   "s:1 s s s s s s s s s s s s s s s",
    "tomfill": "t1:2 t1 t2 t2 t3 t3 t4:1 t4 t4 t4",
    "crashk": "c:4 h:2 s:2 k:2 k:2 s:2 h:2",
}
def drums(*names):
    return " ".join(D[n] for n in names)

def check(name, s):
    """every channel must run the same number of rows (patterns expanded)"""
    pats = s["pats"]
    def length(evs):
        n = 0
        for e in evs:
            if e[0] in ("note", "rest", "tie"): n += e[-1]
            elif e[0] == "call": n += length(pats[e[1]]) * e[2]
        return n
    lens = [length(c.ev) for c in s["ch"]]
    assert len(set(lens)) == 1, (name, lens)
    return lens[0]

def add(name, s):
    check(name, s)
    SONGS[name] = s

# ================================================================== MAIN MENU: "Savage Dominion"
# 150 BPM, E minor.  Intro: choir states the motif over i - bII - III - iv; the band crashes in
# with the motif as a palm-muted riff; the hook spins it into an 8-bar melody; a brighter second
# section (VI - VII - i, then the dominant); a half-time breakdown on the tritone; the riff again
# with the motif sung over it; back to the riff.
def menu():
    # intro (8 bars)
    i_drum = J("r:96", D["tomfill"], D["roll"])
    i_bass = J("r:64", notes("E1 F1 G1 A1", 16))
    i_gtr = J("@i:pad @v:110", notes("G3 A3 D4 C4", 16), notes("G3 A3 D4 C4", 16))
    i_lead = J("@e:1 @i:choir @vib:6,10,40", notes("E4 F4 B4 A4", 16), notes("E4 F4 B4 A4", 16))
    i_col = J("@e:1 @i:bell @v:90 r:64", x(notes("E5 F5 B5 A5", 4), 4))

    pats = {
        # the riff: E pedal chugs, the motif notes punched out as power chords
        "riffA": "@i:chug E2:1 E2 E2 E2 @i:power >F2:2 @i:chug E2:1 E2 @i:power >B2:2 @i:chug E2:1 E2 @i:power >A2:2 @i:chug E2:1 E2",
        "riffB": "@i:chug E2:1 E2 E2 E2 @i:power G2:2 @i:chug E2:1 E2 @i:power F2:4 @i:chug E2:1 E2 E2 E2",
        "riffT": "@i:power C2:4 @i:chug C2:1 C2 @i:power D2:4 @i:chug D2:1 D2 @i:power D2:2 D#2:2",   # turnaround
        "riffT2": "@i:power B1:4 @i:chug B1:1 B1 B1 B1 @i:power A#1:4 A1:2 G1:2",
        "bassA": "E1:2 E1 F1 E1 B1 E1 A1 E1",
        "bassB": "E1:2 E1 G1 E1 F1 F1 E1 E1",
        "bassT": "C1:2 C1 C1 C1 D1 D1 D1 D#1",
        "bassT2": "B1:2 B1 B1 B1 A#1:4 A1:2 G1:2",
        "hats": "@i:kit h:2 h h h h h h h",
        "hatsC": "@i:kit c:4 h:2 h h h h h",
    }
    m_gtr = J("[riffA] [riffB] [riffA] [riffB] [riffA] [riffB] [riffT] [riffT2]")
    m_bass = J("[bassA] [bassB] [bassA] [bassB] [bassA] [bassB] [bassT] [bassT2]")
    m_drum = J(drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "dbl", "fill"))
    m_lead = "r:128"
    m_col = J("[hatsC] [hats]*3 [hatsC] [hats]*3")

    # hook (8 bars): i - bII - III - iv | i - bII - VII - V
    h_lead = J("@i:lead @vib:10,12,30",
               "E5:4 F5:2 B5:6 A5:4", "G5:2 F5:2 E5:4 F5:2 A5:2 C6:4",
               "B5:6 A5:2 G5:4 D5:4", "A5:4 G5:2 F5:2 E5:8",
               "E5:4 F5:2 B5:6 A5:4", "C6:4 B5:2 A5:2 F5:4 A5:4",
               "B5:4 D6:4 C6:2 B5:2 A5:4", "A#5:2 B5:14")
    chord = lambda r: "@i:power %s:4 @i:chug %s:2 %s:2 @i:power %s:4 @i:chug %s:2 %s:2" % (r, r, r, r, r, r)
    h_gtr = J(*[chord(r) for r in "E2 F2 G2 A2 E2 F2 D2 B1".split()])
    h_bass = eighths("E1 F1 G1 A1 E1 F1 D1 B1")
    h_drum = drums("crashk", "beat", "beat", "beat2", "beat", "beat", "beat", "fill")
    h_col = J("[hatsC] [hats]*3 [hatsC] [hats]*2 @i:orch B3:8 B3:8")

    # second section (8 bars): VI - VII - i - i | VI - VII - V - V, a galloping lift
    gal = lambda r: x("%s:2 %s:1 %s:1" % (r, r, r), 4)
    s_gtr = J("@i:chug", *[gal(r) for r in "C2 D2 E2 E2 C2 D2 B1 B1".split()])
    s_bass = eighths("C1 D1 E1 E1 C1 D1 B1 B1")
    s_lead = J("@i:lead",
               "G5:4 E5:4 C5:4 D5:4", "F#5:4 A5:4 D6:8",
               "E6:4 D6:2 B5:2 G5:4 E5:4", "B5:16",
               "G5:4 C6:4 E6:4 D6:4", "C6:4 A5:4 F#5:4 D5:4",
               "D#5:4 F#5:4 B5:4 A5:4", "A5:2 -:2~B5:2 -:12")
    s_drum = drums("gallop", "gallop", "gallop", "dbl", "gallop", "gallop", "dbl", "fill")
    s_col = J("[hatsC] [hats]*3 [hatsC] [hats]*3")

    # breakdown (8 bars, half time): the tritone F - B hammered by orchestra hits, choir swells
    b_gtr = J("@i:chug", x("E2:3 E2:3 E2:2 r:2 E2:2 @i:power F2:4 @i:chug", 2),
              x("E2:3 E2:3 E2:2 r:2 E2:2 @i:power A#1:4 @i:chug", 2),
              x("E2:3 E2:3 E2:2 r:2 E2:2 @i:power F2:4 @i:chug", 2),
              "E2:1 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2 E2", "@i:power B1:8 A#1:8")
    b_bass = J(x("E1:8 r:4 F1:4", 2), x("E1:8 r:4 A#1:4", 2), x("E1:8 r:4 F1:4", 2),
               x("E1:1", 16), "B1:8 A#1:8")
    b_drum = drums("half", "halfb", "half", "halfb", "half", "halfb", "roll", "fill")
    b_lead = J("@i:choir @vib:6,10,40", "E4:32 F4:32 B4:32 A4:16 A#4:16")
    b_col = J("@i:orch @v:110", x("r:12 F3:4", 2), x("r:12 A#3:4", 2), x("r:12 F3:4", 2), "r:16 B3:8 A#3:8")

    # return (8 bars): the riff, the motif sung by the lead over it
    r_gtr, r_bass, r_drum = m_gtr, m_bass, drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "dbl", "fill")
    r_lead = J("@i:lead @vib:12,10,20", "E5:16 F5:16 B5:16 A5:16 E5:16 F5:16 G5:8 F#5:8 F5:8 D#5:8")
    r_col = J("[hatsC] [hats]*3 [hatsC] [hats]*2 @i:kit c:8 x:8")

    ch = [
        (J(i_drum, "@loop @i:kit", m_drum, h_drum, s_drum, b_drum, r_drum), 0),
        (J("@i:bass", i_bass, "@loop", m_bass, h_bass, s_bass, b_bass, r_bass), 0),
        (J(i_gtr, "@loop @v:127", m_gtr, h_gtr, s_gtr, b_gtr, r_gtr), 0),
        (J(i_lead, "@loop", "@i:lead", m_lead, h_lead, s_lead, b_lead, "@i:lead", r_lead), 0),
        (J(i_col, "@loop @v:127", m_col, h_col, s_col, b_col, r_col), 0),
    ]
    ch[0] = ("@i:kit " + ch[0][0], 0)
    PARTS["menu"] = (20, [h_drum, h_bass, h_gtr, h_lead, h_col], pats, "lead")
    return song(20, ch, pats, echo=24)

add("menu", menu())

# ================================================================== CHARACTER SELECT
# 176 BPM, A minor.  Restless and galloping from the first bar: a 2-bar crash-in, the gallop riff
# with a lead call and answer, a melodic run over VI - VII - i - v | VI - VII - V, the gallop again
# with the lead a third higher, a short stomp (E - F nodding to the motif), back to the gallop.
def select():
    pats = {
        "galA": "@i:chug A2:2 A2:1 A2:1 A2:2 A2:1 A2:1 G2:2 G2:1 G2:1 F2:2 F2:1 F2:1",
        "galB": "@i:chug E2:2 E2:1 E2:1 E2:2 E2:1 E2:1 F2:2 F2:1 F2:1 @i:power G2:4",
        "bgalA": "A1:2 A1:1 A1:1 A1:2 A1:1 A1:1 G1:2 G1:1 G1:1 F1:2 F1:1 F1:1",
        "bgalB": "E1:2 E1:1 E1:1 E1:2 E1:1 E1:1 F1:2 F1:1 F1:1 G1:4",
        "hats": "@i:kit h:2 h h h h h h h",
        "hatsC": "@i:kit c:4 h:2 h h h h h",
    }
    intro = dict(
        d="@i:kit k:8 r:4 k:2 k:2 " + D["roll"],
        b="@i:bass A1:8 r:4 G1:2 F1:2 E1:16",
        g="@i:power A2:8 r:4 G2:2 F2:2 E2:16",
        l="@i:lead r:32",
        c="@e:1 @i:orch @v:110 A3:8 r:4 G3:2 F3:2 E3:16")
    gal = "[galA] [galB]"
    a_g = J(x(gal, 4))
    a_b = J(x("[bgalA] [bgalB]", 4))
    a_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "dbl", "fill")
    call = "A4:2 C5:2 E5:4 D5:2 C5:2 D5:4 E5:6 G5:2 E5:4 D5:4"
    answer = "A5:2 G5:2 E5:4 D5:2 C5:2 B4:4 C5:6 B4:2 G#4:4 E4:4"
    a_l = J("@i:lead @vib:10,14,24 r:32", call, "r:32", answer)
    a_c = "[hatsC] [hats]*3 [hatsC] [hats]*3"
    # B: VI - VII - i - v | VI - VII - V - V
    chord = lambda r: "@i:power %s:4 @i:chug %s:2 %s:2 @i:power %s:4 @i:chug %s:2 %s:2" % (r, r, r, r, r, r)
    b_g = J(*[chord(r) for r in "F2 G2 A2 E2 F2 G2 E2 E2".split()])
    b_b = eighths("F1 G1 A1 E1 F1 G1 E1 E1")
    b_l = J("A5:4 C6:4 A5:2 G5:2 F5:4", "G5:4 B5:4 D6:4 B5:4", "C6:6 B5:2 A5:4 E5:4", "G5:8 E5:8",
            "F5:2 A5:2 C6:4 F6:4 E6:4", "D6:4 B5:4 G5:4 D6:4", "G#5:4 B5:4 E6:4 D6:4", "E6:16")
    b_d = drums("crashk", "dbl", "dbl", "dbl2", "dbl", "dbl", "dbl", "fill")
    b_c = "[hatsC] [hats]*3 [hatsC] [hats]*3"
    # A': the gallop, the lead a third higher
    a2_l = J("r:32", "C5:2 E5:2 G5:4 F5:2 E5:2 F5:4 G5:6 B5:2 G5:4 F5:4", "r:32",
             "C6:2 B5:2 G5:4 F5:2 E5:2 D5:4 E5:6 D5:2 B4:4 G#4:4")
    # C: stomp (6 bars) - E, then F, the motif's first step - then the run back in
    c_g = J("@i:chug", x("A2:3 A2:3 A2:2 r:2 A2:2 @i:power E2:2 F2:2 @i:chug", 4),
            x("A2:1", 16), "@i:power E2:4 F2:4 G2:4 G#2:4")
    c_b = J(x("A1:8 r:4 E1:2 F1:2", 4), x("A1:1", 16), "E1:4 F1:4 G1:4 G#1:4")
    c_d = drums("half", "halfb", "half", "halfb", "roll", "fill")
    c_l = J("@i:choir @vib:6,10,30 E4:32 F4:32 @i:lead G#4:16 B4:8 E5:8")
    c_c = J("@i:orch @v:110", x("r:12 E3:2 F3:2", 4), "@i:kit c:16 x:8 c:8")
    ch = [
        (J(intro["d"], "@loop", a_d, b_d, a_d, c_d), 0),
        (J(intro["b"], "@loop", a_b, b_b, a_b, c_b), 0),
        (J(intro["g"], "@loop", a_g, b_g, a_g, c_g), 0),
        (J("@e:1", intro["l"], "@loop @i:lead", a_l, b_l, a2_l, c_l), 0),
        (J(intro["c"], "@loop", a_c, b_c, a_c, c_c), 0),
    ]
    return song(17, ch, pats, echo=20)

add("select", select())

# ================================================================== THE PIT (arena theme)
# 176 BPM, E minor: underground thrash.  Bass alone, then the kit with chinas; a chromatic
# 16th-note riff; a punk-thrash hook with the crowd (choir) shouting back; a D-beat lift on
# VI - VII - i; a half-time pit stomp (the motif chanted, once); a solo over the riff.
# Fight layers: drums and bass (0), rhythm (1), lead (2), crowd, cymbals and hits (3).
def pit():
    pats = {
        "r1": "@i:chug E2:1 E2 E2 E2 G2 E2 E2 E2 A2 E2 E2 E2 @i:power A#2:2 A2:2",
        "r2": "@i:chug E2:1 E2 E2 E2 G2 E2 E2 E2 @i:power D3:2 C#3:2 C3:2 B2:2",
        "b1": "E1:1 E1 E1 E1 G1 E1 E1 E1 A1 E1 E1 E1 A#1:2 A1:2",
        "b2": "E1:1 E1 E1 E1 G1 E1 E1 E1 D2:2 C#2:2 C2:2 B1:2",
        "cym": "@i:kit c:16",
        "cymx": "@i:kit x:8 x:8",
        "ride": "@i:kit h:2 h h h o:4 h:2 h",
    }
    riff_g = "[r1] [r2] [r1] [r2]"
    riff_b = "[b1] [b2] [b1] [b2]"
    # intro: bass alone 2 bars, the kit in for 2 (china-heavy)
    i_d = J("@i:kit r:32", "k:2 x:2 s:2 k:2 k:2 x:2 s:2 k:2", D["fill"])
    i_b = J("@i:bass", "[b1] [b2] [b1] [b2]")
    i_g = "r:64"
    i_l = "r:64"
    i_c = J("r:32", "[cymx] [cym]")
    # main riff (8 bars)
    m_d = drums("thrash", "thrash", "thrash", "beat2", "thrash", "thrash", "thrash", "fill")
    m_g = J(riff_g, riff_g)
    m_b = J(riff_b, riff_b)
    m_l = "@i:lead r:128"
    m_c = "[cym] [ride]*3 [cymx] [ride]*3"
    # hook (8 bars): E - G - A - C | E - G - D - B
    chord = lambda r: "@i:power %s:2 @i:chug %s:1 %s:1 %s:2 %s:2 @i:power %s:4 @i:chug %s:2 %s:2" % (r, r, r, r, r, r, r, r)
    h_g = J(*[chord(r) for r in "E2 G2 A2 C3 E2 G2 D2 B1".split()])
    h_b = eighths("E1 G1 A1 C2 E1 G1 D1 B1")
    h_d = drums("crashk", "beat", "beat", "beat2", "beat", "beat", "beat", "fill")
    h_l = J("@vib:12,14,20", "B4:4 E5:4 D5:2 B4:2 A4:4", "G4:2 A4:2 B4:4 E4:8", "A4:4 C5:4 B4:2 A4:2 G4:4", "C5:6 B4:2 G4:8",
            "B4:4 E5:4 D5:2 B4:2 A4:4", "G4:2 A4:2 B4:4 E5:8", "D5:4 F#5:4 A5:4 F#5:4", "D#5:2 E5:2 -:4~F#5:4 F#5:8")
    # the crowd answers each lead phrase
    h_c = J("@i:choir @v:120", x("r:8 E4:2 r:2 E4:2 r:2", 1), "r:8 E4:2 r:2 G4:4", "r:8 A4:2 r:2 A4:2 r:2", "r:8 C5:2 r:2 B4:4",
            "r:8 E4:2 r:2 E4:2 r:2", "r:8 E4:2 r:2 G4:4", "r:8 D4:2 r:2 F#4:4", "@i:kit c:8 x:8")
    # D-beat lift (8 bars): VI - VII - i - i, twice
    dbeat = "k:2 s:2 k:1 k:1 s:2 k:2 s:2 k:1 k:1 s:2"
    l_d = J(x(dbeat, 7), D["fill"])
    l_g = J("@i:chug", *[x("%s:1" % r, 16) for r in "C2 D2 E2 E2 C2 D2 E2 B1".split()])
    l_b = J(*[x("%s:2" % r, 8) for r in "C1 D1 E1 E1 C1 D1 E1 B1".split()])
    l_l = J("G5:8 E5:8 A5:8 F#5:8 B5:16 -:16~C6:4 C6:8 B5:4 A5:4 G5:8 F#5:4 E5:4 D#5:8 B4:8 E5:16")
    l_c = "[cym] [ride]*3 [cym] [ride]*3"
    # pit stomp (8 bars, half time): the crowd chants the motif, once
    st = lambda r, f: "%s:3 %s:3 %s:2 r:2 %s:2 @i:power %s:4 @i:chug" % (r, r, r, r, f)
    s_g = J("@i:chug", st("E2", "F2"), st("E2", "G2"), st("E2", "F2"), st("E2", "A#2"),
            st("E2", "F2"), st("E2", "G2"), x("E2:1", 16), "@i:power B1:8 A#1:8")
    s_b = J(x("E1:8 r:4 F1:4", 1), "E1:8 r:4 G1:4", "E1:8 r:4 F1:4", "E1:8 r:4 A#1:4", "E1:8 r:4 F1:4", "E1:8 r:4 G1:4",
            x("E1:1", 16), "B1:8 A#1:8")
    s_d = drums("half", "halfb", "half", "halfb", "half", "halfb", "roll", "fill")
    s_l = "r:128"
    s_c = J("@i:choir @v:124 @vib:4,10,40", "E4:16 F4:16 B4:16 A4:16 E4:16 F4:16 B4:16 A4:8 A#4:8")
    # solo (8 bars) over the riff: E minor pentatonic runs and bends
    run = lambda *n: " ".join("%s:1" % t for t in n)
    so_l = J("@vib:16,16,10",
             run("E5", "G5", "A5", "B5", "D6", "B5", "A5", "G5"), "E5:4 -:4~G5:2",
             run("A5", "B5", "D6", "E6", "D6", "B5", "A5", "G5"), "A5:8~B5:2",
             "E6:2 D6:2 B5:2 D6:2 E6:4 -:4~F#6:2",
             run("G6", "E6", "D6", "B5", "G6", "E6", "D6", "B5"), "A5:8",
             run("E5", "F#5", "G5", "A5", "B5", "C6", "D6", "E6"), "G6:8~A6:2",
             "B6:4 A6:2 G6:2 E6:4 D6:4",
             run("E6", "D6", "B5", "A5", "B5", "A5", "G5", "E5", "G5", "E5", "D5", "B4", "D5", "B4", "A4", "G4"),
             "A#4:2 B4:2 D5:2 E5:10")
    so_g, so_b = J(riff_g, riff_g), J(riff_b, riff_b)
    so_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "blast", "fill")
    so_c = "[cymx] [ride]*3 [cymx] [ride]*3"
    ch = [
        (J(i_d, "@loop", m_d, h_d, l_d, s_d, so_d), 0),
        (J(i_b, "@loop", m_b, h_b, l_b, s_b, so_b), 0),
        (J(i_g, "@loop", m_g, h_g, l_g, s_g, so_g), 1),
        (J("@e:1", i_l, "@loop", m_l, h_l, l_l, s_l, "@i:lead", so_l), 2),
        (J("@e:1", i_c, "@loop", m_c, h_c, l_c, s_c, so_c), 3),
    ]
    ch[1] = ("@i:bass " + ch[1][0], 0)
    PARTS["pit"] = (17, [h_d, h_b, h_g, h_l, h_c], pats, "lead")
    return song(17, ch, pats, echo=16)

add("pit", pit())

# ================================================================== THE CALDERA (arena theme)
# 100 BPM, D minor (harmonic): cinematic doom over a lava sea.  The choir states the Dominion
# motif (D - Eb - A - G) over war drums; a slow crushing riff; the theme over i - VI - VII - V;
# a breakdown of tribal toms and orchestra hits with the choir; the riff again over double kick
# with a lead running the harmonic minor.
# Fight layers: drums and bass (0), rhythm (1), lead (2), colour (3).
def caldera():
    pats = {
        "ra": "@i:power D2:4 @i:chug D2:2 D2:2 @i:power F2:4 E2:2 @i:chug D2:2",
        "rb": "@i:power D2:4 @i:chug D2:2 D2:2 @i:power A#1:4 A1:4",
        "ba": "D1:4 D1:2 D1:2 F1:4 E1:2 D1:2",
        "bb": "D1:4 D1:2 D1:2 A#1:4 A1:4",
    }
    D["doom"] = "k:4 h:2 h:2 s:4 h:2 k:2"
    D["doom2"] = "k:2 k:2 h:2 h:2 s:4 k:2 h:2"
    riff_g = "[ra] [rb] [ra] [rb]"
    riff_b = "[ba] [bb] [ba] [bb]"
    # intro (4 bars): war drums, the choir's motif over a held bass
    i_d = J("@i:kit", drums("tribal", "tribal", "tribal", "tomfill"))
    i_b = "D1:64"
    i_g = "r:64"
    i_l = "r:64"
    i_c = "@i:choir @vib:6,10,30 D4:16 D#4:16 A4:16 G4:16"
    # main riff (8 bars)
    m_d = drums("doom", "doom", "doom", "doom2", "doom", "doom", "doom", "fill")
    m_g = J(riff_g, riff_g)
    m_b = J(riff_b, riff_b)
    m_l = "@i:lead r:128"
    m_c = "@i:pad D3:32 A#2:32 D3:32 A2:32"
    # the theme (8 bars): i - VI - VII - V, two bars each
    chord = lambda r: "@i:power %s:4 @i:chug %s:2 %s:2 @i:power %s:8" % (r, r, r, r)
    t_g = J(*[chord(r) for r in "D2 D2 A#1 A#1 C2 C2 A1 A1".split()])
    t_b = eighths("D1 D1 A#1 A#1 C2 C2 A1 A1")
    t_d = drums("crashk", "doom2", "doom2", "doom2", "doom2", "doom2", "doom2", "fill")
    t_l = J("@vib:12,14,20", "A4:8 D5:4 F5:4", "E5:8 D5:4 C5:4", "D5:16", "r:4 A4:4 A#4:4 C5:4",
            "C5:8 D5:4 E5:4", "F5:8 E5:4 C5:4", "C#5:16", "E5:8 A4:8")
    t_c = "@i:choir @v:110 D4:32 D4:32 E4:32 C#4:32"
    # breakdown (8 bars): toms and orchestra hits, the choir sings the motif over them
    b_d = drums("tribal", "tribal", "tribal", "tribal", "tribal", "tribal", "tomfill", "fill")
    b_g = "@i:power D2:16 r:16 D#2:16 r:16 D2:16 r:16 A1:16 G1:16"
    b_b = "D1:16 r:16 D#1:16 r:16 D1:16 r:16 A1:16 G1:16"
    b_l = "@i:choir @vib:6,10,30 D4:16 D#4:16 A4:16 G4:16 D4:16 D#4:16 A4:32"
    b_c = J("@i:orch", "D3:2 r:14", "D3:2 r:14", "D#3:2 r:14", "D#3:2 r:6 D#3:2 r:6",
            "D3:2 r:14", "D3:2 r:14", "A2:2 r:14", "G2:2 r:6 G2:2 r:6")
    # return (8 bars): the riff over double kick, a lead through the harmonic minor
    r_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "blast", "fill")
    r_g, r_b = J(riff_g, riff_g), J(riff_b, riff_b)
    run = lambda *n: " ".join("%s:1" % t for t in n)
    r_l = J("@i:lead @vib:16,16,10", run("D5", "F5", "A5", "D6", "A5", "F5", "D5", "F5"), "A5:8",
            "C6:4 A#5:4 A5:8", run("D6", "C6", "A#5", "A5", "G5", "F5", "E5", "D5"), "E5:8",
            "F5:4 E5:4 D5:8", run("A5", "A#5", "C6", "D6", "E6", "F6", "E6", "D6"), "C#6:8",
            "D6:4 C6:4 A#5:4 A5:4", "G5:2 A5:2 A#5:2 C#6:2 E6:8", "D6:16")
    r_c = "@i:kit c:16 r:48 x:16 r:48"
    ch = [
        (J(i_d, "@loop", m_d, t_d, b_d, r_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, t_b, b_b, r_b), 0),
        (J(i_g, "@loop", m_g, t_g, b_g, r_g), 1),
        (J("@e:1", i_l, "@loop", m_l, t_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, t_c, b_c, r_c), 3),
    ]
    PARTS["caldera"] = (30, [t_d, t_b, t_g, t_l, t_c], pats, "lead")
    return song(30, ch, pats, echo=24)

_caldera = caldera()

# ================================================================== THE CATHEDRAL (arena theme)
# 120 BPM, C minor (harmonic): gothic metal in a ruined nave.  The choir sings the Dominion
# motif (C - Db - G - F) over the organ; a galloping riff with an organ toccata over its second
# half; the theme on lead guitar over i - VI - III - VII; a half-time breakdown, the organ
# taking the motif while the bells toll; the riff over double kick with a lead through the
# harmonic minor.  Fight layers: drums and bass (0), rhythm (1), lead (2), colour (3).
def cathedral():
    pats = {
        "ra": "@i:chug C2:1 C2 C2 C2 @i:power D#2:2 @i:chug C2:1 C2 @i:power G2:2 @i:chug C2:1 C2 @i:power F2:2 D#2:2",
        "rb": "@i:chug C2:1 C2 C2 C2 @i:power C#2:2 C2:2 @i:chug C2:1 C2 @i:power G#1:2 G1:4",
        "ba": "C1:1 C1 C1 C1 D#1:2 C1:1 C1 G1:2 C1:1 C1 F1:2 D#1:2",
        "bb": "C1:1 C1 C1 C1 C#1:2 C1:2 C1:1 C1 G#1:2 G1:4",
    }
    riff_g = "[ra] [rb] [ra] [rb]"
    riff_b = "[ba] [bb] [ba] [bb]"
    run = lambda *n: " ".join("%s:1" % t for t in n)
    arp = lambda a, b, c, d: run(a, b, c, d, c, b, a, b) + " " + run(a, b, c, d, c, b, a, b)
    # intro (4 bars): the choir's motif over the organ, a roll into the riff
    i_d = J("@i:kit r:48", D["roll"])
    i_b = "C1:64"
    i_g = "r:64"
    i_l = "@i:choir @vib:6,10,30 C4:16 C#4:16 G4:16 F4:16"
    i_c = "@i:organ C3:16 G#2:16 F2:16 G2:16"
    # main riff (8 bars), the organ toccata over its second half
    m_d = drums("gallop", "gallop", "gallop", "fill", "gallop", "gallop", "gallop", "fill")
    m_g, m_b = J(riff_g, riff_g), J(riff_b, riff_b)
    m_l = J("@i:organ r:64", arp("C5", "D#5", "G5", "C6"), arp("C5", "D#5", "G#5", "C6"),
            arp("C5", "F5", "G#5", "C6"), arp("B4", "D5", "G5", "B5"))
    m_c = "@i:pad C3:32 G#2:32 F2:32 G2:32"
    # the theme (8 bars): i - VI - III - VII, two bars each
    chord = lambda r: "@i:power %s:4 @i:chug %s:2 %s:2 @i:power %s:8" % (r, r, r, r)
    t_g = J(*[chord(r) for r in "C2 C2 G#1 G#1 D#2 D#2 A#1 A#1".split()])
    t_b = eighths("C1 C1 G#1 G#1 D#1 D#1 A#1 A#1")
    t_d = drums("crashk", "beat", "beat", "beat", "crashk", "beat", "beat", "fill")
    t_l = J("@i:lead @vib:12,14,20", "G4:8 C5:4 D#5:4", "D5:8 C5:4 G4:4", "G#4:12 G4:2 F4:2", "G4:16",
            "D#5:8 G5:4 A#5:4", "G#5:8 G5:4 F5:4", "D5:4 D#5:4 F5:4 D5:4", "B4:8 D5:8")
    t_c = "@i:choir @v:110 C4:32 C4:32 D#4:32 D4:32"
    # breakdown (8 bars): half time, the organ sings the motif, the bells toll
    b_d = drums("half", "half", "halfb", "half", "half", "half", "halfb", "fill")
    b_g = "@i:power C2:16 r:16 C#2:16 r:16 C2:16 r:16 G1:16 F1:16"
    b_b = "C1:16 r:16 C#1:16 r:16 C1:16 r:16 G1:16 F1:16"
    b_l = "@i:organ @vib:4,8,30 C5:16 C#5:16 G5:16 F5:16 C5:16 C#5:16 G4:32"
    b_c = J("@i:bell", x("C5:8 r:8 G4:8 r:8", 4))
    # return (8 bars): the riff over double kick, a lead through the harmonic minor
    r_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "blast", "fill")
    r_g, r_b = J(riff_g, riff_g), J(riff_b, riff_b)
    r_l = J("@i:lead @vib:16,16,10", run("C5", "D#5", "G5", "C6", "G5", "D#5", "C5", "D#5"), "G5:8",
            "G#5:4 G5:4 F5:8", run("C6", "B5", "G#5", "G5", "F5", "D#5", "D5", "C5"), "D5:8",
            "D#5:4 D5:4 C5:8", run("G5", "G#5", "B5", "C6", "D6", "D#6", "D6", "C6"), "B5:8",
            "C6:4 G#5:4 G5:4 F5:4", "D#5:2 F5:2 G5:2 B5:2 D6:8", "C6:16")
    r_c = "@i:organ C4:32 G#3:32 F3:32 G3:32"
    ch = [
        (J(i_d, "@loop", m_d, t_d, b_d, r_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, t_b, b_b, r_b), 0),
        (J(i_g, "@loop", m_g, t_g, b_g, r_g), 1),
        (J("@e:1", i_l, "@loop", m_l, t_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, t_c, b_c, r_c), 3),
    ]
    PARTS["cathedral"] = (25, [t_d, t_b, t_g, t_l, t_c], pats, "lead")
    return song(25, ch, pats, echo=30)

_cathedral = cathedral()

# ================================================================== THE LABORATORY (arena)
# ~130 BPM, D minor: electronic industrial.  A machine pulse of sixteenth-note bass, a plucked
# synth arpeggio cycling like a sequencer, four-on-the-floor kicks under a stop-start chug riff;
# the lead cold and high over i - VI - iv - V; a breakdown where the power dies (only the
# heartbeat kick, the bell like a monitor's ping and the choir), then everything slams back.
def lab():
    D["four"] = "k:2 h:2 s:2 h:2 k:2 k:2 s:2 h:2"
    D["fourx"] = "k:2 h:1 h:1 s:2 h:2 k:2 h:1 k:1 s:2 h:1 h:1"
    pats = {
        "ra": "@i:chug D2:1 D2 r:2 D2:1 D2 r:2 @i:power F2:2 @i:chug D2:1 D2 @i:power C2:2 A#1:2",
        "rb": "@i:chug D2:1 D2 r:2 D2:1 D2 r:2 @i:power G2:2 F2:2 @i:power A1:4",
        "ba": "D1:1 D1 D2 D1 D1 D1 D2 D1 D1 D1 D2 D1 C1 C1 A#0 A#0".replace("A#0", "A#1"),
        "bb": "D1:1 D1 D2 D1 D1 D1 D2 D1 G1 G1 F1 F1 A1 A1 A1 A1",
    }
    riff_g = "[ra] [rb] [ra] [rb]"
    riff_b = "[ba] [bb] [ba] [bb]"
    run = lambda *n: " ".join("%s:1" % t for t in n)
    seq = lambda a, b, c, d: run(a, b, c, d, b, c, d, c) + " " + run(a, b, c, d, b, c, d, c)
    # intro (4 bars): the sequencer alone, then the pulse
    i_d = J("@i:kit r:32", x("k:4", 4), D["roll"])
    i_b = "r:32 " + x("D1:1", 32)
    i_g = "r:64"
    i_l = J("@i:pluck", *[seq("D4", "F4", "A4", "D5")] * 4)
    i_c = "@i:pad D3:32 A#2:32"
    # main (8 bars): the riff, the sequencer cycling over it
    m_d = drums("four", "four", "four", "fill", "fourx", "fourx", "fourx", "fill")
    m_g, m_b = J(riff_g, riff_g), J(riff_b, riff_b)
    cyc = [seq("D5", "F5", "A5", "D6"), seq("A#4", "D5", "F5", "A#5"), seq("G4", "A#4", "D5", "G5"), seq("A4", "C#5", "E5", "A5")]
    m_l = J("@i:pluck", *[c for c in cyc for _ in (0, 1)])
    m_c = "@i:pad D3:32 A#2:32 G2:32 A2:32"
    # theme (8 bars): i - VI - iv - V, the lead cold and high
    chord = lambda r: "@i:power %s:4 @i:chug %s:1 %s %s %s @i:power %s:8" % (r, r, r, r, r, r)
    t_g = J(*[chord(r) for r in "D2 D2 A#1 A#1 G1 G1 A1 A1".split()])
    t_b = " ".join(x("%s:1" % r, 16) for r in "D1 D1 A#1 A#1 G1 G1 A1 A1".split())
    t_d = drums("crashk", "four", "four", "four", "crashk", "four", "fourx", "fill")
    t_l = J("@i:lead @vib:10,10,20", "A5:8 D6:4 C6:4", "A#5:6 A5:2 F5:8", "D5:4 F5:4 A#5:8", "A5:6 G5:2 F5:8",
            "G5:4 A#5:4 D6:8", "C6:6 A#5:2 G5:8", "E5:4 G5:4 A#5:4 C#6:4", "D6:16")
    t_c = "@i:choir @v:104 D4:32 D4:32 A#3:32 A3:32"
    # power down (8 bars): the heartbeat, a monitor's ping, the choir in the dark
    b_d = J("@i:kit", x("k:2 k:2 r:12", 6), D["roll"], D["fill"])
    b_g = "r:112 @i:power D2:8 A1:8"
    b_b = "D1:64 r:48 A1:16"
    b_l = J("@i:bell", x("D6:2 r:14", 6), x("A5:2 r:6", 4))
    b_c = "@i:choir @v:96 D3:32 C#3:32 D3:32 E3:32"
    # power up (8 bars): double kick, the sequencer and the lead together
    r_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "blast", "fill")
    r_g, r_b = J(riff_g, riff_g), J(riff_b, riff_b)
    r_l = J("@i:lead @vib:12,12,12", run("D5", "F5", "A5", "D6", "A5", "F5", "D5", "F5"), "A5:8",
            "A#5:4 A5:4 F5:8", run("A#5", "A5", "G5", "F5", "E5", "F5", "G5", "A5"), "A#5:8",
            "C6:4 A#5:4 A5:8", run("G5", "A5", "A#5", "C6", "D6", "C6", "A#5", "A5"), "G5:8",
            "E5:4 G5:4 A#5:4 C#6:4", "D6:4 C#6:4 A5:4 E5:4", "D5:16")
    r_c = J("@i:pluck", *[c for c in cyc for _ in (0, 1)])
    ch = [
        (J(i_d, "@loop", m_d, t_d, b_d, r_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, t_b, b_b, r_b), 0),
        (J(i_g, "@loop", m_g, t_g, b_g, r_g), 1),
        (J("@e:1", i_l, "@loop", m_l, t_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, t_c, b_c, r_c), 3),
    ]
    PARTS["lab"] = (23, [t_d, t_b, t_g, t_l, t_c], pats, "lead")
    return song(23, ch, pats, echo=24)

_lab = lab()

# ================================================================== THE FOUNDRY (arena)
# ~110 BPM, C# minor (with the flat second): mechanical industrial metal.  A machine rhythm of
# toms and kicks hammering like a press, anvil clangs (the bell, low) on the off-beats, a
# grinding half-time riff, the lead hot and wide over i - bII - VI - V; a breakdown where only the
# press and the clangs keep time under the choir; the riff again over double kick.
def foundry():
    D["press"] = "k:2 t4:1 t4:1 s:2 t3:2 k:2 k:2 s:2 t4:2"
    D["press2"] = "k:2 t4:1 t4:1 s:2 t3:1 t3:1 k:1 k:1 k:2 s:2 t2:1 t1:1"
    pats = {
        "ra": "@i:power C#2:4 @i:chug C#2:1 C#2 r:2 @i:power D2:4 @i:chug C#2:1 C#2 C#2 C#2",
        "rb": "@i:power C#2:4 @i:chug C#2:1 C#2 r:2 @i:power A1:4 G#1:4",
        "ba": "C#1:4 C#1:1 C#1 r:2 D1:4 C#1:1 C#1 C#1 C#1",
        "bb": "C#1:4 C#1:1 C#1 r:2 A1:4 G#1:4",
    }
    riff_g = "[ra] [rb] [ra] [rb]"
    riff_b = "[ba] [bb] [ba] [bb]"
    run = lambda *n: " ".join("%s:1" % t for t in n)
    anvil = lambda n: x("r:2 C#5:2 r:4 r:2 G#4:2 r:4", n)
    # intro (4 bars): the press starts up alone, then the anvils, then a roll into the riff
    i_d = J("@i:kit", drums("press", "press", "press"), D["roll"])
    i_b = "C#1:48 D1:16"
    i_g = "r:64"
    i_l = J("@i:bell", anvil(4))
    i_c = "@i:choir @v:96 C#3:32 D3:32"
    # main riff (8 bars): grinding, the anvils clanging over it
    m_d = drums("press", "press", "press", "fill", "press2", "press2", "press2", "fill")
    m_g, m_b = J(riff_g, riff_g), J(riff_b, riff_b)
    m_l = J("@i:bell", anvil(8))
    m_c = "@i:pad C#3:32 D3:32 A2:32 G#2:32"
    # theme (8 bars): i - bII - VI - V, the lead hot and wide
    chord = lambda r: "@i:power %s:8 @i:chug %s:1 %s %s %s @i:power %s:4" % (r, r, r, r, r, r)
    t_g = J(*[chord(r) for r in "C#2 C#2 D2 D2 A1 A1 G#1 G#1".split()])
    t_b = eighths("C#1 C#1 D1 D1 A1 A1 G#1 G#1")
    t_d = drums("crashk", "press", "press", "press", "crashk", "press", "press2", "fill")
    t_l = J("@i:lead @vib:14,14,18", "G#4:8 C#5:4 E5:4", "D5:12 C#5:4", "C#5:4 E5:4 A5:8", "G#5:12 F#5:2 E5:2",
            "E5:4 G#5:4 C#6:8", "D6:8 C#6:4 A5:4", "B5:4 A5:4 G#5:4 E5:4", "G#5:16")
    t_c = "@i:choir @v:110 C#4:32 D4:32 C#4:32 B#3:32".replace("B#3", "C4")
    # breakdown (8 bars): the press and the anvils under the choir
    b_d = J("@i:kit", x("k:4 t4:4 k:4 t3:4", 6), D["roll"], D["fill"])
    b_g = "r:96 @i:power C#2:16 D2:16"
    b_b = "C#1:64 D1:32 C#1:32"
    b_l = J("@i:bell", x("C#4:2 r:6 C#4:2 r:6", 4), anvil(4))
    b_c = "@i:choir @v:104 C#4:32 E4:32 D4:32 C#4:32"
    # return (8 bars): the riff over double kick, the lead climbing through the scale
    r_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "blast", "fill")
    r_g, r_b = J(riff_g, riff_g), J(riff_b, riff_b)
    r_l = J("@i:lead @vib:16,16,10", run("C#5", "D5", "E5", "F#5", "G#5", "A5", "G#5", "E5"), "D5:8",
            "C#5:4 D5:4 E5:8", run("A5", "G#5", "F#5", "E5", "D5", "E5", "F#5", "G#5"), "A5:8",
            "B5:4 A5:4 G#5:8", run("E5", "G#5", "A5", "C#6", "D6", "C#6", "A5", "G#5"), "E5:8",
            "F#5:4 G#5:4 A5:4 B#5:4".replace("B#5", "C6"), "C#6:4 G#5:4 E5:4 D5:4", "C#5:16")
    r_c = "@i:pad C#3:32 D3:32 A2:32 G#2:32"
    ch = [
        (J(i_d, "@loop", m_d, t_d, b_d, r_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, t_b, b_b, r_b), 0),
        (J(i_g, "@loop", m_g, t_g, b_g, r_g), 1),
        (J("@e:1", i_l, "@loop", m_l, t_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, t_c, b_c, r_c), 3),
    ]
    PARTS["foundry"] = (27, [t_d, t_b, t_g, t_l, t_c], pats, "lead")
    return song(27, ch, pats, echo=26)

_foundry = foundry()

# ================================================================== THE ROOFTOP (arena)
# ~143 BPM, F minor: synthwave metal over a neon city.  A bright plucked arpeggio and a pad under
# a driving eighth-note bass, the riff palm-muted on the off-beats, the lead soaring over
# i - VI - III - VII; a breakdown with only the arpeggio, a heartbeat and the bell; the riff over
# double kick with the lead an octave up.
def rooftop():
    pats = {
        "ra": "@i:chug F1:1 F1 r F1 F1 r F1 F1 @i:power G#1:2 G1:2 @i:power C2:4",
        "rb": "@i:chug F1:1 F1 r F1 F1 r F1 F1 @i:power C#2:2 C2:2 @i:power D#2:4",
        "ba": "F1:2 F1 F1 F1 F1 F1 G#1:1 G1 C2:2",
        "bb": "F1:2 F1 F1 F1 F1 F1 C#2:1 C2 D#2:2",
    }
    riff_g = "[ra] [rb] [ra] [rb]"
    riff_b = "[ba] [bb] [ba] [bb]"
    run = lambda *n: " ".join("%s:1" % t for t in n)
    arp = lambda a, b, c, d: run(a, b, c, d, c, b, c, d) + " " + run(a, b, c, d, c, b, c, d)
    cyc = [arp("F4", "G#4", "C5", "F5"), arp("C#4", "F4", "G#4", "C#5"), arp("G#3", "C4", "D#4", "G#4"), arp("D#4", "G4", "A#4", "D#5")]
    # intro (4 bars): the arpeggio over the city, then the bass
    i_d = J("@i:kit r:48", D["roll"])
    i_b = "r:32 " + eighths("F1 F1")
    i_g = "r:64"
    i_l = J("@i:pluck", *cyc)
    i_c = "@i:pad F3:32 C#3:32"
    # main (8 bars): the riff, the arpeggio cycling over it
    m_d = drums("beat", "beat", "beat", "fill", "beat2", "beat2", "beat2", "fill")
    m_g, m_b = J(riff_g, riff_g), J(riff_b, riff_b)
    m_l = J("@i:pluck", *[c for c in cyc for _ in (0, 1)])
    m_c = "@i:pad F3:32 C#3:32 G#2:32 D#3:32"
    # theme (8 bars): i - VI - III - VII, the lead soaring
    chord = lambda r: "@i:power %s:4 @i:chug %s:2 %s:2 @i:power %s:8" % (r, r, r, r)
    t_g = J(*[chord(r) for r in "F1 F1 C#2 C#2 G#1 G#1 D#2 D#2".split()])
    t_b = eighths("F1 F1 C#2 C#2 G#1 G#1 D#2 D#2")
    t_d = drums("crashk", "beat", "beat", "beat", "crashk", "beat", "beat2", "fill")
    t_l = J("@i:lead @vib:14,12,16", "C5:8 F5:4 G#5:4", "G5:6 F5:2 C5:8", "C#5:4 F5:4 G#5:8", "A#5:6 G#5:2 F5:8",
            "D#5:4 G5:4 C6:8", "A#5:6 G#5:2 G5:8", "F5:4 G5:4 G#5:4 A#5:4", "C6:16")
    t_c = "@i:choir @v:100 F3:32 F3:32 D#3:32 D#3:32"
    # breakdown (8 bars): the arpeggio, a heartbeat, the bell
    b_d = J("@i:kit", x("k:2 k:2 r:12", 6), D["roll"], D["fill"])
    b_g = "r:112 @i:power F1:8 C2:8"
    b_b = "F1:64 r:48 C2:16"
    b_l = J("@i:pluck", *[c for c in cyc for _ in (0, 1)])
    b_c = J("@i:bell", x("F5:2 r:14", 6), x("C5:2 r:6", 4))
    # return (8 bars): double kick, the lead an octave up
    r_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "blast", "fill")
    r_g, r_b = J(riff_g, riff_g), J(riff_b, riff_b)
    r_l = J("@i:lead @vib:16,14,10", run("F5", "G#5", "C6", "F6", "C6", "G#5", "F5", "G#5"), "C6:8",
            "C#6:4 C6:4 G#5:8", run("G#5", "C6", "D#6", "G#6", "D#6", "C6", "G#5", "C6"), "D#6:8",
            "F6:4 D#6:4 C6:8", run("D#5", "G5", "A#5", "D#6", "F6", "D#6", "C6", "A#5"), "G5:8",
            "G#5:4 A#5:4 C6:4 C#6:4", "C6:4 A#5:4 G#5:4 G5:4", "F5:16")
    r_c = "@i:pad F3:32 C#3:32 G#2:32 D#3:32"
    ch = [
        (J(i_d, "@loop", m_d, t_d, b_d, r_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, t_b, b_b, r_b), 0),
        (J(i_g, "@loop", m_g, t_g, b_g, r_g), 1),
        (J("@e:1", i_l, "@loop", m_l, t_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, t_c, b_c, r_c), 3),
    ]
    PARTS["rooftop"] = (21, [t_d, t_b, t_g, t_l, t_c], pats, "lead")
    return song(21, ch, pats, echo=28)

_rooftop = rooftop()

# ================================================================== THE GRAVEYARD (arena theme)
def graveyard():
    """THE GRAVEYARD: horror-punk / deathrock.  G minor, ~160 BPM: a music box picking out the
    tune over the rain, a bell, then a driving down-picked riff, a gang-chorus "whoa" on the
    choir, and the lead a wavering theremin-like line (wide, slow vibrato).  A creeping
    half-time bridge with the bell tolling, and back in at full tilt"""
    pats = {
        "ra": "@i:chug G1:1 G1 G1 G1 G1 G1 @i:power A#1:2 @i:chug G1:1 G1 G1 G1 @i:power F1:2 D#1:2",
        "rb": "@i:chug G1:1 G1 G1 G1 G1 G1 @i:power A#1:2 @i:chug C2:1 C2 C2 C2 @i:power D2:4",
        "ba": "G1:1 G1 G1 G1 G1 G1 A#1:2 G1:1 G1 G1 G1 F1:2 D#1:2",
        "bb": "G1:1 G1 G1 G1 G1 G1 A#1:2 C2:1 C2 C2 C2 D2:4",
    }
    riff_g = "[ra] [rb] [ra] [rb]"
    riff_b = "[ba] [bb] [ba] [bb]"
    tune = ["G5:2 A#5:2 D6:4 C6:2 A#5:2 A5:4", "A#5:2 A5:2 G5:4 F#5:4 D5:4",
            "G5:2 A#5:2 D6:4 D#6:2 D6:2 C6:4", "A#5:2 A5:2 F#5:4 G5:8"]
    # intro (4 bars): the music box alone in the rain, a bell, a roll
    i_d = J("@i:kit r:48", D["roll"])
    i_b = "r:48 G1:8 D2:8"
    i_g = "r:64"
    i_l = J("@i:pluck", *tune)
    i_c = J("@i:bell", "G4:16 r:16 D4:16 r:16")
    # main (8 bars): the riff at full tilt, the music box over it
    m_d = drums("beat", "beat", "beat", "fill", "beat2", "beat2", "beat2", "fill")
    m_g, m_b = J(riff_g, riff_g), J(riff_b, riff_b)
    m_l = J("@i:pluck", *tune, *tune)
    m_c = "@i:pad G3:32 D#3:32 G3:32 D3:32"
    # chorus (8 bars): i - VI - III - VII, the gang "whoa" on the choir, the theremin wailing
    chord = lambda r: "@i:power %s:4 @i:chug %s:2 %s:2 @i:power %s:4 @i:chug %s:2 %s:2" % ((r,) * 6)
    c_g = J(*[chord(r) for r in "G1 G1 D#1 D#1 A#1 A#1 F1 F1".split()])
    c_b = eighths("G1 G1 D#1 D#1 A#1 A#1 F1 F1")
    c_d = drums("crashk", "beat", "beat", "beat", "crashk", "beat", "beat2", "fill")
    c_l = J("@i:lead @vib:24,20,6", "D5:8 G5:8", "F#5:4 G5:4 D#5:8", "D5:4 F5:4 A#5:8", "A5:6 G5:2 F5:8",
            "D5:8 G5:8", "A#5:4 A5:4 G5:8", "D#5:4 F5:4 G5:4 A5:4", "G5:16")
    c_c = "@i:choir @v:110 G3:16 A#3:16 D#3:16 G3:16 D3:16 F3:16 F3:16 A3:16"
    # bridge (8 bars): half time, the bell tolls, the music box creeps
    b_d = J("@i:kit", x("k:4 r:4 s:4 r:4", 6), D["roll"], D["fill"])
    b_g = "@i:power G1:32 D#1:32 r:32 @i:power D2:16 @i:chug D2:2 D2 D2 D2 D2 D2 D2 D2"
    b_b = "G1:32 D#1:32 C2:32 D2:32"
    b_l = J("@i:pluck", "G5:4 r:4 D5:4 r:4", "D#5:4 r:4 C5:4 r:4", "A#4:4 r:4 G4:4 r:4", "F#4:16",
            "G5:4 r:4 D5:4 r:4", "D#5:4 r:4 D5:4 r:4", "C5:4 r:4 A4:4 r:4", "F#4:16")
    b_c = J("@i:bell", x("G4:4 r:12", 8))
    # return (8 bars): double kick, the theremin an octave up over the riff
    r_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "blast", "fill")
    r_g, r_b = J(riff_g, riff_g), J(riff_b, riff_b)
    r_l = J("@i:lead @vib:24,20,6", "D6:8 G6:8", "F#6:4 G6:4 D#6:8", "D6:4 F6:4 A#6:8", "A6:6 G6:2 F6:8",
            "D6:8 G6:8", "A#6:4 A6:4 G6:8", "F#6:4 G6:4 A6:4 F#6:4", "G6:16")
    r_c = "@i:choir @v:110 G3:32 D#3:32 A#3:32 D3:32"
    ch = [
        (J(i_d, "@loop", m_d, c_d, b_d, r_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, c_b, b_b, r_b), 0),
        (J(i_g, "@loop", m_g, c_g, b_g, r_g), 1),
        (J("@e:1", i_l, "@loop", m_l, c_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, c_c, b_c, r_c), 3),
    ]
    PARTS["graveyard"] = (19, [c_d, c_b, c_g, c_l, c_c], pats, "lead")
    return song(19, ch, pats, echo=30)

_graveyard = graveyard()

# ================================================================== AEGIS-09 (fighter theme)
def aegis():
    """AEGIS-09: cold, precise machine metal.  B minor (with the flat second), ~136 BPM:
    a bell arpeggio cycling in groups of three against the four of the bar like a machine
    out of phase with the music, staccato sixteenth bass, stop-start chugs locked to the kick,
    a clean high lead with almost no vibrato; the override section: double time, everything
    at once"""
    pats = {
        "ra": "@i:chug B1:1 B1 r:2 B1:1 r B1 B1 @i:power C2:2 r:2 @i:chug B1:1 B1 B1 B1",
        "rb": "@i:chug B1:1 B1 r:2 B1:1 r B1 B1 @i:power G1:2 F#1:2 @i:power D2:4",
        "ba": "B0:1 B0 r:2 B0:1 r B0 B0 C1:2 r:2 B0:1 B0 B0 B0".replace("B0", "B1").replace("C1", "C2"),
        "bb": "B0:1 B0 r:2 B0:1 r B0 B0 G0:2 F#0:2 D1:4".replace("B0", "B1").replace("G0", "G1").replace("F#0", "F#1").replace("D1", "D2"),
    }
    riff_g = "[ra] [rb] [ra] [rb]"
    riff_b = "[ba] [bb] [ba] [bb]"
    run = lambda *n: " ".join("%s:1" % t for t in n)
    three = lambda a, b, c: run(*([a, b, c] * 5 + [a]))          # threes against the bar: 16 steps
    cyc = [three("B4", "F#5", "D5"), three("C5", "G5", "E5"), three("G4", "D5", "B4"), three("F#4", "C#5", "A4")]
    # intro (4 bars): the bell machine alone, then the kick locks on
    i_d = J("@i:kit r:32", x("k:4", 4), D["roll"])
    i_b = "r:48 " + x("B1:1", 16)
    i_g = "r:64"
    i_l = J("@i:bell", *cyc)
    i_c = "@i:pad B2:32 C3:32"
    # main (8 bars): the riff, the bell machine running over it
    m_d = drums("beat", "beat", "beat", "fill", "beat2", "beat2", "beat2", "fill")
    m_g, m_b = J(riff_g, riff_g), J(riff_b, riff_b)
    m_l = J("@i:bell", *[c for c in cyc for _ in (0, 1)])
    m_c = "@i:pad B2:32 C3:32 G2:32 F#2:32"
    # theme (8 bars): i - bII - VI - V, the lead clean and exact
    chord = lambda r: "@i:power %s:4 @i:chug %s:1 %s r:2 @i:power %s:8" % (r, r, r, r)
    t_g = J(*[chord(r) for r in "B1 B1 C2 C2 G1 G1 F#1 F#1".split()])
    t_b = " ".join(x("%s:1" % r, 16) for r in "B1 B1 C2 C2 G1 G1 F#1 F#1".split())
    t_d = drums("crashk", "beat", "beat", "beat", "crashk", "beat", "beat2", "fill")
    t_l = J("@i:lead @vib:4,30,10", "F#5:4 B5:4 C6:8", "B5:4 F#5:4 D5:8", "E5:4 G5:4 C6:8", "B5:2 C6:2 B5:4 G5:8",
            "D5:4 G5:4 B5:8", "A5:4 G5:4 D5:8", "C#5:4 F#5:4 A#5:4 C#6:4", "B5:16")
    t_c = "@i:choir @v:100 B3:32 C4:32 B3:32 A#3:32"
    # system override (8 bars): double time - blast and double kick, the bell machine and the lead together
    r_d = drums("blast", "blast", "dbl", "dbl2", "blast", "blast", "dbl", "fill")
    r_g, r_b = J(riff_g, riff_g), J(riff_b, riff_b)
    r_l = J("@i:lead @vib:4,30,10", run("B5", "C6", "D6", "F#6", "D6", "C6", "B5", "F#5"), "B5:8",
            "C6:4 B5:4 G5:8", run("G5", "B5", "D6", "G6", "D6", "B5", "G5", "D5"), "G5:8",
            "F#5:4 G5:4 A#5:8", run("B5", "D6", "F#6", "B6", "F#6", "D6", "B5", "F#5"), "D6:8",
            "C#6:4 D6:4 E6:4 F#6:4", "F#6:4 C#6:4 A#5:4 F#5:4", "B5:16")
    r_c = J("@i:bell", *[c for c in cyc for _ in (0, 1)])
    # breakdown (8 bars): systems idle - a heartbeat kick and the machine ticking
    b_d = J("@i:kit", x("k:2 r:14", 6), D["roll"], D["fill"])
    b_g = "r:112 @i:power B1:8 F#1:8"
    b_b = "B1:64 r:48 F#1:16"
    b_l = J("@i:bell", x("B5:1 r:7", 8), x("F#5:1 r:3", 16))
    b_c = "@i:choir @v:96 B3:32 C4:32 D4:32 C#4:32"
    ch = [
        (J(i_d, "@loop", m_d, t_d, b_d, r_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, t_b, b_b, r_b), 0),
        (J(i_g, "@loop", m_g, t_g, b_g, r_g), 1),
        (J("@e:1", i_l, "@loop", m_l, t_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, t_c, b_c, r_c), 3),
    ]
    PARTS["aegis"] = (22, [t_d, t_b, t_g, t_l, t_c], pats, "lead")
    return song(22, ch, pats, echo=24)

_aegis = aegis()

# ================================================================== THE SOVEREIGN (phase I)
def sovereign():
    """THE SOVEREIGN, phase I - The Emperor: imperial and ominous.  D harmonic minor (the C#
    leading note, the flat sixth Bb), ~115 BPM: a processional - an organ holding court, a
    choir intoning, heavy industrial hits (kick and tom on the beat, like doors closing), a
    deep synth bass pacing underneath, the lead a cold, slow fanfare.  Holds back: phase II
    takes the fight over to the full metal boss theme"""
    pats = {
        "pr": "D1:4 D1:2 r:2 D1:2 r:2 A1:4",
        "pr2": "A#0:4 A#0:2 r:2 A#0:2 r:2 A1:4",
        "gc": "@i:power D2:4 r:4 @i:chug D2:1 D2 r:2 @i:power C#2:4",
        "gc2": "@i:power A#1:4 r:4 @i:chug A#1:1 A#1 r:2 @i:power A1:4",
    }
    pats = {k: v.replace("A#0", "A#1") for k, v in pats.items()}
    proc_b = "[pr] [pr] [pr2] [pr2]"
    proc_g = "[gc] [gc] [gc2] [gc2]"
    hits = lambda n: x("k:4 r:4 t4:4 r:4", n)
    # intro (4 bars): the court falls silent - organ, a single toll, the choir drawing breath
    i_d = J("@i:kit", x("k:8 r:8", 3), D["tomfill"])
    i_b = "D1:64"
    i_g = "r:64"
    i_l = "@i:bell D4:16 r:16 A3:16 r:16"
    i_c = "@i:organ D3:32 C#3:32"
    # procession (8 bars): the industrial hits, the bass pacing, the organ holding court
    m_d = J("@i:kit", hits(7), D["fill"])
    m_b = J(proc_b, proc_b)
    m_g = "r:128"
    m_l = J("@i:bell", x("D4:16 r:16", 4))
    m_c = "@i:organ D3:32 D3:32 A#2:32 A2:32"
    # the decree (8 bars): the cold fanfare on lead, the guitars entering under it
    t_d = drums("half", "half", "half", "fill", "half", "half", "halfb", "fill")
    t_b = J(proc_b, proc_b)
    t_g = J(proc_g, proc_g)
    t_l = J("@i:lead @vib:16,14,8", "D5:8 A4:8", "A#4:12 A4:4", "G4:8 A4:8", "C#5:16", "D5:8 F5:8", "E5:12 D5:4", "C#5:8 E5:8", "D5:16")
    t_c = "@i:choir @v:100 D3:32 D3:32 A#2:32 A2:32"
    # the court (8 bars): near-silence - the choir alone over the pacing bass, a toll
    b_d = J("@i:kit", x("k:4 r:12", 6), D["tomfill"], D["fill"])
    b_b = J(proc_b, proc_b)
    b_g = "r:128"
    b_l = J("@i:bell", x("D4:16 r:16", 4))
    b_c = "@i:choir @v:116 D3:32 F3:32 E3:32 C#3:32"
    # the edict (8 bars): everything, the fanfare an octave up
    r_d = drums("dbl", "dbl", "dbl", "fill", "dbl", "dbl", "dbl2", "fill")
    r_b = J(proc_b, proc_b)
    r_g = J(proc_g, proc_g)
    r_l = J("@i:lead @vib:16,14,8", "D5:8 F5:8", "E5:12 D5:4", "C#5:8 E5:8", "A5:16", "A#5:8 A5:8", "G5:12 F5:4", "E5:8 C#5:8", "D5:16")
    r_c = "@i:organ D3:32 D3:32 A#2:32 A2:32"
    ch = [
        (J(i_d, "@loop", m_d, t_d, b_d, r_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, t_b, b_b, r_b), 0),
        (J(i_g, "@loop", m_g, t_g, b_g, r_g), 1),
        (J("@e:1", i_l, "@loop", m_l, t_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, t_c, b_c, r_c), 3),
    ]
    PARTS["sovereign"] = (26, [t_d, t_b, t_g, t_l, t_c], pats, "lead")
    return song(26, ch, pats, echo=36)

_sovereign = sovereign()

def sovereign3():
    """THE SOVEREIGN, phase III - Beyond Reality: heavy metal, overwhelming.  D harmonic minor
    at ~170 BPM: blast beats and double kick, tremolo-picked guitars, the choir at full voice,
    and his cold processional fanfare (phase I) torn into a shrieking lead an octave up"""
    pats = {
        "tr": "@i:chug D2:1 D#2 D2 D#2 D2 D#2 D2 D#2 A#1 A1 A#1 A1 C#2 D2 C#2 D2",
        "btr": "D1:2 D1 D1 D1 A#1 A#1 C#1 C#1",
        "rA": "@i:power D2:4 @i:chug D2:1 D2 D2 D2 @i:power A#1:2 A1:2 @i:chug D2:1 D2 @i:power C#2:2",
        "bA": "D1:4 D1:1 D1 D1 D1 A#1:2 A1:2 D1:1 D1 C#1:2",
    }
    # the onslaught (8 bars): blast beats under the tremolo riff, the choir at full
    o_d = drums("blast", "blast", "blast", "dbl2", "blast", "blast", "blast", "fill")
    o_b, o_g = "[btr]*8", "[tr]*8"
    o_l = "r:128"
    o_c = J("@i:choir @v:127 @vib:6,10,20", "D4:16 D4:16 A#3:16 A3:16 D4:16 F4:16 E4:16 C#4:16")
    # the edict (8 bars): the fanfare shrieked over the gallop of the riff
    e_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "dbl", "fill")
    e_b, e_g = "[bA]*8", "[rA]*8"
    e_l = J("@i:lead @vib:14,12,20", "D6:8 A5:8", "A#5:12 A5:4", "G5:8 A5:8", "C#6:16",
            "D6:8 F6:8", "E6:12 D6:4", "C#6:4 D6:4 E6:4 C#6:4", "D6:16")
    e_c = "@i:orch D3:4 r:12 D3:4 r:12 A#2:4 r:12 A2:4 r:12 D3:4 r:12 F3:4 r:12 E3:4 r:12 C#3:4 r:12"
    # the end of all things (8 bars): power chords stepping down the scale, the lead climbing
    cb = lambda r: "@i:power %s:4 @i:chug %s:2 %s:2 @i:power %s:4 @i:chug %s:2 %s:2" % ((r,) * 6)
    c_g = J(*[cb(r) for r in "D2 C#2 A#1 A1 G1 A1 A#1 C#2".split()])
    c_b = eighths("D1 C#1 A#1 A1 G1 A1 A#1 C#1")
    c_d = drums("crashk", "dbl", "dbl", "dbl2", "crashk", "dbl", "blast", "fill")
    c_l = J("@i:lead @vib:14,12,20", "D5:2 E5:2 F5:2 G5:2 A5:4 A#5:4", "A5:8 G5:4 F5:4", "E5:2 F5:2 G5:2 A5:2 A#5:4 C#6:4", "D6:16",
            "F6:4 E6:4 D6:4 C#6:4", "A#5:8 A5:8", "G5:2 A5:2 A#5:2 C#6:2 D6:4 E6:4", "D6:16")
    c_c = "@i:choir @v:120 D4:16 C#4:16 A#3:16 A3:16 G3:16 A3:16 A#3:16 C#4:16"
    ch = [
        (J("@i:kit @loop", o_d, e_d, c_d), 0),
        (J("@i:bass @loop", o_b, e_b, c_b), 0),
        (J("@loop", o_g, e_g, c_g), 1),
        (J("@e:1 @loop", o_l, e_l, c_l), 2),
        (J("@e:1 @loop", o_c, e_c, c_c), 3),
    ]
    return song(18, ch, pats, echo=30)

_sovereign3 = sovereign3()

# ================================================================== MALACHI (fighter theme)
def malachi():
    """MALACHI: funeral doom.  D phrygian (D Eb F G A Bb C), ~100 BPM played half-time: a
    death knell tolling over an organ, riffs that land like the flail - a crushing chord, a
    long ring, a slow drag down a semitone; a chanted choir; the lead a slow, wide-vibrato
    dirge.  Then the march to the scaffold: a gallop under the riff, everything at once"""
    pats = {
        "ra": "@i:power D1:6 r:2 @i:chug D1:1 D1 r:2 @i:power D#1:4",
        "rb": "@i:power D1:6 r:2 @i:chug D1:1 D1 @i:power A#1:2 A1:4",
        "ba": "D1:6 r:2 D1:1 D1 r:2 D#1:4",
        "bb": "D1:6 r:2 D1:1 D1 A#1:2 A1:4",
    }
    riff_g = "[ra] [rb] [ra] [rb]"
    riff_b = "[ba] [bb] [ba] [bb]"
    knell = lambda n: x("D4:8 r:8", n)                                   # the death knell, a bar at a time
    # intro (4 bars): the knell alone over the organ; the doors of the crypt
    i_d = J("@i:kit", x("k:8 r:8", 3), D["tomfill"])
    i_b = "D1:64"
    i_g = "r:48 @i:power D1:16"
    i_l = J("@i:bell", knell(4))
    i_c = "@i:organ D3:32 D#3:32"
    # riff (8 bars): crushing, half-time; the knell keeps tolling
    m_d = drums("half", "half", "half", "halfb", "half", "half", "halfb", "fill")
    m_g, m_b = J(riff_g, riff_g), J(riff_b, riff_b)
    m_l = J("@i:bell", knell(8))
    m_c = "@i:organ D3:32 A#2:32 D3:32 A2:32"
    # dirge (8 bars): the lead, slow and wide, over D - Eb - Bb - A; the choir chanting
    chord = lambda r: "@i:power %s:12 @i:chug %s:1 %s r:2" % (r, r, r)
    t_g = J(*[chord(r) for r in "D1 D1 D#1 D#1 A#1 A#1 A1 A1".split()])
    t_b = " ".join("%s:16" % r for r in "D1 D1 D#1 D#1 A#1 A#1 A1 A1".split())
    t_d = drums("crashk", "half", "half", "halfb", "crashk", "half", "halfb", "fill")
    t_l = J("@i:lead @vib:20,16,6", "A4:8 A#4:8", "A4:16", "G4:8 A#4:8", "D5:16", "C5:8 A#4:8", "A4:8 F4:8", "G4:8 E4:8", "D4:16")
    t_c = "@i:choir @v:100 D3:32 D#3:32 A#2:32 A2:32"
    # the scaffold (8 bars): near-silence - the knell, a heartbeat kick, the chain dragging (toms)
    b_d = J("@i:kit", x("k:4 r:12", 4), x("k:4 r:4 t4:2 t4:2 r:4", 2), D["tomfill"], D["fill"])
    b_g = "r:96 @i:power D#1:16 D1:16"
    b_b = "D1:64 r:32 D#1:16 D1:16"
    b_l = J("@i:bell", knell(8))
    b_c = "@i:choir @v:110 D3:32 F3:32 D#3:32 D3:32"
    # the march (8 bars): a gallop under the riff, the lead over it all
    r_d = drums("gallop", "gallop", "gallop", "fill", "gallop", "gallop", "dbl", "fill")
    r_g, r_b = J(riff_g, riff_g), J(riff_b, riff_b)
    r_l = J("@i:lead @vib:20,16,6", "D5:8 D#5:8", "D5:16", "A#4:8 C5:8", "A4:16", "D5:8 F5:8", "D#5:8 D5:8", "A4:8 A#4:8", "D5:16")
    r_c = "@i:organ D3:32 A#2:32 D3:32 A2:32"
    ch = [
        (J(i_d, "@loop", m_d, t_d, b_d, r_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, t_b, b_b, r_b), 0),
        (J(i_g, "@loop", m_g, t_g, b_g, r_g), 1),
        (J("@e:1", i_l, "@loop", m_l, t_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, t_c, b_c, r_c), 3),
    ]
    PARTS["malachi"] = (30, [t_d, t_b, t_g, t_l, t_c], pats, "lead")
    return song(30, ch, pats, echo=30)

_malachi = malachi()

# ================================================================== KATO (fighter theme)
# 150 BPM, A in-scale (A Bb D E F): ninja industrial.  A shakuhachi-like reed bends over a
# low drone and ticking hats; a skittering palm-muted riff, the koto pluck answering; the
# theme on lead over i - bII - iv - v; a near-silent breakdown, only the reed, the bell and
# the toms circling (the phantom in the room); the riff again over blast beats.
def kato():
    pats = {
        "ra": "@i:chug A1:1 A1 A1 A1 @i:power A#1:2 @i:chug A1:1 A1 @i:power D2:2 @i:chug A1:1 A1 @i:power E2:2 F2:2",
        "rb": "@i:chug A1:1 A1 A1 A1 @i:power A#1:2 A1:2 @i:chug A1:1 A1 @i:power F2:2 E2:4",
        "ba": "A1:1 A1 A1 A1 A#1:2 A1:1 A1 D2:2 A1:1 A1 E2:2 F2:2",
        "bb": "A1:1 A1 A1 A1 A#1:2 A1:2 A1:1 A1 F2:2 E2:4",
    }
    riff_g = "[ra] [rb] [ra] [rb]"
    riff_b = "[ba] [bb] [ba] [bb]"
    run = lambda *n: " ".join("%s:1" % t for t in n)
    koto = lambda a, b, c, d: run(a, b, c, d, b, c, a, b) + " " + run(a, b, c, d, b, c, a, b)
    # intro (4 bars): the reed's call over a drone, hats ticking
    i_d = J("@i:kit", x("h:2 h h h h h h h", 3), D["roll"])
    i_b = "A1:64"
    i_g = "r:64"
    i_l = "@i:reed @vib:10,18,12 A4:8 -:4 A#4:4 A4:16 E5:8 D5:4 A#4:4 A4:16"
    i_c = "@i:pad A2:32 A#2:32"
    # main riff (8 bars), the koto answering in the second half
    m_d = drums("gallop", "gallop", "gallop", "fill", "gallop", "gallop", "gallop", "fill")
    m_g, m_b = J(riff_g, riff_g), J(riff_b, riff_b)
    m_l = J("@i:pluck r:64", koto("A4", "A#4", "D5", "E5"), koto("A#4", "D5", "E5", "F5"),
            koto("D4", "E4", "F4", "A4"), koto("E4", "F4", "A4", "A#4"))
    m_c = "@i:pad A2:32 A#2:32 D3:32 E3:32"
    # theme (8 bars): i - bII - iv - v, two bars each
    chord = lambda r: "@i:power %s:4 @i:chug %s:2 %s:2 @i:power %s:8" % (r, r, r, r)
    t_g = J(*[chord(r) for r in "A1 A1 A#1 A#1 D2 D2 E2 E2".split()])
    t_b = eighths("A1 A1 A#1 A#1 D2 D2 E2 E2")
    t_d = drums("crashk", "beat", "beat", "beat", "crashk", "beat", "beat", "fill")
    t_l = J("@i:lead @vib:14,14,16", "A4:4 A#4:4 E5:8", "D5:6 A#4:2 A4:8", "A#4:4 D5:4 F5:8", "E5:6 D5:2 A#4:8",
            "D5:4 E5:4 A5:8", "A#5:6 A5:2 F5:8", "E5:4 F5:4 E5:4 D5:4", "E5:16")
    t_c = "@i:choir @v:104 A3:32 A#3:32 D4:32 E4:32"
    # breakdown (8 bars): almost nothing - the reed, the bell, toms circling
    b_d = J("@i:kit", x("t4:4 r:4 t3:4 r:4", 6), x("t4:2 t3 t2 t1", 4))
    b_g = "r:128"
    b_b = "A1:64 A#1:64"
    b_l = "@i:reed @vib:10,18,12 A4:16 -:8 A#4:8 E5:16 D5:8 A#4:8 A4:32 r:32"
    b_c = J("@i:bell", x("A5:4 r:12 E5:4 r:12", 4))
    # return (8 bars): the riff over blast beats, the lead running the scale down
    r_d = drums("blast", "blast", "dbl", "dbl2", "blast", "blast", "dbl", "fill")
    r_g, r_b = J(riff_g, riff_g), J(riff_b, riff_b)
    r_l = J("@i:lead @vib:16,16,10", run("F5", "E5", "D5", "A#4", "A4", "A#4", "D5", "E5"), "F5:8",
            "E5:4 D5:4 A#4:8", run("A5", "F5", "E5", "D5", "A#4", "A4", "A#4", "D5"), "E5:8",
            "F5:4 E5:4 D5:8", run("A4", "A#4", "D5", "E5", "F5", "A5", "A#5", "A5"), "F5:8",
            "E5:4 F5:4 A5:4 A#5:4", "A5:4 F5:4 E5:4 A#4:4", "A4:16")
    r_c = "@i:pad A2:32 A#2:32 D3:32 E3:32"
    ch = [
        (J(i_d, "@loop", m_d, t_d, b_d, r_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, t_b, b_b, r_b), 0),
        (J(i_g, "@loop", m_g, t_g, b_g, r_g), 1),
        (J("@e:1", i_l, "@loop", m_l, t_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, t_c, b_c, r_c), 3),
    ]
    PARTS["kato"] = (20, [t_d, t_b, t_g, t_l, t_c], pats, "lead")
    return song(20, ch, pats, echo=22)

_kato = kato()

def vark():
    """VARK: alien industrial.  E phrygian dominant (E F G# A B C D), about 158 BPM: a machine
    pulse of chugs and toms, a dissonant tritone stab, the choir as something vast and
    inhuman; the lead a bent, snarling line"""
    pats = {
        "ra": "@i:chug E1:1 E1 r E1 E1 r E1 E1 @i:power F1:2 @i:chug E1:1 E1 @i:power A#1:4",
        "rb": "@i:chug E1:1 E1 r E1 E1 r E1 E1 @i:power G#1:2 A1:2 @i:power F1:4",
        "ba": "E1:1 E1 r E1 E1 r E1 E1 F1:2 E1:1 E1 A#1:4",
        "bb": "E1:1 E1 r E1 E1 r E1 E1 G#1:2 A1:2 F1:4",
    }
    riff_g = "[ra] [rb] [ra] [rb]"
    riff_b = "[ba] [bb] [ba] [bb]"
    # intro (4 bars): a pulse in the dark, toms, a far choir
    i_d = J("@i:kit", x("k:4 t4:2 t4:2 k:4 t3:4", 3), D["roll"])
    i_b = "E1:2 r:2 E1:2 r:2 E1:2 r:2 E1:2 r:2 E1:2 r:2 E1:2 r:2 E1:2 r:2 F1:4 E1:32"
    i_g = "r:48 @i:power A#1:16"
    i_l = "@i:reed @vib:20,24,6 E4:8 -:4 F4:4 E4:16 B4:8 A#4:8 E4:16"
    i_c = "@i:choir @v:96 E3:32 F3:32"
    # machine (8 bars): the riff, the bell clanking on the offbeats
    m_d = drums("beat", "beat", "beat", "fill", "dbl", "dbl", "dbl", "fill")
    m_g, m_b = J(riff_g, riff_g), J(riff_b, riff_b)
    m_l = J("@i:bell", x("r:2 E5:2 r:2 E5:2 r:2 F5:2 r:2 A#4:2", 8))
    m_c = "@i:pad E2:32 F2:32 E2:32 A#2:32"
    # hunt (8 bars): E - F - G# - F, the lead snarling over it
    chord = lambda r: "@i:power %s:4 @i:chug %s:1 %s %s %s @i:power %s:8" % (r, r, r, r, r, r)
    t_g = J(*[chord(r) for r in "E1 E1 F1 F1 G#1 G#1 F1 F1".split()])
    t_b = eighths("E1 E1 F1 F1 G#1 G#1 F1 F1")
    t_d = drums("crashk", "beat", "beat", "beat", "crashk", "beat", "beat", "fill")
    t_l = J("@i:lead @vib:18,20,10", "E5:4 F5:4 G#5:8", "F5:6 E5:2 B4:8", "C5:4 B4:4 A#4:8", "B4:6 C5:2 E5:8",
            "G#5:4 A5:4 B5:8", "C6:6 B5:2 G#5:8", "A5:4 G#5:4 F5:4 E5:4", "F5:16")
    t_c = "@i:choir @v:108 E3:32 F3:32 G#3:32 F3:32"
    # breakdown (8 bars): breath, the pulse, the tell before the drop
    b_d = J("@i:kit", x("k:8 t4:4 t3:4", 6), x("t4:2 t3 t2 t1", 4))
    b_g = "r:96 @i:power A#1:8 F1:8 E1:16"
    b_b = "E1:64 F1:64"
    b_l = "@i:reed @vib:20,24,6 E4:16 -:8 F4:8 B4:16 A#4:16 E4:32 r:32"
    b_c = J("@i:bell", x("E5:4 r:12 A#4:4 r:12", 4))
    # frenzy (8 bars): blast beats, the lead tearing up and down the scale
    run = lambda *n: " ".join("%s:1" % t for t in n)
    r_d = drums("blast", "blast", "dbl", "dbl2", "blast", "blast", "dbl", "fill")
    r_g, r_b = J(riff_g, riff_g), J(riff_b, riff_b)
    r_l = J("@i:lead @vib:18,20,8", run("E5", "F5", "G#5", "A5", "B5", "C6", "B5", "G#5"), "A5:8",
            "G#5:4 F5:4 E5:8", run("B5", "A5", "G#5", "F5", "E5", "F5", "G#5", "A5"), "B5:8",
            "C6:4 B5:4 G#5:8", run("E5", "G#5", "B5", "C6", "D6", "C6", "B5", "G#5"), "A5:8",
            "G#5:4 A5:4 B5:4 C6:4", "B5:4 G#5:4 F5:4 C5:4", "E5:16")
    r_c = "@i:pad E2:32 F2:32 E2:32 A#2:32"
    ch = [
        (J(i_d, "@loop", m_d, t_d, b_d, r_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, t_b, b_b, r_b), 0),
        (J(i_g, "@loop", m_g, t_g, b_g, r_g), 1),
        (J("@e:1", i_l, "@loop", m_l, t_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, t_c, b_c, r_c), 3),
    ]
    PARTS["vark"] = (19, [t_d, t_b, t_g, t_l, t_c], pats, "lead")
    return song(19, ch, pats, echo=26)

_vark = vark()

# ================================================================== BJORN HALVORSEN
# 136 BPM, A minor with the Dorian sixth (F#): Viking melodic death metal.  Signature: a war
# horn (low brass, A - E) and a galloping riff under a chanted choir.  Horn call over war
# drums; the gallop riff; the hook, a battle hymn on lead guitar (i - VII - VI - VII); the
# shield wall: half time, the choir chants over orchestra hits; the riff with the horn over it.
def bjorn():
    pats = {
        "ga": "@i:chug A1:2 A1:1 A1:1 A1:2 A1:1 A1:1 @i:power C2:2 @i:chug A1:1 A1:1 @i:power D2:2 E2:2",
        "gb": "@i:chug A1:2 A1:1 A1:1 A1:2 A1:1 A1:1 @i:power G1:4 F#1:4",
        "ba": "A1:2 A1:1 A1:1 A1:2 A1:1 A1:1 C1:2 A1:2 D1:2 E1:2",
        "bb": "A1:2 A1:1 A1:1 A1:2 A1:1 A1:1 G1:4 F#1:4",
        "hey": "@i:orch A3:2 r:6 A3:2 r:2 A3:2 r:2",
    }
    horn = "A2:8 -:4 E3:4 A2:12 r:4 G2:4 A2:4 C3:4 D3:4 E3:16"
    i_d = J("@i:kit", drums("tribal", "tribal", "tribal", "tomfill"))
    i_b = "A1:64"
    i_g = "r:64"
    i_l = J("@i:brass @vib:6,10,20", horn)
    i_c = "@i:choir @v:100 A3:32 E3:32"
    riff_g, riff_b = "[ga] [gb] [ga] [gb]", "[ba] [bb] [ba] [bb]"
    m_d = drums("gallop", "gallop", "gallop", "dbl", "gallop", "gallop", "gallop", "fill")
    m_g, m_b = J(riff_g, riff_g), J(riff_b, riff_b)
    m_l = "r:128"
    m_c = "[hey]*8"
    chord = lambda r: "@i:power %s:6 @i:chug %s:1 %s:1 @i:power %s:8" % (r, r, r, r)
    roots = "A1 A1 G1 G1 F1 F1 G1 E1"
    h_g = J(*[chord(r) for r in roots.split()])
    h_b = eighths("A1 A1 G1 G1 F1 F1 G1 E1")
    h_d = drums("crashk", "dbl", "dbl", "dbl2", "crashk", "dbl", "dbl", "fill")
    h_l = J("@i:lead @vib:12,14,16", "E5:4 A5:4 C6:4 B5:4", "A5:8 G5:4 E5:4", "D5:4 G5:4 B5:4 A5:4", "G5:8 F#5:4 D5:4",
            "C5:4 F5:4 A5:4 G5:4", "F5:8 E5:4 C5:4", "D5:4 E5:4 F#5:4 G5:4", "G#5:8 -:4~B5:2 -:4")
    h_c = "@i:choir @v:112 A3:32 G3:32 F3:32 G3:16 E3:16"
    b_d = drums("half", "halfb", "half", "halfb", "half", "halfb", "tomfill", "fill")
    b_g = "@i:power A1:16 r:16 C2:16 r:16 A1:16 r:16 G1:16 E1:16"
    b_b = "A1:16 r:16 C1:16 r:16 A1:16 r:16 G1:16 E1:16"
    b_l = J("@i:choir @vib:4,10,30", x("A3:4 r:4 A3:2 A3:2 r:4", 4), "C4:8 B3:8 A3:16 G3:16 E3:16")
    b_c = J("@i:orch", x("A3:2 r:14", 3), "C4:2 r:6 C4:2 r:6", x("A3:2 r:14", 2), "G3:2 r:14", "E3:2 r:6 E3:2 r:6")
    r_l = J("@i:brass @vib:6,10,20", horn, "r:64")
    ch = [
        (J(i_d, "@loop", m_d, h_d, b_d, m_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, h_b, b_b, m_b), 0),
        (J(i_g, "@loop", m_g, h_g, b_g, m_g), 1),
        (J("@e:1", i_l, "@loop", m_l, h_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, h_c, b_c, m_c), 3),
    ]
    PARTS["bjorn"] = (22, [h_d, h_b, h_g, h_l, h_c], pats, "lead")
    return song(22, ch, pats, echo=24)

_bjorn = bjorn()

# ================================================================== DIEGO SANTOS
# 150 BPM, G Phrygian dominant (G Ab B C D Eb F): arena wrestling with Latin metal.  Signature:
# a tom groove in 3-3-2 with the bass, brass-like stabs.  Fanfare intro; the 3-3-2 riff; a
# trumpet-like brass hook; an Andalusian descent (Cm - Bb - Ab - G) with a guitar line; a
# chair-slam breakdown (metal hits, the crowd); the riff with the fanfare.
def diego():
    pats = {
        "rA": "@i:chug G2:1 G2 G2 >G2 G2 G2 @i:power Ab2:2 @i:chug G2:1 G2 G2 @i:power B2:3 C3:2",
        "rB": "@i:chug G2:1 G2 G2 G2 G2 G2 @i:power F2:2 Eb2:2 D2:2 @i:chug G2:1 G2 G2 G2",
        "bA": "G1:3 G1:3 G1:2 Ab1:2 G1:3 B1:3",
        "bB": "G1:3 G1:3 G1:2 F1:2 Eb1:2 D1:2 G1:2",
        "dA": "k:2 t3:1 t3:1 s:2 k:1 t2:1 k:2 t3:1 t3:1 s:2 t2:1 t1:1",
        "stab": "@i:orch G3:2 r:4 G3:2 r:2 Ab3:2 G3:4",
        "slam": "@i:kit r:8 m:4 r:4",
    }
    fan = "G4:4 Ab4:2 B4:2 C5:4 D5:4 Eb5:6 D5:2 C5:4 B4:4 Ab4:4 G4:12"
    i_d = J("@i:kit [dA]*3", D["fill"])
    i_b = "@i:bass [bA] [bB] [bA] [bB]"
    i_g = "r:64"
    i_l = J("@i:brass @vib:8,12,20", fan, "r:16")
    i_c = J("@i:orch @v:116 G3:2 r:6 Ab3:2 r:6 G3:2 r:6 B3:2 r:2 C4:4 [stab]*2")
    m_d = J("[dA]*7", D["fill"])
    m_b = "[bA] [bB] [bA] [bB] [bA] [bB] [bA] [bB]"
    m_g = "[rA] [rB] [rA] [rB] [rA] [rB] [rA] [rB]"
    m_l = "r:128"
    m_c = "[stab]*8"
    chord = lambda r: "@i:power %s:4 @i:chug %s:2 %s:2 @i:power %s:4 @i:chug %s:2 %s:2" % (r, r, r, r, r, r)
    roots = "G2 Ab2 G2 C3 Bb2 Ab2 G2 G2"
    h_g = J(*[chord(r) for r in roots.split()])
    h_b = eighths("G1 Ab1 G1 C2 Bb1 Ab1 G1 G1")
    h_d = J(D["crashk"], "[dA] [dA] [dA]", D["crashk"], "[dA] [dA]", D["fill"])
    h_l = J("@i:brass @vib:10,12,16", "D5:2 Eb5:2 D5:2 C5:2 B4:4 G4:4", "Ab4:2 C5:2 Eb5:4 D5:2 C5:2 Ab4:4",
            "B4:4 D5:4 G5:4 F5:2 Eb5:2", "Eb5:8 D5:4 C5:4", "D5:4 F5:4 Bb5:4 Ab5:2 G5:2", "Ab5:4 G5:2 F5:2 Eb5:4 C5:4",
            "B4:2 C5:2 D5:4 Eb5:4 D5:4", "B4:4 -:4~C5:2 -:8")
    h_c = J(*["@i:orch %s3:2 r:4 %s3:2 r:8" % (r[:-1], r[:-1]) for r in roots.split()])
    gal = lambda r: x("%s:2 %s:1 %s:1" % (r, r, r), 4)
    a_roots = "C2 Bb1 Ab1 G1 C2 Bb1 Ab1 G1"
    a_g = J("@i:chug", *[gal(r) for r in a_roots.split()])
    a_b = eighths("C2 Bb1 Ab1 G1 C2 Bb1 Ab1 G1")
    a_d = drums("gallop", "gallop", "gallop", "dbl", "gallop", "gallop", "dbl", "fill")
    a_l = J("@i:lead @vib:12,14,20", "G5:4 Eb5:4 C5:4 Eb5:4", "F5:4 D5:4 Bb4:4 D5:4", "Eb5:4 C5:4 Ab4:4 C5:4", "B4:4 D5:4 G5:8",
            "C6:2 B5:2 G5:4 Eb5:4 C5:4", "D5:2 Eb5:2 F5:4 D5:4 Bb4:4", "C5:2 D5:2 Eb5:4 C5:4 Ab4:4", "B4:4 -:4~C5:2 -:4 B4:4")
    a_c = J("@i:choir @v:110 @vib:4,10,30", notes("Eb4 D4 C4 B3 Eb4 D4 C4 B3", 16))
    st = lambda f: "G2:3 G2:3 G2:2 r:2 G2:2 @i:power %s:4 @i:chug" % f
    b_g = J("@i:chug", st("Ab2"), st("B2"), st("Ab2"), st("D3"), st("Ab2"), st("B2"), x("G2:1", 16), "@i:power D2:8 Eb2:8")
    b_b = J("G1:8 r:4 Ab1:4 G1:8 r:4 B1:4 G1:8 r:4 Ab1:4 G1:8 r:4 D2:4 G1:8 r:4 Ab1:4 G1:8 r:4 B1:4", x("G1:1", 16), "D1:8 Eb1:8")
    b_d = drums("half", "halfb", "half", "halfb", "half", "halfb", "roll", "fill")
    b_l = J("@i:choir @v:124", x("r:4 G4:2 r:2 r:4 G4:2 r:2", 6), "Ab4:8 B4:8 D5:16")
    b_c = J("[slam]*7", "@i:kit c:8 x:8")
    r_l = J("@i:brass @vib:8,12,20", fan, "r:16", "D5:2 Eb5:2 D5:2 C5:2 B4:4 G4:4", "Ab4:2 C5:2 Eb5:4 D5:2 C5:2 Ab4:4",
            "B4:4 D5:4 G5:4 F5:2 Eb5:2", "G5:16")
    ch = [
        (J(i_d, "@loop", m_d, h_d, a_d, b_d, m_d), 0),
        (J(i_b, "@loop", m_b, h_b, a_b, b_b, m_b), 0),
        (J(i_g, "@loop", m_g, h_g, a_g, b_g, m_g), 1),
        (J("@e:1", i_l, "@loop", m_l, h_l, a_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, h_c, a_c, b_c, m_c), 3),
    ]
    PARTS["diego"] = (20, [h_d, h_b, h_g, h_l, h_c], pats, "brass")
    return song(20, ch, pats, echo=20)

add("diego", diego())

# ================================================================== JACK MERCER
# 167 BPM shuffle (rows are triplet 8ths: 12 to the bar), E minor pentatonic with the blue
# note.  Signature: the ring bell, ding-ding-ding, then a swinging chug.  Bar-room swagger: the
# shuffle riff; a bluesy lead that bends into its notes; the riff up a fourth (A) and back;
# stop-time hits with the bell between; a blues solo; back to the riff.
def jack():
    pats = {
        "sA": "@i:chug E2:2 E2:1 @i:power G2:2 @i:chug E2:1 E2:2 E2:1 @i:power A2:2 A#2:1",
        "sB": "@i:chug E2:2 E2:1 @i:power G2:2 @i:chug E2:1 @i:power D3:3 B2:3",
        "bA": "E1:2 E1:1 G1:2 E1:1 E1:2 E1:1 A1:2 A#1:1",
        "bB": "E1:2 E1:1 G1:2 E1:1 D2:3 B1:3",
        "walk": "E1:2 G1:1 A1:2 A#1:1 B1:2 A#1:1 A1:2 G1:1",
        "dS": "k:2 h:1 s:2 h:1 k:2 k:1 s:2 h:1",
        "dS2": "k:2 k:1 s:2 h:1 k:2 h:1 s:2 s:1",
        "fill": "s:1 s s t1 t1 t1 t2 t2 t2 t4 t4 t4",
        "ride": "@i:kit c:6 h:3 h:3",
        "ride2": "@i:kit h:3 h:3 o:3 h:3",
        "ding": "@i:bell E6:1 r:2 E6:1 r:2 E6:1 r:5",
    }
    cb = lambda r: "@i:power %s:2 @i:chug %s:1 @i:power %s:2 @i:chug %s:1 @i:power %s:2 @i:chug %s:1 @i:power %s:2 @i:chug %s:1" % ((r,) * 8)
    # intro (2 bars): the bell, then the band
    i_d = J("@i:kit r:12", "k:2 h:1 s:2 h:1 k:2 k:1 s:1 s s")
    i_b = J("[ding]", "@i:bass E1:2 E1:1 G1:2 E1:1 A1:3 B1:3")
    i_g = "r:12 @i:power E2:3 G2:3 A2:3 B2:3"
    i_l = "r:24"
    i_c = "r:24"
    m_d = "@i:kit [dS] [dS2] [dS] [dS2] [dS] [dS2] [dS] [fill]"
    m_b = "@i:bass [bA] [bB] [bA] [bB] [bA] [bB] [bA] [bB]"
    m_g = "[sA] [sB] [sA] [sB] [sA] [sB] [sA] [sB]"
    m_l = "r:96"
    m_c = "[ride] [ride2] [ride2] [ride2] [ride] [ride2] [ride2] [ding]"
    h_d = m_d
    h_b = "@t:0 [walk] [walk] @t:5 [walk] @t:0 [walk] [walk] [walk] @t:7 [walk] @t:5 [walk] @t:0"
    h_g = J(cb("E2"), cb("E2"), cb("A2"), cb("E2"), cb("E2"), cb("E2"), cb("B2"), cb("A2"))
    h_l = J("@i:lead @vib:14,16,12", "B4:2 D5:1 -:3~E5:2 D5:2 B4:1 A4:3", "G4:2 A4:1 B4:3 A4:2 G4:1 E4:3",
            "E5:3 -:3~G5:2 E5:2 D5:1 B4:3", "D5:2 B4:1 A4:2 G4:1 E4:6", "G5:3 -:3~A5:2 G5:2 E5:1 D5:3",
            "E5:2 D5:1 B4:2 A4:1 A#4:2 B4:4", "D5:2 E5:1 G5:2 E5:1 D5:2 B4:1 A4:3", "B4:2 A4:1 G4:2 E4:7")
    h_c = m_c
    # the riff on A (4 bars), E (2), B, A
    v_g = "@t:5 [sA] [sB] [sA] [sB] @t:0 [sA] [sB] @t:7 [sA] @t:5 [sB] @t:0"
    v_b = "@t:5 [bA] [bB] [bA] [bB] @t:0 [bA] [bB] @t:7 [bA] @t:5 [bB] @t:0"
    v_l = J("r:6 A4:1 C5:1 D5:1 E5:3 r:12", "r:6 E5:1 G5:1 A5:1 A#5:3 -:6~B5:3 B5:6",
            "r:6 B4:1 D5:1 E5:1 G5:3 E5:2 D5:1 B4:3 A4:6", "B4:12 r:12")
    v_d = m_d
    v_c = m_c
    # stop time: the band hits beat one; the bell and the lead talk in the gaps
    stop = lambda r: "@i:power %s:2 r:10" % r
    s_g = J(stop("E2"), stop("E2"), stop("A2"), stop("E2"), stop("E2"), stop("E2"), "@i:power B2:6 A#2:6", "A2:3 G2:3 E2:6")
    s_b = J("E1:2 r:10 E1:2 r:10 A1:2 r:10 E1:2 r:10 E1:2 r:10 E1:2 r:10 B1:6 A#1:6 A1:3 G1:3 E1:6")
    s_d = J("@i:kit", x("k:2 r:4 h:2 h:2 h:2", 6), "s:1 s s s s s s s s s s s", "[fill]")
    s_l = J("@i:lead r:3 B4:1 D5:1 E5:1 G5:3 E5:3 r:12 r:3 A5:1 G5:1 E5:1 D5:3 -:3~E5:2 r:12",
            "r:3 E5:1 G5:1 A5:1 A#5:2 B5:1 -:3~D6:2 r:12 B5:2 A5:1 G5:2 E5:1 D5:6 r:12")
    s_c = J("r:6 [ding] r:6", "r:6 [ding] r:6", "r:6 [ding] r:6", "@i:kit c:12 x:12")
    # blues solo over the riff
    so_l = J("@i:lead @vib:16,18,8", "E5:1 G5 A5 A#5 A5 G5 E5 D5 B4 D5:3", "E5:3 -:3~G5:2 -:6", "G5:1 A5 G5 E5 D5 E5 G5 A5 B5 D6:3",
             "B5:3 -:3~D6:2 B5:3 A5:3", "E6:2 D6:1 B5:2 A5:1 G5:2 E5:1 D5:3", "E5:1 E5 E5 G5:3 -:3~A5:2 A5:3",
             "B5:1 A#5 A5 G5 E5 D5 E5 G5 A5 A#5:3", "B5:6 -:6~E6:3")
    ch = [
        (J(i_d, "@loop", m_d, h_d, v_d, s_d, m_d), 0),
        (J(i_b, "@loop", m_b, h_b, v_b, s_b, m_b), 0),
        (J(i_g, "@loop", m_g, h_g, v_g, s_g, m_g), 1),
        (J("@e:1", i_l, "@loop", m_l, h_l, v_l, s_l, so_l), 2),
        (J("@e:1", i_c, "@loop", m_c, h_c, v_c, s_c, m_c), 3),
    ]
    PARTS["jack"] = (24, [h_d, h_b, h_g, h_l, h_c], pats, "lead")
    return song(24, ch, pats, echo=18)

add("jack", jack())

def chordbar(r):
    return "@i:power %s:4 @i:chug %s:2 %s:2 @i:power %s:4 @i:chug %s:2 %s:2" % ((r,) * 6)

def galbar(r):
    return x("%s:2 %s:1 %s:1" % (r, r, r), 4)

# ================================================================== VERA VOLKOVA
# 143 BPM, D harmonic minor: cold, militaristic industrial.  Signature: the marching snare and
# metal impacts.  The march alone; a machine riff (16ths on D, Bb and A punched out); a stern
# anthem (i - VI - iv - V); a march on iv - V; an industrial stomp on the b2; back to the machine.
def vera():
    pats = {
        "mA": "@i:chug D2:1 D2 D2 D2 @i:power Bb2:2 @i:chug D2:1 D2 D2 D2 @i:power A2:2 @i:chug D2:1 D2 D2 D2",
        "mB": "@i:chug D2:1 D2 D2 D2 @i:power F2:2 E2:2 @i:chug D2:1 D2 @i:power C#2:4 @i:chug D2:1 D2",
        "bA": "D1:1 D1 D1 D1 Bb1:2 D1:1 D1 D1 D1 A1:2 D1:1 D1 D1 D1",
        "bB": "D1:1 D1 D1 D1 F1:2 E1:2 D1:1 D1 C#1:4 D1:1 D1",
        "march": D["march"],
        "dI": "k:2 k:2 s:2 k:2 k:1 k:1 k:2 s:2 k:2",
        "metal": "@i:kit m:4 r:4 m:2 m:2 r:4",
    }
    i_d = J("@i:kit [march]*3", D["roll"])
    i_b = J("@i:bass", x("D1:2", 24), x("A1:2", 8))
    i_g, i_l = "r:64", "r:64"
    i_c = J("@i:kit", x("m:8 m:8", 4))
    m_d, m_b, m_g = J("[dI]*7", D["fill"]), "[bA] [bB] [bA] [bB] [bA] [bB] [bA] [bB]", "[mA] [mB] [mA] [mB] [mA] [mB] [mA] [mB]"
    m_l, m_c = "r:128", "[metal]*8"
    roots = "D2 Bb1 G2 A2 D2 F2 G2 A2"
    h_g = J(*[chordbar(r) for r in roots.split()])
    h_b = eighths("D1 Bb1 G1 A1 D1 F1 G1 A1")
    h_d = J(D["crashk"], "[march] [march] [dI]", D["crashk"], "[march] [dI]", D["fill"])
    h_l = J("@i:lead @vib:10,10,30", "D5:8 F5:8", "Bb5:8 A5:4 G5:4", "G5:8 F5:4 E5:4", "E5:4 C#5:4 E5:8",
            "D5:8 A5:8", "C6:8 A5:4 F5:4", "G5:4 Bb5:4 A5:4 G5:4", "A5:16")
    h_c = J("@i:choir @v:110 @vib:4,10,30", notes("F4 D4 D4 C#4 F4 C4 D4 C#4", 16))
    a_g = J("@i:chug", *[galbar(r) for r in "G2 G2 A2 A2 G2 G2 A2 A2".split()])
    a_b = eighths("G1 G1 A1 A1 G1 G1 A1 A1")
    a_d = J("[march]*7", D["fill"])
    a_l = J("G5:4 A5:4 Bb5:4 C6:4", "C#6:8 A5:8", "Bb5:4 A5:4 G5:4 F5:4", "E5:8 C#5:8",
            "G5:4 Bb5:4 D6:4 C6:4", "Bb5:4 A5:4 G5:4 A5:4", "Bb5:4 C#6:4 E6:4 C#6:4", "D6:16")
    a_c = "[metal]*8"
    st = "D2:4 r:4 D2:4 r:2 @i:power Eb2:2 @i:chug"
    b_g = J("@i:chug", x(st, 6), x("D2:1", 16), "@i:power A1:8 Bb1:8")
    b_b = J(x("D1:4 r:4 D1:4 r:2 Eb1:2", 6), x("D1:1", 16), "A1:8 Bb1:8")
    b_d = J(x("k:4 r:4 k:4 s:4", 6), D["roll"], D["fill"])
    b_l = "@i:choir @vib:4,10,30 D4:32 Eb4:32 D4:32 C#4:32"
    b_c = J("@i:kit", x("m:4 r:4 m:4 r:2 m:2", 7), "c:16")
    r_l = J("@i:lead @vib:10,10,30", "D5:8 F5:8", "Bb5:8 A5:4 G5:4", "G5:8 F5:4 E5:4", "E5:4 C#5:4 E5:8",
            "D5:8 A5:8", "C#6:16", "D6:32")
    ch = [
        (J(i_d, "@loop", m_d, h_d, a_d, b_d, m_d), 0),
        (J(i_b, "@loop", m_b, h_b, a_b, b_b, m_b), 0),
        (J(i_g, "@loop", m_g, h_g, a_g, b_g, m_g), 1),
        (J("@e:1", i_l, "@loop", m_l, h_l, a_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, h_c, a_c, b_c, m_c), 3),
    ]
    PARTS["vera"] = (21, [h_d, h_b, h_g, h_l, h_c], pats, "lead")
    return song(21, ch, pats, echo=22)

add("vera", vera())

# ================================================================== LUNA REYES
# 136 BPM, D Phrygian dominant (D Eb F# G A Bb C): dark, hypnotic.  Signature: the berimbau's
# 3-3-2 (a pluck, then muted guitar and bass), atabaque-like toms.  The pluck alone; the 3-3-2
# riff; a lead that slides into its notes; a frenzy (double time, climbing runs); a dark
# half-time with the choir; the riff with the hook.
def luna():
    pats = {
        "bz": "@i:chug D2:3 D2:3 Eb2:2 D2:3 D2:3 C2:2",
        "bzT": "@i:power Eb2:4 D2:4 C2:4 Bb1:2 C2:2",
        "bb": "D1:3 D1:3 Eb1:2 D1:3 D1:3 C1:2",
        "bbT": "Eb1:4 D1:4 C1:4 Bb1:2 C1:2",
        "atb": "k:3 t3:3 s:2 k:3 t4:3 t2:2",
        "ber": "@i:pluck D4:3 D4:3 Eb4:2 D4:3 D4:3 C4:2",
        "plk": "@i:pluck r:8 A4:2 Bb4:2 A4:4",
        "run": "@i:chug D2:1 D2 Eb2 D2 F#2 D2 G2 D2 A2 D2 Bb2 A2 G2 F#2 Eb2 D2",
    }
    i_d = J("@i:kit r:32 [atb] [atb]")
    i_b = "[ber] [ber] @i:bass [bb] [bb]"
    i_g, i_l = "r:64", "r:64"
    i_c = "r:32 [plk]*2"
    m_g = "[bz] [bz] [bz] [bzT] [bz] [bz] [bz] [bzT]"
    m_b = "[bb] [bb] [bb] [bbT] [bb] [bb] [bb] [bbT]"
    m_d = J("@i:kit [atb]*7", D["fill"])
    m_l, m_c = "r:128", "[plk]*8"
    h_g = "@t:0 [bz] @t:1 [bz] @t:0 [bz] [bz] [bz] @t:1 [bz] @t:-2 [bz] @t:0 [bz]"
    h_b = "@t:0 [bb] @t:1 [bb] @t:0 [bb] [bb] [bb] @t:1 [bb] @t:-2 [bb] @t:0 [bb]"
    h_d = J("[atb] [atb] [atb] [atb] [atb] [atb] [atb]", D["fill"])
    h_l = J("@i:lead @vib:14,12,24", "A4:4 Bb4:2 C5:2 D5:8~Eb5:4", "D5:4 C5:2 Bb4:2 A4:8", "F#4:4 G4:4 A4:4 Bb4:4", "A4:12 r:4",
            "D5:4 F#5:4 A5:8~Bb5:4", "A5:4 G5:2 F#5:2 Eb5:8", "D5:4 Eb5:4 F#5:4 G5:2 F#5:2", "D5:16")
    h_c = "[plk]*8"
    f_g = "[run] [run] [run] @i:power Eb2:8 D2:8 [run] [run] [run] @i:power Eb2:8 D2:8"
    f_b = J(x("D1:1", 16), x("D1:1", 16), x("D1:1", 16), "Eb1:8 D1:8", x("D1:1", 16), x("D1:1", 16), x("D1:1", 16), "Eb1:8 D1:8")
    f_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "blast", "fill")
    up = "D5:1 Eb5 F#5 G5 A5 Bb5 C6 D6 C6 Bb5 A5 G5 F#5 Eb5 D5 C5"
    f_l = J("@vib:16,16,8", up, "D5:8 -:8~Eb5:4", up.replace("D5:1", "A5:1"), "A5:16", up, "Bb5:4 A5:4 F#5:4 Eb5:4", "D5:2 F#5:2 A5:2 D6:2 F#6:8", "D6:16")
    f_c = "@i:kit c:16 x:8 x:8 c:16 x:16 c:16 x:8 x:8 c:16 x:16"
    k_g = J("@i:power", x("D2:6 r:2 Eb2:6 r:2", 3), "D2:4 C2:4 Bb1:4 A1:4", x("D2:6 r:2 Eb2:6 r:2", 3), "D2:16")
    k_b = J(x("D1:6 r:2 Eb1:6 r:2", 3), "D1:4 C1:4 Bb1:4 A1:4", x("D1:6 r:2 Eb1:6 r:2", 3), "D1:16")
    k_d = drums("half", "halfb", "half", "halfb", "half", "halfb", "roll", "fill")
    k_l = "@i:choir @vib:6,10,30 D4:16 Eb4:16 D4:16 C4:16 D4:16 Eb4:16 F#4:16 D4:16"
    k_c = "[ber]*8"
    r_l = J("@i:lead @vib:14,12,24", "A4:4 Bb4:2 C5:2 D5:8~Eb5:4", "D5:4 C5:2 Bb4:2 A4:8", "F#4:4 G4:4 A4:4 Bb4:4", "A4:12 r:4",
            "D5:4 F#5:4 A5:8~Bb5:4", "A5:4 G5:2 F#5:2 Eb5:8", "D5:4 Eb5:4 F#5:4 G5:2 F#5:2", "D5:16")
    ch = [
        (J(i_d, "@loop", m_d, h_d, f_d, k_d, m_d), 0),
        (J(i_b, "@loop", m_b, h_b, f_b, k_b, m_b), 0),
        (J(i_g, "@loop", m_g, h_g, f_g, k_g, m_g), 1),
        (J("@e:1", i_l, "@loop", m_l, h_l, "@i:lead", f_l, k_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, h_c, f_c, k_c, m_c), 3),
    ]
    PARTS["luna"] = (22, [h_d, h_b, h_g, h_l, h_c], pats, "lead")
    return song(22, ch, pats, echo=28)

add("luna", luna())

# ================================================================== NALIN SORAYA
# 158 BPM, B minor with a Thai pentatonic lead (B D E F# A) on the reed.  Signature: the
# driving tom groove.  Toms and bass; the 16th-note riff; the reed hook with its turns; a guitar
# line over VI - VII - i - V; knee-strike stomps on the b2; back to the riff.
def nalin():
    pats = {
        "nA": "@i:chug B1:1 B1 B1 B1 D2 B1 B1 B1 E2 B1 B1 B1 @i:power F#2:2 E2:2",
        "nB": "@i:chug B1:1 B1 B1 B1 D2 B1 B1 B1 @i:power A2:2 G2:2 F#2:2 E2:2",
        "bA": "B1:1 B1 B1 B1 D2 B1 B1 B1 E2 B1 B1 B1 F#2:2 E2:2",
        "bB": "B1:1 B1 B1 B1 D2 B1 B1 B1 A2:2 G2:2 F#2:2 E2:2",
        "nt": "k:2 t3:1 t3:1 s:2 t2:1 t2:1 k:2 t4:1 t3:1 s:2 t1:1 t2:1",
        "cym": "@i:kit c:8 h:2 h h h",
        "hats": "@i:kit h:2 h h h h h h h",
    }
    hook = J("F#5:2 A5:1 F#5:1 E5:2 D5:2 E5:4 F#5:4", "A5:2 B5:1 A5:1 F#5:2 E5:2 D5:8", "B4:2 D5:2 E5:2 F#5:2 A5:4 F#5:4", "E5:4 D5:2 B4:2 B4:8")
    hook2 = J("B5:2 A5:1 B5:1 A5:2 F#5:2 E5:4 F#5:4", "A5:2 F#5:2 E5:2 D5:2 E5:8", "F#5:2 A5:2 B5:4 D6:4 B5:4", "A5:4 F#5:4 B5:8")
    i_d = J("@i:kit [nt]*3", D["fill"])
    i_b = "@i:bass [bA] [bB] [bA] [bB]"
    i_g, i_l, i_c = "r:64", "r:64", "r:32 [cym] [hats]"
    m_d, m_b, m_g = J("[nt]*7", D["fill"]), "[bA] [bB] [bA] [bB] [bA] [bB] [bA] [bB]", "[nA] [nB] [nA] [nB] [nA] [nB] [nA] [nB]"
    m_l, m_c = "r:128", "[cym] [hats]*3 [cym] [hats]*3"
    h_g = J(*[chordbar(r) for r in "B1 G2 A2 B1 B1 G2 A2 B1".split()])
    h_b = eighths("B1 G1 A1 B1 B1 G1 A1 B1")
    h_d = J(D["crashk"], "[nt] [nt] [nt]", D["crashk"], "[nt] [nt]", D["fill"])
    h_l = J("@i:reed @vib:12,18,12", hook, hook2)
    h_c = m_c
    a_g = J("@i:chug", *[galbar(r) for r in "G2 A2 B1 B1 G2 A2 F#2 F#2".split()])
    a_b = eighths("G1 A1 B1 B1 G1 A1 F#1 F#1")
    a_d = drums("gallop", "gallop", "gallop", "dbl", "gallop", "gallop", "dbl", "fill")
    a_l = J("@i:lead @vib:12,14,20", "B5:4 G5:4 D5:4 G5:4", "A5:4 E5:4 C#5:4 E5:4", "F#5:4 D5:4 B4:4 D5:4", "F#5:16",
            "G5:4 B5:4 D6:4 B5:4", "A5:4 C#6:4 E6:4 C#6:4", "A#5:4 C#6:4 F#6:4 E6:4", "F#6:16")
    a_c = m_c
    kn = "B1:2 r:1 B1:1 r:2 B1:2 r:2 @i:power C2:2 r:2 @i:chug B1:2"
    b_g = J("@i:chug", x(kn, 6), x("B1:1", 16), "@i:power F#2:8 E2:8")
    b_b = J(x("B1:2 r:1 B1:1 r:2 B1:2 r:2 C2:2 r:2 B1:2", 6), x("B1:1", 16), "F#1:8 E1:8")
    b_d = J(x("k:2 r:1 k:1 r:2 s:2 r:2 k:2 r:2 s:2", 6), D["roll"], D["fill"])
    b_l = "@i:reed @vib:8,14,24 B4:16 C5:16 B4:16 A4:16 B4:16 C5:16 D5:16 C#5:16"
    b_c = J("@i:kit", x("c:16", 7), "x:16")
    r_l = J("@i:reed @vib:12,18,12", hook, "F#5:2 A5:2 B5:4 D6:4 B5:4", "A5:4 F#5:4 E5:4 D5:4", "C#5:8 E5:8", "B4:16")
    ch = [
        (J(i_d, "@loop", m_d, h_d, a_d, b_d, m_d), 0),
        (J(i_b, "@loop", m_b, h_b, a_b, b_b, m_b), 0),
        (J(i_g, "@loop", m_g, h_g, a_g, b_g, m_g), 1),
        (J("@e:1", i_l, "@loop", m_l, h_l, a_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, h_c, a_c, b_c, m_c), 3),
    ]
    PARTS["nalin"] = (19, [h_d, h_b, h_g, h_l, h_c], pats, "reed")
    return song(19, ch, pats, echo=18)

add("nalin", nalin())

# ================================================================== MIN-JAE PARK
# 143 BPM, A minor with the Korean pentatonic (A C D E G).  Signature: a calm gayageum-like
# pluck phrase, alone.  Then it explodes: a double-kick riff; the lead comes in like a drawn
# sword (sliding up an octave); a soaring hook (VI - VII - i - v); a calm turn with clean
# arpeggios that builds back; spinning-kick runs; back to the riff.
def minjae():
    pats = {
        "pA": "@i:pluck A4:2 C5:2 D5:4 E5:2 G5:2 E5:4",
        "pB": "@i:pluck D5:2 C5:2 A4:4 G4:2 A4:2 C5:4",
        "jA": "@i:chug A1:1 A1 A1 A1 @i:power C2:2 @i:chug A1:1 A1 @i:power D2:2 E2:2 @i:chug A1:1 A1 @i:power G2:2",
        "jB": "@i:chug A1:1 A1 A1 A1 @i:power E2:2 D2:2 C2:2 @i:chug A1:1 A1 @i:power G1:4",
        "bA": "A1:1 A1 A1 A1 C2:2 A1:1 A1 D2:2 E2:2 A1:1 A1 G2:2",
        "bB": "A1:1 A1 A1 A1 E2:2 D2:2 C2:2 A1:1 A1 G1:4",
        "hats": "@i:kit h:2 h h h h h h h",
        "cym": "@i:kit c:8 h:2 h h h",
        "arp": "@i:clean A3:2 C4:2 E4:2 A4:2 E4:2 C4:2 A3:2 E3:2",
        "arpF": "@i:clean F3:2 A3:2 C4:2 F4:2 C4:2 A3:2 F3:2 C3:2",
        "arpG": "@i:clean G3:2 B3:2 D4:2 G4:2 D4:2 B3:2 G3:2 D3:2",
        "arpE": "@i:clean E3:2 G#3:2 B3:2 E4:2 B3:2 G#3:2 E3:2 B2:2",
    }
    i_d = J("@i:kit r:32 t3:4 r:4 t3:4 r:4 t4:4 t3:4 t2:4 t1:4")
    i_b = "[pA] [pB] [pA] [pB] @i:bass"
    i_g, i_l = "r:64", "r:64"
    i_c = "@i:choir @v:90 @vib:4,10,40 A3:32 C4:32"
    m_g = "[jA] [jB] [jA] [jB] [jA] [jB] [jA] [jB]"
    m_b = "[bA] [bB] [bA] [bB] [bA] [bB] [bA] [bB]"
    m_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "dbl", "fill")
    m_l = J("@i:lead @vib:12,12,24 r:64", "A4:8~A5:6 A5:8", "G5:4 E5:4 D5:4 C5:4", "D5:8 E5:8", "A5:16")
    m_c = "[cym] [hats]*3 [cym] [hats]*3"
    h_g = J(*[chordbar(r) for r in "F2 G2 A2 E2 F2 G2 A2 E2".split()])
    h_b = eighths("F1 G1 A1 E1 F1 G1 A1 E1")
    h_d = J(D["crashk"], drums("dbl", "dbl", "dbl2"), D["crashk"], drums("dbl", "dbl"), D["fill"])
    h_l = J("C6:4 A5:4 G5:4 E5:4", "D5:4 E5:4 G5:8", "A5:4 C6:4 D6:4 E6:4", "D6:8 B5:8",
            "C6:4 E6:4 G6:4 E6:4", "D6:4 C6:4 A5:4 G5:4", "A5:4 G5:4 E5:4 D5:4", "E5:16")
    h_c = m_c
    c_g = J("[arp] [arpF] [arpG] [arpE]", "@i:chug", galbar("F2"), galbar("G2"), galbar("A2"), "@i:power E2:8 G#2:8")
    c_b = J("A1:16 F1:16 G1:16 E1:16", eighths("F1 G1 A1"), "E1:8 G#1:8")
    c_d = J("@i:kit", x("k:4 h:4 s:4 h:4", 4), drums("gallop", "gallop", "roll", "fill"))
    c_l = J("@i:pluck", "A5:2 C6:2 D6:4 E6:2 G6:2 E6:4", "D6:2 C6:2 A5:4 G5:2 A5:2 C6:4", "A5:16 G5:16", "@i:lead E5:16 G5:16 A5:16 G#5:16")
    c_c = "@i:choir @v:96 A3:16 F3:16 G3:16 E3:16 @i:kit c:16 x:16 c:16 x:16"
    sp = lambda a: " ".join("%s:1" % t for t in a.split())
    k_l = J("@vib:16,16,8", sp("A5 G5 E5 D5 C5 D5 E5 G5 A5 C6 D6 E6 D6 C6 A5 G5"), "A5:8 -:8~C6:4",
            sp("E6 D6 C6 A5 G5 A5 C6 D6 E6 G6 E6 D6 C6 A5 G5 E5"), "G5:8~A5:4 A5:8",
            sp("C6 A5 G5 E5 D5 E5 G5 A5 C6 D6 E6 G6 A6 G6 E6 D6"), "E6:16",
            sp("D6 C6 A5 G5 E5 D5 C5 A4 C5 D5 E5 G5 A5 C6 D6 E6"), "A5:16")
    k_g, k_b = m_g, m_b
    k_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "blast", "fill")
    k_c = m_c
    ch = [
        (J(i_d, "@loop", m_d, h_d, c_d, k_d, m_d), 0),
        (J(i_b, "@loop", m_b, h_b, c_b, k_b, m_b), 0),
        (J(i_g, "@loop", m_g, h_g, c_g, k_g, m_g), 1),
        (J("@e:1", i_l, "@loop", m_l, "@i:lead", h_l, c_l, "@i:lead", k_l, "r:128"), 2),
        (J("@e:1", i_c, "@loop", m_c, h_c, c_c, k_c, m_c), 3),
    ]
    PARTS["minjae"] = (21, [h_d, h_b, h_g, h_l, h_c], pats, "lead")
    return song(21, ch, pats, echo=24)

add("minjae", minjae())

# ================================================================== AKARI KENJI
# 143 BPM, D in-scale (D Eb G A Bb), the Japanese miyako-bushi colour.  Exact, staccato:
# taiko and a shakuhachi call (the reed); a clipped riff that never wastes a note, koto
# (the pluck) arpeggios under it; the hook on lead guitar over i - bII - i - bII - iv - bVI -
# V - i; the kata: half time, a koto run over the choir; the riff again with the call over it.
def akari():
    pats = {
        "ra": "@i:chug D2:1 D2 D2 D2 @i:power D#2:2 @i:chug D2:1 D2 @i:power G2:2 @i:chug D2:1 D2 @i:power A2:2 A#2:2",
        "rb": "@i:chug D2:1 D2 D2 D2 @i:power D#2:2 D2:2 @i:chug D2:1 D2 @i:power A#1:2 A1:4",
        "ba": "D1:1 D1 D1 D1 D#1:2 D1:1 D1 G1:2 D1:1 D1 A1:2 A#1:2",
        "bb": "D1:1 D1 D1 D1 D#1:2 D1:2 D1:1 D1 A#1:2 A1:4",
        "ka": "@i:pluck D4:2 D#4:2 G4:2 A4:2 A#4:2 A4:2 G4:2 D#4:2",
        "kb": "@i:pluck G3:2 A3:2 A#3:2 D4:2 D#4:2 D4:2 A#3:2 A3:2",
        "hats": "@i:kit h:2 h h h h h h h",
        "cym": "@i:kit c:8 h:2 h h h",
    }
    sp = lambda a: " ".join("%s:1" % t for t in a.split())
    call = "D5:8 -:4 D#5:4 D5:12 r:4 A4:4 A#4:4 A4:4 G4:4 D4:16"
    i_d = J("@i:kit", drums("tribal", "tribal", "tribal", "tomfill"))
    i_b = "D1:64"
    i_g = "r:64"
    i_l = J("@i:reed @vib:8,8,20", call)
    i_c = "[ka] [kb] [ka] [kb]"
    m_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "dbl", "fill")
    m_g = "[ra] [rb] [ra] [rb] [ra] [rb] [ra] [rb]"
    m_b = "[ba] [bb] [ba] [bb] [ba] [bb] [ba] [bb]"
    m_l = J("@i:pluck", "[ka] [kb] [ka] [kb] [ka] [kb] [ka] [kb]")
    m_c = "[cym] [hats]*3 [cym] [hats]*3"
    roots = "D2 D#2 D2 D#2 G2 A#2 A2 D2"
    h_g = J(*[chordbar(r) for r in roots.split()])
    h_b = eighths("D1 D#1 D1 D#1 G1 A#1 A1 D1")
    h_d = J(D["crashk"], drums("dbl", "dbl", "dbl2"), D["crashk"], drums("dbl", "dbl"), D["fill"])
    h_l = J("@i:lead @vib:12,12,20", "D5:4 D#5:4 G5:4 A5:4", "A#5:8 A5:4 G5:4", "A5:4 G5:4 D#5:4 D5:4", "D#5:8 D5:8",
            "G5:4 A5:4 A#5:4 D6:4", "D#6:8 D6:4 A#5:4", "A5:4 G5:4 A5:4 A#5:4", "D6:16")
    h_c = m_c
    b_d = drums("half", "halfb", "half", "halfb", "half", "halfb", "tomfill", "fill")
    b_g = "@i:power D2:2 r:14 D#2:2 r:14 D2:2 r:14 A#1:2 r:14 D2:2 r:14 D#2:2 r:14 G2:2 r:14 A2:16"
    b_b = "D1:2 r:14 D#1:2 r:14 D1:2 r:14 A#1:2 r:14 D1:2 r:14 D#1:2 r:14 G1:2 r:14 A1:16"
    b_l = J("@i:pluck", sp("D5 D#5 G5 A5 A#5 A5 G5 D#5 D5 D#5 G5 A5 A#5 D6 A#5 A5"), "D6:16",
            sp("D6 A#5 A5 G5 D#5 D5 D#5 G5 A5 A#5 A5 G5 D#5 D5 A4 G4"), "A4:16",
            sp("G4 A4 A#4 D5 D#5 D5 A#4 A4 G4 A4 A#4 D5 D#5 G5 A5 A#5"), "D#6:16",
            sp("D6 D#6 D6 A#5 A5 G5 A5 A#5 D6 A#5 A5 G5 D#5 D5 D#5 G5"), "D6:16")
    b_c = "@i:choir @v:96 @vib:4,10,40 D4:32 D#4:32 D4:32 A3:32"
    r_l = J("@i:reed @vib:8,8,20", call, call)
    ch = [
        (J(i_d, "@loop", m_d, h_d, b_d, m_d), 0),
        (J("@i:bass", i_b, "@loop", m_b, h_b, b_b, m_b), 0),
        (J(i_g, "@loop", m_g, h_g, b_g, m_g), 1),
        (J("@e:1", i_l, "@loop", m_l, h_l, b_l, r_l), 2),
        (J("@e:1", i_c, "@loop", m_c, h_c, b_c, m_c), 3),
    ]
    PARTS["akari"] = (21, [h_d, h_b, h_g, h_l, h_c], pats, "lead")
    return song(21, ch, pats, echo=24)

_akari = akari()

# ================================================================== FINAL BOSS: THE SOVEREIGN
# 143 BPM, E Phrygian (the motif's own colour).  The motif turned into his riff: choir and
# orchestra over a drone; the crushing riff; a half-time phase with the choir on every phrase
# end; a dark Phrygian lead; blast beats and a tremolo riff under the choir; the riff with the
# motif sung over it.  (Fight layers: base, + rhythm, + lead, + choir.)
def boss():
    pats = {
        "sA": "@i:power E2:4 F2:4 @i:chug E2:1 E2 E2 E2 @i:power B1:2 A1:2",
        "sB": "@i:chug E2:1 E2 E2 E2 @i:power F2:4 @i:chug E2:1 E2 @i:power A#1:6",
        "bA": "E1:4 F1:4 E1:1 E1 E1 E1 B1:2 A1:2",
        "bB": "E1:1 E1 E1 E1 F1:4 E1:1 E1 A#1:6",
        "trem": "@i:chug E2:1 F2 E2 F2 E2 F2 E2 F2 B1 C2 B1 C2 A1 A#1 A1 A#1",
        "btrem": "E1:2 E1 E1 E1 B1 B1 A1 A1",
    }
    i_d = J("@i:kit t4:8 r:8 t4:8 r:8 t4:4 t4:4 t3:4 t3:4", D["roll"])
    i_b = "@i:bass E1:64"
    i_g = "r:64"
    i_l = "r:64"
    i_c = "@e:1 @i:choir @vib:6,10,30 E4:16 F4:16 B4:16 A4:16"
    m_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "dbl", "fill")
    m_b, m_g = "[bA] [bB] [bA] [bB] [bA] [bB] [bA] [bB]", "[sA] [sB] [sA] [sB] [sA] [sB] [sA] [sB]"
    m_l = "r:128"
    m_c = J("@i:orch", x("E3:2 r:14", 3), "B3:2 r:6 A#3:2 r:6", x("E3:2 r:14", 3), "F3:4 r:4 B3:8")
    hp_g = J("@i:power", "E2:8 F2:8 B1:8 A1:8 E2:8 F2:8 A#1:16", "E2:8 F2:8 B1:8 A1:8 C2:8 B1:8 A#1:8 A1:8")
    hp_b = J("E1:8 F1:8 B1:8 A1:8 E1:8 F1:8 A#1:16", "E1:8 F1:8 B1:8 A1:8 C2:8 B1:8 A#1:8 A1:8")
    hp_d = drums("half", "halfb", "half", "halfb", "half", "halfb", "half", "fill")
    hp_l = "r:128"
    hp_c = J("@i:choir @v:124", x("r:12 B4:4 r:12 A4:4", 2), "r:12 B4:4 r:12 A#4:4", "r:28 E5:4")
    l_g = J(*[chordbar(r) for r in "E2 F2 G2 A2 B1 C2 D2 E2".split()])
    l_b = eighths("E1 F1 G1 A1 B1 C2 D2 E1")
    l_d = drums("dbl", "dbl", "dbl", "dbl2", "dbl", "dbl", "dbl", "fill")
    l_l = J("@i:lead @vib:14,12,20", "E5:4 F5:4 G5:4 A5:4", "B5:8 A5:4 F5:4", "E5:4 F5:2 E5:2 D5:4 C5:4", "B4:16",
            "C5:4 D5:4 E5:4 F5:4", "G5:8 F5:4 D5:4", "E5:2 F5:2 G5:2 A5:2 B5:4 C6:4", "B5:8 -:8~C6:4")
    l_c = "@i:choir @v:100 E4:16 F4:16 G4:16 A4:16 B3:16 C4:16 D4:16 E4:16"
    bl_g = "[trem]*8"
    bl_b = "[btrem]*8"
    bl_d = drums("blast", "blast", "blast", "blast", "blast", "blast", "blast", "fill")
    bl_l = J("@vib:16,16,6", "E6:16 F6:16 B5:16 A5:16 E6:16 F6:16 B6:8 A6:8 A#5:16")
    bl_c = J("@i:choir @v:127 @vib:6,10,20", "E4:16 F4:16 B4:16 A4:16 E4:16 F4:16 B4:16 A#4:16")
    r_l = J("@i:lead @vib:14,12,20", "E5:16 F5:16 B5:16 A5:16 E5:16 F5:16 B5:16 A#5:16")
    r_c = J("@i:choir @v:120", "E4:16 F4:16 B4:16 A4:16 E4:16 F4:16 B4:16 A#4:16")
    ch = [
        (J(i_d, "@loop", m_d, hp_d, l_d, bl_d, m_d), 0),
        (J(i_b, "@loop", m_b, hp_b, l_b, bl_b, m_b), 0),
        (J(i_g, "@loop", m_g, hp_g, l_g, bl_g, m_g), 1),
        (J("@e:1", i_l, "@loop", m_l, hp_l, l_l, "@i:lead", bl_l, r_l), 2),
        (J(i_c, "@loop", m_c, hp_c, l_c, bl_c, r_c), 3),
    ]
    return song(21, ch, pats, echo=30)

add("boss", boss())

# ================================================================== TOURNAMENT INTRODUCTION
# about 10 s, D minor: choir and pad rise, three orchestra hits with toms, a snare roll, then one
# bar of the band at fight tempo and a held chord.
def tourn_intro():
    ch = [
        (J("@i:kit r:32 t4:4 r:4 t4:4 r:4 t3:4 t3:4 t4:8", D["roll"], "@spd:18 k:2 s:2 k:2 s:2 k:1 k k k s s s s c:16"), 0),
        (J("@i:bass r:32 D1:4 r:4 F1:4 r:4 A1:16 D1:16 D1:2 D1 D1 D1 F1 F1 A1 A1 D1:16"), 0),
        (J("@i:pad @v:110 D3:16 F3:16 r:32 r:16 @i:power D2:4 D2:4 F2:4 F2:4 D2:16"), 0),
        (J("@e:1 @i:choir @vib:6,10,30 A3:16 C4:16 D4:32 A4:16 @i:lead @vib:12,12,8 D5:4 F5:4 A5:8 D6:16"), 0),
        (J("@e:1 @i:pad @v:100 F3:16 A3:16 @i:orch D3:4 r:4 F3:4 r:4 A3:16 r:16 r:16 @i:kit c:16"), 0),
    ]
    return song(25, ch, {}, echo=36, loop=False)

add("tourn_intro", tourn_intro())

# ================================================================== FIGHT RESULTS
# 100 BPM, C minor, a quiet loop: a clean guitar arpeggio, bass and pad; no distortion; a soft
# ride comes in on the second pass.
def results():
    pats = {
        "aCm": "@i:clean C4:2 Eb4:2 G4:2 C5:2 G4:2 Eb4:2 C4:2 G3:2",
        "aAb": "@i:clean Ab3:2 C4:2 Eb4:2 Ab4:2 Eb4:2 C4:2 Ab3:2 Eb3:2",
        "aEb": "@i:clean Eb4:2 G4:2 Bb4:2 Eb5:2 Bb4:2 G4:2 Eb4:2 Bb3:2",
        "aBb": "@i:clean Bb3:2 D4:2 F4:2 Bb4:2 F4:2 D4:2 Bb3:2 F3:2",
    }
    arps = "[aCm] [aAb] [aEb] [aBb]"
    ch = [
        (J("@i:kit r:128", x("h:4 h:2 h:2 h:4 o:4", 7), "h:4 h:4 h:4 h:4"), 0),
        (J("@i:bass @v:72", x(notes("C2 Ab1 Eb2 Bb1", 16), 4)), 0),
        (J("@e:1 @v:84", x(arps, 4)), 0),
        (J("@e:1 @i:pad @v:64", x(notes("G3 Ab3 G3 F3", 16), 4)), 0),
        (J("@e:1 @i:bell @v:44 r:64", "G5:16 Eb5:16 Bb5:16 D5:16", "r:64", "C6:16 Ab5:16 G5:16 F5:16"), 0),
    ]
    return song(30, ch, pats, echo=26)

add("results", results())

# ================================================================== VICTORY ENDING
# 120, then 150 BPM, E major: the motif in major (E - F# - B - A) sung, then the main menu's hook
# in major with the band, a brighter middle, the motif resolving home, a final chord.  No loop.
def end_win():
    chord = lambda r: chordbar(r)
    ch_d = J("@i:kit r:48 t4:4 t3:4 s:1 s s s s s s s",
             "@spd:20", D["crashk"], drums("beat", "beat", "beat2", "beat", "beat", "beat", "fill"),
             D["crashk"], drums("gallop", "gallop", "dbl", "gallop", "gallop", "dbl", "fill"),
             D["crashk"], drums("beat", "beat", "fill"), "c:16 r:16 k:2 s:2 k:2 s:2 c:8 c:32")
    ch_b = J("@i:bass r:32 E1:16 B1:16",
             eighths("E1 F#1 G#1 A1 E1 F#1 D1 B1"), eighths("C#2 D2 E1 E1 C#2 D2 B1 B1"),
             eighths("A1 B1 E1 E1"), "E1:16 r:16 E1:2 E1 E1 E1 B1:8 E1:32")
    ch_g = J("@i:pad @v:110 G#3:16 A3:16 E3:16 F#3:16 @v:127",
             *[chord(r) for r in "E2 F#2 G#2 A2 E2 F#2 D2 B1".split()],
             "@i:chug", *[galbar(r) for r in "C#2 D2 E2 E2 C#2 D2 B1 B1".split()],
             *[chord(r) for r in "A1 B1 E2 E2".split()], "@i:power E2:16 r:16 E2:4 E2:4 B1:8 E2:32")
    ch_l = J("@e:1 @i:choir @vib:6,10,30 E4:16 F#4:16 B4:16 A4:16 @i:lead @vib:12,12,20",
             "E5:4 F#5:2 B5:6 A5:4", "G#5:2 F#5:2 E5:4 F#5:2 A5:2 C#6:4", "B5:6 A5:2 G#5:4 D#5:4", "A5:4 G#5:2 F#5:2 E5:8",
             "E5:4 F#5:2 B5:6 A5:4", "C#6:4 B5:2 A5:2 F#5:4 A5:4", "B5:4 D6:4 C#6:2 B5:2 A5:4", "A#5:2 B5:14",
             "G#5:4 E5:4 C#5:4 D#5:4", "F#5:4 A5:4 D6:8", "E6:4 D#6:2 B5:2 G#5:4 E5:4", "B5:16",
             "G#5:4 C#6:4 E6:4 D#6:4", "C#6:4 A5:4 F#5:4 D5:4", "D#5:4 F#5:4 B5:4 A5:4", "A5:2 -:2~B5:2 -:12",
             "E5:16 F#5:16 B5:16 A5:16", "G#5:16 r:16 E5:4 G#5:4 B5:8 E6:32")
    ch_c = J("@e:1 @i:bell @v:80 r:32 E5:4 F#5:4 B5:4 A5:4 E6:16 @i:kit",
             "c:16", x("h:2 h h h h h h h", 3), "c:16", x("h:2 h h h h h h h", 3),
             "c:16", x("h:2 h h h h h h h", 7),
             "@i:choir @v:120 E4:16 F#4:16 G#4:32 @i:kit c:16 r:16 c:16 c:32")
    return song(25, [(ch_d, 0), (ch_b, 0), (ch_g, 0), (ch_l, 0), (ch_c, 0)], {}, echo=32, loop=False)

add("end_win", end_win())

# ================================================================== DEFEAT ENDING / GAME OVER
# 90 BPM, E minor: the motif slowed to a crawl on pad and choir, falling; one last low chord.
def end_lose():
    ch = [
        ("@i:kit r:64 t4:8 r:8 t4:4 t4:4 t4:8 c:32", 0),
        ("@i:bass E1:32 A#1:32 E1:16 r:16 E1:32", 0),
        ("@i:pad @v:96 G3:16 A3:16 F3:16 E3:16 r:32 @i:power @v:100 E2:32", 0),
        ("@e:1 @i:choir @vib:6,8,30 E4:16 F4:16 B3:16 A3:16 G3:16 F3:16 E3:32", 0),
        ("@e:1 @i:bell @v:70 E5:16 F5:16 B4:16 A4:16 r:64", 0),
    ]
    return song(33, ch, {}, echo=30, loop=False)

add("end_lose", end_lose())

# ================================================================== CREDITS
# a medley at each theme's own tempo: the main menu's hook, The Pit, Jack, Luna, Nalin, Vera,
# Diego, Min-jae; then the motif resolved in E major with the full band.
def credits():
    order = ["menu", "pit", "caldera", "cathedral", "lab", "foundry", "rooftop", "jack", "luna", "nalin", "vera", "diego", "minjae", "bjorn", "akari", "kato", "vark", "aegis", "malachi"]
    import re as _re
    pats, chans = {}, [[] for _ in range(5)]
    for k in order:
        speed, parts, p, lead = PARTS[k]
        for pn, pv in p.items():
            pats["%s_%s" % (k, pn)] = _re.sub(r"\[(\w+)\]", lambda m: "[%s_%s]" % (k, m.group(1)), pv)
        ren = lambda t: _re.sub(r"\[(\w+)\]", lambda m: "[%s_%s]" % (k, m.group(1)), t)
        head = ["@spd:%d @i:kit" % speed, "@i:bass @t:0", "@t:0", "@i:%s @t:0" % lead, ""]
        for c in range(5):
            chans[c].append(J(head[c], ren(parts[c])))
    intro = [J("@i:kit r:48", D["roll"]), "@i:bass E1:64", "r:64", "@e:1 @i:choir @vib:6,10,30 E4:16 F4:16 B4:16 A4:16", "@e:1 @i:pad E3:16 F3:16 D3:16 C3:16"]
    outro = [J("@spd:20 @i:kit", D["crashk"], drums("beat", "beat", "fill"), D["crashk"], drums("roll"), "c:32 r:32"),
             J("@i:bass @t:0", eighths("E1 F#1 G#1 A1 E1 B1"), "E1:32 r:32"),
             J("@t:0", *[chordbar(r) for r in "E2 F#2 G#2 A2 E2 B1".split()], "@i:power E2:32 r:32"),
             J("@i:lead @t:0 @vib:12,12,20 E5:16 F#5:16 B5:16 A5:16 G#5:16 B5:16 E6:32 r:32"),
             J("@i:choir @v:120 E4:16 F#4:16 G#4:16 A4:16 B4:16 D#4:16 E4:32 r:32")]
    ch = [(J(intro[c], *chans[c], outro[c]), 0) for c in range(5)]
    return song(20, ch, pats, echo=30, loop=False)

add("credits", credits())
add("caldera", _caldera)            # (after the credits: the earlier songs keep their ids)
add("bjorn", _bjorn)
add("akari", _akari)
add("cathedral", _cathedral)
add("kato", _kato)
add("vark", _vark)
add("lab", _lab)
add("foundry", _foundry)
add("rooftop", _rooftop)
add("graveyard", _graveyard)
add("aegis", _aegis)
add("malachi", _malachi)
add("sovereign", _sovereign)
add("sovereign3", _sovereign3)

# ================================================================== STINGERS (3 voices, over the ducked song)
# a fighter's intro: the first phrase of their theme on its signature sound; their victory: the
# hook resolved on a held chord.  Then the shared ones.
STINGERS["diego_intro"] = sting(20, ["@e:1 @i:brass @vib:8,12,10 G4:2 Ab4:1 B4:1 C5:2 D5:6",
                                     "@i:orch G3:2 r:4 Ab3:2 G3:4", "@i:kit t3:1 t3 t2:2 t3:1 t3 s:2 t1:1 t2 t4:2"])
STINGERS["diego_win"] = sting(20, ["@e:1 @i:brass @vib:10,12,10 B4:2 D5:2 G5:4 -:16", "@i:orch G3:4 r:4 G3:16", "@i:kit k:2 s:2 t2:2 t3:2 c:16"])
STINGERS["jack_intro"] = sting(24, ["@i:bell E6:1 r:2 E6:1 r:2 E6:3 r:3", "@i:power r:6 E2:3 G2:3", "@i:kit r:6 k:2 s:1 k:2 s:1"])
STINGERS["jack_win"] = sting(24, ["@e:1 @i:lead @vib:16,16,6 B4:3 -:3~D5:2 E5:12", "@i:power E2:6 G2:3 E2:9", "@i:kit k:2 h:1 s:2 h:1 c:12"])
STINGERS["vera_intro"] = sting(21, ["@i:kit s:2 s:1 s:1 s:2 k:2 s:2 s:1 s:1 s:2 k:2", "@i:kit m:8 m:8", "@i:bass D1:16"])
STINGERS["vera_win"] = sting(21, ["@e:1 @i:lead @vib:10,10,20 D5:4 F5:4 A5:8 -:8", "@i:choir F4:24", "@i:kit m:4 s:4 c:16"])
STINGERS["luna_intro"] = sting(22, ["@i:pluck D4:3 D4:3 Eb4:2 D4:3 D4:3 C4:2", "@i:bass D1:3 D1:3 Eb1:2 D1:8", "@i:kit k:3 t3:3 s:2 k:3 t4:3 t2:2"])
STINGERS["luna_win"] = sting(22, ["@e:1 @i:lead @vib:14,12,16 A4:4 D5:8~Eb5:4 D5:12", "@i:power D2:24", "@i:kit k:3 t3:3 s:2 c:16"])
STINGERS["nalin_intro"] = sting(19, ["@e:1 @i:reed @vib:12,18,8 F#5:2 A5:1 F#5:1 E5:2 D5:2 E5:4", "@i:bass B1:4 D2:4 E2:4", "@i:kit k:2 t3:1 t3:1 s:2 t2:1 t2:1 k:2 t4:1 t3:1"])
STINGERS["nalin_win"] = sting(19, ["@e:1 @i:reed @vib:12,18,8 B4:2 D5:2 F#5:4 B5:12", "@i:power B1:20", "@i:kit k:2 t3:2 s:4 c:12"])
STINGERS["minjae_intro"] = sting(21, ["@e:1 @i:pluck A4:2 C5:2 D5:4 E5:8", "@i:choir A3:16", "@i:kit r:8 t3:4 t1:4"])
STINGERS["minjae_win"] = sting(21, ["@e:1 @i:lead @vib:12,12,16 A4:8~A5:6 A5:16", "@i:choir A3:8 E4:16", "@i:kit k:4 s:4 c:16"])
STINGERS["bjorn_intro"] = sting(22, ["@e:1 @i:brass @vib:6,10,16 A2:6 -:2 E3:4 A2:12", "@i:choir A3:24", "@i:kit t4:2 t4:2 t3:2 k:2 t4:2 t4:2 t2:2 c:10"])
STINGERS["bjorn_win"] = sting(22, ["@e:1 @i:lead @vib:12,14,16 E5:2 A5:2 C6:4 B5:2 A5:2 E6:16", "@i:power A1:12 E2:16", "@i:kit k:2 k:2 s:4 k:2 s:2 c:16"])
STINGERS["akari_intro"] = sting(21, ["@e:1 @i:reed @vib:8,8,16 D5:6 -:2 D#5:4 D5:12", "@i:pluck D4:2 G4:2 A4:2 D5:18", "@i:kit t4:2 t4:2 t3:2 k:2 t4:2 t4:2 t2:2 c:10"])
STINGERS["akari_win"] = sting(21, ["@e:1 @i:lead @vib:12,12,16 A5:2 A#5:2 D6:4 A5:2 G5:2 D6:16", "@i:power D2:12 D2:16", "@i:kit k:2 k:2 s:4 k:2 s:2 c:16"])
STINGERS["kato_intro"] = sting(20, ["@e:1 @i:reed @vib:10,18,12 A4:6 -:2 A#4:4 A4:12", "@i:pluck A4:1 A#4 D5 E5 F5 E5 D5 A#4 A4:16", "@i:kit h:2 h h h t2:2 t3 t4 c:10"])
STINGERS["kato_win"] = sting(20, ["@e:1 @i:lead @vib:12,12,16 E5:2 F5:2 A5:4 A#5:2 A5:2 E6:16", "@i:power A1:12 A1:16", "@i:kit k:2 k:2 s:4 k:2 s:2 c:16"])
STINGERS["vark_intro"] = sting(19, ["@e:1 @i:reed @vib:20,24,6 E4:6 -:2 F4:4 E4:12", "@i:chug E1:1 E1 r E1 E1 r @i:power A#1:18", "@i:kit k:2 t4:2 k:2 t3:2 t2:2 t1:2 c:12"])
STINGERS["vark_win"] = sting(19, ["@e:1 @i:lead @vib:18,20,10 E5:2 F5:2 G#5:4 F5:2 E5:2 B5:16", "@i:power E1:12 F1:4 E1:12", "@i:kit k:2 k:2 s:4 k:2 s:2 c:16"])
STINGERS["aegis_intro"] = sting(22, ["@e:1 @i:bell B4:1 F#5:1 D5:1 B4:1 F#5:1 D5:1 B5:10", "@i:chug B1:1 B1 r:2 B1:1 B1 @i:power C2:10", "@i:kit k:2 k:2 s:2 k:2 c:8"])
STINGERS["aegis_win"] = sting(22, ["@e:1 @i:lead @vib:4,30,10 F#5:2 B5:2 C6:4 B5:2 F#5:2 B5:16", "@i:power B1:12 C2:4 B1:12", "@i:kit k:2 k:2 s:4 k:2 s:2 c:16"])
STINGERS["malachi_intro"] = sting(30, ["@e:1 @i:bell D4:6 r:2 D4:6 r:2", "@i:power D1:6 r:2 D#1:8", "@i:kit k:4 r:4 t4:4 c:4"])
STINGERS["malachi_win"] = sting(30, ["@e:1 @i:lead @vib:20,16,6 A4:4 A#4:4 D5:16", "@i:power D1:8 D#1:4 D1:12", "@i:kit k:4 t4:4 k:4 c:12"])
STINGERS["sovereign_intro"] = sting(34, ["@e:1 @i:choir D4:8 C#4:8 D4:16", "@i:organ D3:16 G#2:16", "@i:kit k:8 c:8 k:8 c:8"])
STINGERS["sovereign_win"] = sting(34, ["@e:1 @i:lead @vib:20,16,6 D5:8 C#5:4 D5:4 A5:16", "@i:organ D3:16 A#2:16", "@i:kit k:4 t4:4 k:8 c:16"])
STINGERS["perfect"] = sting(18, ["@e:1 @i:lead @vib:12,12,12 E5:2 F#5:2 B5:2 A5:2 E6:16", "@i:power E2:8 E2:16", "@i:kit k:2 k s:4 c:16"])
STINGERS["final_round"] = sting(20, ["@i:orch E3:4 F3:4 r:8", "@i:power E2:4 F2:4 r:8", "@i:kit s:1 s s s s s s s c:8"])
STINGERS["game_over"] = sting(30, ["@e:1 @i:choir @vib:6,10,20 A4:8 B4:8 F4:8 E4:16", "@i:pad A3:8 B3:8 F3:8 E3:16", "@i:power r:24 E2:16"])

# ------------------------------------------------------------------ sound test names (OPTIONS)
TITLES = {"menu": "MAIN MENU", "select": "SELECT", "pit": "THE PIT", "caldera": "THE CALDERA", "cathedral": "THE CATHEDRAL", "lab": "THE LABORATORY", "foundry": "THE FOUNDRY", "rooftop": "THE ROOFTOP", "graveyard": "THE GRAVEYARD", "diego": "DIEGO SANTOS", "jack": "JACK MERCER",
          "vera": "VERA VOLKOVA", "luna": "LUNA REYES", "nalin": "NALIN SORAYA", "minjae": "MIN-JAE PARK", "bjorn": "BJORN HALVORSEN", "akari": "AKARI KENJI", "kato": "KATO", "vark": "VARK", "aegis": "AEGIS-09", "malachi": "MALACHI", "sovereign": "THE EMPEROR",
          "boss": "THE SOVEREIGN", "tourn_intro": "TOURNAMENT", "results": "RESULTS", "end_win": "VICTORY",
          "end_lose": "DEFEAT", "credits": "CREDITS",
          "diego_intro": "DIEGO INTRO", "diego_win": "DIEGO WINS", "jack_intro": "JACK INTRO", "jack_win": "JACK WINS",
          "vera_intro": "VERA INTRO", "vera_win": "VERA WINS", "luna_intro": "LUNA INTRO", "luna_win": "LUNA WINS",
          "nalin_intro": "NALIN INTRO", "nalin_win": "NALIN WINS", "minjae_intro": "MIN-JAE INTRO", "minjae_win": "MIN-JAE WINS",
          "bjorn_intro": "BJORN INTRO", "bjorn_win": "BJORN WINS",
          "akari_intro": "AKARI INTRO", "akari_win": "AKARI WINS",
          "kato_intro": "KATO INTRO", "kato_win": "KATO WINS",
          "vark_intro": "VARK INTRO", "vark_win": "VARK WINS",
          "aegis_intro": "AEGIS-09 INTRO", "aegis_win": "AEGIS-09 WINS",
          "malachi_intro": "MALACHI INTRO", "malachi_win": "MALACHI WINS",
          "sovereign_intro": "THE SOVEREIGN APPEARS", "sovereign_win": "THE SOVEREIGN WINS",
          "perfect": "PERFECT", "final_round": "FINAL ROUND", "game_over": "GAME OVER"}

# ------------------------------------------------------------------ what plays where
CONTEXT_SONG = {"MENU": "menu", "SELECT": "select", "TOURN_INTRO": "tourn_intro", "RESULTS": "results", "BOSS": "boss",
                "END_WIN": "end_win", "END_LOSE": "end_lose", "CREDITS": "credits"}
ARENA_THEME = ["pit", "caldera", "cathedral", "lab", "foundry", "rooftop", "graveyard"]
DEFAULT_MUSIC = dict(theme="pit", intro="final_round", win="perfect")

#!/usr/bin/env python3
"""Export the soundtrack (tools/songs.py) as standard MIDI files for review in any music
program: one track per voice, General MIDI instruments and drums, the song's tempo.
Slides and vibrato are left out.  usage: midi_export.py [outdir] [song ...]"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music

PPQ = 480
GM = {"power": 30, "chug": 30, "lead": 29, "bass": 34, "pad": 89, "choir": 52, "orch": 55, "pluck": 107,
      "bell": 14, "brass": 61, "reed": 68, "organ": 19, "growl": 87, "pulse": 80, "clean": 27}
GM_DRUM = {1: 36, 2: 38, 3: 42, 4: 46, 5: 50, 6: 47, 7: 45, 8: 41, 9: 49, 10: 52, 11: 56, 12: 37}
INAME = [i[0] for i in music.INSTRUMENTS]

def vlq(n):
    out = [n & 0x7F]; n >>= 7
    while n: out.append(0x80 | (n & 0x7F)); n >>= 7
    return bytes(reversed(out))

def expand(evs, pats, depth=0):
    for e in evs:
        if e[0] == "call":
            for _ in range(e[2]): yield from expand(pats[e[1]], pats, depth + 1)
        else: yield e

def track(ch, pats, mch, row_ticks, passes):
    """events -> (abs tick, bytes) list; note numbers: ours C1 = 1 -> MIDI 24"""
    evs, t, inst, tr, vol, held, loop_t = [], 0, 0, 0, 100, None, None
    body = list(expand(ch.ev, pats))
    if passes > 1 and any(e[0] == "loop" for e in body):
        i = next(i for i, e in enumerate(body) if e[0] == "loop")
        body = body + body[i:] * (passes - 1)
    acc = None
    def off():
        nonlocal held
        if held is not None: evs.append((t, bytes([0x80 | mch, held, 0]))); held = None
    for e in body:
        k = e[0]
        if k == "inst":
            inst = e[1]
            if mch != 9 and INAME[inst] != "kit":
                evs.append((t, bytes([0xC0 | mch, GM.get(INAME[inst], 0)])))
        elif k == "tr": tr = e[1]
        elif k == "vol": vol = e[1]
        elif k == "acc": acc = e[1]
        elif k == "note":
            off()
            if INAME[inst] == "kit": n = GM_DRUM.get(e[1], 38); c = 9
            else: n = min(127, max(0, e[1] + tr + 23)); c = mch
            v = acc or vol; acc = None
            evs.append((t, bytes([0x90 | c, n, max(1, min(127, v))])))
            if c == 9: evs.append((t + row_ticks, bytes([0x80 | 9, n, 0])))
            else: held = n
            t += e[2] * row_ticks
        elif k == "tie": t += e[1] * row_ticks
        elif k == "rest": off(); t += e[1] * row_ticks
    off()
    return evs

def export(name, s, outdir, passes=2):
    row_ticks = PPQ // 4
    us_per_q = int(s["speed"] / 200 * 4 * 1e6)       # 4 rows (16ths) per quarter
    tracks = []
    tempo = bytes([0x00, 0xFF, 0x51, 0x03]) + us_per_q.to_bytes(3, "big") + bytes([0x00, 0xFF, 0x2F, 0x00])
    tracks.append(tempo)
    for i, ch in enumerate(s["ch"]):
        mch = [0, 1, 2, 3, 4][i]
        evs = sorted(track(ch, s["pats"], mch, row_ticks, passes if s.get("loop", True) else 1), key=lambda e: e[0])
        data = bytearray(); last = 0
        nm = ["drums", "bass", "rhythm", "lead", "colour"][i] if i < 5 else "ch%d" % i
        data += b"\x00\xff\x03" + vlq(len(nm)) + nm.encode()
        for tt, b in evs: data += vlq(tt - last) + b; last = tt
        data += b"\x00\xff\x2f\x00"
        tracks.append(bytes(data))
    out = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), PPQ)
    for tdat in tracks: out += b"MTrk" + struct.pack(">I", len(tdat)) + tdat
    path = os.path.join(outdir, name + ".mid")
    open(path, "wb").write(out)
    return path

if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "build", "midi")
    os.makedirs(outdir, exist_ok=True)
    names = sys.argv[2:] or list(music.SONGS)
    for n in names: print(export(n, music.SONGS[n], outdir))
    for n, st in music.STINGERS.items():
        st = dict(st, pats={}, loop=False)
        print(export("sting_" + n if not n.startswith("sting") else n, st, outdir, 1))

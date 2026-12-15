#!/usr/bin/env python3
"""SPC700 sound program for Savage Dominion: a tiny assembler, the driver, synthesized BRR
samples, and the song compiler (songs and stingers are written in tools/music.py).

Driver: 8 voices - 0-4 music (a 5-channel event sequencer: patterns, instruments and drum
kits, volume, pan, transpose, per-channel layers), 5-7 stingers (a second 3-channel
sequencer) and sound effects.  Songs live in ROM and are uploaded into the song buffer
when the 65816's audio manager (src/audio.s) changes track; stingers stay resident.

Ports (65816 -> SPC):  $2140 command counter (bump it: the driver echoes it when taken)
                       $2141 command: 0-$7F sound effect, $80 play song, $81 stop song
                             (arg = fade speed, 0 = cut), $82 layer mask, $83 upload,
                             $84 play stinger (arg = id), $85 stop stinger
                       $2142 argument
                       $2143 volume: music level << 4 | effects level (0..10)
       (SPC -> 65816): $2140 the last command counter taken, $2141 status (bit 0 song
                       playing, bit 1 stinger playing)
Upload: after $83 is taken, each transfer is 3 bytes in $2141-$2143 plus a new counter
in $2140, echoed when stored.  First: dest lo, dest hi, length lo; then length hi, -, -;
then the data.
"""
import math, os, random, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "build")
sys.path.insert(0, HERE)
import brrcheck                      # BRR Gaussian-overflow check (run on every sample at build time)

# ------------------------------------------------------------------ mini SPC700 assembler
OPS = {
    "mova,#i": 0xE8, "movx,#i": 0xCD, "movy,#i": 0x8D, "mova,d": 0xE4, "movd,a": 0xC4,
    "mova,!w": 0xE5, "mov!w,a": 0xC5, "mova,!w+x": 0xF5, "mova,!w+y": 0xF6,
    "mov!w+x,a": 0xD5, "mov!w+y,a": 0xD6, "movd,#i": 0x8F, "movd,d": 0xFA,
    "movx,a": 0x5D, "mova,x": 0x7D, "movy,a": 0xFD, "mova,y": 0xDD,
    "movd+x,a": 0xD4, "mova,d+x": 0xF4, "mova,[d]+y": 0xF7, "movx,d": 0xF8, "movd,x": 0xD8,
    "movy,d": 0xEB, "movd,y": 0xCB, "movwya,d": 0xBA, "movwd,ya": 0xDA,
    "cmpa,#i": 0x68, "cmpa,d": 0x64, "cmpx,#i": 0xC8, "cmpy,#i": 0xAD,
    "adca,#i": 0x88, "sbca,#i": 0xA8, "adca,d": 0x84, "anda,#i": 0x28, "ora,#i": 0x08,
    "ora,d": 0x04, "eora,#i": 0x48,
    "inca": 0xBC, "deca": 0x9C, "incx": 0x3D, "decx": 0x1D, "incy": 0xFC, "decy": 0xDC,
    "incd": 0xAB, "decd": 0x8B, "asla": 0x1C, "lsra": 0x5C, "xcna": 0x9F,
    "brar": 0x2F, "beqr": 0xF0, "bner": 0xD0, "bcsr": 0xB0, "bccr": 0x90, "bmir": 0x30, "bplr": 0x10,
    "call!w": 0x3F, "ret": 0x6F, "clrc": 0x60, "setc": 0x80, "mulya": 0xCF,
    "pusha": 0x2D, "popa": 0xAE, "pushx": 0x4D, "popx": 0xCE, "pushy": 0x6D, "popy": 0xEE,
    "dbnzy,r": 0xFE, "nop": 0x00, "addwya,d": 0x7A, "incwd": 0x3A,
    "mov[d]+y,a": 0xD7, "incd+x": 0xBB, "decd+x": 0x9B, "anda,d": 0x24, "cmpa,d+x": 0x74, "jmp!w": 0x5F,
    "decwd": 0x1A, "movd+x,y": 0xDB, "movy,d+x": 0xFB, "adca,d+x": 0x94, "cmpx,d": 0x3E, "eora,d": 0x44,
    "dbnzd,r": 0x6E, "sbca,d": 0xA4, "cmpa,!w": 0x65, "lsrd": 0x4B, "rola": 0x3C, "adca,!w+x": 0x95, "sbca,!w+x": 0xB5, "ora,!w+x": 0x15, "cmpa,!w+x": 0x75, "asld": 0x0B, "rold": 0x2B, "rora": 0x7C, "adca,!w+y": 0x96, "ora,d+x": 0x14,
}

def assemble(src, org, syms):
    lines = []
    for raw in src.split("\n"):
        line = raw.split(";")[0].strip()
        if not line: continue
        while ":" in line.split()[0] if line else False:
            lab, line = line.split(":", 1)
            lines.append(("label", lab.strip()))
            line = line.strip()
            if not line: break
        if line: lines.append(("ins", line))

    def val(tok, labels, final):
        tok = tok.strip()
        if tok.startswith("$"): return int(tok[1:], 16)
        if re.match(r"^-?\d+$", tok): return int(tok)
        m = re.match(r"^(\w+)([+-]\d+)?$", tok)
        if m:
            name = m.group(1)
            v = syms.get(name, labels.get(name))
            if v is None:
                if final: raise KeyError(tok)
                return 0
            return v + int(m.group(2) or 0)
        raise ValueError(tok)

    def parse(ins, labels, final):
        mn, _, rest = ins.partition(" ")
        args = [a.strip() for a in rest.split(",")] if rest.strip() else []
        if mn == "call":
            return OPS["call!w"], [("w", val(args[0].lstrip("!"), labels, final))], "call!w"
        pat, vals = [], []
        for a in args:
            al = a.lower()
            if al in ("a", "x", "y", "ya", "(x)", "(x)+"): pat.append(al); continue
            if a.startswith("#"): pat.append("#i"); vals.append(("b", val(a[1:], labels, final))); continue
            if a.startswith("["):
                pat.append("[d]+y"); vals.append(("b", val(a[1:a.index("]")], labels, final))); continue
            suffix = ""
            for s in ("+x", "+y"):
                if al.endswith(s): suffix = s; a = a[:-2]
            if a.startswith("!"): pat.append("!w" + suffix); vals.append(("w", val(a[1:], labels, final))); continue
            if mn in ("bra", "beq", "bne", "bcs", "bcc", "bmi", "bpl", "dbnz") and a == args[-1]:
                pat.append("r"); vals.append(("r", val(a, labels, final))); continue
            pat.append("d" + suffix); vals.append(("b", val(a, labels, final)))
        key = mn + ",".join(pat)
        if mn in ("bra", "beq", "bne", "bcs", "bcc", "bmi", "bpl"): key = mn + "r"
        if mn == "call": key = "call!w"
        if key not in OPS: raise KeyError("bad instruction: " + ins + " (" + key + ")")
        return OPS[key], vals, key

    def emit(final, labels):
        out = bytearray(); pc = org
        for kind, x in lines:
            if kind == "label":
                labels[x] = pc; continue
            if x.startswith(".db"):
                for t in x[3:].split(","): out.append(val(t, labels, final) & 0xFF); pc += 1
                continue
            if x.startswith(".dw"):
                for t in x[3:].split(","): out += struct.pack("<H", val(t, labels, final) & 0xFFFF); pc += 2
                continue
            op, vals, key = parse(x, labels, final)
            ins = bytearray([op])
            size = 1 + sum(2 if k == "w" else 1 for k, _ in vals)
            if key in ("movd,#i",):              # mov dp,#imm -> 8F imm dp
                ins += bytes([vals[1][1] & 0xFF, vals[0][1] & 0xFF])
            elif key == "movd,d":                # mov dst,src -> FA src dst
                ins += bytes([vals[1][1] & 0xFF, vals[0][1] & 0xFF])
            else:
                for k, v in vals:
                    if k == "b": ins.append(v & 0xFF)
                    elif k == "w": ins += struct.pack("<H", v & 0xFFFF)
                    else:
                        rel = v - (pc + size)
                        if final and not -128 <= rel <= 127: raise ValueError("branch range: " + x)
                        ins.append(rel & 0xFF)
            out += ins; pc += len(ins)
        return out
    labels = {}
    emit(False, labels)
    return emit(True, labels), labels

# ------------------------------------------------------------------ BRR
def brr(samples, loop=False):
    """16-bit samples -> BRR (filter 0 / 1, best of each block)"""
    while len(samples) % 16: samples.append(0)
    out = bytearray()
    p1 = p2 = 0
    nblk = len(samples) // 16
    for b in range(nblk):
        blk = samples[b * 16:(b + 1) * 16]
        best = None
        for filt in (0, 1):
            for shift in range(12, -1, -1):
                q1, q2 = p1, p2
                nib = []; err = 0
                for s in blk:
                    pred = 0 if filt == 0 else q1 * 15 // 16
                    d = s - pred
                    n = int(round(d / (1 << shift))) if shift else d
                    n = max(-8, min(7, n))
                    r = (n << shift) >> 1 << 1 if shift else n
                    r = (n << shift) >> 1
                    v = r * 2 + pred
                    v = max(-32768, min(32767, v))
                    err += (v - s) ** 2
                    q2, q1 = q1, v
                    nib.append(n & 15)
                if best is None or err < best[0]:
                    best = (err, filt, shift, nib, q1, q2)
        _, filt, shift, nib, p1, p2 = best
        hdr = (min(12, shift + 1) << 4) | (filt << 2)
        if b == nblk - 1: hdr |= 1 | (2 if loop else 0)
        out.append(hdr)
        for i in range(0, 16, 2): out.append((nib[i] << 4) | nib[i + 1])
    return out

def brr_simple(samples, loop=False):
    """filter-0 BRR (exact decode model: sample = (n << shift) >> 1)

    Range 12 with nibble -8 decodes to -32768, the value that triggers the S-DSP Gaussian
    overflow (three in a row wrap the interpolator's 3-tap sum and the voice crackles), so at
    range 12 the nibbles are limited to -7..7.  Loud samples clip symmetrically instead.
    tools/brrcheck.py verifies the result at build time."""
    while len(samples) % 16: samples.append(0)
    out = bytearray()
    nblk = len(samples) // 16
    for b in range(nblk):
        blk = samples[b * 16:(b + 1) * 16]
        peak = max(1, max(abs(s) for s in blk))
        rng = 0
        while rng < 12 and (7 << rng) >> 1 < peak: rng += 1
        lo = -7 if rng == 12 else -8
        nib = []
        for s in blk:
            n = int(round(s * 2 / (1 << rng))) if rng else s
            nib.append(max(lo, min(7, n)) & 15)
        hdr = (rng << 4)
        if b == nblk - 1: hdr |= 1 | (2 if loop else 0)
        out.append(hdr)
        for i in range(0, 16, 2): out.append((nib[i] << 4) | nib[i + 1])
    return out

# ------------------------------------------------------------------ samples (16-bit)
random.seed(7)
def clip(v): return max(-32000, min(32000, int(v)))
def env(i, n, a=0.002, rel=1.0):
    t = i / n
    return min(1.0, i / max(1, a * n)) * (1 - t) ** rel

def wave_saw(n=32):    return [clip(30000 * (1 - 2 * i / n) * 0.8) for i in range(n)]
def wave_square(n=32): return [clip(20000 if i < n * 0.25 else -20000) for i in range(n)]
def wave_tri(n=32):    return [clip(30000 * (1 - 4 * abs(i / n - 0.5))) - 0 for i in range(n)]

SR = 11025            # sound effects are made at 11 kHz (pitch $0800 in the table = their old 16 kHz: scaled below)
def kick():
    n = int(SR * 0.22); ph = 0; out = []
    for i in range(n):
        f = 45 + 120 * math.exp(-i / (SR * 0.03))
        ph += 2 * math.pi * f / SR
        out.append(clip(30000 * math.sin(ph) * env(i, n, 0.001, 1.6)))
    return out
def snare():
    n = int(SR * 0.18); out = []; ph = 0; lp = 0
    for i in range(n):
        ph += 2 * math.pi * 190 / SR
        nz = random.uniform(-1, 1); lp = lp * 0.4 + nz * 0.6
        out.append(clip((lp * 22000 + math.sin(ph) * 9000 * math.exp(-i / (SR * 0.03))) * env(i, n, 0.001, 2.2)))
    return out
def hat():
    n = int(SR * 0.05); out = []; prev = 0
    for i in range(n):
        nz = random.uniform(-1, 1); hp = nz - prev; prev = nz
        out.append(clip(hp * 12000 * env(i, n, 0.001, 2.5)))
    return out
def hit(heavy):
    n = int(SR * (0.26 if heavy else 0.13)); out = []; ph = 0; lp = 0
    for i in range(n):
        f = (60 if heavy else 110) + 200 * math.exp(-i / (SR * 0.02))
        ph += 2 * math.pi * f / SR
        nz = random.uniform(-1, 1); lp = lp * (0.75 if heavy else 0.5) + nz * (0.25 if heavy else 0.5)
        v = math.sin(ph) * 20000 * math.exp(-i / (SR * (0.08 if heavy else 0.04))) + lp * 26000 * math.exp(-i / (SR * 0.025))
        out.append(clip(v * env(i, n, 0.0005, 1.0)))
    return out
def block():
    n = int(SR * 0.1); out = []
    for i in range(n):
        t = i / SR
        v = (math.sin(2 * math.pi * 1800 * t) + 0.6 * math.sin(2 * math.pi * 2710 * t) + 0.4 * random.uniform(-1, 1)) * 12000
        out.append(clip(v * math.exp(-i / (SR * 0.02))))
    return out
def swish():
    n = int(SR * 0.16); out = []; lp = 0
    for i in range(n):
        t = i / n
        a = 0.15 + 0.8 * math.sin(math.pi * t)
        nz = random.uniform(-1, 1); lp = lp * (0.85 - 0.5 * t) + nz * (0.15 + 0.5 * t)
        out.append(clip(lp * 26000 * a * (1 - t)))
    return out
def thud():
    n = int(SR * 0.3); out = []; ph = 0; lp = 0
    for i in range(n):
        ph += 2 * math.pi * (40 + 50 * math.exp(-i / (SR * 0.05))) / SR
        nz = random.uniform(-1, 1); lp = lp * 0.9 + nz * 0.1
        out.append(clip((math.sin(ph) * 26000 + lp * 30000) * env(i, n, 0.001, 1.8)))
    return out
def splash():
    n = int(SR * 0.4); out = []; lp = 0
    for i in range(n):
        t = i / n
        nz = random.uniform(-1, 1); lp = lp * 0.55 + nz * 0.45
        bub = math.sin(2 * math.pi * (300 + 200 * math.sin(i * 0.002)) * i / SR) * 0.3
        out.append(clip((lp + bub * (t > 0.2)) * 24000 * min(1, i / (SR * 0.01)) * (1 - t) ** 1.5))
    return out
def shot():
    """a pistol shot: a hard crack of bright noise over a short low thump"""
    n = int(SR * 0.28); out = []; lp = 0; ph = 0
    for i in range(n):
        t = i / SR
        nz = random.uniform(-1, 1); lp = lp * 0.25 + nz * 0.75
        ph += 2 * math.pi * (70 + 90 * math.exp(-t / 0.02)) / SR
        crack = lp * 30000 * math.exp(-t / 0.035)
        thump = math.sin(ph) * 20000 * math.exp(-t / 0.06)
        out.append(clip((crack + thump) * min(1, i / (SR * 0.0005))))
    return out
def gong():
    n = int(SR * 0.55); out = []
    parts = [(220, 1.0), (331, 0.6), (467, 0.45), (603, 0.3), (859, 0.2)]
    for i in range(n):
        t = i / SR
        v = sum(a * math.sin(2 * math.pi * f * t) for f, a in parts) * 9000
        out.append(clip(v * min(1, i / (SR * 0.003)) * math.exp(-t * 3.0)))
    return out

def blade():
    """a sword cut: a fast airy whoosh with a thin steel ring riding on it"""
    n = int(SR * 0.12); out = []; lp = 0
    for i in range(n):
        t = i / n; ts = i / SR
        a = 0.2 + 0.8 * math.sin(math.pi * min(1.0, t * 1.4))
        nz = random.uniform(-1, 1); lp = lp * (0.6 - 0.4 * t) + nz * (0.4 + 0.4 * t)
        ring = (math.sin(2 * math.pi * 3100 * ts) + 0.5 * math.sin(2 * math.pi * 4650 * ts)) * math.exp(-ts / 0.09)
        out.append(clip((lp * 18000 * a + ring * 6000) * (1 - t)))
    return out
def slash():
    """the sword bites: a wet, hard cut"""
    n = int(SR * 0.2); out = []; lp = 0; ph = 0
    for i in range(n):
        ts = i / SR
        nz = random.uniform(-1, 1); lp = lp * 0.35 + nz * 0.65
        ph += 2 * math.pi * (90 + 160 * math.exp(-ts / 0.015)) / SR
        out.append(clip((lp * 26000 * math.exp(-ts / 0.03) + math.sin(ph) * 16000 * math.exp(-ts / 0.05)) * min(1, i / (SR * 0.0005))))
    return out
def clang():
    """steel on steel: a bright strike that rings on (inharmonic partials)"""
    n = int(SR * 0.26); out = []
    parts = [(1870, 1.0), (2913, 0.7), (4121, 0.5), (5340, 0.35), (1210, 0.4)]
    for i in range(n):
        ts = i / SR
        v = sum(a * math.sin(2 * math.pi * f * ts) for f, a in parts) * 7000 * math.exp(-ts * 9.0) * (1 - i / n)
        v += random.uniform(-1, 1) * 16000 * math.exp(-ts / 0.006)
        out.append(clip(v))
    return out

# Fighters' voices: a shout synthesized from a glottal buzz through three vowel formants
# gliding from one vowel to another, a breathy (or hissed) onset, the pitch snapping up and
# falling away; "rasp" roughens a man's yell with jitter and a growl an octave down.  Each
# fighter has one sample, played at three pitches (voiceTab): a cry on their strikes, a yell
# on the heavy ones and their victory, and the cry going down, lower.
VOICES = {   # name: f0 (Hz), rise, fall, vowel from -> to ((F1, F2, F3)), breath, hiss onset (s), rasp, length (s)
    "kiai":  dict(f0=300, rise=70, fall=60, va=(800, 1250, 2750), vb=(500, 2150, 2950), breath=0.12, hiss=0.0, rasp=0.0, dur=0.24),   # Akari: "HAI!"
    "vjack": dict(f0=128, rise=18, fall=26, va=(620, 1180, 2400), vb=(600, 1150, 2400), breath=0.30, hiss=0.0, rasp=0.35, dur=0.18),  # "HUH!"
    "vluna": dict(f0=290, rise=50, fall=50, va=(480, 1900, 2700), vb=(820, 1320, 2800), breath=0.10, hiss=0.0, rasp=0.0, dur=0.22),   # "E-AH!"
    "vnalin": dict(f0=250, rise=30, fall=50, va=(780, 1250, 2750), vb=(760, 1220, 2700), breath=0.25, hiss=0.07, rasp=0.0, dur=0.24), # "TSS-HAH"
    "vvera": dict(f0=205, rise=25, fall=40, va=(780, 1250, 2700), vb=(740, 1200, 2650), breath=0.18, hiss=0.0, rasp=0.10, dur=0.17),  # "HAH!"
    "vminjae": dict(f0=160, rise=40, fall=45, va=(300, 2200, 2900), vb=(720, 1200, 2500), breath=0.12, hiss=0.0, rasp=0.12, dur=0.22),  # "HYAH!"
    "vdiego": dict(f0=104, rise=14, fall=20, va=(700, 1100, 2400), vb=(720, 1120, 2420), breath=0.22, hiss=0.0, rasp=0.50, dur=0.27),  # "RAAH!"
    "vbjorn": dict(f0=90, rise=12, fall=18, va=(700, 1100, 2400), vb=(520, 860, 2300), breath=0.28, hiss=0.0, rasp=0.70, dur=0.30),   # "HRAAGH"
    "vkato": dict(f0=132, rise=8, fall=30, va=(560, 1040, 2400), vb=(420, 900, 2300), breath=0.46, hiss=0.05, rasp=0.12, dur=0.15),   # "TSSH-hm": restrained
}

def voice(v):
    n = int(SR * v["dur"]); out = []
    F = [(fa, fb, bw, g) for fa, fb, bw, g in zip(v["va"], v["vb"], (90, 110, 160), (1.0, 0.55, 0.28))]
    st = [[0.0, 0.0] for _ in F]
    ph = 0.0; sub = 0.0; jit = 0.0
    hz = v["hiss"]; t_on = hz + 0.012
    rnd = random.Random(hash(v["f0"] * 1000 + v["dur"] * 7))
    hp = 0.0
    for i in range(n):
        ts = i / SR
        tv = max(0.0, ts - hz)
        f0 = v["f0"] + v["rise"] * math.sin(math.pi * min(1.0, tv / 0.07)) - v["fall"] * max(0.0, (tv - 0.07) / max(0.01, v["dur"] - hz - 0.07))
        if v["rasp"]:
            jit = jit * 0.9 + rnd.uniform(-1, 1) * 0.1
            f0 *= 1 + jit * 0.08 * v["rasp"]
        ph = (ph + f0 / SR) % 1.0
        sub = (sub + f0 / 2 / SR) % 1.0
        voiced = (2 * ph - 1) - 0.6 * math.sin(2 * math.pi * ph)
        if v["rasp"]:
            voiced += v["rasp"] * 0.7 * math.sin(2 * math.pi * sub) * (0.6 + 0.4 * rnd.random())
        breath = rnd.uniform(-1, 1)
        vmix = min(1.0, max(0.0, (ts - t_on) / 0.02))
        x = voiced * vmix + breath * (0.9 * (1 - vmix) + v["breath"])
        if ts < hz:                                                         # a hiss: high noise through the teeth
            hp = 0.6 * hp + 0.4 * breath
            x = (breath - hp) * 1.6
        k = min(1.0, max(0.0, (ts - t_on - 0.02) / 0.08))
        y = 0.0
        for j, (fa, fb, bw, g) in enumerate(F):
            f = fa + (fb - fa) * k
            r = math.exp(-math.pi * bw / SR); c = 2 * r * math.cos(2 * math.pi * f / SR)
            vv = x * (1 - r) * 2 + c * st[j][0] - r * r * st[j][1]
            st[j][1], st[j][0] = st[j][0], vv
            y += vv * g
        if ts < hz: y = x * 0.5
        tail = v["dur"] - 0.09
        env = min(1.0, ts / 0.012) * (1.0 if ts < tail else math.exp(-(ts - tail) / 0.035))
        out.append(clip(math.tanh(y * 1.4) * 20000 * env))
    return out

def kiai():
    return voice(VOICES["kiai"])

import sound_bank
SAMPLES = [  # name, data, loop start (None: one-shot)
    ("saw", wave_saw(), 0), ("square", wave_square(), 0), ("tri", wave_tri(), 0),
    ("hit", hit(False), None), ("hithv", hit(True), None), ("block", block(), None),
    ("swish", swish(), None), ("thud", thud(), None), ("splash", splash(), None), ("gong", gong(), None),
    ("shot", shot(), None), ("blade", blade(), None), ("clang", clang(), None),
] + [(nm, voice(v), None) for nm, v in VOICES.items()] + sound_bank.samples()
SIDX = {s[0]: i for i, s in enumerate(SAMPLES)}


# sound effects: name -> (sample, pitch, volume, voice); voices 5-7 (0-4 are the music's)
SFX = [
    ("SWISH", "swish", 0x0800, 70, 5),
    ("HIT", "hit", 0x0800, 100, 6),
    ("HITHV", "hithv", 0x0800, 112, 6),
    ("BLOCK", "block", 0x0800, 90, 6),
    ("THUD", "thud", 0x0800, 100, 7),
    ("SPLASH", "splash", 0x0800, 100, 7),
    ("GONG", "gong", 0x0800, 110, 7),
    ("SELECT", "block", 0x0C00, 70, 7),
    ("CONFIRM", "gong", 0x1000, 80, 7),
    ("COMBO", "gong", 0x1600, 120, 7),
    ("BREAKER", "hithv", 0x0500, 127, 7),
    ("SHOT", "shot", 0x0800, 124, 5),
    ("BLADE", "blade", 0x0800, 96, 5),
    ("SLASH", "hithv", 0x0B00, 120, 6),     # (no room for its own sample: the heavy hit, sharper)
    ("CLANG", "clang", 0x0800, 120, 7),
    ("DRAW", "blade", 0x0600, 80, 7),       # the sword leaving or entering the scabbard: a lower ring
    ("ROAR", "growl", 0x0300, 127, 7, (0xDF, 0xB3)),  # a berserker's rage: the growl voice, down low, fading
    # fighters' voices (voiceTab: the first of each three): a cry, a yell (heavy blows, the
    # victory), going down.  Akari's first: KIAI, KIAIHV, KIAIKO
    ("KIAI", "kiai", 0x0880, 96, 5), ("KIAIHV", "kiai", 0x0700, 118, 5), ("KIAIKO", "kiai", 0x0560, 104, 5),
    ("VJACK", "vjack", 0x0880, 104, 5), ("VJACKHV", "vjack", 0x0760, 122, 5), ("VJACKKO", "vjack", 0x0600, 110, 5),
    ("VLUNA", "vluna", 0x0880, 96, 5), ("VLUNAHV", "vluna", 0x0700, 118, 5), ("VLUNAKO", "vluna", 0x0560, 104, 5),
    ("VNALIN", "vnalin", 0x0880, 96, 5), ("VNALINHV", "vnalin", 0x0720, 118, 5), ("VNALINKO", "vnalin", 0x0580, 104, 5),
    ("VVERA", "vvera", 0x0880, 100, 5), ("VVERAHV", "vvera", 0x0740, 120, 5), ("VVERAKO", "vvera", 0x0580, 106, 5),
    ("VMINJAE", "vminjae", 0x0880, 100, 5), ("VMINJAEHV", "vminjae", 0x0740, 120, 5), ("VMINJAEKO", "vminjae", 0x0600, 108, 5),
    ("VDIEGO", "vdiego", 0x0880, 108, 5), ("VDIEGOHV", "vdiego", 0x0760, 124, 5), ("VDIEGOKO", "vdiego", 0x0600, 112, 5),
    ("VBJORN", "vbjorn", 0x0880, 108, 5), ("VBJORNHV", "vbjorn", 0x0760, 124, 5), ("VBJORNKO", "vbjorn", 0x0600, 112, 5),
    ("VKATO", "vkato", 0x0880, 84, 5), ("VKATOHV", "vkato", 0x0700, 104, 5), ("VKATOKO", "vkato", 0x0580, 100, 5),
    # Vark has no words: the growl, pitched up for a snarl, down for the heavy blows and the KO
    ("VVARK", "growl", 0x0700, 104, 5), ("VVARKHV", "growl", 0x0500, 124, 5), ("VVARKKO", "growl", 0x0380, 118, 5),
    # AEGIS-09: Vera's voice pitched up and thinned for a synthetic one; System Override's
    # power-up (the blade ring dropped low) and its vent (a long low hiss of the splash)
    ("VAEGIS", "vvera", 0x0A00, 92, 5), ("VAEGISHV", "vvera", 0x0900, 108, 5), ("VAEGISKO", "vvera", 0x0700, 104, 5),
    ("VMALACHI", "growl", 0x0340, 112, 5), ("VMALACHIHV", "vbjorn", 0x0500, 124, 5), ("VMALACHIKO", "growl", 0x0260, 120, 5),
    ("OVRUP", "blade", 0x0300, 124, 7), ("VENT", "splash", 0x0500, 96, 7),
]

# ------------------------------------------------------------------ pitches
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}
def nn(s):          # "A2" -> note number (C1 = 1)
    name, octv = s[:-1], int(s[-1])
    return (octv - 1) * 12 + NOTE[name] + 1
def pitch_of(n):    # 32-sample waveforms: 1000 Hz at $1000 (instruments carry a tune offset)
    f = 32.703 * 2 ** ((n - 1) / 12)
    return min(0x3FFF, int(round(f / 1000 * 4096)))

# ------------------------------------------------------------------ song compiler
# Channel bytecode:  $00 end | $01-$60 note (then wait) | $61 tie | $62 rest (key off)
#   $80+n duration n+1 rows | $C0+i instrument | $E0 v volume | $E1 p pan (0-16)
#   $E2 n lo hi call a pattern n times | $E3 return | $E4 lo hi jump | $E5 t transpose
#   $E6 d r w vibrato (depth, rate, delay ticks; depth 0 = off) | $E7 n lo hi slide to note n,
#   step per tick (from the next note or tie) | $E8 v accent (next note's volume) | $E9 0/1 echo
#   | $EA s speed (ticks per row)
# Addresses are relative to the song (or stinger bank) start.
END, TIE, REST = 0x00, 0x61, 0x62
class Chan:
    """one channel's events, built with the methods below (or from text: tools/music.py)"""
    def __init__(self, inst=0, vol=127, pan=8, layer=0):
        self.ev = [("inst", inst), ("vol", vol), ("pan", pan)]; self.layer = layer
    def n(self, note, dur, slide=None):
        if slide: self.ev.append(("slide", nn(slide[0]) if isinstance(slide[0], str) else slide[0], slide[1]))
        self.ev.append(("note", nn(note) if isinstance(note, str) else note, dur)); return self
    def k(self, drum, dur):  self.ev.append(("note", drum, dur)); return self       # drum kit hit
    def tie(self, dur, slide=None):
        if slide: self.ev.append(("slide", nn(slide[0]) if isinstance(slide[0], str) else slide[0], slide[1]))
        self.ev.append(("tie", dur)); return self
    def rest(self, dur):     self.ev.append(("rest", dur)); return self
    def inst(self, i):       self.ev.append(("inst", i)); return self
    def vol(self, v):        self.ev.append(("vol", v)); return self
    def pan(self, p):        self.ev.append(("pan", p)); return self
    def tr(self, t):         self.ev.append(("tr", t)); return self
    def pat(self, name, times=1): self.ev.append(("call", name, times)); return self
    def loop(self):          self.ev.append(("loop",)); return self               # the jump target

TUNES = {}            # instrument index -> tune (set by tools/music.py) for slide steps
def encode(events, pats, here, addr_of, speed=12, state=None):
    """events -> bytes; pattern calls resolved through addr_of (relative addresses).
    state carries instrument / transpose / last note / speed across patterns (approximately)"""
    out = bytearray(); dur = None; loop_at = None
    st = state if state is not None else {}
    st.setdefault("speed", speed); st.setdefault("inst", 0); st.setdefault("tr", 0); st.setdefault("note", 49)
    pend = None
    def setdur(d):
        nonlocal dur
        if d != dur: out.append(0x80 + d - 1); dur = d
    def pitch(n):
        k = max(1, min(96, n + st["tr"] + TUNES.get(st["inst"], 0)))
        return pitch_of(k)
    for e in events:
        k = e[0]
        if k == "slide": pend = (e[1], e[2]); continue
        if k in ("note", "tie") and pend:
            tgt, rows = pend; pend = None
            src = e[1] if k == "note" else st["note"]
            ticks = max(1, rows * st["speed"])
            step = int(round((pitch(tgt) - pitch(src)) / ticks)) or (1 if tgt > src else -1)
            out += bytes([0xE7, tgt, step & 0xFF, (step >> 8) & 0xFF])
        if k in ("note", "tie", "rest"):
            d = e[-1]; first = True
            while d > 0:
                step_ = min(64, d); setdur(step_)
                if first: out.append(e[1] if k == "note" else (TIE if k == "tie" else REST))
                else: out.append(TIE)
                first = False; d -= step_
            if k == "note": st["note"] = e[1]
        elif k == "inst": out.append(0xC0 + e[1]); st["inst"] = e[1]
        elif k == "vol": out += bytes([0xE0, e[1]])
        elif k == "pan": out += bytes([0xE1, e[1]])
        elif k == "tr": out += bytes([0xE5, e[1] & 0xFF]); st["tr"] = e[1]
        elif k == "vib": out += bytes([0xE6, e[1], e[2], e[3]])
        elif k == "acc": out += bytes([0xE8, e[1]])
        elif k == "echo": out += bytes([0xE9, e[1]])
        elif k == "tempo": out += bytes([0xEA, e[1]]); st["speed"] = e[1]
        elif k == "call":
            a = addr_of(e[1]); out += bytes([0xE2, e[2], a & 0xFF, a >> 8]); dur = None
        elif k == "loop": loop_at = here + len(out); dur = None
        elif k == "ret": out.append(0xE3)
        else: raise ValueError(e)
    return out, loop_at

def compile_song(song, base=0):
    """song dict -> bytes: header (speed, echo volume, 5 channel pointers, 5 layers) then the
    patterns and channels.  Looping songs jump back to each channel's loop() (or its start)."""
    nch = len(song["ch"]); assert nch <= 5
    pats = song.get("pats", {})
    hdr = 2 + 10 + 5
    sp = song["speed"]
    blobs, addr = {}, {}
    pos = hdr
    for name, evs in pats.items():
        b, _ = encode(list(evs) + [("ret",)], pats, 0, lambda n: 0, sp)
        addr[name] = base + pos; pos += len(b)
    for name, evs in pats.items():
        blobs[name], _ = encode(list(evs) + [("ret",)], pats, 0, lambda n: addr[n], sp)
    out = bytearray(hdr)
    out[0] = sp
    out[1] = song.get("echo", 0)
    for name in pats: out += blobs[name]
    for i, ch in enumerate(song["ch"]):
        start = base + len(out)
        b, loop_at = encode(ch.ev, pats, start, lambda n: addr[n], sp)
        if song.get("loop", True):
            tgt = loop_at if loop_at is not None else start
            b += bytes([0xE4, tgt & 0xFF, tgt >> 8])
        else: b.append(END)
        out[2 + i * 2:4 + i * 2] = bytes([start & 0xFF, start >> 8])
        out[12 + i] = ch.layer
        out += b
    return bytes(out)

def compile_stingers(stingers, base):
    """stinger bank: count, then per stinger speed + 3 channel pointers (7 bytes), then data"""
    n = len(stingers)
    out = bytearray(1 + 7 * n); out[0] = n
    for i, st in enumerate(stingers):
        assert len(st["ch"]) <= 3
        out[1 + i * 7] = st["speed"]
        for c, ch in enumerate(st["ch"]):
            start = base + len(out)
            b, _ = encode(ch.ev, {}, start, None, st["speed"]); b.append(END)
            out[2 + i * 7 + c * 2:4 + i * 7 + c * 2] = bytes([(start - base) & 0xFF, (start - base) >> 8])
            out += b
    return bytes(out)

# ------------------------------------------------------------------ driver
DRIVER = """
cmd     .equ $00        ; last command counter taken
tmp     .equ $01
arg     .equ $02
ptr     .equ $03        ; (2) event / upload pointer
vol     .equ $05        ; port 3: music level << 4 | effects level
mlev    .equ $06        ; music level after fade and ducking (0..16)
slev    .equ $07        ; stinger level
fade    .equ $08        ; 16 = full .. 0
fadesp  .equ $09        ; ticks per fade step, 0 = not fading
fadet   .equ $0A
mplay   .equ $0B        ; song playing
splay   .equ $0C        ; stinger playing
mspeed  .equ $0D        ; timer ticks per row
mtick   .equ $0E
sspeed  .equ $0F
stick   .equ $10
layers  .equ $11        ; bit n: layer n+1 audible (layer 0 always is)
kon     .equ $12
koff    .equ $13
dspv    .equ $14
nt      .equ $15
t3      .equ $16
t4      .equ $17
lastvol .equ $18
len     .equ $19        ; (2) upload length
cnt     .equ $1B
vb      .equ $1C
eon     .equ $1D        ; echo on (voice bits)
fadeup  .equ $1E        ; 1 = the fade is rising
t5      .equ $1F
fxl     .equ $A8        ; slide / vibrato work: pitch, offset high byte
fxh     .equ $A9
fxo     .equ $AA
c_pl    .equ $20        ; per channel (8): event pointer
c_ph    .equ $28
c_wait  .equ $30        ; rows to the next event
c_dur   .equ $38
c_inst  .equ $40
c_vol   .equ $48
c_pan   .equ $50
c_tr    .equ $58
c_on    .equ $60
c_rl    .equ $68        ; pattern return address
c_rh    .equ $70
c_rc    .equ $78        ; pattern repeats left
c_sl    .equ $80        ; pattern start (for repeats)
c_sh    .equ $88
c_lay   .equ $90        ; layer (0 = always)
c_base  .equ $98        ; data page of the song / stinger bank
c_bv    .equ $A0        ; note volume before levels (for refreshes)

start:
        mov $F6,#0          ; (not ready: the 65816 waits for $5A here)
        mov x,#0
        mov a,#0
clr:    mov $00+x,a
        inc x
        cmp x,#$F0
        bne clr
        mov $F2,#$6C
        mov $F3,#$20        ; FLG: unmute, no echo writes
        mov $F2,#$0C
        mov $F3,#$50        ; MVOL L
        mov $F2,#$1C
        mov $F3,#$50        ; MVOL R
        mov $F2,#$2C
        mov $F3,#$00
        mov $F2,#$3C
        mov $F3,#$00        ; EVOL
        mov $F2,#$4D
        mov $F3,#$00        ; EON
        mov $F2,#$3D
        mov $F3,#$00        ; NON
        mov $F2,#$2D
        mov $F3,#$00        ; PMON
        mov $F2,#$5D
        mov $F3,#DIRPAGE    ; sample directory
        mov $F2,#$5C
        mov $F3,#$00        ; KOFF
        ; echo: clear its buffer ($E800-$FFFF), 48 ms delay, a gentle low-pass, light feedback
        mov ptr,#0
        mov ptr+1,#ECHOPAGE
        mov y,#0
        mov a,#0
ec_clr: mov [ptr]+y,a
        inc y
        bne ec_clr
        inc ptr+1
        bne ec_clr
        mov $F2,#$6D
        mov $F3,#ECHOPAGE   ; ESA
        mov $F2,#$7D
        mov $F3,#ECHODL     ; EDL
        mov $F2,#$0D
        mov $F3,#$38        ; EFB
        mov x,#0
ec_fir: mov a,x
        xcn a
        or a,#$0F
        mov $F2,a
        mov a,!firtab+x
        mov $F3,a
        inc x
        cmp x,#8
        bne ec_fir
        mov $F2,#$6C
        mov $F3,#$00        ; FLG: unmuted, echo writes on
        mov $FA,#40         ; timer 0: 8 kHz / 40 = 200 Hz
        mov $F1,#$01
        mov fade,#16
        mov layers,#$FF
        mov lastvol,#$FF
        mov a,$F4
        mov cmd,a
        mov $F4,a
        mov $F6,#$5A        ; ready

main:   mov a,$F7
        mov vol,a
        cmp a,lastvol
        beq m_cmd
        mov lastvol,a
        call levels
m_cmd:  mov a,$F4
        cmp a,cmd
        beq m_tick
        mov cmd,a
        mov a,$F6
        mov arg,a
        mov a,$F5
        mov tmp,a
        mov a,cmd
        mov $F4,a           ; taken
        mov a,tmp
        call command
m_tick: mov a,splay
        asl a
        or a,mplay
        mov $F5,a           ; status
        mov a,$FD
        beq main
        mov t4,a
m_tk:   call tick
        dbnz t4,m_tk
        jmp !main

; ---- A = command, arg
command:
        cmp a,#$80
        bcs cm_sp
        jmp !sfx
cm_sp:  cmp a,#$80
        bne cm_1
        jmp !songplay
cm_1:   cmp a,#$81
        bne cm_2
        jmp !songstop
cm_2:   cmp a,#$82
        bne cm_3
        mov a,arg
        mov layers,a
        jmp !refresh
cm_3:   cmp a,#$83
        bne cm_4
        jmp !upload
cm_4:   cmp a,#$84
        bne cm_5
        jmp !stingplay
cm_5:   cmp a,#$85
        bne cm_6
        jmp !stingstop
cm_6:   ret

; ---- sound effect: A = id
sfx:    asl a
        asl a
        asl a
        mov y,a                 ; y = id * 8
        mov a,!sfxtab+y         ; voice
        xcn a
        mov dspv,a
        mov $F2,a               ; VOL L
        mov a,!sfxtab+1+y
        call sscale
        mov $F3,a
        inc $F2                 ; VOL R
        mov $F3,a
        inc $F2                 ; PITCH L
        mov a,!sfxtab+2+y
        mov $F3,a
        inc $F2                 ; PITCH H
        mov a,!sfxtab+3+y
        mov $F3,a
        inc $F2                 ; SRCN
        mov a,!sfxtab+4+y
        mov $F3,a
        inc $F2                 ; ADSR1 (0 -> GAIN: a one-shot sample at full)
        mov a,!sfxtab+6+y
        mov $F3,a
        inc $F2                 ; ADSR2 (a looped voice fades out on its own)
        mov a,!sfxtab+7+y
        mov $F3,a
        inc $F2                 ; GAIN
        mov $F3,#$7F
        mov $F2,#$5C
        mov $F3,#$00
        mov $F2,#$4C            ; KON
        mov a,!sfxtab+5+y
        mov $F3,a
        ret

; ---- the song in the buffer: channels 0-4
songplay:
        mov $F2,#$5C
        mov $F3,#$1F
        mov a,!SONGBUF
        mov mspeed,a
        mov mtick,#0
        mov x,#0
sp_ch:  mov a,x
        asl a
        mov y,a
        mov a,!SONGBUF+2+y
        mov c_pl+x,a
        mov a,!SONGBUF+3+y
        mov c_ph+x,a
        or a,c_pl+x
        beq sp_off
        mov a,c_ph+x
        clrc
        adc a,#SONGHI
        mov c_ph+x,a
        mov a,#SONGHI
        mov c_base+x,a
        mov a,!SONGBUF+12+x
        mov c_lay+x,a
        call chinit
        bra sp_nx
sp_off: mov a,#0
        mov c_on+x,a
sp_nx:  inc x
        cmp x,#5
        bne sp_ch
        mov fade,#16
        mov fadesp,#0
        mov fadeup,#0
        mov a,arg               ; fade in?
        beq sp_fi
        mov fadesp,a
        mov fadet,a
        mov fade,#0
        mov fadeup,#1
sp_fi:  mov $F2,#$2C            ; echo volume: the song's own
        mov a,!SONGBUF+1
        mov $F3,a
        mov $F2,#$3C
        mov $F3,a
        mov eon,#0
        mov $F2,#$4D
        mov $F3,#$00
        mov mplay,#1
        mov $F2,#$5C
        mov $F3,#$00
        jmp !levels

chinit: mov a,#1
        mov c_on+x,a
        mov c_wait+x,a
        mov c_dur+x,a
        mov a,#0
        mov c_inst+x,a
        mov c_tr+x,a
        mov c_rc+x,a
        mov c_bv+x,a
        mov a,#127
        mov c_vol+x,a
        mov a,#8
        mov c_pan+x,a
        mov a,#0
        mov !v_flag+x,a
        mov !v_vd+x,a
        mov !v_acc+x,a
        mov !v_qn+x,a
        ret

songstop:
        mov a,arg
        beq ss_now
        mov fadesp,a
        mov fadet,a
        ret
ss_now: mov mplay,#0
        mov fadesp,#0
        mov a,#0
        mov x,#0
ss_lp:  mov c_on+x,a
        inc x
        cmp x,#5
        bne ss_lp
        mov $F2,#$5C
        mov $F3,#$1F
        ret

; ---- stinger arg from the bank: channels 5-7
stingplay:
        mov a,arg
        mov y,#7
        mul ya
        mov y,a                 ; y = id * 7 (< 256)
        mov a,!STINGBUF+1+y
        mov sspeed,a
        mov stick,#0
        mov $F2,#$5C
        mov $F3,#$E0
        mov x,#5
sg_ch:  mov a,!STINGBUF+2+y
        mov c_pl+x,a
        mov a,!STINGBUF+3+y
        mov c_ph+x,a
        or a,c_pl+x
        beq sg_off
        mov a,!STINGBUF+2+y
        clrc
        adc a,#STINGLO
        mov c_pl+x,a
        mov a,c_ph+x
        adc a,#STINGHI
        mov c_ph+x,a
        mov a,#STINGHI
        mov c_base+x,a
        mov a,#0
        mov c_lay+x,a
        call chinit
        bra sg_nx
sg_off: mov a,#0
        mov c_on+x,a
sg_nx:  inc y
        inc y
        inc x
        cmp x,#8
        bne sg_ch
        mov splay,#1
        mov $F2,#$5C
        mov $F3,#$00
        call levels
        jmp !refresh

stingstop:
        mov splay,#0
        mov a,#0
        mov c_on+5,a
        mov c_on+6,a
        mov c_on+7,a
        call levels
        jmp !refresh

; ---- upload into audio RAM (see the header): music stops
upload: mov a,#0
        mov mplay,a
        mov splay,a
        mov x,#0
up_off: mov c_on+x,a
        inc x
        cmp x,#8
        bne up_off
        mov $F2,#$5C
        mov $F3,#$FF
        call upwait
        mov a,$F5
        mov ptr,a
        mov a,$F6
        mov ptr+1,a
        mov a,$F7
        mov len,a
        call upack
        call upwait
        mov a,$F5
        mov len+1,a
        call upack
        mov y,#0
up_lp:  movw ya,len
        beq up_end
        call upwait
        mov a,$F5
        call upbyte
        mov a,$F6
        call upbyte
        mov a,$F7
        call upbyte
        call upack
        bra up_lp
up_end: mov $F2,#$5C
        mov $F3,#$00
        ret
upwait: mov a,$F4
        cmp a,cmd
        beq upwait
        mov cmd,a
        ret
upack:  mov a,cmd
        mov $F4,a
        ret
upbyte: mov tmp,a
        movw ya,len
        beq ub_r
        mov y,#0
        mov a,tmp
        mov [ptr]+y,a
        incw ptr
        decw len
ub_r:   ret

; ---- 200 Hz
tick:   call fx
        mov a,fadesp
        beq tk_mus
        dec fadet
        bne tk_mus
        mov fadet,fadesp
        mov a,fadeup
        beq tk_dn
        inc fade                ; fading in
        mov a,fade
        cmp a,#16
        bne tk_fd
        mov fadesp,#0
        bra tk_fd
tk_dn:  dec fade
        bne tk_fd
        mov arg,#0
        call songstop
        call levels
        bra tk_mus
tk_fd:  call levels
        call refresh
tk_mus: mov a,mplay
        beq tk_st
        mov a,mtick
        beq tk_mr
        dec mtick
        bra tk_st
tk_mr:  mov a,mspeed
        mov mtick,a
        dec mtick
        mov x,#0
        mov t3,#5
        call rows
        mov a,cnt
        bne tk_st
        mov mplay,#0            ; every channel ended
tk_st:  mov a,splay
        beq tk_r
        mov a,stick
        beq tk_sr
        dec stick
        ret
tk_sr:  mov a,sspeed
        mov stick,a
        dec stick
        mov x,#5
        mov t3,#3
        call rows
        mov a,cnt
        bne tk_r
        mov splay,#0            ; stinger over: the song comes back up
        call levels
        call refresh
tk_r:   ret

; X = first channel, t3 = channels: one row each; cnt = channels still on
rows:   mov kon,#0
        mov koff,#0
        mov cnt,#0
        mov $F2,#$5C
        mov $F3,#$00
rw_lp:  mov a,c_on+x
        beq rw_nx
        call chrow
        mov a,c_on+x
        beq rw_nx
        inc cnt
rw_nx:  inc x
        dec t3
        bne rw_lp
        mov $F2,#$5C
        mov a,koff
        mov $F3,a
        mov $F2,#$4C
        mov a,kon
        mov $F3,a
        ret

; X = channel: count down, then read events up to the next note / tie / rest / end
chrow:  mov a,c_wait+x
        dec a
        mov c_wait+x,a
        beq cr_go
        ret
cr_go:  mov a,c_pl+x
        mov ptr,a
        mov a,c_ph+x
        mov ptr+1,a
cr_ev:  mov y,#0
        mov a,[ptr]+y
        incw ptr
        cmp a,#0
        bne cr_1
        mov c_on+x,a            ; end
        call bitx
        or a,koff
        mov koff,a
        jmp !cr_save
cr_1:   cmp a,#$61
        bcs cr_2
        call playnote
        jmp !cr_wait
cr_2:   bne cr_3
        mov a,!v_qn+x           ; tie: a pending slide starts from the held pitch
        beq cr_tw
        call slidego
cr_tw:  jmp !cr_wait
cr_3:   cmp a,#$62
        bne cr_4
        call bitx               ; rest
        or a,koff
        mov koff,a
        jmp !cr_wait
cr_4:   cmp a,#$80
        bcc cr_ev
        cmp a,#$C0
        bcs cr_5
        and a,#$3F
        inc a
        mov c_dur+x,a
        bra cr_ev
cr_5:   cmp a,#$E0
        bcs cr_6
        and a,#$1F
        mov c_inst+x,a
        bra cr_ev
cr_6:   bne cr_7
        call nextb
        mov c_vol+x,a
        bra cr_ev
cr_7:   cmp a,#$E1
        bne cr_8
        call nextb
        mov c_pan+x,a
        bra cr_ev
cr_8:   cmp a,#$E2
        bne cr_9
        call nextb              ; call: times, lo, hi
        mov c_rc+x,a
        call nextb
        mov tmp,a
        call nextb
        clrc
        adc a,c_base+x
        mov c_sh+x,a
        mov a,tmp
        mov c_sl+x,a
        mov a,ptr
        mov c_rl+x,a
        mov a,ptr+1
        mov c_rh+x,a
        mov a,c_sl+x
        mov ptr,a
        mov a,c_sh+x
        mov ptr+1,a
        jmp !cr_ev
cr_9:   cmp a,#$E3
        bne cr_10
        mov a,c_rc+x            ; return: repeat or go back
        dec a
        mov c_rc+x,a
        beq cr_ret
        mov a,c_sl+x
        mov ptr,a
        mov a,c_sh+x
        mov ptr+1,a
        jmp !cr_ev
cr_ret: mov a,c_rl+x
        mov ptr,a
        mov a,c_rh+x
        mov ptr+1,a
        jmp !cr_ev
cr_10:  cmp a,#$E4
        bne cr_11
        call nextb              ; jump
        mov tmp,a
        call nextb
        clrc
        adc a,c_base+x
        mov ptr+1,a
        mov a,tmp
        mov ptr,a
        jmp !cr_ev
cr_11:  cmp a,#$E5
        bne cr_12
        call nextb
        mov c_tr+x,a
        jmp !cr_ev
cr_12:  cmp a,#$E6
        bne cr_13
        call nextb              ; vibrato: depth, rate, delay
        mov !v_vd+x,a
        call nextb
        mov !v_vr+x,a
        call nextb
        mov !v_vdl+x,a
        jmp !cr_ev
cr_13:  cmp a,#$E7
        bne cr_14
        call nextb              ; slide (on the next note or tie): target note, step per tick
        mov !v_qn+x,a
        call nextb
        mov !v_qsl+x,a
        call nextb
        mov !v_qsh+x,a
        jmp !cr_ev
cr_14:  cmp a,#$E8
        bne cr_15
        call nextb              ; accent: the next note's volume
        mov !v_acc+x,a
        jmp !cr_ev
cr_15:  cmp a,#$E9
        bne cr_16
        call nextb              ; echo on / off
        mov tmp,a
        cmp x,#5
        bcs cr_e
        call bitx
        mov t5,a
        mov a,tmp
        beq cr_eof
        mov a,t5
        or a,eon
        bra cr_eset
cr_eof: mov a,t5
        eor a,#$FF
        and a,eon
cr_eset:
        mov eon,a
        mov $F2,#$4D
        mov $F3,a
cr_e:   jmp !cr_ev
cr_16:  cmp a,#$EA
        bne cr_17
        call nextb              ; tempo
        cmp x,#5
        bcs cr_ts
        mov mspeed,a
        jmp !cr_ev
cr_ts:  mov sspeed,a
cr_17:  jmp !cr_ev
cr_wait:
        mov a,c_dur+x
        mov c_wait+x,a
cr_save:
        mov a,ptr
        mov c_pl+x,a
        mov a,ptr+1
        mov c_ph+x,a
        ret

; X = channel: start the pending slide from the current pitch to note v_qn (+ transpose, tune t5)
slidego:
        mov a,c_inst+x
        asl a
        asl a
        asl a
        mov y,a
        mov a,!v_qn+x
        clrc
        adc a,c_tr+x
        clrc
        adc a,!insttab+4+y
        asl a
        mov y,a
        mov a,!pitchtab-2+y
        mov !v_stl+x,a
        mov a,!pitchtab-1+y
        mov !v_sth+x,a
        mov a,!v_qsl+x
        mov !v_ssl+x,a
        mov a,!v_qsh+x
        mov !v_ssh+x,a
        mov a,#0
        mov !v_qn+x,a
        mov a,!v_flag+x
        or a,#1
        mov !v_flag+x,a
        ret

; 200 Hz: slides and vibrato on every sounding channel that has them
fx:     mov x,#0
fx_lp:  mov a,c_on+x
        beq fx_nx
        mov a,!v_flag+x
        beq fx_nx
        call fxch
fx_nx:  inc x
        cmp x,#8
        bne fx_lp
        ret
fxch:   and a,#1
        beq fx_vib
        mov a,!v_pl+x           ; slide: pitch += step until it passes the target
        clrc
        adc a,!v_ssl+x
        mov !v_pl+x,a
        mov a,!v_ph+x
        adc a,!v_ssh+x
        mov !v_ph+x,a
        mov a,!v_ssh+x
        bmi fx_down
        mov a,!v_pl+x           ; rising: done once pitch >= target
        setc
        sbc a,!v_stl+x
        mov a,!v_ph+x
        sbc a,!v_sth+x
        bcc fx_vib
        bra fx_land
fx_down:
        mov a,!v_stl+x          ; falling: done once target >= pitch
        setc
        sbc a,!v_pl+x
        mov a,!v_sth+x
        sbc a,!v_ph+x
        bcc fx_vib
fx_land:
        mov a,!v_stl+x
        mov !v_pl+x,a
        mov a,!v_sth+x
        mov !v_ph+x,a
        mov a,!v_flag+x
        and a,#$FE
        mov !v_flag+x,a
fx_vib: mov a,!v_pl+x
        mov fxl,a
        mov a,!v_ph+x
        mov fxh,a                ; (fxl, fxh: the pitch to write)
        mov a,!v_flag+x
        and a,#2
        bne fx_vk
        jmp !fx_out
fx_vk:  mov a,!v_vdc+x          ; delay first
        beq fx_on
        dec a
        mov !v_vdc+x,a
        jmp !fx_out
fx_on:  mov a,!v_vp+x
        clrc
        adc a,!v_vr+x
        mov !v_vp+x,a
        bpl fx_tri
        eor a,#$FF              ; triangle 0..127
fx_tri: setc
        sbc a,#64               ; -64..63
        mov t5,a
        bpl fx_mag
        eor a,#$FF
        inc a
fx_mag: mov tmp,a                ; v = depth * |s| / 64
        mov a,!v_vd+x
        mov y,a
        mov a,tmp
        mul ya
        mov tmp,a
        mov a,y
        asl tmp
        rol a
        asl tmp
        rol a                   ; (YA << 2, high byte = >> 6)
        mov vb,a
        mov a,fxh                ; ph = pitch >> 6
        mov tmp,a
        mov a,fxl
        asl a
        rol tmp
        asl a
        rol tmp
        mov a,tmp
        mov y,vb
        mul ya                  ; off = ph * v / 16
        mov tmp,a
        mov a,y
        xcn a
        mov vb,a
        and a,#$0F
        mov fxo,a               ; (fxo: high byte)
        mov a,vb
        and a,#$F0
        mov vb,a
        mov a,tmp
        xcn a
        and a,#$0F
        or a,vb
        mov tmp,a               ; tmp:fxo = offset
        mov a,t5
        bmi fx_sub
        mov a,fxl
        clrc
        adc a,tmp
        mov fxl,a
        mov a,fxh
        adc a,fxo
        mov fxh,a
        bra fx_out
fx_sub: mov a,fxl
        setc
        sbc a,tmp
        mov fxl,a
        mov a,fxh
        sbc a,fxo
        mov fxh,a
fx_out: mov a,x
        xcn a
        or a,#2
        mov $F2,a
        mov a,fxl
        mov $F3,a
        inc $F2
        mov a,fxh
        mov $F3,a
        ret

nextb:  mov y,#0
        mov a,[ptr]+y
        incw ptr
        ret

; A = 1 << X
bitx:   push x
        mov a,#1
bx_lp:  cmp x,#0
        beq bx_r
        asl a
        dec x
        bra bx_lp
bx_r:   pop x
        ret

; A = note (1-96), X = channel: set the voice up and key it on
playnote:
        mov nt,a
        mov a,x
        xcn a
        mov dspv,a
        mov a,c_inst+x
        asl a
        asl a
        asl a
        mov y,a                 ; instrument * 8
        mov a,!insttab+5+y      ; flags: bit 0 drum kit
        and a,#1
        beq pn_tone
        mov a,dspv              ; kit: the note picks sample, pitch and volume
        or a,#5
        mov $F2,a
        mov a,!insttab+1+y
        mov $F3,a
        inc $F2
        mov a,!insttab+2+y
        mov $F3,a
        mov a,nt
        asl a
        asl a
        mov y,a
        mov a,dspv
        or a,#2
        mov $F2,a
        mov a,!kittab+1+y
        mov $F3,a
        inc $F2
        mov a,!kittab+2+y
        mov $F3,a
        inc $F2
        mov a,!kittab+0+y
        mov $F3,a
        mov a,#0
        mov !v_flag+x,a         ; (drums: no vibrato, no slides)
        mov !v_qn+x,a
        mov a,!kittab+3+y
        mov vb,a
        jmp !pn_vol
pn_tone:
        mov a,dspv
        or a,#4
        mov $F2,a
        mov a,!insttab+0+y      ; SRCN
        mov $F3,a
        inc $F2
        mov a,!insttab+1+y      ; ADSR1
        mov $F3,a
        inc $F2
        mov a,!insttab+2+y      ; ADSR2
        mov $F3,a
        mov a,!insttab+3+y      ; volume
        mov vb,a
        mov a,nt
        clrc
        adc a,c_tr+x
        clrc
        adc a,!insttab+4+y      ; tune
        asl a
        mov y,a
        mov a,dspv
        or a,#2
        mov $F2,a
        mov a,!pitchtab-2+y
        mov $F3,a
        mov !v_pl+x,a
        inc $F2
        mov a,!pitchtab-1+y
        mov $F3,a
        mov !v_ph+x,a
        mov a,#0
        mov !v_flag+x,a
        mov a,!v_vd+x           ; vibrato: restart (after its delay)
        beq pn_ns
        mov a,!v_vdl+x
        mov !v_vdc+x,a
        mov a,#64
        mov !v_vp+x,a
        mov a,#2
        mov !v_flag+x,a
pn_ns:  mov a,!v_qn+x
        beq pn_v
        call slidego
pn_v:   mov a,vb
pn_vol: mov y,c_vol+x           ; note volume = instrument (or kit) * channel / 128
        mov a,!v_acc+x          ; (an accent overrides the channel volume once)
        beq pn_va
        mov y,a
        mov a,#0
        mov !v_acc+x,a
pn_va:  mov a,vb
        mul ya
        mov a,y
        asl a
        mov c_bv+x,a
        mov a,dspv
        or a,#7
        mov $F2,a
        mov $F3,#$7F            ; GAIN (used when ADSR1 bit 7 is clear)
        call setvol
        call bitx
        or a,kon
        mov kon,a
        ret

; X = channel: write its voice volume (note volume, layer, level, pan)
setvol: mov a,c_bv+x
        mov vb,a
        cmp x,#5
        bcs sv_st
        mov a,c_lay+x           ; music: layer muted?
        beq sv_m
        mov y,a
        mov a,#0
        setc
sv_b:   rol a
        dbnz y,sv_b
        and a,layers
        bne sv_m
        mov vb,#0
sv_m:   mov a,mlev
        bra sv_l
sv_st:  mov a,slev
sv_l:   mov y,vb
        mul ya                  ; * level / 16
        mov vb,a
        mov a,y
        xcn a
        and a,#$F0
        mov tmp,a
        mov a,vb
        xcn a
        and a,#$0F
        or a,tmp
        mov vb,a
        mov a,x
        xcn a
        mov $F2,a
        mov y,c_pan+x
        mov a,!panl+y
        mov y,vb
        mul ya
        mov a,y                 ; * pan / 256 ... (pan tables hold 0..255)
        mov $F3,a
        inc $F2
        mov y,c_pan+x
        mov a,!panr+y
        mov y,vb
        mul ya
        mov a,y
        mov $F3,a
        ret

; music channels' volumes again (after a fade step, layer or level change)
refresh:
        mov x,#0
rf_lp:  mov a,c_on+x
        beq rf_nx
        call setvol
rf_nx:  inc x
        cmp x,#5
        bne rf_lp
        ret

; levels from the volume port, the fade and the stinger ducking
levels: mov a,vol
        xcn a
        and a,#$0F
        mov x,a
        mov a,!voltab+x
        mov slev,a
        mov y,fade              ; mlev = slev * fade / 16
        mul ya
        mov tmp,a
        mov a,y
        xcn a
        and a,#$F0
        mov t3,a
        mov a,tmp
        xcn a
        and a,#$0F
        or a,t3
        mov mlev,a
        mov a,splay
        beq lv_r
        lsr mlev                ; a stinger over the song: the song steps back
lv_r:   ret

; effects level: A = volume -> A * level / 16 (keeps Y)
sscale: push y
        mov tmp,a
        mov a,vol
        and a,#$0F
        mov x,a
        mov a,!voltab+x
        mov y,a
        mov a,tmp
        mul ya
        mov tmp,a
        mov a,y
        xcn a
        and a,#$F0
        mov t3,a
        mov a,tmp
        xcn a
        and a,#$0F
        or a,t3
        pop y
        ret
voltab:  .db 0, 2, 3, 5, 6, 8, 10, 11, 13, 14, 16, 16, 16, 16, 16, 16
panl:    .db 255, 255, 255, 255, 255, 255, 255, 255, 255, 224, 192, 160, 128, 96, 64, 32, 0
panr:    .db 0, 32, 64, 96, 128, 160, 192, 224, 255, 255, 255, 255, 255, 255, 255, 255, 255
firtab:  .db $40, $20, $10, $08, $04, $02, $01, $01
"""

# ------------------------------------------------------------------ build
SONGBUF = 0xC800              # the song buffer (songs are uploaded here): 8 KB
ECHO, ECHO_DL = 0xE800, 3     # the echo buffer: $E800-$FFFF, 3 x 16 ms
def build():
    import music, fighters
    os.makedirs(OUT, exist_ok=True)
    ORG = 0x0200
    syms = {}
    src = []
    for line in DRIVER.split("\n"):
        m = re.match(r"^\s*(\w+)\s+\.equ\s+\$([0-9A-Fa-f]+)", line)
        if m: syms[m.group(1)] = int(m.group(2), 16); continue
        src.append(line)
    src = "\n".join(src)
    tabs = ["sfxtab", "pitchtab", "insttab", "kittab"]
    VARS = ["v_pl", "v_ph", "v_flag", "v_vd", "v_vr", "v_vp", "v_vdl", "v_vdc", "v_ssl", "v_ssh", "v_stl", "v_sth",
            "v_qn", "v_qsl", "v_qsh", "v_acc"]
    syms.update(ECHOPAGE=ECHO >> 8, ECHODL=ECHO_DL)
    dummy = dict(syms, DIRPAGE=0, SONGBUF=SONGBUF, SONGHI=SONGBUF >> 8, STINGBUF=0, STINGLO=0, STINGHI=0,
                 **{t: 0 for t in tabs}, **{v: 0 for v in VARS})
    code, _ = assemble(src, ORG, dummy)
    # tables after the code
    sfx_bytes = bytearray()
    for name, smp, p, vol, v, *env in SFX:
        a1, a2 = env[0] if env else (0, 0)
        p = int(p * SR / 16000)                     # (the table's pitches are for 16 kHz)
        sfx_bytes += bytes([v, vol, p & 0xFF, p >> 8, SIDX[smp], 1 << v, a1, a2])
    pitch_bytes = b"".join(struct.pack("<H", pitch_of(n)) for n in range(1, 97))
    inst_bytes = bytearray()
    assert len(music.INSTRUMENTS) <= 32
    for i, (name, smp, a1, a2, vol, tune, kit) in enumerate(music.INSTRUMENTS):
        inst_bytes += bytes([SIDX[smp] if smp else 0, a1, a2, vol, tune & 0xFF, 1 if kit else 0, 0, 0])
        TUNES[i] = tune
    kit_bytes = bytearray(256)
    for k, (smp, p, vol) in music.KIT.items():
        assert 1 <= k < 64
        kit_bytes[k * 4:k * 4 + 4] = bytes([SIDX[smp], p & 0xFF, p >> 8, vol])
    at = ORG + len(code)
    place = {}
    tables = bytearray()
    for t, b in (("sfxtab", sfx_bytes), ("pitchtab", pitch_bytes), ("insttab", inst_bytes), ("kittab", kit_bytes)):
        place[t] = at + len(tables); tables += b
    vars_at = at + len(tables)                      # driver work arrays (8 bytes each), zero in the image
    for i, v in enumerate(VARS): place[v] = vars_at + 8 * i
    DIR = (vars_at + 8 * len(VARS) + 255) & ~255
    # samples, then the resident stinger bank
    dirbytes = bytearray(); sdata = bytearray()
    sbase = DIR + 4 * len(SAMPLES)
    for name, data, loop in SAMPLES:
        data = list(data)
        if loop is not None: assert loop % 16 == 0 and len(data) % 16 == 0, name
        b = brr_simple(data, loop is not None)
        brrcheck.check_sample(name, b, loop)         # fail the build on Gaussian-overflow runs
        addr = sbase + len(sdata)
        dirbytes += struct.pack("<HH", addr, addr + (loop // 16 * 9 if loop else 0))
        sdata += b
    STING = (sbase + len(sdata) + 255) & ~255
    sting_names = list(music.STINGERS)
    sting = compile_stingers([music.STINGERS[n] for n in sting_names], STING)
    end = STING + len(sting)
    assert end <= SONGBUF, "samples and stingers run into the song buffer ($%04X)" % end
    code, labels = assemble(src, ORG, dict(syms, DIRPAGE=DIR >> 8, SONGBUF=SONGBUF, SONGHI=SONGBUF >> 8,
                                           STINGBUF=STING, STINGLO=STING & 0xFF, STINGHI=STING >> 8, **place))
    img = bytearray(0x10000)
    img[ORG:ORG + len(code)] = code
    img[at:at + len(tables)] = tables
    img[DIR:DIR + len(dirbytes)] = dirbytes
    img[sbase:sbase + len(sdata)] = sdata
    img[STING:end] = sting
    open(os.path.join(OUT, "spc.bin"), "wb").write(img[ORG:end])
    open(os.path.join(OUT, "spcA.bin"), "wb").write(img[ORG:min(end, ORG + 0x8000)])     # (a ROM bank each)
    open(os.path.join(OUT, "spcB.bin"), "wb").write(img[ORG + 0x8000:end] if end > ORG + 0x8000 else b"\0")
    # songs: compiled for the song buffer, kept in ROM (banks 19+), uploaded on demand
    song_names = list(music.SONGS)
    sid = {n: i for i, n in enumerate(song_names)}
    asm = ["; generated by tools/spc.py (songs from tools/music.py)"]
    bank, used = 19, 0
    asm.append('.segment "BANK%d"' % bank)
    lens = []
    for i, n in enumerate(song_names):
        blob = compile_song(music.SONGS[n])      # (addresses relative: the driver adds the buffer)
        assert len(blob) <= ECHO - SONGBUF, "song %s too long (%d bytes)" % (n, len(blob))
        if used + len(blob) > 0x8000:
            bank += 1; used = 0; asm.append('.segment "BANK%d"' % bank)
            assert bank < 29
        used += len(blob); lens.append(len(blob))
        open(os.path.join(OUT, "song_%s.bin" % n), "wb").write(blob)
        asm.append('song_%d: .incbin "song_%s.bin"' % (i, n))
    asm.append('.segment "RODATA"')
    asm.append(".export songLo, songBk, songLen, charTheme, charIntro, charWin, arenaTheme, ctxSong")
    asm.append("songLo: .word " + ", ".join(".loword(song_%d)" % i for i in range(len(song_names))))
    asm.append("songBk: .byte " + ", ".join("^song_%d" % i for i in range(len(song_names))))
    asm.append("songLen: .word " + ", ".join(str(l) for l in lens))
    stid = {n: i for i, n in enumerate(sting_names)}
    mus = [dict(music.DEFAULT_MUSIC, **ch.get("music", {})) for ch in fighters.ROSTER]
    asm.append("charTheme: .byte " + ", ".join(str(sid[m["theme"]]) for m in mus))
    asm.append("charIntro: .byte " + ", ".join(str(stid[m["intro"]]) for m in mus))
    asm.append("charWin: .byte " + ", ".join(str(stid[m["win"]]) for m in mus))
    asm.append("arenaTheme: .byte " + ", ".join(str(sid[n]) for n in music.ARENA_THEME))
    asm.append("ctxSong: .byte " + ", ".join(str(sid.get(music.CONTEXT_SONG.get(c), 0xFF)) for c in music.CONTEXTS))
    # the sound test (OPTIONS): every song, then every stinger, "NN NAME" padded to 16
    names = [(n, music.TITLES.get(n, n.upper())) for n in song_names] + [(n, music.TITLES.get(n, n.upper())) for n in sting_names]
    asm.append(".export sndNames")
    asm.append("sndNames:")
    for i, (n, t) in enumerate(names):
        label = ("%02d %s" % (i + 1, t))[:16].ljust(16)
        asm.append('    .byte "%s", 0' % label)
    open(os.path.join(OUT, "music.s"), "w").write("\n".join(asm) + "\n")
    with open(os.path.join(OUT, "sound.inc"), "w") as f:
        f.write("SPC_LOAD = $%04X\nSPC_ENTRY = $%04X\nSPC_SIZE = %d\nSONGBUF = $%04X\nNSONG = %d\nNSTING = %d\n" %
                (ORG, labels["start"], end - ORG, SONGBUF, len(song_names), len(sting_names)))
        for i, s in enumerate(SFX): f.write("SFX_%s = %d\n" % (s[0], i))
        for i, c in enumerate(music.CONTEXTS): f.write("CTX_%s = %d\n" % (c, i))
        for n, i in sid.items(): f.write("SONG_%s = %d\n" % (n.upper(), i))
        for n, i in stid.items(): f.write("STING_%s = %d\n" % (n.upper(), i))
    print("spc: driver %d bytes, samples %d bytes, stingers %d bytes, image %d bytes (to $%04X); songs %s bytes" %
          (len(code), len(sdata), len(sting), end - ORG, end, lens))
    return labels

if __name__ == "__main__":
    sys.path.insert(0, HERE)
    build()

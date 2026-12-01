#!/usr/bin/env python3
"""Savage Dominion's instrument bank: every instrument synthesized here (no recordings).

Tonal instruments are built on an exact period of 32 * 2^k samples, so the driver's pitch
table plays them in tune with a tune offset of 12 * k semitones.  Each returns
(samples, loop_start) - the loop runs from loop_start to the end (block aligned), or
loop_start None for a one-shot.  Drums are one-shots made at a fixed rate and played at
the matching pitch (rate / 32000 * $1000).
"""
import math
import numpy as np

RNG = np.random.default_rng(1995)
PEAK = 30000

def fit(x, peak=PEAK):
    x = np.asarray(x, dtype=float)
    m = np.abs(x).max() or 1
    return np.clip(np.round(x / m * peak), -32000, 32000).astype(int).tolist()

def lowpass(x, a):
    """one-pole low-pass, a = 0..1 (higher = brighter)"""
    y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x): s += a * (v - s); y[i] = s
    return y

def lowpass_loop(x, a, passes=2):
    """the same, run round the loop so the end flows back into the start"""
    y = x.copy()
    for _ in range(passes):
        s = 0.0
        for _ in range(2):
            for i, v in enumerate(y): s += a * (v - s); y[i] = s
    return y

def highpass(x, a=0.995):
    y = np.empty_like(x); px = py = 0.0
    for i, v in enumerate(x): py = a * (py + v - px); px = v; y[i] = py
    return y

def saw(ph): return 2.0 * (ph % 1.0) - 1.0
def sq(ph, duty=0.5): return np.where((ph % 1.0) < duty, 1.0, -1.0)

def tonal(period, attack_periods, loop_periods, voice):
    """voice(t_in_periods, n) -> signal; loop = the last loop_periods periods (seamless when
    voice is periodic over the loop)"""
    n_att = attack_periods * period; n_loop = loop_periods * period
    assert n_att % 16 == 0 and n_loop % 16 == 0
    t = np.arange(n_att + n_loop) / period
    return voice(t, n_att), n_att

# ------------------------------------------------------------------ guitars and bass
def distort(x, drive):
    return np.tanh(drive * x)

def gtr_power():
    """distorted power chord (root, fifth, octave), two oscillators each with a slow periodic
    phase wobble (chorus) and a cabinet roll-off; a pick click in the attack"""
    P, LOOP = 128, 16
    def v(t, n_att):
        w = 0.035 * np.sin(2 * math.pi * t / LOOP)
        x = 0
        for ratio, amp in ((1, 1.0), (1.5, 0.8), (2, 0.55)):
            x = x + amp * (saw(ratio * t) + saw(ratio * t + w + 0.31))
        x = distort(x / 3.0, 5.5)
        x = lowpass_loop(x, 0.42)
        x[:n_att] += RNG.uniform(-0.7, 0.7, n_att) * np.exp(-np.arange(n_att) / 60)
        return highpass(x, 0.999)
    s, ls = tonal(P, 4, LOOP, v)
    return fit(s), ls

def gtr_chug():
    """palm-muted chug: the power chord, darker, choked fast"""
    P = 128
    n = 20 * P
    t = np.arange(n) / P
    x = saw(t) + 0.8 * saw(1.5 * t + 0.2) + 0.6 * saw(t + 0.37)
    x = distort(x / 2.4, 7.0)
    x = lowpass(x, 0.22)
    env = np.exp(-np.arange(n) / (5.5 * P)) * np.minimum(1, np.arange(n) / 24)
    x = x * env
    x[:300] += RNG.uniform(-0.5, 0.5, 300) * np.exp(-np.arange(300) / 40)
    return fit(x), None

def gtr_lead():
    """lead guitar: a single distorted note, bright, singing sustain"""
    P, LOOP = 64, 16
    def v(t, n_att):
        w = 0.025 * np.sin(2 * math.pi * t / LOOP)
        x = saw(t) + 0.6 * sq(t + w, 0.42) + 0.3 * saw(2 * t + 0.1)
        x = distort(x / 1.6, 4.0)
        x = lowpass_loop(x, 0.55)
        x[:n_att] += RNG.uniform(-0.6, 0.6, n_att) * np.exp(-np.arange(n_att) / 40)
        return highpass(x, 0.998)
    s, ls = tonal(P, 4, LOOP, v)
    return fit(s, 28000), ls

def bass():
    """picked bass: a growling saw body, a click, a little drive"""
    P, LOOP = 256, 4
    def v(t, n_att):
        x = saw(t) + 0.5 * sq(t, 0.5) + 0.2 * saw(2 * t)
        x = distort(x / 1.4, 1.8)
        x = lowpass_loop(x, 0.18)
        att = np.arange(n_att)
        x[:n_att] *= 1 + 0.6 * np.exp(-att / 200)
        x[:n_att] += RNG.uniform(-0.5, 0.5, n_att) * np.exp(-att / 30)
        return highpass(x, 0.999)
    s, ls = tonal(P, 2, LOOP, v)
    return fit(s), ls

# ------------------------------------------------------------------ keys, voices, colour
def pad():
    """dark synth pad: a slow chorus of saws, filtered (slow ADSR attack in the driver)"""
    P, LOOP = 128, 16
    def v(t, n_att):
        x = 0
        for k, ph in enumerate((0.0, 0.33, 0.71)):
            w = 0.04 * np.sin(2 * math.pi * (t / LOOP) * (k + 1) + ph * 6)
            x = x + saw(t + w + ph) + 0.4 * saw(2 * t + w * 2 + ph)
        return lowpass_loop(x, 0.12)
    s, ls = tonal(P, 0, LOOP, v)
    return fit(s, 24000), ls

def choir():
    """choir 'ah': glottal pulses through three formants, an ensemble of three voices"""
    P, LOOP = 128, 16
    def v(t, n_att):
        n = len(t)
        src = np.zeros(n)
        for k, ph in enumerate((0.0, 0.29, 0.62)):
            w = 0.03 * np.sin(2 * math.pi * (t / LOOP) * (k + 1) + ph * 5)
            p = (t + w + ph) % 1.0
            src += np.where(p < 0.6, np.sin(math.pi * p / 0.6) ** 2, 0) - 0.35
        out = np.zeros(n)
        fs = 32000 / 4096 * 4096 * (1 / P) * 128 / 32000   # (1 cycle/period at the sample's base note)
        for f, bw, g in ((700, 110, 1.0), (1220, 120, 0.6), (2600, 180, 0.3)):
            r = math.exp(-math.pi * bw / 32000)
            th = 2 * math.pi * f / 32000
            a1, a2 = 2 * r * math.cos(th), -r * r
            y1 = y2 = 0.0; y = np.zeros(n)
            for _ in range(2):                        # twice round the loop: steady state
                for i in range(n):
                    yy = src[i] + a1 * y1 + a2 * y2; y2 = y1; y1 = yy; y[i] = yy
            out += g * y / (np.abs(y).max() or 1)
        return highpass(out, 0.995)
    s, ls = tonal(P, 0, LOOP, v)
    return fit(s, 26000), ls

def orch_hit():
    """orchestra hit: a minor chord of brass and strings with a burst of noise, looped tail"""
    P, LOOP = 64, 10                                  # minor third 6/5 and fifth 3/2 repeat in 10 periods
    def v(t, n_att):
        x = 0
        for r, a in ((1, 1.0), (1.2, 0.7), (1.5, 0.8), (2, 0.6), (0.5, 0.7)):
            x = x + a * (saw(r * t) + 0.5 * sq(r * t + 0.25))
        x = lowpass_loop(np.tanh(x / 2.5 * 2), 0.5)
        x[:n_att] += RNG.uniform(-1, 1, n_att) * np.exp(-np.arange(n_att) / 80) * 1.5
        return x
    s, ls = tonal(P, 8, LOOP, v)
    return fit(s), ls

def pluck():
    """plucked string (koto / gayageum colour): Karplus-Strong, the last periods looped"""
    P, N, LOOP = 64, 28, 4
    buf = RNG.uniform(-1, 1, P)
    out = np.zeros(N * P)
    for i in range(N * P):
        v = buf[i % P]
        out[i] = v
        buf[i % P] = 0.5 * (v + buf[(i + 1) % P]) * 0.996
    tail = out[(N - LOOP) * P:]
    out[(N - LOOP) * P:] = np.tile(tail[:P], LOOP)     # make the loop exactly periodic
    return fit(highpass(out, 0.995)), (N - LOOP) * P

def bell():
    """bell: partials on fifths of the base (periodic over 5 periods), a strike in the attack"""
    P, LOOP = 64, 5
    def v(t, n_att):
        x = 0
        for r, a in ((1, 1.0), (2, 0.55), (2.4, 0.7), (3, 0.35), (4.2, 0.45), (5.4, 0.25), (6.8, 0.15)):
            x = x + a * np.sin(2 * math.pi * r * t)
        x[:n_att] += RNG.uniform(-1, 1, n_att) * np.exp(-np.arange(n_att) / 30) * 0.8
        return x
    s, ls = tonal(P, 4, LOOP, v)
    return fit(s), ls

def brass():
    """brass-like synth lead (Diego): a bright saw with a nasal formant"""
    P, LOOP = 64, 4
    def v(t, n_att):
        x = saw(t) + 0.3 * saw(2 * t + 0.1) + 0.15 * saw(3 * t + 0.2)
        return lowpass_loop(np.tanh(x * 1.2), 0.45)
    s, ls = tonal(P, 0, LOOP, v)
    return fit(s, 26000), ls

def reed():
    """reedy double-reed lead (Nalin's pi): a narrow pulse, nasal"""
    P, LOOP = 64, 2
    def v(t, n_att):
        x = sq(t, 0.18) + 0.4 * sq(2 * t, 0.3)
        return highpass(lowpass_loop(x, 0.35), 0.98)
    s, ls = tonal(P, 0, LOOP, v)
    return fit(s, 24000), ls

def organ():
    """church organ (Malachi): drawbars 16', 8', 4', 2 2/3', 2'"""
    P = 64
    t = np.arange(P) / P
    x = sum(a * np.sin(2 * math.pi * h * t) for h, a in ((1, 1.0), (2, 0.8), (3, 0.5), (4, 0.5), (6, 0.3), (8, 0.25)))
    return fit(x, 24000), 0

def growl():
    """alien growl synth (Vark): a ring-modulated, distorted square"""
    P, LOOP = 128, 8
    def v(t, n_att):
        x = sq(t, 0.5) * (0.6 + 0.4 * np.sin(2 * math.pi * 7 * t)) + 0.5 * saw(1.5 * t)
        return lowpass_loop(np.tanh(x * 3), 0.4)
    s, ls = tonal(P, 0, LOOP, v)
    return fit(s, 26000), ls

def pulse():
    """the arpeggio / chiptune voice (AEGIS-09, the menu): a 25% pulse, one period"""
    t = np.arange(32) / 32
    return fit(np.where(t < 0.25, 1.0, -0.6), 22000), 0

# ------------------------------------------------------------------ drums (one-shots at 16 kHz unless noted)
DR = 16000
def env_exp(n, tau, att=8):
    i = np.arange(n)
    return np.exp(-i / tau) * np.minimum(1, i / att)

def kick():
    n = int(DR * 0.16); i = np.arange(n)
    f = 48 + 170 * np.exp(-i / (DR * 0.018))
    ph = np.cumsum(f / DR)
    x = np.sin(2 * math.pi * ph) * env_exp(n, DR * 0.07, 2)
    x[:60] += RNG.uniform(-1, 1, 60) * np.exp(-np.arange(60) / 10) * 0.9        # beater click
    return fit(np.tanh(x * 1.6)), None

def snare():
    n = int(DR * 0.17); i = np.arange(n)
    body = np.sin(2 * math.pi * np.cumsum((180 + 60 * np.exp(-i / 300)) / DR)) * np.exp(-i / (DR * 0.03))
    noise = lowpass(RNG.uniform(-1, 1, n), 0.7) * env_exp(n, DR * 0.045, 2)
    return fit(np.tanh((0.7 * body + noise) * 2.0)), None

def tom():
    n = int(12000 * 0.3); i = np.arange(n)
    f = 110 + 60 * np.exp(-i / 400)
    x = np.sin(2 * math.pi * np.cumsum(f / 12000)) * env_exp(n, 12000 * 0.11, 3)
    x += lowpass(RNG.uniform(-1, 1, n), 0.4) * env_exp(n, 200, 2) * 0.4
    return fit(np.tanh(x * 1.4)), None

def crash():
    """crash: a bright noise wash; the tail loops and the driver's envelope fades it"""
    n_att, n_loop = 1280, 1024
    x = RNG.uniform(-1, 1, n_att + n_loop)
    x = highpass(x - 0.6 * lowpass(x, 0.3), 0.9)
    env = np.ones(n_att + n_loop); env[:n_att] = 1 + 0.8 * np.exp(-np.arange(n_att) / 250)
    return fit(x * env), n_att

def hat():
    n = int(DR * 0.04)
    x = highpass(RNG.uniform(-1, 1, n), 0.6) * env_exp(n, 90, 1)
    return fit(x, 22000), None

# kit: note -> (sample, playback pitch, volume)
P16, P12 = 0x0800, 0x0600
KIT = {
    1: ("dr_kick", P16, 120), 2: ("dr_snare", P16, 110), 3: ("dr_hat", P16, 60), 4: ("dr_crash", 0x1000, 70),
    5: ("dr_tom", 0x0800, 105), 6: ("dr_tom", 0x0700, 105), 7: ("dr_tom", 0x0600, 110), 8: ("dr_tom", 0x0500, 115),
    9: ("dr_crash", P16, 90), 10: ("dr_crash", 0x0B00, 80), 11: ("clang", 0x0400, 100), 12: ("dr_snare", 0x0B00, 70),
}
KIT_NAMES = {"k": 1, "s": 2, "h": 3, "o": 4, "t1": 5, "t2": 6, "t3": 7, "t4": 8, "c": 9, "x": 10, "m": 11, "sr": 12}

# instrument samples: name -> generator, and the tune (12 * k) its period needs
TONAL = {
    "gtr_power": (gtr_power, 24), "gtr_chug": (gtr_chug, 24), "gtr_lead": (gtr_lead, 12), "bass": (bass, 36),
    "pad": (pad, 24), "choir": (choir, 24), "orch_hit": (orch_hit, 12), "pluck": (pluck, 12), "bell": (bell, 12),
    "brass": (brass, 12), "reed": (reed, 12), "organ": (organ, 12), "growl": (growl, 24), "pulse": (pulse, 0),
}
DRUMS = {"dr_kick": kick, "dr_snare": snare, "dr_tom": tom, "dr_crash": crash, "dr_hat": hat}

def samples():
    """[(name, data, loop_start or None)]"""
    out = []
    for name, (gen, tune) in TONAL.items():
        d, ls = gen(); out.append((name, d, ls))
    for name, gen in DRUMS.items():
        d, ls = gen(); out.append((name, d, ls))
    return out

#!/usr/bin/env python3
"""Check BRR samples for the S-DSP Gaussian overflow bug.

The S-DSP interpolates between decoded samples with a 4-tap Gaussian filter.  The sum of the
first three taps is held in 16 bits and wraps; when the three oldest samples in the window are
all -32768 (the most negative decoded value) that sum can wrap to a large positive value and the
voice crackles.  Any run of three or more consecutive -32768 samples in a BRR stream can trigger
it, at any pitch.  For looped samples the junction where the loop restarts is checked as well.

tools/spc.py calls check_sample() for every sample it encodes, so the build fails on a bad one.
Run this file directly for a self-test.
"""
import sys

BAD = -32768


def decode_brr(data, start=0):
    """Decode BRR blocks from data[start:] as the S-DSP does; returns the 16-bit outputs."""
    out = []
    p1 = p2 = 0
    pos = start
    while True:
        hdr = data[pos]
        rng, filt, end = hdr >> 4, (hdr >> 2) & 3, hdr & 1
        for i in range(16):
            byte = data[pos + 1 + i // 2]
            n = (byte >> 4) if i % 2 == 0 else (byte & 15)
            if n >= 8: n -= 16
            s = (n << rng) >> 1 if rng <= 12 else (-2048 if n < 0 else 0)
            if filt == 1:
                s += p1 + ((-p1) >> 4)
            elif filt == 2:
                s += (p1 << 1) + ((-(p1 * 3)) >> 5) - p2 + (p2 >> 4)
            elif filt == 3:
                s += (p1 << 1) + ((-(p1 * 13)) >> 6) - p2 + ((p2 * 3) >> 4)
            s = max(-32768, min(32767, s))
            s = ((s * 2 + 32768) & 0xFFFF) - 32768       # 15-bit wrap, as on hardware
            out.append(s)
            p2, p1 = p1, s >> 1
        pos += 9
        if end:
            return out


def runs(samples):
    """(start, length) of every run of three or more -32768 samples."""
    found, i, n = [], 0, len(samples)
    while i < n:
        if samples[i] != BAD:
            i += 1
            continue
        j = i
        while j < n and samples[j] == BAD: j += 1
        if j - i >= 3: found.append((i, j - i))
        i = j
    return found


def check_sample(name, blob, loop=None):
    """blob: encoded BRR; loop: loop start in samples (a multiple of 16) or None.
    Raises ValueError if the sample can trigger the Gaussian overflow."""
    smp = decode_brr(bytes(blob))
    if loop is not None:
        smp = smp + smp[loop:]                     # the stream continues from the loop point
    bad = runs(smp)
    if bad:
        raise ValueError("BRR sample %r has %d run(s) of 3+ samples at -32768 (longest %d): "
                         "Gaussian overflow" % (name, len(bad), max(l for _, l in bad)))


def selftest():
    blk = bytes([(12 << 4) | 1, 0x88, 0x80] + [0] * 7)           # range 12, nibbles -8 -8 -8 0
    smp = decode_brr(blk)
    assert smp[:4] == [-32768, -32768, -32768, 0], smp[:4]
    assert runs(smp) == [(0, 3)]
    for blob, loop in ((blk, None),):
        try: check_sample("t", blob, loop)
        except ValueError: pass
        else: raise AssertionError("bad sample accepted")
    ok = bytes([(12 << 4) | 1, 0x88, 0x00] + [0] * 7)             # only two in a row
    check_sample("ok", ok)
    # a run split across the loop junction: the loop block ends and starts with -8 nibbles
    b0 = bytes([12 << 4]) + bytes(8)
    b1 = bytes([(12 << 4) | 3, 0x80]) + bytes(6) + bytes([0x88])
    check_sample("no loop", b0 + b1)                              # no junction: fine
    try: check_sample("loop", b0 + b1, 16)                        # junction makes 2 + 1 in a row
    except ValueError: pass
    else: raise AssertionError("junction run accepted")
    assert runs([-32768, -32768] + [0] * 12 + [-32768, -32768]) == []
    assert runs([0, 0, -32768, -32768, -32768]) == [(2, 3)]
    print("brrcheck selftest ok")


if __name__ == "__main__":
    selftest()

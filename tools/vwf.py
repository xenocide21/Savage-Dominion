#!/usr/bin/env python3
"""Variable-width text for the select screen: the HUD font's 5x7 glyphs (tools/gen_assets.py),
trimmed to their ink, 2 px apart, narrow spaces and punctuation; rendered into 2bpp tile strips
with the same dark outline as the fixed font (1 fill, 2 outline)."""
import os, re
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_assets.py")).read()
G = eval(_src[_src.index("G = {") + 4:_src.index("\n}\n", _src.index("G = {")) + 2])
GAP, SPACE = 2, 3                       # pixels between letters; a space adds this much more

def glyph(ch):
    """-> list of (x, y) ink pixels, width"""
    if ch == " " or ch not in G: return [], 0
    rows = G[ch].split("|")
    cols = [x for x in range(5) if any(r[x] == "#" for r in rows)]
    x0 = min(cols)
    return [(x - x0, y) for y, r in enumerate(rows) for x in range(5) if r[x] == "#"], max(cols) - x0 + 1

def width(s):
    w = 0
    for i, ch in enumerate(s):
        w += (SPACE if ch == " " else glyph(ch)[1]) + (GAP if i < len(s) - 1 else 0)
    return w

def wrap(text, maxw, maxlines):
    """'|' forces a break"""
    lines = []
    for para in text.split("|"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w) if cur else w
            if cur and width(t) > maxw: lines.append(cur); cur = w
            else: cur = t
        lines.append(cur)
    assert len(lines) <= maxlines and all(width(l) <= maxw for l in lines), ("text too long", text, lines)
    return lines

def render(s, W=128):
    """-> 8 x W grid of 0 / 1 (fill) / 2 (outline), centred"""
    g = [[0] * W for _ in range(8)]
    x = (W - width(s)) // 2
    ink = []
    for ch in s:
        if ch == " ": x += SPACE + GAP; continue
        px, w = glyph(ch)
        ink += [(x + a, b) for a, b in px]
        x += w + GAP
    for a, b in ink: g[b][a] = 1
    for a, b in ink:
        for dx, dy in ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)):
            if 0 <= a + dx < W and 0 <= b + dy < 8 and g[b + dy][a + dx] == 0: g[b + dy][a + dx] = 2
    return g

def tiles2(g):
    """grid (8 x 8n) -> n 2bpp tiles"""
    out = bytearray()
    for t in range(len(g[0]) // 8):
        for y in range(8):
            lo = hi = 0
            for x in range(8):
                v = g[y][t * 8 + x]
                if v & 1: lo |= 0x80 >> x
                if v & 2: hi |= 0x80 >> x
            out += bytes([lo, hi])
    return bytes(out)

#!/usr/bin/env python3
"""Generates the print art for SAVAGE DOMINION: front cover, back insert, disc label.
Run from anywhere: python3 make_art.py  (outputs to ./art/)

The logo uses the game's own lettering (tools/menu_art.py GLYPHS), drawn at print
resolution with blood running off it.  Fighters come from preview/models.png and the
screenshots from preview/screens.png (rebuild those first)."""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SNES = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SNES, "tools"))
import menu_art as MA

OUT = os.path.join(HERE, "art"); os.makedirs(OUT, exist_ok=True)
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf"
SANSB = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
DPI = 300
BLOOD_T, BLOOD_B = (236, 40, 34), (110, 4, 10)
INKC = (14, 4, 6)
TXT = (240, 226, 220)
ACC = (226, 44, 36)

def font(p, s): return ImageFont.truetype(p, s)
def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
def up(im, k): return im.resize((im.width * k, im.height * k), Image.NEAREST)

# ---------- fighter sprites (from the renderer's own model sheet) ----------
FIGH = None
def fighters():
    """{name: (facing right, facing left)} from preview/models.png (3x pixel art, 330x360 cells)"""
    global FIGH
    if FIGH: return FIGH
    sheet = Image.open(os.path.join(SNES, "preview/models.png")).convert("RGB")
    bg = sheet.getpixel((5, 5))
    names = [c["name"] for c in MA.F.ROSTER]
    FIGH = {}
    for r, nm in enumerate(names[:sheet.height // 360]):
        pair = []
        for c in range(2):
            tile = sheet.crop((c * 330, r * 360, c * 330 + 330, r * 360 + 360))
            a = Image.new("L", tile.size, 0); px, ap = tile.load(), a.load()
            for y in range(tile.height):
                for x in range(tile.width):
                    if max(abs(px[x, y][i] - bg[i]) for i in range(3)) > 6: ap[x, y] = 255
            tile.putalpha(a); tile = tile.crop(tile.getbbox())
            pair.append(tile.resize((max(1, tile.width // 3), max(1, tile.height // 3)), Image.NEAREST))
        FIGH[nm] = pair
    return FIGH

# ---------- scenery: ruined city under a blood moon ----------
def scenery(w, h, horizon, seed=7, moon=True):
    rnd = random.Random(seed)
    im = Image.new("RGB", (w, h)); d = ImageDraw.Draw(im)
    stops = [(0, (6, 2, 4)), (0.45, (40, 6, 10)), (0.8, (120, 16, 18)), (1, (170, 34, 24))]
    for y in range(horizon):
        t = y / horizon
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                d.line([(0, y), (w, y)], fill=lerp(stops[i][1], stops[i + 1][1], (t - stops[i][0]) / (stops[i + 1][0] - stops[i][0]))); break
    if moon:
        cx, r = int(w * .5), int(w * .22); cy = int(horizon * .55)
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([cx - r * 1.5, cy - r * 1.5, cx + r * 1.5, cy + r * 1.5], fill=(200, 30, 20, 90))
        glow = glow.filter(ImageFilter.GaussianBlur(r * .35)); im.paste(glow, (0, 0), glow)
        m = Image.new("RGB", (w, h)); md = ImageDraw.Draw(m)
        for y in range(cy - r, cy + r): md.line([(0, y), (w, y)], fill=lerp((250, 110, 70), (170, 24, 20), (y - cy + r) / (2 * r)))
        mk = Image.new("L", (w, h), 0); ImageDraw.Draw(mk).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        im.paste(m, (0, 0), mk)
        cr = Image.new("RGBA", (w, h), (0, 0, 0, 0)); crd = ImageDraw.Draw(cr)
        for _ in range(11):   # faint craters, kept inside the disc
            a, rr = rnd.uniform(0, 6.28), rnd.uniform(.04, .11) * r; dd = rnd.uniform(0, .75) * r
            x, y = cx + math.cos(a) * dd, cy + math.sin(a) * dd
            crd.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(90, 6, 10, 70))
        cr = cr.filter(ImageFilter.GaussianBlur(r * .02)); im.paste(cr, (0, 0), Image.composite(cr, Image.new("RGBA", (w, h)), mk).getchannel(3))
    # smoke bands
    sm = Image.new("RGBA", (w, h), (0, 0, 0, 0)); sd = ImageDraw.Draw(sm)
    for _ in range(16):
        y = rnd.randrange(int(horizon * .15), int(horizon * .85)); x = rnd.randrange(-200, w)
        sd.rounded_rectangle([x, y, x + rnd.randrange(260, 640), y + rnd.randrange(10, 30)], 14, fill=(30, 4, 8, 150))
    sm = sm.filter(ImageFilter.GaussianBlur(5)); im.paste(sm, (0, 0), sm)
    # ruined skyline, two layers
    for col, hmin, hmax, step in (((44, 8, 12), .10, .30, 46), ((16, 3, 6), .06, .20, 38)):
        x = -rnd.randrange(0, step)
        while x < w:
            bw = rnd.randrange(step, step * 3); bh = int(horizon * rnd.uniform(hmin, hmax))
            top = horizon - bh
            pts = [(x, horizon), (x, top)]
            for k in range(rnd.randrange(1, 4)):   # broken roofline
                pts.append((x + bw * (k + 1) / 4, top + rnd.randrange(-bh // 6, bh // 4)))
            pts += [(x + bw, top + rnd.randrange(0, bh // 3)), (x + bw, horizon)]
            d.polygon(pts, fill=col)
            for _ in range(rnd.randrange(0, 4)):   # lit windows
                wx, wy = x + rnd.randrange(4, max(5, bw - 8)), top + rnd.randrange(bh // 5, max(bh // 5 + 1, bh - 8))
                d.rectangle([wx, wy, wx + 5, wy + 7], fill=(150, 40, 20))
            x += bw + rnd.randrange(0, step // 2)
    # steel floor with old blood
    for y in range(horizon, h):
        d.line([(0, y), (w, y)], fill=lerp((46, 30, 32), (12, 6, 8), (y - horizon) / max(1, h - horizon)))
    cx = w // 2
    for i in range(-14, 15):
        d.line([(cx, horizon), (cx + i * w * .16, h)], fill=(30, 16, 18), width=2)
    y, s = horizon, 6
    while y < h:
        d.line([(0, int(y)), (w, int(y))], fill=(64, 40, 40), width=2); s *= 1.32; y += s
    for _ in range(14):
        x, y = rnd.randrange(w), rnd.randrange(horizon + 10, h)
        rx = rnd.randrange(20, 90) * (1 + (y - horizon) / (h - horizon)); ry = rx * .28
        d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=rnd.choice([(96, 8, 10), (70, 6, 8), (120, 12, 14)]))
    d.line([(0, horizon), (w, horizon)], fill=(140, 30, 24), width=3)
    return im

def brazier(im, x, base_y, s):
    d = ImageDraw.Draw(im)
    d.rectangle([x - 22 * s, base_y - 160 * s, x + 22 * s, base_y], fill=(34, 26, 28), outline=INKC, width=3)
    for k in range(6):   # chain links
        yy = base_y - 150 * s + k * 22 * s
        d.ellipse([x - 6 * s, yy, x + 6 * s, yy + 16 * s], outline=(80, 70, 70), width=max(2, int(2 * s)))
    d.polygon([(x - 40 * s, base_y - 160 * s), (x + 40 * s, base_y - 160 * s), (x + 26 * s, base_y - 186 * s), (x - 26 * s, base_y - 186 * s)], fill=(54, 40, 40), outline=INKC)
    fl = Image.new("RGBA", im.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(fl); fy = base_y - 184 * s
    fd.polygon([(x - 28 * s, fy), (x, fy - 120 * s), (x + 28 * s, fy)], fill=(230, 70, 20, 255))
    fd.polygon([(x - 14 * s, fy), (x, fy - 66 * s), (x + 14 * s, fy)], fill=(255, 200, 90, 255))
    g = fl.filter(ImageFilter.GaussianBlur(18 * s)); im.paste(g, (0, 0), g); im.paste(fl, (0, 0), fl)

def embers(im, n, seed=3):
    rnd = random.Random(seed); d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y, r = rnd.randrange(im.width), rnd.randrange(im.height), rnd.choice([2, 3, 4])
        d.rectangle([x, y, x + r, y + r], fill=rnd.choice([(255, 120, 40), (255, 180, 80), (220, 60, 30)]))

def vignette(im, strength=.55):
    w, h = im.size
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).ellipse([-w * .25, -h * .25, w * 1.25, h * 1.25], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(w / 6))
    im.paste(Image.new("RGB", (w, h), (4, 0, 2)), (0, 0), m.point(lambda v: int((255 - v) * strength)))

# ---------- the logo: the game's lettering, with blood running off it ----------
def logo(im, cx, y, width, seed=1984):
    S = max(2, int(width / (MA.LOGO_W * 8)))
    mask, base, letters = MA.logo_mask(S)          # letters in logo pixels; mask is S x
    W, H = mask.size
    H2 = int(H * 1.5)
    m = Image.new("L", (W, H2), 0); m.paste(mask, (0, 0))
    d = ImageDraw.Draw(m); rnd = random.Random(seed)
    for x0, x1 in letters:
        for _ in range(rnd.choice((1, 2, 2, 3))):
            dx = rnd.uniform(x0 + 1.5, x1 - 1.5) * S
            ln = rnd.choice((4, 6, 9, 12, 16, 22, 30)) * S
            w = rnd.choice((1.6, 2.0, 2.6)) * S
            y0 = (base - 1.5) * S; y1 = min(H2 - w * 2, y0 + ln)
            d.polygon([(dx - w / 2, y0), (dx + w / 2, y0), (dx + w * .3, y1), (dx - w * .3, y1)], fill=255)
            d.ellipse([dx - w * .7, y1 - w * .7, dx + w * .7, y1 + w * .7], fill=255)
            if rnd.random() < .35:   # a falling drop
                yy = y1 + w * 3; d.ellipse([dx - w * .5, yy - w * .6, dx + w * .5, yy + w * .6], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(S * .25)).point(lambda v: 255 if v > 110 else 0)
    k = width / W
    m = m.resize((int(W * k), int(H2 * k)), Image.LANCZOS)
    W, H2 = m.size
    g = Image.new("RGB", (W, H2)); gd = ImageDraw.Draw(g)
    for yy in range(H2): gd.line([(0, yy), (W, yy)], fill=lerp(BLOOD_T, BLOOD_B, min(1, yy / (base * S * k))))
    hi = Image.new("L", (W, H2), 0)   # bevel highlight along the letter tops
    hi.paste(m.crop((0, 0, W, H2 - 3)), (0, 3)); hi = Image.eval(Image.composite(Image.new("L", (W, H2), 0), m, hi), lambda v: v)
    out = m.filter(ImageFilter.MaxFilter(max(3, (int(width / 180) | 1))))
    shadow = out.filter(ImageFilter.GaussianBlur(width / 200))
    x = int(cx - W / 2)
    im.paste(Image.new("RGB", (W, H2), (0, 0, 0)), (x + int(width / 160), y + int(width / 120)), shadow.point(lambda v: v * 200 // 255))
    im.paste(Image.new("RGB", (W, H2), INKC), (x, y), out)
    im.paste(g, (x, y), m)
    im.paste(Image.new("RGB", (W, H2), (255, 130, 110)), (x, y), hi.point(lambda v: v * 150 // 255))
    return W, H2

def text_c(im, cx, y, s, fnt, fill, shadow=True):
    d = ImageDraw.Draw(im); w = d.textlength(s, font=fnt)
    if shadow: d.text((cx - w / 2 + 2, y + 2), s, font=fnt, fill=(0, 0, 0))
    d.text((cx - w / 2, y), s, font=fnt, fill=fill)

def stand(im, spr, x, base_y):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([x + spr.width * .05, base_y - 14, x + spr.width * .95, base_y + 22], fill=(0, 0, 0, 160))
    sh = sh.filter(ImageFilter.GaussianBlur(6)); im.paste(sh, (0, 0), sh)
    im.paste(spr, (int(x), int(base_y - spr.height)), spr)

# ---------- front cover (4.75 in square) ----------
def cover():
    W = int(4.75 * DPI)
    im = scenery(W, W, int(W * .70))
    brazier(im, int(W * .07), int(W * .74), 1.6); brazier(im, int(W * .93), int(W * .74), 1.6)
    embers(im, 70)
    F = fighters(); k = 6
    jack, vera = up(F["JACK"][0], k), up(F["VERA"][1], k)
    stand(im, jack, W * .47 - jack.width, W * .93)
    stand(im, vera, W * .53, W * .93)
    vignette(im, .5)
    logo(im, W // 2, int(W * .04), int(W * .90))
    d = ImageDraw.Draw(im)
    d.rectangle([0, W - 62, W, W], fill=(10, 2, 4)); d.line([(0, W - 62), (W, W - 62)], fill=ACC, width=4)
    text_c(im, W // 2, W - 50, "1-2 PLAYERS   -   MATURE: BLOOD AND GORE   -   SNES SUPER FX HOMEBREW   -   NOT FOR SALE", font(SANSB, 22), (255, 190, 170), shadow=False)
    im.save(os.path.join(OUT, "cover_front.png"), dpi=(DPI, DPI))

# ---------- back insert / tray card: 150 x 118 mm incl. two 6.5 mm spines ----------
def mm(v): return int(round(v / 25.4 * DPI))
def wrap(d, t, f, maxw):
    lines, line = [], ""
    for wd in t.split():
        if line and d.textlength(line + " " + wd, font=f) > maxw: lines.append(line); line = wd
        else: line = (line + " " + wd).strip()
    return lines + [line]

def back():
    W, H = mm(150), mm(118); SP = mm(6.5)
    im = scenery(W, H, int(H * .62), seed=11, moon=False)
    vignette(im, .7)
    d = ImageDraw.Draw(im)
    px0, px1 = SP + 28, W - SP - 28
    _, lh = logo(im, (px0 + px1) // 2, 22, int((px1 - px0) * .78))
    text_c(im, (px0 + px1) // 2, 22 + lh - 18, "A MATURE FIGHTING GAME FOR THE SUPER FX CHIP", font(SANSB, 30), (255, 214, 200))
    top = 22 + lh + 34
    # screenshots: menu, fight, Fatality
    sheet = Image.open(os.path.join(SNES, "preview", "screens.png")).convert("RGB")
    shots = [sheet.crop((i * 520, 0, i * 520 + 512, 448)) for i in (1, 3)]
    sw = 270; shh = int(sw * 448 / 512); sx = px1 - sw
    for i, c in enumerate(shots):
        yy = top + i * (shh + 18)
        d.rectangle([sx - 5, yy - 5, sx + sw + 4, yy + shh + 4], fill=ACC)
        im.paste(c.resize((sw, shh), Image.NEAREST), (sx, yy))
    panel = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(panel).rounded_rectangle([px0 - 22, top - 10, sx - 24, top + 2 * shh + 26], 18, fill=(8, 2, 4, 215))
    im.paste(panel, (0, 0), panel)
    f = font(SANS, 25)
    feats = ["Polygon fighters drawn live by the Super FX chip",
             "Every fighter carries a signature weapon they never lose",
             "Every hit draws blood",
             "A unique, brutal Fatality for every fighter",
             "Combos that grow from TRIPLE to ULTRA (21+ hits)",
             "Tournament, Practice and 2 Player modes"]
    y = top + 4; x = px0
    for t in feats:
        d.rectangle([x, y + 10, x + 11, y + 21], fill=ACC)
        for ln in wrap(d, t, f, sx - 50 - (x + 26)):
            d.text((x + 28, y + 2), ln, font=f, fill=(0, 0, 0)); d.text((x + 26, y), ln, font=f, fill=TXT); y += 31
        y += 9
    d.rectangle([px0, y + 4, sx - 46, y + 6], fill=ACC); y += 18
    rf, rs = font(ANTON, 30), font(SANS, 20)
    for i, (n, s) in enumerate([("JACK MERCER", "Boxing - brass knuckles"), ("VERA VOLKOVA", "Combat Sambo - pistol")]):
        cx0 = px0 + i * ((sx - 46 - px0) // 2)
        d.text((cx0 + 2, y + 2), n, font=rf, fill=(0, 0, 0)); d.text((cx0, y), n, font=rf, fill=(255, 110, 90))
        d.text((cx0, y + 38), s, font=rs, fill=TXT)
    # quick controls
    cy = top + 2 * shh + 44
    d.rounded_rectangle([px0 - 22, cy, px1 + 22, H - 175], 18, fill=(8, 2, 4))
    d.text((px0, cy + 10), "QUICK CONTROLS", font=font(ANTON, 34), fill=(255, 110, 90))
    ctl = [("D-PAD", "walk / guard away"), ("UP", "jump"), ("DOWN", "crouch"), ("R", "guard"),
           ("Y  X", "punch  /  power punch"), ("B  A", "kick  /  power kick"), ("L", "throw (also COMBO BREAKER)"), ("START", "pause: move list / forfeit")]
    cf, cs = font(SANSB, 22), font(SANS, 22); colw = (px1 - px0 + 44) // 2
    for i, (k, v) in enumerate(ctl):
        cx0 = px0 + (i // 4) * colw; cy0 = cy + 56 + (i % 4) * 28
        d.text((cx0, cy0), k, font=cf, fill=ACC); d.text((cx0 + 120, cy0), v, font=cs, fill=TXT)
    # fine print
    d.rectangle([SP, H - 150, W - SP, H], fill=(10, 2, 4)); d.line([(SP, H - 150), (W - SP, H - 150)], fill=ACC, width=4)
    fp = font(SANS, 19); fy = H - 138
    for ln in ["Contains intense violence, blood and gore. Requires a Super FX (GSU-2) capable SNES / Super Famicom setup or emulator (snes9x, bsnes, Mesen-S, ares). 2 MB LoROM, 64 KB battery RAM.",
               "(c) 2026 Xenocide21. Free and open source under the MIT License: you may use, copy, modify and share it. See LICENSE.",
               "Designed by Xenocide21. Programmed and illustrated with Claude, an AI model made by Anthropic. Print font: Anton (SIL OFL 1.1).",
               "A fan-made homebrew. Not affiliated with, endorsed or sponsored by Nintendo. Super Nintendo, SNES and Super Famicom are trademarks of their owners."]:
        for l2 in wrap(d, ln, fp, W - 2 * SP - 60):
            d.text((SP + 30, fy), l2, font=fp, fill=(220, 205, 200)); fy += 24
        fy += 4
    # spines
    for x0 in (0, W - SP):
        d.rectangle([x0, 0, x0 + SP, H], fill=(10, 2, 4))
        lx = x0 + (SP if x0 == 0 else 0); d.line([(lx, 0), (lx, H)], fill=ACC, width=3)
        t = Image.new("RGBA", (H, SP), (0, 0, 0, 0)); td = ImageDraw.Draw(t)
        td.text((40, 10), "SAVAGE DOMINION", font=font(ANTON, SP - 24), fill=BLOOD_T)
        sm = font(SANSB, SP - 34); tag = "SUPER FX  -  SNES HOMEBREW"
        td.text((H - 40 - td.textlength(tag, font=sm), 14), tag, font=sm, fill=(255, 190, 170))
        t = t.rotate(-90, expand=True); im.paste(t, (x0, 0), t)
    im.save(os.path.join(OUT, "cover_back.png"), dpi=(DPI, DPI))

# ---------- disc label: 120 mm disc, 15 mm hole ----------
def label():
    D = mm(120); hole = mm(15); hub = mm(41)
    im = scenery(D, D, int(D * .62), seed=5)
    brazier(im, int(D * .12), int(D * .66), 1.2); brazier(im, int(D * .88), int(D * .66), 1.2)
    embers(im, 40, seed=9)
    F = fighters(); k = 4
    jack, vera = up(F["JACK"][0], k), up(F["VERA"][1], k)
    stand(im, jack, int(D * .19), int(D * .70))
    stand(im, vera, int(D * .81) - vera.width, int(D * .70))
    vignette(im, .6)
    d = ImageDraw.Draw(im)
    logo(im, D // 2, int(D * .08), int(D * .74))
    d.ellipse([D // 2 - hub // 2, D // 2 - hub // 2, D // 2 + hub // 2, D // 2 + hub // 2], outline=ACC, width=5)
    text_c(im, D // 2, int(D * .76), "FOR THE SUPER FX CHIP", font(SANSB, int(D * .026)), (255, 210, 200))
    text_c(im, D // 2, int(D * .82), "1-2 PLAYERS  -  TOURNAMENT  -  PRACTICE  -  VERSUS", font(SANS, int(D * .021)), TXT)
    text_c(im, D // 2, int(D * .87), "MATURE: INTENSE VIOLENCE, BLOOD AND GORE", font(SANSB, int(D * .019)), (255, 120, 100))
    text_c(im, D // 2, int(D * .915), "(c) 2026 Xenocide21  -  MIT License  -  Made with Claude (AI)", font(SANS, int(D * .0185)), (210, 196, 192))
    im.save(os.path.join(OUT, "disc_label_square.png"), dpi=(DPI, DPI))
    mask = Image.new("L", (D, D), 0); md = ImageDraw.Draw(mask)
    md.ellipse([0, 0, D - 1, D - 1], fill=255); md.ellipse([D // 2 - hole // 2, D // 2 - hole // 2, D // 2 + hole // 2, D // 2 + hole // 2], fill=0)
    out = im.convert("RGBA"); out.putalpha(mask)
    out.save(os.path.join(OUT, "disc_label.png"), dpi=(DPI, DPI))

if __name__ == "__main__":
    cover(); back(); label(); print("ok")

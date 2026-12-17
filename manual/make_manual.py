#!/usr/bin/env python3
"""Builds the 4.75 in square jewel-case booklet for SAVAGE DOMINION.
Needs art/cover_front.png (run make_art.py first) and ../MOVELIST.md."""
import os, re
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, Table, TableStyle, Frame
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors

HERE = os.path.dirname(os.path.abspath(__file__)); SNES = os.path.dirname(HERE)
pdfmetrics.registerFont(TTFont("Anton", "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"))
D = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("S", D + "DejaVuSansCondensed.ttf")); pdfmetrics.registerFont(TTFont("SB", D + "DejaVuSansCondensed-Bold.ttf"))
pdfmetrics.registerFont(TTFont("SI", D + "DejaVuSansCondensed-Oblique.ttf")); pdfmetrics.registerFont(TTFont("M", D + "DejaVuSansMono.ttf"))
pdfmetrics.registerFontFamily("S", normal="S", bold="SB", italic="SI", boldItalic="SB")

PW = 4.75 * inch; MG = 0.3 * inch
INK = colors.HexColor("#1c1012"); PURP = colors.HexColor("#9a1016"); GOLD = colors.HexColor("#c41a1a"); CREAM = colors.HexColor("#f3ece6")
DARK = colors.HexColor("#120406"); BLUEC = colors.HexColor("#ff6a50")
body = ParagraphStyle("b", fontName="S", fontSize=7.4, leading=9.6, textColor=INK, spaceAfter=3)
small = ParagraphStyle("s", parent=body, fontSize=6.3, leading=8)
cell = ParagraphStyle("c", parent=body, fontSize=6.2, leading=7.4, spaceAfter=0)
cellb = ParagraphStyle("cb", parent=cell, fontName="SB")
bul = ParagraphStyle("bu", parent=body, leftIndent=8, bulletIndent=0, spaceAfter=2)
H2 = ParagraphStyle("h2", fontName="SB", fontSize=8.2, leading=10, textColor=PURP, spaceBefore=3, spaceAfter=2)

# pad icons (the same art as the in-game move list): face buttons in their colours, shoulder
# buttons, and one arm of the d-pad with its arrow for a direction
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
from PIL import Image as _Img
import menu_art as _MA
ICON_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "icons")
os.makedirs(ICON_DIR, exist_ok=True)
from PIL import ImageDraw as _Dr, ImageFont as _Fn
def _make_icon(nm, S=96):
    """smooth print versions of the in-game icons (same colours)"""
    im = _Img.new("RGBA", (S, S), (0, 0, 0, 0)); d = _Dr.Draw(im)
    pal = lambda i: _MA.OBJPAL[i] + (255,)
    dark = lambda c, k=0.62: tuple(int(v * k) for v in c[:3]) + (255,)
    fnt = _Fn.truetype(D + "DejaVuSansCondensed-Bold.ttf", int(S * 0.56))
    def letter(t, col):
        b = d.textbbox((0, 0), t, font=fnt)
        d.text(((S - (b[2] - b[0])) / 2 - b[0], (S - (b[3] - b[1])) / 2 - b[1]), t, font=fnt, fill=col)
    if nm in _MA.FACE:
        c = pal(_MA.FACE[nm])
        d.ellipse((2, 2, S - 3, S - 3), fill=dark(c, 0.7))
        d.ellipse((6, 4, S - 7, S - 9), fill=c)
        letter(nm, dark(c, 0.45))
    elif nm in ("L", "R"):
        d.rounded_rectangle((2, 14, S - 3, S - 12), radius=16, fill=dark(pal(12), 0.75))
        d.rounded_rectangle((4, 14, S - 5, S - 16), radius=14, fill=pal(12))
        letter(nm, pal(13))
    else:
        arm = _Img.new("RGBA", (S, S), (0, 0, 0, 0)); a = _Dr.Draw(arm)
        a.rounded_rectangle((0, 10, S - 4, S - 11), radius=12, fill=pal(10))
        a.rectangle((0, 10, 20, S - 11), fill=pal(10))
        a.polygon([(S * 0.36, S * 0.28), (S * 0.36, S * 0.72), (S * 0.68, S * 0.5)], fill=(150, 150, 160, 255))
        im = arm.rotate({"right": 0, "up": 90, "left": 180, "down": 270}[nm])
    im.save(os.path.join(ICON_DIR, nm + ".png"))
for _nm in _MA.ICONS: _make_icon(_nm)
def _ic(nm, sz=8.5):
    return '<img src="%s" width="%.1f" height="%.1f" valign="-1.5"/>' % (os.path.join(ICON_DIR, nm + ".png"), sz, sz)
def arrows(s, sz=8.5):
    """an input as pad icons: '<-Y / after Cross: X' -> d-pad left, Y / after Cross: X"""
    s = s.replace("->", "\x01right\x02").replace("<-", "\x01left\x02")
    s = re.sub(r"Down\+?\s?", "\x01down\x02", s)
    s = re.sub(r"(?<![A-Za-z])Up\+?\s?", "\x01up\x02", s)
    s = re.sub(r"(?<![A-Za-z])([YXBALR])(?![A-Za-z])", "\x01\\1\x02", s)
    s = re.sub(r"\s*\x01(\w+)\x02\s*(?=\x01)", lambda m: "\x01%s\x02" % m.group(1), s)   # no gaps inside a sequence
    return re.sub(r"\x01(\w+)\x02", lambda m: _ic(m.group(1), sz), s)

pages = []   # list of callables(c)
def page(title=None):
    def deco(fn): pages.append((title, fn)); return fn
    return deco

def flow(c, items, top=None, x=MG, w=None, bottom=0.45 * inch):
    top = top or PW - 0.62 * inch
    f = Frame(x, bottom, w or PW - 2 * MG, top - bottom, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, showBoundary=0)
    rest = f.addFromList(items, c) or items
    if items: raise SystemExit("OVERFLOW on page %d: %s" % (c.getPageNumber(), [str(i)[:60] for i in items[:2]]))

from reportlab.platypus import Spacer
def Sp(h): return Spacer(1, h)
def P(t, st=body): return Paragraph(t, st)
def B(t): return Paragraph(t, bul, bulletText="•")

def chrome(c, title, n):
    c.setFillColor(CREAM); c.rect(0, 0, PW, PW, fill=1, stroke=0)
    c.setFillColor(DARK); c.rect(0, PW - 0.5 * inch, PW, 0.5 * inch, fill=1, stroke=0)
    c.setFillColor(GOLD); c.rect(0, PW - 0.5 * inch - 2, PW, 2, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#ff5a46")); c.setFont("Anton", 17); c.drawString(MG, PW - 0.36 * inch, title.upper())
    c.setFont("Anton", 8); c.setFillColor(colors.HexColor("#d8c8c4")); c.drawRightString(PW - MG, PW - 0.34 * inch, "SAVAGE DOMINION")
    c.setFillColor(PURP); c.setFont("SB", 6.5); c.drawCentredString(PW / 2, 0.2 * inch, str(n))
    c.setStrokeColor(GOLD); c.setLineWidth(.6); c.line(MG, 0.33 * inch, PW - MG, 0.33 * inch)

def tbl(rows, widths, head=True, zebra=True, extra=None):
    t = Table(rows, colWidths=widths, repeatRows=1 if head else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 1.3), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.3),
          ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3), ("LINEBELOW", (0, 0), (-1, -1), .25, colors.HexColor("#d8c4bc"))]
    if head: st += [("BACKGROUND", (0, 0), (-1, 0), DARK)]
    if zebra: st += [("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#fbf6f2"), colors.HexColor("#ece0da")])]
    t.setStyle(TableStyle(st + (extra or []))); return t

def th(t): return Paragraph('<font color="#ff6a50">%s</font>' % t, cellb)

W = PW - 2 * MG

# ---- roster data from MOVELIST.md ----
def parse_moves():
    txt = open(os.path.join(SNES, "MOVELIST.md")).read()
    out = []
    for blk in re.split(r"^## ", txt, flags=re.M)[1:]:
        head, *lines = blk.split("\n")
        name, style = [s.strip() for s in head.split(" - ", 1)]
        rows, fin = [], None
        for ln in lines:
            if not ln.startswith("|") or ln.startswith("|---") or ln.startswith("| Move"): continue
            cs = [x.strip() for x in ln.strip().strip("|").split("|")]
            if cs[0].startswith("**FATALITY"):
                fin = (cs[0].replace("**FATALITY: ", "").replace("**", ""), cs[1]); continue
            note = cs[3]
            gun = "pistol" in note
            note = ("linker" if "LINKER" in note else "double" if "auto-double" in note else
                    "launcher" if "launcher" in note else "ender" if "ender" in note else "throw" if note.startswith("throw") else
                    "knockdown" if "knockdown" in note else "")
            if gun: note = ("pistol " + note).strip()
            rows.append((cs[0], cs[1], cs[2], note))
        out.append((name, style, rows, fin))
    return out
ROSTER = parse_moves()
BLURB = {
 "AKARI": "Akari Kenji, The Iron Lotus. Karate with a sai in each fist: exact, patient and hard to break. Chambered punches and kicks at every height, the Iron Lotus Counter that catches a blow on crossed sai and answers down the line, and a precision that punishes any opening: her blows land harder into an opponent still recovering.",
 "KATO": "Kato, The Phantom. Ninjutsu and the kusarigama: the fastest fighter and the most fragile. The kama cuts up close; the chain and its iron weight reach a step out or two arms' length, to stop a charge, sweep the legs or knock jumpers down. His dashes are Shadow Steps that slip attacks for an instant.",
 "AEGIS-09": "AEGIS-09, The Machine. A combat android: plasma blades from her forearms, hydraulic fists. System Override makes her faster and her blows heavier.",
 "MALACHI": "Malachi, The Hollow. An undead executioner with a flail. Slow and armored; his heavy blows walk through two hits, and some moves hit an opponent lying on the floor.",
 "VARK": "Vark, The Apex Predator. An alien hunter: forearm bone blades, claws, teeth and a tail. His Ambush drops him in behind you; blows from behind do a quarter more.",
 "BJORN": "Bjorn Halvorsen, The Berserker. The biggest man in the tournament: slow, deliberate and brutal. Elbows, headbutts and a boot, grapples that toss, trip and break you, and a bearded axe off his belt for handle strikes, chops, a low sweep and the overhead Ragnarok. His heavy moves shrug off hits, and below a third of his health he goes berserk.",
 "DIEGO": "Diego Santos, the heavyweight champion. Slow and enormous: heavy jabs, haymakers, a clothesline and a big boot, and grapples that lift you, turn you over and slam you down. His steel chair is never in his hands until he needs it.",
 "JACK": "Jack Mercer, a dirty boxer with weighted brass knuckles. Fast hands, strings that flow jab, cross, hook, uppercut, and elbows and knees when the referee isn't looking.",
 "LUNA": "Luna Reyes, The Tempest. A capoeirista who never stops moving: full-turn spinning kicks, a hands-down meia lua, and a straight razor that flicks open off her thigh strap and cuts in arcs.",
 "MIN-JAE": "Min-jae Park, The Last Lesson. Taekwondo first: front, side, axe, back and spinning hook kicks, fast doubles and a jumping roundhouse. His hwando comes off the hip for quick draws, a rising cut, a long crossing slash and a Sword Counter that knocks a strike aside and cuts straight back.",
 "NALIN": "Nalin Soraya, The Eight Limbs. Muay Thai pressure: teeps, shin roundhouses, knees from the clinch, and elbows loaded with her steel forearm guards.",
 "SOVEREIGN": "The Sovereign, Emperor Beyond Reality. The final boss, fought last in the Tournament. A trident scepter and an open hand that throws force; rifts, tears in the floor, space folded, and Absolute Dominion. He gets stronger as he weakens: three phases, each announced on screen. In Absolute Dominion his Rift Lance, Edict and Ruin are enhanced.",
 "VERA": "Vera Volkova, The Red Wolf. A combat soldier: Sambo strikes, throws and an ankle lock, with her pistol drawn mid-combo and holstered again in a blink.",
}
ROSTER12 = [("Jack Mercer", "Brass knuckles", "Done"), ("Vera Volkova", "SIG P226-style pistol", "Done"), ("Luna Reyes", "Navalha", "Done"),
            ("Bjorn Halvorsen", "Bearded battle axe", "Done"), ("Akari Kenji", "Twin sai", "Done"), ("Diego Santos", "Steel folding chair", "Done"),
            ("Nalin Soraya", "Muay Thai forearm guards", "Done"), ("Kato", "Kusarigama", "Done"), ("Vark", "Bone blades", "Done"),
            ("AEGIS-09", "Plasma blades", "Done"), ("Min-jae Park", "Hwando (Korean sword)", "Done"), ("Malachi", "Executioner's flail", "Done"),
            ("The Sovereign (boss)", "The Scepter", "Done")]

# ================= PAGES =================
@page()
def cover(c, n):
    c.drawImage(os.path.join(HERE, "art/cover_front.png"), 0, 0, PW, PW)

@page("Contents")
def contents(c, n):
    items = [P("<b>SAVAGE DOMINION</b> is a mature-rated side-view fighting game for the Super Nintendo (SNES / Super Famicom), with polygon fighters drawn by the <b>Super FX</b> chip. Signature weapons, blood on every hit, long combos and a Fatality for every fighter."),
             Sp(4)]
    nf = len(ROSTER); fp = 12
    toc = [("Welcome", 3), ("Getting started", 4), ("Controls", 5), ("Game modes and menus", 6), ("Fighting rules", 7), ("Combos", 8),
           ("Weapons and blood", 9), ("Fatalities", 10), ("The roster", 11), ("The fighters (move lists)", "%d-%d" % (fp, fp + nf - 1)),
           ("Tips", fp + nf), ("Records, saving, troubleshooting", fp + nf + 1), ("Credits and technical notes", fp + nf + 2), ("License", fp + nf + 3)]
    rows = [[P(a, body), P(str(b), body)] for a, b in toc]
    t = Table(rows, colWidths=[W - 0.7 * inch, 0.6 * inch]); t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), .3, colors.HexColor("#d8c4bc")), ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    items += [t, Sp(6), P("<b>Mature content.</b> Intense violence, blood and gore. Not suitable for children.", small),
              P("<b>Free and open source.</b> This game and this manual are released under the MIT License. Not for sale.", small),
              P("<b>Made with AI, openly.</b> Game concept and direction: Xenocide21. Code, art and manual were written with Claude, an AI model made by Anthropic.", small),
              P("An independent homebrew, not affiliated with, endorsed or sponsored by Nintendo or any other company. Super Nintendo, SNES and Super Famicom are trademarks of their respective owners.", small)]
    flow(c, items)

from reportlab.platypus import Spacer
def Sp(h): return Spacer(1, h)

@page("Welcome")
def welcome(c, n):
    flow(c, [P("The city is in ruins and the blood moon is up. In the Pit, fighters from every corner of the world settle who rules what is left, and the loser doesn't walk away."),
             P("Each fighter has their own fighting style, their own moves and a <b>signature weapon</b> that never leaves them. You can win with patience, with speed, or with one huge combo."),
             P("Highlights", H2),
             B("<b>Polygon fighters</b> drawn live, every frame, by the Super FX (GSU-2) chip."),
             B("<b>Signature weapons</b> worked into each fighter's combos: Jack's brass knuckles, Vera's pistol, Luna's razor, Nalin's steel guards, Min-jae's sword."),
             B("<b>Blood on every hit</b>, splatter that stays, and a pool spreading under the dead."),
             B("<b>Combos that grow</b> from TRIPLE all the way to <b>ULTRA</b> (21+ hits). Single hits are weak; big combos win rounds."),
             B("<b>FINISH THEM:</b> when a knockout would win the match, the loser is left dizzy and you can enter your fighter's <b>Fatality</b>."),
             B("<b>Tournament, Practice and 2 Player</b> modes, options, and a records table of the fastest tournament clears.")])

@page("Getting started")
def start(c, n):
    flow(c, [P("What you need", H2),
             B("The <b>snes9x</b> emulator (standalone, or the RetroArch core). Savage Dominion is a 4 MB Super FX (GSU-2) cartridge, larger than any released one: it does <b>not</b> run in Mesen. On original hardware only the FXPAK Pro flash cartridge might run it (untested). See <b>Emulator compatibility</b> on the Saving page."),
             B("The ROM file: 4 MB LoROM, with 64 KB of battery-backed Game Pak RAM for the records."),
             B("One controller, or two for the 2 Player mode."),
             P("Starting the game", H2),
             B("Load the ROM and power on. The fighters step out one by one under the blood moon and the dripping <b>SAVAGE DOMINION</b> logo appears."),
             B("Press <b>START</b> to reach the title screen, where two CPU fighters battle while you wait. Press <b>START</b> again for the <b>main menu</b>."),
             P("In menus: D-pad Up/Down chooses, <b>A</b> selects, <b>B</b> goes back.", body)])

@page("Controls")
def controls(c, n):
    rows = [[th("Input"), th("Action")],
            [P("<b>Left / Right</b>", cell), P("Walk. Holding away from your opponent also guards.", cell)],
            [P("<b>Up</b>", cell), P("Jump (Up + toward / away jumps in / out). A jump can clear a nearby opponent to hit them from behind.", cell)],
            [P("<b>Down</b>", cell), P("Crouch. High attacks pass over you.", cell)],
            [P("<b>Double-tap</b> toward / away", cell), P("Dash in / backdash.", cell)],
            [P("<b>R</b>", cell), P("Guard. Down + R is crouch guard.", cell)],
            [P("<b>Y / X</b>", cell), P("Punch / power punch (each fighter has their own).", cell)],
            [P("<b>B / A</b>", cell), P("Kick / power kick.", cell)],
            [P("<b>Direction + button</b>", cell), P("Each fighter's special and weapon moves (toward, away or down).", cell)],
            [P("<b>L</b>", cell), P("Throw: unblockable, close range. During a combo against you, <b>COMBO BREAKER</b>.", cell)],
            [P("<b>Any button</b> while down", cell), P("Get up early.", cell)],
            [P("<b>A / B / X / Y</b> in the air", cell), P("Air attacks (punch with Y / X, kick with B / A).", cell)],
            [P("<b>START</b>", cell), P("Pause menu (resume, move list, forfeit).", cell)]]
    flow(c, [tbl(rows, [1.25 * inch, W - 1.25 * inch]), Sp(4), P("Directions are relative to your opponent: <b>→</b> means toward them, <b>←</b> away.", small)])

@page("Game modes")
def modes(c, n):
    flow(c, [P("<b>TOURNAMENT</b> - pick a fighter and fight every playable character in turn, ending with a mirror match against yourself, then the final boss, <b>The Sovereign</b>. The CPU gets tougher with each opponent. Between fights the <b>intermission</b> shows the last fight's stats and the ladder; it counts down to the next fight (<b>A</b> skips), or you can FORFEIT. Lose and you can RETRY. Beat The Sovereign for the ending, your results and the credits.", body),
             P("<b>PRACTICE</b> - pick your fighter, then a sparring dummy. The dummy never fights back, heals between combos and there's no clock. Press <b>SELECT</b> to leave the dummy dizzy so you can practise your Fatality.", body),
             P("<b>2 PLAYER</b> - both players choose a fighter. The move list is locked out in the pause menu: fight from memory.", body),
             P("<b>OPTIONS</b> - music and sound effects volume, 0 to 10; <b>DIFFICULTY</b>, 1 to 6 stars in half stars (EASY to IMPOSSIBLE, 3 stars to start, saved); and a <b>SOUND TEST</b>: left / right picks any song or stinger, <b>A</b> plays it.", body),
             P("Character select", H2),
             P("Each player moves their own cursor over the portrait grid; their panel shows the fighter, full name, origin, style, weapon and story. <b>A</b> locks in, <b>B</b> takes it back until both players are in (or goes back to the menu). Locked slots are fighters still to come. In 2 player and practice you then choose the arena with left / right and <b>A</b>; the tournament picks it for you.", body),
             P("<b>RECORDS</b> - the five best tournament clears, scored; <b>L / R</b> shows each fighter's record.", body),
             P("Pause menu", H2),
             P("Press <b>START</b> during a fight: <b>RESUME</b>, <b>MOVE LIST</b> (that fighter's moves, strings and Fatality code; not in 2 player) or <b>FORFEIT</b> (<b>EXIT PRACTICE</b> in practice), which returns you to the main menu.", body)])

@page("Fighting rules")
def rules(c, n):
    flow(c, [B("A match is <b>best of 3 rounds</b>. Rounds last <b>60 seconds</b>. On time-out, the fighter with more health wins."),
             B("<b>Highs</b> whiff on crouching fighters. <b>Lows</b> beat a standing guard. <b>Mids</b> beat crouch guard."),
             B("<b>Counter hits</b> (hitting someone mid-attack) do +25% damage."),
             B("<b>Jumping</b> clears low attacks, but getting hit in the air always knocks you down. A jump can carry you over a nearby opponent: an air attack then hits them from behind."),
             B("<b>Throws</b> are unblockable at close range."),
             B("Both ends of the Pit are <b>walls</b>. A cornered fighter can't be jumped past."),
             B("<b>Strings:</b> many moves chain into a follow-up if you press the next button while the first hit is still out (Jack's jab, cross, hook, uppercut is <b>Y, X, Y, X</b>)."),
             B("<b>Input buffer:</b> presses are remembered for a moment, so you can press the next button a little early.")])

@page("Combos")
def combos(c, n):
    ranks = [["3", "TRIPLE"], ["4", "SUPER"], ["5", "HYPER"], ["6", "BRUTAL"], ["7", "MASTER"], ["8", "AWESOME"], ["9", "BLASTER"], ["10", "MONSTER"], ["11", "KING"], ["12-15", "KILLER"], ["16-20", "INSANE"], ["21+", "ULTRA"]]
    rt = Table([[P("<b>%s</b>" % a, cell), P(b, cell)] for a, b in ranks], colWidths=[0.45 * inch, 0.85 * inch])
    rt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#ece0da")), ("LINEBELOW", (0, 0), (-1, -1), .25, colors.HexColor("#d8c4bc")), ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    left = [P("Combos are built from four kinds of move. <b>Openers</b>: any basic strike. <b>Auto-doubles</b>: once an opener or a linker connects, a plain button (Y, X, B or A) cancels into its two-hit double. <b>Linkers</b>: each fighter's three-hit specials; doubles and linkers cancel into each other. <b>Enders</b>: knockdowns, launchers and sweeps finish it. Opener, double, linker, double, linker ... ender.", body),
            B("<b>Mix it up:</b> a move can't cancel into itself, and each repeat of a move in a combo hits softer and staggers less, so mashing one button runs dry. Switch buttons to keep going."),
            B("Single hits are weak (half damage). Every extra hit adds more, up to <b>2.5x</b>."),
            B("<b>Knockdowns:</b> enders knock down and launchers launch from the 4th hit of a combo on; sweeps, throws, K.O.s and hits in the air always do."),
            B("<b>Overkill:</b> a combo that empties the health bar keeps going until it ends."),
            B("<b>COMBO BREAKER:</b> press <b>L</b> while caught in an auto-double or a linker (openers and enders can't be broken), once per round."),
            B("Juggles do 75% damage and are capped at 4 hits.")]
    t = Table([[left, [P("Announcer ranks", H2), rt]]], colWidths=[W - 1.45 * inch, 1.4 * inch])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (0, 0), 8)]))
    flow(c, [t])

@page("Weapons and blood")
def weapons(c, n):
    flow(c, [P("Every fighter carries a <b>signature weapon</b> that is part of them. It can't be dropped, knocked away or stolen. Weapon moves sit in the normal combo chains and reach a little further than punches and kicks.", body),
             P("Vera's pistol", H2),
             P("Vera draws, fires and holsters again fast enough to keep a combo going. A shot does about what a punch does at the same point in a combo, and scales with the combo the same way. It reaches medium-close: dash in and she has to deal with you up close. No ammo, no reloading.", body),
             B("<b>Quick Draw</b> (← Y, or after the Cross: Y), then <b>Double Tap</b> (Y again)."),
             B("<b>Low Draw</b> (↓ Y) shoots low from a crouch."),
             B("<b>Red Wolf</b> (X after either shot) holsters into a pistol-whip that knocks down."),
             P("Diego's chair", H2),
             P("Diego never carries his steel chair. It appears in his hand, with a flash, for the moves that use it, and is gone again the moment he's done: <b>Chair Shot</b> (← X) brings it down on the head with a clang, and it ends his Fatality.", body),
             P("Bjorn's axe", H2),
             P("Bjorn pulls his axe off his belt for the <b>Axe Handle</b>, <b>Axe Chop</b>, <b>Low Axe Sweep</b>, <b>Axe Flurry</b>, <b>Axe Drop</b>, <b>Axe Trip</b> and <b>Ragnarok</b> (← X). His heavy moves take two hits without flinching, and under a third of his health he goes <b>BERSERK!</b>: 25% harder.", body),
             P("Blood", H2),
             P("Every hit draws blood where it lands. Heavy hits leave splatter for the rest of the round, and a pool spreads under a Fatality victim.", body)])

@page("Fatalities")
def finish(c, n):
    rows = [[th("Fighter"), th("Fatality"), th("Code")]] + [[P("<b>%s</b>" % nm, cell), P(f[0], cell), Paragraph('<font name="M">%s</font>' % arrows(f[1]), cell)] for nm, _, _, f in ROSTER if nm != "SOVEREIGN"]
    flow(c, [P("When a knockout would <b>decide the match</b>, the loser is left <b>dizzy</b> at a sliver of health for 5 seconds, stars circling their head: <b>FINISH THEM!</b> The clock stops.", body),
             P("Get close and enter your fighter's code, one press per step, quickly. The screen darkens and the kill plays out: the victim takes part in their own death, blood pools under the body, <b>FATALITY</b>, and the winner strikes a victory pose over them.", body),
             tbl(rows, [0.7 * inch, 1.5 * inch, W - 2.2 * inch]), Sp(5),
             P("<b>The Sovereign</b> has his own, <b>Beyond the Fourth Wall</b>, and he never passes up the chance.", body),
             P("<b>SECOND WIND!</b> Dizzy? Mash the buttons and D-pad for about 3 seconds to break free with a sliver of health. The CPU does it too.", small),
             P("Any normal hit knocks the dizzy fighter out; untouched for 5 seconds, they drop. Arrows are relative to your opponent. Practice: SELECT makes the dummy dizzy.", small)])

@page("The roster")
def roster(c, n):
    rows = [[th("Fighter"), th("Weapon"), th("In this build")]] + [[P("<b>%s</b>" % a, cell), P(b, cell), P(st, cell)] for a, b, st in ROSTER12]
    flow(c, [P("Twelve fighters and The Sovereign, the final boss. All of them are finished in this build.", body),
             tbl(rows, [1.35 * inch, 1.6 * inch, W - 2.95 * inch])])

def fighter_page(i):
    nm, style, rows, fin = ROSTER[i]
    if nm == "SOVEREIGN":                       # (his Dominion versions: one line in the blurb)
        rows = [r for r in rows if "(dominion)" not in r[0].lower()]
    def fn(c, n):
        big = len(rows) > 18; huge = len(rows) > 22; giant = len(rows) > 27
        fc = ParagraphStyle("fc", parent=cell, fontSize=5.4 if giant else 5.9 if huge else 6.3 if big else 7.1,
                            leading=6.1 if giant else 6.7 if huge else 7.3 if big else 8.6)
        data = [[th("Move"), th("Input"), th("Hit"), th("Note")]]
        for mv, inp, lvl, note in rows:
            data.append([P(mv, fc), Paragraph(arrows(inp, 6.8 if huge else 8.5), fc), P(lvl, fc), P(note, fc)])
        items = [P("<b>%s</b> - %s" % (nm, BLURB[nm]), body),
                 tbl(data, [1.0 * inch, W - 1.0 * inch - 0.5 * inch - 0.62 * inch, 0.5 * inch, 0.62 * inch],
                     extra=[("TOPPADDING", (0, 1), (-1, -1), 0.4), ("BOTTOMPADDING", (0, 1), (-1, -1), 0.4)] if huge else None), Sp(3),
                 P("<b>FATALITY: %s</b>  <font name='M'>%s</font>  (on a dizzy opponent, close range)" % (fin[0], arrows(fin[1])), body)]
        flow(c, items)
    pages.append((nm + " - " + style, fn))
for i in range(len(ROSTER)): fighter_page(i)

@page("Tips")
def tips(c, n):
    flow(c, [B("Start in <b>Practice</b> mode. The dummy never hits back, so you can learn each string and cancel."),
             B("Press the next button <b>early</b>; the input buffer remembers it."),
             B("A string that connects can be cancelled into another move, so vary your buttons to reach bigger ranks without running out of uses (3 per move)."),
             B("<b>Keep your COMBO BREAKER</b> for the big ones: you only get one per round."),
             B("Against Vera, close the distance: her pistol is strongest at medium range."),
             B("Jump over an opponent who keeps you in the corner, and hit them from behind on the way down."),
             B("Learn your Fatality code in Practice (SELECT makes the dummy dizzy)."),
             P("Reading the move lists", H2),
             P("<b>Hit:</b> high / mid / low / throw. <b>double</b> = auto-double (2 hits). <b>linker</b> = 3-hit linker. <b>ender</b> = knocks down from the 4th combo hit on. <b>launcher</b> = launches from the 4th combo hit on. <b>knockdown</b> = always knocks down. <b>pistol</b> = a shot (medium-close range). 'after X: Y' means press Y while move X is still out. Arrows are toward / away from your opponent.", small)])

@page("Records and help")
def records(c, n):
    flow(c, [P("Saving", H2),
             P("This is an arcade game: the only things saved are the <b>records</b> (the leaderboard and each fighter's record), written once each time you win the tournament, in the cartridge's battery-backed RAM with a version number and a checksum. The difficulty is saved too; the volumes are not. If the records are ever damaged, they start over empty.", body),
             P("Emulator compatibility", H2),
             P("No Super FX game was ever released above 2 MB, and Savage Dominion is 4 MB: the animations are kept at full rate. Play it in <b>snes9x</b> (standalone or the RetroArch core); on a multi-emulator front end, make snes9x this game's default.", body),
             B("<b>snes9x:</b> supported; every build is tested in it."),
             B("<b>Mesen / Mesen2:</b> does not run (it maps only 2 MB of a Super FX cartridge, as the hardware does)."),
             B("<b>bsnes / ares / higan:</b> untested. <b>Black screen at start</b> means the emulator can't map 4 MB: use snes9x."),
             B("<b>FXPAK Pro (formerly SD2SNES):</b> untested; the only flash cart that might run it."),
             B("<b>Super EverDrive and other flash carts:</b> no Super FX support, so it won't run."),
             P("Troubleshooting", H2),
             B("<b>No records after reopening the emulator:</b> make sure your emulator saves cartridge (battery) RAM."),
             B("<b>Slow or stuttering:</b> the fighters are drawn at about 18-20 frames per second on accurate emulation, with full 60 Hz game logic; that is normal."),
             B("<b>No music:</b> check the volume in OPTIONS (it resets to default every time)."),
             ])

@page("Credits")
def credits(c, n):
    flow(c, [P("<b>Game design and direction:</b> Xenocide21", body),
             P("<b>Programming, art, sound and manual:</b> Claude (Claude Opus 5.5 and Claude Haiku 5.5, AI models made by Anthropic), working from Xenocide21's ideas.", body),
             P("<b>Prompts and design documents:</b> drafted by Xenocide21 with ChatGPT (GPT-6), an AI model made by OpenAI.", body),
             P("<b>Technical notes</b>", H2),
             B("Written in 65816 assembly (ca65 / ld65) for the SNES CPU, with the polygon renderer in <b>Super FX (GSU-2)</b> assembly."),
             B("The Super FX transforms and fills about 60-70 shaded polygons per fighter each frame into sprite tiles; the SNES CPU builds the next frame meanwhile."),
             B("Fighters, animations, moves and Fatalities are generated from plain Python data (tools/fighters.py). Sound is a custom SPC700 driver with synthesized samples and music."),
             B("Side-view stage on two tiled layers with per-line floor scrolling; blood and effects are sprites."),
             P("<b>Fonts:</b> Anton (SIL Open Font License 1.1) for this booklet's headings. The game's logo lettering is original.", small),
             P("Source code, build tools and this manual's source are all in the project repository.", small)])

@page("License")
def lic(c, n):
    txt = open(os.path.join(HERE, "LICENSE_TEXT.txt")).read().split("\n\n")
    st = ParagraphStyle("l", parent=small, fontSize=5.6, leading=6.9, spaceAfter=2.5)
    items = [P(t.replace("\n", " "), st) for t in txt]
    items.append(P("<i>Anton font: Copyright 2020 The Anton Project Authors, SIL Open Font License 1.1 (scripts.sil.org/OFL). The font is not covered by the MIT License above.</i>", st))
    flow(c, items)

@page()
def backcover(c, n):
    c.setFillColor(DARK); c.rect(0, 0, PW, PW, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#d81e1e")); c.setFont("Anton", 30); c.drawCentredString(PW / 2, PW * .60, "SAVAGE")
    c.drawCentredString(PW / 2, PW * .47, "DOMINION")
    c.setFillColor(colors.HexColor("#ffc0b0")); c.setFont("SB", 8); c.drawCentredString(PW / 2, PW * .40, "FOR THE SUPER FX CHIP")
    c.setFillColor(colors.HexColor("#d8c8c4")); c.setFont("S", 6.3)
    for i, t in enumerate(["(c) 2026 Xenocide21. MIT License. Free and open source. Not for sale.", "Made with Claude, an AI model made by Anthropic.",
                           "Not affiliated with or endorsed by Nintendo. SNES and Super Famicom are trademarks of their owners."]):
        c.drawCentredString(PW / 2, PW * .22 - i * 10, t)
    c.setStrokeColor(GOLD); c.setLineWidth(2); c.line(MG, PW * .32, PW - MG, PW * .32)

def build(path):
    c = canvas.Canvas(path, pagesize=(PW, PW)); c.setTitle("SAVAGE DOMINION - Game Manual"); c.setAuthor("Xenocide21"); c.setSubject("Instruction booklet for the SNES homebrew SAVAGE DOMINION")
    for n, (title, fn) in enumerate(pages, 1):
        if title: chrome(c, title, n)
        fn(c, n); c.showPage()
    c.save(); print("pages:", len(pages))

if __name__ == "__main__":
    build(os.path.join(HERE, "SAVAGE_DOMINION_manual.pdf"))

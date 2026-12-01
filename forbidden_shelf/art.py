"""Hand-drawn pixel art: the library facade, shelf props and the little figures.

Everything is drawn with code onto a Canvas, so it redraws sharp at any terminal size.
"""
from __future__ import annotations

import math
import random

from .pixels import (CREAM, INK, INK_SOFT, KHAKI, STAMP, SUNSET, SUNSET_LIGHT, VANILLA, WOOD,
                     WOOD_DARK, WOOD_DEEP, SPINES, Canvas, mix)

STONE = VANILLA
STONE_LIGHT = "#FBF3C8"
STONE_SHADE = SUNSET
STONE_DARK = KHAKI
GLOW = "#F6C76E"
GLOW_DEEP = "#E0A04E"
NIGHT = "#4A3B2C"


# ------------------------------------------------------------------ facade

def facade(c: Canvas, x0: int, y0: int, w: int, h: int, t: float = 0.0, seed: int = 7) -> None:
    """A front-on neoclassical library: pediment, columns, lit windows, an open door."""
    rnd = random.Random(seed)
    ground_y = y0 + h

    pw = int(w * 0.54) // 2 * 2           # portico width
    pw = max(30, min(pw, w))
    px = x0 + (w - pw) // 2
    wing_w = (w - pw) // 2
    small = h < 30
    steps_h = 2 if small else 6
    podium_y = ground_y - steps_h
    ped_h = max(4, min(int(pw * 0.17), int(h * 0.24)))
    cornice_h, frieze_h, arch_h = (2, 2, 1) if small else (2, 4, 2)
    top_y = y0 + ped_h
    ent_y = top_y
    col_top = ent_y + cornice_h + frieze_h + arch_h
    col_bot = podium_y - 2

    # wings
    if wing_w >= 10:
        wing_top = col_top + 2
        for side in (0, 1):
            wx = x0 if side == 0 else px + pw
            c.rect(wx, wing_top, wing_w, podium_y - wing_top, STONE)
            # balustrade on the roof
            c.hline(wx, wing_top - 3, wing_w, STONE_SHADE)
            for bx in range(wx + 1, wx + wing_w - 1, 3):
                c.vline(bx, wing_top - 2, 2, STONE_DARK)
            c.hline(wx, wing_top - 1, wing_w, STONE_LIGHT)
            c.hline(wx, wing_top, wing_w, STONE_DARK)
            c.hline(wx, wing_top + 1, wing_w, STONE_SHADE)
            # rusticated base course
            c.rect(wx, podium_y - 5, wing_w, 5, STONE_SHADE)
            for by in range(podium_y - 5, podium_y, 2):
                c.hline(wx, by, wing_w, STONE_DARK if by % 4 == 0 else STONE_SHADE)
            # windows
            win_w = 6 if wing_w >= 26 else 4
            gap = 4
            n = max(1, (wing_w - 4) // (win_w + gap))
            span = n * win_w + (n - 1) * gap
            sx = wx + (wing_w - span) // 2
            avail = (podium_y - 6) - (wing_top + 4)
            win_h = max(6, min(14, avail - 2))
            for i in range(n):
                window(c, sx + i * (win_w + gap), wing_top + 4, win_w, win_h, t, rnd.random())
            # side shadow where the wing meets the portico
            if side == 0:
                c.vline(wx + wing_w - 1, wing_top, podium_y - wing_top, STONE_DARK)
            else:
                c.vline(wx, wing_top, podium_y - wing_top, STONE_DARK)

    # pediment: a shaded tympanum under a raking cornice
    cx = px + pw // 2
    for i in range(ped_h):
        y = top_y - ped_h + i + 1
        half = max(1, int((i + 1) / ped_h * (pw // 2 + 2)))
        c.hline(cx - half, y, 2 * half, STONE_SHADE)
    x_left = px - 2
    run = cx - x_left
    for x in range(x_left, cx + 1):
        y = top_y + 1 - round((x - x_left) * ped_h / run)
        for mx in (x, 2 * cx - x - 1):
            c.set(mx, y - 1, STONE_DARK)
            c.set(mx, y, STONE_LIGHT)
            c.set(mx, y + 1, STONE_LIGHT)
    # tympanum emblem: an open book
    bx, by = px + pw // 2, top_y - ped_h // 2
    if ped_h >= 8:
        c.sprite(["CCCC.CCCC",
                  "CLLLCLLLC",
                  "CLLLCLLLC",
                  ".CCCCCCC."], bx - 4, by - 1, {"C": STONE_DARK, "L": STONE_LIGHT})
    # cornice, frieze, architrave
    c.rect(px - 2, ent_y, pw + 4, cornice_h, STONE_LIGHT)
    c.hline(px - 2, ent_y + cornice_h - 1, pw + 4, STONE_DARK)
    c.rect(px, ent_y + cornice_h, pw, frieze_h, STONE_SHADE)
    for dx in range(2, pw - 2, 6):     # triglyphs
        c.vline(px + dx, ent_y + cornice_h + 1, frieze_h - 2, STONE_DARK)
        c.vline(px + dx + 1, ent_y + cornice_h + 1, frieze_h - 2, STONE_DARK)
    c.rect(px, ent_y + cornice_h + frieze_h, pw, arch_h, STONE)
    c.hline(px, col_top - 1, pw, STONE_DARK)

    # back wall of the portico, in shade
    c.rect(px + 1, col_top, pw - 2, col_bot - col_top, mix(STONE_SHADE, STONE_DARK, 0.25))

    # columns
    n_cols = 6 if pw >= 48 else 4
    cw = max(3, min(6, pw // (n_cols * 3)))
    inner = pw - 4
    step = (inner - cw) / (n_cols - 1)
    col_xs = [px + 2 + round(i * step) for i in range(n_cols)]

    # door between the middle columns, windows in the other bays
    mid = n_cols // 2
    for i in range(n_cols - 1):
        bay_l, bay_r = col_xs[i] + cw, col_xs[i + 1]
        bw = bay_r - bay_l
        if i == mid - 1:
            door(c, bay_l + 1, col_top + 3, bw - 2, col_bot - col_top - 3, t)
        elif bw >= 5:
            ww = max(3, bw - 4)
            window(c, bay_l + (bw - ww) // 2, col_top + 4, ww,
                   max(6, (col_bot - col_top) // 2 + 2), t, rnd.random())
    for cx in col_xs:
        column(c, cx, col_top, cw, col_bot - col_top)

    # banners on the outer bays
    if pw >= 56:
        for i in (0, n_cols - 2):
            bay_l, bay_r = col_xs[i] + cw, col_xs[i + 1]
            banner(c, (bay_l + bay_r) // 2 - 2, col_top + 1, 5, min(14, (col_bot - col_top) - 4))

    # podium and steps
    c.rect(px - 2, col_bot, pw + 4, 2, STONE_LIGHT)
    c.hline(px - 2, col_bot + 1, pw + 4, STONE_DARK)
    for s in range(3):
        sw = pw + 4 + (s + 1) * 6
        sy = podium_y + s * 2
        c.rect(px + pw // 2 - sw // 2, sy, sw, 2, STONE_LIGHT if s % 2 == 0 else STONE)
        c.hline(px + pw // 2 - sw // 2, sy + 1, sw, STONE_SHADE)


def column(c: Canvas, x: int, y: int, w: int, h: int) -> None:
    c.rect(x - 1, y, w + 2, 2, STONE_LIGHT)              # capital
    c.hline(x - 1, y + 1, w + 2, STONE_DARK)
    c.rect(x, y + 2, w, h - 4, STONE)                    # shaft
    c.vline(x, y + 2, h - 4, STONE_LIGHT)
    for fx in range(x + 2, x + w - 1, 2):                # fluting
        c.vline(fx, y + 3, h - 6, STONE_SHADE)
    c.vline(x + w - 1, y + 2, h - 4, STONE_DARK)
    c.rect(x - 1, y + h - 2, w + 2, 2, STONE_LIGHT)      # base
    c.hline(x - 1, y + h - 1, w + 2, STONE_SHADE)


def window(c: Canvas, x: int, y: int, w: int, h: int, t: float, phase: float) -> None:
    """An arched window, lit from inside; the light breathes a little like candlelight."""
    flick = 0.5 + 0.5 * math.sin(t * 2.3 + phase * 6.28)
    lit = mix(GLOW, GLOW_DEEP, 0.15 + 0.25 * flick)
    c.rect(x - 1, y - 1, w + 2, h + 2, STONE_DARK)        # frame
    c.rect(x, y, w, h, lit)
    c.set(x, y, STONE_DARK)
    c.set(x + w - 1, y, STONE_DARK)
    # shelves seen through the glass
    for sy in range(y + 3, y + h - 1, 3):
        c.hline(x, sy, w, WOOD_DARK)
        for sx in range(x, x + w):
            if (sx * 7 + sy * 3) % 5 and sy - 1 > y:
                c.set(sx, sy - 1, SPINES[(sx * 3 + sy) % len(SPINES)])
    c.vline(x + w // 2, y, h, STONE_DARK)                 # mullion
    c.hline(x - 2, y + h + 1, w + 4, STONE_LIGHT)         # sill
    c.hline(x - 2, y + h + 2, w + 4, STONE_DARK)


def door(c: Canvas, x: int, y: int, w: int, h: int, t: float) -> None:
    """The open front door, with the library glowing inside."""
    c.rect(x - 1, y - 1, w + 2, h + 1, STONE_DARK)
    for yy in range(h):
        k = yy / max(1, h - 1)
        c.hline(x, y + yy, w, mix(NIGHT, GLOW_DEEP, 0.15 + 0.55 * k))
    # arched top
    c.set(x, y, STONE_DARK); c.set(x + w - 1, y, STONE_DARK)
    c.set(x + 1, y, STONE_DARK); c.set(x + w - 2, y, STONE_DARK)
    c.set(x, y + 1, STONE_DARK); c.set(x + w - 1, y + 1, STONE_DARK)
    # a bookcase deep inside
    for sy in range(y + 4, y + h - 3, 4):
        c.hline(x + 1, sy, w - 2, WOOD_DEEP)
        for sx in range(x + 1, x + w - 1):
            if (sx + sy) % 4:
                c.vline(sx, sy - 3, 3, mix(SPINES[(sx * 5 + sy) % len(SPINES)], NIGHT, 0.35))
    # warm light spilling onto the floor
    flick = 0.5 + 0.5 * math.sin(t * 1.7)
    c.hline(x, y + h - 1, w, mix(GLOW, GLOW_DEEP, flick * 0.4))


def banner(c: Canvas, x: int, y: int, w: int, h: int) -> None:
    c.hline(x - 1, y, w + 2, WOOD_DARK)
    c.rect(x, y + 1, w, h, STAMP)
    c.vline(x + w - 1, y + 1, h, mix(STAMP, INK, 0.3))
    # notched tail
    c.set(x + w // 2, y + h, CREAM)
    c.set(x + w // 2, y + h - 1, mix(STAMP, INK, 0.3))
    # a little book emblem
    my = y + 3
    c.sprite(["CCC", "...", "CCC"], x + w // 2 - 1, my, {"C": CREAM})


# ------------------------------------------------------------------ sky and dust

class Dust:
    """Drifting, twinkling motes over the background."""

    def __init__(self, w: int, h: int, n: int, seed: int = 3):
        self.rnd = random.Random(seed)
        self.w, self.h = w, h
        self.motes = [[self.rnd.uniform(0, w), self.rnd.uniform(0, h),
                       self.rnd.uniform(-0.25, 0.25), self.rnd.uniform(-0.35, -0.05),
                       self.rnd.uniform(0, 6.28)] for _ in range(n)]

    def step(self, dt: float) -> None:
        for m in self.motes:
            m[0] = (m[0] + m[2] * dt * 10) % self.w
            m[1] = (m[1] + m[3] * dt * 10) % self.h
            m[4] += dt * 3

    def draw(self, c: Canvas, mask=None) -> list[int]:
        """Draw onto c; returns the pixel rows touched."""
        rows = []
        for x, y, _, _, ph in self.motes:
            xi, yi = int(x), int(y)
            if mask and not mask(xi, yi):
                continue
            s = math.sin(ph)
            if s < -0.2:
                continue          # resting: invisible for a moment, so they blink
            col = SUNSET if s < 0.4 else (KHAKI if s < 0.85 else GLOW_DEEP)
            c.set(xi, yi, col)
            rows.append(yi)
        return rows


def sky(c: Canvas, rnd: random.Random) -> None:
    """Cream sky with a little paper grain."""
    for y in range(c.h):
        row = c.px[y]
        for x in range(c.w):
            r = rnd.random()
            row[x] = CREAM if r > 0.02 else (VANILLA if r > 0.005 else SUNSET_LIGHT)


def ground(c: Canvas, y: int) -> None:
    c.rect(0, y, c.w, c.h - y, SUNSET_LIGHT)
    for yy in range(y, c.h):
        for xx in range(c.w):
            if (xx + yy) % 2 == 0 and (xx * 13 + yy * 7) % 11 < 3:
                c.set(xx, yy, SUNSET)
    c.hline(0, y, c.w, SUNSET)


# ------------------------------------------------------------------ props for the shelves

PROFESSOR = [
    "..KKKKK..",
    ".KKKKKKK.",
    ".KSSSSSK.",
    ".gwgSgwg.",
    ".SSSSSSS.",
    "..SSmSS..",
    "...SSS...",
    ".HHHHHHH.",
    "HHLLLLLHH",
    "HHLLaLLHH",
    "HHHHHHHHH",
    ".HHH.HHH.",
    ".PP...PP.",
]
PROFESSOR_PAL = {"K": "#1E1A17", "S": "#E9C29B", "g": "#1E1A17", "w": "#DDE7EA",
                 "m": "#B5715A", "H": "#8C8C8C", "L": "#C9CED1", "a": "#7D8589", "P": "#2B2D33"}

GLOBE = [
    "...WWW...",
    "..WOOGO..",
    ".WOGGOOO.",
    "WOOGGGOOW",
    "WOOOGOOOW",
    "WGOOOOGGW",
    ".WOOOGGO.",
    "..WOOOO..",
    "...WWW...",
    "....W....",
    "...BBB...",
]
GLOBE_PAL = {"W": WOOD_DARK, "O": "#4F6E7A", "G": "#83945E", "B": WOOD_DEEP}

CANDLE = [
    "..f..",
    ".fFf.",
    "..F..",
    "..k..",
    ".CCC.",
    ".CCC.",
    ".CCC.",
    ".CCC.",
    "hhhhh",
]

PLANT = [
    "..g.g..",
    ".gGgGg.",
    "gGgGgGg",
    ".gGgGg.",
    "..gGg..",
    "...g...",
    ".ppppp.",
    ".PPPPP.",
    "..PPP..",
    "..PPP..",
]
PLANT_PAL = {"g": "#46603F", "G": "#83945E", "p": "#C77B5A", "P": "#A65E40"}

CAT = [
    "K...K.....",
    "KK.KK.....",
    "KwKwK.....",
    "KKKKKKKKK.",
    ".KKKKKKKKK",
    ".KKKKKKKKK",
    "..KK..KK.K",
]
CAT_PAL = {"K": "#3B2F23", "w": GLOW}

HOURGLASS = [
    "WWWWW",
    ".sss.",
    "..s..",
    "..g..",
    ".gsg.",
    ".ggg.",
    "WWWWW",
]
HOURGLASS_PAL = {"W": WOOD_DARK, "s": SUNSET_LIGHT, "g": GLOW_DEEP}

TYPEWRITER = [
    "...PPPPP...",
    "...PlllP...",
    ".BBBBBBBBB.",
    "BkBkBkBkBkB",
    "BBkBkBkBkBB",
    "BBBBBBBBBBB",
    ".D.......D.",
]
TYPEWRITER_PAL = {"P": CREAM, "l": KHAKI, "B": "#46603F", "k": CREAM, "D": INK}

CAMERA = [
    "..FF.....",
    ".BBBBBBB.",
    "BBBLLLBBB",
    "BBLGGGLBB",
    "BBLGwGLBB",
    "BBBLLLBBB",
    ".BBBBBBB.",
]
CAMERA_PAL = {"B": INK, "F": "#C9CED1", "L": "#8C8C8C", "G": "#3E5C63", "w": "#DDE7EA"}

MICROPHONE = [
    "..MMM..",
    ".MgMgM.",
    ".MMMMM.",
    ".MgMgM.",
    "..MMM..",
    "...S...",
    "...S...",
    "..SSS..",
    ".BBBBB.",
]
MICROPHONE_PAL = {"M": "#C9CED1", "g": "#7D8589", "S": "#7D8589", "B": INK}

POTION = [
    "..c..",
    ".ggg.",
    "..g..",
    ".ggg.",
    "gGGsg",
    "gGGGg",
    "gGGGg",
    ".ggg.",
]
POTION_PAL = {"c": WOOD, "g": "#5B4463", "G": "#9C6FA8", "s": "#E6D3EC"}

CRYSTAL_BALL = [
    "..ggg..",
    ".gGGsg.",
    "gGGGGsg",
    "gGGGGGg",
    ".gGGGg.",
    "..WWW..",
    ".WWWWW.",
]
CRYSTAL_BALL_PAL = {"g": "#3E5C63", "G": "#7FA8B0", "s": "#DDE7EA", "W": WOOD_DARK}

TEAPOT = [
    "....k....",
    "...TTT...",
    "..TTTTT.s",
    "hTTtTTTTs",
    "h.TTTTTs.",
    "..TTTTT..",
    "...ddd...",
]
TEAPOT_PAL = {"k": INK, "T": "#3E5C63", "t": "#7FA8B0", "s": "#3E5C63", "h": "#3E5C63",
              "d": "#2F3E55"}

MAGNIFIER = [
    ".RRRR...",
    "RsggGR..",
    "RsgggR..",
    "RgggGR..",
    ".RRRRH..",
    ".....HH.",
    "......HH",
]
MAGNIFIER_PAL = {"R": "#C8963E", "g": "#BFD4D6", "s": "#FFFFFF", "G": "#9FB8BA", "H": WOOD_DEEP}

FRAME = [
    "FFFFFFF",
    "FbbbbbF",
    "FbhhhbF",
    "FbfffbF",
    "FbfffbF",
    "FbSSSbF",
    "FFFFFFF",
    ".F...F.",
]
FRAME_PAL = {"F": "#C8963E", "b": "#3E5C63", "h": INK, "f": "#E9C29B", "S": STAMP}

INKWELL = [
    "....QQ",
    "...QQQ",
    "...QQ.",
    "..QQ..",
    "..Q...",
    ".IQII.",
    "IIIIII",
    "IiIIII",
    ".IIII.",
]
INKWELL_PAL = {"Q": CREAM, "I": INK, "i": "#2F3E55"}

CLOCK = [
    "..WWW..",
    ".WcccW.",
    "WcckccW",
    "WcckkcW",
    "WcccccW",
    ".WcccW.",
    "WWWWWWW",
    "W.....W",
]
CLOCK_PAL = {"W": WOOD_DARK, "c": CREAM, "k": INK}

MASKS = [
    ".CCC...TTT.",
    "CeCeC.TeTeT",
    "CCCCC.TTTTT",
    "CmCmC.TTmTT",
    "CCmCC.TmTmT",
    ".CCC...TTT.",
    "..C.....T..",
]
MASKS_PAL = {"C": "#C8963E", "T": "#3E5C63", "e": INK, "m": INK}

ROSE = [
    ".rr..",
    "rRrr.",
    ".rr..",
    "..g.l",
    "..gl.",
    ".lg..",
    "..g..",
    ".VVV.",
    "VVVVV",
    ".VVV.",
]
ROSE_PAL = {"r": STAMP, "R": "#C9604B", "g": "#46603F", "l": "#83945E", "V": "#3E5C63"}

LANTERN = [
    "..k..",
    ".kkk.",
    "KKKKK",
    "KgGgK",
    "KGfGK",
    "KgGgK",
    "KKKKK",
    ".KKK.",
]

BELL = [
    "...k...",
    "..BBB..",
    ".BBbBB.",
    ".BBbBB.",
    ".BBBBB.",
    "BBBBBBB",
    "...k...",
]
BELL_PAL = {"B": "#C8963E", "b": "#F6C76E", "k": WOOD_DEEP}

FLAG = [
    "pFFFFF",
    "pFfFFF",
    "pFFFFF",
    "p.....",
    "p.....",
    "p.....",
    "p.....",
    "BBB...",
]
FLAG_PAL = {"p": WOOD_DEEP, "F": STAMP, "f": CREAM, "B": WOOD_DARK}

SCALES = [
    "....o....",
    "ooooooooo",
    "o...o...o",
    "o...o...o",
    "PPP.o.PPP",
    "....o....",
    "....o....",
    "..ooooo..",
]
SCALES_PAL = {"o": "#C8963E", "P": GLOW_DEEP}

RADIO = [
    "......a..",
    ".....a...",
    "WWWWWWWWW",
    "WgggWkkkW",
    "WgggWkokW",
    "WgggWkkkW",
    "WWWWWWWWW",
]
RADIO_PAL = {"W": "#B0603A", "g": "#8A6A43", "k": CREAM, "o": INK, "a": "#7D8589"}

NEWSPAPER = [
    "NNNNNNNNN",
    "NkkkkkNlN",
    "NlllllNlN",
    "NlllllNlN",
    "NkkkNNNlN",
    "NNNNNNNNN",
]
NEWSPAPER_PAL = {"N": CREAM, "k": INK, "l": KHAKI}

LAMP = [
    "....F....",
    "...GGG...",
    "H.GGGGG.S",
    "HGGgGGGSS",
    ".GGGGGGS.",
    "..GGGGG..",
    "...ddd...",
]
LAMP_PAL = {"G": "#C8963E", "g": GLOW, "H": "#C8963E", "S": "#C8963E", "F": "#E6D3EC",
            "d": WOOD_DARK}

ROCKET = [
    "..R..",
    ".RRR.",
    ".WWW.",
    ".WbW.",
    ".WWW.",
    ".WWW.",
    "RWWWR",
    "R.f.R",
    "..F..",
]
ROCKET_PAL = {"R": STAMP, "W": "#DDE7EA", "b": "#3E5C63", "f": GLOW, "F": GLOW_DEEP}

MUSHROOM = [
    "..RRR..",
    ".RwRRR.",
    "RRRRwRR",
    "RwRRRRR",
    "..sss..",
    "..sss..",
    ".sssss.",
]
MUSHROOM_PAL = {"R": STAMP, "w": CREAM, "s": SUNSET_LIGHT}

TELESCOPE = [
    ".......BB",
    ".....TTTB",
    "...TTTT..",
    ".TTTT....",
    "EE.l.....",
    "...l.....",
    "..l.l....",
    ".l...l...",
]
TELESCOPE_PAL = {"T": "#C8963E", "B": INK, "E": INK, "l": WOOD_DEEP}

ABACUS = [
    "WWWWWWWW",
    "WrrlllrW",
    "WlbblllW",
    "WllgglgW",
    "WylllyyW",
    "WWWWWWWW",
    "W......W",
]
ABACUS_PAL = {"W": WOOD_DARK, "l": KHAKI, "r": STAMP, "b": "#3E5C63", "g": "#46603F",
              "y": "#C8963E"}

LETTER = [
    "EEEEEEEEE",
    "EeEEEEEeE",
    "EEeEEEeEE",
    "EEEeSeEEE",
    "EEEESEEEE",
    "EEEEEEEEE",
]
LETTER_PAL = {"E": CREAM, "e": KHAKI, "S": STAMP}

MEDAL = [
    "rr...bb",
    ".rr.bb.",
    "..rbb..",
    "...o...",
    "..ooo..",
    ".ooGoo.",
    ".oGGGo.",
    ".ooGoo.",
    "..ooo..",
]
MEDAL_PAL = {"r": STAMP, "b": "#2F3E55", "o": "#C8963E", "G": GLOW}

LYRE = [
    "G.....G",
    "GG...GG",
    ".G...G.",
    ".GsssG.",
    ".GsssG.",
    ".GsssG.",
    "..GsG..",
    "..GGG..",
    ".BBBBB.",
]
LYRE_PAL = {"G": "#C8963E", "s": KHAKI, "B": WOOD_DARK}

DOVE = [
    "..WW.....",
    ".WkWW....",
    "oWWWWW...",
    "..WWWWWWW",
    "...WWWWW.",
    "....l.l..",
]
DOVE_PAL = {"W": CREAM, "k": INK, "o": GLOW_DEEP, "l": "#C9604B"}

APPLE = [
    "..sl.",
    ".RRR.",
    "RRwRR",
    "RRRRR",
    "RRRRR",
    ".RRR.",
]
APPLE_PAL = {"s": WOOD_DEEP, "l": "#83945E", "R": STAMP, "w": "#C9604B"}

SNOW_GLOBE = [
    "..ggg..",
    ".gwgwg.",
    "gwgTgwg",
    "ggTTTgg",
    ".gTTTg.",
    "..ggg..",
    ".WWWWW.",
    "WWWWWWW",
]
SNOW_GLOBE_PAL = {"g": "#BFD4D6", "w": "#FFFFFF", "T": "#46603F", "W": WOOD_DARK}

WREATH = [
    "..GGGGG..",
    ".GgGGGgG.",
    "GG.....GG",
    "Gr.....rG",
    "GG.....GG",
    ".GgGGGgG.",
    "..GGrGG..",
    "...rrr...",
    "..r...r..",
]
WREATH_PAL = {"G": "#46603F", "g": "#83945E", "r": STAMP}

MEGAPHONE = [
    ".......M",
    ".....MMM",
    "HHMMMMMM",
    "HHMMMMMM",
    ".h...MMM",
    ".h.....M",
]
MEGAPHONE_PAL = {"M": STAMP, "H": INK, "h": INK}

PADLOCK = [
    "..sss..",
    ".s...s.",
    ".s...s.",
    "LLLLLLL",
    "LLLkLLL",
    "LLLkLLL",
    "LLLLLLL",
]
PADLOCK_PAL = {"s": "#8C8C8C", "L": "#C8963E", "k": INK}

PROPS = {
    # name: (sprite, palette)
    "radio": (RADIO, RADIO_PAL),
    "newspaper": (NEWSPAPER, NEWSPAPER_PAL),
    "lamp": (LAMP, LAMP_PAL),
    "rocket": (ROCKET, ROCKET_PAL),
    "mushroom": (MUSHROOM, MUSHROOM_PAL),
    "telescope": (TELESCOPE, TELESCOPE_PAL),
    "abacus": (ABACUS, ABACUS_PAL),
    "letter": (LETTER, LETTER_PAL),
    "medal": (MEDAL, MEDAL_PAL),
    "lyre": (LYRE, LYRE_PAL),
    "dove": (DOVE, DOVE_PAL),
    "apple": (APPLE, APPLE_PAL),
    "snow globe": (SNOW_GLOBE, SNOW_GLOBE_PAL),
    "wreath": (WREATH, WREATH_PAL),
    "megaphone": (MEGAPHONE, MEGAPHONE_PAL),
    "padlock": (PADLOCK, PADLOCK_PAL),
    "globe": (GLOBE, GLOBE_PAL),
    "plant": (PLANT, PLANT_PAL),
    "cat": (CAT, CAT_PAL),
    "hourglass": (HOURGLASS, HOURGLASS_PAL),
    "typewriter": (TYPEWRITER, TYPEWRITER_PAL),
    "camera": (CAMERA, CAMERA_PAL),
    "microphone": (MICROPHONE, MICROPHONE_PAL),
    "potion": (POTION, POTION_PAL),
    "crystal ball": (CRYSTAL_BALL, CRYSTAL_BALL_PAL),
    "teapot": (TEAPOT, TEAPOT_PAL),
    "magnifier": (MAGNIFIER, MAGNIFIER_PAL),
    "frame": (FRAME, FRAME_PAL),
    "inkwell": (INKWELL, INKWELL_PAL),
    "clock": (CLOCK, CLOCK_PAL),
    "masks": (MASKS, MASKS_PAL),
    "rose": (ROSE, ROSE_PAL),
    "bell": (BELL, BELL_PAL),
    "flag": (FLAG, FLAG_PAL),
    "scales": (SCALES, SCALES_PAL),
}

# Which ornaments turn up in which section of the library. Each one appears once in the
# whole bookcase, so no ornament is in two sections' lists.
SECTION_PROPS = {
    "Journalism": ["typewriter", "camera", "microphone", "radio", "newspaper"],
    "Fiction": ["crystal ball", "potion", "teapot", "lamp", "rocket", "mushroom", "cat"],
    "Nonfiction": ["magnifier", "telescope", "globe", "abacus", "hourglass"],
    "Lives and memoirs": ["frame", "letter", "clock", "medal", "inkwell"],
    "Poetry and drama": ["masks", "lyre", "rose"],
    "Religion": ["lantern", "bell", "dove"],
    "Other books": ["plant", "apple", "snow globe", "stack"],
    "Memorials": ["candle", "wreath"],
    "Press freedom reports": ["scales", "flag", "megaphone", "padlock"],
}


def prop_size(kind: str) -> tuple[int, int]:
    """(width, height) in pixels."""
    if kind == "candle":
        return len(CANDLE[0]), len(CANDLE)
    if kind == "lantern":
        return len(LANTERN[0]), len(LANTERN)
    if kind == "stack":
        return 9, 6
    sprite, _ = PROPS[kind]
    return len(sprite[0]), len(sprite)


def lantern(c: Canvas, x: int, y: int, t: float) -> None:
    flick = math.sin(t * 7) > 0
    pal = {"k": INK, "K": INK, "g": GLOW_DEEP, "G": GLOW if flick else GLOW_DEEP,
           "f": "#FFF2B8" if flick else GLOW}
    c.sprite(LANTERN, x, y, pal)


def candle(c: Canvas, x: int, y: int, t: float) -> None:
    flame = GLOW if math.sin(t * 9) > 0 else GLOW_DEEP
    pal = {"f": flame, "F": "#FFF2B8" if math.sin(t * 13) > -0.3 else GLOW, "k": INK,
           "C": CREAM, "h": WOOD_DARK}
    c.sprite(CANDLE, x, y, pal)


def book_stack(c: Canvas, x: int, y_bottom: int, w: int, n: int, seed: int) -> int:
    """Books lying flat; returns the y of the top of the stack."""
    rnd = random.Random(seed)
    y = y_bottom
    for i in range(n):
        bw = w - rnd.randint(0, 3)
        bx = x + rnd.randint(0, w - bw)
        col = SPINES[rnd.randrange(len(SPINES))]
        c.rect(bx, y - 2, bw, 2, col)
        c.hline(bx, y - 2, bw, mix(col, CREAM, 0.3))
        c.vline(bx + 1, y - 2, 2, mix(col, CREAM, 0.5))
        y -= 2
    return y

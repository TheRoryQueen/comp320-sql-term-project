"""Pixel art in the terminal.

Each character cell shows two pixels stacked: the upper half block "▀" painted in the top
pixel's colour over a background of the bottom pixel's colour. A Canvas is a grid of colours
that turns into Textual Strips, one per terminal row.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from rich.color import Color
from rich.segment import Segment
from rich.style import Style
from textual.strip import Strip

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

# The palette: the cream set from the brief, plus one ink and one stamp red so text reads.
CREAM = "#FFFDD0"
VANILLA = "#F3E5AB"
SUNSET_LIGHT = "#F2D5AA"
SUNSET = "#F2D09D"
KHAKI = "#9D9679"
INK = "#3B2F23"
INK_SOFT = "#6E604C"
STAMP = "#A8402F"
WOOD = "#B9935F"
WOOD_DARK = "#8A6A43"
WOOD_DEEP = "#5E4630"

# Book spines: muted colours that sit on cream (no violet).
SPINES = ["#A8402F", "#6B7045", "#3E5C63", "#C8963E", "#B0603A", "#2F3E55", "#46603F",
          "#7A2E2E", "#9C7B4F", "#5B4A3A", "#83945E", "#C77B5A", "#4F6E7A", "#D2B062"]


@lru_cache(maxsize=4096)
def color(hex_: str) -> Color:
    return Color.parse(hex_)


@lru_cache(maxsize=8192)
def pair_style(top: str, bottom: str) -> Style:
    return Style(color=color(top), bgcolor=color(bottom))


@lru_cache(maxsize=1024)
def bg_style(c: str) -> Style:
    return Style(bgcolor=color(c))


def mix(a: str, b: str, t: float) -> str:
    """Blend two hex colours, t=0 gives a, t=1 gives b."""
    a, b = a.lstrip("#"), b.lstrip("#")
    out = []
    for i in (0, 2, 4):
        x, y = int(a[i:i + 2], 16), int(b[i:i + 2], 16)
        out.append(round(x + (y - x) * t))
    return "#%02X%02X%02X" % tuple(out)


class Canvas:
    def __init__(self, width: int, height: int, fill: str = CREAM):
        self.w = max(1, width)
        self.h = max(2, height + (height % 2))
        self.px = [[fill] * self.w for _ in range(self.h)]

    # drawing
    def set(self, x: int, y: int, c: str | None) -> None:
        if c and 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = c

    def get(self, x: int, y: int) -> str:
        return self.px[y][x]

    def rect(self, x: int, y: int, w: int, h: int, c: str) -> None:
        for yy in range(max(0, y), min(self.h, y + h)):
            row = self.px[yy]
            for xx in range(max(0, x), min(self.w, x + w)):
                row[xx] = c

    def hline(self, x: int, y: int, w: int, c: str) -> None:
        self.rect(x, y, w, 1, c)

    def vline(self, x: int, y: int, h: int, c: str) -> None:
        self.rect(x, y, 1, h, c)

    def dither(self, x: int, y: int, w: int, h: int, a: str, b: str) -> None:
        """A checkerboard of two colours, the classic pixel-art blend."""
        for yy in range(max(0, y), min(self.h, y + h)):
            for xx in range(max(0, x), min(self.w, x + w)):
                self.px[yy][xx] = a if (xx + yy) % 2 else b

    def sprite(self, rows: list[str], x: int, y: int, palette: dict[str, str]) -> None:
        """Draw a sprite written as strings; '.' and ' ' are transparent."""
        for dy, line in enumerate(rows):
            for dx, ch in enumerate(line):
                if ch not in ". ":
                    self.set(x + dx, y + dy, palette.get(ch))

    def text(self, font: "BitmapFont", s: str, x: int, y: int, c: str, scale: int = 1,
             shadow: str | None = None, limit: int | None = None) -> int:
        """Draw text in a bitmap font; returns the width drawn. `limit` reveals only n letters."""
        cx = x
        for i, ch in enumerate(s):
            if limit is not None and i >= limit:
                break
            glyph = font.glyph(ch)
            for gy, bits in enumerate(glyph):
                for gx, on in enumerate(bits):
                    if on:
                        for sy in range(scale):
                            for sx in range(scale):
                                px, py = cx + gx * scale + sx, y + gy * scale + sy
                                if shadow:
                                    self.set(px + scale, py + scale, shadow)
                                self.set(px, py, c)
            cx += font.width * scale
        # shadows can overdraw earlier letters, so draw the faces again on top
        if shadow:
            cx = x
            for i, ch in enumerate(s):
                if limit is not None and i >= limit:
                    break
                for gy, bits in enumerate(font.glyph(ch)):
                    for gx, on in enumerate(bits):
                        if on:
                            for sy in range(scale):
                                for sx in range(scale):
                                    self.set(cx + gx * scale + sx, y + gy * scale + sy, c)
                cx += font.width * scale
        return cx - x

    # output
    def row_strip(self, row: int) -> Strip:
        """Terminal row `row` (pixel rows 2*row and 2*row+1) as a Strip."""
        top = self.px[2 * row] if 2 * row < self.h else self.px[-1]
        bot = self.px[2 * row + 1] if 2 * row + 1 < self.h else top
        segments = []
        run_style, run_text = None, []
        for t, b in zip(top, bot):
            if t == b:
                style, ch = bg_style(t), " "
            else:
                style, ch = pair_style(t, b), "▀"
            if style is run_style:
                run_text.append(ch)
            else:
                if run_text:
                    segments.append(Segment("".join(run_text), run_style))
                run_style, run_text = style, [ch]
        if run_text:
            segments.append(Segment("".join(run_text), run_style))
        return Strip(segments, self.w)

    def strips(self) -> list[Strip]:
        return [self.row_strip(r) for r in range(self.h // 2)]


class BitmapFont:
    """A tiny reader for BDF bitmap fonts (we ship Spleen, BSD licence)."""

    def __init__(self, path: Path):
        self.glyphs: dict[int, list[list[bool]]] = {}
        self.width, self.height = 8, 16
        code, bits, width = None, None, 8
        for line in path.read_text(encoding="latin-1").splitlines():
            if line.startswith("FONTBOUNDINGBOX"):
                _, w, h, *_ = line.split()
                self.width, self.height = int(w), int(h)
            elif line.startswith("ENCODING"):
                code = int(line.split()[1])
            elif line.startswith("BBX"):
                width = int(line.split()[1])
            elif line == "BITMAP":
                bits = []
            elif line == "ENDCHAR":
                if code is not None and bits is not None:
                    self.glyphs[code] = bits
                code, bits = None, None
            elif bits is not None:
                n = int(line, 16)
                nbits = len(line) * 4
                bits.append([bool(n >> (nbits - 1 - i) & 1) for i in range(width)])

    def glyph(self, ch: str) -> list[list[bool]]:
        return self.glyphs.get(ord(ch)) or self.glyphs.get(ord("?"), [])

    def measure(self, s: str, scale: int = 1) -> int:
        return len(s) * self.width * scale


@lru_cache(maxsize=4)
def font(name: str = "spleen-8x16") -> BitmapFont:
    return BitmapFont(FONT_DIR / f"{name}.bdf")

"""The drip wipe between screens.

Caramel pixels drip down over the old screen until it is covered, then drain away
downwards to show the new one (after the melt transition in Inspo/4.mov). The old and new
screens are captured as rendered rows, so the drip really runs over what you were looking at.
"""
from __future__ import annotations

import random
import time

from rich.segment import Segment
from rich.style import Style
from textual.screen import Screen
from textual.strip import Strip
from textual.widget import Widget

from .pixels import color

DRIP = "#E0A04E"
DRIP_LIGHT = "#F6C76E"
DRIP_DARK = "#B9783A"
COVER_S = 0.42
REVEAL_S = 0.42


def capture(screen: Screen, size) -> list[Strip] | None:
    """The screen as it looks right now, as one Strip per row."""
    try:
        screen._compositor.reflow(screen, size)
        return screen._compositor.render_strips(size)
    except Exception:
        return None


def explode(strips: list[Strip], width: int, height: int) -> list[list[tuple[str, Style]]]:
    """Split strips into single cells, so they can be mixed with the drip cell by cell."""
    blank = Style(bgcolor=color("#FFFDD0"))
    rows = []
    for y in range(height):
        cells: list[tuple[str, Style]] = []
        if y < len(strips):
            for seg in strips[y]:
                style = seg.style or blank
                for ch in seg.text:
                    cells.append((ch, style))
        cells = cells[:width] + [(" ", blank)] * (width - len(cells))
        rows.append(cells)
    return rows


def _ease(p: float) -> float:
    return p * p * (3 - 2 * p)


class DripCanvas(Widget):
    DEFAULT_CSS = "DripCanvas { width: 100%; height: 100%; }"

    def __init__(self, old: list[Strip], on_covered):
        super().__init__()
        self.old_strips = old
        self.on_covered = on_covered
        self.phase = "cover"
        self.start = time.monotonic()
        self.old = None
        self.new = None
        self.rnd = random.Random()

    def on_mount(self) -> None:
        w, h = self.app.size
        self.w, self.h = w, h
        self.old = explode(self.old_strips, w, h)
        # chunky columns, two cells wide, each with its own lag so the edge drips
        self.lag = []
        lag = 0.0
        for x in range(0, w, 2):
            lag = max(0.0, min(0.55, lag + self.rnd.uniform(-0.18, 0.18)))
            self.lag += [lag, lag]
        self.set_interval(1 / 40, self.refresh)

    def _depth(self, x: int, p: float) -> float:
        """How far down (in half-rows) the drip has reached in column x."""
        total = self.h * 2
        return _ease(max(0.0, min(1.0, p * 1.55 - self.lag[x]))) * (total + 2)

    def render_line(self, y: int) -> Strip:
        if self.old is None:
            return Strip.blank(self.size.width)
        now = time.monotonic()
        r = 0.0
        if self.phase == "cover":
            p = (now - self.start) / COVER_S
            if p >= 1.0:
                self.phase = "covered"
                self.call_later(self._covered)
        elif self.phase == "reveal":
            p = (now - self.reveal_start) / REVEAL_S
            if p >= 1.0:
                self.phase = "done"
                self.app.call_later(self._finish)
        else:
            p = 1.0
        segs: list[Segment] = []
        drip = Style(bgcolor=color(DRIP))
        src = self.new if self.phase in ("reveal", "done") and self.new else self.old
        for x in range(self.w):
            d = self._depth(x, min(p, 1.0)) if self.phase in ("cover",) else None
            top, bot = 2 * y, 2 * y + 1
            if self.phase in ("covered",) or (self.phase in ("reveal", "done") and not self.new):
                c_top = c_bot = True
            elif self.phase == "cover":
                c_top, c_bot = top < d, bot < d
            else:
                # drain downwards: the top of the screen clears first
                r = self._depth(x, min(p, 1.0))
                c_top, c_bot = top >= r, bot >= r
            ch, st = src[y][x]
            if c_top and c_bot:
                edge = (self.phase == "cover" and bot + 2 >= d) or (
                    self.phase == "reveal" and top <= r + 1)
                if edge:
                    segs.append(Segment("▀", Style(color=color(DRIP_LIGHT if (x + y) % 2 else DRIP),
                                                   bgcolor=color(DRIP))))
                else:
                    segs.append(Segment(" ", drip))
            elif c_top:
                segs.append(Segment("▀", Style(color=color(DRIP), bgcolor=st.bgcolor)))
            elif c_bot:
                segs.append(Segment("▄", Style(color=color(DRIP_DARK), bgcolor=st.bgcolor)))
            else:
                segs.append(Segment(ch, st))
        return Strip(segs, self.w).simplify()

    def _finish(self) -> None:
        """Runs on the app's queue: a widget can't await its own screen's removal."""
        if self.app.screen is self.screen:
            self.app.pop_screen()

    def _covered(self) -> None:
        self.on_covered()
        self.call_after_refresh(self._grab_new)

    def _grab_new(self) -> None:
        stack = self.app.screen_stack
        below = stack[-2] if len(stack) >= 2 else None
        strips = capture(below, self.app.size) if below is not None else None
        if strips:
            self.new = explode(strips, self.w, self.h)
        self.reveal_start = time.monotonic()
        self.phase = "reveal"


class DripScreen(Screen):
    """Shown on top while the drip runs; it removes itself when done."""

    DEFAULT_CSS = "DripScreen { background: #E0A04E; }"

    def __init__(self, old: list[Strip], on_covered):
        super().__init__()
        self._old, self._on_covered = old, on_covered

    def compose(self):
        yield DripCanvas(self._old, self._on_covered)

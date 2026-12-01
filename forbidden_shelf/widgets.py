"""Shared widgets: the top bar, the SQL strip, the key bar and the pixel canvas widget."""
from __future__ import annotations

from rich.segment import Segment
from rich.style import Style
from rich.text import Text
from textual.reactive import reactive
from textual.strip import Strip
from textual.widget import Widget
from textual.widgets import Static

from .pixels import CREAM, INK, INK_SOFT, KHAKI, STAMP, SUNSET, SUNSET_LIGHT, VANILLA, Canvas, color


class PixelView(Widget):
    """A widget drawn as pixel art. Subclasses implement paint(canvas, t)."""

    DEFAULT_CSS = "PixelView { width: 1fr; height: 1fr; }"
    FPS = 0

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.t = 0.0
        self._strips: list[Strip] = []
        self._timer = None

    def on_mount(self) -> None:
        if self.FPS and self.app.motion:
            self._timer = self.set_interval(1 / self.FPS, self._tick)

    def pause(self, paused: bool) -> None:
        if self._timer:
            self._timer.pause() if paused else self._timer.resume()

    def _tick(self) -> None:
        self.t += 1 / self.FPS
        self.redraw()

    def on_resize(self) -> None:
        self.resized()
        self.redraw()

    def resized(self) -> None:
        """Hook for subclasses to rebuild cached layers when the size changes."""

    def redraw(self) -> None:
        w, h = self.size
        if not w or not h:
            return
        c = Canvas(w, h * 2)
        self.paint(c, self.t)
        self._strips = self.post_process(c)
        self.refresh()

    def post_process(self, c: Canvas) -> list[Strip]:
        return c.strips()

    def paint(self, c: Canvas, t: float) -> None:  # pragma: no cover - abstract
        raise NotImplementedError

    def render_line(self, y: int) -> Strip:
        if y < len(self._strips):
            return self._strips[y]
        return Strip.blank(self.size.width, Style(bgcolor=color(CREAM)))


class TopBar(Static):
    """Brand on the left, where you are in the middle, a count on the right."""

    DEFAULT_CSS = """
    TopBar { height: 1; background: #3B2F23; color: #FFFDD0; padding: 0 1; }
    """

    def set(self, where: str, right: str = "") -> None:
        self._where, self._right = where, right
        self._paint()

    def on_resize(self) -> None:
        if hasattr(self, "_where"):
            self._paint()

    def _paint(self) -> None:
        where, right = self._where, self._right
        w = (self.size.width or self.app.size.width) - 2
        left = Text()
        left.append("FORBIDDEN SHELF", Style(bold=True, color=color(SUNSET)))
        left.append("  /  ", Style(color=color(KHAKI)))
        left.append(where, Style(color=color(CREAM)))
        r = Text(right, Style(color=color(SUNSET_LIGHT)))
        pad = max(1, w - left.cell_len - r.cell_len)
        left.append(" " * pad)
        left.append_text(r)
        left.truncate(w)
        self.update(left)


class SqlStrip(Widget):
    """The SQL behind the current screen, typed out when it changes."""

    DEFAULT_CSS = "SqlStrip { height: 1; background: #F3E5AB; }"
    sql = reactive("", layout=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._shown = 0
        self._timer = None

    def watch_sql(self, value: str) -> None:
        self._shown = 0 if self.app.motion else len(value)
        if self._timer:
            self._timer.stop()
        if self.app.motion:
            self._timer = self.set_interval(1 / 60, self._type)
        self.refresh()

    def _type(self) -> None:
        self._shown = min(len(self.sql), self._shown + 6)
        self.refresh()
        if self._shown >= len(self.sql) and self._timer:
            self._timer.stop()
            self._timer = None

    def render_line(self, y: int) -> Strip:
        w = self.size.width
        base = Style(bgcolor=color(VANILLA))
        prompt = Segment(" sqlite> ", Style(color=color(STAMP), bgcolor=color(VANILLA), bold=True))
        room = w - prompt.cell_length - 1
        text = self.sql[: self._shown]
        if len(text) > room:
            text = text[: max(0, room - 3)] + "..."
        cursor = "█" if self._shown < len(self.sql) else ""
        segs = [prompt, Segment(text, Style(color=color(INK_SOFT), bgcolor=color(VANILLA))),
                Segment(cursor, Style(color=color(KHAKI), bgcolor=color(VANILLA)))]
        return Strip(segs).extend_cell_length(w, base).crop(0, w)


class KeyBar(Static):
    """The keys you can press on this screen."""

    DEFAULT_CSS = "KeyBar { height: 1; background: #F2D5AA; padding: 0 1; }"

    def show(self, keys: list[tuple[str, str]]) -> None:
        t = Text(no_wrap=True, overflow="ellipsis")
        for i, (k, label) in enumerate(keys):
            if i:
                t.append("  ")
            t.append(f" {k} ", Style(bold=True, color=color(CREAM), bgcolor=color(INK)))
            t.append(" " + label, Style(color=color(INK)))
        self.update(t)


def stamp(text: str) -> Text:
    """A red rubber-stamp label."""
    return Text(f" {text.upper()} ", Style(bold=True, color=color(CREAM), bgcolor=color(STAMP)))

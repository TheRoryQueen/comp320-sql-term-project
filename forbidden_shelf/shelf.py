"""The bookcase: books as pixel spines on wooden shelves, one tall case that scrolls smoothly."""
from __future__ import annotations

import zlib
from dataclasses import dataclass

from rich.segment import Segment
from rich.style import Style
from textual import events
from textual.message import Message
from textual.strip import Strip

from . import art
from .pixels import (CREAM, INK, SPINES, SUNSET, WOOD, WOOD_DARK, WOOD_DEEP, Canvas, bg_style,
                     mix, pair_style)
from .widgets import PixelView

BACK = "#6B5239"          # the back panel inside the case
BACK_LINE = "#5E4630"
GOLD = "#F6C76E"
# Who on the shelves talks, what they say, and which pixel row of them the bubble's tail
# points at (Jason's mouth, the cat's face).
SAYS = {"professor": "Hello, my name is Jason!", "cat": "Meow!"}
MOUTH_ROW = {"professor": 5, "cat": 2}


def h32(*parts) -> int:
    return zlib.crc32("|".join(map(str, parts)).encode())


@dataclass
class Slot:
    index: int            # index into the book list
    x: int                # first cell column
    w: int                # width in cells
    shelf: int            # which shelf row
    top: int              # top pixel row of the spine (at rest), in case coordinates
    bottom: int           # pixel row just under the spine (the shelf board)
    colour: str


@dataclass
class Prop:
    kind: str
    x: int
    shelf: int
    bottom: int


class Bookcase(PixelView):
    """Arrow keys or the mouse pick a book; Enter or a click opens it. The wheel or a
    trackpad scrolls the case a couple of rows at a time, easing to a stop."""

    FPS = 5
    can_focus = True
    SCROLL_STEP = 1        # rows per wheel notch / trackpad tick (trackpads send many)
    EASE_FPS = 40
    LINGER = 0.7           # seconds before Jason says hello

    class Picked(Message):
        def __init__(self, index: int):
            super().__init__()
            self.index = index

    class Opened(Message):
        def __init__(self, index: int):
            super().__init__()
            self.index = index

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.books: list = []
        self.slots: list[Slot] = []
        self.props: list[Prop] = []
        self.plaques: list[tuple[int, int, str]] = []   # (x, cell row, label)
        self.n_shelves = 0
        self.cursor = 0
        self.hover: int | None = None
        self.geometry = None
        self.view_row = 0            # top row of the view, in case rows
        self.target = 0            # where the offset is easing to
        self._ease = None
        self._mouse: tuple[int, int] | None = None
        # Jason
        # the ones who talk: kind -> (x, w, top px, bottom px), and the books beside each
        self.speakers: dict[str, tuple[int, int, int, int]] = {}
        self.speaker_near: dict[str, set[int]] = {}
        self.mouse_on: str | None = None          # the speaker under the mouse
        self.speaking: str | None = None          # whose bubble is showing
        self._linger = None
        self._linger_for: str | None = None

    # ---------------------------------------------------------------- data

    def set_books(self, books: list, keep_id: int | None = None) -> None:
        self.books = books
        self.cursor = 0
        if keep_id is not None:
            for i, b in enumerate(books):
                if b["work_id"] == keep_id:
                    self.cursor = i
                    break
        self.view_row = self.target = 0
        self.relayout()
        self.goto(self.cursor, smooth=False)

    def resized(self) -> None:
        self.relayout()
        self.view_row = self.target = min(self.view_row, self.max_offset)
        self.goto(self.cursor, announce=False, smooth=False)

    @property
    def max_offset(self) -> int:
        if not self.geometry:
            return 0
        return max(0, self.geometry["content_h"] - self.size.height)

    @property
    def cursor_shelf(self) -> int:
        s = self._slot(self.cursor)
        return s.shelf if s else 0

    # ---------------------------------------------------------------- layout

    def relayout(self) -> None:
        w, h = self.size
        if not w or not h:
            return
        crown = 2
        room = h - crown - 1
        n_view = max(1, round(room / 9))                 # shelves that fit the window
        bz = max(5, min(11, room // n_view - 1))         # book zone height in cells
        x0, x1 = 1, w - 1
        bay = 46 if w >= 100 else w
        dividers = set()
        x = x0 + bay
        while x < x1 - 12:
            dividers.add(x)
            x += bay + 1
        self.geometry = dict(bz=bz, crown=crown, n_view=n_view, x0=x0, x1=x1, dividers=dividers)
        # Pack once without ornaments to see how the books fall on the shelves, then again
        # sharing each section's ornaments out evenly over its shelves, so every one shows.
        self._pack(self._pack(None))

    def _pack(self, plan: dict[str, list[int]] | None) -> dict[str, list[int]]:
        """Lay the books out on shelves. plan gives, for each section, how many books stood
        on each of its shelves last time (None: no ornaments yet). Returns the same for
        this layout."""
        g = self.geometry
        bz, crown = g["bz"], g["crown"]
        slots, props, plaques = [], [], []
        self.speakers, self.speaker_near = {}, {}
        used: set[str] = set()                           # each ornament appears only once
        layout: dict[str, list[int]] = {}

        def place(kind: str, x: int, s: int, bottom_px: int, near: set[int]) -> int:
            """Put one ornament down if it fits; returns the new x."""
            pw, ph = art.prop_size(kind)
            if ph <= bz * 2 - 1 and x + pw + 4 < g["x1"] - 1 and not self._crosses(x, pw + 2):
                props.append(Prop(kind, x + 1, s, bottom_px))
                used.add(kind)
                if kind in SAYS:
                    self.speakers[kind] = (x + 1, pw, bottom_px - ph, bottom_px)
                    self.speaker_near[kind] = near
                return x + pw + 2
            return x

        i, s = 0, 0
        while i < len(self.books):
            shelf_top = crown + s * (bz + 1)             # cell row
            bottom_px = (shelf_top + bz) * 2             # board starts here
            x = g["x0"] + 2
            section = self.books[i]["section"]
            if i == 0 or self.books[i - 1]["section"] != section:
                plaques.append((x, shelf_top + bz, section.upper()))
            choices = art.SECTION_PROPS.get(section, []) if plan is not None else []
            nth = len(layout.setdefault(section, []))    # which of this section's shelves
            before = plan.get(section, []) if plan else []
            # this shelf's share of the section's ornaments, spread evenly along its books
            q = -(-len(choices) // max(1, len(before))) + (1 if choices else 0)   # one spare
            n = before[nth] if nth < len(before) else 40
            spots = {max(1, round((j + 1) * n / (q + 1))) for j in range(q)}
            start = i
            while i < len(self.books):
                b = self.books[i]
                if b["section"] != section:
                    break
                if i - start in spots:
                    left = [k for k in choices if k not in used]
                    if left:
                        x = place(left[0], x, s, bottom_px, {i - 1, i})
                if s == 0 and x > 30 and self.jason is None and bz >= 7 and not self._crosses(x, 12):
                    props.append(Prop("professor", x + 1, s, bottom_px))
                    self.speakers["professor"] = (x + 1, 9, bottom_px - 2 - 12, bottom_px)
                    self.speaker_near["professor"] = {i - 1, i}
                    x += 12
                bw = 3 if (len(b["title"]) > 26 or h32(b["work_id"]) % 3 == 0) else 2
                while self._crosses(x, bw):
                    x += 1
                if x + bw >= g["x1"] - 1:
                    break
                height = bz * 2 - 1 - (h32(b["work_id"], "h") % 4) - (2 if bz > 8 and h32(b["work_id"], "t") % 3 == 0 else 0)
                colour = SPINES[h32(b["work_id"], "c") % len(SPINES)]
                slots.append(Slot(i, x, bw, s, bottom_px - height, bottom_px, colour))
                x += bw
                i += 1
            if i == start:                               # too narrow to fit even one book
                break
            layout[section].append(i - start)
            if i == len(self.books) or self.books[i]["section"] != section:
                # the section ends on this shelf: any ornaments still to show go after its books
                for kind in [k for k in choices if k not in used]:
                    x = place(kind, x + 1, s, bottom_px, {i - 1}) - 1
            s += 1
        self.slots, self.props, self.plaques = slots, props, plaques
        self.n_shelves = max(s, g["n_view"])            # empty shelves fill out a short case
        g["content_h"] = crown + self.n_shelves * (bz + 1) + 1
        return layout

    def _crosses(self, x: int, w: int) -> bool:
        return any(x <= d < x + w for d in self.geometry["dividers"])

    def _shelf_top(self, shelf: int) -> int:
        g = self.geometry
        return g["crown"] + shelf * (g["bz"] + 1)

    # ---------------------------------------------------------------- drawing

    def paint(self, c: Canvas, t: float) -> None:
        g = self.geometry
        if g is None:
            self.relayout()
            g = self.geometry
            if g is None:
                return
        oy = self.view_row * 2                                # everything shifts up by this
        bz, crown = g["bz"], g["crown"]
        x0, x1 = g["x0"], g["x1"]
        bottom_case = (crown + self.n_shelves * (bz + 1)) * 2
        # the case
        c.rect(x0, -oy, x1 - x0, bottom_case + 2, WOOD)
        c.rect(x0 + 1, crown * 2 - oy, x1 - x0 - 2, bottom_case - crown * 2, BACK)
        first = crown * 2 + max(0, (oy - crown * 2) // 5 * 5)
        for yy in range(first, min(bottom_case, oy + c.h), 5):     # planks of the back panel
            c.hline(x0 + 1, yy - oy, x1 - x0 - 2, BACK_LINE)
        # crown molding
        c.hline(x0 - 1, -oy, x1 - x0 + 2, WOOD_DARK)
        c.hline(x0 - 1, 1 - oy, x1 - x0 + 2, mix(WOOD, CREAM, 0.35))
        c.hline(x0, 2 - oy, x1 - x0, WOOD)
        c.hline(x0, crown * 2 - 1 - oy, x1 - x0, WOOD_DARK)
        for d in g["dividers"]:
            c.vline(d, crown * 2 - oy, bottom_case - crown * 2, WOOD)
        c.vline(x0, -oy, bottom_case + 2, WOOD_DARK)
        c.vline(x1 - 1, -oy, bottom_case + 2, WOOD_DEEP)
        for s in self._visible_shelves(extra=1):
            by = (self._shelf_top(s) + bz) * 2 - oy
            c.hline(x0 + 1, by, x1 - x0 - 2, mix(WOOD, CREAM, 0.25))
            c.hline(x0 + 1, by + 1, x1 - x0 - 2, WOOD_DARK)
            c.hline(x0 + 1, by - 1, x1 - x0 - 2, mix(BACK, WOOD_DEEP, 0.6))   # shadow on the shelf
        # the base of the case runs to the bottom, so there's no empty floor under it
        base = bottom_case + 2 - oy
        if c.h > base:
            c.rect(x0, base, x1 - x0, c.h - base, WOOD_DARK)
            c.hline(x0, base, x1 - x0, mix(WOOD, CREAM, 0.25))
            for yy in range(base + 3, c.h, 4):
                c.hline(x0 + 2, yy, x1 - x0 - 4, WOOD_DEEP)
            c.vline(x0, base, c.h - base, WOOD_DEEP)
            c.vline(x1 - 1, base, c.h - base, WOOD_DEEP)

        shown = set(self._visible_shelves(extra=1))
        for p in self.props:
            if p.shelf in shown:
                self._draw_prop(c, p, t, oy)
        for sl in self.slots:
            if sl.shelf not in shown:
                continue
            lift = 2 if sl.index == self.cursor else (1 if sl.index == self.hover else 0)
            col = sl.colour
            if sl.index == self.cursor:
                col = mix(col, CREAM, 0.18)
            top, bottom = sl.top - lift - oy, sl.bottom - lift - oy
            c.rect(sl.x, top, sl.w, bottom - top, col)
            c.vline(sl.x + sl.w - 1, top, bottom - top, mix(col, INK, 0.25))   # shade
            band = mix(col, CREAM, 0.45)
            c.hline(sl.x, top + 1, sl.w, band)
            c.hline(sl.x, bottom - 3, sl.w, band)
            if self.books[sl.index]["readable"]:
                c.set(sl.x + sl.w // 2, bottom - 2, GOLD)
            if lift:
                c.hline(sl.x, sl.bottom - lift - oy, sl.w, mix(BACK, INK, 0.3))   # gap under a lifted book
            if sl.index == self.cursor:
                c.hline(sl.x - 1, sl.bottom - oy, sl.w + 2, GOLD)                 # marks the chosen book
                c.hline(sl.x, top - 1, sl.w, GOLD)

    def _visible_shelves(self, extra: int = 0) -> range:
        g = self.geometry
        step = g["bz"] + 1
        lo = max(0, (self.view_row - g["crown"]) // step - extra)
        hi = min(self.n_shelves, (self.view_row + self.size.height - g["crown"]) // step + 1 + extra)
        return range(lo, hi)

    def _draw_prop(self, c: Canvas, p: Prop, t: float, oy: int) -> None:
        bottom = p.bottom - oy
        if p.kind == "candle":
            art.candle(c, p.x, bottom - len(art.CANDLE), t)
        elif p.kind == "lantern":
            art.lantern(c, p.x, bottom - len(art.LANTERN), t)
        elif p.kind == "stack":
            art.book_stack(c, p.x, bottom, 9, 3, p.x)
        elif p.kind == "professor":
            top = art.book_stack(c, p.x - 1, bottom, 11, 1, 99)
            sprite = [r for i, r in enumerate(art.PROFESSOR) if i != 6]
            if self.speaking == "professor" and int(t * 3) % 2:   # his mouth moves as he talks
                sprite[5] = "..SmmmS.."
            c.sprite(sprite, p.x, top - len(sprite), art.PROFESSOR_PAL)
        elif p.kind in art.PROPS:
            sprite, pal = art.PROPS[p.kind]
            if p.kind == "cat":
                if int(t * 5) % 17 == 0:                         # the cat blinks
                    pal = dict(pal, w=pal["K"])
                if self.speaking == "cat" and int(t * 4) % 2:    # and flicks its tail as it meows
                    sprite = sprite[:2] + ["KwKwK....K", "KKKKKKKKKK"] + sprite[4:-1] + ["..KK..KK.."]
            c.sprite(sprite, p.x, bottom - len(sprite), pal)

    def post_process(self, c: Canvas) -> list[Strip]:
        """Turn pixels into cells, then letter the shelf plaques and any speech bubble."""
        rows = c.h // 2
        # (x, row) -> (char, fg, bg); a bg of "top"/"bottom" borrows that half of the pixel cell
        over: dict[tuple[int, int], tuple[str, str, str]] = {}
        limit = self.geometry["x1"] - 2 if self.geometry else c.w
        for x, ry, label in self.plaques:
            r = ry - self.view_row
            if 0 <= r < rows:
                for k, ch in enumerate(f" {label} "):
                    if x + k < limit:
                        over[(x + k, r)] = (ch, INK, SUNSET)
        if self.speaking in self.speakers:
            self._bubble(self.speaking, over, rows, limit)
        out = []
        for ry in range(rows):
            top_row, bot_row = c.px[2 * ry], c.px[2 * ry + 1]
            segs = []
            run_style, run = None, []
            for x in range(c.w):
                o = over.get((x, ry))
                if o:
                    ch, fg, bg = o
                    bg = bot_row[x] if bg == "bottom" else top_row[x] if bg == "top" else bg
                    style = Style.combine([pair_style(fg, bg), Style(bold=True)])
                elif top_row[x] == bot_row[x]:
                    ch, style = " ", bg_style(top_row[x])
                else:
                    ch, style = "▀", pair_style(top_row[x], bot_row[x])
                if style == run_style:
                    run.append(ch)
                else:
                    if run:
                        segs.append(Segment("".join(run), run_style))
                    run_style, run = style, [ch]
            if run:
                segs.append(Segment("".join(run), run_style))
            out.append(Strip(segs, c.w))
        return out

    def _bubble(self, who: str, over: dict, rows: int, limit: int) -> None:
        """A rounded cream bubble beside a speaker's head, its tail pointing at the mouth."""
        jx, jw, jtop, _ = self.speakers[who]
        text = f" {SAYS[who]} "
        n = len(text)
        mid = (jtop + MOUTH_ROW[who]) // 2 - self.view_row   # the row with the mouth in it
        if jx + jw + 1 + n < limit:                  # room on his right
            bx, tail, tx = jx + jw + 1, "◀", jx + jw
        else:                                        # otherwise on his left
            bx, tail, tx = jx - 1 - n, "▶", jx - 1
        cells = {(tx, mid): (tail, CREAM, "bottom")}
        for k, ch in enumerate(text):
            cells[(bx + k, mid)] = (ch, INK, CREAM)
        for k in range(1, n - 1):                    # half-block rims round the corners off
            cells[(bx + k, mid - 1)] = ("▄", CREAM, "top")
            cells[(bx + k, mid + 1)] = ("▀", CREAM, "bottom")
        for (x, r), v in cells.items():
            if 0 <= r < rows and 0 <= x:
                over[(x, r)] = v

    # ---------------------------------------------------------------- scrolling

    def glide_to(self, target: int, smooth: bool = True) -> None:
        self.target = max(0, min(target, self.max_offset))
        if not smooth or not self.app.motion:
            if self._ease:
                self._ease.stop()
                self._ease = None
            self.view_row = self.target
            self._scrolled()
        elif self._ease is None and self.target != self.view_row:
            self._ease = self.set_interval(1 / self.EASE_FPS, self._ease_step)

    def _ease_step(self) -> None:
        d = self.target - self.view_row
        if d == 0:
            if self._ease:
                self._ease.stop()
            self._ease = None
            return
        step = max(1, round(abs(d) * 0.35))
        self.view_row += step if d > 0 else -step
        self._scrolled()

    def _scrolled(self) -> None:
        self.hover = None
        if self._mouse:
            self._check_mouse(*self._mouse)
        self.redraw()

    def _scroll(self, d: int) -> None:
        self.glide_to(self.target + d * self.SCROLL_STEP)

    def on_mouse_scroll_down(self, event) -> None:
        event.stop()
        self._scroll(1)

    def on_mouse_scroll_up(self, event) -> None:
        event.stop()
        self._scroll(-1)

    # A trackpad swipe is never quite straight, so some terminals (Ghostty) mix sideways
    # scroll events into an up or down swipe. The case only scrolls up and down, so they
    # are ignored; treating them as up/down made the shelves jump back and forth.
    def on_mouse_scroll_right(self, event) -> None:
        event.stop()

    def on_mouse_scroll_left(self, event) -> None:
        event.stop()

    def _reveal(self, slot: Slot, smooth: bool = True) -> None:
        """Scroll just enough that the shelf this book is on is in view."""
        h = self.size.height
        top = self._shelf_top(slot.shelf)
        lo = 0 if slot.shelf == 0 else top - 1
        hi = self.geometry["content_h"] if slot.shelf == self.n_shelves - 1 else top + self.geometry["bz"] + 1
        if lo < self.target:
            self.glide_to(lo, smooth)
        elif hi > self.target + h:
            self.glide_to(hi - h, smooth)

    def _in_view(self, slot: Slot) -> bool:
        top = self._shelf_top(slot.shelf)
        return top + self.geometry["bz"] > self.target and top < self.target + self.size.height

    # ---------------------------------------------------------------- movement

    def goto(self, index: int, announce: bool = True, smooth: bool = True) -> None:
        if not self.books:
            self.cursor = 0
            self.redraw()
            if announce:
                self.post_message(self.Picked(-1))
            return
        self.cursor = max(0, min(index, len(self.books) - 1))
        slot = self._slot(self.cursor)
        if slot and self.geometry:
            self._reveal(slot, smooth)
        self._check_linger()
        self.redraw()
        if announce:
            self.post_message(self.Picked(self.cursor))

    def _slot(self, index: int) -> Slot | None:
        if 0 <= index < len(self.slots) and self.slots[index].index == index:
            return self.slots[index]
        for s in self.slots:
            if s.index == index:
                return s
        return None

    def move(self, dx: int = 0, dy: int = 0) -> None:
        if not self.books:
            return
        cur = self._slot(self.cursor)
        if cur and not self._in_view(cur):
            # the case was scrolled away from the chosen book: start from what's on screen
            shown = [s for s in self.slots if self._in_view(s)]
            if shown:
                self.goto(shown[0].index)
                return
        if dx:
            self.goto(self.cursor + dx)
            return
        if cur:
            self._to_shelf(cur, cur.shelf + dy)

    def _to_shelf(self, cur: Slot, shelf: int) -> None:
        last = self.slots[-1].shelf if self.slots else 0
        shelf = max(0, min(last, shelf))
        candidates = [s for s in self.slots if s.shelf == shelf]
        if not candidates:
            return
        mid = cur.x + cur.w / 2
        best = min(candidates, key=lambda s: abs(s.x + s.w / 2 - mid))
        self.goto(best.index)

    def flip(self, d: int) -> None:
        """Page Up / Page Down: a window's worth of shelves at a time."""
        cur = self._slot(self.cursor)
        if cur and self.geometry:
            self._to_shelf(cur, cur.shelf + d * self.geometry["n_view"])

    # ---------------------------------------------------------------- mouse

    def _at(self, x: int, y: int) -> int | None:
        cy = y + self.view_row
        for s in self.slots:
            if s.x <= x < s.x + s.w and (s.top - 2) // 2 <= cy <= (s.bottom - 1) // 2:
                return s.index
        return None

    def on_mouse_move(self, event: events.MouseMove) -> None:
        self._mouse = (event.x, event.y)
        self._check_mouse(event.x, event.y)
        idx = self._at(event.x, event.y)
        if idx != self.hover:
            self.hover = idx
            if idx is not None:
                self.cursor = idx
                self._check_linger()
                self.post_message(self.Picked(idx))
            self.redraw()

    def on_leave(self, event: events.Leave) -> None:
        self._mouse = None
        self._check_mouse(-1, -1)
        if self.hover is not None:
            self.hover = None
            self.redraw()

    def on_click(self, event: events.Click) -> None:
        idx = self._at(event.x, event.y)
        if idx is not None:
            self.goto(idx)
            self.post_message(self.Opened(idx))

    # ---------------------------------------------------------------- talking

    @property
    def jason(self) -> tuple[int, int, int, int] | None:
        return self.speakers.get("professor")

    @property
    def bubble(self) -> bool:
        return self.speaking is not None

    def _check_mouse(self, x: int, y: int) -> None:
        """Note which speaker, if any, is under the mouse."""
        on = None
        cy = y + self.view_row
        for who, (sx, sw, stop, sbottom) in self.speakers.items():
            if sx <= x < sx + sw and stop // 2 <= cy <= (sbottom - 1) // 2:
                on = who
        if on != self.mouse_on:
            self.mouse_on = on
            self._check_linger()

    def _check_linger(self) -> None:
        """Rest the mouse on Jason or the cat, or the cursor on a book beside one, and they
        speak up after a moment."""
        wanted = self.mouse_on
        if wanted is None:
            wanted = next((who for who, near in self.speaker_near.items()
                           if self.cursor in near), None)
        if wanted == self.speaking or (wanted and wanted == self._linger_for):
            return
        if self._linger:
            self._linger.stop()
            self._linger, self._linger_for = None, None
        if self.speaking:
            self.speaking = None
            self.redraw()
        if wanted:
            self._linger_for = wanted
            self._linger = self.set_timer(self.LINGER, lambda: self._speak(wanted))

    def _speak(self, who: str) -> None:
        self._linger, self._linger_for = None, None
        self.speaking = who
        self.redraw()

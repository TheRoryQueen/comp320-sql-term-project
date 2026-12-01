"""The five screens: home, shelves, reader, search and about."""
from __future__ import annotations

import random
import re
import textwrap
import time

from rich.style import Style
from rich.text import Text
from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.strip import Strip
from textual.widget import Widget
from textual.widgets import Input, OptionList, Static
from textual.widgets.option_list import Option

from . import art, db
from .forms import ACTION_LABELS, Confirm, EventForm, Picker, WorkForm
from .pixels import (CREAM, INK, INK_SOFT, KHAKI, STAMP, SUNSET, SUNSET_LIGHT, VANILLA, Canvas,
                     bg_style, color, font, mix)
from .shelf import Bookcase
from .widgets import KeyBar, PixelView, SqlStrip, TopBar, stamp

ERAS = [
    ("Before 1800", (1000, 1799)), ("1800 to 1899", (1800, 1899)),
    ("1900 to 1932", (1900, 1932)), ("1933 to 1945, the Nazi years", (1933, 1945)),
    ("1946 to 1991, the Cold War", (1946, 1991)), ("1992 to 2009", (1992, 2009)),
    ("2010 to 2019", (2010, 2019)), (f"2020 to {db.THIS_YEAR}", (2020, db.THIS_YEAR)),
]


# ====================================================================== home

class HomeArt(PixelView):
    """The library facade under its name, with dust drifting in the light."""

    FPS = 10

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.base = None
        self.dust = None
        self.entered = 0.0
        self.plan = {}

    def resized(self) -> None:
        w, h = self.size
        c = Canvas(w, h * 2)
        art.sky(c, random.Random(4))
        rows = h
        f = font("spleen-8x16")
        title = "FORBIDDEN SHELF"
        lines = [title]
        if f.measure(title) + 6 > w or rows < 34:
            f = font("spleen-5x8")
            if f.measure(title) + 4 > w:
                lines = ["FORBIDDEN", "SHELF"]
        title_top = 3 if rows >= 30 else 2
        title_px = len(lines) * (f.height + 1)
        menu_rows = 6
        ground_y = (rows - menu_rows) * 2
        sub_row = (title_top + title_px) // 2 + 1          # cell row for the welcome line
        building_top = (sub_row + 3) * 2
        art.ground(c, ground_y)
        self.base = [row[:] for row in c.px]
        self.plan = dict(font=f, lines=lines, title_top=title_top, ground_y=ground_y,
                           building_top=building_top, sub_row=sub_row)
        self.dust = art.Dust(w, ground_y, max(12, w * h // 90))
        self.entered = self.t

    def paint(self, c: Canvas, t: float) -> None:
        if self.base is None or len(self.base) != c.h or len(self.base[0]) != c.w:
            self.resized()
        for y in range(c.h):
            c.px[y] = self.base[y][:]
        L = self.plan
        bw = min(c.w - 4, 150)
        bh = L["ground_y"] - L["building_top"]
        if bh >= 14:
            art.facade(c, (c.w - bw) // 2, L["building_top"], bw, bh, t)
        f = L["font"]
        # entrance: the name types itself in once, then stands
        since = t - self.entered if self.app.motion else 99
        total = sum(len(s) for s in L["lines"])
        shown = int(since / 0.045)
        y = L["title_top"]
        used = 0
        for line in L["lines"]:
            x = (c.w - f.measure(line)) // 2
            c.text(f, line, x, y, INK, shadow=SUNSET, limit=max(0, min(len(line), shown - used)))
            used += len(line)
            y += f.height + 1
        if self.dust and self.app.motion:
            self.dust.step(1 / self.FPS)
            self.dust.draw(c)


class MenuItem(Static):
    can_focus = True

    def __init__(self, key: str, label: str, action: str):
        super().__init__(id=f"menu-{key.lower()}", classes="menu-item")
        self.key, self.label, self.action_name = key, label, action

    def on_mount(self) -> None:
        t = Text()
        t.append(f" {self.key} ", Style(bold=True, color=color(CREAM), bgcolor=color(INK)))
        t.append(f" {self.label}", Style(color=color(INK)))
        self.update(t)

    def on_click(self) -> None:
        self.screen.run_action(self.action_name)

    def on_enter(self) -> None:
        self.focus()


class HomeScreen(Screen):
    BINDINGS = [
        Binding("a", "catalog", "Show me the full catalog"),
        Binding("b", "search", "Search"),
        Binding("c", "about", "About us"),
        Binding("d,q", "app.quit", "Leave"),
        Binding("p", "pause", "Pause the dust"),
        Binding("down,right", "focus_next", show=False),
        Binding("up,left", "focus_previous", show=False),
        Binding("enter", "choose", show=False),
    ]

    def compose(self) -> ComposeResult:
        yield HomeArt(id="home-art")
        yield Static("", id="welcome")
        with Vertical(id="menu"):
            yield Static("Where shall we begin?", id="menu-title")
            with Horizontal(classes="menu-row first"):
                yield MenuItem("A", "Show me the full catalog", "catalog")
                yield MenuItem("B", "Search for books and articles", "search")
            with Horizontal(classes="menu-row"):
                yield MenuItem("C", "About us", "about")
                yield MenuItem("D", "Leave the library", "app.quit")

    def on_mount(self) -> None:
        n = db.counts(self.app.conn)
        t = Text(justify="center")
        t.append("Welcome to a library of censored books and journalism.\n",
                 Style(color=color(INK), bold=True))
        t.append(f"{n['works']} works, censored by {n['censoring_countries']} governments, "
                 f"{n['readable']} of them to read in full.", Style(color=color(INK_SOFT)))
        self.query_one("#welcome", Static).update(t)
        if self.app.motion:
            for wid in ("#welcome", "#menu"):
                w = self.query_one(wid)
                w.styles.opacity = 0.0
                w.styles.animate("opacity", 1.0, duration=0.5, delay=0.55 if wid == "#welcome" else 0.8,
                                 easing="out_cubic")
        self.query_one("#menu-a").focus()

    def on_resize(self) -> None:
        self.call_after_refresh(self._place)

    def _place(self) -> None:
        art_w = self.query_one(HomeArt)
        L = art_w.plan
        if not L:
            return
        welcome = self.query_one("#welcome")
        welcome.styles.offset = (0, L["sub_row"])
        menu = self.query_one("#menu")
        menu.styles.offset = (max(0, (self.size.width - 76) // 2), 0)

    def action_catalog(self) -> None:
        self.app.go(lambda: ShelfScreen())

    def action_search(self) -> None:
        self.app.go(lambda: SearchScreen())

    def action_about(self) -> None:
        self.app.go(lambda: AboutScreen())

    def action_pause(self) -> None:
        a = self.query_one(HomeArt)
        a._paused = not getattr(a, "_paused", False)
        a.pause(a._paused)
        self.notify("Dust paused. Press p again to start it." if a._paused else "Dust moving again.")

    def action_choose(self) -> None:
        if isinstance(self.focused, MenuItem):
            self.run_action(self.focused.action_name)

    def on_screen_resume(self) -> None:
        self.query_one(HomeArt).pause(getattr(self.query_one(HomeArt), "_paused", False))

    def on_screen_suspend(self) -> None:
        self.query_one(HomeArt).pause(True)
        for wid in ("#welcome", "#menu"):          # finish the entrance if we leave early
            w = self.query_one(wid)
            self.app.animator.force_stop_animation(w.styles, "opacity")
            w.styles.opacity = 1.0


# ====================================================================== shelves

SHELF_KEYS = [("←↑↓→", "browse"), ("enter", "read"), ("c", "country"), ("a", "author"),
              ("d", "date"), ("g", "genre"), ("r", "reset"), ("n", "new"), ("e", "edit"),
              ("x", "delete"), ("/", "search"), ("esc", "back")]


class ShelfScreen(Screen):
    BINDINGS = [
        Binding("left", "move(-1, 0)", show=False), Binding("right", "move(1, 0)", show=False),
        Binding("up", "move(0, -1)", show=False), Binding("down", "move(0, 1)", show=False),
        Binding("pageup,[", "flip(-1)", show=False), Binding("pagedown,]", "flip(1)", show=False),
        Binding("enter", "open", show=False),
        Binding("c", "filter_country"), Binding("a", "filter_author"),
        Binding("d", "filter_date"), Binding("g", "filter_genre"), Binding("r", "reset"),
        Binding("n", "new"), Binding("e", "edit"), Binding("x,delete", "delete"),
        Binding("slash", "search"),
        Binding("escape", "app.back"), Binding("h", "app.home"),
    ]

    def __init__(self, filters: db.Filters | None = None):
        super().__init__()
        self.filters = filters or db.Filters()
        self.rows = []

    def compose(self) -> ComposeResult:
        yield TopBar(id="top")
        yield SqlStrip(id="sql")
        yield Bookcase(id="case")
        with Vertical(id="info"):
            yield Static("", id="info-text")
        yield KeyBar(id="keys")

    def on_mount(self) -> None:
        self.query_one(KeyBar).show(SHELF_KEYS)
        self.load()
        self.query_one(Bookcase).focus()

    def load(self, keep_id: int | None = None) -> None:
        self.rows, q = db.catalog(self.app.conn, self.filters)
        self.query_one(SqlStrip).sql = q.shown
        case = self.query_one(Bookcase)
        case.set_books(self.rows, keep_id)
        self._top()

    def _top(self) -> None:
        case = self.query_one(Bookcase)
        chips = self.filters.chips()
        where = "Catalog" + ("  /  " + ", ".join(chips) if chips else "")
        right = f"{len(self.rows)} works"
        if self.rows:
            right += f"   shelf {case.cursor_shelf + 1} of {case.n_shelves}"
        self.query_one(TopBar).set(where, right)

    @on(Bookcase.Picked)
    def _picked(self, event: Bookcase.Picked) -> None:
        self._top()
        info = self.query_one("#info-text", Static)
        if event.index < 0 or not self.rows:
            msg = Text()
            msg.append("Nothing here\n", Style(bold=True, color=color(STAMP)))
            msg.append("No works match these filters.", Style(bold=True, color=color(INK)))
            msg.append("\nPress r to clear them, or n to add a work.", Style(color=color(INK_SOFT)))
            info.update(msg)
            return
        b = self.rows[event.index]
        width = max(20, info.size.width if info.size.width else self.app.size.width - 4)
        t = Text(no_wrap=True, overflow="ellipsis")
        t.append_text(stamp(b["type"]))
        t.append(" ")
        t.append("full text" if b["readable"] else "summary and link",
                 Style(color=color(KHAKI), italic=True))
        if b["banned_in"]:
            since = f" from {b['first_year']}" if b["first_year"] else ""
            t.append(f"   censored in {b['banned_in']}{since}", Style(color=color(STAMP), bold=True))
        t.truncate(width, overflow="ellipsis")
        line2 = Text(no_wrap=True, overflow="ellipsis")
        bits = [b["writer"] or "Unknown writer"]
        if b["year_published"]:
            bits.append(str(b["year_published"]))
        bits.append(b["section"])
        line1 = Text(b["title"], Style(color=color(INK), bold=True), no_wrap=True, overflow="ellipsis")
        line1.truncate(width, overflow="ellipsis")
        line2.append(bits[0], Style(color=color(INK), bold=True))
        line2.append("   " + "   ".join(bits[1:]), Style(color=color(INK_SOFT)))
        line2.truncate(width, overflow="ellipsis")
        info.update(Text.assemble(line1, "\n", line2, "\n", t))

    @on(Bookcase.Opened)
    def _opened(self, event: Bookcase.Opened) -> None:
        self.action_open()

    def action_move(self, dx: int, dy: int) -> None:
        self.query_one(Bookcase).move(dx, dy)

    def action_flip(self, d: int) -> None:
        self.query_one(Bookcase).flip(d)

    def current(self):
        case = self.query_one(Bookcase)
        if not self.rows:
            return None
        return self.rows[case.cursor]

    def action_open(self) -> None:
        b = self.current()
        if b:
            self.app.go(lambda: ReaderScreen(b["work_id"]))

    # filters
    def action_filter_country(self) -> None:
        items = [(name, (cid, name), f"{n} works") for cid, name, n in
                 db.countries_with_counts(self.app.conn)]
        items.insert(0, ("Any country", None, ""))

        def done(v):
            self.filters.country_id, self.filters.country = (v if v else (None, ""))
            self.load()
        self.app.push_screen(Picker("Censored in which country?", items), self._wrap(done))

    def action_filter_author(self) -> None:
        items = [(name, (wid, name), f"{n}") for wid, name, n in
                 db.writers_with_counts(self.app.conn)]
        items.insert(0, ("Any writer", None, ""))

        def done(v):
            self.filters.writer_id, self.filters.writer = (v if v else (None, ""))
            self.load()
        self.app.push_screen(Picker("Which writer?", items), self._wrap(done))

    def action_filter_date(self) -> None:
        items = [(label, rng, "") for label, rng in ERAS]
        items.insert(0, ("Any time", None, ""))

        def custom(text: str):
            m = re.fullmatch(r"\s*(\d{3,4})\s*(?:-|to|\s)\s*(\d{3,4})\s*", text)
            if not m:
                raise ValueError("Write a range of years, such as 1950-1990.")
            a, b = int(m.group(1)), int(m.group(2))
            if a > b:
                raise ValueError("Write the earlier year first, such as 1950-1990.")
            return (a, b)

        def done(v):
            self.filters.year_from, self.filters.year_to = (v if v else (None, None))
            self.load()
        self.app.push_screen(Picker("Censored when?", items, allow_custom=custom,
                                    placeholder="Pick an era, or type years like 1950-1990"),
                             self._wrap(done))

    def action_filter_genre(self) -> None:
        counts = db.section_counts(self.app.conn)
        items = [(s, s, f"{counts.get(s, 0)} works") for s in db.SECTIONS if counts.get(s)]
        items.insert(0, ("Every section", None, ""))

        def done(v):
            self.filters.section = v or ""
            self.load()
        self.app.push_screen(Picker("Which section of the library?", items), self._wrap(done))

    def _wrap(self, fn):
        """Esc on a picker changes nothing."""
        def cb(v):
            if v is not Picker.CANCEL:
                fn(v)
        return cb

    def action_reset(self) -> None:
        self.filters = db.Filters()
        self.load()
        self.notify("Filters cleared. Every work is back on the shelves.")

    def action_search(self) -> None:
        self.app.go(lambda: SearchScreen())

    # create / update / delete
    def action_new(self) -> None:
        def done(wid):
            if wid:
                self.filters = db.Filters()
                self.load(keep_id=wid)
                self.notify("Added to the shelves.")
        self.app.push_screen(WorkForm(self.app.conn), done)

    def action_edit(self) -> None:
        b = self.current()
        if not b:
            return
        w = db.work(self.app.conn, b["work_id"])

        def done(wid):
            if wid:
                self.load(keep_id=wid)
                self.notify("Changes saved.")
        self.app.push_screen(WorkForm(self.app.conn, w), done)

    def action_delete(self) -> None:
        b = self.current()
        if not b:
            return
        self.app.confirm_delete(b["work_id"], b["title"], after=lambda: self.load())

    def on_screen_resume(self) -> None:
        if self.rows:
            case = self.query_one(Bookcase)
            keep = self.rows[case.cursor]["work_id"] if self.rows else None
            self.load(keep_id=keep)


# ====================================================================== reader

class PageView(Widget):
    """One page of text on paper. Left and right turn it, with a quick sweep."""

    DEFAULT_CSS = "PageView { width: 1fr; height: 1fr; }"

    def __init__(self):
        super().__init__()
        self.pages: list[list[str]] = [[]]
        self.page = 0
        self.heading = ""
        self.prev_lines = None
        self.sweep_start = 0.0
        self.loading = False

    def on_resize(self) -> None:
        screen = self.screen
        if getattr(screen, "work", None):
            if getattr(self, "_rt", None):
                self._rt.stop()
            self._rt = self.set_timer(0.05, screen.relayout)

    def geometry(self):
        w, h = self.size
        pw = min(w - 4, 78)
        x0 = (w - pw) // 2
        return x0, pw, 1, h - 2           # paper x, width, top, height

    def text_box(self):
        x0, pw, top, ph = self.geometry()
        return x0 + 4, pw - 8, top + 2, ph - 5

    def set_text(self, heading: str, lines_by_page: list[list[str]], page: int = 0) -> None:
        self.heading = heading
        self.pages = lines_by_page or [[]]
        self.page = max(0, min(page, len(self.pages) - 1))
        self.refresh()

    def turn(self, d: int) -> bool:
        n = max(0, min(len(self.pages) - 1, self.page + d))
        if n == self.page:
            return False
        self.prev_lines = self.pages[self.page]
        self.page = n
        self.sweep_start = time.monotonic()
        if self.app.motion:
            self._t = self.set_interval(1 / 40, self._sweep)
        else:
            self.prev_lines = None
        self.refresh()
        return True

    def _sweep(self) -> None:
        if time.monotonic() - self.sweep_start > 0.2:
            self.prev_lines = None
            self._t.stop()
        self.refresh()

    def render_line(self, y: int) -> Strip:
        w, h = self.size
        desk = bg_style(SUNSET_LIGHT)
        x0, pw, top, ph = self.geometry()
        tx, tw, ttop, th = self.text_box()
        paper = Style(bgcolor=color(CREAM), color=color(INK))
        shadow = bg_style(KHAKI)
        segs = []
        from rich.segment import Segment
        if top <= y < top + ph:
            segs.append(Segment(" " * x0, desk))
            content = " " * pw
            style = paper
            row = y - ttop
            line = ""
            if y == top + 1:
                head = self.heading[: pw - 8]
                content = " " * ((pw - len(head)) // 2) + head
                content = content.ljust(pw)
                style = Style(bgcolor=color(CREAM), color=color(KHAKI), italic=True)
            elif y == top + ph - 2:
                if self.loading:
                    label = f"{self.page + 1} / ...   setting the rest of the type"
                else:
                    label = f"{self.page + 1} / {len(self.pages)}"
                content = label.center(pw)
                style = Style(bgcolor=color(CREAM), color=color(KHAKI))
            elif 0 <= row < th:
                lines = self.pages[self.page] if self.pages else []
                line = lines[row] if row < len(lines) else ""
                if self.prev_lines is not None:
                    p = min(1.0, (time.monotonic() - self.sweep_start) / 0.2)
                    cut = int(p * pw)
                    old = self.prev_lines[row] if row < len(self.prev_lines) else ""
                    new_full = (" " * 4 + line).ljust(pw)
                    old_full = (" " * 4 + old).ljust(pw)
                    segs.append(Segment(new_full[:cut], paper))
                    if cut < pw:
                        segs.append(Segment(" ", bg_style(SUNSET)))
                        segs.append(Segment(old_full[cut + 1:], paper))
                    segs.append(Segment(" ", shadow if y > top else desk))
                    segs.append(Segment(" " * max(0, w - x0 - pw - 1), desk))
                    return Strip(segs, w)
                content = (" " * 4 + line).ljust(pw)
            segs.append(Segment(content[:pw], style))
            segs.append(Segment(" ", shadow if y > top else desk))
            segs.append(Segment(" " * max(0, w - x0 - pw - 1), desk))
        elif y == top + ph:
            segs.append(Segment(" " * (x0 + 1), desk))
            segs.append(Segment(" " * pw, shadow))
            segs.append(Segment(" " * max(0, w - x0 - pw - 1), desk))
        else:
            segs.append(Segment(" " * w, desk))
        return Strip(segs, w).crop(0, w)


def paginate(text: str, width: int, height: int) -> list[list[str]]:
    """Wrap text to the page and cut it into pages."""
    width, height = max(20, width), max(4, height)
    raw = re.split(r"\n\s*\n", text.replace("\r", ""))
    # a paragraph that stops mid-sentence (a Minecraft page break) joins the next one
    paras: list[str] = []
    for p in raw:
        p = p.strip()
        if paras and paras[-1] and not re.search(r"[.!?:;\"'»”)\]*_]$", paras[-1]) \
                and p[:1].islower():
            paras[-1] += " " + p
        else:
            paras.append(p)
    lines: list[str] = []
    for p in paras:
        p = " ".join(p.split())
        if not p:
            continue
        lines.extend(textwrap.wrap(p, width) or [""])
        lines.append("")
    while lines and not lines[-1]:
        lines.pop()
    pages = [lines[i:i + height] for i in range(0, len(lines), height)]
    # don't start a page with a blank line
    pages = [pg[1:] if pg and pg[0] == "" else pg for pg in pages]
    return pages or [[]]


class ReaderScreen(Screen):
    BINDINGS = [
        Binding("right,space,pagedown", "turn(1)", show=False),
        Binding("left,pageup", "turn(-1)", show=False),
        Binding("home", "jump(0)", show=False), Binding("end", "jump(-1)", show=False),
        Binding("t", "next_version"), Binding("b", "add_event"), Binding("k", "remove_event"),
        Binding("e", "edit"), Binding("x,delete", "delete"),
        Binding("escape", "app.back"), Binding("h", "app.home"),
    ]

    def __init__(self, work_id: int):
        super().__init__()
        self.work_id = work_id
        self.work = None
        self.versions = []
        self.version = 0

    def compose(self) -> ComposeResult:
        yield TopBar(id="top")
        yield SqlStrip(id="sql")
        with Horizontal(id="reader"):
            with VerticalScroll(id="card"):
                yield Static("", id="card-body")
            yield PageView()
        yield KeyBar(id="keys")

    def on_mount(self) -> None:
        self.call_after_refresh(self.reload)

    def reload(self) -> None:
        self.work = db.work(self.app.conn, self.work_id)
        if self.work is None:
            self.app.back()
            return
        w = self.work
        self.query_one(SqlStrip).sql = (
            f"SELECT * FROM works JOIN censorship_events USING (work_id) "
            f"LEFT JOIN translations USING (work_id) WHERE work_id = {self.work_id};")
        self.query_one(TopBar).set(f"{w['section']}  /  {w['title']}",
                                   f"{len(w['events'])} censorship records")
        self.versions = []
        if w["has_text"]:
            self.versions.append(("Original" + (f", {w['language']}" if w["language"] else ""), None))
        for t in w["translations"]:
            if t["has_text"]:
                self.versions.append((t["language"] + " translation", t["translation_id"]))
        if w["summary"]:
            self.versions.append(("Summary", "summary"))
        if not self.versions:
            self.versions.append(("Summary", "summary"))
        self.version = min(self.version, len(self.versions) - 1)
        self.render_card()
        self.load_text()
        keys = [("←→", "turn page"), ("t", "change text"), ("b", "add ban"), ("k", "remove ban"),
                ("e", "edit"), ("x", "delete"), ("esc", "back"), ("h", "home")]
        self.query_one(KeyBar).show(keys)

    def render_card(self) -> None:
        w = self.work
        t = Text()
        t.append_text(stamp(w["type"]))
        t.append(f"  {w['section']}\n\n", Style(color=color(KHAKI)))
        t.append(w["title"] + "\n", Style(bold=True, color=color(INK)))
        if w["writer"]:
            t.append(f"by {w['writer']}", Style(color=color(INK)))
            if w["writer_status"] and w["writer_status"] != "active":
                t.append(f"  ({w['writer_status']})", Style(color=color(STAMP), bold=True))
            t.append("\n")
        facts = [x for x in [w["outlet"], str(w["year_published"]) if w["year_published"] else None,
                             w["language"]] if x]
        if facts:
            t.append("   ".join(facts) + "\n", Style(color=color(INK_SOFT)))
        if w["country"]:
            t.append(f"About {w['country']}\n", Style(color=color(INK_SOFT)))
        t.append("\nCENSORSHIP RECORD\n", Style(bold=True, color=color(STAMP)))
        if not w["events"]:
            t.append("No records yet. Press b to add one.\n", Style(color=color(INK_SOFT)))
        for e in w["events"]:
            span = (f"{e['year_start'] or '?'}" + (f" to {e['year_end']}" if e["year_end"]
                                                   else " to now")) if e["year_start"] else "year unknown"
            t.append(f"#{e['event_no']} ", Style(color=color(KHAKI)))
            t.append(f"{e['country']}", Style(bold=True, color=color(INK)))
            t.append(f"  {span}\n", Style(color=color(INK_SOFT)))
            t.append(f"   {ACTION_LABELS.get(e['action'], e['action'])}, {e['reason']}",
                     Style(color=color(STAMP)))
            t.append("\n")
            if e["rank"]:
                t.append(f"   press freedom rank {e['rank']} of 180\n", Style(color=color(KHAKI)))
            if e["notes"]:
                for ln in textwrap.wrap(e["notes"], 32)[:3]:
                    t.append(f"   {ln}\n", Style(color=color(INK_SOFT), italic=True))
        t.append("\nTEXTS  (t to switch)\n", Style(bold=True, color=color(INK)))
        for i, (label, _) in enumerate(self.versions):
            mark = "> " if i == self.version else "  "
            t.append(mark + label + "\n",
                     Style(color=color(INK if i == self.version else INK_SOFT), bold=i == self.version))
        if w["read_url"]:
            t.append("\nREAD OR BUY\n", Style(bold=True, color=color(INK)))
            t.append(w["read_url"] + "\n", Style(color=color(INK_SOFT), link=w["read_url"]))
        if w["outlet_url"]:
            t.append("\nOUTLET\n", Style(bold=True, color=color(INK)))
            t.append(w["outlet_url"] + "\n", Style(color=color(INK_SOFT), link=w["outlet_url"]))
        self.query_one("#card-body", Static).update(t)

    FIRST_CHUNK = 12000        # characters fetched straight away; the rest follows

    def relayout(self) -> None:
        """The page changed size: set the type again only if the text box really changed."""
        pv = self.query_one(PageView)
        _, tw, _, th = pv.text_box()
        if (tw, th) != getattr(self, "_box", None):
            self.load_text(keep=pv.page / max(1, len(pv.pages)))

    def load_text(self, keep: float = 0.0) -> None:
        """Show the first pages at once from a substr() of the text, then lay out the rest
        of a long book in the background and swap it in without moving the reader."""
        pv = self.query_one(PageView)
        label, ref = self.versions[self.version]
        heading = f"{self.work['title'][:50]}  ({label})"
        _, tw, _, th = pv.text_box()
        self._box = (tw, th)
        self._token = getattr(self, "_token", 0) + 1
        if ref == "summary":
            body = self.work["summary"] or "No summary yet. Press e to write one."
            if not self.work["has_text"] and not any(t["has_text"] for t in self.work["translations"]):
                body += ("\n\nThis work is still under copyright, so its full text can't be "
                         "shown here.")
                if self.work["read_url"]:
                    body += f" You can find it at {self.work['read_url']}"
            pv.loading = False
            pv.set_text(heading, paginate(body, tw, th))
            return
        head, total = db.text_slice(self.app.conn, self.work_id, ref, 1, self.FIRST_CHUNK)
        if total <= len(head):                      # short enough to set in one go
            pages = paginate(head, tw, th)
            pv.loading = False
            pv.set_text(heading, pages, round(keep * len(pages)))
            return
        # Cut at the last paragraph break and drop the last page, which may be half full:
        # the pages before it come out exactly the same when the whole book is set.
        cut = head.rfind("\n\n")
        pages = paginate(head[:cut] if cut > 0 else head, tw, th)[:-1] or [["", "Opening the book..."]]
        if keep:                                    # resized mid-book: wait for the full set
            pages = [["", "Setting the type again..."]]
        pv.loading = True
        pv.set_text(heading, pages, 0)
        self._set_rest(heading, ref, tw, th, keep, self._token)

    @work(thread=True, exclusive=True, group="type")
    def _set_rest(self, heading: str, ref, tw: int, th: int, keep: float, token: int) -> None:
        body = db.text_of(self.app.conn, self.work_id, ref)
        pages = paginate(body, tw, th)
        self.app.call_from_thread(self._show_pages, heading, pages, keep, token)

    def _show_pages(self, heading, pages, keep, token) -> None:
        if token != self._token:                    # the reader changed text or size since
            return
        pv = self.query_one(PageView)
        page = round(keep * len(pages)) if keep else pv.page
        pv.loading = False
        pv.set_text(heading, pages, page)

    def action_turn(self, d: int) -> None:
        self.query_one(PageView).turn(d)

    def action_jump(self, n: int) -> None:
        pv = self.query_one(PageView)
        pv.page = n if n >= 0 else len(pv.pages) - 1
        pv.refresh()

    def action_next_version(self) -> None:
        if len(self.versions) < 2:
            self.notify("This work has only one text.")
            return
        self.version = (self.version + 1) % len(self.versions)
        self.render_card()
        self.load_text()

    def action_add_event(self) -> None:
        def done(n):
            if n:
                self.reload()
                self.notify(f"Censorship record #{n} added.")
        self.app.push_screen(EventForm(self.app.conn, self.work), done)

    def action_remove_event(self) -> None:
        events = self.work["events"]
        if not events:
            self.notify("This work has no censorship records to remove.")
            return
        items = [(f"#{e['event_no']}  {e['country']}  {e['year_start'] or '?'}",
                  e["event_no"], ACTION_LABELS.get(e["action"], "")) for e in events]

        def done(no):
            if no and no is not Picker.CANCEL:
                db.delete_event(self.app.conn, self.work_id, no)
                self.reload()
                self.notify(f"Censorship record #{no} removed.")
        self.app.push_screen(Picker("Remove which censorship record?", items), done)

    def action_edit(self) -> None:
        def done(wid):
            if wid:
                self.reload()
                self.notify("Changes saved.")
        self.app.push_screen(WorkForm(self.app.conn, self.work), done)

    def action_delete(self) -> None:
        self.app.confirm_delete(self.work_id, self.work["title"], after=self.app.back)


# ====================================================================== search

class SearchScreen(Screen):
    BINDINGS = [
        Binding("escape", "app.back"), Binding("ctrl+s", "shelve"),
        Binding("down", "to_results", show=False),
    ]

    def compose(self) -> ComposeResult:
        yield TopBar(id="top")
        yield SqlStrip(id="sql")
        with Vertical(id="search"):
            yield Static("Search the catalog", id="search-title")
            yield Static("Titles, writers, countries, summaries and every word of the full texts.",
                         id="search-sub")
            yield Input(placeholder="Try Orwell, Iran, snowball or freedom", id="q")
            yield Static("", id="search-count")
            yield OptionList(id="results")
        yield KeyBar(id="keys")

    def on_mount(self) -> None:
        self.query_one(TopBar).set("Search", "")
        self.query_one(KeyBar).show([("type", "search"), ("↓", "results"), ("enter", "read"),
                                     ("ctrl+s", "show on the shelves"), ("esc", "back")])
        self.results = []
        self.query_one("#q", Input).focus()
        self._timer = None

    @on(Input.Changed, "#q")
    def _changed(self, event: Input.Changed) -> None:
        if self._timer:
            self._timer.stop()
        self._timer = self.set_timer(0.25, lambda: self.run_search(event.value))

    @on(Input.Submitted, "#q")
    def _submitted(self, event: Input.Submitted) -> None:
        if self.results:
            self.action_to_results()

    @work(thread=True, exclusive=True)
    def run_search(self, text: str) -> None:
        results, q = db.search(self.app.conn, text)
        self.app.call_from_thread(self._show, text, results, q)

    def _show(self, text: str, results, q) -> None:
        self.results = results
        self.query_one(SqlStrip).sql = q.shown
        ol = self.query_one(OptionList)
        ol.clear_options()
        count = self.query_one("#search-count", Static)
        if not text.strip():
            count.update("")
            return
        if not results:
            count.update(Text(f'Nothing matches "{text}". Check the spelling, or try a shorter word.',
                              Style(color=color(STAMP))))
            return
        more = " (showing the first 200)" if len(results) >= 200 else ""
        count.update(Text(f"{len(results)} works{more}. Enter opens one; ctrl+s puts them all on "
                          f"the shelves.", Style(color=color(INK_SOFT))))
        width = max(40, self.size.width - 14)
        opts = []
        for i, r in enumerate(results):
            line = Text(no_wrap=True, overflow="ellipsis")
            line.append_text(stamp(r["type"]))
            line.append(" ")
            line.append_text(_highlight(r["title"], text, Style(bold=True, color=color(INK))))
            line.append(f"   {r['writer'] or ''}", Style(color=color(INK_SOFT)))
            if r["banned_in"]:
                line.append(f"   {r['banned_in']}", Style(color=color(STAMP)))
            line.truncate(width)
            snip = Text("   ", no_wrap=True, overflow="ellipsis")
            snip.append(f"found in {r['matched_in']}: ", Style(color=color(KHAKI)))
            snip.append_text(_highlight(r["snippet"] or "", text, Style(color=color(INK_SOFT))))
            snip.truncate(width)
            opts.append(Option(Text.assemble(line, "\n", snip), id=str(i)))
        ol.add_options(opts)

    def action_to_results(self) -> None:
        ol = self.query_one(OptionList)
        if ol.option_count:
            ol.focus()
            if ol.highlighted is None:
                ol.highlighted = 0

    @on(OptionList.OptionSelected, "#results")
    def _open(self, event: OptionList.OptionSelected) -> None:
        r = self.results[int(event.option.id)]
        self.app.go(lambda: ReaderScreen(r["work_id"]))

    def action_shelve(self) -> None:
        if not self.results:
            self.notify("Search for something first.")
            return
        q = self.query_one("#q", Input).value.strip()
        f = db.Filters(work_ids=[r["work_id"] for r in self.results], query=q)
        self.app.go(lambda: ShelfScreen(f))


def _highlight(s: str, term: str, base: Style) -> Text:
    t = Text(s, base)
    if term.strip():
        t.highlight_words([term.strip()], Style(bgcolor=color(SUNSET), bold=True),
                          case_sensitive=False)
    return t


# ====================================================================== about

class AboutArt(PixelView):
    FPS = 6

    def paint(self, c: Canvas, t: float) -> None:
        art.sky(c, random.Random(9))
        gy = c.h - 3
        art.ground(c, gy)
        bw = min(c.w - 4, 110)
        art.facade(c, (c.w - bw) // 2, 2, bw, gy - 2, t)


class AboutScreen(Screen):
    BINDINGS = [Binding("escape", "app.back"), Binding("h", "app.home")]

    def compose(self) -> ComposeResult:
        yield TopBar(id="top")
        yield SqlStrip(id="sql")
        yield AboutArt(id="about-art")
        with Horizontal(id="about"):
            yield Static("", id="about-left", classes="about-col")
            yield Static("", id="about-right", classes="about-col")
        yield KeyBar(id="keys")

    def on_mount(self) -> None:
        n = db.counts(self.app.conn)
        self.query_one(TopBar).set("About us", "")
        self.query_one(SqlStrip).sql = "SELECT COUNT(*) FROM works; SELECT COUNT(*) FROM countries; ..."
        self.query_one(KeyBar).show([("esc", "back"), ("h", "home")])
        h = Style(bold=True, color=color(STAMP))
        body = Style(color=color(INK))
        soft = Style(color=color(INK_SOFT))
        left = Text()
        left.append("WHAT THIS IS\n", h)
        left.append("Forbidden Shelf is a library of writing that governments tried to stop people "
                    "from reading: banned books, and journalism that was blocked, removed, or got "
                    "its writer jailed, exiled or killed.\n\n", body)
        left.append("It follows The Uncensored Library, which Reporters Without Borders built "
                    "inside Minecraft in 2020, because the game is open in countries that block "
                    "independent news. Their articles are here, with the books banned by "
                    "governments since the Roman Empire.\n", body)
        right = Text()
        right.append("ON THE SHELVES\n", h)
        right.append(f"{n['book']} books, {n['article']} articles and {n['report']} reports\n", body)
        right.append(f"{n['censorship_events']} censorship records from "
                     f"{n['censoring_countries']} governments\n", body)
        right.append(f"{n['writers']} writers, {n['outlets']} news outlets, "
                     f"{n['languages']} languages, {n['translations']} translations\n", body)
        right.append(f"{n['readable']} works to read in full\n\n", body)
        right.append("WHERE IT COMES FROM\n", h)
        right.append("The Uncensored Library by RSF, BlockWorks and DDB Germany. Wikipedia's list "
                     "of books banned by governments, and Wikidata. Full texts from Project "
                     "Gutenberg. Pixel font: Spleen by Frederic Cambus.\n", soft)
        right.append("A COMP 320 project, stored in SQLite with 7 tables.", soft)
        self.query_one("#about-left", Static).update(left)
        self.query_one("#about-right", Static).update(right)

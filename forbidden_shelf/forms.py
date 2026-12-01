"""Pop-up boxes: the add/edit form, the ban record form, pickers and the delete check."""
from __future__ import annotations

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.suggester import SuggestFromList
from textual.widgets import Button, Input, Label, OptionList, Select, Static, TextArea
from textual.widgets.option_list import Option

from . import db

ACTION_LABELS = {
    "banned": "Banned", "blocked": "Blocked online", "removed": "Removed",
    "outlet_shut_down": "Outlet shut down", "writer_jailed": "Writer jailed",
    "writer_exiled": "Writer exiled", "writer_killed": "Writer killed", "other": "Other",
}


class Field(Vertical):
    """A label, its input and a line for its error message."""

    DEFAULT_CSS = """
    Field { height: auto; margin: 0 0 0 0; }
    Field > .row { height: 1; }
    Field Label { width: 14; color: #6E604C; }
    Field .err { color: #A8402F; height: auto; padding-left: 14; display: none; }
    Field .err.-show { display: block; }
    """

    def __init__(self, label: str, widget, name: str):
        super().__init__(id=f"f-{name}")
        self.label, self.widget, self.key = label, widget, name

    def compose(self) -> ComposeResult:
        with Horizontal(classes="row"):
            yield Label(self.label)
            yield self.widget
        yield Static("", classes="err", id=f"err-{self.key}")

    def error(self, message: str | None) -> None:
        err = self.query_one(".err", Static)
        err.update(message or "")
        err.set_class(bool(message), "-show")
        self.set_class(bool(message), "-invalid")


class FormBase(ModalScreen):
    BINDINGS = [Binding("escape", "cancel", "Cancel"), Binding("ctrl+s", "save", "Save")]

    def action_cancel(self) -> None:
        self.dismiss(None)

    def values(self) -> dict:
        out = {}
        for f in self.query(Field):
            w = f.widget
            if isinstance(w, TextArea):
                out[f.key] = w.text
            elif isinstance(w, Select):
                out[f.key] = "" if w.value is Select.BLANK else w.value
            else:
                out[f.key] = w.value
        return out

    def show_errors(self, errors: dict[str, str]) -> None:
        first = None
        for f in self.query(Field):
            msg = errors.get(f.key)
            f.error(msg)
            if msg and first is None:
                first = f
        general = errors.get("form")
        note = self.query_one("#form-note", Static)
        if general:
            note.update(Text(general, style="bold #A8402F"))
        elif errors:
            n = len(errors)
            note.update(Text(f"{n} field{'s' if n > 1 else ''} to fix before saving.",
                             style="bold #A8402F"))
        if first is not None:
            first.widget.focus()

    @on(Button.Pressed, "#save")
    def _save_pressed(self) -> None:
        self.action_save()

    @on(Button.Pressed, "#cancel")
    def _cancel_pressed(self) -> None:
        self.action_cancel()


class WorkForm(FormBase):
    """Add a new work (with its first ban record) or edit an existing one."""

    def __init__(self, conn, work: dict | None = None):
        super().__init__()
        self.conn, self.work = conn, work

    def compose(self) -> ComposeResult:
        w = self.work or {}
        countries = db.names(self.conn, "countries")
        sugg = lambda items: SuggestFromList(items, case_sensitive=False)
        editing = self.work is not None
        with Vertical(id="form"):
            yield Static("Edit this work" if editing else "Add a work to the shelves",
                         classes="form-title")
            with Horizontal(id="cols"):
                with Vertical(classes="col"):
                    yield Static("The work", classes="col-title")
                    yield Field("Type", Select([(t.capitalize(), t) for t in db.TYPES],
                                               value=w.get("type", "book"), allow_blank=False,
                                               compact=True), "type")
                    yield Field("Title", Input(w.get("title", ""), compact=True), "title")
                    yield Field("Writer", Input(w.get("writer") or "", compact=True,
                                                suggester=sugg(db.names(self.conn, "writers"))),
                                "writer")
                    yield Field("Published", Input(str(w.get("year_published") or ""),
                                                   placeholder="year", compact=True),
                                "year_published")
                    yield Field("Language", Input(w.get("language") or "", compact=True,
                                                  suggester=sugg(db.names(self.conn, "languages"))),
                                "language")
                    yield Field("About", Input(w.get("country") or "", compact=True,
                                               placeholder="country it is about",
                                               suggester=sugg(countries)), "country")
                    yield Field("Outlet", Input(w.get("outlet") or "", compact=True,
                                                suggester=sugg(db.names(self.conn, "outlets"))),
                                "outlet")
                    yield Field("Genre", Input(w.get("genre") or "", compact=True,
                                               placeholder="Novel, Non-fiction, Poems..."), "genre")
                    yield Field("Read link", Input(w.get("read_url") or "", compact=True,
                                                   placeholder="https://"), "read_url")
                with Vertical(classes="col"):
                    if editing:
                        yield Static("Summary", classes="col-title")
                    else:
                        yield Static("First censorship record", classes="col-title")
                        yield Field("Censored in", Input("", compact=True,
                                                         suggester=sugg(countries)), "ban_country")
                        yield Field("What happened", Select(
                            [(v, k) for k, v in ACTION_LABELS.items()], value="banned",
                            allow_blank=False, compact=True), "action")
                        yield Field("Reason", Select([(r.capitalize(), r) for r in db.REASONS],
                                                     value="political", allow_blank=False,
                                                     compact=True), "reason")
                        yield Field("From", Input("", placeholder="year", compact=True),
                                    "year_start")
                        yield Field("Until", Input("", placeholder="empty if still banned",
                                                   compact=True), "year_end")
                        yield Field("Notes", Input("", compact=True), "notes")
                    yield Field("Summary", TextArea(w.get("summary") or "", soft_wrap=True,
                                                    compact=True, id="summary"), "summary")
            yield Static("", id="form-note")
            with Horizontal(classes="buttons"):
                yield Button("Save changes" if editing else "Add to the shelves", id="save",
                             compact=True)
                yield Button("Cancel", id="cancel", compact=True)
            yield Static(Text.assemble(("ctrl+s", "bold"), " save   ", ("esc", "bold"),
                                       " cancel   ", ("tab", "bold"), " next field   ",
                                       ("→", "bold"), " accept a suggestion"), classes="form-keys")

    def on_mount(self) -> None:
        self.query_one("#f-title Input", Input).focus()

    def action_save(self) -> None:
        data = self.values()
        try:
            if self.work:
                db.update_work(self.conn, self.work["work_id"], data)
                self.dismiss(self.work["work_id"])
            else:
                event = {k: data.get(k) for k in
                         ("ban_country", "action", "reason", "year_start", "year_end", "notes")}
                errors = {}
                try:
                    db.validate_work(self.conn, data)
                except db.ValidationError as e:
                    errors.update(e.errors)
                try:
                    db.validate_event(self.conn, event)
                except db.ValidationError as e:
                    errors.update(e.errors)
                if errors:
                    raise db.ValidationError(errors)
                self.dismiss(db.create_work(self.conn, data, event))
        except db.ValidationError as e:
            self.show_errors(e.errors)


class EventForm(FormBase):
    """Add a censorship record to a work."""

    def __init__(self, conn, work: dict):
        super().__init__()
        self.conn, self.work = conn, work

    def compose(self) -> ComposeResult:
        sugg = SuggestFromList(db.names(self.conn, "countries"), case_sensitive=False)
        with Vertical(id="form", classes="narrow"):
            yield Static("Add a censorship record", classes="form-title")
            yield Static(Text(self.work["title"], style="italic #6E604C"), classes="col-title")
            yield Field("Censored in", Input("", compact=True, suggester=sugg), "ban_country")
            yield Field("What happened", Select([(v, k) for k, v in ACTION_LABELS.items()],
                                                value="banned", allow_blank=False, compact=True),
                        "action")
            yield Field("Reason", Select([(r.capitalize(), r) for r in db.REASONS],
                                         value="political", allow_blank=False, compact=True),
                        "reason")
            yield Field("From", Input("", placeholder="year", compact=True), "year_start")
            yield Field("Until", Input("", placeholder="empty if still in effect", compact=True),
                        "year_end")
            yield Field("Notes", Input("", compact=True), "notes")
            yield Static("", id="form-note")
            with Horizontal(classes="buttons"):
                yield Button("Add the record", id="save", compact=True)
                yield Button("Cancel", id="cancel", compact=True)

    def on_mount(self) -> None:
        self.query_one("#f-ban_country Input", Input).focus()

    def action_save(self) -> None:
        try:
            n = db.add_event(self.conn, self.work["work_id"], self.values())
            self.dismiss(n)
        except db.ValidationError as e:
            self.show_errors(e.errors)


class Picker(ModalScreen):
    """A filterable list: type to narrow it, Enter to pick. Esc returns Picker.CANCEL."""

    CANCEL = object()

    BINDINGS = [Binding("escape", "cancel", "Cancel")]

    def __init__(self, title: str, items: list[tuple[str, object, str]], allow_custom=None,
                 placeholder: str = "Type to narrow the list"):
        """items: (label, value, right-hand note). allow_custom(text) -> value or raises ValueError."""
        super().__init__()
        self.title_text, self.items = title, items
        self.allow_custom = allow_custom
        self.placeholder = placeholder

    def compose(self) -> ComposeResult:
        with Vertical(id="picker"):
            yield Static(self.title_text, classes="form-title")
            yield Input(placeholder=self.placeholder, compact=True, id="pick-filter")
            yield OptionList(id="pick-list")
            yield Static("", id="pick-note")

    def on_mount(self) -> None:
        self._fill("")
        self.query_one("#pick-filter", Input).focus()

    def _fill(self, text: str) -> None:
        ol = self.query_one(OptionList)
        ol.clear_options()
        t = text.lower().strip()
        self._shown = [it for it in self.items if t in it[0].lower()] if t else list(self.items)
        width = max([len(it[0]) for it in self._shown] + [10])
        ol.add_options([Option(Text.assemble((label.ljust(width + 2), "#3B2F23"),
                                             (note, "#9D9679")), id=str(i))
                        for i, (label, _, note) in enumerate(self._shown)])
        if self._shown:
            ol.highlighted = 0

    @on(Input.Changed, "#pick-filter")
    def _changed(self, event: Input.Changed) -> None:
        self._fill(event.value)
        self.query_one("#pick-note", Static).update("")

    @on(Input.Submitted, "#pick-filter")
    def _submitted(self, event: Input.Submitted) -> None:
        ol = self.query_one(OptionList)
        if self._shown and ol.highlighted is not None:
            self.dismiss(self._shown[ol.highlighted][1])
        elif self.allow_custom:
            try:
                self.dismiss(self.allow_custom(event.value))
            except ValueError as e:
                self.query_one("#pick-note", Static).update(Text(str(e), style="bold #A8402F"))
        else:
            self.query_one("#pick-note", Static).update(
                Text("Nothing matches. Try fewer letters.", style="bold #A8402F"))

    @on(OptionList.OptionSelected)
    def _picked(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(self._shown[int(event.option.id)][1])

    def on_key(self, event) -> None:
        ol = self.query_one(OptionList)
        if event.key in ("down", "up") and self.focused is self.query_one("#pick-filter"):
            if ol.option_count:
                cur = ol.highlighted or 0
                ol.highlighted = max(0, min(ol.option_count - 1, cur + (1 if event.key == "down" else -1)))
            event.stop()

    def action_cancel(self) -> None:
        self.dismiss(Picker.CANCEL)


class Confirm(ModalScreen[bool]):
    BINDINGS = [Binding("escape,n", "no", "Keep"), Binding("y", "yes", "Delete")]

    def __init__(self, title: str, body: Text | str, yes: str, no: str):
        super().__init__()
        self.t, self.body, self.yes, self.no = title, body, yes, no

    def compose(self) -> ComposeResult:
        with Vertical(id="confirm"):
            yield Static(self.t, classes="form-title danger")
            yield Static(self.body, id="confirm-body")
            with Horizontal(classes="buttons"):
                yield Button(f"{self.yes} (y)", id="yes", compact=True, classes="danger")
                yield Button(f"{self.no} (n)", id="no", compact=True)

    def on_mount(self) -> None:
        self.query_one("#no", Button).focus()

    @on(Button.Pressed, "#yes")
    def action_yes(self) -> None:
        self.dismiss(True)

    @on(Button.Pressed, "#no")
    def action_no(self) -> None:
        self.dismiss(False)

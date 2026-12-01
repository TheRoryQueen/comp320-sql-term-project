"""The Forbidden Shelf app: screen navigation, the drip transition and deleting."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from rich.style import Style
from rich.text import Text
from textual.app import App
from textual.binding import Binding

from . import db
from .forms import Confirm
from .pixels import INK, INK_SOFT, STAMP, color
from .screens import HomeScreen
from .transition import DripScreen, capture


class ForbiddenShelf(App):
    CSS_PATH = "app.tcss"
    TITLE = "Forbidden Shelf"
    BINDINGS = [Binding("ctrl+q", "quit", "Quit", priority=True)]
    ENABLE_COMMAND_PALETTE = False

    def __init__(self, db_path: Path | str = db.DB_PATH, motion: bool = True):
        super().__init__()
        self.conn: sqlite3.Connection = db.connect(db_path)
        self.motion = motion and not os.environ.get("FORBIDDEN_SHELF_CALM")

    def get_default_screen(self):
        return HomeScreen()

    # navigation, always through the drip
    def _transition(self, change) -> None:
        if not self.motion or isinstance(self.screen, DripScreen):
            change()
            return
        old = capture(self.screen, self.size)
        change()
        if old:
            self.push_screen(DripScreen(old, lambda: None))

    def go(self, make_screen) -> None:
        self._transition(lambda: self.push_screen(make_screen()))

    def back(self) -> None:
        if len(self.screen_stack) > 1:
            self._transition(self.pop_screen)

    def action_back(self) -> None:
        self.back()

    def action_home(self) -> None:
        if len(self.screen_stack) <= 1:
            return

        def change():
            while len(self.screen_stack) > 1:
                self.pop_screen()
        self._transition(change)

    def confirm_delete(self, work_id: int, title: str, after=None) -> None:
        n = db.delete_preview(self.conn, work_id)
        body = Text()
        body.append(title + "\n\n", Style(bold=True, color=color(INK)))
        extra = []
        if n["events"]:
            extra.append(f"{n['events']} censorship record{'s' if n['events'] != 1 else ''}")
        if n["translations"]:
            extra.append(f"{n['translations']} translation{'s' if n['translations'] != 1 else ''}")
        if extra:
            body.append("This also deletes its " + " and ".join(extra) + ". ",
                        Style(color=color(STAMP)))
        body.append("You can't undo this.", Style(color=color(INK_SOFT)))

        def done(yes: bool) -> None:
            if not yes:
                return
            try:
                db.delete_work(self.conn, work_id)
            except (LookupError, sqlite3.Error) as e:
                self.notify(str(e), severity="error")
                return
            self.notify(f"Deleted {title[:40]}.")
            if after:
                after()
        self.push_screen(Confirm("Delete this work?", body, "Delete it", "Keep it"), done)

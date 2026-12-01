"""The app's way into the database.

The SQL itself is in queries/*.sql (views.sql, catalog.sql, edits.sql); this module runs
those named queries, checks form input before it reaches the database, and gives each
screen a short readable version of its query for the SQL strip at the top.
The screens never write SQL themselves: they call these functions.
"""
from __future__ import annotations

import datetime
import re
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

from .queries import Q, read_sql_file

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "forbidden_shelf.db"
THIS_YEAR = datetime.date.today().year

TYPES = ["book", "article", "report"]
ACTIONS = ["banned", "blocked", "removed", "outlet_shut_down", "writer_jailed",
           "writer_exiled", "writer_killed", "other"]
REASONS = ["political", "religious", "obscenity", "other"]
STATUSES = ["active", "exiled", "imprisoned", "killed", "deceased"]

# Shelf sections, in the order they stand in the library (section_position in the
# catalog view, queries/views.sql, holds the same order for the ORDER BY).
SECTIONS = ["Journalism", "Fiction", "Nonfiction", "Lives and memoirs", "Poetry and drama",
            "Religion", "Other books", "Memorials", "Press freedom reports"]


class ValidationError(Exception):
    """Raised with {field: message} when a form can't be saved."""

    def __init__(self, errors: dict[str, str]):
        super().__init__("; ".join(errors.values()))
        self.errors = errors


@dataclass
class Filters:
    """What the shelves are filtered by. Every field is optional."""
    country_id: int | None = None
    country: str = ""
    writer_id: int | None = None
    writer: str = ""
    year_from: int | None = None
    year_to: int | None = None
    section: str = ""
    query: str = ""                       # a search put on the shelves

    def active(self) -> bool:
        return any([self.country_id, self.writer_id, self.year_from is not None,
                    self.year_to is not None, self.section, self.query])

    def chips(self) -> list[str]:
        out = []
        if self.query:
            out.append(f'search "{self.query}"')
        if self.section:
            out.append(self.section)
        if self.country:
            out.append(f"censored in {self.country}")
        if self.writer:
            out.append(f"by {self.writer}")
        if self.year_from is not None or self.year_to is not None:
            out.append(f"censored {self.year_from or '...'}-{self.year_to or 'now'}")
        return out


@dataclass
class Query:
    sql: str
    params: list = field(default_factory=list)
    shown: str = ""          # the readable one-liner for the SQL strip


def connect(path: Path | str = DB_PATH) -> sqlite3.Connection:
    if not Path(path).exists():
        raise FileNotFoundError(path)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(read_sql_file("views.sql"))   # make sure the catalog view is current
    return conn


def _quote(value) -> str:
    return str(value) if isinstance(value, int) else "'" + str(value).replace("'", "''") + "'"


# ---------------------------------------------------------------- read

def catalog_query(f: Filters) -> Query:
    """The shelves query with its parameters; a filter left empty is passed as NULL."""
    year_on = f.year_from is not None or f.year_to is not None
    params = {
        "section": f.section or None,
        "writer_id": f.writer_id or None,
        "country_id": f.country_id or None,
        # an open-ended range ("from 1990", "up to 1950") gets a far-off other end
        "year_from": (f.year_from if f.year_from is not None else 0) if year_on else None,
        "year_to": (f.year_to if f.year_to is not None else 9999) if year_on else None,
        "q": f"%{f.query}%" if f.query else None,
    }
    shown = []
    if f.section:
        shown.append(f"section = {_quote(f.section)}")
    if f.country_id:
        shown.append(f"censored_in = {_quote(f.country)}")
    if f.writer_id:
        shown.append(f"writer = {_quote(f.writer)}")
    if year_on:
        shown.append(f"year_censored BETWEEN {f.year_from or '...'} AND {f.year_to or THIS_YEAR}")
    if f.query:
        shown.append(f"matches {_quote('%' + f.query + '%')}")
    text = "SELECT title, writer, section FROM catalog"
    if shown:
        text += " WHERE " + " AND ".join(shown)
    return Query(Q["catalog"], params, text + " ORDER BY section, title;")


def catalog(conn, f: Filters) -> tuple[list[sqlite3.Row], Query]:
    q = catalog_query(f)
    return conn.execute(q.sql, q.params).fetchall(), q


def search(conn, text: str, limit: int = 200) -> tuple[list[dict], Query]:
    """Titles, writers, outlets, countries, summaries and full texts, best matches first."""
    text = text.strip()
    if not text:
        return [], Query("", [], "")
    like = f"%{text}%"
    rows = conn.execute(Q["search"], {"q": like, "limit": limit}).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["snippet"] = _snippet(conn, d, text)
        out.append(d)
    shown = (f"SELECT title FROM catalog WHERE title LIKE {_quote(like)} OR writer LIKE ... "
             f"OR full_text LIKE {_quote(like)} LIMIT {limit};")
    return out, Query(Q["search"], {"q": like, "limit": limit}, shown)


def _snippet(conn, row: dict, text: str, width: int = 90) -> str:
    """A line of context around the match, for the search results."""
    if row["matched_in"] in ("title", "writer", "country"):
        source = row.get("summary") or conn.execute(
            Q["text_opening"], {"work_id": row["work_id"]}).fetchone()[0]
        return _clip(source, width)
    if row["matched_in"] == "summary":
        source = row["summary"] or ""
    else:
        r = conn.execute(Q["work_text_or_blank"], {"work_id": row["work_id"]}).fetchone()
        source = r["t"]
        if text.lower() not in source.lower():
            r = conn.execute(Q["matching_translation"],
                             {"work_id": row["work_id"], "q": f"%{text}%"}).fetchone()
            source = r["t"] if r else ""
    i = source.lower().find(text.lower())
    if i < 0:
        return _clip(source, width)
    start = max(0, i - width // 3)
    piece = " ".join(source[start:start + width].split())
    return ("..." if start else "") + piece + "..."


def _clip(s: str, width: int) -> str:
    s = " ".join((s or "").split())
    return s if len(s) <= width else s[: width - 3].rsplit(" ", 1)[0] + "..."


def work(conn, work_id: int) -> dict | None:
    key = {"work_id": work_id}
    r = conn.execute(Q["work"], key).fetchone()
    if r is None:
        return None
    d = dict(r)
    d["has_text"] = d.pop("full_text") is not None
    d["events"] = [dict(e) for e in conn.execute(Q["work_events"], key)]
    d["translations"] = [dict(t) for t in conn.execute(Q["work_translations"], key)]
    return d


def text_of(conn, work_id: int, translation_id: int | None = None) -> str:
    if translation_id is None:
        r = conn.execute(Q["work_text"], {"work_id": work_id}).fetchone()
    else:
        r = conn.execute(Q["translation_text"], {"translation_id": translation_id}).fetchone()
    return (r[0] if r else None) or ""


def text_slice(conn, work_id: int, translation_id: int | None = None,
               start: int = 1, length: int = 12000) -> tuple[str, int]:
    """Part of a text, cut out by SQLite's substr(), and the length of the whole text."""
    if translation_id is None:
        r = conn.execute(Q["work_text_slice"],
                         {"work_id": work_id, "start": start, "length": length}).fetchone()
    else:
        r = conn.execute(Q["translation_text_slice"],
                         {"translation_id": translation_id, "start": start, "length": length}).fetchone()
    if not r or r[0] is None:
        return "", 0
    return r[0], r[1]


def counts(conn) -> dict[str, int]:
    return dict(conn.execute(Q["library_counts"]).fetchone())


def countries_with_counts(conn) -> list[tuple[int, str, int]]:
    return [tuple(r) for r in conn.execute(Q["countries_with_counts"])]


def writers_with_counts(conn) -> list[tuple[int, str, int]]:
    return [tuple(r) for r in conn.execute(Q["writers_with_counts"])]


def section_counts(conn) -> dict[str, int]:
    return {s: n for s, n in conn.execute(Q["section_counts"])}


_NAMES = {"countries": "country_names", "languages": "language_names",
          "writers": "writer_names", "outlets": "outlet_names"}
_FIND = {"countries": "find_country", "languages": "find_language",
         "writers": "find_writer", "outlets": "find_outlet"}


def names(conn, table: str) -> list[str]:
    return [r[0] for r in conn.execute(Q[_NAMES[table]])]


# ---------------------------------------------------------------- validation

def _int_or_none(value, field_name: str, errors: dict, lo=1000, hi=THIS_YEAR, label="year"):
    value = (str(value) if value is not None else "").strip()
    if not value:
        return None
    if not re.fullmatch(r"-?\d+", value):
        errors[field_name] = f"Write the {label} as digits, such as 1984."
        return None
    n = int(value)
    if not lo <= n <= hi:
        errors[field_name] = f"Write a {label} between {lo} and {hi}."
        return None
    return n


def _lookup(conn, table: str, name: str):
    r = conn.execute(Q[_FIND[table]], {"name": name.strip()}).fetchone()
    return r[0] if r else None


def validate_work(conn, data: dict, work_id: int | None = None) -> dict:
    """Check a work form. Returns the clean values or raises ValidationError."""
    e: dict[str, str] = {}
    clean: dict = {}
    t = (data.get("type") or "").strip()
    if t not in TYPES:
        e["type"] = "Pick book, article or report."
    clean["type"] = t
    title = " ".join((data.get("title") or "").split())
    if not title:
        e["title"] = "Write the title."
    elif len(title) > 300:
        e["title"] = "Keep the title under 300 characters."
    clean["title"] = title

    writer = " ".join((data.get("writer") or "").split())
    if not writer and t != "report":
        e["writer"] = "Write the writer's name. Reports can leave it empty."
    clean["writer"] = writer

    for key, table, msg in [
        ("country", "countries", "Pick a country from the list, such as Iran."),
        ("language", "languages", "Pick a language from the list, or leave it empty."),
        ("outlet", "outlets", "Pick an outlet from the list, or leave it empty."),
    ]:
        name = (data.get(key) or "").strip()
        clean[key + "_id"] = None
        if name:
            found = _lookup(conn, table, name)
            if found is None:
                e[key] = msg
            clean[key + "_id"] = found

    clean["year_published"] = _int_or_none(data.get("year_published"), "year_published", e)
    clean["genre"] = (data.get("genre") or "").strip() or None
    summary = (data.get("summary") or "").strip()
    clean["summary"] = summary or None
    if not summary and t in ("book", "article"):
        has_text = work_id is not None and conn.execute(
            Q["work_has_text"], {"work_id": work_id}).fetchone()[0]
        if not has_text:
            e["summary"] = "Write a short summary. Every book and article needs one."
    url = (data.get("read_url") or "").strip()
    if url and not re.match(r"https?://\S+\.\S+", url):
        e["read_url"] = "Write a link that starts with https://"
    clean["read_url"] = url or None

    if not e and writer:
        existing = _lookup(conn, "writers", writer)
        dupe = conn.execute(Q["duplicate_work"], {"type": t, "title": title, "writer_id": existing,
                                               "work_id": work_id}).fetchone()
        if existing and dupe:
            e["title"] = f"{writer} already has a {t} with this title on the shelves."
    if e:
        raise ValidationError(e)
    return clean


def validate_event(conn, data: dict) -> dict:
    e: dict[str, str] = {}
    clean = {}
    country = (data.get("ban_country") or "").strip()
    clean["country_id"] = _lookup(conn, "countries", country) if country else None
    if not country:
        e["ban_country"] = "Write the country that censored it."
    elif clean["country_id"] is None:
        e["ban_country"] = "Pick a country from the list, such as Russia."
    action = data.get("action") or ""
    if action not in ACTIONS:
        e["action"] = "Pick what happened."
    reason = data.get("reason") or ""
    if reason not in REASONS:
        e["reason"] = "Pick a reason."
    clean["action"], clean["reason"] = action, reason
    clean["year_start"] = _int_or_none(data.get("year_start"), "year_start", e)
    clean["year_end"] = _int_or_none(data.get("year_end"), "year_end", e)
    if clean["year_end"] is not None and clean["year_start"] is None and "year_start" not in e:
        e["year_start"] = "Write the start year too, or leave both empty."
    if (clean["year_start"] is not None and clean["year_end"] is not None
            and clean["year_end"] < clean["year_start"]):
        e["year_end"] = "The end year has to be the same as or after the start year."
    clean["notes"] = (data.get("notes") or "").strip() or None
    if e:
        raise ValidationError(e)
    return clean


# ---------------------------------------------------------------- create / update / delete

def _writer_id(conn, name: str):
    if not name:
        return None
    found = _lookup(conn, "writers", name)
    if found:
        return found
    return conn.execute(Q["add_writer"], {"name": name}).lastrowid


def _work_params(conn, w: dict) -> dict:
    return {"type": w["type"], "title": w["title"], "writer_id": _writer_id(conn, w["writer"]),
            "outlet_id": w["outlet_id"], "country_id": w["country_id"],
            "year_published": w["year_published"], "language_id": w["language_id"],
            "genre": w["genre"], "summary": w["summary"], "read_url": w["read_url"]}


def create_work(conn, data: dict, event: dict | None = None) -> int:
    """Insert a work and, optionally, its first censorship event, in one transaction."""
    w = validate_work(conn, data)
    ev = validate_event(conn, event) if event else None
    try:
        with conn:
            wid = conn.execute(Q["add_work"], _work_params(conn, w)).lastrowid
            if ev:
                _insert_event(conn, wid, ev)
    except sqlite3.IntegrityError as exc:
        raise ValidationError({"form": friendly(exc)}) from exc
    return wid


def update_work(conn, work_id: int, data: dict) -> None:
    w = validate_work(conn, data, work_id)
    try:
        with conn:
            conn.execute(Q["update_work"], dict(_work_params(conn, w), work_id=work_id))
    except sqlite3.IntegrityError as exc:
        raise ValidationError({"form": friendly(exc)}) from exc


def _insert_event(conn, work_id: int, ev: dict) -> int:
    n = conn.execute(Q["next_event_no"], {"work_id": work_id}).fetchone()[0]
    conn.execute(Q["add_event"], {"work_id": work_id, "event_no": n, "country_id": ev["country_id"],
                               "action": ev["action"], "reason": ev["reason"],
                               "year_start": ev["year_start"], "year_end": ev["year_end"],
                               "notes": ev["notes"]})
    return n


def add_event(conn, work_id: int, data: dict) -> int:
    ev = validate_event(conn, data)
    try:
        with conn:
            return _insert_event(conn, work_id, ev)
    except sqlite3.IntegrityError as exc:
        raise ValidationError({"form": friendly(exc)}) from exc


def delete_event(conn, work_id: int, event_no: int) -> None:
    with conn:
        conn.execute(Q["delete_event"], {"work_id": work_id, "event_no": event_no})


def delete_preview(conn, work_id: int) -> dict:
    """What a delete would take with it (ON DELETE CASCADE), for the confirm box."""
    return dict(conn.execute(Q["delete_preview"], {"work_id": work_id}).fetchone())


def delete_work(conn, work_id: int) -> None:
    with conn:
        cur = conn.execute(Q["delete_work"], {"work_id": work_id})
        if cur.rowcount == 0:
            raise LookupError("That work is no longer on the shelves.")


def friendly(exc: sqlite3.Error) -> str:
    """Turn a constraint error into a sentence a person can act on."""
    msg = str(exc)
    if "UNIQUE" in msg and "works" in msg:
        return "This writer already has a work with this title."
    if "CHECK" in msg and "year_end" in msg:
        return "The end year has to be the same as or after the start year."
    if "CHECK" in msg and "summary" in msg:
        return "Every book and article needs a summary."
    if "FOREIGN KEY" in msg:
        return "Something this depends on was deleted. Go back and try again."
    if "CHECK" in msg:
        return "One of the values is outside what the database allows."
    return "The database refused the change: " + msg

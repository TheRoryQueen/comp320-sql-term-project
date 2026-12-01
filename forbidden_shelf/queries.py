"""Loads the SQL in queries/*.sql, so no SQL has to be written inside the Python.

Each file holds named statements, each one under a header comment:

    -- name: country_id
    -- The id of a country, looked up by name.
    SELECT country_id FROM countries WHERE name = :name;

Python then runs it by name:  conn.execute(Q.country_id, {"name": "Iran"})
"""
from __future__ import annotations

import re
from pathlib import Path

QUERY_DIR = Path(__file__).resolve().parent.parent / "queries"
_HEADER = re.compile(r"^--\s*name:\s*([a-z_][a-z0-9_]*)\s*$", re.M)


def parse(text: str, source: str = "") -> dict[str, str]:
    """{name: statement} for every '-- name:' block in a file."""
    out: dict[str, str] = {}
    marks = list(_HEADER.finditer(text))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        body = text[m.end():end].strip()
        if m.group(1) in out:
            raise ValueError(f"{source}: the query {m.group(1)!r} is named twice")
        out[m.group(1)] = body
    return out


class Queries:
    """Every named query in queries/, read once. Q.name or Q['name'] gives the SQL."""

    def __init__(self, folder: Path = QUERY_DIR):
        self.folder = folder
        self._sql: dict[str, str] = {}
        for path in sorted(folder.glob("*.sql")):
            for name, sql in parse(path.read_text(encoding="utf-8"), path.name).items():
                if name in self._sql:
                    raise ValueError(f"{path.name}: the query {name!r} is also in another file")
                self._sql[name] = sql

    def __getitem__(self, name: str) -> str:
        try:
            return self._sql[name]
        except KeyError:
            raise KeyError(f"No query named {name!r} in {self.folder.name}/") from None

    def __getattr__(self, name: str) -> str:
        if name.startswith("_"):
            raise AttributeError(name)
        return self[name]

    def __contains__(self, name: str) -> bool:
        return name in self._sql

    def names(self) -> list[str]:
        return sorted(self._sql)

    def script(self, filename: str) -> str:
        """A whole file, for executescript (the view definitions)."""
        return (self.folder / filename).read_text(encoding="utf-8")


Q = Queries()

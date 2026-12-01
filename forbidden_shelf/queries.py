"""Reads the SQL in queries/*.sql, so no SQL has to be written inside the Python.

Each file holds named statements, each one under a header comment:

    -- name: find_country
    SELECT country_id FROM countries WHERE name = :name COLLATE NOCASE;

Q is a plain dictionary of them, so Python runs one with
    conn.execute(Q["find_country"], {"name": "Iran"})
"""
from pathlib import Path

QUERY_DIR = Path(__file__).resolve().parent.parent / "queries"


def parse(text):
    """Split one .sql file into {name: statement} at each '-- name:' line."""
    queries = {}
    name = None
    for line in text.splitlines():
        if line.startswith("-- name:"):
            name = line[len("-- name:"):].strip()
            if name in queries:
                raise ValueError(f"the query {name!r} is named twice")
            queries[name] = ""
        elif name is not None:
            queries[name] += line + "\n"
    return {name: sql.strip() for name, sql in queries.items()}


def load_queries(folder=QUERY_DIR):
    queries = {}
    for path in sorted(folder.glob("*.sql")):
        for name, sql in parse(path.read_text(encoding="utf-8")).items():
            if name in queries:
                raise ValueError(f"{path.name}: the query {name!r} is also in another file")
            queries[name] = sql
    return queries


def read_sql_file(filename):
    """A whole file, to run with executescript (views.sql)."""
    return (QUERY_DIR / filename).read_text(encoding="utf-8")


Q = load_queries()

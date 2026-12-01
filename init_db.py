"""Build (or rebuild) forbidden_shelf.db from schema.sql and seed.sql."""
import sqlite3
from pathlib import Path

from forbidden_shelf.queries import Q, read_sql_file

HERE = Path(__file__).parent
DB_PATH = HERE / "forbidden_shelf.db"


def init_db(db_path=DB_PATH, seed=True):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript((HERE / "schema.sql").read_text(encoding="utf-8"))
    if seed:
        conn.executescript((HERE / "seed.sql").read_text(encoding="utf-8"))
    conn.executescript(read_sql_file("views.sql"))       # the catalog view
    conn.commit()
    return conn


if __name__ == "__main__":
    conn = init_db()
    conn.row_factory = sqlite3.Row
    for table, count in dict(conn.execute(Q["table_counts"]).fetchone()).items():
        print(f"{table:<18} {count} rows")
    conn.close()
    print(f"\nDatabase ready: {DB_PATH.name}")

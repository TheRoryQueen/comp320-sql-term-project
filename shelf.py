"""Start Forbidden Shelf:  python3 shelf.py   (add --calm to turn the animations off)"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description="A terminal library of censored writing.")
    parser.add_argument("--db", default=str(HERE / "forbidden_shelf.db"), help="database file")
    parser.add_argument("--calm", action="store_true", help="no animations or transitions")
    args = parser.parse_args()

    try:
        from forbidden_shelf.app import ForbiddenShelf
    except ImportError:
        print("Forbidden Shelf needs Textual. Install it with:\n\n"
              "    python3 -m pip install -r requirements.txt\n")
        return 1

    db_path = Path(args.db)
    if not db_path.exists():
        print(f"No database at {db_path.name} yet, so building the starter library (10 books)...")
        from init_db import init_db
        init_db(db_path).close()
        print("Done. For the full library, run import_library.py and import_banned_books.py.\n")

    ForbiddenShelf(db_path, motion=not args.calm).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())

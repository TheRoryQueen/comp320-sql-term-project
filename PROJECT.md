# Forbidden Shelf

A database of censored writing: books banned by governments, and the journalism that
Reporters Without Borders (RSF) smuggled past censors in **The Uncensored Library**, a
library built inside Minecraft because the game is available even in countries that block
independent news. Forbidden Shelf records what was censored, where, when and why, who wrote
it, and the translations that carried it across borders, and lets you read the full text
wherever it can legally be shown.

## Dataset

| Source | What it adds |
|---|---|
| **The Uncensored Library** (RSF's official Minecraft map) | 83 censored articles with full text and translations, from 10 country rooms (Belarus, Brazil, Egypt, Eritrea, Iran, Mexico, Russia, Saudi Arabia, United States, Vietnam); 177 RSF World Press Freedom Index country reports with each country's 2025 rank; room introductions; memorials for 12 murdered Mexican journalists |
| **Wikipedia, "List of books banned by governments"** (revision of 21 Nov 2026) | 381 books and 430+ government bans across 72 countries, past and present |
| **Wikipedia / Wikidata** | Summaries for books that have their own article, and their original language |
| **Project Gutenberg** | Full text of the 32 banned books that are in the public domain |
| `seed.sql` (hand-written) | 10 starter books with our own summaries, ban histories and translations |

The article and book texts are **not stored in this repository**: the import scripts download
them from RSF and Project Gutenberg into your local database, which is git-ignored.

**Current size:** 663 works (381 books, 83 articles, 199 reports), 544 censorship events,
187 countries, 376 writers, 32 outlets, 25 languages, 67 translations.

## ER Diagram

```mermaid
erDiagram
    COUNTRY   ||--o{ WRITER            : "is home of"
    COUNTRY   ||--o{ OUTLET            : "is base of"
    COUNTRY   ||--o{ WORK              : "is subject of"
    WRITER    ||--o{ WORK              : writes
    OUTLET    ||--o{ WORK              : publishes
    LANGUAGE  ||--o{ WORK              : "is original language of"
    WORK      ||--o{ CENSORSHIP_EVENT  : "suffers (identifying)"
    COUNTRY   ||--o{ CENSORSHIP_EVENT  : imposes
    WORK      ||--o{ TRANSLATION       : "is translated in"
    LANGUAGE  ||--o{ TRANSLATION       : "is target of"

    COUNTRY {
        int  country_id PK
        text name "UNIQUE, NOT NULL"
        text region "NOT NULL"
        int  press_freedom_rank "1-180, NULL = not ranked"
    }
    LANGUAGE {
        int  language_id PK
        text name "UNIQUE, NOT NULL"
        text family "NOT NULL"
        text script "NOT NULL"
    }
    WRITER {
        int  writer_id PK
        text name "UNIQUE, NOT NULL"
        int  birth_year
        int  country_id FK
        text status "active | exiled | imprisoned | killed | deceased"
    }
    OUTLET {
        int  outlet_id PK
        text name "UNIQUE, NOT NULL"
        int  country_id FK
        text url
    }
    WORK {
        int  work_id PK
        text type "book | article | report"
        text title "NOT NULL"
        int  writer_id FK
        int  outlet_id FK
        int  country_id FK
        int  year_published
        int  original_language_id FK
        text genre
        text summary
        text read_url
        text full_text
    }
    CENSORSHIP_EVENT {
        int  work_id PK,FK "WEAK ENTITY - owner: WORK"
        int  event_no PK "partial key"
        int  country_id FK
        text action "banned | blocked | removed | outlet_shut_down | writer_jailed | writer_exiled | writer_killed | other"
        text reason "political | religious | obscenity | other"
        int  year_start "NULL = unknown"
        int  year_end "NULL = still in effect"
        text notes
    }
    TRANSLATION {
        int  translation_id PK
        int  work_id FK
        int  language_id FK
        text translated_title "NOT NULL"
        text translator
        int  year
        text full_text
    }
```

### Entities

| Entity | Type | Notes |
|---|---|---|
| Country | Strong | Includes historical states (Soviet Union, Nazi Germany, Joseon...) so old bans keep their real issuer |
| Language | Strong | Language family and writing system (the linguistics part) |
| Writer | Strong | Book authors and journalists; `status` records what happened to them |
| Outlet | Strong | Newspapers and news sites that published the articles |
| Work | Strong | Anything that was censored. One table for books, articles and RSF reports (a `type` column), so one search covers everything |
| CensorshipEvent | **Weak** (owner: Work) | Identified by `(work_id, event_no)`: event #1, #2, ... of that work. It cannot exist without its work, so deleting a work cascades to its events |
| Translation | Associative | Links Work and Language; holds the translated text |

### Relationships & Cardinality

| Relationship | Cardinality | Implemented by |
|---|---|---|
| Country to Writer (home country) | 1 : N | `writers.country_id` |
| Country to Outlet | 1 : N | `outlets.country_id` |
| Country to Work (country it's about / its library room) | 1 : N | `works.country_id` |
| Writer to Work | 1 : N | `works.writer_id` |
| Outlet to Work | 1 : N | `works.outlet_id` |
| Language to Work (original language) | 1 : N | `works.original_language_id` |
| Work to Country (censored in) | **M : N** | `censorship_events` (weak entity) |
| Work to Language (translated into) | **M : N** | `translations` |

Language relates to Work twice (original language, and translated into), and Country relates
to Work twice (what a work is about, and who censored it). For example, *Doctor Zhivago* was
written in Russian and translated into Italian, and is about Russia but was banned by the
Soviet Union.

### Integrity Rules
- `NOT NULL` / `UNIQUE` on names; `UNIQUE(type, title, writer_id)` on works
- `CHECK` constraints:
  - `type`, `action`, `reason` and `status` are limited to fixed lists
  - years must be between 1000 and 2100, and `year_end >= year_start`
  - `press_freedom_rank` between 1 and 180, `event_no > 0`
  - every book or article must have a **summary or its full text**
- `ON DELETE CASCADE`: deleting a work deletes its censorship events and translations
- `ON DELETE RESTRICT`: a writer with works, or a country/language still referenced by an event or translation, can't be deleted
- `ON DELETE SET NULL`: deleting a country or outlet keeps the works and writers, just unlinks them

## How to Run

Requires Python 3.8+. The import scripts use only the standard library; the app needs
[Textual](https://textual.textualize.io/).

```bash
git clone <this repo> && cd comp320-sql-term-project
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python3 init_db.py              # build forbidden_shelf.db: schema + 10 starter books
python3 import_library.py       # + The Uncensored Library (downloads RSF's 60 MB map once)
python3 import_banned_books.py  # + government-banned books, with Gutenberg full texts

python3 shelf.py                # open the library (add --calm to turn animations off)
```

If `forbidden_shelf.db` is missing, `shelf.py` builds the starter library first. A terminal
with true colour (iTerm2, Ghostty, Windows Terminal, the VS Code terminal) shows the palette
exactly; macOS Terminal rounds it to the nearest colours.

Downloads are cached in `.cache/`, so later runs are fast and work offline. Both import
scripts are safe to run again: they skip anything already in the database. To start over,
run `init_db.py` again.

### Using the app

| Screen | Keys |
|---|---|
| Home | **A** full catalog, **B** search, **C** about, **D** or **Q** leave, **P** pause the dust |
| Shelves | arrows (or the mouse) to pick a book, **Enter** or click to read, **[ ]** next and previous bookcase; filters **C** country, **A** author, **D** date, **G** genre, **R** reset; **N** add, **E** edit, **X** delete; **/** search |
| Reader | **← →** turn pages, **T** switch between the original and translations, **B** add a censorship record, **K** remove one, **E** edit, **X** delete |
| Search | type to search titles, writers, countries, summaries and full texts; **↓** to the results, **Enter** read, **Ctrl+S** put the results on the shelves |
| Everywhere | **Esc** back, **H** home, **Ctrl+Q** quit |

Every screen shows the SQL behind it in the strip under the title bar. Forms check every field
before saving and name what to fix ("The end year has to be the same as or after the start
year."); constraint errors from SQLite are turned into the same kind of sentence.

### Tests

```bash
python3 -m unittest discover tests -v
```

64 tests, run on a temporary database (your real one is never touched). They cover the seed
data, every constraint rejecting bad input, cascading and blocked deletes, the Minecraft file
reader, the Wikipedia parser, failure cases (missing database, corrupt download, Gutenberg
offline), and the full import pipeline: correct counts, no duplicates, safe to re-run, and the
same result in either import order. `tests/test_app.py` drives the app itself with key
presses: browsing, filters, adding a work with mistakes and then without, editing, deleting
(and keeping), and search. The full-pipeline tests need `.cache/` filled by running
the import scripts once.

## Files

| File | Purpose |
|---|---|
| `schema.sql` | Tables, keys and constraints |
| `seed.sql` | 10 hand-written starter books |
| `queries/views.sql` | The `catalog` view: each work with its shelf section (and that section's place on the shelves), the countries that censored it, and whether it can be read |
| `queries/catalog.sql` | Every read the app makes: the shelves and their filters, search, a work in the reader, its texts, the counts |
| `queries/edits.sql` | Adding, editing and deleting works and censorship events, and the lookups that check the forms |
| `queries/import.sql` | What the two import scripts run to fill the library |
| `forbidden_shelf/queries.py` | Reads the named queries (`-- name: ...`) in `queries/` into a dictionary, so no SQL is written in the Python |
| `init_db.py` | Builds the database from `schema.sql` and `seed.sql` |
| `import_library.py` | Reads every book out of RSF's Minecraft map and loads the articles and reports |
| `library_manifest.py` | Hand-checked catalog of which Minecraft books make up each article (by their x, y, z position), with writer, outlet, year and censorship history |
| `import_banned_books.py` | Loads Wikipedia's list of government-banned books, summaries, languages and Gutenberg texts |
| `banned_books_manifest.py` | Hand-checked Project Gutenberg matches and country/language mappings |
| `shelf.py` | Starts the app |
| `forbidden_shelf/db.py` | Runs the named queries, validates form input, and writes the readable SQL shown at the top of each screen |
| `forbidden_shelf/screens.py`, `forms.py` | The screens and pop-up forms |
| `forbidden_shelf/shelf.py`, `art.py`, `pixels.py` | The bookcase and the pixel art, drawn in code |
| `forbidden_shelf/transition.py` | The drip transition between screens |
| `assets/fonts/` | Spleen pixel font (BSD licence) |

## Data Notes and Limitations
- **Full text** exists for 80 of 83 articles and 32 of 381 books. Most banned books are still
  under copyright; those get a summary and a link to read, borrow or buy them (Open Library).
- **Summaries** come from our own writing (seed books and 3 articles), from the book's
  Wikipedia article (credited), or for books without an article, from the ban record itself.
- **Ban years and reasons** for Wikipedia-listed bans are extracted automatically from the
  list's notes: unknown years are left empty, and the reason is a keyword-based classification.
- **Censorship facts** for the library come from RSF's own room introductions inside the map,
  except a few marked in `library_manifest.py` as from other reporting.
- Press freedom ranks are from RSF's **2025** World Press Freedom Index, as stored in the map.

## Credits
- *The Uncensored Library*: Reporters Without Borders, BlockWorks and DDB Germany. Articles
  belong to their authors and outlets.
- Book list, summaries and languages: Wikipedia and Wikidata contributors (CC BY-SA).
- Public-domain texts: Project Gutenberg.
- Pixel font: [Spleen](https://github.com/fcambus/spleen) by Frederic Cambus (BSD 2-Clause).
- Interface built with [Textual](https://github.com/Textualize/textual) (MIT).

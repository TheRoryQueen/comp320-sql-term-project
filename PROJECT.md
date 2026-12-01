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

### Views

`queries/views.sql` defines the **`catalog` view**: one row per work, joining `works`,
`writers` and `outlets`, with columns worked out in SQL:

- `section`: the shelf the work stands on (Journalism, Fiction, ...), from a `CASE` on its type and genre
- `section_position`: that shelf's place in the bookcase, for `ORDER BY`
- `banned_in`: every country that censored it, as one list (`group_concat` over a `DISTINCT` subquery)
- `first_year`: when it was first censored (`MIN`)
- `readable`: whether there is a full text, in the original or a translation (`IN` subquery)

The shelves, search, filters and section counts all read from this view. `init_db.py`
creates it, and the app recreates it each time it connects, so it is always current.

## How to Install and Run, Step by Step

### What you need

- **Python 3.9 or newer**
- **Git**, to download the project
- **An internet connection**, once, for the optional full-library import (step 5)
- **A terminal.** Any terminal works. One with true colour shows the palette exactly:
  [Ghostty](https://ghostty.org), iTerm2, Windows Terminal or the VS Code terminal. The
  built-in macOS Terminal works too, but rounds the colours a little.

### Step 1: Install Python and Git

Check whether you already have them:

```bash
python3 --version     # needs to say 3.9 or higher (on Windows: py --version)
git --version
```

If either is missing:

- **macOS:** install Python from [python.org/downloads](https://www.python.org/downloads/)
  (or `brew install python`). For Git, run `xcode-select --install`.
- **Windows:** install Python from [python.org/downloads](https://www.python.org/downloads/)
  and tick **"Add python.exe to PATH"** on the first screen. Install Git from
  [git-scm.com](https://git-scm.com/download/win).
- **Linux:** `sudo apt install python3 python3-venv git` (or your distribution's equivalent).

### Step 2: Download the project

```bash
git clone https://github.com/TheRoryQueen/comp320-sql-term-project.git
cd comp320-sql-term-project
```

Every command from here on is run inside this `comp320-sql-term-project` folder.

### Step 3: Make a virtual environment and install Textual

The app's only dependency is [Textual](https://textual.textualize.io/), the library that draws
the interface. A virtual environment keeps it inside the project folder.

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows (PowerShell or Command Prompt):**

```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Your prompt now starts with `(.venv)`. If you open a new terminal later, run the
`activate` line again before starting the app. (On Windows, use `python` wherever these
steps say `python3`.)

### Step 4: Build the database

```bash
python3 init_db.py
```

This creates `forbidden_shelf.db` from `schema.sql` (the tables) and `seed.sql` (10
hand-written starter books), plus the `catalog` view. It takes a second, needs no internet,
and prints how many rows each table has.

### Step 5 (optional): Load the full library

The starter library is enough to try every feature. For all 663 works, run the two import
scripts. They need the internet the first time:

```bash
python3 import_library.py        # The Uncensored Library: downloads RSF's 60 MB map once
python3 import_banned_books.py   # Wikipedia's banned-books list, plus Project Gutenberg texts
```

Each one prints what it added and the new row counts, and takes a few minutes the first
time. Downloads are kept in `.cache/`, so running them again is quick and works offline.
They can run in either order and are safe to repeat: anything already in the database is
skipped.

### Step 6: Start the app

```bash
python3 shelf.py
```

Make the terminal window big (at least 100 x 30) to see more shelves. If you'd rather have
no animations, start it with `python3 shelf.py --calm`. If `forbidden_shelf.db` is missing,
`shelf.py` builds the starter library first, so step 4 is done for you.

To quit, press **Q** on the home screen, or **Ctrl+Q** anywhere.

### Step 7 (optional): Run the tests

```bash
python3 -m unittest discover tests -v
```

72 tests run on a temporary copy of the database, so your real one is never touched (see
[Tests](#tests) below). Without `.cache/` from step 5, the 12 full-import tests are skipped.

### Getting the latest version

If you downloaded the project before and want the newest changes, quit the app, then in the
project folder run:

```bash
git pull
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # in case a dependency changed
python3 shelf.py
```

Your library is kept: `forbidden_shelf.db` and the `.cache/` downloads aren't in git, so
pulling never touches them, and the app updates the `catalog` view by itself when it starts.

If `git pull` stops with an error such as "divergent branches" or "refusing to merge
unrelated histories" (this repo's history was rewritten once, on 1 December 2026), replace your
copy of the code with the current one:

```bash
git fetch origin
git reset --hard origin/main
```

This only changes the project's code files. It throws away any edits you made to them, but
your database, downloads and virtual environment stay as they are.

### Starting over and fixing problems

| Problem | What to do |
|---|---|
| `Forbidden Shelf needs Textual` | The virtual environment isn't active: run the `activate` line from step 3, then try again |
| `python3: command not found` (Windows) | Use `py` or `python` instead of `python3` |
| Colours look a little off | Use a true-colour terminal (Ghostty, iTerm2, Windows Terminal, VS Code) |
| Scrolling or clicking does nothing | Use a terminal with mouse support (all of the ones above), or browse with the arrow keys |
| You want a fresh library | Run `python3 init_db.py` again. This **erases** everything, including works you added, then run step 5 again to reload the full library (from `.cache/`, so offline) |

## How to Use It

Every screen shows the keys you can press in the bar along the bottom, and the SQL behind
what you see in the strip under the title bar.

### 1. The home screen

| Key | What it does |
|---|---|
| **A** | Show me the full catalog (the shelves) |
| **B** | Search |
| **C** | About: what the library is and how big it is |
| **D** or **Q** | Leave the library (quit) |
| **P** | Pause the floating dust |

You can also move through the menu with the arrow keys and press **Enter**.

### 2. Browsing the shelves

Every work is a book spine, grouped into sections (Journalism, Fiction, Nonfiction, Lives and
memoirs, Poetry and drama, Religion, Other books, Memorials, Press freedom reports). A plaque
on the shelf board names each section.

- **Pick a book:** arrow keys, or move the mouse over a spine. The panel at the bottom shows
  its title, writer, year, section, and where and when it was censored.
- **Scroll the bookcase:** the mouse wheel or trackpad scrolls smoothly; **Page Up** and
  **Page Down** jump a screen of shelves at a time.
- **Open a book:** **Enter**, or click it.
- A small **gold dot** on a spine means its full text can be read here.
- Rest the mouse on Jason, the professor on the first shelf, or rest the cursor on a book
  beside him, and he says hello.

### 3. Filtering

Filters can be combined; the title bar lists the ones that are on.

| Key | Filter | How to use it |
|---|---|---|
| **C** | Country that censored it | Type to narrow the list, arrows to pick, **Enter** |
| **A** | Author | Same as country |
| **D** | Date of censorship | Pick an era, or type a range of years such as `1950-1990` |
| **G** | Section (genre) | Pick a section |
| **R** | Reset | Clears every filter |

**Esc** closes a list without changing anything.

### 4. Reading

- **←** and **→** turn the page; **Home** and **End** jump to the first and last page.
- **T** switches between the original text, its translations and the summary.
- The card on the left shows the work's details, its full censorship record, and a link to
  read, borrow or buy it when the text can't be shown here.

Long books open straight away: the first pages are cut out of the text by SQL's `substr()`,
and the rest is laid out while you read ("setting the rest of the type" by the page number).

### 5. Searching

Press **/** on the shelves (or **B** on the home screen) and type. The search covers titles,
writers, countries, summaries and every word of the full texts and translations, best matches
first, with a line of context for each.

- **↓** moves into the results; **Enter** opens one.
- **Ctrl+S** puts every match on the shelves, as a filter you can combine with the others.

### 6. Adding a work

On the shelves, press **N**. A form opens:

1. Pick the **type** (book, article or report) and write the **title** and **writer**.
   Country, language and outlet fields suggest names from the database as you type: press
   **→** to accept a suggestion.
2. Fill in the rest you know: year, genre, summary, link. Books and articles need a summary.
3. Optionally add its first **censorship record**: the country, what happened, why, and from
   and until which year.
4. Press **Ctrl+S** to save, or **Esc** to cancel. Move between fields with **Tab**.

If something is wrong, nothing is saved: each problem is shown in red under its field, in
plain words ("The end year has to be the same as or after the start year."). Fix them and
press **Ctrl+S** again. The new work appears on the shelves, already picked.

### 7. Editing, censorship records and deleting

| Where | Key | What it does |
|---|---|---|
| Shelves or reader | **E** | Edit the chosen work (same form as adding) |
| Reader | **B** | Add a censorship record to this work |
| Reader | **K** | Remove one of its censorship records |
| Shelves or reader | **X** | Delete the work |

Before deleting, a box shows the title and what goes with it ("This also deletes its 2
censorship records and 1 translation"): press **Y** to delete or **N** to keep it.

### 8. Getting around

**Esc** goes back one screen, **H** goes home, and **Ctrl+Q** quits from anywhere.

### Tests

The 72 tests run on a temporary database (your real one is never touched). They cover the
seed data, every constraint rejecting bad input, cascading and blocked deletes, every named
query in `queries/` against the real schema, the Minecraft file reader, the Wikipedia parser,
failure cases (missing database, corrupt download, Gutenberg offline), and the full import
pipeline: correct counts, no duplicates, safe to re-run, and the same result in either import
order. `tests/test_app.py` drives the app itself with key presses: browsing, smooth scrolling,
the professor's greeting, filters, adding a work with mistakes and then without, editing,
deleting (and keeping), and search. The full-pipeline tests need `.cache/` filled by running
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
| `init_db.py` | Builds the database from `schema.sql`, `seed.sql` and `queries/views.sql` |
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

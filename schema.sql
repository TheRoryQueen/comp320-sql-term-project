-- Forbidden Shelf: banned books and censored journalism, and the translations that carried them.
-- Inspired by Reporters Without Borders' "The Uncensored Library".

PRAGMA foreign_keys = ON;

-- old table names from the first version of this schema
DROP TABLE IF EXISTS translations;
DROP TABLE IF EXISTS bans;
DROP TABLE IF EXISTS books;
DROP TABLE IF EXISTS authors;
-- current tables, children first
DROP TABLE IF EXISTS censorship_events;
DROP TABLE IF EXISTS works;
DROP TABLE IF EXISTS outlets;
DROP TABLE IF EXISTS writers;
DROP TABLE IF EXISTS languages;
DROP TABLE IF EXISTS countries;

-- STRONG ENTITY
CREATE TABLE countries (
    country_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name                TEXT NOT NULL UNIQUE,
    region              TEXT NOT NULL,
    press_freedom_rank  INTEGER CHECK (press_freedom_rank BETWEEN 1 AND 180)  -- RSF World Press Freedom Index; NULL = not ranked (e.g. Soviet Union)
);

-- STRONG ENTITY (the linguistics part)
CREATE TABLE languages (
    language_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL UNIQUE,
    family       TEXT NOT NULL,          -- e.g. Indo-European, Afroasiatic
    script       TEXT NOT NULL           -- e.g. Latin, Cyrillic, Arabic
);

-- STRONG ENTITY: book authors and journalists
-- Country -1:N-> Writer (home country)
CREATE TABLE writers (
    writer_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL UNIQUE,
    birth_year   INTEGER CHECK (birth_year BETWEEN 1000 AND 2100),
    country_id   INTEGER REFERENCES countries(country_id) ON DELETE SET NULL,
    status       TEXT CHECK (status IN ('active', 'exiled', 'imprisoned', 'killed', 'deceased'))
);

-- STRONG ENTITY: newspapers, news sites and publishers of journalism
-- Country -1:N-> Outlet
CREATE TABLE outlets (
    outlet_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL UNIQUE,
    country_id   INTEGER REFERENCES countries(country_id) ON DELETE SET NULL,
    url          TEXT
);

-- STRONG ENTITY: anything that was censored - a book, an article, or an RSF country report
-- Writer -1:N-> Work, Outlet -1:N-> Work, Language -1:N-> Work (original language),
-- Country -1:N-> Work (the country the work is about / its library room)
CREATE TABLE works (
    work_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    type                 TEXT NOT NULL CHECK (type IN ('book', 'article', 'report')),
    title                TEXT NOT NULL,
    writer_id            INTEGER REFERENCES writers(writer_id) ON DELETE RESTRICT,   -- NULL for unsigned reports
    outlet_id            INTEGER REFERENCES outlets(outlet_id) ON DELETE SET NULL,
    country_id           INTEGER REFERENCES countries(country_id) ON DELETE SET NULL,
    year_published       INTEGER CHECK (year_published BETWEEN 1000 AND 2100),
    original_language_id INTEGER REFERENCES languages(language_id) ON DELETE RESTRICT,     -- NULL = unknown
    genre                TEXT,
    summary              TEXT,           -- for works whose text we can't show (ours, or credited to its source)
    read_url             TEXT,           -- where to read, borrow or buy it
    full_text            TEXT,           -- original-language text, when we have it (loaded by import scripts, never committed)
    UNIQUE (type, title, writer_id),
    CHECK (summary IS NOT NULL OR full_text IS NOT NULL OR type = 'report')
);

-- WEAK ENTITY: a censorship event cannot exist without the work it targets.
-- Identified by (work_id, event_no): event #1, #2, ... of that work.
-- Also the associative entity for Work <-M:N-> Country.
CREATE TABLE censorship_events (
    work_id      INTEGER NOT NULL REFERENCES works(work_id) ON DELETE CASCADE,
    event_no     INTEGER NOT NULL CHECK (event_no > 0),
    country_id   INTEGER NOT NULL REFERENCES countries(country_id) ON DELETE RESTRICT,
    action       TEXT NOT NULL CHECK (action IN ('banned', 'blocked', 'removed', 'outlet_shut_down',
                                                  'writer_jailed', 'writer_exiled', 'writer_killed', 'other')),
    reason       TEXT NOT NULL CHECK (reason IN ('political', 'religious', 'obscenity', 'other')),
    year_start   INTEGER CHECK (year_start BETWEEN 1000 AND 2100),   -- NULL = year unknown
    year_end     INTEGER,                -- NULL = still in effect
    notes        TEXT,
    PRIMARY KEY (work_id, event_no),
    CHECK (year_end IS NULL OR year_end >= year_start)
);

-- ASSOCIATIVE ENTITY: Work <-M:N-> Language
-- Surrogate key because one work can be translated into the same language more than once
-- (e.g. Mahfouz's novel has two different English translations).
CREATE TABLE translations (
    translation_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    work_id          INTEGER NOT NULL REFERENCES works(work_id) ON DELETE CASCADE,
    language_id      INTEGER NOT NULL REFERENCES languages(language_id) ON DELETE RESTRICT,
    translated_title TEXT NOT NULL,
    translator       TEXT,
    year             INTEGER CHECK (year BETWEEN 1000 AND 2100),
    full_text        TEXT,
    UNIQUE (work_id, language_id, translator)
);

CREATE INDEX idx_works_type     ON works(type);
CREATE INDEX idx_works_country  ON works(country_id);
CREATE INDEX idx_events_country ON censorship_events(country_id);

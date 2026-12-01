-- Filling the library: the statements import_library.py (The Uncensored Library) and
-- import_banned_books.py (Wikipedia's list and Project Gutenberg) run, plus the row counts
-- that init_db.py and both importers print at the end.
-- Lookups here match names exactly; the app's forms ignore case (edits.sql).


-- ---------------------------------------------------------------- find or add

-- name: import_find_country
SELECT country_id FROM countries WHERE name = :name;

-- name: import_add_country
INSERT INTO countries (name, region) VALUES (:name, :region);

-- name: import_set_press_rank
-- The country's rank in RSF's World Press Freedom Index (1 = most free, 180 = least).
UPDATE countries SET press_freedom_rank = :rank WHERE country_id = :country_id;

-- name: import_find_language
SELECT language_id FROM languages WHERE name = :name;

-- name: import_add_language
INSERT INTO languages (name, family, script) VALUES (:name, :family, :script);

-- name: import_find_writer
SELECT writer_id FROM writers WHERE name = :name;

-- name: import_add_writer
INSERT INTO writers (name, birth_year, country_id, status)
VALUES (:name, :birth_year, :country_id, :status);

-- name: import_find_outlet
SELECT outlet_id FROM outlets WHERE name = :name;

-- name: import_add_outlet
INSERT INTO outlets (name, country_id, url) VALUES (:name, :country_id, :url);


-- ---------------------------------------------------------------- works

-- name: import_find_work
-- Running an import twice adds nothing new: a work already there is found, not doubled.
SELECT work_id FROM works WHERE type = :type AND title = :title AND country_id IS :country_id;

-- name: import_add_work
INSERT INTO works (type, title, writer_id, outlet_id, country_id, year_published,
                   original_language_id, genre, summary, full_text)
VALUES (:type, :title, :writer_id, :outlet_id, :country_id, :year_published,
        :language_id, :genre, :summary, :full_text);

-- name: import_books_with_writers
-- Every book already on the shelves (such as the seed books), to match Wikipedia's list against.
SELECT w.work_id, w.title, wr.name AS writer
FROM works w
LEFT JOIN writers wr ON wr.writer_id = w.writer_id
WHERE w.type = 'book';

-- name: import_add_banned_book
INSERT INTO works (type, title, writer_id, year_published, original_language_id, genre,
                   summary, read_url)
VALUES ('book', :title, :writer_id, :year_published, :language_id, :genre, :summary, :read_url);

-- name: import_work_title
SELECT title FROM works WHERE work_id = :work_id;

-- name: import_set_language
UPDATE works SET original_language_id = :language_id WHERE work_id = :work_id;

-- name: import_work_has_text
SELECT full_text IS NOT NULL FROM works WHERE work_id = :work_id;

-- name: import_set_text
UPDATE works SET full_text = :full_text, read_url = :read_url WHERE work_id = :work_id;

-- name: import_set_read_url
UPDATE works SET read_url = :read_url WHERE work_id = :work_id;


-- ---------------------------------------------------------------- censorship events

-- name: import_next_event_no
SELECT COALESCE(MAX(event_no), 0) + 1 FROM censorship_events WHERE work_id = :work_id;

-- name: import_add_event
INSERT INTO censorship_events (work_id, event_no, country_id, action, reason,
                               year_start, year_end, notes)
VALUES (:work_id, :event_no, :country_id, :action, :reason, :year_start, :year_end, :notes);

-- name: import_ban_recorded
-- Has this country's ban on this book already been recorded (by the seed, or a past run)?
SELECT 1 FROM censorship_events
WHERE work_id = :work_id AND country_id = :country_id AND action = 'banned';


-- ---------------------------------------------------------------- translations

-- name: import_add_translation
INSERT INTO translations (work_id, language_id, translated_title, year, full_text)
VALUES (:work_id, :language_id, :translated_title, NULL, :full_text);

-- name: import_find_translation
SELECT translation_id FROM translations WHERE work_id = :work_id AND language_id = :language_id;

-- name: import_translation_has_text
SELECT full_text IS NOT NULL FROM translations WHERE translation_id = :translation_id;

-- name: import_set_translation_text
UPDATE translations SET full_text = :full_text WHERE translation_id = :translation_id;


-- ---------------------------------------------------------------- the report at the end

-- name: table_counts
-- How many rows each table holds, in one row.
SELECT (SELECT COUNT(*) FROM countries)         AS countries,
       (SELECT COUNT(*) FROM languages)         AS languages,
       (SELECT COUNT(*) FROM writers)           AS writers,
       (SELECT COUNT(*) FROM outlets)           AS outlets,
       (SELECT COUNT(*) FROM works)             AS works,
       (SELECT COUNT(*) FROM censorship_events) AS censorship_events,
       (SELECT COUNT(*) FROM translations)      AS translations;

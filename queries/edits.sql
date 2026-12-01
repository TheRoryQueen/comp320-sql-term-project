-- Adding, editing and deleting from the app's forms, and the lookups that check them.
-- Python validates the form first; the CHECK, UNIQUE and FOREIGN KEY constraints in
-- schema.sql are the last word.


-- ---------------------------------------------------------------- lists for the forms

-- name: country_names
SELECT name FROM countries ORDER BY name COLLATE NOCASE;

-- name: language_names
SELECT name FROM languages ORDER BY name COLLATE NOCASE;

-- name: writer_names
SELECT name FROM writers ORDER BY name COLLATE NOCASE;

-- name: outlet_names
SELECT name FROM outlets ORDER BY name COLLATE NOCASE;


-- ---------------------------------------------------------------- a name typed into a form

-- name: find_country
SELECT country_id FROM countries WHERE name = :name COLLATE NOCASE;

-- name: find_language
SELECT language_id FROM languages WHERE name = :name COLLATE NOCASE;

-- name: find_writer
SELECT writer_id FROM writers WHERE name = :name COLLATE NOCASE;

-- name: find_outlet
SELECT outlet_id FROM outlets WHERE name = :name COLLATE NOCASE;


-- ---------------------------------------------------------------- checks

-- name: work_has_text
-- A work with a full text may leave its summary empty.
SELECT full_text IS NOT NULL FROM works WHERE work_id = :work_id;

-- name: duplicate_work
-- Another work of the same type and title by the same writer (ignoring the one being edited).
SELECT work_id
FROM works
WHERE type = :type
  AND title = :title COLLATE NOCASE
  AND writer_id IS :writer_id
  AND work_id IS NOT :work_id;


-- ---------------------------------------------------------------- works

-- name: add_writer
INSERT INTO writers (name, status) VALUES (:name, 'active');

-- name: add_work
INSERT INTO works (type, title, writer_id, outlet_id, country_id, year_published,
                   original_language_id, genre, summary, read_url)
VALUES (:type, :title, :writer_id, :outlet_id, :country_id, :year_published,
        :language_id, :genre, :summary, :read_url);

-- name: update_work
UPDATE works
SET type = :type,
    title = :title,
    writer_id = :writer_id,
    outlet_id = :outlet_id,
    country_id = :country_id,
    year_published = :year_published,
    original_language_id = :language_id,
    genre = :genre,
    summary = :summary,
    read_url = :read_url
WHERE work_id = :work_id;

-- name: delete_work
-- Its censorship events and translations go with it (ON DELETE CASCADE).
DELETE FROM works WHERE work_id = :work_id;

-- name: delete_preview
-- What a delete would take with it, for the confirm box.
SELECT (SELECT COUNT(*) FROM censorship_events WHERE work_id = :work_id) AS events,
       (SELECT COUNT(*) FROM translations      WHERE work_id = :work_id) AS translations;


-- ---------------------------------------------------------------- censorship events

-- name: next_event_no
-- Events are numbered 1, 2, 3 ... within each work (a weak entity).
SELECT COALESCE(MAX(event_no), 0) + 1 FROM censorship_events WHERE work_id = :work_id;

-- name: add_event
INSERT INTO censorship_events (work_id, event_no, country_id, action, reason,
                               year_start, year_end, notes)
VALUES (:work_id, :event_no, :country_id, :action, :reason, :year_start, :year_end, :notes);

-- name: delete_event
DELETE FROM censorship_events WHERE work_id = :work_id AND event_no = :event_no;

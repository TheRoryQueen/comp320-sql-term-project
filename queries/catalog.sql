-- Reading the library: the shelves, search, one work in the reader, and its texts.
-- Every query here reads; nothing changes the database. The catalog view is in views.sql.


-- name: catalog
-- The shelves. Each filter is optional: a NULL parameter switches it off.
-- :q is a search put on the shelves: the same match as the search query below.
SELECT *
FROM catalog c
WHERE (:section IS NULL OR c.section = :section)
  AND (:writer_id IS NULL OR c.writer_id = :writer_id)
  AND (:country_id IS NULL OR c.work_id IN (
          SELECT e.work_id FROM censorship_events e
          WHERE e.country_id = :country_id))
  AND (:year_from IS NULL OR c.work_id IN (
          SELECT e.work_id FROM censorship_events e
          WHERE e.year_start BETWEEN :year_from AND :year_to))
  AND (:q IS NULL OR c.work_id IN (
          SELECT w.work_id
          FROM works w
          JOIN catalog c2 ON c2.work_id = w.work_id
          WHERE c2.title LIKE :q OR c2.writer LIKE :q OR c2.banned_in LIKE :q
             OR w.summary LIKE :q OR w.full_text LIKE :q
             OR w.work_id IN (SELECT t.work_id FROM translations t
                              WHERE t.translated_title LIKE :q OR t.full_text LIKE :q)))
ORDER BY c.section_position, c.title COLLATE NOCASE;


-- name: section_counts
-- How many works stand in each section, for the section picker.
SELECT section, COUNT(*) AS n
FROM catalog
GROUP BY section;


-- name: search
-- Titles, writers, countries, summaries and every word of the full texts and translations,
-- best kind of match first.
SELECT c.*,
       CASE
           WHEN c.title     LIKE :q THEN 'title'
           WHEN c.writer    LIKE :q THEN 'writer'
           WHEN c.banned_in LIKE :q THEN 'country'
           WHEN w.summary   LIKE :q THEN 'summary'
           WHEN w.full_text LIKE :q THEN 'text'
           ELSE 'translation'
       END AS matched_in,
       w.summary AS summary
FROM catalog c
JOIN works w ON w.work_id = c.work_id
WHERE c.title LIKE :q OR c.writer LIKE :q OR c.banned_in LIKE :q
   OR w.summary LIKE :q OR w.full_text LIKE :q
   OR w.work_id IN (SELECT t.work_id FROM translations t
                    WHERE t.translated_title LIKE :q OR t.full_text LIKE :q)
ORDER BY CASE matched_in
             WHEN 'title' THEN 0 WHEN 'writer' THEN 1 WHEN 'country' THEN 2
             WHEN 'summary' THEN 3 ELSE 4
         END,
         c.title COLLATE NOCASE
LIMIT :limit;


-- name: text_opening
-- The first 400 characters of a work's text, to show under a search result.
SELECT substr(COALESCE(full_text, ''), 1, 400)
FROM works
WHERE work_id = :work_id;


-- name: work_text_or_blank
SELECT COALESCE(full_text, '') AS t
FROM works
WHERE work_id = :work_id;


-- name: matching_translation
-- The translation of a work that contains the search words, for its snippet.
SELECT COALESCE(full_text, translated_title) AS t
FROM translations
WHERE work_id = :work_id
  AND (full_text LIKE :q OR translated_title LIKE :q);


-- name: work
-- One work with everything the reader's card shows about it.
SELECT w.*,
       cat.section,
       wr.name   AS writer,
       wr.status AS writer_status,
       wr.birth_year,
       wc.name   AS writer_country,
       o.name    AS outlet,
       o.url     AS outlet_url,
       c.name    AS country,
       l.name    AS language
FROM works w
JOIN catalog cat       ON cat.work_id    = w.work_id
LEFT JOIN writers wr   ON wr.writer_id   = w.writer_id
LEFT JOIN countries wc ON wc.country_id  = wr.country_id
LEFT JOIN outlets o    ON o.outlet_id    = w.outlet_id
LEFT JOIN countries c  ON c.country_id   = w.country_id
LEFT JOIN languages l  ON l.language_id  = w.original_language_id
WHERE w.work_id = :work_id;


-- name: work_events
-- Its censorship record, oldest first; events with no year go last.
SELECT e.event_no, e.action, e.reason, e.year_start, e.year_end, e.notes,
       c.name AS country,
       c.press_freedom_rank AS rank
FROM censorship_events e
JOIN countries c ON c.country_id = e.country_id
WHERE e.work_id = :work_id
ORDER BY COALESCE(e.year_start, 9999), e.event_no;


-- name: work_translations
SELECT t.translation_id, t.translated_title, t.translator, t.year,
       l.name AS language,
       t.full_text IS NOT NULL AS has_text
FROM translations t
JOIN languages l ON l.language_id = t.language_id
WHERE t.work_id = :work_id
ORDER BY l.name;


-- name: work_text
-- The whole original text of a work.
SELECT full_text FROM works WHERE work_id = :work_id;


-- name: translation_text
SELECT full_text FROM translations WHERE translation_id = :translation_id;


-- name: work_text_slice
-- Part of a text, cut out by substr(), and the length of the whole thing. A banned novel
-- can run to half a megabyte, so the reader asks for the opening first and shows it at once.
SELECT substr(full_text, :start, :length), length(full_text)
FROM works
WHERE work_id = :work_id;


-- name: translation_text_slice
SELECT substr(full_text, :start, :length), length(full_text)
FROM translations
WHERE translation_id = :translation_id;


-- name: library_counts
-- The numbers on the About screen, in one row.
SELECT (SELECT COUNT(*) FROM works)                                  AS works,
       (SELECT COUNT(*) FROM countries)                              AS countries,
       (SELECT COUNT(*) FROM writers)                                AS writers,
       (SELECT COUNT(*) FROM outlets)                                AS outlets,
       (SELECT COUNT(*) FROM languages)                              AS languages,
       (SELECT COUNT(*) FROM censorship_events)                      AS censorship_events,
       (SELECT COUNT(*) FROM translations)                           AS translations,
       (SELECT COUNT(DISTINCT country_id) FROM censorship_events)    AS censoring_countries,
       (SELECT COUNT(*) FROM works WHERE full_text IS NOT NULL)      AS readable,
       (SELECT COUNT(*) FROM works WHERE type = 'book')              AS book,
       (SELECT COUNT(*) FROM works WHERE type = 'article')           AS article,
       (SELECT COUNT(*) FROM works WHERE type = 'report')            AS report;


-- name: countries_with_counts
-- Countries that censored something, with how many works, for the country picker.
SELECT c.country_id, c.name, COUNT(DISTINCT e.work_id) AS n
FROM countries c
JOIN censorship_events e ON e.country_id = c.country_id
GROUP BY c.country_id
ORDER BY n DESC, c.name;


-- name: writers_with_counts
-- Writers with how many works, for the author picker.
SELECT wr.writer_id, wr.name, COUNT(w.work_id) AS n
FROM writers wr
JOIN works w ON w.writer_id = wr.writer_id
GROUP BY wr.writer_id
ORDER BY n DESC, wr.name COLLATE NOCASE;

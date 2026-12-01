-- The catalog: every work as it stands on the shelves, one row per work.
--
-- Run on every connection (forbidden_shelf/db.py: connect). It is a TEMP view, so it lives
-- only for that connection and never changes the database file; when this definition
-- changes, the next run of the app simply uses the new one.

DROP VIEW IF EXISTS temp.catalog;

CREATE TEMP VIEW catalog AS
SELECT w.work_id,
       w.type,
       w.title,
       w.year_published,
       w.genre,
       wr.writer_id,
       COALESCE(wr.name, o.name, 'Reporters Without Borders') AS writer,
       -- Wikipedia's "Type" column is free text ("Novel", "Non-fiction", "Biography of
       -- Hassan II"), so one CASE expression sorts it into shelf sections.
       CASE
           WHEN w.type = 'article' THEN 'Journalism'
           WHEN w.type = 'report' AND w.genre = 'Memorial' THEN 'Memorials'
           WHEN w.type = 'report' THEN 'Press freedom reports'
           WHEN w.genre IS NULL OR w.genre = '' OR w.genre LIKE 'Banned in%' THEN 'Other books'
           WHEN w.genre LIKE '%non%fiction%' THEN 'Nonfiction'
           WHEN w.genre LIKE '%poem%' OR w.genre LIKE '%poetry%' OR w.genre LIKE '%drama%'
             OR w.genre LIKE '%play%' OR w.genre LIKE '%verse%' THEN 'Poetry and drama'
           WHEN w.genre LIKE '%biograph%' OR w.genre LIKE '%memoir%' THEN 'Lives and memoirs'
           WHEN w.genre LIKE '%relig%' OR w.genre LIKE '%islam%' OR w.genre LIKE '%bible%'
             OR w.genre LIKE '%scripture%' THEN 'Religion'
           WHEN w.genre LIKE '%novel%' OR w.genre LIKE '%fiction%' OR w.genre LIKE '%stor%'
             OR w.genre LIKE '%manga%' OR w.genre LIKE '%comic%' OR w.genre LIKE '%fable%'
             OR w.genre LIKE '%child%' THEN 'Fiction'
           ELSE 'Nonfiction'
       END AS section,
       -- every country that censored it, as one readable list
       (SELECT group_concat(name, ', ') FROM (
            SELECT DISTINCT c.name
            FROM censorship_events e
            JOIN countries c ON c.country_id = e.country_id
            WHERE e.work_id = w.work_id)) AS banned_in,
       (SELECT MIN(e.year_start) FROM censorship_events e
         WHERE e.work_id = w.work_id) AS first_year,
       -- true when there is a full text to read, in the original or a translation
       (w.full_text IS NOT NULL OR EXISTS (
            SELECT 1 FROM translations t
            WHERE t.work_id = w.work_id AND t.full_text IS NOT NULL)) AS readable
FROM works w
LEFT JOIN writers wr ON wr.writer_id = w.writer_id
LEFT JOIN outlets o  ON o.outlet_id  = w.outlet_id;

-- The order the sections stand in, left to right, top to bottom.
DROP VIEW IF EXISTS temp.section_order;

CREATE TEMP VIEW section_order (section, position) AS
VALUES ('Journalism', 0), ('Fiction', 1), ('Nonfiction', 2), ('Lives and memoirs', 3),
       ('Poetry and drama', 4), ('Religion', 5), ('Other books', 6), ('Memorials', 7),
       ('Press freedom reports', 8);

-- The catalog view: every work as it stands on the shelves, one row per work.
--
-- init_db.py creates it after schema.sql, and the app runs this file again each time it
-- connects, so a database built before the view existed (or before it last changed)
-- always gets the current version.

DROP VIEW IF EXISTS catalog;

CREATE VIEW catalog AS
SELECT shelf.*,
       -- the order the sections stand in, left to right, top to bottom
       CASE shelf.section
           WHEN 'Journalism'            THEN 0
           WHEN 'Fiction'               THEN 1
           WHEN 'Nonfiction'            THEN 2
           WHEN 'Lives and memoirs'     THEN 3
           WHEN 'Poetry and drama'      THEN 4
           WHEN 'Religion'              THEN 5
           WHEN 'Other books'           THEN 6
           WHEN 'Memorials'             THEN 7
           WHEN 'Press freedom reports' THEN 8
       END AS section_position
FROM (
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
           (SELECT group_concat(name, ', ')
              FROM (SELECT DISTINCT c.name
                      FROM censorship_events e
                      JOIN countries c ON c.country_id = e.country_id
                     WHERE e.work_id = w.work_id)) AS banned_in,
           (SELECT MIN(e.year_start)
              FROM censorship_events e
             WHERE e.work_id = w.work_id) AS first_year,
           -- 1 when there is a full text to read, in the original or a translation
           (w.full_text IS NOT NULL
            OR w.work_id IN (SELECT t.work_id FROM translations t
                              WHERE t.full_text IS NOT NULL)) AS readable
    FROM works w
    LEFT JOIN writers wr ON wr.writer_id = w.writer_id
    LEFT JOIN outlets o  ON o.outlet_id  = w.outlet_id
) AS shelf;

-- Seed data for Forbidden Shelf: a starter set of government-banned books.
-- The Uncensored Library's journalism and RSF country reports are loaded by import_library.py,
-- and more banned books by import_banned_books.py.
-- NOTE: years are from well-known histories of these bans, but double-check
-- any you plan to quote in the presentation.

INSERT INTO countries (name, region, press_freedom_rank) VALUES
    ('United Kingdom', 'Europe',        20),    -- 1
    ('United States',  'Americas',      57),    -- 2
    ('India',          'Asia-Pacific',  151),   -- 3
    ('Pakistan',       'Asia-Pacific',  158),   -- 4
    ('Bangladesh',     'Asia-Pacific',  149),   -- 5
    ('Iran',           'Middle East',   176),   -- 6
    ('Soviet Union',   'Europe/Asia',   NULL),  -- 7 (no longer exists, so no rank)
    ('France',         'Europe',        25),    -- 8
    ('Egypt',          'Middle East',   170),   -- 9
    ('Germany',        'Europe',        11),    -- 10
    ('Ireland',        'Europe',        7);     -- 11

INSERT INTO languages (name, family, script) VALUES
    ('English',  'Indo-European', 'Latin'),     -- 1
    ('Russian',  'Indo-European', 'Cyrillic'),  -- 2
    ('Arabic',   'Afroasiatic',   'Arabic'),    -- 3
    ('German',   'Indo-European', 'Latin'),     -- 4
    ('Bengali',  'Indo-European', 'Bengali'),   -- 5
    ('Italian',  'Indo-European', 'Latin'),     -- 6
    ('French',   'Indo-European', 'Latin'),     -- 7
    ('Japanese', 'Japonic',       'Kanji/Kana');-- 8

INSERT INTO writers (name, birth_year, country_id, status) VALUES
    ('George Orwell',           1903, 1,  'deceased'),  -- 1
    ('Salman Rushdie',          1947, 3,  'active'),    -- 2
    ('Boris Pasternak',         1890, 7,  'deceased'),  -- 3
    ('Aleksandr Solzhenitsyn',  1918, 7,  'deceased'),  -- 4
    ('Vladimir Nabokov',        1899, 2,  'deceased'),  -- 5
    ('D. H. Lawrence',          1885, 1,  'deceased'),  -- 6
    ('James Joyce',             1882, 11, 'deceased'),  -- 7
    ('Naguib Mahfouz',          1911, 9,  'deceased'),  -- 8
    ('Erich Maria Remarque',    1898, 10, 'deceased'),  -- 9
    ('Taslima Nasrin',          1962, 5,  'exiled');    -- 10

INSERT INTO works (type, title, writer_id, country_id, year_published, original_language_id, genre, summary, read_url) VALUES
    ('book', 'Nineteen Eighty-Four', 1, 1, 1949, 1, 'Dystopian fiction',
     'Winston Smith works rewriting history for a one-party state that watches every citizen through telescreens and polices even thought. His secret love affair and quiet rebellion against Big Brother end in arrest, torture and total submission.',
     'https://openlibrary.org/search?title=Nineteen+Eighty-Four&author=George+Orwell'),                       -- 1
    ('book', 'The Satanic Verses', 2, 3, 1988, 1, 'Magical realism',
     'Two Indian actors survive a plane bombing and are transformed into an angel and a devil, launching interwoven stories about migration, identity and faith. Dream sequences about a prophet were condemned as blasphemous, leading to bans and a fatwa against Rushdie.',
     'https://openlibrary.org/search?title=The+Satanic+Verses&author=Salman+Rushdie'),                        -- 2
    ('book', 'Doctor Zhivago', 3, 7, 1957, 2, 'Historical fiction',
     'A physician and poet, Yuri Zhivago, is swept through the Russian Revolution and Civil War, torn between his wife and his love for Lara. Its sympathy for the individual over the revolution made it unpublishable in the USSR.',
     'https://openlibrary.org/search?title=Doctor+Zhivago&author=Boris+Pasternak'),                           -- 3
    ('book', 'The Gulag Archipelago', 4, 7, 1973, 2, 'Nonfiction',
     'A history of the Soviet forced-labor camp system, built from Solzhenitsyn''s own imprisonment and testimony from hundreds of other prisoners. It documents arrests, interrogations, transport and camp life under Lenin and Stalin.',
     'https://openlibrary.org/search?title=The+Gulag+Archipelago&author=Aleksandr+Solzhenitsyn'),             -- 4
    ('book', 'Lolita', 5, 2, 1955, 1, 'Literary fiction',
     'Narrated by Humbert Humbert, a literature professor who becomes obsessed with and abuses a twelve-year-old girl, disguising his crimes in elaborate, self-justifying prose. Its subject led to obscenity bans in several countries.',
     'https://openlibrary.org/search?title=Lolita&author=Vladimir+Nabokov'),                                  -- 5
    ('book', 'Lady Chatterley''s Lover', 6, 1, 1928, 1, 'Literary fiction',
     'Constance Chatterley, married to a paralysed and emotionally distant aristocrat, begins an affair with the estate''s gamekeeper. Its frank sexual language kept it banned in Britain until the 1960 Penguin obscenity trial.',
     'https://openlibrary.org/search?title=Lady+Chatterley%27s+Lover&author=D.+H.+Lawrence'),                 -- 6
    ('book', 'Ulysses', 7, 11, 1922, 1, 'Modernist fiction',
     'Follows Leopold Bloom, Stephen Dedalus and Molly Bloom through a single day in Dublin, 16 June 1904, each chapter in a different style. Sexual passages led to its seizure and ban in the US and UK for over a decade.',
     'https://www.gutenberg.org/ebooks/4300'),                                                                -- 7
    ('book', 'Children of Gebelawi', 8, 9, 1959, 3, 'Allegorical fiction',
     'The generations of a Cairo alley live under the shadow of their remote patriarch Gebelawi, and each era produces a leader who tries to bring justice. The story was read as an allegory of the Abrahamic prophets, and al-Azhar condemned it.',
     'https://openlibrary.org/search?title=Children+of+Gebelawi&author=Naguib+Mahfouz'),                      -- 8
    ('book', 'All Quiet on the Western Front', 9, 10, 1929, 4, 'War fiction',
     'Paul Bäumer and his classmates enlist in the German army in World War I and are destroyed, physically and mentally, by the trenches. The Nazis burned it as unpatriotic for its portrayal of war as senseless.',
     'https://openlibrary.org/search?title=All+Quiet+on+the+Western+Front&author=Erich+Maria+Remarque'),      -- 9
    ('book', 'Lajja', 10, 5, 1993, 5, 'Political fiction',
     'A Hindu family in Bangladesh suffers violence in the days after the 1992 demolition of the Babri Masjid in India. Its depiction of attacks on the Hindu minority brought death threats that drove Nasrin into exile.',
     'https://openlibrary.org/search?title=Lajja&author=Taslima+Nasrin');                                     -- 10

-- Weak entity: (work_id, event_no)
INSERT INTO censorship_events (work_id, event_no, country_id, action, reason, year_start, year_end, notes) VALUES
    (1, 1, 7,  'banned', 'political', 1950, 1988, 'Circulated only in underground samizdat copies'),
    (2, 1, 3,  'banned', 'religious', 1988, NULL, 'India was the first country to ban its import'),
    (2, 2, 4,  'banned', 'religious', 1988, NULL, NULL),
    (2, 3, 5,  'banned', 'religious', 1988, NULL, NULL),
    (2, 4, 6,  'banned', 'religious', 1989, NULL, 'Followed by the fatwa against Rushdie'),
    (3, 1, 7,  'banned', 'political', 1957, 1988, 'Manuscript smuggled to Italy; first published in Italian'),
    (4, 1, 7,  'banned', 'political', 1973, 1989, 'First published in Paris'),
    (4, 2, 7,  'writer_exiled', 'political', 1974, NULL, 'Solzhenitsyn was expelled from the USSR in 1974'),
    (5, 1, 8,  'banned', 'obscenity', 1956, 1958, NULL),
    (5, 2, 1,  'banned', 'obscenity', 1955, 1959, NULL),
    (6, 1, 1,  'banned', 'obscenity', 1928, 1960, 'Ended by the Penguin Books obscenity trial'),
    (6, 2, 2,  'banned', 'obscenity', 1929, 1959, NULL),
    (7, 1, 2,  'banned', 'obscenity', 1921, 1933, 'Lifted by the United States v. One Book Called Ulysses decision'),
    (7, 2, 1,  'banned', 'obscenity', 1922, 1936, NULL),
    (8, 1, 9,  'banned', 'religious', 1959, 2006, 'Mahfouz was stabbed in 1994 partly over this novel'),
    (9, 1, 10, 'banned', 'political', 1933, 1945, 'Burned in the Nazi book burnings'),
    (10,1, 5,  'banned', 'religious', 1993, NULL, NULL),
    (10,2, 5,  'writer_exiled', 'religious', 1994, NULL, 'Nasrin was forced into exile in 1994');

INSERT INTO translations (work_id, language_id, translated_title, translator, year) VALUES
    (1,  4, 'Neunzehnhundertvierundachtzig', 'Kurt Wagenseil',               1950),
    (2,  8, '悪魔の詩',                       'Hitoshi Igarashi',             1990),
    (3,  6, 'Il dottor Živago',               'Pietro Zveteremich',           1957),
    (3,  1, 'Doctor Zhivago',                 'Max Hayward and Manya Harari', 1958),
    (4,  1, 'The Gulag Archipelago',          'Thomas P. Whitney',            1974),
    (5,  2, 'Лолита',                         'Vladimir Nabokov',             1967),
    (7,  7, 'Ulysse',                         'Auguste Morel',                1929),
    (8,  1, 'Children of Gebelawi',           'Philip Stewart',               1981),
    (8,  1, 'Children of the Alley',          'Peter Theroux',                1996),
    (9,  1, 'All Quiet on the Western Front', 'A. W. Wheen',                  1929),
    (10, 1, 'Shame',                          'Tutul Gupta',                  1994);

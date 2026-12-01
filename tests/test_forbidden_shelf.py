"""Tests for Forbidden Shelf: schema, constraints, imports, and failure cases.

    python3 -m unittest discover tests -v

Every test works on a temporary database; your forbidden_shelf.db is never touched.
The full-import tests need the downloads in .cache/ (run the import scripts once first);
they are skipped if the cache is missing.
"""
import contextlib
import io
import sqlite3
import struct
import sys
import tempfile
import unittest
import urllib.error
import zlib
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import import_banned_books as ibb  # noqa: E402
import import_library as il        # noqa: E402
from init_db import init_db        # noqa: E402

HAVE_CACHE = (ROOT / ".cache" / "TheUncensoredLibrary.zip").exists() and \
             (ROOT / ".cache" / f"wiki_banned_{ibb.WIKI_REVISION}.json").exists()


def quiet(fn, *args):
    """Run fn with its prints swallowed; return what it printed."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        fn(*args)
    return out.getvalue()


class TempDB(unittest.TestCase):
    """Fresh database (schema + seed) in a temp folder for each test."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "test.db"
        self.conn = init_db(self.path)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def q(self, sql, *args):
        return self.conn.execute(sql, args).fetchall()

    def one(self, sql, *args):
        return self.conn.execute(sql, args).fetchone()[0]

    def assertRejected(self, sql, *args):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(sql, args)


# ---------------------------------------------------------------------------
# Best case: the schema and seed data
# ---------------------------------------------------------------------------

class TestSeed(TempDB):
    def test_builds_with_expected_rows(self):
        counts = {t: self.one(f"SELECT COUNT(*) FROM {t}") for t in
                  ["countries", "languages", "writers", "works", "censorship_events", "translations"]}
        self.assertEqual(counts, dict(countries=11, languages=8, writers=10, works=10,
                                      censorship_events=18, translations=11))

    def test_no_broken_foreign_keys(self):
        self.assertEqual(self.q("PRAGMA foreign_key_check"), [])

    def test_every_seed_book_has_summary_and_link(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM works WHERE summary IS NULL OR read_url IS NULL"), 0)

    def test_rebuild_wipes_and_restores(self):
        self.conn.execute("DELETE FROM works")
        self.conn.commit()
        self.conn.close()
        self.conn = init_db(self.path)
        self.assertEqual(self.one("SELECT COUNT(*) FROM works"), 10)

    def test_join_across_all_tables(self):
        rows = self.q("""SELECT w.title, wr.name, c.name, l.name, e.action
                         FROM works w JOIN writers wr USING (writer_id)
                         JOIN censorship_events e USING (work_id)
                         JOIN countries c ON c.country_id = e.country_id
                         JOIN languages l ON l.language_id = w.original_language_id
                         WHERE w.title = 'Doctor Zhivago'""")
        self.assertEqual(rows, [("Doctor Zhivago", "Boris Pasternak", "Soviet Union", "Russian", "banned")])

    def test_still_banned_filter(self):
        titles = {r[0] for r in self.q("""SELECT DISTINCT w.title FROM works w JOIN censorship_events e USING (work_id)
                                          WHERE e.action = 'banned' AND e.year_end IS NULL""")}
        self.assertEqual(titles, {"The Satanic Verses", "Lajja"})


# ---------------------------------------------------------------------------
# Worst case: bad data must be rejected by the database itself
# ---------------------------------------------------------------------------

class TestConstraints(TempDB):
    def test_bad_work_type(self):
        self.assertRejected("INSERT INTO works (type, title, summary) VALUES ('poem', 'X', 's')")

    def test_missing_title(self):
        self.assertRejected("INSERT INTO works (type, title, summary) VALUES ('book', NULL, 's')")

    def test_book_needs_summary_or_text(self):
        self.assertRejected("INSERT INTO works (type, title) VALUES ('book', 'Nothing to show')")
        self.assertRejected("INSERT INTO works (type, title) VALUES ('article', 'Nothing to show')")

    def test_report_may_have_neither(self):
        self.conn.execute("INSERT INTO works (type, title) VALUES ('report', 'Placeholder report')")

    def test_year_out_of_range(self):
        self.assertRejected("INSERT INTO works (type, title, summary, year_published) VALUES ('book', 'X', 's', 3000)")
        self.assertRejected("INSERT INTO writers (name, birth_year) VALUES ('Time Traveller', 999)")

    def test_rank_out_of_range(self):
        self.assertRejected("INSERT INTO countries (name, region, press_freedom_rank) VALUES ('Atlantis', 'Sea', 0)")
        self.assertRejected("INSERT INTO countries (name, region, press_freedom_rank) VALUES ('Atlantis', 'Sea', 181)")

    def test_duplicate_names(self):
        self.assertRejected("INSERT INTO countries (name, region) VALUES ('Iran', 'Middle East')")
        self.assertRejected("INSERT INTO languages (name, family, script) VALUES ('English', 'x', 'y')")
        self.assertRejected("INSERT INTO writers (name) VALUES ('George Orwell')")

    def test_duplicate_book_by_same_writer(self):
        self.assertRejected("INSERT INTO works (type, title, writer_id, summary) VALUES ('book', 'Lolita', 5, 's')")

    def test_bad_writer_status(self):
        self.assertRejected("INSERT INTO writers (name, status) VALUES ('X', 'missing')")

    def test_bad_event_values(self):
        base = "INSERT INTO censorship_events (work_id, event_no, country_id, action, reason, year_start, year_end) VALUES "
        self.assertRejected(base + "(1, 9, 1, 'banned', 'boredom', 1950, NULL)")        # reason not allowed
        self.assertRejected(base + "(1, 9, 1, 'tickled', 'political', 1950, NULL)")     # action not allowed
        self.assertRejected(base + "(1, 0, 1, 'banned', 'political', 1950, NULL)")      # event_no must be > 0
        self.assertRejected(base + "(1, 9, 1, 'banned', 'political', 1960, 1950)")      # lifted before banned
        self.assertRejected(base + "(1, 1, 1, 'banned', 'political', 1950, NULL)")      # duplicate (work, event_no)

    def test_unknown_ban_year_is_allowed(self):
        self.conn.execute("""INSERT INTO censorship_events (work_id, event_no, country_id, action, reason)
                             VALUES (1, 9, 1, 'banned', 'political')""")

    def test_foreign_keys_enforced(self):
        self.assertRejected("INSERT INTO works (type, title, writer_id, summary) VALUES ('book', 'X', 9999, 's')")
        self.assertRejected("""INSERT INTO censorship_events (work_id, event_no, country_id, action, reason, year_start)
                               VALUES (9999, 1, 1, 'banned', 'political', 2000)""")
        self.assertRejected("INSERT INTO translations (work_id, language_id, translated_title) VALUES (1, 9999, 'X')")

    def test_translation_needs_title(self):
        self.assertRejected("INSERT INTO translations (work_id, language_id) VALUES (1, 2)")


class TestDeletes(TempDB):
    def test_deleting_work_cascades(self):
        self.conn.execute("DELETE FROM works WHERE title = 'The Satanic Verses'")
        self.assertEqual(self.one("SELECT COUNT(*) FROM censorship_events WHERE work_id = 2"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translations WHERE work_id = 2"), 0)

    def test_cannot_delete_writer_with_works(self):
        self.assertRejected("DELETE FROM writers WHERE name = 'George Orwell'")

    def test_cannot_delete_language_in_use(self):
        self.assertRejected("DELETE FROM languages WHERE name = 'Russian'")

    def test_cannot_delete_country_that_banned_something(self):
        self.assertRejected("DELETE FROM countries WHERE name = 'Soviet Union'")

    def test_deleting_country_unlinks_writers(self):
        # Ireland banned nothing in the seed, but is James Joyce's home country
        self.conn.execute("DELETE FROM works WHERE country_id = 11")
        self.conn.execute("DELETE FROM countries WHERE name = 'Ireland'")
        self.assertIsNone(self.one("SELECT country_id FROM writers WHERE name = 'James Joyce'"))

    def test_deleting_outlet_unlinks_works(self):
        oid = self.conn.execute("INSERT INTO outlets (name) VALUES ('Test Gazette')").lastrowid
        self.conn.execute("UPDATE works SET outlet_id = ? WHERE work_id = 1", (oid,))
        self.conn.execute("DELETE FROM outlets WHERE outlet_id = ?", (oid,))
        self.assertIsNone(self.one("SELECT outlet_id FROM works WHERE work_id = 1"))


# ---------------------------------------------------------------------------
# Building blocks of the import scripts
# ---------------------------------------------------------------------------

def nbt_string(s):
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


class TestMinecraftReader(unittest.TestCase):
    def test_reads_nested_book_with_arrays(self):
        # compound { id: "minecraft:written_book", Data: int-array[3], components: {...} }
        book = (b"\x08" + nbt_string("id") + nbt_string("minecraft:written_book")
                + b"\x0b" + nbt_string("Data") + struct.pack(">i", 3) + struct.pack(">iii", 1, 2, 3)
                + b"\x0a" + nbt_string("components")
                + b"\x0a" + nbt_string("minecraft:written_book_content")
                + b"\x08" + nbt_string("author") + nbt_string("RSF")
                + b"\x09" + nbt_string("pages") + b"\x08" + struct.pack(">i", 2)
                + nbt_string("Привет §lworld") + nbt_string("(...)page two")
                + b"\x00" + b"\x00" + b"\x00")
        root = il.NBTReader(b"\x0a" + nbt_string("") + book).root()
        found = []
        il.walk({"x": 1, "y": 2, "z": 3, "Items": [root]}, None, found)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["author"], "RSF")
        self.assertEqual(found[0]["pos"], (1, 2, 3))
        self.assertEqual(il.clean(" ".join(found[0]["pages"])), "Привет world page two")

    def test_corrupted_text_does_not_crash(self):
        self.assertIn("�", il._mutf8(b"ok \xf4\x01 bad"))

    def test_region_file_with_empty_slots(self):
        payload = b"\x0a" + nbt_string("") + b"\x00"
        data = bytearray(8192)
        data[0:3] = (2).to_bytes(3, "big")                     # chunk 0 at sector 2
        comp = zlib.compress(payload)
        data += (len(comp) + 1).to_bytes(4, "big") + b"\x02" + comp
        self.assertEqual(list(il.region_chunks(bytes(data))), [payload])

    def test_bad_download_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            fake = Path(d) / "not_a_zip.html"
            fake.write_text("<html>Google Drive quota exceeded</html>")
            with mock.patch.object(il, "MAP_ZIP", Path(d) / "map.zip"), \
                 mock.patch.object(il, "CACHE", Path(d)), \
                 mock.patch.object(il, "MAP_URL", fake.as_uri()):
                with self.assertRaises(SystemExit) as e:
                    quiet(il.download_map)
                self.assertIn("Download failed", str(e.exception))
                self.assertFalse((Path(d) / "map.zip").exists())


class TestBannedBooksHelpers(unittest.TestCase):
    def test_wikipedia_table_parsing(self):
        p = ibb.TableParser()
        p.feed("""<h2>Albania</h2><table class="wikitable"><tr><th>Title</th><th>Author(s)</th><th>Notes</th></tr>
                  <tr><td><a href="/wiki/The_Monster">Përbindëshi</a> (The Monster) (1965)</td><td>Ismail Kadare</td>
                  <td>Banned for 25 years.<sup class="reference">[1]</sup> [failed verification]</td></tr></table>""")
        table = p.tables[0]
        self.assertEqual(table["heading"], "Albania")
        title, author, notes = table["rows"][1]
        self.assertEqual(title["link"], "The Monster")
        self.assertEqual(author["text"], "Ismail Kadare")
        self.assertEqual(notes["text"], "Banned for 25 years.")

    def test_reason_classification(self):
        self.assertEqual(ibb.reason_of("Banned for obscenity"), "obscenity")
        self.assertEqual(ibb.reason_of("Considered blasphemous against Islam"), "religious")
        self.assertEqual(ibb.reason_of("Critical of the communist government"), "political")
        self.assertEqual(ibb.reason_of(""), "other")

    def test_ban_year_ignores_years_before_publication(self):
        self.assertEqual(ibb.ban_year("Banned in 1933 by the Nazis", 1929), 1933)
        self.assertIsNone(ibb.ban_year("Banned; it describes events of 1918", 1950))
        self.assertIsNone(ibb.ban_year("", None))

    def test_title_matching_ignores_case_accents_and_articles(self):
        self.assertEqual(ibb.norm("The Noli Me Tángere"), ibb.norm("noli me tangere"))

    def test_gutenberg_all_mirrors_down(self):
        with tempfile.TemporaryDirectory() as d, \
             mock.patch.object(ibb, "CACHE", Path(d)), \
             mock.patch.object(ibb, "fetch", side_effect=urllib.error.URLError("offline")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertIsNone(ibb.gutenberg_text(999999))
            self.assertIn("could not download", out.getvalue())

    def test_gutenberg_header_and_footer_removed(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(ibb, "CACHE", Path(d)):
            (Path(d) / "gutenberg").mkdir()
            (Path(d) / "gutenberg" / "pg1.txt").write_text(
                "License junk\n*** START OF THE PROJECT GUTENBERG EBOOK X ***\nCall me Ishmael.\n"
                "*** END OF THE PROJECT GUTENBERG EBOOK X ***\nMore license", encoding="utf-8")
            self.assertEqual(ibb.gutenberg_text(1), "Call me Ishmael.")


# ---------------------------------------------------------------------------
# The full pipeline, on a temporary database (uses the cached downloads)
# ---------------------------------------------------------------------------

@unittest.skipUnless(HAVE_CACHE, "run the import scripts once to fill .cache/")
class TestFullImport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name) / "full.db"
        init_db(cls.path).close()
        with mock.patch.object(il, "DB_PATH", cls.path), mock.patch.object(ibb, "DB_PATH", cls.path):
            cls.first = quiet(il.main) + quiet(ibb.main)
            cls.second = quiet(il.main) + quiet(ibb.main)
        cls.conn = sqlite3.connect(cls.path)

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()
        cls.tmp.cleanup()

    def one(self, sql, *a):
        return self.conn.execute(sql, a).fetchone()[0]

    def test_counts(self):
        counts = dict(self.conn.execute("SELECT type, COUNT(*) FROM works GROUP BY type").fetchall())
        self.assertEqual(counts, {"article": 83, "book": 381, "report": 199})

    def test_running_twice_adds_nothing(self):
        self.assertIn("Added 0 works, 0 translations, 0 censorship events", self.second)
        self.assertIn("Added 0 books, 0 bans, 0 translations; 0 books got full text", self.second)

    def test_integrity_after_import(self):
        self.assertEqual(self.conn.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(self.conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_no_duplicate_books(self):
        self.assertEqual(self.conn.execute(
            "SELECT lower(title) FROM works WHERE type = 'book' GROUP BY lower(title) HAVING COUNT(*) > 1").fetchall(), [])

    def test_every_book_and_article_is_readable_somehow(self):
        self.assertEqual(self.one("""SELECT COUNT(*) FROM works w WHERE type IN ('book', 'article')
            AND summary IS NULL AND full_text IS NULL
            AND NOT EXISTS (SELECT 1 FROM translations t WHERE t.work_id = w.work_id AND t.full_text IS NOT NULL)"""), 0)

    def test_full_texts(self):
        self.assertEqual(self.one("""SELECT COUNT(*) FROM works w WHERE type = 'book' AND (full_text IS NOT NULL OR
            EXISTS (SELECT 1 FROM translations t WHERE t.work_id = w.work_id AND t.full_text IS NOT NULL))"""), 32)
        self.assertGreater(self.one("SELECT length(full_text) FROM works WHERE title = 'Ulysses'"), 1_000_000)

    def test_volumes_joined_without_repeated_headers(self):
        self.assertEqual(self.one("""SELECT COUNT(*) FROM translations
                                     WHERE full_text LIKE '%Vol. 2%' OR full_text LIKE '%Vol. 3%'"""), 0)

    def test_no_minecraft_formatting_left(self):
        # only texts from the Minecraft map: Gutenberg books legitimately use § for sections
        self.assertEqual(self.one("""SELECT COUNT(*) FROM works WHERE type IN ('article', 'report')
                                     AND (full_text LIKE '%§%' OR full_text LIKE '%(...)%')"""), 0)
        self.assertEqual(self.one("""SELECT COUNT(*) FROM translations t JOIN works w USING (work_id)
                                     WHERE w.type = 'article' AND (t.full_text LIKE '%§%' OR t.full_text LIKE '%(...)%')"""), 0)

    def test_non_latin_text_survives(self):
        persian = self.one("SELECT full_text FROM works WHERE title = 'In the Name of the Pen'")
        self.assertIn("روزنامه", persian)

    def test_search_country_returns_books_and_articles(self):
        types = {r[0] for r in self.conn.execute("""SELECT DISTINCT w.type FROM works w
            JOIN censorship_events e USING (work_id) JOIN countries c ON c.country_id = e.country_id
            WHERE c.name = 'Russia'""")}
        self.assertEqual(types, {"book", "article"})

    def test_press_freedom_ranks(self):
        self.assertEqual(self.one("SELECT press_freedom_rank FROM countries WHERE name = 'Norway'"), 1)
        self.assertEqual(self.one("SELECT press_freedom_rank FROM countries WHERE name = 'Eritrea'"), 180)
        self.assertEqual(self.one("SELECT COUNT(*) FROM countries WHERE region = 'Other'"), 0)

    def test_imports_in_reverse_order_give_same_result(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "reverse.db"
            init_db(path).close()
            with mock.patch.object(il, "DB_PATH", path), mock.patch.object(ibb, "DB_PATH", path):
                quiet(ibb.main)
                quiet(il.main)
            with sqlite3.connect(path) as c:
                for t in ["works", "censorship_events", "translations", "writers"]:
                    self.assertEqual(c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0],
                                     self.one(f"SELECT COUNT(*) FROM {t}"), t)


class TestMissingDatabase(unittest.TestCase):
    def test_imports_refuse_without_database(self):
        with tempfile.TemporaryDirectory() as d:
            missing = Path(d) / "nope.db"
            for module in (il, ibb):
                with mock.patch.object(module, "DB_PATH", missing), self.assertRaises(SystemExit) as e:
                    module.main()
                self.assertIn("init_db.py", str(e.exception))
                self.assertFalse(missing.exists())


if __name__ == "__main__":
    unittest.main()

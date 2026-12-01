"""Tests for the terminal app: the query layer, validation, and the screens driven by keys.

    python3 -m unittest discover tests -v

They run on a temporary copy of the starter library (init_db.py), with animations off.
The screen tests need Textual (pip install -r requirements.txt) and are skipped without it.
"""
import asyncio
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from init_db import init_db          # noqa: E402
from forbidden_shelf import db        # noqa: E402

try:
    import textual  # noqa: F401
    HAVE_TEXTUAL = True
except ImportError:
    HAVE_TEXTUAL = False

GOOD_WORK = {"type": "book", "title": "The Test of Time", "writer": "Ada Example",
             "year_published": "1999", "language": "English", "country": "Iran",
             "genre": "Novel", "summary": "A book written for the tests.",
             "read_url": "https://example.org/book"}
GOOD_EVENT = {"ban_country": "Iran", "action": "banned", "reason": "political",
              "year_start": "2001", "year_end": "", "notes": "Seized at the border"}


class StarterDB(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "test.db"
        init_db(self.path).close()
        self.conn = db.connect(self.path)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()


class TestSqlFiles(StarterDB):
    """The SQL lives in queries/*.sql; check every statement there against the real schema."""

    def test_every_named_query_compiles(self):
        from forbidden_shelf.queries import Q
        self.assertGreater(len(Q), 50)
        for name in sorted(Q):
            with self.subTest(query=name):
                sql = Q[name]
                params = {p: None for p in __import__("re").findall(r":([a-z_]+)", sql)}
                self.conn.execute("EXPLAIN " + sql, params)     # parses and plans, runs nothing

    def test_section_order_matches_the_app(self):
        cases = (__import__("pathlib").Path(db.ROOT, "queries", "views.sql")).read_text()
        order = __import__("re").findall(r"WHEN '([^']+)'\s+THEN \d", cases)
        self.assertEqual(order, db.SECTIONS)

    def test_parse_rejects_a_name_used_twice(self):
        from forbidden_shelf.queries import parse
        self.assertEqual(parse("-- name: a\nSELECT 1;\n-- name: b\nSELECT 2;"),
                         {"a": "SELECT 1;", "b": "SELECT 2;"})
        with self.assertRaises(ValueError):
            parse("-- name: a\nSELECT 1;\n-- name: a\nSELECT 2;")


class TestQueries(StarterDB):
    def test_a_search_on_the_shelves_matches_the_search(self):
        for term in ["Orwell", "Iran", "freedom"]:
            found, _ = db.search(self.conn, term)
            shelved, _ = db.catalog(self.conn, db.Filters(query=term))
            self.assertEqual(sorted(r["work_id"] for r in found),
                             sorted(r["work_id"] for r in shelved), term)

    def test_text_slice_cuts_in_sql(self):
        wid = db.create_work(self.conn, GOOD_WORK)
        self.conn.execute("UPDATE works SET full_text = ? WHERE work_id = ?", ("abcdefghij" * 100, wid))
        head, total = db.text_slice(self.conn, wid, None, 1, 15)
        self.assertEqual((head, total), ("abcdefghijabcde", 1000))
        self.assertEqual(db.text_slice(self.conn, 999999), ("", 0))

    def test_first_pages_match_the_whole_book(self):
        """The reader shows pages set from the opening chunk before the rest arrives;
        they must be the same pages the whole book gives."""
        from forbidden_shelf.screens import paginate
        paras = [" ".join(f"word{i}x{j}" for j in range(5 + i % 40)) + "." for i in range(3000)]
        body = "\n\n".join(paras)
        head = body[:12000]
        head = head[:head.rfind("\n\n")]
        quick = paginate(head, 60, 25)[:-1]
        whole = paginate(body, 60, 25)
        self.assertTrue(quick)
        self.assertEqual(quick, whole[:len(quick)])

    def test_catalog_lists_every_work_in_shelf_order(self):
        rows, q = db.catalog(self.conn, db.Filters())
        self.assertEqual(len(rows), self.conn.execute("SELECT COUNT(*) FROM works").fetchone()[0])
        order = [db.SECTIONS.index(r["section"]) for r in rows]
        self.assertEqual(order, sorted(order))
        self.assertIn("SELECT", q.shown)

    def test_filters_combine(self):
        cid = self.conn.execute("SELECT country_id FROM countries WHERE name = 'Soviet Union'"
                                ).fetchone()[0]
        rows, q = db.catalog(self.conn, db.Filters(country_id=cid, country="Soviet Union"))
        self.assertTrue(rows)
        self.assertTrue(all("Soviet Union" in r["banned_in"] for r in rows))
        self.assertIn("Soviet Union", q.shown)
        rows2, _ = db.catalog(self.conn, db.Filters(country_id=cid, year_from=1000, year_to=1001))
        self.assertEqual(rows2, [])

    def test_search_finds_titles_and_writers(self):
        results, _ = db.search(self.conn, "orwell")
        self.assertTrue(any("Orwell" in r["writer"] for r in results))
        self.assertEqual(db.search(self.conn, "   ")[0], [])
        self.assertEqual(db.search(self.conn, "zzzzqqq")[0], [])

    def test_search_is_safe_with_quotes_and_wildcards(self):
        for text in ["'; DROP TABLE works; --", "%", "_", '"']:
            db.search(self.conn, text)
        self.assertTrue(self.conn.execute("SELECT COUNT(*) FROM works").fetchone()[0])


class TestValidation(StarterDB):
    def assertFields(self, fn, *fields):
        with self.assertRaises(db.ValidationError) as cm:
            fn()
        for f in fields:
            self.assertIn(f, cm.exception.errors)
        return cm.exception.errors

    def test_create_and_read_back(self):
        wid = db.create_work(self.conn, GOOD_WORK, GOOD_EVENT)
        w = db.work(self.conn, wid)
        self.assertEqual(w["title"], "The Test of Time")
        self.assertEqual(w["events"][0]["country"], "Iran")
        self.assertEqual(w["events"][0]["event_no"], 1)

    def test_empty_form_names_every_missing_field(self):
        self.assertFields(lambda: db.validate_work(self.conn, {"type": "book"}),
                          "title", "writer", "summary")

    def test_bad_values(self):
        bad = dict(GOOD_WORK, year_published="19x9", country="Atlantis", read_url="example",
                   language="Klingon")
        self.assertFields(lambda: db.validate_work(self.conn, bad),
                          "year_published", "country", "read_url", "language")
        self.assertFields(lambda: db.validate_work(self.conn, dict(GOOD_WORK, year_published="3000")),
                          "year_published")

    def test_event_years_must_be_in_order(self):
        errs = self.assertFields(
            lambda: db.validate_event(self.conn, dict(GOOD_EVENT, year_start="2010", year_end="2000")),
            "year_end")
        self.assertIn("after", errs["year_end"])
        self.assertFields(lambda: db.validate_event(self.conn, dict(GOOD_EVENT, ban_country="")),
                          "ban_country")

    def test_duplicate_title_for_same_writer(self):
        db.create_work(self.conn, GOOD_WORK)
        self.assertFields(lambda: db.create_work(self.conn, GOOD_WORK), "title")

    def test_failed_create_leaves_nothing_behind(self):
        before = self.conn.execute("SELECT COUNT(*) FROM works").fetchone()[0]
        with self.assertRaises(db.ValidationError):
            db.create_work(self.conn, GOOD_WORK, dict(GOOD_EVENT, ban_country="Nowhere"))
        self.assertEqual(before, self.conn.execute("SELECT COUNT(*) FROM works").fetchone()[0])

    def test_update_and_delete_cascade(self):
        wid = db.create_work(self.conn, GOOD_WORK, GOOD_EVENT)
        db.add_event(self.conn, wid, dict(GOOD_EVENT, ban_country="Soviet Union", year_start="2005"))
        db.update_work(self.conn, wid, dict(GOOD_WORK, title="A Better Title"))
        self.assertEqual(db.work(self.conn, wid)["title"], "A Better Title")
        self.assertEqual(db.delete_preview(self.conn, wid)["events"], 2)
        db.delete_work(self.conn, wid)
        self.assertIsNone(db.work(self.conn, wid))
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM censorship_events WHERE work_id = ?", (wid,)).fetchone()[0], 0)
        with self.assertRaises(LookupError):
            db.delete_work(self.conn, wid)


class _Event:
    def stop(self):
        pass


@unittest.skipUnless(HAVE_TEXTUAL, "Textual is not installed")
class TestScreens(StarterDB):
    """Drive the real app with key presses, the way a person would."""

    def run_app(self, script):
        from forbidden_shelf.app import ForbiddenShelf

        async def go():
            app = ForbiddenShelf(self.path, motion=False)
            async with app.run_test(size=(120, 36)) as pilot:
                await pilot.pause()
                await script(app, pilot)
        asyncio.run(go())

    def test_menu_to_shelves_and_back(self):
        async def script(app, pilot):
            self.assertEqual(type(app.screen).__name__, "HomeScreen")
            await pilot.press("a")
            self.assertEqual(type(app.screen).__name__, "ShelfScreen")
            case = app.screen.query_one("Bookcase")
            await pilot.press("right", "right")
            self.assertEqual(case.cursor, 2)
            await pilot.press("enter")
            self.assertEqual(type(app.screen).__name__, "ReaderScreen")
            await pilot.press("escape")
            self.assertEqual(type(app.screen).__name__, "ShelfScreen")
            await pilot.press("h")
            self.assertEqual(type(app.screen).__name__, "HomeScreen")
        self.run_app(script)

    def test_scrolling_is_smooth_not_page_by_page(self):
        for n in range(120):                           # enough books for a tall case
            db.create_work(self.conn, dict(GOOD_WORK, title=f"A Rather Long Test Title Number {n}"))

        async def script(app, pilot):
            await pilot.press("a")
            case = app.screen.query_one("Bookcase")
            self.assertEqual(case.view_row, 0)
            self.assertGreater(case.max_offset, case.SCROLL_STEP)
            case.on_mouse_scroll_down(_Event())        # one tick moves a couple of rows
            self.assertEqual(case.view_row, case.SCROLL_STEP)
            for _ in range(5):                         # sideways ticks in a swipe change nothing
                case.on_mouse_scroll_left(_Event())
                case.on_mouse_scroll_right(_Event())
            self.assertEqual(case.view_row, case.SCROLL_STEP)
            for _ in range(500):                       # and it stops at the bottom
                case.on_mouse_scroll_down(_Event())
            self.assertEqual(case.view_row, case.max_offset)
            await pilot.press("right")                 # the keys pick up from what's on screen
            self.assertTrue(case._in_view(case._slot(case.cursor)))
            for _ in range(500):
                case.on_mouse_scroll_up(_Event())
            self.assertEqual(case.view_row, 0)
        self.run_app(script)

    def test_the_cat_meows_when_you_linger(self):
        for n in range(40):
            db.create_work(self.conn, dict(GOOD_WORK, title=f"Book {n}"))

        async def script(app, pilot):
            from types import SimpleNamespace
            from forbidden_shelf.shelf import SAYS
            await pilot.press("a")
            case = app.screen.query_one("Bookcase")
            self.assertIn("cat", case.speakers)       # Fiction has the cat
            cx, cw, ctop, cbottom = case.speakers["cat"]
            case.glide_to(ctop // 2 - 2, smooth=False)
            case.on_mouse_move(SimpleNamespace(x=cx + 2, y=ctop // 2 + 1 - case.view_row))
            self.assertIsNone(case.speaking)            # not straight away
            await pilot.pause(case.LINGER + 0.3)
            self.assertEqual(case.speaking, "cat")
            self.assertEqual(SAYS["cat"], "Meow!")
            case.on_mouse_move(SimpleNamespace(x=0, y=0))
            self.assertIsNone(case.speaking)
        self.run_app(script)

    def test_jason_says_hello_when_you_linger(self):
        for n in range(40):
            db.create_work(self.conn, dict(GOOD_WORK, title=f"Book {n}"))

        async def script(app, pilot):
            from types import SimpleNamespace
            await pilot.press("a")
            case = app.screen.query_one("Bookcase")
            self.assertIsNotNone(case.jason)
            jx, jw, jtop, jbottom = case.jason
            case.on_mouse_move(SimpleNamespace(x=jx + 3, y=jtop // 2 + 2))
            self.assertFalse(case.bubble)              # not straight away
            await pilot.pause(case.LINGER + 0.3)
            self.assertTrue(case.bubble)
            case.on_mouse_move(SimpleNamespace(x=0, y=0))
            self.assertFalse(case.bubble)
        self.run_app(script)

    def test_genre_filter_and_reset(self):
        async def script(app, pilot):
            await pilot.press("a", "g")
            await pilot.press(*"fiction")
            await pilot.press("enter")
            await pilot.pause()
            shelf = app.screen
            self.assertEqual(shelf.filters.section, "Fiction")
            self.assertTrue(all(r["section"] == "Fiction" for r in shelf.rows))
            await pilot.press("g", "escape")           # esc on a picker changes nothing
            self.assertEqual(shelf.filters.section, "Fiction")
            await pilot.press("r")
            self.assertEqual(shelf.filters.section, "")
        self.run_app(script)

    def test_add_with_errors_then_success(self):
        async def script(app, pilot):
            await pilot.press("a", "n")
            form = app.screen
            await pilot.press("ctrl+s")                # empty form
            self.assertIs(app.screen, form)
            self.assertIn("Write the title.", str(form.query_one("#err-title").render()))
            form.query_one("#f-title Input").value = "A Book From The Test"
            form.query_one("#f-writer Input").value = "Test Writer"
            form.query_one("#summary").text = "Written by a test."
            form.query_one("#f-ban_country Input").value = "Iran"
            form.query_one("#f-year_start Input").value = "2020"
            form.query_one("#f-year_end Input").value = "2010"
            await pilot.press("ctrl+s")
            self.assertIs(app.screen, form)            # end year before start year
            self.assertIn("after", str(form.query_one("#err-year_end").render()))
            form.query_one("#f-year_end Input").value = ""
            await pilot.press("ctrl+s")
            await pilot.pause()
            self.assertEqual(type(app.screen).__name__, "ShelfScreen")
            row = self.conn.execute("SELECT work_id FROM works WHERE title = ?",
                                    ("A Book From The Test",)).fetchone()
            self.assertIsNotNone(row)
            case = app.screen.query_one("Bookcase")
            self.assertEqual(app.screen.rows[case.cursor]["work_id"], row[0])
        self.run_app(script)

    def test_edit_and_delete(self):
        wid = db.create_work(self.conn, GOOD_WORK, GOOD_EVENT)

        async def script(app, pilot):
            from forbidden_shelf.screens import ReaderScreen
            app.push_screen(ReaderScreen(wid))
            await pilot.pause()
            await pilot.press("e")
            app.screen.query_one("#f-title Input").value = "Edited In A Test"
            await pilot.press("ctrl+s")
            await pilot.pause()
            self.assertEqual(db.work(self.conn, wid)["title"], "Edited In A Test")
            await pilot.press("x")
            await pilot.press("n")                     # keep it
            self.assertIsNotNone(db.work(self.conn, wid))
            await pilot.press("x", "y")                # delete it
            await pilot.pause()
            self.assertIsNone(db.work(self.conn, wid))
            self.assertEqual(type(app.screen).__name__, "HomeScreen")
        self.run_app(script)

    def test_search_screen(self):
        async def script(app, pilot):
            await pilot.press("b")
            await pilot.press(*"orwell")
            await pilot.pause(0.6)
            screen = app.screen
            self.assertTrue(screen.results)
            await pilot.press("ctrl+s")
            await pilot.pause()
            self.assertEqual(type(app.screen).__name__, "ShelfScreen")
            self.assertEqual(len(app.screen.rows), len(screen.results))
        self.run_app(script)


if __name__ == "__main__":
    unittest.main()

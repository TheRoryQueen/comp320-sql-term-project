"""Load government-banned books into forbidden_shelf.db.

Source: Wikipedia's "List of books banned by governments" (pinned to one revision so the
data never shifts), with:
  - each book's summary from its own Wikipedia article (credited), when it has one
  - its original language from Wikidata
  - the full text from Project Gutenberg for the public-domain books (banned_books_manifest.py)
  - a link to read, borrow or buy it (Gutenberg or Open Library)

    python3 init_db.py
    python3 import_library.py        # optional, any order
    python3 import_banned_books.py

Downloads are cached in .cache/. Running it twice does not add anything twice.
"""
import html
import json
import re
import sqlite3
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

from forbidden_shelf.queries import Q
from banned_books_manifest import COUNTRY_HEADINGS, GUTENBERG, LANGUAGE_NAMES, LANGUAGES
from import_library import REGION_OF, RENAME

HERE = Path(__file__).parent
DB_PATH = HERE / "forbidden_shelf.db"
CACHE = HERE / ".cache"
WIKI_REVISION = 1386911667          # "List of books banned by governments", 21 November 2026
UA = {"User-Agent": "ForbiddenShelf-class-project/1.0 (educational use)"}
LIST_SOURCE = "Wikipedia, \"List of books banned by governments\""


# ---------------------------------------------------------------------------
# Downloads (cached)
# ---------------------------------------------------------------------------

def fetch(url, tries=6):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < tries - 1:
                time.sleep(min(int(e.headers.get("Retry-After") or 10), 60))
                continue
            raise


def cached_json(name, make):
    path = CACHE / name
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    data = make()
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def api(base, **params):
    return json.loads(fetch(base + "?" + urllib.parse.urlencode(dict(params, format="json", formatversion=2))))


def wiki_list_html():
    return cached_json(f"wiki_banned_{WIKI_REVISION}.json", lambda: api(
        "https://en.wikipedia.org/w/api.php", action="parse", oldid=WIKI_REVISION, prop="text"))["parse"]["text"]


def wiki_extracts(titles):
    def make():
        out, titles_ = {}, sorted(titles)
        for i in range(0, len(titles_), 20):
            r = api("https://en.wikipedia.org/w/api.php", action="query", titles="|".join(titles_[i:i + 20]),
                    prop="extracts|pageprops", exintro=1, explaintext=1, exsentences=4, redirects=1,
                    ppprop="wikibase_item")["query"]
            norm = {n["from"]: n["to"] for n in r.get("normalized", [])}
            redir = {n["from"]: n["to"] for n in r.get("redirects", [])}
            pages = {p["title"]: p for p in r["pages"]}
            for t in titles_[i:i + 20]:
                p = pages.get(redir.get(norm.get(t, t), norm.get(t, t)))
                if p and "missing" not in p:
                    out[t] = dict(title=p["title"], extract=p.get("extract", ""),
                                  qid=p.get("pageprops", {}).get("wikibase_item"))
            time.sleep(0.5)
        return out
    return cached_json("wiki_extracts.json", make)


def wikidata_languages(qids):
    def make():
        qids_, claims = sorted(qids), {}
        for i in range(0, len(qids_), 50):
            ents = api("https://www.wikidata.org/w/api.php", action="wbgetentities",
                       ids="|".join(qids_[i:i + 50]), props="claims")["entities"]
            for q, e in ents.items():
                claims[q] = [c["mainsnak"]["datavalue"]["value"]["id"]
                             for c in e.get("claims", {}).get("P407", []) if c["mainsnak"].get("datavalue")]
            time.sleep(3)
        lang_ids, labels = sorted({l for ls in claims.values() for l in ls}), {}
        for i in range(0, len(lang_ids), 50):
            ents = api("https://www.wikidata.org/w/api.php", action="wbgetentities",
                       ids="|".join(lang_ids[i:i + 50]), props="labels", languages="en")["entities"]
            labels.update({k: v.get("labels", {}).get("en", {}).get("value", k) for k, v in ents.items()})
            time.sleep(3)
        return {q: [labels[l] for l in ls] for q, ls in claims.items()}
    return cached_json("wikidata_languages.json", make)


def gutenberg_text(ebook):
    path = CACHE / "gutenberg" / f"pg{ebook}.txt"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tail = f"cache/epub/{ebook}/pg{ebook}.txt"
        # Gutenberg's own mirror first, then the main site, then the Wayback Machine.
        # tries=1: a mirror that is down should not hold up the import.
        for base in ("https://gutenberg.pglaf.org/", "https://www.gutenberg.org/",
                     "https://web.archive.org/web/2025id_/https://www.gutenberg.org/"):
            try:
                data = fetch(base + tail, tries=1)
                if b"*** START OF" in data:
                    path.write_bytes(data)
                    print(f"  downloaded Gutenberg #{ebook}", flush=True)
                    break
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                continue
        else:
            print(f"  warning: could not download Gutenberg #{ebook}")
            return None
    text = path.read_text(encoding="utf-8-sig")
    start = re.search(r"\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*", text)
    end = re.search(r"\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG EBOOK", text)
    return text[start.end() if start else 0: end.start() if end else len(text)].strip()


# ---------------------------------------------------------------------------
# Parse the Wikipedia tables (standard library only)
# ---------------------------------------------------------------------------

class TableParser(HTMLParser):
    """Collects (section heading, header cells, rows) for every table.wikitable."""

    def __init__(self):
        super().__init__()
        self.tables, self.heading, self.in_heading = [], None, False
        self.table = self.row = self.cell = None
        self.skip = 0          # inside <sup class=reference> or <style>

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.skip or (tag == "sup" and "reference" in (a.get("class") or "")) or tag == "style":
            self.skip += 1
            return
        if tag in ("h2", "h3"):
            self.in_heading, self.heading = True, ""
        elif tag == "table" and "wikitable" in (a.get("class") or ""):
            self.table = dict(heading=self.heading, rows=[])
        elif self.table is not None and tag == "tr":
            self.row = []
        elif self.row is not None and tag in ("td", "th"):
            self.cell = dict(text="", link=None, th=tag == "th")
        elif self.cell is not None and tag == "a" and self.cell["link"] is None:
            href = a.get("href", "")
            if href.startswith("/wiki/") and ":" not in href[6:]:
                self.cell["link"] = urllib.parse.unquote(href[6:]).replace("_", " ")
        elif self.cell is not None and tag == "br":
            self.cell["text"] += " "

    def handle_endtag(self, tag):
        if self.skip:
            self.skip -= 1
            return
        if tag in ("h2", "h3"):
            self.in_heading = False
        elif tag in ("td", "th") and self.cell is not None:
            # drop Wikipedia editor tags like [citation needed] / [failed verification]
            text = re.sub(r"\[\s*(citation needed|failed verification|clarification needed|when\?|who\?|"
                          r"according to whom\?|dubious[^\]]*|better source needed|unreliable source\?)\s*\]", "",
                          self.cell["text"], flags=re.I)
            self.cell["text"] = " ".join(text.split())
            self.row.append(self.cell)
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.row:
                self.table["rows"].append(self.row)
            self.row = None
        elif tag == "table" and self.table is not None:
            self.tables.append(self.table)
            self.table = None

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_heading:
            self.heading += data.strip()
        elif self.cell is not None:
            self.cell["text"] += data


def norm(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    words = re.sub(r"[^a-z0-9 ]", " ", t).split()
    while words and words[0] in ("the", "a", "an"):
        words = words[1:]
    return " ".join(words)


def year_in(text, lo=1000):
    m = re.search(r"\b(1[0-9]{3}|20[0-2][0-9])\b", text or "")
    return int(m.group(1)) if m and int(m.group(1)) >= lo else None


def ban_year(notes, published):
    for pat in (r"(?:ban|confiscat|prohibit|seiz|outlaw|burn|withdrawn|censor)\w*[^.]{0,60}?\b(1[0-9]{3}|20[0-2][0-9])\b",
                r"\b(1[0-9]{3}|20[0-2][0-9])\b[^.]{0,40}?\b(?:ban|confiscat|prohibit|seiz|outlaw|burn)"):
        m = re.search(pat, notes or "", re.I)
        if m and (published is None or int(m.group(1)) >= published):
            return int(m.group(1))
    return None


def reason_of(text):
    t = (text or "").lower()
    if re.search(r"obscen|sexual|porn|indecen|erotic|explicit|homosexual|lesbian|immoral", t):
        return "obscenity"
    if re.search(r"relig|blasphem|islam|muslim|christian|church|catholic|hindu|prophet|quran|koran|bible|god\b|heres|sacrileg", t):
        return "religious"
    if re.search(r"politic|communis|socialis|marx|government|regime|king|monarch|royal|subversi|propaganda|state|"
                 r"military|nazi|jew|anti-|revolution|sedit|dissident|party|president|nation|war|independence|"
                 r"apartheid|racis|famine|massacre|democra|human rights|criticism", t):
        return "political"
    return "other"


def parse_rows():
    p = TableParser()
    p.feed(wiki_list_html())
    rows = []
    for table in p.tables:
        header = [c["text"] for c in table["rows"][0]]
        heading = table["heading"]
        country, region = COUNTRY_HEADINGS.get(heading, (heading, None))
        for cells in table["rows"][1:]:
            if len(cells) < 2:
                continue
            d = {h: c for h, c in zip(header, cells)}
            title_cell = cells[0]
            author = next((d[k]["text"] for k in d if k.startswith("Author")), "")
            typ = d.get("Type", {}).get("text", "")
            notes = d.get("Notes", {}).get("text", "")
            if not notes and len(typ) > 40:          # a few rows put their notes in the Type column
                notes, typ = typ, ""
            pub_cell = next((d[k]["text"] for k in d if k.startswith("Year published")), "")
            raw_title = html.unescape(title_cell["text"])
            title = re.sub(r"\s*\((\d{3,4}|\d+ BC)\)\s*$", "", raw_title).strip()
            title = re.sub(r"\s+([,.;:!?)])", r"\1", re.sub(r"\(\s+", "(", title))
            published = year_in(pub_cell) or year_in(re.search(r"\((\d{4})\)", raw_title).group(1)
                                                      if re.search(r"\((\d{4})\)", raw_title) else "")
            if re.fullmatch(r"[\d\s–-]*", author):     # author column holds a year in a few rows
                published, author = published or year_in(author), ""
            author = re.split(r",? published by| under the pseudonym", author)[0].strip(" ,")
            if title == "Works" or title.startswith("Various works") or title == "All works":
                title = f"Works of {author}" if author else title
            banned = year_in(d.get("Year banned", {}).get("text", "")) or ban_year(notes, published)
            unbanned = year_in(d.get("Year unbanned", {}).get("text", "")) or (
                int(m.group(1)) if (m := re.search(r"(?:lifted|unbanned|allowed|legali[sz]ed)[^.]{0,40}?\b(1[0-9]{3}|20[0-2][0-9])\b", notes, re.I)) else None)
            if unbanned and banned and unbanned < banned:
                unbanned = None
            rows.append(dict(country=country, region=region, title=title, author=author, link=title_cell["link"],
                             type=typ, notes=notes, published=published, banned=banned, unbanned=unbanned))
    return rows


# ---------------------------------------------------------------------------
# Load
# ---------------------------------------------------------------------------

def open_library(title, author):
    q = {"title": re.sub(r"\s*\(.*?\)", "", title)}
    if author:
        q["author"] = author.split(" and ")[0]
    return "https://openlibrary.org/search?" + urllib.parse.urlencode(q)


class Loader:
    def __init__(self, conn):
        self.c = conn
        self.added = dict(works=0, events=0, texts=0, translations=0)

    def one(self, query, **params):
        """Run a named query from queries/import.sql and return its first value."""
        r = self.c.execute(Q[query], params).fetchone()
        return r[0] if r else None

    def add(self, query, **params):
        return self.c.execute(Q[query], params).lastrowid

    def country(self, name, region=None):
        name = RENAME.get(name, name)
        cid = self.one("import_find_country", name=name)
        if cid is None:
            region = region or REGION_OF.get(name)
            if region is None:
                print(f"  warning: no region for {name!r}, using 'Other'")
            cid = self.add("import_add_country", name=name, region=region or "Other")
        return cid

    def language(self, name):
        if not name:
            return None
        name = LANGUAGE_NAMES.get(name, name)
        lid = self.one("import_find_language", name=name)
        if lid is None:
            if name not in LANGUAGES:
                return None                          # e.g. Orwell's "Newspeak"
            family, script = LANGUAGES[name]
            lid = self.add("import_add_language", name=name, family=family, script=script)
        return lid

    def writer(self, name):
        if not name:
            return None
        return self.one("import_find_writer", name=name) or self.add(
            "import_add_writer", name=name, birth_year=None, country_id=None, status=None)

    def find_book(self, title, author):
        """Match against books already in the database (e.g. the seed books)."""
        key, surname = norm(title), (norm(author).split() or [""])[-1]
        for wid, t, w in self.c.execute(Q["import_books_with_writers"]):
            if norm(t) == key and (not surname or surname in norm(w or "")):
                return wid
        return None


def main():
    if not DB_PATH.exists():
        sys.exit("forbidden_shelf.db not found - run `python3 init_db.py` first.")
    CACHE.mkdir(exist_ok=True)
    print("Reading Wikipedia's list of books banned by governments...")
    rows = parse_rows()
    extracts = wiki_extracts({r["link"] for r in rows if r["link"]})
    languages = wikidata_languages({e["qid"] for e in extracts.values() if e.get("qid")})
    gutenberg = {norm(k): v for k, v in GUTENBERG.items()}
    print(f"{len(rows)} bans, {len({(norm(r['title']), r['author']) for r in rows})} distinct books")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    L = Loader(conn)
    english = L.language("English")
    work_ids = {}
    for r in rows:
        key = (norm(r["title"]), norm(r["author"]))
        wid = work_ids.get(key)
        if wid is None:
            wid = L.find_book(r["title"], r["author"])
        if wid is None:
            ex = extracts.get(r["link"]) if r["link"] else None
            pg = gutenberg.get(norm(r["title"]))
            lang = (pg or {}).get("lang") or next(iter(languages.get((ex or {}).get("qid"), [])), None)
            if ex and ex["extract"]:
                summary = f"{ex['extract']} (Summary from Wikipedia: \"{ex['title']}\")"
            else:
                what = r["type"] if r["type"] and len(r["type"]) < 40 else "A work"
                summary = f"{what} by {r['author'] or 'an unknown author'}." + (f" {r['notes']}" if r["notes"] else "") + \
                          f" (From the ban record in {LIST_SOURCE})"
            wid = L.add("import_add_banned_book", title=r["title"], writer_id=L.writer(r["author"]),
                        year_published=r["published"] if r["published"] and r["published"] >= 1000 else None,
                        language_id=L.language(lang), genre=r["type"][:60] or None, summary=summary,
                        read_url=open_library(r["title"], r["author"]))
            L.added["works"] += 1
        work_ids[key] = wid

        # one censorship event per (book, country), skipping ones already recorded (e.g. by the seed)
        cid = L.country(r["country"], r["region"])
        if L.one("import_ban_recorded", work_id=wid, country_id=cid):
            continue
        n = L.one("import_next_event_no", work_id=wid)
        L.add("import_add_event", work_id=wid, event_no=n, country_id=cid, action="banned",
              reason=reason_of(r["notes"] + " " + r["type"]), year_start=r["banned"],
              year_end=r["unbanned"], notes=r["notes"] or None)
        L.added["events"] += 1

    # --- full texts from Project Gutenberg ---
    print("Downloading public-domain texts from Project Gutenberg...")
    for (title_key, _), wid in work_ids.items():
        pg = gutenberg.get(title_key)
        if not pg:
            continue
        lang = pg["lang"]
        L.add("import_set_language", language_id=L.language(lang), work_id=wid)
        original = pg.get("orig") or (pg.get("en") if lang == "English" else None)
        if original and not L.one("import_work_has_text", work_id=wid):
            parts = [gutenberg_text(n) for n in original]
            if all(parts):
                L.add("import_set_text", full_text="\n\n".join(parts), work_id=wid,
                      read_url=f"https://www.gutenberg.org/ebooks/{original[0]}")
                L.added["texts"] += 1
        if lang != "English" and pg.get("en"):
            text = gutenberg_text(pg["en"][0])
            if text is None:
                continue
            existing = L.one("import_find_translation", work_id=wid, language_id=english)
            if existing:
                if L.one("import_translation_has_text", translation_id=existing):
                    continue
                L.add("import_set_translation_text", full_text=text, translation_id=existing)
            else:
                L.add("import_add_translation", work_id=wid, language_id=english, full_text=text,
                      translated_title=L.one("import_work_title", work_id=wid))
                L.added["translations"] += 1
            if not original:
                L.add("import_set_read_url", read_url=f"https://www.gutenberg.org/ebooks/{pg['en'][0]}", work_id=wid)
            L.added["texts"] += 1
    conn.commit()
    print(f"Added {L.added['works']} books, {L.added['events']} bans, {L.added['translations']} translations; "
          f"{L.added['texts']} books got full text")
    for t, n in dict(conn.execute(Q["table_counts"]).fetchone()).items():
        print(f"  {t:<18} {n} rows")
    conn.close()


if __name__ == "__main__":
    main()

"""Load The Uncensored Library into forbidden_shelf.db.

Downloads Reporters Without Borders' official Minecraft map, reads every written book
out of it, and loads the censored articles (with full text), RSF's country reports and
press freedom ranks into the database.

    python3 init_db.py          # build the empty database + starter books
    python3 import_library.py   # add the Uncensored Library

The map is cached in .cache/ and the texts go only into the database, which is
git-ignored: none of the article texts are committed to the repository.
"""
import io
import re
import sqlite3
import struct
import sys
import urllib.request
import zipfile
import zlib
from pathlib import Path

from forbidden_shelf.queries import Q
from library_manifest import (ARTICLES, BTG_EVENT, EXTRA_REPORTS, LANGUAGES, MEXICO_MEMORIALS,
                              OUTLET_EVENTS, OUTLETS, ROOM_INTROS, WRITER_EVENTS, WRITERS)

HERE = Path(__file__).parent
DB_PATH = HERE / "forbidden_shelf.db"
CACHE = HERE / ".cache"
MAP_ZIP = CACHE / "TheUncensoredLibrary.zip"
# RSF's map download (linked from uncensoredlibrary.com -> reporter-ohne-grenzen.de/.../map)
MAP_URL = "https://drive.usercontent.google.com/download?id=186nlhNsT-6BERjD73h7bI-0TQtutkSgB&export=download&confirm=t"
INDEX_YEAR = 2025  # the ranks in the map are from RSF's 2025 World Press Freedom Index

# ---------------------------------------------------------------------------
# 1. Download
# ---------------------------------------------------------------------------

def download_map():
    if MAP_ZIP.exists() and zipfile.is_zipfile(MAP_ZIP):
        return
    CACHE.mkdir(exist_ok=True)
    print("Downloading The Uncensored Library map from RSF (about 60 MB)...")
    req = urllib.request.Request(MAP_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as resp, open(MAP_ZIP, "wb") as out:
        while chunk := resp.read(1 << 20):
            out.write(chunk)
    if not zipfile.is_zipfile(MAP_ZIP):
        MAP_ZIP.unlink()
        sys.exit("Download failed: Google Drive did not return the map zip. "
                 "Download it by hand from https://www.uncensoredlibrary.com and save it as " + str(MAP_ZIP))


# ---------------------------------------------------------------------------
# 2. Minimal NBT reader (Minecraft's binary save format)
# ---------------------------------------------------------------------------

def _mutf8(raw):
    """Java 'modified UTF-8': like UTF-8 but emoji are stored as surrogate pairs."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        try:
            s = raw.replace(b"\xc0\x80", b"\x00").decode("utf-8", "surrogatepass")
            return s.encode("utf-16", "surrogatepass").decode("utf-16", "replace")
        except UnicodeDecodeError:
            return raw.decode("utf-8", "replace")      # corrupted text: keep what we can


class NBTReader:
    def __init__(self, data):
        self.d, self.i = data, 0

    def take(self, n):
        v = self.d[self.i:self.i + n]
        self.i += n
        return v

    def unpack(self, fmt):
        size = struct.calcsize(fmt)
        v = struct.unpack_from(">" + fmt, self.d, self.i)[0]
        self.i += size
        return v

    def string(self):
        return _mutf8(self.take(self.unpack("H")))

    def payload(self, tag):
        if tag == 1: return self.unpack("b")
        if tag == 2: return self.unpack("h")
        if tag == 3: return self.unpack("i")
        if tag == 4: return self.unpack("q")
        if tag == 5: return self.unpack("f")
        if tag == 6: return self.unpack("d")
        # arrays are skipped (read the length first: `self.i += self.unpack(...)` would use the old self.i)
        if tag == 7: n = self.unpack("i"); self.i += n; return None
        if tag == 8: return self.string()
        if tag == 9:
            inner, n = self.unpack("b"), self.unpack("i")
            return [self.payload(inner) for _ in range(n)]
        if tag == 10:
            out = {}
            while (t := self.unpack("b")) != 0:
                name = self.string()          # must be read before the value
                out[name] = self.payload(t)
            return out
        if tag == 11: n = self.unpack("i"); self.i += 4 * n; return None
        if tag == 12: n = self.unpack("i"); self.i += 8 * n; return None
        raise ValueError(f"bad NBT tag {tag}")

    def root(self):
        tag = self.unpack("b")
        self.string()
        return self.payload(tag)


def region_chunks(data):
    """Yield the decompressed NBT bytes of each chunk in an .mca region file."""
    for i in range(1024):
        offset = int.from_bytes(data[i * 4:i * 4 + 3], "big") * 4096
        if not offset:
            continue
        length = int.from_bytes(data[offset:offset + 4], "big")
        kind = data[offset + 4]
        raw = data[offset + 5:offset + 4 + length]
        if kind == 2:
            yield zlib.decompress(raw)
        elif kind == 1:
            yield zlib.decompress(raw, 16 + zlib.MAX_WBITS)
        elif kind == 3:
            yield raw


# ---------------------------------------------------------------------------
# 3. Find every written book
# ---------------------------------------------------------------------------

def text_of(c):
    """Flatten a Minecraft text component (JSON string, dict or list) to plain text."""
    import json
    if isinstance(c, str):
        if c[:1] in "{[\"":
            try:
                return text_of(json.loads(c))
            except ValueError:
                pass
        return c
    if isinstance(c, list):
        return "".join(text_of(x) for x in c)
    if isinstance(c, dict):
        s = text_of(c.get("text", "")) if "text" in c else text_of(c.get("", ""))
        return s + "".join(text_of(x) for x in c.get("extra", []))
    return ""


def book_from_item(item):
    if item.get("id") not in ("minecraft:written_book", "minecraft:writable_book"):
        return None
    comps = item.get("components") or {}
    content = comps.get("minecraft:written_book_content") or comps.get("minecraft:writable_book_content")
    if content is not None:                                    # Minecraft 1.20.5+
        pages = [p.get("raw", p) if isinstance(p, dict) else p for p in content.get("pages", [])]
        title = content.get("title", "")
        title = title.get("raw", "") if isinstance(title, dict) else title
        return dict(title=title, author=content.get("author", ""), pages=[text_of(p) for p in pages])
    tag = item.get("tag") or {}                                # older versions
    return dict(title=tag.get("title", ""), author=tag.get("author", ""),
                pages=[text_of(p) for p in tag.get("pages", [])])


def walk(node, pos, found):
    if isinstance(node, dict):
        if isinstance(node.get("x"), int) and isinstance(node.get("z"), int) and isinstance(node.get("y"), int):
            pos = (node["x"], node["y"], node["z"])
        if isinstance(node.get("Pos"), list) and len(node["Pos"]) == 3:
            pos = tuple(int(v // 1) for v in node["Pos"])
        book = book_from_item(node)
        if book:
            book["pos"] = pos
            found.append(book)
        for v in node.values():
            walk(v, pos, found)
    elif isinstance(node, list):
        for v in node:
            walk(v, pos, found)


def read_books():
    found = []
    with zipfile.ZipFile(MAP_ZIP) as z:
        names = [n for n in z.namelist() if re.search(r"/(region|entities)/r\.-?\d+\.-?\d+\.mca$", n)]
        for n, name in enumerate(names, 1):
            print(f"\rReading map files {n}/{len(names)}", end="", flush=True)
            for chunk in region_chunks(z.read(name)):
                if b"_book" in chunk:                   # skip the 99% of chunks with no books
                    walk(NBTReader(chunk).root(), None, found)
    print()
    by_pos = {}
    for b in found:
        b["text"] = clean(" ".join(b["pages"]))
        by_pos.setdefault(b["pos"], []).append(b)
    return found, by_pos


def clean(text):
    text = re.sub(r"§[0-9a-fk-or]", "", text, flags=re.I)   # Minecraft color/format codes
    text = text.replace("§", "")                             # stray markers (e.g. before a line break)
    text = text.replace("(...)", " ")              # RSF's page-break markers
    # line breaks only reflect the narrow Minecraft page width, so join everything into flowing text
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------------------
# 4. Load into the database
# ---------------------------------------------------------------------------

REGIONS = {
    "Africa": """Algeria Angola Benin Botswana Burkina_Faso Burundi Cameroon Cape_Verde Central_African_Republic Chad
        Comoros Republic_of_the_Congo Democratic_Republic_of_the_Congo Djibouti Egypt Equatorial_Guinea Eritrea Eswatini
        Ethiopia Gabon Gambia Ghana Guinea Kenya Lesotho Liberia Libya Madagascar Malawi Mali Mauritania Mauritius Morocco
        Mozambique Namibia Niger Nigeria Rwanda Senegal Seychelles Sierra_Leone Somalia South_Africa South_Sudan Sudan
        Tanzania Togo Tunisia Uganda Zambia Zimbabwe""",
    "Americas": """Argentina Belize Bolivia Brazil Canada Chile Colombia Costa_Rica Cuba Dominican_Republic Ecuador
        El_Salvador Guatemala Guyana Haiti Honduras Jamaica Mexico Nicaragua Panama Paraguay Peru Suriname
        Trinidad_and_Tobago United_States Uruguay Venezuela""",
    "Asia-Pacific": """Afghanistan Australia Bangladesh Bhutan Brunei Cambodia China Fiji Hong_Kong India Indonesia Japan
        Laos Malaysia Maldives Mongolia Myanmar Nepal New_Zealand North_Korea Pakistan Papua_New_Guinea Philippines Samoa
        Singapore South_Korea Sri_Lanka Taiwan Thailand Timor-Leste Tonga Vietnam""",
    "Europe": """Albania Andorra Armenia Austria Azerbaijan Belarus Belgium Bosnia_and_Herzegovina Bulgaria Croatia Cyprus
        Czech_Republic Denmark Estonia Finland France Georgia Germany Greece Hungary Iceland Ireland Italy Kazakhstan Kosovo
        Kyrgyzstan Latvia Liechtenstein Lithuania Luxembourg Malta Moldova Montenegro Netherlands North_Macedonia
        Northern_Cyprus Norway Poland Portugal Romania Russia Serbia Slovakia Slovenia Spain Sweden Switzerland Tajikistan
        Turkey Turkmenistan Ukraine United_Kingdom Uzbekistan""",
    "Middle East": """Bahrain Iran Iraq Israel Jordan Kuwait Lebanon Oman Palestine Qatar Saudi_Arabia Syria
        United_Arab_Emirates Yemen""",
}
REGION_OF = {c.replace("_", " "): r for r, names in REGIONS.items() for c in names.split()}

RENAME = {"Irak": "Iraq", "The Netherlands": "Netherlands", "The United States of America": "United States",
          "USA": "United States", "Trinidad & Tobago": "Trinidad and Tobago",
          "Bosnia & Herzegovina": "Bosnia and Herzegovina", "Congo Brazzaville": "Republic of the Congo",
          "Democratic Republic of Congo": "Democratic Republic of the Congo", "The Gambia": "Gambia",
          "East Timor": "Timor-Leste", "Cabo Verde": "Cape Verde"}


class Loader:
    def __init__(self, conn):
        self.c = conn
        self.added = dict(works=0, translations=0, events=0)

    def one(self, query, **params):
        """Run a named query from queries/import.sql and return its first value."""
        row = self.c.execute(Q[query], params).fetchone()
        return row[0] if row else None

    def add(self, query, **params):
        return self.c.execute(Q[query], params).lastrowid

    def country(self, name):
        name = RENAME.get(name, name)
        cid = self.one("import_find_country", name=name)
        if cid is None:
            region = REGION_OF.get(name)
            if region is None:
                print(f"  warning: no region for {name!r}, using 'Other'")
            cid = self.add("import_add_country", name=name, region=region or "Other")
        return cid

    def language(self, name):
        lid = self.one("import_find_language", name=name)
        if lid is None:
            family, script = LANGUAGES[name]
            lid = self.add("import_add_language", name=name, family=family, script=script)
        return lid

    def writer(self, name, home=None, status=None, birth=None):
        if not name:
            return None
        wid = self.one("import_find_writer", name=name)
        if wid is None:
            birth, home2, status2 = WRITERS.get(name, (birth, home, status))
            wid = self.add("import_add_writer", name=name, birth_year=birth,
                           country_id=self.country(home2) if home2 else None, status=status2)
        return wid

    def outlet(self, name):
        if not name:
            return None
        oid = self.one("import_find_outlet", name=name)
        if oid is None:
            home, url = OUTLETS[name]
            oid = self.add("import_add_outlet", name=name, country_id=self.country(home), url=url)
        return oid

    def work(self, type_, title, country, language, writer=None, outlet=None, year=None,
             full_text=None, summary=None, genre=None):
        existing = self.one("import_find_work", type=type_, title=title, country_id=country)
        if existing:
            return existing, False
        wid = self.add("import_add_work", type=type_, title=title, writer_id=writer, outlet_id=outlet,
                       country_id=country, year_published=year, language_id=language, genre=genre,
                       summary=summary, full_text=full_text)
        self.added["works"] += 1
        return wid, True

    def event(self, work_id, country, action, reason, start, end=None, notes=None):
        n = self.one("import_next_event_no", work_id=work_id)
        self.add("import_add_event", work_id=work_id, event_no=n, country_id=country, action=action,
                 reason=reason, year_start=start, year_end=end, notes=notes)
        self.added["events"] += 1

    def translation(self, work_id, language, title, text):
        self.add("import_add_translation", work_id=work_id, language_id=language,
                 translated_title=title, full_text=text)
        self.added["translations"] += 1


def assemble(by_pos, parts):
    """Join the volumes of one article, dropping the repeated header on volume 2, 3, ..."""
    texts = []
    for n, pos in enumerate(parts):
        books = by_pos.get(tuple(pos))
        if not books:
            raise SystemExit(f"No book found at {pos}; the map may have changed. Check library_manifest.py")
        text = books[0]["text"]
        if n > 0:
            m = re.search(r"Vol\.\s*\d+", text[:600])
            if m:
                text = text[m.end():]
        texts.append(text.strip())
    return "\n\n".join(texts)


def load(conn, books, by_pos):
    L = Loader(conn)
    english = L.language("English")
    rsf = L.outlet("Reporters Without Borders")

    # --- RSF World Press Freedom Index: one report per country, plus its rank ---
    seen = set()
    for b in books:
        m = re.match(r"(.+?) Press Freedom Index Rank (\d+|\[TO BE UPDATED\]) from 180", b["text"])
        if b["text"].startswith("Turkey Turkey"):
            m = re.match(r"(Turkey) (Turkey)", b["text"])
        if not m or m.group(1) in seen:
            continue
        seen.add(m.group(1))
        cid = L.country(m.group(1))
        rank = int(m.group(2)) if m.group(2).isdigit() else None
        if rank:
            L.add("import_set_press_rank", rank=rank, country_id=cid)
        name = RENAME.get(m.group(1), m.group(1))
        L.work("report", f"{name}: World Press Freedom Index {INDEX_YEAR}", cid, english,
               outlet=rsf, year=INDEX_YEAR, full_text=b["text"], genre="Press freedom report")
    for pos, name in EXTRA_REPORTS:
        L.work("report", f"{name}: press freedom report", L.country(name), english,
               outlet=rsf, full_text=by_pos[pos][0]["text"], genre="Press freedom report")
    for pos, room in ROOM_INTROS:
        L.work("report", f"The {room} Wing", L.country(room), english, outlet=rsf, year=2026,
               full_text=by_pos[pos][0]["text"], genre="Uncensored Library room introduction")

    # --- censored articles ---
    for a in ARTICLES:
        room = L.country(a["room"])
        lang = L.language(a["lang"])
        writer = L.writer(a["writer"], home=a["room"])
        outlet = L.outlet(a["outlet"])
        tr = dict(a["tr"])
        if tr.get("English") == "split":                    # one book: English, then the original
            text = by_pos[a["parts"][0]][0]["text"]
            english_text, _, original = text.partition("ORIGINAL VERSION (FARSI)")
            full, tr["English"] = original.strip(), english_text.strip()
        else:
            full = assemble(by_pos, a["parts"]) if a["parts"] else None
        wid, new = L.work("article", a["title"], room, lang, writer, outlet, a["year"],
                          full_text=full, summary=a["summary"], genre="Journalism")
        if not new:
            continue
        for language, parts in tr.items():
            text = parts if isinstance(parts, str) else assemble(by_pos, parts)
            title = a["titles"].get(language) or (a["title"] if language == "English" else None)
            if title is None:
                raise SystemExit(f"library_manifest.py: give a {language} title for {a['title']!r}")
            L.translation(wid, L.language(language), title, text)
        events = []
        for e in a["ev"]:
            events.append(BTG_EVENT if e == "BTG" else e)
        events += OUTLET_EVENTS.get(a["outlet"], []) + WRITER_EVENTS.get(a["writer"], [])
        if not events:
            events = [("other", "political", a["year"] or 2026, None,
                       f"Preserved in The Uncensored Library's {a['room']} room")]
        for action, reason, start, end, notes in events:
            L.event(wid, room, action, reason, start, end, notes)

    # --- Mexico: memorials for murdered journalists ---
    mexico = L.country("Mexico")
    for pos, name, year in MEXICO_MEMORIALS:
        L.writer(name, home="Mexico", status="killed")      # the journalist (the memorial itself is by RSF)
        wid, new = L.work("report", f"In memory of {name}", mexico, english, outlet=rsf,
                          year=2020, full_text=by_pos[pos][0]["text"], genre="Memorial")
        if new:
            L.event(wid, mexico, "writer_killed", "political", year, None, f"{name} was murdered in {year}")
    conn.commit()
    return L.added


def main():
    if not DB_PATH.exists():
        sys.exit("forbidden_shelf.db not found - run `python3 init_db.py` first.")
    download_map()
    books, by_pos = read_books()
    print(f"Found {len(books)} books in the map")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    added = load(conn, books, by_pos)
    print(f"Added {added['works']} works, {added['translations']} translations, {added['events']} censorship events")
    for t, n in dict(conn.execute(Q["table_counts"]).fetchone()).items():
        print(f"  {t:<18} {n} rows")
    conn.close()


if __name__ == "__main__":
    main()

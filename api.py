import json
import re
from urllib.request import urlopen, Request
from urllib.parse import urlencode

API = "https://ranobedb.org/api/v0"
IMG_CDN = "https://images.ranobedb.org"
USER_AGENT = "Calibre-RanobeDB/1.0"
BOOK_LIMIT = 25
RELEASE_LIMIT = 10

VOL_PATTERNS = [
    re.compile(r'\bvol(?:ume)?\.?\s*(\d+(?:\.\d+)?)\b', re.IGNORECASE),
    re.compile(r'#\s*(\d+(?:\.\d+)?)\b', re.IGNORECASE),
]

def fetch(path, params=None, timeout=30, log=None):
    url = API + path
    if params:
        url += "?" + urlencode(params, doseq=True)
    if log:
        log.info(f"GET {url}")
    return json.loads(urlopen(
        Request(url, headers={"User-Agent": USER_AGENT}),
        timeout=timeout
    ).read())

def search_items(path, key, q, limit, lang=None, timeout=30, log=None):
    params = {"q": q, "limit": limit, "sort": "Relevance desc"}
    if lang:
        params["rl"], params["rll"] = lang, "or"
    try:
        return fetch(path, params, timeout, log).get(key, [])
    except Exception:
        if log:
            log.exception(f"{key} search failed")
        return []

def search(q, lang=None, timeout=30, log=None):
    return search_items("/books", "books", q, BOOK_LIMIT, lang, timeout, log)

def search_releases(q, lang=None, timeout=30, log=None):
    return search_items("/releases", "releases", q, RELEASE_LIMIT, lang, timeout, log)

def get_book(book_id, timeout=30, log=None):
    data = fetch(f"/book/{book_id}", timeout=timeout, log=log)
    if "book" in data:
        return data["book"]
    return data

def get_release(release_id, timeout=30, log=None):
    data = fetch(f"/release/{release_id}", timeout=timeout, log=log)
    if "release" in data:
        return data["release"]
    return data

def book_ids_for_isbn(isbn, lang=None, timeout=30, log=None):
    book_ids = []
    releases = search_releases(isbn, lang, timeout, log)
    for rel in releases:
        if rel.get("isbn13") != isbn:
            continue
        detail = get_release(rel["id"], timeout, log)
        for book in detail.get("books", []):
            book_id = book["id"]
            if book_id not in book_ids:
                book_ids.append(book_id)
    return book_ids

def img_url(book):
    img = book.get("image")
    if img and "filename" in img:
        return f"{IMG_CDN}/{img['filename']}"
    return None

def parse_date(val):
    if not val:
        return None
    s = str(val)
    if len(s) != 8:
        return None
    y, m, d = s[:4], s[4:6], s[6:8]
    if m == "99":
        m = "01"
    if d == "99":
        d = "01"
    try:
        from calibre.utils.date import parse_only_date
        return parse_only_date(f"{y}-{m}-{d}")
    except Exception:
        return None

def normalize_text(val):
    if not val:
        return ""
    text = str(val).casefold()
    text = re.sub(r'\b(vol(?:ume)?\.?\s*)0+(\d)', r'\1\2', text)
    text = re.sub(r'(#\s*)0+(\d)', r'\1\2', text)
    chars = []
    for ch in text:
        if ch.isalnum():
            chars.append(ch)
    return "".join(chars)

def volume_from_title(title):
    for pattern in VOL_PATTERNS:
        match = pattern.search(title or "")
        if match:
            return float(match.group(1))
    return None

def series_index(book):
    volume = volume_from_title(book.get("title", ""))
    if volume:
        return volume

    series = book.get("series")
    if not series:
        return None
    for i, b in enumerate(series.get("books", [])):
        if b["id"] == book["id"]:
            return float(i + 1)
    return None

def author_names(book):
    names = []
    for ed in book.get("editions", []):
        for s in ed.get("staff", []):
            if s["role_type"] == "author":
                name = s.get("romaji") or s["name"]
                if name not in names:
                    names.append(name)
    return names

def matching_release(book, identifiers=None):
    identifiers = identifiers or {}
    isbn = identifiers.get("isbn")
    if isbn:
        for rel in book.get("releases", []):
            if rel.get("isbn13") == isbn:
                return rel
    return None

def best_isbn(book, identifiers=None):
    rel = matching_release(book, identifiers)
    if rel and rel.get("isbn13"):
        return rel["isbn13"]

    book_lang = book.get("lang", "")
    for rel in book.get("releases", []):
        if rel.get("isbn13") and rel.get("lang") == book_lang:
            return rel["isbn13"]
    for rel in book.get("releases", []):
        if rel.get("isbn13"):
            return rel["isbn13"]
    return None

def best_publisher(book):
    pubs = book.get("publishers", [])
    book_lang = book.get("lang", "")
    pub = None
    for p in pubs:
        if p["publisher_type"] == "publisher" and p.get("lang") == book_lang:
            pub = p
            break
    if not pub:
        for p in pubs:
            if p["publisher_type"] == "publisher":
                pub = p
                break
    if not pub and pubs:
        pub = pubs[0]
    if pub:
        return pub.get("romaji") or pub["name"]
    return None

def best_date(book, identifiers=None):
    rel = matching_release(book, identifiers)
    if rel and rel.get("release_date"):
        return rel["release_date"]

    book_lang = book.get("lang", "")
    dates = book.get("c_release_dates", {})
    return dates.get(book_lang) or book.get("c_release_date")

def title_values(book):
    values = [
        book.get("title"),
        book.get("romaji"),
        book.get("title_orig"),
        book.get("romaji_orig"),
    ]
    for title in book.get("titles", []):
        values.append(title.get("title"))
        values.append(title.get("romaji"))
    return [value for value in values if value]

def title_bonus(book, title):
    wanted = normalize_text(title)
    if not wanted:
        return 0

    for book_title in title_values(book):
        current = normalize_text(book_title)
        if current == wanted:
            return 250
        if current and (current in wanted or wanted in current):
            return 125
    return 0

def volume_adjustment(book, title):
    wanted = volume_from_title(title)
    if not wanted:
        return 0

    for book_title in title_values(book):
        current = volume_from_title(book_title)
        if current == wanted:
            return -200
        if current:
            return 250
    return 0

def author_bonus(book, authors):
    wanted = []
    for author in authors or []:
        wanted.append(normalize_text(author))

    for author in author_names(book):
        if normalize_text(author) in wanted:
            return 100
    return 0

def match_score(book, title=None, authors=None, identifiers=None):
    identifiers = identifiers or {}
    score = 1000

    rid = identifiers.get("ranobedb")
    if rid and str(book["id"]) == str(rid):
        return 0

    isbn = identifiers.get("isbn")
    if isbn and best_isbn(book, identifiers) == isbn:
        score -= 600

    score -= title_bonus(book, title)
    score += volume_adjustment(book, title)
    score -= author_bonus(book, authors)

    if score < 0:
        return 0
    return score

def to_metadata(book, romaji=False, identifiers=None):
    from calibre.ebooks.metadata.book.base import Metadata
    from calibre.utils.localization import canonicalize_lang

    identifiers = identifiers or {}

    if romaji:
        title = book.get("romaji") or book["title"]
    else:
        title = book["title"]

    authors = author_names(book)

    mi = Metadata(title, authors or ["Unknown"])
    mi.set_identifier("ranobedb", str(book["id"]))
    desc = book.get("description") or book.get("description_ja")
    if desc:
        mi.comments = desc

    series = book.get("series")
    if series:
        mi.series = series.get("romaji") or series["title"]
        mi.set_identifier("ranobedb-series", str(series["id"]))
        index = series_index(book)
        if index:
            mi.series_index = index
        tags = []
        for t in series.get("tags", []):
            if t.get("name"):
                tags.append(t["name"])
        mi.tags = tags

    publisher = best_publisher(book)
    if publisher:
        mi.publisher = publisher
    isbn = best_isbn(book, identifiers)
    if isbn:
        mi.isbn = isbn
    dt = parse_date(best_date(book, identifiers))
    if dt:
        mi.pubdate = dt
    lang = canonicalize_lang(book.get("lang", "").split("-")[0])
    if lang:
        mi.language = lang
    if img_url(book):
        mi.has_cover = True

    return mi

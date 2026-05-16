import json, sys, os

os.environ["PYTHONIOENCODING"] = "utf-8"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, ".")
from api import (
    fetch, search, get_book, img_url, parse_date, volume_from_title,
    book_ids_for_isbn, best_isbn, best_publisher, best_date, match_score,
    normalize_text
)


def test_fetch_raw():
    print("=== test_fetch_raw ===")
    data = fetch("/books", {"q": "sword art online", "limit": 1})
    assert "books" in data, f"expected 'books' key, got keys: {list(data.keys())}"
    assert len(data["books"]) > 0, "no books returned"
    book = data["books"][0]
    print(f"  first result id={book['id']} title={book.get('title')}")
    print("PASS\n")


def test_search_with_lang():
    print("=== test_search_with_lang ===")
    results = search("sword art online", lang="en")
    print(f"  got {len(results)} results")
    assert len(results) > 0, "search returned no results"
    for r in results[:3]:
        print(f"  id={r['id']} lang={r.get('lang')} title={r.get('title')}")
    print("PASS\n")


def test_search_no_lang():
    print("=== test_search_no_lang ===")
    results = search("sword art online")
    print(f"  got {len(results)} results")
    assert len(results) > 0, "search returned no results"
    print("PASS\n")


def test_search_japanese():
    print("=== test_search_japanese ===")
    results = search("Re:Zero", lang="ja")
    print(f"  got {len(results)} results")
    if results:
        r = results[0]
        print(f"  first: id={r['id']} lang={r.get('lang')} title={r.get('title')}")
    assert len(results) > 0, "no results for Re:Zero ja"
    print("PASS\n")


def test_get_book_sao():
    print("=== test_get_book_sao (id=5151) ===")
    book = get_book(5151)

    assert book["id"] == 5151
    assert book["title"] == "Sword Art Online 1: Aincrad"
    assert book["lang"] == "en"
    assert book.get("image") is not None
    assert "filename" in book["image"]
    assert len(book.get("editions", [])) > 0

    author_found = False
    for ed in book.get("editions", []):
        for s in ed.get("staff", []):
            if s.get("role_type") == "author":
                author_found = True
    assert author_found, "no author in editions"

    print(f"  title:   {book['title']}")
    print(f"  authors: found")
    print(f"  series:  {book.get('series', {}).get('title')}")
    print("PASS\n")


def test_get_book_angel(timeout=30):
    print("=== test_get_book_angel (id=35291) ===")
    book = get_book(35291, timeout=timeout)

    assert book["id"] == 35291
    assert book["title"] == "The Angel Next Door Spoils Me Rotten, Vol. 6"
    assert book["lang"] == "en"
    assert book.get("c_release_date") == 20220512
    assert book.get("c_release_dates", {}).get("en") == 20240130

    print(f"  title:          {book['title']}")
    print(f"  c_release_date: {book['c_release_date']} (earliest/ja)")
    print(f"  c_release_dates: {book.get('c_release_dates')}")

    authors = []
    for ed in book.get("editions", []):
        for s in ed.get("staff", []):
            if s["role_type"] == "author":
                authors.append(s.get("romaji") or s["name"])
    print(f"  authors:        {authors}")
    assert "Saekisan" in authors

    series = book.get("series")
    assert series is not None
    print(f"  series:         {series['title']}")
    print(f"  books in series: {len(series.get('books', []))}")
    print("PASS\n")
    return book


def test_volume_from_title():
    print("=== test_volume_from_title ===")
    cases = [
        ("The Angel Next Door Spoils Me Rotten, Vol. 6", 6.0),
        ("The Angel Next Door Spoils Me Rotten, Vol. 5.5", 5.5),
        ("86—EIGHTY-SIX, Vol. 02: Run Through the Battlefront (Start)", 2.0),
        ("86--EIGHTY-SIX, Vol. 3: Run Through the Battlefront (Finish)", 3.0),
        ("Sword Art Online 1: Aincrad", None),
        ("Some Book Volume 3", 3.0),
        ("Book #12", 12.0),
        ("Re:Zero vol 7", 7.0),
        ("No volume here", None),
    ]
    for title, expected in cases:
        got = volume_from_title(title)
        status = "ok" if got == expected else "FAIL"
        print(f"  [{status}] '{title}' -> {got} (expected {expected})")
        assert got == expected, f"volume_from_title mismatch: got {got}, expected {expected}"
    print("PASS\n")


def test_normalize_title_volume_zeroes():
    print("=== test_normalize_title_volume_zeroes ===")
    left = normalize_text("86—EIGHTY-SIX, Vol. 02: Run Through the Battlefront (Start)")
    right = normalize_text("86--EIGHTY-SIX, Vol. 2: Run Through the Battlefront (Start)")
    print(f"  left:  {left}")
    print(f"  right: {right}")
    assert left == right
    print("PASS\n")


def test_series_index_angel():
    print("=== test_series_index_angel (Vol. 6 should be 6.0, not 7.0) ===")
    book = get_book(35291)
    idx = volume_from_title(book["title"])
    assert idx is not None, f"volume_from_title didn't match: {book['title']}"
    print(f"  title:        {book['title']}")
    print(f"  series_index: {idx}")
    assert idx == 6.0, f"expected 6.0, got {idx}"
    print("PASS\n")


def test_book_ids_for_isbn():
    print("=== test_book_ids_for_isbn ===")
    book_ids = book_ids_for_isbn("9781975372590", lang="en")
    print(f"  ids: {book_ids}")
    assert book_ids == [35291], f"expected [35291], got {book_ids}"
    print("PASS\n")


def test_isbn_prefers_book_lang():
    print("=== test_isbn_prefers_book_lang ===")
    book = get_book(35291)
    isbn = best_isbn(book, {"isbn": "9781975372590"})

    print(f"  book lang:     {book.get('lang')}")
    print(f"  selected isbn: {isbn}")
    print(f"  all releases:")
    for r in book.get("releases", []):
        print(f"    lang={r.get('lang')} isbn13={r.get('isbn13')} format={r.get('format')}")

    assert isbn == "9781975372590", f"expected EN isbn 9781975372590, got {isbn}"
    print("PASS\n")


def test_release_date_prefers_book_lang():
    print("=== test_release_date_prefers_book_lang ===")
    book = get_book(35291)
    date_val = best_date(book, {"isbn": "9781975372590"})

    print(f"  book lang:       {book.get('lang')}")
    print(f"  c_release_date:  {book.get('c_release_date')} (earliest)")
    print(f"  c_release_dates: {book.get('c_release_dates', {})}")
    print(f"  selected date:   {date_val}")

    assert date_val == 20240130, f"expected EN date 20240130, got {date_val}"
    print("PASS\n")


def test_publisher_prefers_book_lang():
    print("=== test_publisher_prefers_book_lang ===")
    book = get_book(5151)
    publisher = best_publisher(book)
    print(f"  title:     {book['title']}")
    print(f"  lang:      {book.get('lang')}")
    print(f"  publisher: {publisher}")
    assert publisher == "Yen Press", f"expected Yen Press, got {publisher}"
    print("PASS\n")


def test_match_score_prefers_isbn_match():
    print("=== test_match_score_prefers_isbn_match ===")
    angel = get_book(35291)
    sao = get_book(5151)
    identifiers = {"isbn": "9781975372590"}
    angel_score = match_score(angel, "The Angel Next Door Spoils Me Rotten, Vol. 6", ["Saekisan"], identifiers)
    sao_score = match_score(sao, "The Angel Next Door Spoils Me Rotten, Vol. 6", ["Saekisan"], identifiers)
    print(f"  angel score: {angel_score}")
    print(f"  sao score:   {sao_score}")
    assert angel_score < sao_score, "ISBN/title/author match should score better"
    print("PASS\n")


def test_match_score_prefers_86_volume_two():
    print("=== test_match_score_prefers_86_volume_two ===")
    title = "86—EIGHTY-SIX, Vol. 02: Run Through the Battlefront (Start)"
    vol2 = get_book(20809)
    vol3 = get_book(21975)
    vol2_score = match_score(vol2, title, [], {})
    vol3_score = match_score(vol3, title, [], {})
    print(f"  vol2 score: {vol2_score} - {vol2['title']}")
    print(f"  vol3 score: {vol3_score} - {vol3['title']}")
    assert vol2_score < vol3_score
    assert volume_from_title(vol2["title"]) == 2.0
    assert volume_from_title(vol3["title"]) == 3.0
    print("PASS\n")


def test_86_epub_isbn_maps_to_volume_two():
    print("=== test_86_epub_isbn_maps_to_volume_two ===")
    isbn = "9781975303150"
    book_ids = book_ids_for_isbn(isbn, lang="en")
    print(f"  ids: {book_ids}")
    assert book_ids == [20809], f"expected [20809], got {book_ids}"

    title = "86—EIGHTY-SIX, Vol. 02: Run Through the Battlefront (Start)"
    vol2 = get_book(20809)
    vol3 = get_book(21975)
    vol2_score = match_score(vol2, title, ["Asato Asato and Shirabii"], {"isbn": isbn})
    vol3_score = match_score(vol3, title, ["Asato Asato and Shirabii"], {"isbn": isbn})
    print(f"  vol2 score: {vol2_score} - {vol2['title']}")
    print(f"  vol3 score: {vol3_score} - {vol3['title']}")
    assert vol2_score < vol3_score
    assert best_isbn(vol2, {"isbn": isbn}) == isbn
    print("PASS\n")


def test_img_url_valid():
    print("=== test_img_url_valid ===")
    book = get_book(5151)
    url = img_url(book)
    print(f"  cover url: {url}")
    assert url is not None
    assert url.startswith("https://images.ranobedb.org/")

    from urllib.request import urlopen, Request
    req = Request(url, headers={"User-Agent": "Calibre-RanobeDB/1.0"}, method="HEAD")
    resp = urlopen(req, timeout=10)
    print(f"  HEAD status:  {resp.status}")
    print(f"  content-type: {resp.headers.get('content-type')}")
    assert resp.status == 200
    print("PASS\n")


def test_img_url_edge_cases():
    print("=== test_img_url_edge_cases ===")
    assert img_url({}) is None
    assert img_url({"image": None}) is None
    assert img_url({"image": {}}) is None
    assert img_url({"image": {"id": 1}}) is None
    print("  all None for missing/empty image data")
    print("PASS\n")


def test_parse_date_edge_cases():
    print("=== test_parse_date_edge_cases ===")
    assert parse_date(None) is None
    assert parse_date(0) is None
    assert parse_date(123) is None
    assert parse_date("") is None
    print("  parse_date(20090410) outside calibre returns None (expected)")
    assert parse_date(20090410) is None
    print("PASS\n")


def test_full_pipeline_angel():
    print("=== test_full_pipeline_angel (book 35291) ===")
    book = get_book(35291)

    title = book["title"]
    assert title == "The Angel Next Door Spoils Me Rotten, Vol. 6"
    print(f"  title:        {title}")

    authors = []
    for ed in book.get("editions", []):
        for s in ed.get("staff", []):
            if s["role_type"] == "author":
                name = s.get("romaji") or s["name"]
                if name not in authors:
                    authors.append(name)
    assert "Saekisan" in authors
    print(f"  authors:      {authors}")

    desc = book.get("description") or book.get("description_ja")
    assert desc
    print(f"  description:  {str(desc)[:60]}...")

    series = book.get("series")
    assert series is not None
    series_title = series.get("romaji") or series["title"]
    print(f"  series:       {series_title}")

    series_index = volume_from_title(title)
    assert series_index
    assert series_index == 6.0
    print(f"  series_index: {series_index}")

    tags = [t["name"] for t in series.get("tags", []) if t.get("name")]
    assert len(tags) > 0
    print(f"  tags:         {tags}")

    book_lang = book.get("lang", "")
    isbn = best_isbn(book, {"isbn": "9781975372590"})
    assert isbn == "9781975372590"
    print(f"  isbn:         {isbn}")

    date_val = best_date(book, {"isbn": "9781975372590"})
    assert date_val == 20240130
    print(f"  pubdate:      {date_val}")

    publisher = best_publisher(book)
    assert publisher == "Yen Press"
    print(f"  publisher:    {publisher}")

    cover = img_url(book)
    assert cover is not None
    print(f"  cover:        {cover}")

    assert book_lang == "en"
    print(f"  lang:         {book_lang}")
    print("PASS\n")


def test_full_pipeline_sao():
    print("=== test_full_pipeline_sao (book 5151) ===")
    book = get_book(5151)

    assert book["title"] == "Sword Art Online 1: Aincrad"
    print(f"  title:        {book['title']}")

    authors = []
    for ed in book.get("editions", []):
        for s in ed.get("staff", []):
            if s["role_type"] == "author":
                name = s.get("romaji") or s["name"]
                if name not in authors:
                    authors.append(name)
    assert "Kawahara Reki" in authors
    print(f"  authors:      {authors}")

    series = book.get("series")
    assert series is not None
    print(f"  series:       {series['title']}")

    volume = volume_from_title(book["title"])
    if volume:
        print(f"  series_index: {volume} (from title)")
    else:
        for i, b in enumerate(series.get("books", [])):
            if b["id"] == book["id"]:
                print(f"  series_index: {float(i + 1)} (from list position)")
                break

    cover = img_url(book)
    assert cover is not None
    print(f"  cover:        {cover}")
    print("PASS\n")


if __name__ == "__main__":
    tests = [
        test_fetch_raw,
        test_search_with_lang,
        test_search_no_lang,
        test_search_japanese,
        test_get_book_sao,
        test_get_book_angel,
        test_volume_from_title,
        test_normalize_title_volume_zeroes,
        test_series_index_angel,
        test_book_ids_for_isbn,
        test_isbn_prefers_book_lang,
        test_release_date_prefers_book_lang,
        test_publisher_prefers_book_lang,
        test_match_score_prefers_isbn_match,
        test_match_score_prefers_86_volume_two,
        test_86_epub_isbn_maps_to_volume_two,
        test_img_url_valid,
        test_img_url_edge_cases,
        test_parse_date_edge_cases,
        test_full_pipeline_angel,
        test_full_pipeline_sao,
    ]
    passed, failed = 0, 0
    for t in tests:
        try:
            t()
            passed += 1
        except Exception as e:
            print(f"FAIL: {e}\n")
            import traceback
            traceback.print_exc()
            print()
            failed += 1
    print(f"--- {passed} passed, {failed} failed ---")
    sys.exit(1 if failed else 0)

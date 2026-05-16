import re
from calibre.ebooks.metadata.sources.base import Source

class RanobeDB(Source):

    name = 'RanobeDB'
    description = 'Downloads metadata and covers from RanobeDB (ranobedb.org)'
    author = 'Calibre-RanobeDB-Plugin'
    version = (1, 0, 0)
    minimum_calibre_version = (5, 0, 0)
    supported_platforms = ['windows', 'osx', 'linux']

    capabilities = frozenset(['identify', 'cover'])
    touched_fields = frozenset([
        'title', 'authors', 'identifier:ranobedb', 'identifier:ranobedb-series',
        'identifier:isbn', 'comments', 'series', 'series_index', 'publisher',
        'tags', 'pubdate', 'languages',
    ])

    book_url_re = re.compile(r'https?://ranobedb\.org/book/(\d+)')

    def get_book_url(self, identifiers):
        rid = identifiers.get('ranobedb')
        if rid:
            return ('ranobedb', rid, f'https://ranobedb.org/book/{rid}')

    def id_from_url(self, url):
        m = self.book_url_re.match(url)
        if m:
            return ('ranobedb', m.group(1))
        return None

    def get_cached_cover_url(self, identifiers):
        rid = identifiers.get('ranobedb')
        if rid:
            return self.cached_identifier_to_cover_url(rid)
        return None

    def metadata_from_book(self, api, book, romaji, identifiers, relevance):
        mi = api.to_metadata(book, romaji, identifiers)
        mi.source_relevance = relevance
        cover = api.img_url(book)
        if cover:
            self.cache_identifier_to_cover_url(str(book['id']), cover)
        return mi

    def trim_results(self, log, results):
        results.sort(key=lambda mi: mi.source_relevance)
        if len(results) < 2:
            return results

        gap = results[1].source_relevance - results[0].source_relevance
        if results[0].source_relevance < 700 and gap > 300:
            log.info(f'using clear best match: {results[0].title}')
            return [results[0]]
        return results

    def identify(self, log, result_queue, abort, title=None, authors=None, identifiers=None, timeout=30):
        from calibre_plugins.ranobedb import api
        from calibre_plugins.ranobedb.config import prefs

        authors = authors or []
        identifiers = dict(identifiers or {})
        rid, romaji = identifiers.get('ranobedb'), prefs['use_romaji_title']

        if rid:
            log.info(f'looking up ranobedb:{rid}')
            try:
                book = api.get_book(int(rid), timeout, log)
            except Exception:
                log.exception(f'fetch failed for book {rid}')
                return f'Failed to fetch RanobeDB book {rid}'
            check_ids = dict(identifiers)
            check_ids.pop('ranobedb', None)
            score = api.match_score(book, title, authors, check_ids)
            if score < 1000 or (not title and not identifiers.get('isbn')):
                mi = self.metadata_from_book(api, book, romaji, identifiers, 0)
                result_queue.put(mi)
                return
            log.info(f'ignoring stale ranobedb:{rid}; ISBN/title points elsewhere')
            del identifiers['ranobedb']

        if not title and not identifiers.get('isbn'):
            return 'No title, ISBN, or RanobeDB ID provided'

        candidates = []
        seen = set()

        isbn = identifiers.get('isbn')
        if isbn:
            log.info(f'searching releases by ISBN: {isbn}')
            try:
                for book_id in api.book_ids_for_isbn(isbn, prefs['preferred_lang'], timeout, log):
                    if abort.is_set():
                        return
                    if book_id in seen:
                        continue
                    book = api.get_book(book_id, timeout, log)
                    candidates.append(book)
                    seen.add(book_id)
            except Exception:
                log.exception(f'ISBN lookup failed for {isbn}')

        if title:
            log.info(f'searching books by title: {title}')
            hits = api.search(title, prefs['preferred_lang'], timeout, log)
            for hit in hits[:prefs['max_results']]:
                if abort.is_set():
                    return
                if hit['id'] in seen:
                    continue
                try:
                    book = api.get_book(hit['id'], timeout, log)
                    candidates.append(book)
                    seen.add(hit['id'])
                except Exception:
                    log.exception(f'skipping book {hit.get("id")}')

        results = []
        for i, book in enumerate(candidates):
            if abort.is_set():
                return
            try:
                relevance = api.match_score(book, title, authors, identifiers) + i
                mi = self.metadata_from_book(api, book, romaji, identifiers, relevance)
                results.append(mi)
            except Exception:
                log.exception(f'skipping book {book.get("id")}')

        for mi in self.trim_results(log, results)[:prefs['max_results']]:
            result_queue.put(mi)

    def download_cover(self, log, result_queue, abort, title=None, authors=None,
                       identifiers=None, timeout=30, get_best_cover=False):
        from calibre_plugins.ranobedb import api

        identifiers = identifiers or {}
        rid = identifiers.get('ranobedb')
        if not rid:
            return
        url = self.cached_identifier_to_cover_url(rid)
        if not url:
            try:
                url = api.img_url(api.get_book(int(rid), timeout, log))
            except Exception:
                log.exception('cover lookup failed')
                return
        if not url:
            return
        try:
            log.info(f'downloading cover: {url}')
            data = self.browser.open_novisit(url, timeout=timeout).read()
            result_queue.put((self, data))
        except Exception:
            log.exception('cover download failed')

    def is_customizable(self):
        return True

    def config_widget(self):
        from calibre_plugins.ranobedb.config import create_config_widget
        return create_config_widget()

    def save_settings(self, config_widget):
        from calibre_plugins.ranobedb.config import save_config
        save_config(config_widget)

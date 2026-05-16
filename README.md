# calibre metadata source for ranobedb

Metadata and cover plugin for [ranobedb](https://ranobedb.org). Data comes from `https://ranobedb.org/api/v0` (`/books`, `/book/{id}`, `/release/{id}`, `/releases` for ISBN-related lookup). Mapped calibre fields include title, authors, series, series index, publisher, tags, comments, pubdate, languages, identifiers, and cover when the API provides an image URL (`images.ranobedb.org`).

## requirements

- calibre ≥ 5.0.0 (per plugin `minimum_calibre_version`)
- network access to `ranobedb.org` and `images.ranobedb.org`

## installation

1. Download the zip from the releases.
2. calibre: **Preferences → Plugins → Load plugin from file**.
3. Enable the source under metadata download settings if it is disabled.

## usage

- **Metadata download**: select this source in calibre’s metadata download flow; supports single books and bulk.
- **Book URL**: URLs matching `https://ranobedb.org/book/<id>` yield a `ranobedb` identifier via `id_from_url`.
- **ISBN**: `identifier:isbn` triggers release search; matching releases load linked books.
- **Title**: title search uses the configured preferred language and `max_results` cap.

If `ranobedb` is set, the plugin fetches that book first. The id is used when `match_score` is under `1000`, or when both title and ISBN are absent from the request. Otherwise the plugin removes `ranobedb` from the working identifiers and continues with ISBN and/or title search (`identify` in `__init__.py`).

## settings

Stored under `plugins/ranobedb` (JSONConfig). Defaults in `config.py`:

| key | default | description |
|-----|---------|-------------|
| `preferred_lang` | `en` | language filter for API search (`en`, `ja`, `ko`, `zh-Hans`, `zh-Hant`, `es`, `de`, `pl`, or empty for any) |
| `use_romaji_title` | `false` | use romanized titles when available |
| `max_results` | `5` | maximum books returned from search / trimming |

## identifiers

- `ranobedb` — book id
- `ranobedb-series` — series identifier when present in the API response
- `isbn` — read for release lookup

Cover URLs are cached per `ranobedb` id when a cover is resolved (`cache_identifier_to_cover_url`).

## errors

HTTP failures and exceptions are logged via calibre’s job log (`log.info` / `log.exception` in the plugin and API layer).

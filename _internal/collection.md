# Collection

How the current-snapshot collector works. Run commands are in [README.md](README.md).

## Access path

- Provider: Built In (`builtin.com`), the same source as the AI and Agentic field-guide crawls. No substitution.
- No `robots.txt` or Terms of Use check comes before the collection or stops it (Alexey, 2026-12-17: «we don't check robots»). `job-market/scripts/test_docs_no_robots_check.py` refuses the opposite wording in these docs.
- Direct HTTPS requests with `User-Agent: DataEngineeringFieldGuide/1.0`, 3 seconds between requests, no proxy, no login.
- A 401, 403 or 429 response stops the run and is recorded in coverage.
- The listing walk and the JSON-LD extraction from each posting page follow `agentic-engineering-field-guide/data/live/scripts/scrape_builtin_requests.py`.
- `job-market/scripts/collect.py` is a thin entry point over the pinned shared implementation in [Field Guide Core](https://github.com/alexeygrigorev/field-guide-core) (commit pinned in `job-market/requirements.txt`; bump it together with a CI run).

## Search policy

- Cities: New York, London, Berlin, Amsterdam, each with `allLocations=true`.
- Queries per city: `Data Engineer`, `Data Engineering`, `ETL`, `Analytics Engineer`, `Data Platform`.
- Each (city, query) is walked page by page until a page returns no new cards. There is no page cap short of 200.
- Built In serves about 40 pages for a busy search. `newyork/Data Engineer` stopped at 39 pages with 927 ids, and the coverage report flags it.

## Deduplication

- The primary key is the Built In job id, so a card seen under several queries or cities is one record.
- Cross-posting dedup then groups by normalised company, title and first location and keeps the lowest id. The rest stay in `postings.csv.gz` with `duplicate_of` set. On 2026-12-05 this set aside 30 later copies.

## Location overlap

`allLocations=true` lists postings that include the city among several locations, so an id can appear in more than one city and some records are remote or located elsewhere. Nothing is dropped for this. Use `in_city_location_match` and `location_overlap`.

## Dates

`date_posted_raw` is Built In's `datePosted` as served. `valid_through_raw` is its `validThrough` as served. `scraped_date` is the crawl date.

## Files in `job-market/data/<date>/`

- `postings.csv.gz` - every core and adjacent record, one row per Built In job id
- `postings_dedup.csv` - the same after cross-posting dedup (`is_primary=1`); use this for counts
- `excluded_hits.csv` - search hits dropped by the title policy, with rule id and link
- `descriptions.jsonl.gz` - description HTML by id, for private analysis only; do not republish posting prose
- `listing_cards.jsonl`, `detail.jsonl` - raw listing cards and JSON-LD extracts, the inputs to the build
- `coverage.json`, `coverage_listing.json` - per city and query: pages, ids, status, errors; per-city record counts
- `summary.json` - aggregates

## `postings` columns

`id` (Built In job id, stable), `source`, `link`, `scraped_date`, `title`, `company`, `role_class` (core or adjacent), `title_rule`, `date_posted_raw` and `valid_through_raw` (empty when absent), `search_cities` (every searched city whose listing returned the id), `locations` (JSON-LD places), `in_city_location_match`, `location_overlap` (1 if found in more than one searched city), `remote`, `card_work_type`, `employment_type`, `industry`, `salary_raw`, `has_description`, `detail_status`, `search_queries`, `dedup_group_size`, `is_primary`, `duplicate_of`.

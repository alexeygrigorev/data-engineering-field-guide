# Job market data: Data Engineer postings from Built In

Provider: **Built In** (builtin.com), the same source as the AI and Agentic field-guide crawls. No substitution.
Access path: direct HTTPS requests with `User-Agent: DataEngineeringFieldGuide/1.0`, 3 s between requests, no proxy,
no login. A 401/403/429 stops the run and is recorded in coverage. Shape follows
`agentic-engineering-field-guide/data/live/scripts/scrape_builtin_requests.py` (listing walk, then JSON-LD from the posting page).

## Layout
- `scripts/collect.py listing|detail --date YYYY-MM-DD` crawl; `scripts/build.py YYYY-MM-DD` builds tables; `scripts/titles.py` title policy.
- `data/<date>/` one snapshot per crawl date:

| file | content |
|---|---|
| `postings.csv.gz` | every core/adjacent record, one row per Built In job id |
| `postings_dedup.csv` | same, after cross-posting dedup (`is_primary=1`); use this for counts |
| `excluded_hits.csv` | search hits dropped by the title policy, with rule id and link |
| `descriptions.jsonl.gz` | description HTML by id, for private analysis only; do not republish posting prose |
| `listing_cards.jsonl`, `detail.jsonl` | raw listing cards and JSON-LD extracts (inputs to the build) |
| `coverage.json`, `coverage_listing.json` | per city and query: pages, ids, status, errors; per city record counts |
| `summary.json` | aggregates |

## postings columns
`id` (Built In job id, stable), `source`, `link`, `scraped_date`, `title`, `company`, `role_class` (core|adjacent), `title_rule`,
`date_posted_raw` and `valid_through_raw` (JSON-LD values, unaltered; empty when absent), `search_cities` (every searched city whose
listing returned the id), `locations` (JSON-LD places), `in_city_location_match` (searched cities that appear in the locations),
`location_overlap` (1 if found in more than one searched city), `remote`, `card_work_type`, `employment_type`, `industry`,
`salary_raw`, `has_description`, `detail_status`, `search_queries`, `dedup_group_size`, `is_primary`, `duplicate_of`.

## Policies
- **Search**: per city, queries `Data Engineer`, `Data Engineering`, `ETL`, `Analytics Engineer`, `Data Platform` with
  `allLocations=true`. Each (city, query) is walked page by page until a page returns no new cards; there is no page cap short of 200.
- **Title policy** (`scripts/titles.py`, first matching rule wins, rule id stored per record): `core` = data engineer and direct
  synonyms (C1-C4); `adjacent` = management of data engineering, analytics/BI engineer, data architect, database engineer,
  ML data platform, stack-specific titles (A0-A6); everything else is `excluded` and never fetched. Core and adjacent are reported separately.
- **Dedup**: the primary key is the Built In id (a card seen under several queries or cities is one record). Cross-posting dedup then
  groups by normalised company + title + first location and keeps the lowest id; the rest stay in `postings.csv.gz` with `duplicate_of`.
- **Location overlap**: `allLocations=true` lists postings that include the city among several locations, so ids can appear in more than
  one city and some records are remote or located elsewhere. Nothing is dropped for this; use `in_city_location_match` and `location_overlap`.
- **Dates**: `date_posted_raw` is Built In's `datePosted`, as served. `scraped_date` is the crawl date.

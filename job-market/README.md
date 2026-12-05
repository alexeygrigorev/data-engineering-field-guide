# Job Market Data

Data engineering job postings from Built In (builtin.com), collected on December 5, 2026 for New York, London, Berlin and Amsterdam. A separate set of archived Built In postings covers November 2025 to November 2026.

The findings are in [the role](../role/01-the-role.md), [skills](../role/02-skills.md) and [trends](../role/04-trends.md).

## Two Datasets

The guide rests on two separate collections.

- Current snapshot, source label `Built In` in [data/2026-12-05/](data/2026-12-05/). I searched Built In directly on December 5, 2026. The funnel below shows how 2,406 distinct posting IDs became the 851 postings in the keyword analysis.
- Historical archive, source labels `builtin_archive` and `hn_whoishiring` in [trends/data/](../trends/data/). Archived pages recovered from Common Crawl (953 postings) and the Wayback Machine (45), plus 96 Hacker News "Who is hiring?" postings that are never mixed with Built In. The archive holds 998 cleaned Built In postings, 831 of them published between November 2025 and November 2026. The collection ran on December 5, 2026.

The two datasets come from different routes and different postings, so don't add them together.

## Structured Job Descriptions

The structured records come from the December snapshot above. Of the 1,249 fetched descriptions, 30 are cross-posted copies and 3 are too short for extraction. The 1,216 remaining postings have a description-based role label, duties and skills. 486 had a listed end date on or after December 5.

The index has a row per posting with the role type, data engineering family, support activity, source and YAML file. [Posting index](data_structured/2026-12-05/index.csv) · [Structured YAML](data_structured/2026-12-05/) · [Manifest](data_structured/2026-12-05/manifest.json)

The tables distinguish skills mentioned in a requirement from choices an employer accepts. They also show responsibilities and skill counts by role family. [Role counts](../analysis/current/output/2026-12-05/llm_roles.json) · [Skill counts](../analysis/current/output/2026-12-05/llm_skill_contexts.csv) · [Audit results](../analysis/current/output/2026-12-05/llm_audit.json)

## The Snapshot Funnel

Searches used five queries in each city: Data Engineer, Data Engineering, ETL, Analytics Engineer and Data Platform. [denominators.csv](../analysis/current/output/2026-12-05/denominators.csv) has the funnel:

- 2,878 listing cards, one per search hit, repeats included
- 2,406 distinct job IDs, before any title screening
- 1,157 IDs dropped because the title is not a data engineering role
- 1,249 IDs kept as core or adjacent titles, and fetched
- 1,219 postings after removing 30 cross-posted copies
- 1,216 with a readable description (3 were too short)
- 934 core postings, then minus 74 people-management titles and 9 talent-pool ads
- 851 individual-contributor postings: the analysis set

Core means data engineer and direct synonyms. Adjacent means related roles such as analytics engineer, data architect or data engineering manager. The original keyword tables use the core group. Of the 1,219 postings, 936 are core and 283 adjacent.

Within the 851, Built In supplied an end date on or after December 5 for 324. The other 527 had an earlier date. Tables whose file names end in `_date_valid` count the 324. The others count all 851. An end date does not prove that an employer is still hiring.

## Searches by City

These counts come from [summary.json](data/2026-12-05/summary.json):

- New York: 1,737 hits across all titles, 641 core and 202 adjacent postings kept
- London: 562 hits, 231 core and 65 adjacent
- Berlin: 119 hits, 58 core and 19 adjacent
- Amsterdam: 66 hits, 36 core and 7 adjacent

A posting that lists several locations is found by every city search that includes it, so city counts overlap.

## Limits of the Sample

The snapshot has these limits:

- The sample is what Built In returned for five queries in four cities on one day. It skews toward employers that post on Built In
- The main New York query stops near 40 pages. The largest city is under-covered and ordered by the site's ranking
- New York accounts for 640 of 964 city-tagged core postings (66.4%), so pooled rates are mostly New York rates
- 604 employers account for the 851 postings. The largest has 1.3%
- 17 postings share company and title with another posting. Each counts once
- Some postings are remote or located outside the searched city
- Built In served some postings past their listed end dates
- The historical archive is a crawler's sample. Its raw counts reflect crawler volume and not hiring volume, and London, Berlin and Amsterdam are too sparse for city trends

The generated check is [coverage.md](../analysis/current/output/2026-12-05/coverage.md).

## Keyword Tables and Source Files

The generated requirement tables are in [analysis/current/output/2026-12-05/](../analysis/current/output/2026-12-05/):

- [SUMMARY.md](../analysis/current/output/2026-12-05/SUMMARY.md) - the generated overview
- [tools_date_valid.csv](../analysis/current/output/2026-12-05/tools_date_valid.csv) and [tools.csv](../analysis/current/output/2026-12-05/tools.csv) - tools, platforms and practices, with mandatory and preferred counts
- [responsibilities_date_valid.csv](../analysis/current/output/2026-12-05/responsibilities_date_valid.csv) - responsibility keyword groups
- [experience_years_date_valid.csv](../analysis/current/output/2026-12-05/experience_years_date_valid.csv), [seniority.csv](../analysis/current/output/2026-12-05/seniority.csv) and [geography.csv](../analysis/current/output/2026-12-05/geography.csv)
- [companies.csv](../analysis/current/output/2026-12-05/companies.csv) and [role_classes.csv](../analysis/current/output/2026-12-05/role_classes.csv)
- [date_validity.csv](../analysis/current/output/2026-12-05/date_validity.csv) - how many postings fall inside their listed dates

Every rate has its denominator and a 95% Wilson interval. A cell with fewer than 10 mentions or fewer than 30 postings is flagged `small_cell`, and I read it as a handful of postings. [analysis/current/](../analysis/current/README.md) explains how to read the tables.

The collected snapshot is in [data/2026-12-05/](data/2026-12-05/):

- [postings_dedup.csv](data/2026-12-05/postings_dedup.csv) - one row per posting after cross-posting dedup (use this for counts)
- [postings.csv.gz](data/2026-12-05/postings.csv.gz) - every core and adjacent record, including the 30 set-aside copies
- [excluded_hits.csv](data/2026-12-05/excluded_hits.csv) - search hits dropped by the title screen, with the rule and link
- [coverage.json](data/2026-12-05/coverage.json) and [coverage_listing.json](data/2026-12-05/coverage_listing.json) - pages walked, with status, for each city and query
- [summary.json](data/2026-12-05/summary.json) - aggregate counts

The raw listing, detail and description files (`listing_cards.jsonl`, `detail.jsonl`, `descriptions.jsonl.gz`) are build inputs. They hold posting text and are for private analysis, so don't republish it.

The historical archive is in [trends/data/](../trends/data/): [manifest.json](../trends/data/manifest.json), [monthly_summary.csv](../trends/data/monthly_summary.csv), [quarterly_cohorts.csv](../trends/data/quarterly_cohorts.csv) and [trends_metrics.json](../trends/data/trends_metrics.json).

## Posting Fields

Each row in `postings_dedup.csv` is one posting. It has the Built In job id, link, title and company. It also has `role_class` (core or adjacent) and the title rule that set it, plus the posting and end dates exactly as Built In served them. It also lists the searched cities that returned it, its locations, work type, industry and salary text when given. [_internal/collection.md](../_internal/collection.md) has the full column list.

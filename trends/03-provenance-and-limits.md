# Provenance, Methodology Audit, and Material Limits

## 1. Audit of Prior Agentic Engineering Research

Before collecting any new data, we audited the prior historical study in `alexeygrigorev/agentic-engineering-field-guide` (`trends/`, `data/historical/`) and `alexeygrigorev/research-dump` (`agentic-engineering-field-guide/data/historical/`):

1. **How the prior year of data was collected:**
   - The cleaned 12,522-row corpus was assembled from **historical web archives** — Common Crawl ZipNum index + WARC range reads (`data.commoncrawl.org`) and Internet Archive Wayback Machine CDX + raw HTML (`web.archive.org`) — across Built In, Greenhouse, and Ashby. This archive corpus was explicitly kept separate from monthly live Built In scrapes.
   - Hacker News *"Who is hiring?"* monthly threads were analyzed separately as an independent corroboration check.
   - Hub intakes `93bcf0d1`, `04384d2c`, `e5a093b6`, `236accba`, `2f816f03`, and `5768b6d2` were queried via `hub intake show` and returned `403 forbidden (missing scope intake:read)` for this worker session; all underlying scripts, manifests, quality reports, and cleaned artifacts were audited directly from the local `research-dump` and `agentic-engineering-field-guide` checkouts.
2. **Why inherited records could NOT be claimed for Data Engineering:**
   - The upstream scope filter (`data/historical/scripts/roles.py`) restricted collection to six software roles (`software_engineer`, `backend`, `full_stack`, `engineering_manager`, `frontend`, `software_developer`) and literally used `"data-engineer"` as a negative test case.
   - Auditing all **12,522** rows of the cleaned upstream archive (`vacancies.jsonl.gz`) found only **178** titles matching Data Engineering keywords, and every one of those was captured only incidentally through dual-title overlap (e.g., `Software Engineer, Data Platform`, `Data Engineering Manager`). Pure `Data Engineer` and `Analytics Engineer` postings were excluded upstream.
   - Therefore, **zero inherited records** are claimed here. We reproduced the archive/backfill collection from scratch specifically for Data Engineering.

## 2. Authorized Job-Search API Check

We checked the runtime environment for any authorized job-search API credentials (`THEIRSTACK_*`, `JOBSPIPE_*`, `ADZUNA_*`, `CORESIGNAL_*`, `SERP*`, `APIFY*`). None are configured in this session. Consistent with the project's $0 constraint and the prior Agentic Engineering method, no paid APIs were used and no provider switching occurred.

## 3. Collection and Deduplication Accounting

All data was collected deterministically at **$0 cost** on `2026-12-05`:

| Provider (kept separate) | Archive Source | Scope | Raw Collected | Rejected | Dedup Removed | Clean Output |
|---|---|---|---:|---:|---:|---:|
| `builtin_archive` | Common Crawl (`CC-MAIN-2025-43` .. `CC-MAIN-2026-47`, 14 crawls) | `com,builtin)/job/` HTTP 200 DE slugs | 1,067 | — | — | 953 |
| `builtin_archive` | Wayback Machine CDX (`2026-07-01` .. `2026-09-30`) | `builtin.com/job/` HTTP 200 DE slugs | 60 | — | — | 45 |
| **`builtin_archive` total** | **Common Crawl + Wayback** | **Combined before cleaning** | **1,127** | **33** (non-DE title after full parse) | **96** (20 `job_id`, 53 `content_hash`, 23 reposts) | **998** (`831` in `2025-11..2026-11`) |
| `hn_whoishiring` | HN Algolia API (`2025-11` .. `2026-11`, 13 threads) | Top-level DE comments | 96 | 0 | 0 | **96** |

Exact file hashes (`canonical_jsonl_sha256` and `gz_sha256`) are recorded in [manifest.json](data/manifest.json).

## 4. Material Limits

1. **Crawler sample, not a market census:** Common Crawl and Wayback Machine capture a non-random subset of Built In job pages (~5,000–6,600 Built In pages per normal crawl). Raw posting counts reflect crawler volume, never market hiring volume. Only within-cohort percentage shares are compared.
2. **Jul–Sep 2026 Common Crawl gap:** `CC-MAIN-2026-30`, `-34`, and `-39` captured only 128–174 total Built In job pages each (yielding only 11 Data Engineering postings combined). Wayback Machine backfill added 60 raw (45 clean) postings, and Oct/Nov crawls captured additional Aug/Sep-posted jobs via archive lag, bringing `2026-Q3` to `n=138` (`2026-07` itself remains thin at `n=11`).
3. **November 2026 crawl truncation:** `CC-MAIN-2026-47` ran in early November 2026, so `2026-11` has only `n=4` by `posted_month` (while `2026-Q4` has `n=56` by `posted_month` and `n=157` by `capture_month`). Re-running `collect_cc_builtin.py` once `CC-MAIN-2026-51` publishes will fill out `2026-11`.
4. **Role-mix drift within Built In:** `analytics_engineer` rose from `10.1%` (`2025-Q4`) to `19.6%` (`2026-Q4`). Stack shifts (especially dbt/Snowflake up, Spark/Kafka/Scala down) reflect both evolving requirements and this role-mix shift.
5. **Deterministic keyword taxonomy vs. LLM extraction:** Skill and AI mentions use auditable word-boundary regexes ([taxonomy.py](scripts/taxonomy.py)) rather than an LLM classifier. This guarantees zero-cost reproducibility and exact auditability, but cannot distinguish "we use Claude Code daily" from "familiarity with AI tools is a plus" — both count as a mention.
6. **European city sparsity:** Built In's archive is 60.4% US; London (`28`), Amsterdam (`4`), and Berlin (`3`) are too sparse for city-level trend claims from archives alone.

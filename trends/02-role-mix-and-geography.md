# Role Mix, Geography, Date Lag, and Independent Corroboration

## 1. Data Engineering Role Mix (`builtin_archive`, `n=998` clean)

Titles are classified deterministically in [roles.py](scripts/roles.py) into six Data Engineering sub-buckets (with explicit exclusions for `Data Scientist`, `Data Analyst`, `ML Engineer`, `Data Center Engineer`, and `Data Entry`):

| Role Bucket | Total Clean (`n=998`) | Share | 2025-Q4 (`n=169`) | 2026-Q1 (`n=235`) | 2026-Q2 (`n=233`) | 2026-Q3 (`n=138`) | 2026-Q4 (`n=56`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `data_engineer` | 654 | 65.5% | 72.8% | 68.5% | 63.5% | 57.2% | 57.1% |
| `analytics_engineer` | 135 | 13.5% | 10.1% | 9.8% | 18.0% | 15.9% | 19.6% |
| `data_engineering_manager` | 78 | 7.8% | 5.9% | 6.0% | 6.4% | 13.0% | 7.1% |
| `data_architect` | 50 | 5.0% | 6.5% | 3.0% | 5.2% | 4.3% | 5.4% |
| `data_platform_engineer` | 42 | 4.2% | 3.6% | 5.1% | 3.9% | 5.1% | 8.9% |
| `bi_etl_engineer` | 39 | 3.9% | 1.2% | 7.7% | 3.0% | 4.3% | 1.8% |

**Taxonomy coordination with `job-market/` (`titles.py`):** Our six sub-buckets map cleanly onto `job-market/scripts/titles.py`'s `core` vs. `adjacent` split:
- **Core (`735 / 998`, `73.6%`)**: `data_engineer` (`654`), `data_platform_engineer` (`42`), `bi_etl_engineer` (`39`).
- **Adjacent (`263 / 998`, `26.4%`)**: `analytics_engineer` (`135`), `data_engineering_manager` (`78`), `data_architect` (`50`).
- **Excluded**: `Data Scientist`, `Data Analyst`, `ML Engineer`, `Data Entry`, `Data Annotation`, and `Data Center Engineer` are excluded in both pipelines.

## 2. Geography and Focus City Coverage

Built In is structurally US-heavy. Region resolution uses ISO-3 codes (`GBR`, `DEU`, `NLD`, etc.) and city/state matching in [regions.py](scripts/regions.py):

| Region | Clean Postings (`n=998`) | Share |
|---|---:|---:|
| **US** | 603 | 60.4% |
| **EU (excl. UK/DE)** | 112 | 11.2% |
| **IN** | 96 | 9.6% |
| **LATAM** | 48 | 4.8% |
| **CA** | 40 | 4.0% |
| **UK** | 36 | 3.6% |
| **MEA** | 22 | 2.2% |
| **APAC** | 19 | 1.9% |
| **REMOTE (no country)** | 13 | 1.3% |
| **UNKNOWN** | 6 | 0.6% |
| **DE** | 3 | 0.3% |

### Focus Hubs (New York, London, Berlin, Amsterdam)

| Focus Hub | Clean Postings (full year) | Monthly trend reconstructable from archive alone? |
|---|---:|---|
| **New York** | 107 | Quarterly only (too sparse for `n >= 30`/month) |
| **London** | 28 | **No** — insufficient archive volume |
| **Amsterdam** | 4 | **No** — insufficient archive volume |
| **Berlin** | 3 | **No** — insufficient archive volume |

This reproduces the exact geographical constraint observed in the Agentic Engineering Field Guide: free web archives of Built In support **global and US-level** quarterly trend analysis, but **do not** yield enough historical volume for city-level monthly trend series in London, Berlin, or Amsterdam. City-level requirements for European hubs must come from live scrapes (`current-analysis`).

## 3. Published Date vs. Capture Date Audit

In `builtin_archive` (`n=998`):
- **0 rows** are missing `posted_date` (100% JSON-LD coverage).
- **Capture lag (`capture_date − posted_date`)**: p10 = **3 days**, median (p50) = **20 days**, p90 = **47 days**.
- **`posted_month == capture_month`**: only **383 of 998 rows (38.4%)**.
- **Long-lived postings**: **43 rows** were posted `>90 days` before capture, and **28 rows** were posted `>365 days` before capture (extending back to `2024-07`). Those 167 out-of-window rows (posted before `2025-11`) are retained in the clean file for full auditability and excluded from the `2025-11..2026-11` trend window (`n=831` in-window).

Because `CC-MAIN-2026-47` crawled Built In in early November 2026, most of its 102 captured postings were originally published in September–October 2026. That is why we report both `posted_month` (primary) and `capture_month` (sensitivity check) in [01-stack-and-skills-over-time.md](01-stack-and-skills-over-time.md).

## 4. Independent Corroboration: Hacker News *"Who is hiring?"* (Separately Labeled)

To verify signals outside Built In without mixing providers, we collected all 13 monthly *"Ask HN: Who is hiring?"* threads from `2025-11` through `2026-11` via the public Algolia HN API ([collect_hn_hiring.py](scripts/collect_hn_hiring.py)).

- **Total Data Engineering matches**: **96 postings** across 13 threads (monthly `n` ranges from `3` to `14`; quarterly `n`: `2025-Q4=20`, `2026-Q1=20`, `2026-Q2=28`, `2026-Q3=20`, `2026-Q4=8`).
- **Time-series trend claims suppressed**: Every HN quarter is below `n=30`, so we do **not** report quarter-over-quarter percentage changes for HN.
- **Full-year cross-check (`n=96`)**: Startup Data Engineering posts on HN independently corroborate the heavy presence of AI/LLM work alongside core Python/SQL/dbt stacks:
  - **Any AI / ML mention**: `59/96` (`61.5%`)
  - **Python**: `39/96` (`40.6%`)
  - **SQL**: `21/96` (`21.9%`)
  - **AWS**: `20/96` (`20.8%`)
  - **LLM / GenAI**: `16/96` (`16.7%`)
  - **dbt**: `15/96` (`15.6%`)
  - **Apache Airflow**: `13/96` (`13.5%`)
  - **AI Agents / Agentic**: `12/96` (`12.5%`)
  - **Snowflake**: `10/96` (`10.4%`)
  - **AI Coding Tools**: `5/96` (`5.2%`)
  - **Apache Iceberg**: `5/96` (`5.2%`)
  - **Databricks**: `5/96` (`5.2%`)

Note that HN comments are short, unstructured startup blurbs (median length far shorter than Built In JDs), which naturally produces lower absolute mention rates for boilerplate stack items like SQL or Spark while still showing high AI/LLM/Agentic density.

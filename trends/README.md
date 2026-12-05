# Data Engineering Trends (Nov 2025 – Nov 2026)

Reproducible trailing 12-month analysis of Data Engineering job postings built from historical web archives, kept strictly separate from live monthly Built In scrapes and from Hacker News corroboration data.

## Summary of Findings

Across **998** cleaned, deduplicated Built In historical archive postings (**831** published within the Nov 2025 – Nov 2026 study window, collected from 14 Common Crawl monthly crawls plus Wayback Machine backfill for Jul–Sep 2026):

- **AI and agentic expectations surged inside Data Engineering postings.** Comparing `2025-Q4` (Nov–Dec 2025, `n=169`) against `2026-Q4` (Oct–Nov 2026, `n=56`) by original `posted_month`:
  - **AI Agents / Agentic**: `2.4%` → `30.4%` (`+28.0 pp`, `p < 0.0001`; capture-month sensitivity `n=175 → 157`: `4.0% → 18.5%`, `p < 0.0001`).
  - **AI Coding Tools** (Claude Code, Cursor, Copilot, AI-assisted coding): `0.0%` → `25.0%` (`+25.0 pp`, `p < 0.0001`; capture-month: `0.6% → 14.0%`, `p < 0.0001`).
  - **LLM / GenAI**: `6.5%` → `25.0%` (`+18.5 pp`, `p = 0.0001`; capture-month: `7.4% → 15.9%`, `p = 0.015`).
  - **Any AI / ML mention**: `56.2%` → `75.0%` (`+18.8 pp`, `p = 0.013`; capture-month: `53.7% → 72.0%`, `p = 0.0006`).
- **Analytics-engineering and governance tooling gained share.**
  - **dbt**: `28.4%` → `46.4%` (`+18.0 pp`, `p = 0.013`; capture-month: `26.3% → 44.0%`, `p = 0.0007`).
  - **Snowflake**: `35.5%` → `55.4%` (`+19.9 pp`, `p = 0.009`; capture-month: `38.9% → 49.7%`, `p = 0.047`).
  - **Data Contracts**: `2.4%` → `12.5%` (`+10.1 pp`, `p = 0.002`; capture-month: `2.9% → 8.9%`, `p = 0.018`).
- **Traditional JVM, Spark, and Kafka mentions declined in the archived Built In sample** (partially accompanied by Analytics Engineer share rising from `10.1%` to `19.6%`):
  - **Apache Kafka**: `35.5%` → `12.5%` (`-23.0 pp`, `p = 0.001`).
  - **Scala**: `25.4%` → `5.4%` (`-20.1 pp`, `p = 0.001`).
  - **Apache Spark / PySpark**: `50.9%` → `32.1%` (`-18.7 pp`, `p = 0.015`).
  - **Java**: `26.0%` → `8.9%` (`-17.1 pp`, `p = 0.007`).
- **Core foundations remained flat (no statistically supported shift):** Python (`79.9% → 78.6%`), SQL (`78.1% → 85.7%`), Data Modeling (`47.9% → 48.2%`), Apache Airflow (`34.3% → 30.4%`), Databricks (`32.0% → 41.1%`), BigQuery (`13.0% → 14.3%`), and AWS/GCP/Azure.
- **Unsupported growth claims are explicitly suppressed:** Apache Iceberg (`6.5% → 12.5%`, `p = 0.15`), Delta Lake (`4.1% → 8.9%`, `p = 0.17`), RAG / Vector DB (`3.0% → 8.9%`, `p = 0.06`), DuckDB (`<2%`), ClickHouse (`<3%`), and Polars (`<2%`) remain within sampling noise at current denominators.

## Reports

- [01 — Stack and skills over time](01-stack-and-skills-over-time.md): Quarterly and monthly cohort tables, sensitivity checks (`posted_month`, `capture_month`, US-only), supported shifts, and suppressed claims.
- [02 — Role mix and geography](02-role-mix-and-geography.md): Six Data Engineering role sub-buckets, region and city hub coverage (New York, London, Berlin, Amsterdam), published-vs-capture date lag audit, and separate Hacker News *"Who is hiring?"* cross-check.
- [03 — Provenance and limits](03-provenance-and-limits.md): Audit of the prior Agentic Engineering corpus (and why it could not be inherited for Data Engineering), authorized API check, archive collection pipeline, deduplication accounting, and material limits.

## Data Artifacts

All metrics and tables are generated deterministically from committed, gzipped JSONL datasets:

- [manifest.json](data/manifest.json) — SHA-256 hashes, input/output counts, dedup merges, rejects, and date/geo/role audits.
- [builtin_archive_de_clean.jsonl.gz](data/builtin_archive_de_clean.jsonl.gz) — 998 cleaned Built In historical archive postings (953 Common Crawl + 45 Wayback Machine).
- [hn_whoishiring_de_clean.jsonl.gz](data/hn_whoishiring_de_clean.jsonl.gz) — 96 separately labeled Hacker News *"Who is hiring?"* postings (Nov 2025 – Nov 2026).
- [monthly_summary.csv](data/monthly_summary.csv) & [quarterly_cohorts.csv](data/quarterly_cohorts.csv) & [trends_metrics.json](data/trends_metrics.json) — Machine-readable cohort tables and statistical tests.

## Reproducing the Study

```bash
# 1. Collect Built In DE postings from Common Crawl (14 crawls, $0)
uv run --no-project --with beautifulsoup4 python -X utf8 trends/scripts/collect_cc_builtin.py

# 2. Backfill Jul-Sep 2026 Common Crawl gap from Wayback Machine ($0)
uv run --no-project --with beautifulsoup4 python -X utf8 trends/scripts/collect_wayback_builtin.py

# 3. Collect separately labeled HN "Who is hiring?" corroboration ($0)
uv run --no-project --with beautifulsoup4 python -X utf8 trends/scripts/collect_hn_hiring.py

# 4. Clean, audit dates, deduplicate (3 stages), and compute cohort metrics
uv run --no-project --with beautifulsoup4 python -X utf8 trends/scripts/clean_and_dedup.py
uv run --no-project --with beautifulsoup4 python -X utf8 trends/scripts/analyze_trends.py

# 5. Run targeted unit and artifact integrity tests
uv run --no-project --with beautifulsoup4 python -X utf8 -m unittest discover -s trends/tests -v
```

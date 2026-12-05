# Data Engineering Trends (November 2025–November 2026)

The historical study uses 998 cleaned job postings recovered from Built In pages in Common Crawl and the Wayback Machine. Of these, 831 have publication dates within the study window. The 96 Hacker News postings form an independent sample. The live Built In job snapshot is a separate dataset.

Comparing the full first and third quarters of 2026, SQL stayed common across Data Engineer titles (77.0% and 74.7%). Spark and Kafka mentions fell within the archive and also within Data Engineer titles. Mentions of AI agents rose from 1.2% to 15.2% within Data Engineer titles. The apparent rises in dbt and data contracts across all titles did not repeat within the Data Engineer title group. The latest months have uneven coverage, with only four archived postings originally dated November 2026. [Cohorts, counts and limitations](01-stack-and-skills-over-time.md)

## Reports

- [01 — Stack and skills over time](01-stack-and-skills-over-time.md): Quarterly comparisons, monthly coverage, and the Data Engineer title check.
- [02 — Role mix and geography](02-role-mix-and-geography.md): Archived title mix, region and city hub coverage (New York, London, Berlin, Amsterdam), published-vs-capture date lag audit, and separate Hacker News *"Who is hiring?"* cross-check.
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

# Data Engineering Trends, November 2025 to November 2026

The historical study uses 998 cleaned job postings recovered from Built In pages in Common Crawl and the Wayback Machine. Of these, 831 have publication dates within the study window. The 96 Hacker News postings form an independent sample. The live Built In job snapshot is a separate dataset.

Comparing the full first and third quarters of 2026, SQL stayed common across Data Engineer titles (77.0% and 74.7%). Spark and Kafka mentions fell within the archive and also within Data Engineer titles. Mentions of AI agents rose from 1.2% to 15.2% within Data Engineer titles. The apparent rises in dbt and data contracts across all titles didn't repeat within the Data Engineer title group. The latest months have uneven coverage, with only four archived postings originally dated November 2026. [Cohorts, counts and limitations](01-stack-and-skills-over-time.md)

## Reports

Three reports hold the full tables.

- [01 - Stack and skills over time](01-stack-and-skills-over-time.md): Quarterly comparisons, monthly coverage, and the Data Engineer title check.
- [02 - Role mix and geography](02-role-mix-and-geography.md): Archived title mix, region and city hub coverage (New York, London, Berlin, Amsterdam), published-vs-capture date lag audit, and separate Hacker News "Who is hiring?" cross-check.
- [03 - Provenance and limits](03-provenance-and-limits.md): Audit of the prior Agentic Engineering corpus (and why it couldn't be inherited for Data Engineering), authorized API check, archive collection pipeline, deduplication accounting, and material limits.

## Data Artifacts

All metrics and tables are generated deterministically from committed, gzipped JSONL datasets:

- [manifest.json](data/manifest.json) - SHA-256 hashes, input/output counts, dedup merges, rejects, and date/geo/role audits.
- [builtin_archive_de_clean.jsonl.gz](data/builtin_archive_de_clean.jsonl.gz) - 998 cleaned Built In historical archive postings (953 Common Crawl + 45 Wayback Machine).
- [hn_whoishiring_de_clean.jsonl.gz](data/hn_whoishiring_de_clean.jsonl.gz) - 96 separately labeled Hacker News "Who is hiring?" postings (November 2025 to November 2026).
- [monthly_summary.csv](data/monthly_summary.csv), [quarterly_cohorts.csv](data/quarterly_cohorts.csv) and [trends_metrics.json](data/trends_metrics.json) - Machine-readable cohort tables and statistical tests.

## Reproducing the Study

The collection and analysis commands are in [_internal/README.md](../_internal/README.md#historical-trends). Reading of the findings: [Job market trends](../role/04-trends.md).

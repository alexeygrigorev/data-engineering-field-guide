# Stack and Skills Over Time

This report measures skill, tool, and AI-signal prevalence within the **Built In historical archive** (`provider="builtin_archive"`, `998` cleaned postings; `831` published within `2025-11` through `2026-11`). Hacker News *"Who is hiring?"* is never pooled into these denominators and is analyzed separately in [02-role-mix-and-geography.md](02-role-mix-and-geography.md).

## Comparable Quarterly Cohorts (`posted_month`)

Every Built In posting in the cleaned archive carries a schema.org `datePosted` field (`0` missing). Primary comparisons group by original publication month (`posted_month`) into five cohorts:

| Cohort | Months | `n` (Built In archive) | Meets `n >= 30` | Notes |
|---|---|---:|---|---|
| **2025-Q4** | `2025-11`, `2025-12` | 169 | Yes | Full Common Crawl coverage |
| **2026-Q1** | `2026-01`, `2026-02`, `2026-03` | 235 | Yes | Full Common Crawl coverage |
| **2026-Q2** | `2026-04`, `2026-05`, `2026-06` | 233 | Yes | `2026-06` is thin (`n=26`) due to Jul CC drop |
| **2026-Q3** | `2026-07`, `2026-08`, `2026-09` | 138 | Yes | `2026-07` (`n=11`) rescued by Wayback backfill + Aug/Sep (`n=50, 77`) |
| **2026-Q4** | `2026-10`, `2026-11` | 56 | Yes | `2026-10` (`n=52`) + `2026-11` (`n=4`); early-Nov crawl lag |

### Guardrail Against Unsupported Growth Claims

A change between `2025-Q4` (`n=169`) and `2026-Q4` (`n=56`) is labeled **supported** only when:
1. Both cohorts meet `n >= 30`,
2. Two-proportion z-test `p < 0.05`, and
3. Absolute shift `|delta| >= 3.0 pp`.

All other movements are explicitly classified as **within sampling noise** and suppressed as growth/decline claims. Full values and Wilson 95% confidence intervals are in [trends_metrics.json](data/trends_metrics.json) and [quarterly_cohorts.csv](data/quarterly_cohorts.csv).

## 1. Statistically Supported Shifts (`2025-Q4` → `2026-Q4`)

### Supported Increases

| Term | Category | 2025-Q4 (`n=169`) | 2026-Q1 (`n=235`) | 2026-Q2 (`n=233`) | 2026-Q3 (`n=138`) | 2026-Q4 (`n=56`) | Δ (`Q4'26 − Q4'25`) | `p`-value | Holds in `capture_month` (`n=175→157`)? |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **AI Agents / Agentic** | AI signal | 2.4% | 3.4% | 11.6% | 17.4% | **30.4%** | **+28.0 pp** | `<0.0001` | Yes (`4.0% → 18.5%`, `p<0.0001`) |
| **AI Coding Tools** | AI signal | 0.0% | 5.5% | 9.0% | 9.4% | **25.0%** | **+25.0 pp** | `<0.0001` | Yes (`0.6% → 14.0%`, `p<0.0001`) |
| **Snowflake** | Warehouse | 35.5% | 44.3% | 46.4% | 45.7% | **55.4%** | **+19.9 pp** | `0.0087` | Yes (`38.9% → 49.7%`, `p=0.0473`) |
| **Any AI / ML mention** | AI signal | 56.2% | 63.8% | 68.2% | 69.6% | **75.0%** | **+18.8 pp** | `0.0125` | Yes (`53.7% → 72.0%`, `p=0.0006`) |
| **LLM / GenAI** | AI signal | 6.5% | 12.8% | 18.5% | 13.0% | **25.0%** | **+18.5 pp** | `0.0001` | Yes (`7.4% → 15.9%`, `p=0.0152`) |
| **dbt** | Transformation | 28.4% | 35.7% | 39.9% | 38.4% | **46.4%** | **+18.0 pp** | `0.0128` | Yes (`26.3% → 44.0%`, `p=0.0007`) |
| **Data Contracts** | Governance | 2.4% | 3.4% | 6.9% | 7.3% | **12.5%** | **+10.1 pp** | `0.0023` | Yes (`2.9% → 8.9%`, `p=0.0176`) |
| **Prefect** | Orchestration | 1.8% | 4.7% | 5.2% | 2.9% | **10.7%** | **+8.9 pp** | `0.0031` | **No** (sensitive to date basis) |

### Supported Decreases

| Term | Category | 2025-Q4 (`n=169`) | 2026-Q1 (`n=235`) | 2026-Q2 (`n=233`) | 2026-Q3 (`n=138`) | 2026-Q4 (`n=56`) | Δ (`Q4'26 − Q4'25`) | `p`-value | Holds in `capture_month` (`n=175→157`)? |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Apache Kafka** | Streaming | 35.5% | 25.5% | 23.6% | 13.0% | **12.5%** | **-23.0 pp** | `0.0011` | Yes (`30.9% → 15.3%`, `p=0.0008`) |
| **Kubernetes** | Infra/DevOps | 21.9% | 10.2% | 15.0% | 13.8% | **1.8%** | **-20.1 pp** | `0.0005` | No (`n`-sensitive in Q4) |
| **Scala** | Language | 25.4% | 13.6% | 15.9% | 7.3% | **5.4%** | **-20.1 pp** | `0.0012` | Yes (`21.7% → 7.6%`, `p=0.0003`) |
| **Apache Spark / PySpark** | Processing | 50.9% | 40.0% | 34.8% | 25.4% | **32.1%** | **-18.7 pp** | `0.0148` | Yes (`44.6% → 31.9%`, `p=0.0174`) |
| **Java** | Language | 26.0% | 15.3% | 18.0% | 9.4% | **8.9%** | **-17.1 pp** | `0.0072` | Yes (`25.1% → 9.6%`, `p=0.0002`) |
| **Docker** | Infra/DevOps | 16.6% | 8.5% | 9.9% | 11.6% | **0.0%** | **-16.6 pp** | `0.0011` | No (`n`-sensitive in Q4) |

> **Role-mix confounder note:** In this sample, `analytics_engineer` rose from `10.1%` of `2025-Q4` postings to `19.6%` of `2026-Q4` postings, while `data_engineer` moved from `72.8%` to `57.1%`. Part of the dbt/Snowflake rise and Kafka/Scala/Spark decline reflects this role-mix shift inside Built In's archived listings, not solely in-place stack replacement within identical titles.

## 2. Stable Core and Suppressed Claims (Within Sampling Noise)

These widely discussed Data Engineering technologies show **no statistically supported change** (`p >= 0.05`) between `2025-Q4` and `2026-Q4` in our archive. Growth or decline claims for these terms are explicitly suppressed:

| Term | Category | 2025-Q4 (`n=169`) | 2026-Q2 (`n=233`) | 2026-Q4 (`n=56`) | Δ | `p`-value | Status |
|---|---|---:|---:|---:|---:|---:|---|
| **Python** | Language | 79.9% | 73.8% | 78.6% | -1.3 pp | `0.833` | Stable core |
| **SQL** | Language | 78.1% | 79.8% | 85.7% | +7.6 pp | `0.217` | Stable core |
| **Data Modeling** | Transformation | 47.9% | 45.9% | 48.2% | +0.3 pp | `0.971` | Stable core |
| **Data Quality / Testing** | Governance | 42.0% | 50.2% | 53.6% | +11.6 pp | `0.132` | Within sampling noise |
| **AWS** | Cloud | 52.7% | 45.9% | 42.9% | -9.8 pp | `0.203` | Within sampling noise |
| **Azure** | Cloud | 37.9% | 34.3% | 30.4% | -7.5 pp | `0.310` | Within sampling noise |
| **GCP** | Cloud | 26.6% | 26.6% | 19.6% | -7.0 pp | `0.295` | Within sampling noise |
| **Apache Airflow** | Orchestration | 34.3% | 33.5% | 30.4% | -4.0 pp | `0.586` | Stable core |
| **Databricks** | Lakehouse | 32.0% | 31.3% | 41.1% | +9.1 pp | `0.213` | Within sampling noise |
| **BigQuery** | Warehouse | 13.0% | 19.7% | 14.3% | +1.3 pp | `0.809` | Stable core |
| **Redshift** | Warehouse | 20.7% | 19.7% | 10.7% | -10.0 pp | `0.093` | Within sampling noise |
| **Apache Iceberg** | Table format | 6.5% | 4.3% | 12.5% | +6.0 pp | `0.152` | Suppressed (noise) |
| **Delta Lake** | Table format | 4.1% | 5.6% | 8.9% | +4.8 pp | `0.167` | Suppressed (noise) |
| **RAG / Vector DB** | AI signal | 3.0% | 6.0% | 8.9% | +6.0 pp | `0.060` | Borderline — suppressed |
| **Dagster** | Orchestration | 7.7% | 6.0% | 7.1% | -0.6 pp | `0.893` | Stable niche |
| **Fivetran** | Ingestion | 4.7% | 9.0% | 10.7% | +6.0 pp | `0.108` | Suppressed (noise) |
| **DuckDB / ClickHouse / Polars** | Emerging | `<2.5%` | `<1.5%` | `<2.0%` | — | `>0.08` | Too sparse for trend claim |

## 3. US-Only Sensitivity Check

Restricting strictly to US-located Built In postings (`2025-Q4 n=98` → `2026-Q4 n=41`) confirms the same primary signals:
- **AI Coding Tools**: `0.0% → 22.0%` (`+22.0 pp`, `p < 0.0001`)
- **AI Agents / Agentic**: `2.0% → 22.0%` (`+19.9 pp`, `p = 0.0001`)
- **dbt**: `29.6% → 51.2%` (`+21.6 pp`, `p = 0.0154`)
- **LLM / GenAI**: `6.1% → 22.0%` (`+15.8 pp`, `p = 0.0061`)
- **Data Contracts**: `2.0% → 12.2%` (`+10.2 pp`, `p = 0.0125`)
- **Apache Kafka** (`40.8% → 12.2%`, `p = 0.0010`), **Scala** (`29.6% → 4.9%`, `p = 0.0014`), **Spark** (`54.1% → 34.1%`, `p = 0.0320`), and **Java** (`28.6% → 9.8%`, `p = 0.0163`) all decline in US-only postings as well.

## 4. Monthly Denominators and Observed Gaps

Months with `n < 30` (`2026-06 n=26`, `2026-07 n=11`, `2026-11 n=4` by `posted_month`) are marked `meets_min_n=False` in [monthly_summary.csv](data/monthly_summary.csv) and should not be read as standalone monthly trend points.

| Month | `n` (`posted_month`) | `n` (`capture_month`) | Python % | SQL % | dbt % | Snowflake % | Spark % | Any AI % | Agentic % | AI Coding Tools % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `2025-11` | 93 | 84 | 81.7% | 76.3% | 24.7% | 35.5% | 55.9% | 54.8% | 2.2% | 0.0% |
| `2025-12` | 76 | 91 | 77.6% | 80.3% | 32.9% | 35.5% | 44.7% | 57.9% | 2.6% | 0.0% |
| `2026-01` | 64 | 73 | 68.8% | 67.2% | 31.3% | 45.3% | 40.6% | 64.1% | 1.6% | 0.0% |
| `2026-02` | 89 | 69 | 75.3% | 76.4% | 34.8% | 44.9% | 33.7% | 66.3% | 5.6% | 7.9% |
| `2026-03` | 82 | 69 | 80.5% | 82.9% | 40.2% | 42.7% | 46.3% | 61.0% | 2.4% | 7.3% |
| `2026-04` | 99 | 109 | 82.8% | 81.8% | 35.4% | 42.4% | 38.4% | 72.7% | 8.1% | 7.1% |
| `2026-05` | 108 | 123 | 67.6% | 77.8% | 39.8% | 48.2% | 36.1% | 65.7% | 14.8% | 11.1% |
| `2026-06`* | 26 | 78 | 65.4% | 80.8% | 57.7% | 53.9% | 15.4% | 61.5% | 11.5% | 7.7% |
| `2026-07`* | 11 | 13 | 63.6% | 45.5% | 18.2% | 45.5% | 18.2% | 45.5% | 18.2% | 9.1% |
| `2026-08` | 50 | 15 | 64.0% | 72.0% | 34.0% | 40.0% | 30.0% | 70.0% | 22.0% | 6.0% |
| `2026-09` | 77 | 28 | 55.8% | 77.9% | 44.2% | 49.4% | 23.4% | 72.7% | 14.3% | 11.7% |
| `2026-10` | 52 | 55 | 82.7% | 86.5% | 48.1% | 55.8% | 32.7% | 75.0% | 30.8% | 26.9% |
| `2026-11`* | 4 | 102 | 25.0% | 75.0% | 25.0% | 50.0% | 25.0% | 75.0% | 25.0% | 0.0% |

\* `posted_month` denominator `< 30`; percentages shown for transparency only, not as standalone trend points.

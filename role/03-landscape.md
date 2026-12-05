# Industry Overview

In a dbt Labs survey of 363 data practitioners, 72% said they prioritize AI-assisted coding. Only 24% said they prioritize AI-assisted pipeline management. A Swiss report on 1,643 data engineer ads found that 51% asked for mid-level experience and 36% for senior. Engineering teams at Uber and Netflix describe the work at scale.

Each section names its source, its date and what its numbers count. My own Built In counts sit in a separate section near the end.


## Survey, 363 Responses

On the [State of Analytics Engineering 2026](https://www.getdbt.com/resources/state-of-analytics-engineering-2026) page, dated April 10, 2026, dbt Labs writes that it collected 363 survey responses between December 5, 2025 and February 1, 2026.

- 72% of respondents prioritize AI-assisted coding in their development process
- 24% prioritize AI-assisted pipeline management, which dbt describes as testing, observability and quality controls
- 73% of respondents were practitioners and 27% managers or executives

The report says respondents skew toward experienced, mid-to-senior professionals, with participation concentrated in North America and Europe. dbt Labs sells the product the survey covers. These figures are priorities chosen by 363 people. They aren't shares of job postings, and they don't show how many employers require AI skills.

## Hiring Report, 1,643 Swiss Ads

The HSLU AI Jobs Report 2026, from Hochschule Luzern and dated September 2026, covers Data Engineers on [page 16](https://www.hslu.ch/-/media/campus/common/files/dokumente/h/1-medienmitteilungen-und-news/2026/i/260922-hslu-ai-job-report-screen-def.pdf/). It counts 1,643 jobs posted between July 2024 and June 2026, with a median posting duration of 29 days.

By required work experience:

- Mid level (1 to 5 years): 51%
- Senior (5 or more years): 36%
- Intern: 8%
- Junior (0 to 1 years): 4%
- Not specified: 1%

The ads are Swiss and were collected for a report on the AI job market. They aren't all data engineering ads in Switzerland, and they don't describe other countries. The shares describe what the ads asked for. They don't explain why, and they don't show that junior candidates can't find work.

## Engineering Cases, No Denominator

Each case covers one company, and its results apply to that company's setup only.

- Uber, [From Batch to Streaming](https://www.uber.com/us/en/blog/from-batch-to-streaming-accelerating-data-freshness-in-ubers-data-lake/), December 11, 2025. Uber moved data lake ingestion from batch to Flink streaming to make data fresher for analytics and machine learning. The post reports minutes-level freshness and 25% less compute than batch for the datasets it moved. It also spends time on running the system: job lifecycle, checkpoints, small files, skew and fallback.
- Uber, [Running Cost-Efficient Export Workloads](https://www.uber.com/ba/en/blog/running-cost-efficient-export/), August 12, 2026. Export queries returned small results but had to scan a large history. Uber describes using file layout and Hudi column statistics to read less data. For a learner, the lesson is to look at what the system reads and not at the size of the answer.
- Netflix, [DataJunction](https://netflixtechblog.com/datajunction-as-netflixs-answer-to-the-missing-piece-of-the-modern-data-stack-92af926b40a5). The archived study dates this post February 24, 2026 and describes metric definitions, a dependency graph, SQL generation and an API for experiment metrics. The date and summary come from that study.

## Postings Read by Hand, 26 Postings

The earlier ChatGPT study, kept in the [archive](../archive/README.md), read 26 job descriptions from 25 employers on December 5, 2026. It chose them to cover different levels and tasks. They show the range of the role. They say nothing about how common a tool is.

- [Vattenfall](https://careers.vattenfall.com/job/senior-data-engineer-in-berlin-jid-53503) in Berlin names Azure, Databricks, Delta Lake, Spark, SQL and orchestration, and asks for German and English at C1 level.
- [Questrade](https://job-boards.greenhouse.io/questrade/jobs/4529677009) lists platform components, onboarding, Terraform, data access, service-level objectives and user support, with at least three office days a week.
- [SiTime](https://job-boards.greenhouse.io/sitimecorporation/jobs/4509850009) ties pipelines to reusable data products, history and semantic models.
- [Flink](https://jobs.smartrecruiters.com/Flink3/744000158245919) expects daily use of coding tools.
- [Sia](https://jobs.smartrecruiters.com/Sia/744000154097326-data-engineer-consultant-) requires Dutch and doesn't provide a work permit.

Conditions vary by employer. A US posting may limit remote work to one country. A European one may require a local language. A hybrid role isn't remote.

## My Built In Counts

These counts are my own, and each line gives its denominator:

- Built In search returned 2,406 distinct posting IDs in four cities on December 5, 2026, before title screening
- After title screening, 1,249 descriptions were fetched, and 1,219 were left after deduplication
- Of those, 851 were individual-contributor data engineering postings with readable text
- 324 of the 851 had a listed end date on or after December 5

The [skills page](02-skills.md) reports on those 324. The archived postings behind the [trends page](04-trends.md) are a separate set: 998 recovered in total, 831 of them published between November 2025 and November 2026.

## Open Questions

The archived study lists questions it left unanswered, and no source here answers them:

- How common each kind of data engineering work is in each region
- How likely a first job is, and how interviews run in practice
- How time divides between tasks
- How AI changes team sizes
- What comparable pay looks like

# Data Engineering in 2026

dbt Labs asked 363 data practitioners and leaders about their work. AI-assisted coding was a priority for 72% of respondents. AI-assisted pipeline management, which includes data testing and observability, was a priority for 24%. The survey ran from December 5, 2025 to February 1, 2026, chiefly reached people in North America and Europe, and leaned toward experienced respondents. [dbt Labs, State of Analytics Engineering 2026](https://www.getdbt.com/resources/state-of-analytics-engineering-2026)

## Experience in Swiss Job Ads

Lucerne University of Applied Sciences and Arts counted 1,643 Data Engineer ads in Switzerland between July 2024 and June 2026. The median time an ad stayed posted was 29 days. In this sample from its AI jobs report, 51% asked for one to five years of experience and 36% asked for five or more. Four percent were listed as junior and 8% as internships. [HSLU AI Jobs Report 2026, page 16](https://www.hslu.ch/-/media/campus/common/files/dokumente/h/1-medienmitteilungen-und-news/2026/i/260922-hslu-ai-job-report-screen-def.pdf/)

## Pipelines and Metrics in Production

Uber moved some of its data-lake ingestion from batch jobs to Flink streaming. For the datasets it moved, the team reported that updates were available in minutes and used 25% less compute. The team describes how it handled checkpoints and how a job can switch to batch if a region goes down. [Uber, December 2025](https://www.uber.com/us/en/blog/from-batch-to-streaming-accelerating-data-freshness-in-ubers-data-lake/)

A later Uber case covers export queries that returned small results after scanning years of data. The team used file layout and Hudi column statistics to cut the volume it had to read. At Netflix, DataJunction tackles a different problem. It keeps shared metric definitions and generates the SQL used to calculate them. [Uber, August 2026](https://www.uber.com/ba/en/blog/running-cost-efficient-export/) · [Netflix DataJunction](https://netflixtechblog.com/datajunction-as-netflixs-answer-to-the-missing-piece-of-the-modern-data-stack-92af926b40a5)

## Examples from Job Ads

The [archived study](../archive/README.md) read 26 descriptions from 25 employers across Europe, the US, Canada, Russia and India. Its examples cover different kinds of work and local requirements.

- SiTime ties pipelines to reusable data products, historical records and semantic models. [SiTime](https://job-boards.greenhouse.io/sitimecorporation/jobs/4509850009)
- Questrade lists platform components, onboarding, Terraform, data access, service-level objectives and user support. The posting lists at least three days a week in the office. [Questrade](https://job-boards.greenhouse.io/questrade/jobs/4529677009)
- Vattenfall's Berlin posting asks for German and English at C1 level alongside Azure, Databricks, Spark and SQL. [Vattenfall](https://careers.vattenfall.com/job/senior-data-engineer-in-berlin-jid-53503)
- Flink expects daily use of coding tools. [Flink](https://jobs.smartrecruiters.com/Flink3/744000158245919)

Tool frequencies come from the separate [Built In skills analysis](02-skills.md).

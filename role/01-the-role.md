# The Data Engineer Role

A data engineer makes data usable by other people and programs. Analysts, product teams, other engineers and AI applications depend on it. They need data that arrives on time, has clear definitions and can be recovered after a failure.

Unless a line says otherwise, the figures on this page describe one set: the 408 data engineering ads with an end date of December 5, 2026 or later. Where an older count has to stay, the section names its set and says why it differs.

## Data Engineering and Its Neighbors

For each ad, I looked at what the employer wanted the person to build, run or help other people do. Built In gave 486 of the 1,216 ads an end date of December 5, 2026 or later. An employer may close a vacancy before the date it lists. The first column covers every ad in the snapshot, including those whose end date had passed. [Job market data](../job-market/README.md)

| Primary role | All 1,216 ads | End date December 5 or later |
|---|---:|---:|
| Data engineering | 1,031 | 408 |
| Data engineering support | 69 | 31 |
| Other work | 105 | 45 |
| Unclear | 11 | 2 |

Among the postings within their listed dates, 88 of the 121 ads with adjacent titles described data engineering duties. Of the 365 ads with core titles, 320 described data engineering duties. The remaining 45 covered support, other work or an unclear primary responsibility.

I counted people who build production data systems and managers who are accountable for building them. Support covers work such as keeping an existing system reliable, putting governance rules into practice or helping teams roll out a tool. Business analysis, product management and general infrastructure sit in the other group. Some ads are too vague about the work to place.

| Data engineering family | All 1,031 data engineering ads | End date December 5 or later |
|---|---:|---:|
| Data delivery | 646 | 256 |
| Shared data platform | 237 | 92 |
| Integration and migration | 75 | 34 |
| Mixed | 57 | 22 |
| Unspecified | 16 | 4 |

A delivery role builds data a team or product uses. A junior engineer at Daintta helps ingest and model data and tests the result under supervision. [Daintta](https://builtin.com/job/data-engineer-analyst/12138830)

A platform role builds services other data teams use. Spotify's engineer builds catalog and lineage services for publishing and finding datasets. [Spotify](https://builtin.com/job/backend-engineer-ii-data-platform/11402070)

An integration or migration role owns a specific rollout through production. Machinify's engineer moves legacy payer logic into production pipelines and reconciles the results before handoff. [Machinify](https://builtin.com/job/staff-data-engineer-core-migrations/10017738)

Streaming and AI/ML data are tags that can occur in any family. A posting can have several tags. [Role counts](../analysis/current/output/2026-12-05/llm_roles.json) · [Tag counts](../analysis/current/output/2026-12-05/llm_tags.csv) · [Job index](../job-market/data_structured/2026-12-05/index.csv)

## The Work in Postings

Postings describe the same handful of jobs in different mixes:

- Bring in data from a source: an API, a database, files or an event stream
- Put it into a form others can query, with keys, history and agreed definitions
- Run it on a schedule and recover when a run fails
- Check that numbers are right and notice when they aren't
- Control who can see what, and keep cost down
- Build shared tools and standards for other teams

Most postings combine several of these jobs, so the responsibilities overlap. The examples in the next section show how far apart two postings with the same title can be.

## Examples from Postings

These four come from the December 5 snapshot:

- Cloudflare's engineer turns network telemetry into curated datasets and marts for threat investigators. The work combines ingestion, batch processing and delivery to a domain team. [Cloudflare](https://builtin.com/job/senior-data-engineer-cloudforce-one/12301053)
- Qube Research & Technologies asks for a data platform engineer to build an inventory of its systems and tooling that detects data quality, freshness and performance issues. The role also covers data modeling and onboarding source systems. [Qube Research & Technologies](https://builtin.com/job/data-platform-engineer-inventory-observability/12819126)
- Masabi's Data Engineer owns a curated data layer and business metrics, builds dashboards, and works with AI engineers to check the accuracy of an assistant's answers. [Masabi](https://builtin.com/job/data-engineer-ai-analytics-ftc/12538448)
- Wise's Analytics Engineer role works with product analysts on modeling, testing, monitoring and dbt adoption. The title is adjacent, but the duties are data engineering, so the ad is one of the 408. [Wise](https://builtin.com/job/lead-analytics-engineer-product/12604263)

Outside job ads, agreed definitions are part of the work too. Netflix built DataJunction to keep shared metric definitions and generate the SQL for them, and SiTime ties its pipelines to semantic models. [Industry overview](03-landscape.md#pipelines-and-metrics-in-production)

## Day-to-Day Work

Postings don't describe a calendar, but they do name the work that comes back every week. I matched keyword groups against the responsibilities section of each of the 408 ads, or against the whole description when an ad has no such section (58 ads). These are keyword matches, not a reading of every duty. An ad can match many groups, so the shares overlap.

- Data quality, testing and monitoring: 346 ads (84.8%)
- Cloud infrastructure and platform engineering: 336 (82.4%)
- Operations, troubleshooting and on-call: 335 (82.1%)
- Stakeholder collaboration and communication: 328 (80.4%)
- Architecture and technology decisions: 327 (80.1%)
- Build and maintain data pipelines: 315 (77.2%)
- Analytics, BI and reporting support: 311 (76.2%)
- Performance and cost optimization: 307 (75.2%)
- Documentation and standards: 285 (69.9%)
- Mentoring and technical leadership: 284 (69.6%)
- Data ingestion and integration: 266 (65.2%)
- Data governance, catalog and lineage: 240 (58.8%)
- Support for machine learning and AI workloads: 234 (57.4%)
- Real-time and streaming data: 85 (20.8%)

Read together with the duties in the ads, a normal week in most of these jobs mixes this work:

- Building new pipelines and models, and onboarding sources. Machinify's engineer onboards a new data source from discovery to delivery and builds validation, automated tests and CI/CD into the work. [Machinify](https://builtin.com/job/senior-data-engineer/12054707)
- Running what's already there: failed runs, late data and wrong numbers. GameChanger asks its staff engineer to take part in the team's on-call rotation and debug problems across several systems. Upside's analytics engineer takes a turn on the support rotation, debugs what breaks and prevents the repeat. Flink's Berlin posting has the same rotation. [GameChanger](https://builtin.com/job/staff-data-engineer/11709613) · [Upside](https://builtin.com/job/analytics-engineer-data-platform/11013705) · [Industry overview](03-landscape.md#examples-from-job-ads)
- Requests from the people who use the data. Branch Insurance's Analytics Engineer II works tickets from accounting, actuarial and claims teams from the request through to production. Machinify's analytics engineer runs discovery with business stakeholders to find the real need behind a request and turn it into acceptance criteria. [Branch Insurance](https://builtin.com/job/analytics-engineer-ii/12108936) · [Machinify](https://builtin.com/job/senior-data-engineer-analytics/11341537)
- Reviews, documentation and cost. Ocado's Data Engineer takes part in code reviews and team standards. Carwow's analytics engineer tunes query performance and manages cost in BigQuery. [Ocado Group](https://builtin.com/job/data-engineer/11743621) · [Carwow](https://builtin.com/job/senior-bi-analytics-engineer/11790594)

The full list, with how many matches came from the responsibilities section and how many from the whole description, is in [de_responsibilities.csv](../analysis/current/output/2026-12-05/de_responsibilities.csv).

## People Who Use the Data

The extraction recorded who uses what the engineer builds, and I grouped those answers by keyword. An ad can name several groups.

- Analysts and analytics or BI teams: 208 ads (51.0%)
- Business functions such as finance, operations, marketing and risk: 190 (46.6%)
- Software, platform and other engineering teams: 103 (25.2%)
- Machine learning and AI teams or systems: 101 (24.8%)
- Product teams and product managers: 98 (24.0%)
- External customers or clients: 97 (23.8%)
- Data scientists: 90 (22.1%)

Some ads put several of these in one sentence. Coinbase's platform engineer partners with data analysts, ML engineers, and security and compliance teams to turn requests into reusable patterns. PATRIZIA's Data Engineer works with business functions and AI engineers to turn data needs into data products. Platform roles serve other engineers: Questrade's platform engineer runs office hours for the people who use the platform. [Coinbase](https://builtin.com/job/senior-software-engineer-data-platform/12804999) · [PATRIZIA](https://builtin.com/job/data-engineer-m-f-d/12146973) · [Industry overview](03-landscape.md#examples-from-job-ads) · [de_consumers.csv](../analysis/current/output/2026-12-05/de_consumers.csv)

## Streaming and Real-Time Data

107 of the 408 ads (26.2%) have the streaming tag. That's wider than the responsibility keyword group above (85 ads), because the tag also counts streaming named only in the requirements.

Kafka is named in 70 of the 107, Flink in 22 and change data capture in 21. Python is named in 87 and SQL in 73. Airflow, a batch scheduler, is named in 60, so many of these roles run batch pipelines next to the streams.

What the ads ask for:

- Running the streaming infrastructure. Rain asks for experience operating Pub/Sub, Kafka, Dataflow or Flink, including retention, schema evolution, replay and lag monitoring. [Rain](https://builtin.com/job/data-platform-engineer/12227626)
- Moving database changes as events. Garner Health asks for event-driven and CDC pipelines, such as Debezium streaming database changes through Kafka or Redpanda. [Garner Health](https://builtin.com/job/staff-data-engineer/12325479)
- Building and looking after the pipelines. Eucalyptus's staff engineer designs event-driven and streaming pipelines with Kafka on AWS MSK and Flink on EKS for CDC and user events. [Eucalyptus](https://builtin.com/job/staff-data-engineer/12214657)
- A few real-time feeds inside a batch job. Smarkets maintains ETL pipelines, some of which are real-time. [Smarkets](https://builtin.com/job/data-engineer/12139084)

Uber moved part of its data-lake ingestion from batch to Flink. For the moved datasets, updates arrived in minutes and used 25% less compute, and the team had checkpoints and a batch fallback to manage. [Industry overview](03-landscape.md#pipelines-and-metrics-in-production) · [Skills by tag](../analysis/current/output/2026-12-05/llm_skill_contexts.csv) (cohort `within_dates/tag:streaming`)

## Data for AI and Machine Learning

246 of the 408 ads (60.3%) have the AI/ML data tag: the data feeds models, features, retrieval or AI products. The keyword group for supporting machine learning and AI workloads matches 234 ads (57.4%).

These ads ask for the ordinary data stack. Python is named in 205 of the 246 and SQL in 192. No single AI or ML tool is named in more than 9 of them, with MLflow in 8 and Azure OpenAI in 7.

The ads differ in what the data is for:

- Features and training data. Revance's technical lead builds datasets, feature pipelines and data products for lead scoring, next best action, churn prediction and personalization. Cohere's engineer runs the distributed storage that feeds model training and evaluation. [Revance](https://builtin.com/job/technical-lead-data-engineering/12326502) · [Cohere AI](https://builtin.com/job/staff-software-engineer-data-infrastructure/12272585)
- Data for LLM applications. Turner & Townsend's AI and Data Engineer prepares company knowledge from SharePoint and internal platforms for retrieval-augmented generation. Oscar Health's staff engineer designs data for both ML inference and LLM use. [Turner & Townsend](https://builtin.com/job/ai-and-data-engineer/12317441) · [Oscar Health](https://builtin.com/job/staff-data-engineer/12304572)
- LLMs inside the pipeline. Nevis Wealth uses LLMs to map customer schemas during onboarding. [Nevis Wealth](https://builtin.com/job/data-engineer/12092029)

A separate tag covers using AI tools to write the code. 117 of the 408 ads (28.7%) have it. Flow Traders asks its platform engineer to use coding agents daily while owning the correctness of everything that ships. In the dbt Labs survey, 72% of respondents named AI-assisted coding as a priority. [Flow Traders](https://builtin.com/job/data-platform-engineer/11986624) · [Industry overview](03-landscape.md) · [Skills by tag](../analysis/current/output/2026-12-05/llm_skill_contexts.csv) (cohort `within_dates/tag:ai_ml_data`)

## Seniority

I read seniority from the title, with the same rules as the [skills analysis](02-skills.md).

Of the 408 ads:

- Senior: 126 (30.9%)
- Staff and above: 45 (11.0%)
- Lead: 30 (7.4%)
- Management titles: 41 (10.0%)
- Junior: 7 (1.7%), intern: 3 (0.7%), mid: 3 (0.7%)
- No level word in the title: 153 (37.5%)

A title with no level word can hide an entry-level or mid-level opening, so these counts say little about demand at those levels. The table, with the level the extraction read from the text, is [de_seniority.csv](../analysis/current/output/2026-12-05/de_seniority.csv).

Median years of experience by level come from the older title-based analysis. It covers a different set: 851 individual-contributor ads with a core data engineering title, whatever their end date. It was built before the extraction existed, so it screens by title, not by duties. In that set the median stated minimum is 5 years for senior titles, 7 for staff and above, and 5 for lead. [seniority.csv](../analysis/current/output/2026-12-05/seniority.csv)

## Junior and Early-Career Reality

Few ads are labeled for early-career people. 13 of the 408 (3.2%) have junior, intern or mid in the title. In the older 851-ad title set the share is similar: 23 ads (2.7%). The extraction found 4 more among the 408 whose text states a junior, intern or mid level, which makes 17. Across all 1,031 data engineering ads in the snapshot, including those whose end date had passed, there are 35. [de_early_career.csv](../analysis/current/output/2026-12-05/de_early_career.csv)

For the 17 within their listed dates:

- SQL is required in 14 and Python in 12. Data modeling and ETL are required in 7 each.
- 11 require a bachelor's degree and 2 a master's. One prefers a degree and 3 don't mention one.
- 9 state no minimum years. The others ask for zero (1 ad), one year (2), two years (3), three years (1) and five years (1).

The ads differ more than the label suggests:

- The graduate roles teach on the job. Blenheim Chalcot's Graduate Data Engineer writes dbt models and SQL, builds Python ingestion services, debugs data quality issues and works with Claude Code day to day. CTM's Data Engineering Graduate builds pipelines and data products, adds data quality checks and works with CI/CD, orchestration and monitoring. Both require SQL and Python, and CTM adds AI coding assistants. [Blenheim Chalcot](https://builtin.com/job/graduate-data-engineer/12743228) · [CTM Data & Electrical](https://builtin.com/job/data-engineering-graduate/12668882)
- mthree's two junior London and Glasgow ads require only SQL. The work is ingesting vendor and market data, then preparing datasets for analytics and AI. [mthree](https://builtin.com/job/junior-data-engineer-london-or-glasgow/12515763)
- Other junior ads ask for a full stack. EDF Trading's Junior Data Engineer lists 11 required skills, from SQL and Python to Spark, dbt and three clouds. [EDF Trading](https://builtin.com/job/junior-data-engineer/12235917)
- "Junior" often still means some experience. Mercury Insurance's Data Engineer I asks for at least a year in analytics, engineering or data science. Verisk's Data Engineer II asks for two years of designing cloud pipelines. Wurl's intern posting asks for at least a year of past internships. [Mercury Insurance](https://builtin.com/job/data-engineer-i/12324634) · [Verisk](https://builtin.com/job/data-engineer-ii/12188721) · [Wurl](https://builtin.com/job/data-engineering-intern-remote/12369304)
- Some entry-level ads have no level word. NeuroHire's Data Engineer asks for zero to one year and a master's degree. [NeuroHire](https://builtin.com/job/data-engineer/12592785)

Outside this snapshot, Datashift's September 2027 intake is for new graduates who know Python and SQL. Deutsche Glasfaser's junior posting asks for about one to three years in a related role and some experience building data models and pipelines. In Switzerland, the HSLU report counted 4% of Data Engineer ads as junior and 8% as internships. [Datashift](https://careers.datashift.eu/o/junior-data-engineer-start-in-september-2027) · [Deutsche Glasfaser](https://jobs.smartrecruiters.com/DeutscheGlasfaser/744000164976604) · [Industry overview](03-landscape.md#experience-in-swiss-job-ads)

## Sources for These Counts

The role, family, tags, duties, consumers and stated levels come from the structured extraction of each ad. The title levels and responsibility keyword groups use the rules of the title-based analysis on the same 408 ads. `python _internal/structured_summary.py 2026-12-05` rebuilds the `de_*` tables from the committed records. [Technical notes](../_internal/extraction.md)

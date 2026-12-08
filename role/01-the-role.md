# The Data Engineer Role

A data engineer makes data usable by other people and programs. Analysts, product teams, other engineers and AI applications depend on it. They need data that arrives on time, has clear definitions and can be recovered after a failure.

## Data Engineering and Its Neighbors

For each ad, I looked at what the employer wanted the person to build, run or help other people do. Built In gave 486 of the 1,216 ads an end date of December 5, 2026 or later. An employer may close a vacancy before the date it lists. [Job market data](../job-market/README.md)

| Primary role | All descriptions | End date December 5 or later |
|---|---:|---:|
| Data engineering | 1,031 | 408 |
| Data engineering support | 69 | 31 |
| Other work | 105 | 45 |
| Unclear | 11 | 2 |

Among the postings within their listed dates, 88 of the 121 ads with adjacent titles described data engineering duties. Of the 365 ads with core titles, 320 described data engineering duties. The remaining 45 covered support, other work or an unclear primary responsibility.

I counted people who build production data systems and managers who are accountable for building them. Support covers work such as keeping an existing system reliable, putting governance rules into practice or helping teams roll out a tool. Business analysis, product management and general infrastructure sit in the other group. Some ads are too vague about the work to place.

| Data engineering family | All descriptions | End date December 5 or later |
|---|---:|---:|
| Data delivery | 646 | 256 |
| Shared data platform | 237 | 92 |
| Integration and migration | 75 | 34 |
| Mixed | 57 | 22 |
| Unspecified | 16 | 4 |

A delivery role builds data a team or product uses. A junior engineer at Daintta helps ingest and model data and tests the result under supervision. [Daintta](https://builtin.com/job/data-engineer-analyst/12138830)

A platform role builds services other data teams use. Spotify's engineer builds catalog and lineage services for publishing and finding datasets. [Spotify](https://builtin.com/job/backend-engineer-ii-data-platform/11402070)

An integration or migration role owns a specific rollout through production. Machinify's engineer moves legacy payer logic into production pipelines and reconciles the results before handoff. [Machinify](https://builtin.com/job/staff-data-engineer-core-migrations/10017738)

Streaming and AI/ML data are tags that can occur in any family. A posting can carry several tags. [Role counts](../analysis/current/output/2026-12-05/llm_roles.json) · [Job index](../job-market/data_structured/2026-12-05/index.csv)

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
- Wise's Analytics Engineer role (an adjacent title, not counted in the figures on this page) works with product analysts on modeling, testing, monitoring and dbt adoption. [Wise](https://builtin.com/job/lead-analytics-engineer-product/12604263)

There are more examples from employers in the [industry overview](03-landscape.md).

## Keyword Counts for Responsibilities

The original title-based analysis counted 324 individual-contributor postings within their listed dates. I matched keyword groups against each posting's responsibilities section, or against the whole description when the posting has no such section. These are keyword-match counts, not a reading of every duty. A posting can match many groups, so the shares overlap and don't add up to 100%. The denominator is 324 postings.

- Data quality, testing and monitoring: 271 postings (83.6%)
- Cloud infrastructure and platform engineering: 268 (82.7%)
- Operations, troubleshooting and on-call: 261 (80.6%)
- Architecture and technology decisions: 253 (78.1%)
- Build and maintain data pipelines: 252 (77.8%)
- Stakeholder collaboration and communication: 247 (76.2%)
- Performance and cost optimization: 232 (71.6%)
- Analytics, BI and reporting support: 220 (67.9%)
- Data ingestion and integration: 217 (67.0%)
- Documentation and standards: 215 (66.4%)
- Mentoring and technical leadership: 213 (65.7%)
- Data governance, catalog and lineage: 184 (56.8%)
- Support for machine learning and AI workloads: 168 (51.9%)
- Real-time and streaming data: 70 (21.6%)

These groups are a first cut. The full list is in [responsibilities_date_valid.csv](../analysis/current/output/2026-12-05/responsibilities_date_valid.csv), with confidence intervals and the number of postings matched through the whole description.

## Seniority

I read seniority from the title.

These counts cover the 851 individual-contributor postings in the whole snapshot, not only the 324 within their listed dates:

- Senior: 291 postings (34.2%), median stated minimum of 5 years
- Staff and above: 138 (16.2%), median 7 years
- Lead: 54 (6.3%), median 5 years
- Junior: 12 (1.4%), intern: 6 (0.7%), mid: 5 (0.6%)
- No level word in the title: 345 (40.5%)

Only 23 postings (2.7%) have a junior, intern or mid label, and 40.5% have no level word at all. A title with no level word can hide an entry-level or mid-level opening, so these counts say little about demand at those levels. The table is [seniority.csv](../analysis/current/output/2026-12-05/seniority.csv).

The junior title covers different levels of experience. Datashift's September 2027 intake is for new graduates who know Python and SQL. Deutsche Glasfaser's junior posting asks for about one to three years in a related role and some experience building data models and pipelines. [Datashift](https://careers.datashift.eu/o/junior-data-engineer-start-in-september-2027) · [Deutsche Glasfaser](https://jobs.smartrecruiters.com/DeutscheGlasfaser/744000164976604)

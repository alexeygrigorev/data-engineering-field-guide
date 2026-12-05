# The Data Engineer Role

A data engineer makes data usable by other people and programs. Analysts, product teams, other engineers and AI applications depend on it. They need data that arrives on time, has clear definitions and can be recovered after a failure.

This page describes the work as employers write it. It uses 324 Built In postings in New York, London, Berlin and Amsterdam. Their listed end date was December 5, 2026 or later, which doesn't confirm that an employer is still hiring. The sample skews toward New York and toward employers that post on Built In. The [job market data](../job-market/README.md) page has the details.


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

The [industry overview](03-landscape.md) has more examples from postings that an earlier study read by hand.

## Responsibilities by Frequency

I matched keyword groups against each posting's responsibilities section, or against the whole description when the posting has no such section. These are keyword-match counts, not a reading of every duty. A posting can match many groups, so the shares overlap and don't add up to 100%. The denominator is 324 postings.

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

Levels also vary between employers. In the [earlier study](../archive/README.md), a Datashift junior role was open to a graduate intake. A Deutsche Glasfaser role asked for about one to three years of related experience. Read the level together with the responsibilities.

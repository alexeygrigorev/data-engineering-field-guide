# Employer Requirements Now

I walked the available Built In pages for London, Berlin, New York, and Amsterdam on December 5, 2026. The searches returned 2,406 distinct job IDs. After title screening, I downloaded 1,249 descriptions. Deduplication left 1,219 postings.

The analysis contains 851 individual-contributor Data Engineering postings with usable text. Built In listed an end date on or after December 5 for 324 of them. The other 527 end dates were earlier, so the headline figures use the 324 postings within their listed dates. [Coverage and counts](output/2026-12-05/coverage.md) · [Validity breakdown](output/2026-12-05/date_validity.csv)

Python and SQL were each named in a mandatory context in 186 of 324 postings (57%). AWS appeared in 49% and was mandatory in 30%. Spark appeared in 35%, Databricks in 34%, Airflow in 32%, Snowflake in 30%, and dbt in 28%.

Job ads can offer several alternatives in the same requirement. Among the 204 postings that stated a minimum number of years, 99 asked for three to five. [Tools and requirement context](output/2026-12-05/tools_date_valid.csv) · [Experience](output/2026-12-05/experience_years_date_valid.csv)

## Variation in the Work

Four postings show how far two roles with a similar title can differ.

- Cloudflare's engineer turns network telemetry into curated datasets and marts for threat investigators. The work combines ingestion, batch processing, and delivery to a domain team. [Cloudflare](https://builtin.com/job/senior-data-engineer-cloudforce-one/12301053)
- Qube Research & Technologies asks for a data platform engineer to build an inventory of its systems and tooling that detects data quality, freshness, and performance issues. The role also involves data modeling and onboarding source systems. [Qube Research & Technologies](https://builtin.com/job/data-platform-engineer-inventory-observability/12819126)
- Masabi's Data Engineer owns a curated data layer and business metrics, builds dashboards, and works with AI engineers to check and improve the accuracy of an assistant's answers. [Masabi](https://builtin.com/job/data-engineer-ai-analytics-ftc/12538448)
- Wise's adjacent Analytics Engineer role works with product analysts on modeling, testing, monitoring, and the adoption of dbt. Its work overlaps with data engineering, with analysts as the main users. [Wise](https://builtin.com/job/lead-analytics-engineer-product/12604263)

These examples overlap in pipeline ownership, data quality, modeling, and tooling, and the responsibilities table counts those activities independently. [Responsibility patterns](output/2026-12-05/responsibilities_date_valid.csv)

## Coverage

New York supplies the largest share, and the main New York query appears to stop near 40 pages. A search city can also return remote jobs and postings with several locations. Dates come from the job pages and use calendar-day precision. Employers can close individual openings earlier. [Per-city and full-snapshot tables](output/2026-12-05/) · [Methods](README.md)

For the full list of tools, practices and years, see [Skills](../../role/02-skills.md). For the role itself, see [The role](../../role/01-the-role.md).

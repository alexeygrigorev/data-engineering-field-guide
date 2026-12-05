# Job Market Trends

Between January-March and July-September 2026, mentions of AI agents in Data Engineer postings rose from 1.2% to 15.2%. Spark mentions fell from 47.8% to 31.6%. SQL stayed near three quarters of postings in both periods (77.0% and 74.7%).

These figures come from archived Built In postings. The archive holds 998 cleaned postings recovered from Built In pages in Common Crawl and the Wayback Machine. Of these, 831 have publication dates from November 2025 through November 2026, and the comparisons use those 831. A crawler gathered the archive, so it shows how postings changed within the archive and not how many openings existed. The December 5 snapshot on the [skills](02-skills.md) page is a separate dataset.

## Changes Between Full Quarters

I compared January to March 2026 (235 postings, 161 with Data Engineer in the title) with July to September 2026 (138 postings, 79 with the title). Counts are explicit mentions in the text, including examples and optional qualifications.

The figures are for the Data Engineer title group, with all titles in brackets:

- SQL: 77.0% to 74.7% (all titles 76.2% to 73.2%)
- Python: 82.0% to 65.8% (75.3% to 59.4%)
- Spark and PySpark: 47.8% to 31.6% (40.0% to 25.4%)
- Kafka: 29.8% to 16.5% (25.5% to 13.0%)
- Scala: 16.8% to 10.1% (13.6% to 7.2%)
- Airflow: 34.2% to 35.4% (33.2% to 30.4%)
- Snowflake: 43.5% to 43.0% (44.3% to 45.7%)
- AI agents or agentic systems: 1.2% to 15.2% (3.4% to 17.4%)
- AI coding tools: 4.3% to 10.1% (5.5% to 9.4%)
- LLM or GenAI: 12.4% to 12.7% (12.8% to 13.0%)

Two results didn't hold across both groups. dbt rose from 35.7% to 38.4% across all titles but fell from 37.3% to 34.2% within Data Engineer titles. Data contracts rose from 3.4% to 7.2% across all titles but fell from 4.3% to 2.5% within the title group. Both depend on which titles you include, so I don't read them as trends.

The full 12-row table is in [stack and skills over time](../trends/01-stack-and-skills-over-time.md). The numbers behind it are in [trends_metrics.json](../trends/data/trends_metrics.json) and [quarterly_cohorts.csv](../trends/data/quarterly_cohorts.csv).

## Limits of the Archive

The archive has these limits:

- The third quarter is smaller than the first, and July contributes only 11 postings
- The October to November cohort has 56 postings, 52 of them from October, and November alone has 4
- Analytics engineer titles rose from 10.1% of the late-2025 cohort to 19.6% of the last cohort, which can move overall mention rates
- London (28), Amsterdam (4) and Berlin (3) have too few archived postings for city trends, and 60.4% of the archive is in the US
- A mention can't separate "we use it daily" from "familiarity is a plus"

A separate check of 96 Hacker News "Who is hiring?" postings from November 2025 to November 2026 stays apart from Built In. Every quarter of it has under 30 postings, so I make no quarter-to-quarter claims from it. Across all 96, 61.5% mention AI or machine learning and 16.7% mention LLMs.

## More Detail

Three reports and a data folder hold the full tables:

- [Stack and skills over time](../trends/01-stack-and-skills-over-time.md) - quarterly table, monthly coverage and the title check
- [Role mix and geography](../trends/02-role-mix-and-geography.md) - title mix, regions, publication-date lag and the Hacker News check
- [Provenance and limits](../trends/03-provenance-and-limits.md) - what was collected, how duplicates were removed and what the archive can't show
- [Data tables](../trends/README.md#data-artifacts) - the committed archive and cohort files

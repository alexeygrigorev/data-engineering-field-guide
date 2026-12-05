# Reading the Current Tables

The generated tables behind the December 5, 2026 snapshot live in this folder. [Employer requirements now](what-employers-require.md), [Skills](../../role/02-skills.md) and [The role](../../role/01-the-role.md) explain them in plain text. Collection dates, denominators and sample limits are on the [job market data](../../job-market/README.md) page. The change over the past year is a separate study in [trends](../../trends/README.md).

## Reading the Numbers

Six rules explain every rate in the tables:

- The unit is one posting. A rate is the share of the analysis set that explicitly names a tool or practice.
- The analysis set has 851 core individual-contributor postings with at least 200 characters of description text. People-management titles and talent-pool ads are removed, and each removal is counted.
- The dated cohort has 324 of those 851 postings: those whose Built In end date is on or after the collection date. `date_validity.csv` records the 527 expired dates. `tools_date_valid.csv` reports the dated cohort, and `tools.csv` reports all 851.
- Every rate has its denominator, a 95% Wilson interval and a `small_cell` flag. A flagged cell has fewer than 10 mentions or fewer than 30 postings behind it, and I read it as a handful of postings.
- Mandatory and preferred come from the text: a requirements heading, a "required" or "nice to have" marker, or a section such as "What you'll need". A tool named without such a marker is unspecified and never moves into either group.
- The responsibility groups are keywords matched in the responsibilities section, or in the whole description when a posting has no such section. They're a first grouping and not a role taxonomy.

## Limits

The sample is what Built In returned for five queries in four cities on one day. It skews toward New York and toward employers that post on Built In. Built In served some ads past their listed dates, and a listed end date doesn't prove an employer is still hiring. The generated [coverage report](output/2026-12-05/coverage.md) lists each check with its numbers.

A manual check of 219 titles flagged some software engineering and data infrastructure titles that the title policy counts as core. [tools_by_title_rule.csv](output/2026-12-05/tools_by_title_rule.csv) shows each title rule separately so the effect is visible. The title labels from that check are in [titles_2026-12-05.csv](hand_labels/titles_2026-12-05.csv).

## Tables

All files are in [output/2026-12-05/](output/2026-12-05/). They're generated, so I don't edit them by hand.

- [SUMMARY.md](output/2026-12-05/SUMMARY.md) - overview with every denominator
- [denominators.csv](output/2026-12-05/denominators.csv) and [coverage.md](output/2026-12-05/coverage.md) - the steps from 2,406 distinct IDs to 851 postings
- [tools_date_valid.csv](output/2026-12-05/tools_date_valid.csv), [tools.csv](output/2026-12-05/tools.csv), [tools_by_city.csv](output/2026-12-05/tools_by_city.csv), [tools_by_seniority.csv](output/2026-12-05/tools_by_seniority.csv) - tools, platforms and practices
- [responsibilities_date_valid.csv](output/2026-12-05/responsibilities_date_valid.csv) and [responsibilities.csv](output/2026-12-05/responsibilities.csv)
- [experience_years_date_valid.csv](output/2026-12-05/experience_years_date_valid.csv), [seniority.csv](output/2026-12-05/seniority.csv), [geography.csv](output/2026-12-05/geography.csv)
- [companies.csv](output/2026-12-05/companies.csv), [role_classes.csv](output/2026-12-05/role_classes.csv), [adjacent_titles.csv](output/2026-12-05/adjacent_titles.csv)

## Reproducing the Tables

[_internal/](../../_internal/README.md) has the commands, the title and requirement rules, and the code map. The same input files always produce the same tables, and the `check` command fails if the committed output no longer matches the data.

# Classification and measurement rules

How `analysis/current/` turns postings into the tables. Run commands are in [README.md](README.md).

## Title policy

`job-market/scripts/titles.py` labels each title `core`, `adjacent` or `excluded` with the first matching rule, and stores the rule id on every record.

- Core: `C1-data-engineer`, `C2-engineer-data` (mostly software engineers on a data platform), `C3-data-platform-infra-pipeline-eng`, `C4-etl-bigdata`
- Adjacent: `A0-stack-specific`, `A1-data-eng-management`, `A2-analytics-bi-engineer`, `A3-data-architect`, `A4-database-engineer`, `A5-ml-data-platform`, `A6-data-platform-role`
- Excluded: `X1-analyst-scientist` and `X0-no-data-engineering-term`; excluded hits are never fetched

The analysis imports `titles.py` by path, records its hash in `output/<date>/manifest.json` and re-runs it on every title to report labels that no longer match. A manual check of 219 titles flagged software engineering and data infrastructure titles that rule C2 includes. The output shows each rule's tools separately as a sensitivity check.

People-management titles that slip into core ("Head of Data Engineering") are removed by the seniority rule and reported as their own line in `denominators.csv`. Talent-pool ads (they collect candidates, not an open role) are removed the same way.

## Analysis set and dated cohort

- Analysis set: core postings with at least 200 characters of description text that are not management titles or talent-pool ads. 851 on 2026-12-05.
- Dated cohort: postings with a Built In `validThrough` calendar date on or after the collection date (324 of 851). `date_validity.csv` records expired and missing dates. `*_date_valid.csv` tables report the dated cohort; the plain tables report every eligible posting.
- Every rate carries its denominator, a 95% Wilson interval and a `small_cell` flag (fewer than 10 mentions or fewer than 30 postings).

## Requirement context

Each description is split into units (a bullet or a sentence). The section of each unit is found (requirements, nice to have, responsibilities, tech stack, company) and then inline markers are applied. The label is per mention, so "Python is required, Spark is a plus" labels the two tools differently. A tool named without a signal is counted as unspecified and never pushed into either group. A posting with no recognizable structure contributes mentions and no requirement labels.

The share of labeled mentions is reported with every snapshot (82.3% of 8,178 tool mentions on 2026-12-05) because a low share means the mandatory and preferred split rests on a minority of postings.

## Tool dictionary

`analysis/current/pipeline/taxonomy.py` has one entry per name with an example phrase that the tests check. Adding a tool is one line.

- A tool counts when its name is written in the text. Databricks does not imply Spark, and AWS Glue does not imply AWS being named (the inferred count is reported next to the explicit one).
- A tool named only in the team description does not count as required.
- Short and ambiguous names need context: "Go" and "R" count next to other languages, lowercase "spark" only in a list of data tools, "tip of the iceberg" is not a table format.

## Seniority, years and geography

- Seniority comes from the title: intern, junior, mid, senior, staff+, lead, management, or unmarked when the title carries no level word.
- Years is the smallest number a posting asks for in a requirement context, in bands 1-2, 3-5, 6-8 and 9 or more. Postings that state no number are a band of their own.
- Geography uses two different things: the city whose search returned the posting (a posting found by several city searches counts in each) and the country on the posting page.

## Responsibility patterns

The patterns in `responsibilities.csv` are keyword groups matched in the responsibilities section of a posting, or in the whole description when it has no such section (`whole_description_fallback` counts those). They are a tentative first grouping, not a role taxonomy.

## Coverage checks

`output/<date>/coverage.md` lists one check per limit: searches cut short by the site, postings without readable text, how much one city dominates, employer concentration, same-company-and-title repeats, and whether the crawl was complete.

## Code map

- `analysis/current/run.py` - command line entry (all, check, titles, sample, score, show)
- `pipeline/loader.py` - reads a snapshot, converts description HTML to text, reads the sibling guides' per-posting records
- `pipeline/segments.py` - units, sections and requirement context
- `pipeline/taxonomy.py` - the pattern dictionary for tools, platforms and practices
- `pipeline/classify.py` - labels one posting
- `pipeline/aggregate.py` - count tables with denominators, intervals and small-cell flags
- `pipeline/coverage.py` - the coverage checks
- `pipeline/validate.py` - draws the hand-check samples and scores them
- `analysis/current/hand_labels/` - the hand labels
- `analysis/current/tests/` - automated checks, including one that compares the test fixture with the real snapshot files

## Historical trends

Skill and AI mentions in `trends/` use auditable word-boundary regexes (`trends/scripts/taxonomy.py`) rather than an LLM classifier. A mention cannot tell "we use Claude Code daily" from "familiarity with AI tools is a plus". Title buckets are in `trends/scripts/roles.py`, with explicit exclusions for Data Scientist, Data Analyst, ML Engineer, Data Center Engineer and Data Entry. The manifest `trends/data/manifest.json` records SHA-256 hashes, counts and audits.

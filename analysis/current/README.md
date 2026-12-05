# What employers require of data engineers: the current snapshot

I read the latest Built In snapshot of data engineer postings and count what employers ask for: tools and platforms, experience, seniority and location, with mandatory and preferred requirements kept apart where the text says so. The numbers for the latest snapshot are in the generated [summary](output/2026-12-05/SUMMARY.md) and CSV files; the reading of them is in [What employers require now](what-employers-require.md). The change over the past year is a separate study in [trends](../../trends/README.md).

Everything here is reproducible: the same input files always produce the same tables, and `python run.py check` fails if the committed output no longer matches the data.

## What the numbers mean

- The unit is one posting. A rate is the share of the analysis set that explicitly names a tool or pattern.
- The visible-posting analysis set includes postings that the collector's title policy classes as core, that have at least 200 characters of description text, and that are neither people-management titles nor talent-pool ads. [Role classes](#role-classes) explain the first cut.
- The dated cohort keeps postings with a Built In `validThrough` calendar date on or after the collection date. `date_validity.csv` records expired and missing dates. `tools_date_valid.csv` reports the dated cohort, and `tools.csv` reports every eligible posting in the visible snapshot.
- Every rate in the CSV files carries its denominator, a 95% Wilson interval and a `small_cell` flag. A flagged cell has fewer than 10 mentions or fewer than 30 postings behind it; read it as "a handful of postings", not as a rate.
- Mandatory and preferred come from the text: a requirements heading, a "required" or "nice to have" marker, or a section such as "What you'll need". A tool named without such a signal is counted as unspecified and never pushed into either group.
- [Coverage](#coverage-and-limits) says what the snapshot cannot show. Read it before comparing cities.

## How to run it

From this directory, against a snapshot the collector has published under `job-market/data/`:

```bash
python3 -m pytest -q                                                   # the tests
python3 run.py all --data ../../job-market/data/2026-12-05 --out output/2026-12-05
python3 run.py check --data ../../job-market/data/2026-12-05 --out output/2026-12-05
```

`all` writes the tables, the coverage report and the summary. `check` rebuilds them in a temporary directory and compares tables and labels. Both take about 20 seconds on the 2026-12-05 snapshot and need only Python 3.10 or later (PyYAML is used solely for the sibling guides' older per-posting records).

The hand check has its own commands:

```bash
python3 run.py titles --data ../../job-market/data/2026-12-05 --sheet <sheet.csv>   # blind sheet of titles
python3 run.py sample --data ../../job-market/data/2026-12-05 --n 30 --seed 20261205 --sheet <sheet.csv>
python3 run.py score --data ../../job-market/data/2026-12-05 --labels hand_labels/postings_2026-12-05.csv \
    --titles hand_labels/titles_2026-12-05.csv --out output/2026-12-05
```

## Role classes

The denominator of every table is decided by the collector's title policy in `job-market/scripts/titles.py`, which labels each title core, adjacent or excluded and stores the rule that decided it. I import that file by path rather than copying it, I record its hash in `output/<date>/manifest.json`, and I re-run it on every title to report labels that no longer match.

A manual check of 219 titles flagged software engineering and data infrastructure titles that the collector also includes. The output shows these title groups separately as a sensitivity check. Their responsibilities vary across ads.

Management titles that slip into core ("Head of Data Engineering") are taken out by my seniority rule and reported as their own line in the denominators.

## Requirement context

I split each description into units (a bullet or a sentence), find the section each unit sits in (requirements, nice to have, responsibilities, tech stack, company) and then apply inline markers. The label is per mention, so "Python is required, Spark is a plus" labels the two tools differently. The rules err toward unspecified: a posting with no recognizable structure contributes mentions and no requirement labels.

The share of mentions that could be labeled at all is reported with every snapshot, because a low share means the mandatory/preferred split rests on a minority of postings.

## Tools and platforms

A tool counts when its name is written in the text. Databricks does not imply Spark, AWS Glue does not imply AWS being named (the inferred count is reported next to the explicit one), and a posting does not count as requiring a tool it only mentions in the team description. Short and ambiguous names need context: "Go" and "R" count next to other languages, lowercase "spark" only in a list of data tools, "tip of the iceberg" is not a table format.

The dictionary is `pipeline/taxonomy.py`, one entry per name with an example phrase that the tests check. Adding a tool is one line there.

## Seniority, years and geography

- Seniority comes from the title: intern, junior, mid, senior, staff+, lead, management, and unmarked when the title carries no level word.
- Years of experience is the smallest number of years a posting asks for in a requirement context, in bands 1-2, 3-5, 6-8 and 9 or more. Postings that state no number are a band of their own and stay in the denominator.
- Geography uses two things that differ: the city whose search returned the posting (a posting found by several city searches counts in each) and the country on the posting page.

## Responsibility patterns

The patterns in `responsibilities.csv` are keyword groups matched in the responsibilities section of a posting ("What you'll do"), or in the whole description when there is no such section. They are a tentative first grouping, offered with counts and examples, not a role taxonomy. [Validation](#hand-check) reports how often they match a reader's judgment.

## Coverage and limits

`output/<date>/coverage.md` lists a check per limit with its numbers:

- which searches may be cut short by the site (a busy search stops near 40 pages, so the largest city is under-covered and ordered by the site's ranking)
- how many postings have no readable text and are therefore outside every denominator
- how much one city dominates the analysis set
- how concentrated employers are, and how many postings share employer and title
- whether the crawl was complete when the snapshot was built

The sample is what Built In returned for five queries in four cities on one day. The sample skews toward New York and employers that post on Built In. Built In returned some ads past their listed dates.

## Hand check

The reproducible title audit used seed 20261205 and recorded judgments for 219 titles in `hand_labels/titles_2026-12-05.csv`. The `sample` and `score` commands also support manual review of requirement context and responsibility matches in full descriptions.

## Files

- `run.py` - command line entry (all, check, titles, sample, score, show)
- `pipeline/loader.py` - reads a snapshot; converts description HTML to text; also reads the sibling guides' per-posting records
- `pipeline/segments.py` - units, sections and requirement context
- `pipeline/taxonomy.py` - the pattern dictionary for tools, platforms and practices
- `pipeline/classify.py` - labels one posting
- `pipeline/aggregate.py` - count tables with denominators, intervals and small-cell flags
- `pipeline/coverage.py` - the coverage checks
- `pipeline/validate.py` - draws the hand-check samples and scores them
- `hand_labels/` - the hand labels
- `output/<date>/` - tables, coverage report, validation, per-posting labels without text
- `tests/` - automated checks, including one that compares the test fixture with the real snapshot files

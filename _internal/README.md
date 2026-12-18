# Technical notes

Everything needed to run, rebuild and check this guide lives here. The reader pages ([README](../README.md), [role/](../role/README.md), [job-market/](../job-market/README.md)) carry findings only.

All commands run from the repository root. Scripts stay where they were: `job-market/scripts/`, `analysis/current/` and `trends/scripts/`.

## Contents

- [collection.md](collection.md) - how the Built In collector reaches the site, search policy, dedup and output files
- [extraction.md](extraction.md) - raw YAML, the LLM structured YAML, its contract, validation and how to run and resume it
- [audit-v2.md](audit-v2.md) - the automatic support audit of a 100-record sample of the structured YAML (flagged rate)
- [data-engineering-taxonomy.md](data-engineering-taxonomy.md) - the reviewed role, family, tag and skill rules the extraction follows
- [classification.md](classification.md) - title rules, requirement-context rules, tool dictionary, seniority, years and responsibility patterns
- [check_docs.py](check_docs.py) - checks Markdown links and anchors, archive integrity, and reported totals

## Requirements

- Python 3.13 for the collector (the same version CI uses); Python 3.10 or later is enough for the analysis and trends code
- `pip install pytest -r job-market/requirements.txt` installs the collector dependencies, including the pinned [Field Guide Core](https://github.com/alexeygrigorev/field-guide-core)
- Install PyYAML for the current snapshot analysis and the YAML exporter. Running the LLM step also requires a Z.AI Coding Plan key (`ZAI_API_KEY`, or a git-ignored `.local/zai.env` passed with `--env-file`).
- `uv` can replace pip for the one-off commands below

## Current snapshot: collect and build

```bash
python job-market/scripts/collect.py listing --date 2026-12-05
python job-market/scripts/collect.py detail --date 2026-12-05
python job-market/scripts/build.py 2026-12-05
```

`listing` walks the search pages, `detail` fetches each kept posting, `build.py` writes the tables in `job-market/data/<date>/`. See [collection.md](collection.md) for the access path and limits.

No `robots.txt` or Terms of Use check comes before the collection or stops it (Alexey, 2026-12-17: «we don't check robots»).

## Current snapshot: requirement tables

`python _internal/forward_deployed.py` rebuilds the FDE selection from the saved search cards, structured roles and archives. Title matches include the spelled-out label, Forward Deploy and FDE. Description matches are marked separately. The four `self_described` IDs were checked against the original text to establish that they describe the advertised job itself.

```bash
python -m pytest -q analysis/current
python analysis/current/run.py all --data job-market/data/2026-12-05 --out analysis/current/output/2026-12-05
python analysis/current/run.py check --data job-market/data/2026-12-05 --out analysis/current/output/2026-12-05
```

`all` writes the tables, the coverage report and `SUMMARY.md`. `check` rebuilds them in a temporary directory and fails if the committed output differs. Both take about 20 seconds on the 2026-12-05 snapshot. The committed tables are generated, so change the code and rerun `all` rather than editing a CSV.

Hand-check commands. They write blind sheets to a scratch folder; the score step reads labels you have filled in by hand:

```bash
mkdir -p .local/scratch
python analysis/current/run.py titles --data job-market/data/2026-12-05 --sheet .local/scratch/title_sheet.csv
python analysis/current/run.py sample --data job-market/data/2026-12-05 --n 30 --seed 20261205 --sheet .local/scratch/posting_sheet.csv
python analysis/current/run.py score --data job-market/data/2026-12-05     --labels analysis/current/hand_labels/postings_2026-12-05.csv     --titles analysis/current/hand_labels/titles_2026-12-05.csv --out analysis/current/output/2026-12-05
```

`score` needs filled manual labels. Only the title labels (`titles_2026-12-05.csv`, 219 titles, seed 20261205) are committed, so the posting-label file named above does not exist in the repository until you create it from `posting_sheet.csv`.

## Structured posting YAML

```bash
python -m pytest -q _internal/test_extract.py
python _internal/raw_yaml.py build 2026-12-05
python _internal/raw_yaml.py check 2026-12-05
python _internal/extract_llm.py plan 2026-12-05
python _internal/extract_llm.py validate 2026-12-05 --check-manifest
python _internal/audit_v2.py 2026-12-05
```

`raw_yaml.py build` writes one YAML per title-screened record into `job-market/data_raw/<date>/`. `extract_llm.py run` fills `job-market/data_structured/<date>/` with schema version 2 records (the AI Engineering Field Guide layout), one model call per posting, and can be stopped and resumed. `audit_v2.py` writes the support audit. The model call needs a credential that is not in this repository; see [extraction.md](extraction.md).

## What goes to git

Scrape output that is not for git goes only to gitignored folders (Alexey, 2026-12-19: «untracked files shouldn't be pushed … use only gitignored folders»): the raw YAML in `job-market/data_raw/<date>/`, the extraction cache and `run-ledger.jsonl` in `job-market/data_structured/<date>/`, and `.local/`. Stage named paths, never `git add -A` or `git add .`. When a step writes a new folder, add it to `.gitignore` and to `NOT_FOR_GIT` in `job-market/scripts/test_output_is_ignored.py` first; CI fails on an unignored output folder and on any tracked file that matches an ignore rule.

## Historical trends

The historical study reads archived Built In pages from Common Crawl and the Wayback Machine, plus Hacker News "Who is hiring?" threads:

```bash
uv run --no-project --with beautifulsoup4 python -X utf8 trends/scripts/collect_cc_builtin.py
uv run --no-project --with beautifulsoup4 python -X utf8 trends/scripts/collect_wayback_builtin.py
uv run --no-project --with beautifulsoup4 python -X utf8 trends/scripts/collect_hn_hiring.py
uv run --no-project --with beautifulsoup4 python -X utf8 trends/scripts/clean_and_dedup.py
uv run --no-project --with beautifulsoup4 python -X utf8 trends/scripts/analyze_trends.py
uv run --no-project --with beautifulsoup4 python -X utf8 -m unittest discover -s trends/tests -v
```

The first three steps write raw archive records; the last two clean, deduplicate and compute the cohort tables in `trends/data/`. Keyword rules for the trend counts are in `trends/scripts/taxonomy.py`, title buckets in `trends/scripts/roles.py` and region matching in `trends/scripts/regions.py`.

## CI commands

The existing workflow `.github/workflows/ci.yml` runs these from the repository root:

```bash
pip install pytest -r job-market/requirements.txt
python -m py_compile job-market/scripts/*.py
(cd job-market/scripts && python -m pytest -q test_titles.py test_docs_no_robots_check.py test_output_is_ignored.py)
(cd job-market/scripts && python -c "import collect, field_guide_core.snapshot as s; assert collect.CONFIG.classify.__module__ == 'titles'; assert collect.snapshot is s; print(s.__file__)" && python collect.py listing --help)
```

## Documentation checks

```bash
python _internal/check_docs.py
```

The script checks relative Markdown links and anchors, verifies the archive checksum, and compares headline totals with the generated files.

## Prose checks

Reader prose is English and is checked with [stylint](https://github.com/alexeygrigorev/stylint) on the Hetzner host:

```bash
stylint --agents
uv run --no-project --python 3.12 --with $HOME/git/stylint[slop] stylint --slop --slop-threshold 0.35 README.md role job-market
```

Do not run it on `archive/`: that file is a preserved Russian source and is not edited or scored.

# Structured extraction

The collector writes one raw record per posting. This pipeline turns each record into a raw YAML file, then into a structured YAML file that an LLM fills from the description. The layout and the `job_id` key match the sibling [AI Engineering Field Guide](https://github.com/alexeygrigorev/ai-engineering-field-guide), so records join across guides by `job_id` and by date folder.

```
job-market/data/<date>/            collector output (CSV, JSONL, gzip)
  │
  ├─ raw_yaml.py                   mechanical, no model
  │   └─ job-market/data_raw/<date>/<job_id>_<company>_<title>.yaml   one per title-screened record
  │   └─ job-market/data_raw/<date>/manifest.json
  │
  └─ extract_llm.py                one model call per posting
      └─ job-market/data_structured/<date>/<same file name>
      └─ job-market/data_structured/<date>/manifest.json, run-ledger.jsonl
```

## Raw YAML

`python _internal/raw_yaml.py build 2026-12-05` writes 1,249 files, one for every title-screened record, including the 30 cross-posted copies. The generated descriptions stay in the local working copy. Git tracks the raw manifest. `check` rebuilds in memory and fails on any difference.

Each file keeps the source record and the text the model will read.

- Identity and source fields include `job_id` (a string), `title`, `company`, `source`, `url`, `scraped_date` and `fetched_at`.
- `role_class` and `title_rule` record the original title screen.
- `date_posted` and `valid_through` preserve the dates from Built In.
- `locations`, `remote`, `applicant_countries`, `work_type`, `industry`, `salary`
- Search provenance includes `search_cities`, `search_queries`, `in_city_location_match` and `location_overlap`.
- `dedup_group_size`, `is_primary` and `duplicate_of` identify postings collected more than once.
- `description`, converted from the HTML with the analysis loader's `html_to_text`, plus `description_html_sha256` and `description_chars`

The 1,157 search hits dropped by the title screen get no YAML. The raw manifest reconciles them: 2,406 distinct listing IDs are 1,249 kept plus 1,157 excluded, and `excluded_hits.csv` lists each excluded ID with its rule and link.

The raw manifest also separates two readings of the snapshot. All records are what Built In showed on the collection date. The subset whose `valid_through` date is on or after the collection date is the as-of coverage. The time of day is ignored.

## Structured YAML

A record has three blocks.

- `company` contains the name from the raw record and a short description of the company when the posting supplies one.
- `position` contains the fields extracted by the model.
- `meta` contains the source identifiers, dates and locations, plus `coverage` with the as-of date and status. It also retains the model, prompt hash, schema version, source text hash, extraction time, attempt count and any normalization notes.

`role_class` (the title screen) and `position.role_type` (read from the duties) are separate fields. Comparing them shows where the title and the work disagree.

The model fields follow the [taxonomy](data-engineering-taxonomy.md).

- `role_type` is one of `data_engineering`, `data_engineering_support`, `other` and `unclear`. `role_evidence` contains up to four excerpts.
- `family`, only for data engineering: `data_delivery`, `shared_data_platform`, `data_integration_and_migration`, `mixed` or `unspecified`; `support_activity`, only for support
- `primary_output`, `consumer`, and `tags` (each with an excerpt)
- `duties`, each as `action`, `object` and an excerpt
- Each skill has a name, one of 13 groups, and mentions. A mention carries a context, an excerpt and an alternative group when applicable. When a posting accepts Python or Scala, both options share a group.
- `seniority` records a stated level and its excerpt, or `unknown`.
- `experience` has an entry per years requirement, with the years, scope, subject, requirement context and excerpt.
- `education` records the degree, requirement context, whether equivalent experience qualifies, and an excerpt.
- `management` and `customer_facing` record what the text supports, and otherwise stay `unknown`.

Unstated values stay `null`, `unknown` or an empty list.

## Contract and validation

The schema checks the following before a record is written. [Schema](extract_schema.py) · [Prompt](extract_prompt.py)

- keys, enum values and cross-field rules agree. A lone option needs explicit alternative wording. Values for years appear in their excerpt.
- every excerpt is a literal, single-line piece of the title or description, at most 200 characters, with no e-mail, phone number or link
- no skill is listed twice

Before a posting goes to the provider, the exporter replaces e-mail addresses and phone numbers with `[email]` and `[phone]`. The structured record keeps short excerpts and paraphrased duties. A rejected reply goes back to the model with the error. After five failed replies the posting is marked as failed. Rate limits use a separate retry budget.

A stated seniority that neither the title nor its excerpt supports is reset to `unknown`. Skill spellings are mapped to one name, such as `Google Cloud Platform` to `GCP`. When the model reuses an alternative label across distinct requirements, the options are grouped by their evidence clauses. The record lists adjustments in `meta.normalization_notes`.

## Running it

```bash
python _internal/raw_yaml.py build 2026-12-05
python _internal/raw_yaml.py check 2026-12-05
python -m pytest -q _internal/test_extract.py
python _internal/extract_llm.py plan 2026-12-05                     # counts and stored state
python _internal/extract_llm.py run 2026-12-05 --ids 12138830 --out .local/smoke   # one real request into staging
python _internal/extract_llm.py run 2026-12-05 --workers 6 --numbered-evidence
python _internal/extract_llm.py validate 2026-12-05 --check-manifest
python _internal/structured_summary.py 2026-12-05
```

The extractor uses `glm-5.3-flash` through the Claude Code CLI with the Z.AI integration. Install `claude` on the machine that runs extraction. Set `ZAI_API_KEY` or pass a dotenv file with `--env-file`. Each call runs with an isolated configuration and tools disabled. The key is passed in the child process environment. [Z.AI integration for Claude Code](https://docs.z.ai/devpack/tool/claude)

`--numbered-evidence` lets the model point to numbered source excerpts. The extractor resolves each reference back to the posting before validation. The record carries a hash of the instructions for that response format. Both modes store literal excerpts in the same schema.

Extraction targets are the primary postings with a description of at least 200 characters (1,216 of 1,249). The 30 cross-posted copies and the 3 short descriptions are listed in the manifest with their reason.

The run can resume from its saved state.

- a stored file that validates against its raw record is skipped
- a file from another model or prompt is reported as stale and kept; `--redo-stale` replaces it
- validated replies are cached per posting, text and prompt, so deleting a record and rerunning costs no request
- writes go to a temporary file and are renamed, so a killed run leaves whole files or none
- `run-ledger.jsonl` appends every request outcome and every run start and end

Use the same prompt and schema for a complete release. Use `--out` for trial runs to keep them in a separate folder.

## Manifest

`job-market/data_structured/<date>/manifest.json` records the model, prompt hash, taxonomy hash, coverage, category counts, exclusions, and a hash of the structured files. Operational totals are computed from the local run ledger. The public verification rebuilds the data-derived fields and preserves the recorded operational totals.

The [audit notes](extraction-audit.md) describe the two sets of manual labels. Their comparisons, the role counts, skill counts and tag counts are generated from the saved records. The structured folder's `index.csv` maps each job ID to its role, family and YAML file.

`structured_summary.py` also writes the `de_*` tables in `analysis/current/output/<date>/` for the data engineering postings within their listed dates: responsibility keyword groups and title seniority (joined from the title-based analysis labels in `postings.jsonl.gz`), the level stated in the text, consumer groups matched on the `consumer` field, and every posting labeled intern, junior or mid. `llm_skill_contexts.csv` carries the same cohort split by the `streaming` and `ai_ml_data` tags. Run `analysis/current/run.py all` first, because the join reads its output.

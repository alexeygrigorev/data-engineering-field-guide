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

Schema version 2 mirrors the record of the [AI Engineering Field Guide](https://github.com/alexeygrigorev/ai-engineering-field-guide): the model returns one flat JSON object and `extract_schema.to_structured` turns it into the stored record, the same split as that guide's `final_structure.py`. Version 1 records (evidence excerpts on every field) are in the git history of `job-market/data_structured/`.

```yaml
company:
  name: Aker Systems
  stage: null                      # only when the posting states it
  focus: Ultra-secure, high performance, cloud-based data infrastructure for the enterprise
position:
  title: Lead Data Engineer (eDV)
  de_type:
    type: data_engineering         # data_engineering | data_engineering_support | other | unclear
    reasoning: The role codes, tests and documents data pipelines ...
  family: data_delivery            # only for data_engineering, else null
  tags: [ingestion_and_integration, streaming]
  responsibilities:                # every stated duty, cleaned, whole sentences
  - Code, test, and document new or modified data pipelines ...
  use_cases:                       # what the data work is for; empty when not stated
  - Secure batch and real-time data platform for a government client
  skills:                          # every skill the posting names, by category
    languages: [Python]
    data: [Data Modeling, Glue]
    databases: [NoSQL, RDS, Athena]
    cloud: [AWS, EC2, Lambda]
    ops: [Test Driven Development, Jenkins, Terraform]
    analytics: []
    ml_ai: []
    domains: []
    other: [Agile]
  skills_required:                 # same map, only standalone requirements
    languages: []
    data: [Data Modeling]
    ...
  seniority: lead
  years_experience: {min: null, max: null}
  is_customer_facing: false
  is_management: false
meta:
  job_id: '10002784'               # plus url, scraped_date, locations, date_posted, valid_through,
  coverage: {as_of: '2026-12-05', status: expired_before_as_of}   # remote, work_type, role_class, title_rule
  model: glm-5.3-flash via api.z.ai/api/anthropic
  prompt_sha: ...
  schema_version: 2
  text_sha256: ...                 # hash of the redacted text the model saw
  extracted_at: ...
```

The model fields follow the [taxonomy](data-engineering-taxonomy.md).

- `de_type` is one of `data_engineering`, `data_engineering_support`, `other` and `unclear`, with a short reasoning in the model's words. `role_class` in `meta` is the title screen; comparing the two shows where the title and the work disagree.
- `family`, only for data engineering: `data_delivery`, `shared_data_platform`, `integration_migration`, `mixed` or `unspecified`.
- `tags` is a plain list of the twelve duty tags.
- `responsibilities` lists every duty the posting states, in its own words, with no cap. `use_cases` says what the data work is for, as the posting states it, and stays empty when it does not.
- `skills` maps nine categories (`languages`, `data`, `databases`, `cloud`, `ops`, `analytics`, `ml_ai`, `domains`, `other`) to the skills named anywhere in the posting. `skills_required` is the same map limited to skills the posting requires on their own. A preferred skill, a skill used in a duty, and one accepted option ("Python or Scala", "a cloud such as AWS") are in `skills` only.
- `seniority` is a stated level or `unknown`; `years_experience` holds the main years requirement or nulls.
- `is_customer_facing` and `is_management` are true only when the posting says so.

Nothing is guessed: unstated values stay `null`, `unknown`, `false` or an empty list.

## Contract and validation

`extract_schema.validate_reply` checks every reply before a record is written. [Schema](extract_schema.py) · [Prompt](extract_prompt.py) · [Normalizer](normalize_extraction.py)

- keys, enum values and the family rule agree;
- every skill name occurs in the posting: as written, with case, punctuation, inflection, British spelling or up to three words in between ignored ("relational and NoSQL databases" supports `Relational Databases`), or through a known text form (`TEXT_FORMS`, for example "Google Cloud Platform" for `GCP`, "CI tools" for `CI/CD`);
- at least 60% of the content words of each responsibility, and 50% of each use case, occur in the posting, and no responsibility ends mid-sentence (on a comma, "and", "e.g." or an open parenthesis);
- `min_years` and `max_years` occur in a years phrase of the posting;
- no contact data in any field.

A rejected reply goes back to the model with the error. On the last two of five attempts, a skill, responsibility or use case the posting does not support, and a years value it does not state, are removed instead of failing the posting; the run ledger lists each removal. Removing an unsupported item never adds a guess. In the December 5 release run (1,119 requests for postings; the other 97 came from the sample run cache), 628 postings needed a second reply and 108 had items removed this way. A posting that still fails is marked as failed. Rate limits and server errors use a separate retry budget with backoff.

Before validation, `normalize_extraction.normalize_reply` makes deterministic fixes and lists them in the run ledger: skill spellings are mapped to one canonical name (`Google Cloud Platform` to `GCP`, `data modelling` to `Data Modeling`, plain lower-case phrases to title case), known skills are filed in their reviewed category whatever the model chose (`CATEGORY`: version 1 filed "Test Driven Development" as data quality; it is `ops`), duplicate skills are merged with the strongest requirement, and a seniority level that neither the title nor the text states is reset to `unknown`.

## Quality audit

Records no longer carry evidence quotes, so [audit_v2.py](audit_v2.py) checks them after each run and writes [audit-v2.md](audit-v2.md). It draws a random sample of 100 data engineering records within their listed dates (seed 20261214) and looks every skill name and responsibility up in the text the model saw. A skill must occur as described above; a responsibility counts as literal or near-literal when at least 80% of its content words occur; a cut-off sentence or a skill outside its reviewed category is flagged. The report gives the flagged rate and lists each flag and every skill outside the reviewed category map for reading.

## Running it

```bash
python _internal/raw_yaml.py build 2026-12-05
python _internal/raw_yaml.py check 2026-12-05
python -m pytest -q _internal/test_extract.py
python _internal/extract_llm.py plan 2026-12-05                     # counts and stored state
python _internal/extract_llm.py run 2026-12-05 --ids 12138830 --out .local/smoke --env-file .local/zai.env
python _internal/extract_llm.py run 2026-12-05 --workers 10 --no-thinking --env-file .local/zai.env
python _internal/extract_llm.py validate 2026-12-05 --check-manifest
python _internal/audit_v2.py 2026-12-05
python _internal/structured_summary.py 2026-12-05
```

The extractor calls `glm-5.3-flash` on the Z.AI Anthropic-compatible endpoint (`https://api.z.ai/api/anthropic`, the route version 1 reached through Claude Code) directly over HTTP, one request per posting, no tools. The December 5 release ran with `--no-thinking` (the model's reasoning step off) and 10 workers: about 23 postings a minute, 49 minutes for the 1,116 postings not already extracted by the 100-posting sample, with occasional HTTP 429 waits. With reasoning on, a call took 75 to 110 seconds and the Z.AI rate limits held a 12-worker run near two postings a minute; reasoning also found two prose duties more in one test posting, so the prompt now asks for duties written as prose. Set `ZAI_API_KEY` or pass a dotenv file with `--env-file`; `.local/` is git-ignored. The key travels only in the request header. `meta.model` records the model and the route.

Extraction targets are the primary postings with a description of at least 200 characters (1,216 of 1,249). The 30 cross-posted copies and the 3 short descriptions are listed in the manifest with their reason.

The run can resume from its saved state.

- a stored file that validates against its raw record is skipped; a version 1 file does not validate and is replaced
- a file from another model or prompt is reported as stale and kept; `--redo-stale` replaces it
- validated replies are cached per posting, text, model, prompt and schema version, so deleting a record and rerunning costs no request
- writes go to a temporary file and are renamed, so a killed run leaves whole files or none
- `run-ledger.jsonl` appends every request outcome, retry error and normalization note, and every run start and end

Use the same prompt and schema for a complete release. Use `--out` for trial runs to keep them in a separate folder.

## Manifest

`job-market/data_structured/<date>/manifest.json` records the model and route, prompt hash, taxonomy hash, coverage, category counts, exclusions, and a hash of the structured files. Operational totals are computed from the local run ledger. The public verification rebuilds the data-derived fields and preserves the recorded operational totals.

The [audit notes](extraction-audit.md) describe the two sets of manual labels. Their comparisons, the role counts, skill counts and tag counts are generated from the saved records. The structured folder's `index.csv` maps each job ID to its data engineering type, family and YAML file.

`structured_summary.py` also writes the `de_*` tables in `analysis/current/output/<date>/` for the data engineering postings within their listed dates: responsibility keyword groups and title seniority (joined from the title-based analysis labels in `postings.jsonl.gz`), the level stated in the text, consumer groups matched on the `use_cases` field, and every posting labeled intern, junior or mid. `llm_skill_contexts.csv` counts, per cohort, the postings that name each skill (`any`) and that require it on its own (`required`); the cohorts include the families and the `streaming` and `ai_ml_data` tags. Run `analysis/current/run.py all` first, because the join reads its output.

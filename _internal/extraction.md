# Structured extraction

The collector writes one raw record per posting. This pipeline turns each record into a raw YAML file, then into a structured YAML file that an LLM fills from the description. The layout and the `job_id` key match the sibling [AI Engineering Field Guide](https://github.com/alexeygrigorev/ai-engineering-field-guide), so records join across guides by `job_id` and by date folder.

```
job-market/data/<date>/            collector output (CSV, JSONL, gzip)
  │
  ├─ raw_yaml.py                   mechanical, no model
  │   └─ job-market/data_raw/<date>/<job_id>_<company>_<title>.yaml   one per title-screened record (generated, git-ignored)
  │   └─ job-market/data_raw/<date>/manifest.json
  │
  └─ extract_llm.py                one model call per posting
      └─ job-market/data_structured/<date>/<same file name>
      └─ job-market/data_structured/<date>/manifest.json, run-ledger.jsonl
```

## Raw YAML

The raw files hold the full posting text, so they are generated locally and not published. `job-market/data_raw/` is git-ignored; rebuild it from the committed collector files with the command below.

`python _internal/raw_yaml.py build 2026-12-05` writes 1,249 files, one for every title-screened record, including the 30 cross-posted copies. `check` rebuilds in memory and fails on any difference.

Each file keeps what the collector knew about the posting:

- identity and link: `job_id` (a string), `title`, `company`, `source`, `url`, `scraped_date`, `fetched_at`
- title screen: `role_class` and `title_rule`, a collection decision made from the title alone
- dates exactly as Built In served them: `date_posted` and `valid_through`
- `locations`, `remote`, `applicant_countries`, `work_type`, `industry`, `salary`
- search provenance: `search_cities`, `search_queries`, `in_city_location_match`, `location_overlap`
- dedup fields: `dedup_group_size`, `is_primary`, `duplicate_of`
- `description`, converted from the HTML with the analysis loader's `html_to_text`, plus `description_html_sha256` and `description_chars`

The 1,157 search hits dropped by the title screen get no YAML. The raw manifest reconciles them: 2,406 distinct listing IDs are 1,249 kept plus 1,157 excluded, and `excluded_hits.csv` lists each excluded ID with its rule and link.

The raw manifest also separates two readings of the snapshot. All records are what Built In showed on the collection date. The subset whose `valid_through` date is on or after the collection date is the as-of coverage. The time of day is ignored.

## Structured YAML

A record has three blocks.

- `company`: `name` from the raw record and a short `focus` from the text.
- `position`: the LLM fields, below.
- `meta`: deterministic fields copied from the raw record (`job_id`, `url`, `role_class`, `title_rule`, `date_posted`, `valid_through`, `locations`), the as-of `coverage` (`as_of` and `status`: `valid_on_as_of` or `expired_before_as_of`), and the stamp of the run: `model`, `prompt_sha`, `schema_version`, `text_sha256`, `extracted_at`, `attempts`, and `normalization_notes` when a deterministic fix applied.

`role_class` (the title screen) and `position.role_type` (read from the duties) are separate fields. Comparing them shows where the title and the work disagree.

The LLM fields follow the [taxonomy](data-engineering-taxonomy.md):

- `role_type`: `data_engineering`, `data_engineering_support`, `other` or `unclear`, with 1 to 4 `role_evidence` excerpts
- `family`, only for data engineering: `data_delivery`, `shared_data_platform`, `data_integration_and_migration`, `mixed` or `unspecified`; `support_activity`, only for support
- `primary_output`, `consumer`, and `tags` (each with an excerpt)
- `duties`, each as `action`, `object` and an excerpt
- `skills`: a name, one of 13 groups, and `mentions`. A mention has one `context` (`required`, `preferred`, `responsibility`, `team_stack` or `mentioned`), an excerpt and an `alternative_group`. Skills that the posting offers as options ("Python or Scala") share a label such as `alt1` within one context, so they are never counted as independently mandatory
- `seniority`: only a level the posting states, with the excerpt; otherwise `unknown`
- `experience`: one entry per years requirement, with `min_years`, `max_years`, `scope`, `subject`, `requirement` and an excerpt
- `education`: `degree`, `requirement`, `experience_accepted_instead` and an excerpt
- `management` and `customer_facing`: `unknown` unless the text gives evidence

Unstated values stay `null`, `unknown` or an empty list.

## Contract and validation

[extract_schema.py](extract_schema.py) is the contract; [extract_prompt.py](extract_prompt.py) is the prompt that encodes the taxonomy. A reply is accepted only when:

- the keys, enum values and cross-field rules hold (a family only for data engineering, an alternative group names two or more skills, years in the reply appear in their excerpt)
- every excerpt is a literal, single-line piece of the title or description, at most 200 characters, with no e-mail, phone number or link
- no skill is listed twice

Before a posting leaves for the provider, e-mail addresses and phone numbers in its text are replaced with `[email]` and `[phone]`. The structured record keeps only short excerpts and the model's own short phrases, not posting prose. A rejected reply goes back to the model with the error. After 5 attempts the posting is recorded as failed and no file is written. A rate limit (HTTP 429) waits and retries without using an attempt.

A stated seniority that neither the title nor its excerpt supports is reset to `unknown`, and skill spellings are mapped to one name (for example `Google Cloud Platform` to `GCP`). Both leave a note in `meta.normalization_notes`.

## Running it

```bash
python -m pytest -q _internal/test_extract.py                       # no network
python _internal/raw_yaml.py check 2026-12-05
python _internal/extract_llm.py plan 2026-12-05                     # counts and stored state
python _internal/extract_llm.py run 2026-12-05 --ids 12138830 --out .local/smoke   # one real request into staging
python _internal/extract_llm.py run 2026-12-05 --workers 6          # the full resumable run
python _internal/extract_llm.py validate 2026-12-05 --check-manifest
```

The provider is Z.ai's Coding Plan chat completions route with `glm-5.3-flash`, the route the Agentic guide's extractor uses. It is covered by an existing subscription, so a run makes no purchase. The key is read from `ZAI_API_KEY` or from the file named by `--env-file`, in memory only; nothing prints or logs it. The key sits on the Hetzner host, so a provider run happens there with `--env-file`. The reviewed full export is run by the operator, not by this code path's default; the prompt hash in the manifest identifies which prompt produced it.

Extraction targets are the primary postings with a description of at least 200 characters (1,216 of 1,249). The 30 cross-posted copies and the 3 short descriptions are listed in the manifest with their reason.

Resuming is safe at any point:

- a stored file that validates against its raw record is skipped
- a file from another model or prompt is reported as stale and kept; `--redo-stale` replaces it
- validated replies are cached per posting, text and prompt, so deleting a record and rerunning costs no request
- writes go to a temporary file and are renamed, so a killed run leaves whole files or none
- `run-ledger.jsonl` appends every request outcome and every run start and end

Do not change the prompt or the schema between a trial and the full run. Trials go to a staging folder with `--out`, never over `job-market/data_structured/`.

## Manifest

`job-market/data_structured/<date>/manifest.json` is computed from the files and the ledger, so its counts are the actual ones: model, endpoint, prompt hash, taxonomy file hash, targets, structured records, failures with the last error, postings set aside with their reason, the as-of coverage, distributions of every categorical field, request and token totals, and a hash over the file tree. `validate --check-manifest` fails when it differs from a rebuild.

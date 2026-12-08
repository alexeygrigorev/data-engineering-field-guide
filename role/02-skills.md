# Skills Employers Name

## Requirements in the Job Descriptions

I counted skills in the 408 data engineering ads with an end date on December 5, 2026 or later. Some skills are required on their own. If an ad asks for Python or Scala, each language goes in the options column. The full table includes skills employers prefer and tools they use on the job. [Skill counts](../analysis/current/output/2026-12-05/llm_skill_contexts.csv)

| Skill | Standalone requirement | Accepted option in a requirement |
|---|---:|---:|
| SQL | 279 (68%) | 10 |
| Python | 202 (50%) | 63 |
| Data Modeling | 157 (38%) | 1 |
| CI/CD | 127 (31%) | 1 |
| Git | 91 (22%) | 2 |
| Data Quality | 87 (21%) | 0 |
| ETL | 86 (21%) | 11 |
| dbt | 71 (17%) | 22 |
| AWS | 65 (16%) | 46 |
| Airflow | 36 (9%) | 35 |
| Apache Spark | 41 (10%) | 30 |
| Databricks | 42 (10%) | 42 |
| Snowflake | 37 (9%) | 50 |
| Google Cloud | 13 (3%) | 39 |
| Microsoft Azure | 33 (8%) | 40 |

SQL was a standalone requirement in 279 postings. Python was a standalone requirement in 202 and one accepted option in 63. The Huzzle ad gives a concrete example. It asks for SQL and accepts Python, Java or Scala for the programming requirement. [Huzzle](https://builtin.com/job/data-engineer/12126482)

In data delivery, 198 of 256 ads required SQL on its own and 54 required dbt. Of the 92 shared data platform ads, 37 required SQL on its own, 17 required Kubernetes and 16 required Terraform. [Counts by family](../analysis/current/output/2026-12-05/llm_skill_contexts.csv)

## Keyword Baseline

I counted the tools and practices that data engineering postings name. The postings come from Built In on December 5, 2026, for New York, London, Berlin and Amsterdam. The search returned 2,406 distinct posting IDs before title screening. After screening, 851 individual-contributor postings with readable text remained.

Two sets of postings appear on this page. The headline figures use the 324 postings whose listed end date was December 5 or later. The other 527 of the 851 had an end date in the past, though Built In still served them. A listed end date doesn't prove that an employer is still hiring. Figures for all 851 are marked as such.

The counts follow four rules:

- A posting counts when it names the tool, even as one of several alternatives
- Mandatory means the mention sits in a requirements section or has a "required" marker
- A mention with neither marker is unspecified, and I never move it into either group
- In the full snapshot, 82.3% of 8,178 tool mentions have a mandatory or preferred label

### Languages and Cloud

Within the 324 postings inside their listed dates:

- Data pipelines: named in 267 postings (82.4%), mandatory in 152 (46.9%)
- Python: 239 (73.8%), mandatory in 186 (57.4%)
- SQL: 230 (71.0%), mandatory in 186 (57.4%)
- AWS: 158 (48.8%), mandatory in 97 (29.9%)
- Microsoft Azure: 102 (31.5%), mandatory in 71 (21.9%)
- Google Cloud: 87 (26.9%), mandatory in 48 (14.8%)

In all 851 postings, Python appears in 75.4% and SQL in 68.4%. Java (13.3%) and Scala (9.4%) are named far less often.

### Processing and Orchestration

Within the same 324 postings:

- Apache Spark: 115 postings (35.5%), mandatory in 69 (21.3%)
- Databricks: 110 (34.0%), mandatory in 69 (21.3%)
- Airflow: 103 (31.8%), mandatory in 55 (17.0%)
- Snowflake: 96 (29.6%), mandatory in 51 (15.7%)
- dbt: 91 (28.1%), mandatory in 50 (15.4%)
- Kafka: 75 (23.1%), mandatory in 35 (10.8%)
- Terraform and other infrastructure as code: 86 (26.5%), mandatory in 43 (13.3%)

Job ads can offer several alternatives in the same requirement. A tool named as one option still counts, even if the employer would accept another.

### Practices

Postings spend as much space on how work is done as on the tools.

Within the 324 postings:

- Stakeholder collaboration: 246 postings (75.9%)
- Documentation and best practices: 233 (71.9%)
- Cloud, any provider: 226 (69.8%)
- Data quality: 189 (58.3%)
- Data modeling: 147 (45.4%), mandatory in 118 (36.4%)
- Testing: 128 (39.5%)
- Real-time and streaming: 121 (37.3%)

### AI in Data Engineering Postings

The broad "artificial intelligence" keyword group appears in 222 of 324 postings (68.5%) and is mandatory in 93 (28.7%). It covers many kinds of mention, from a company description to a duty. Narrower groups are smaller. AI agents appear in 70 postings (21.6%), LLMs in 48 (14.8%) and machine learning in 106 (32.7%).

The counts group AI mentions together. Flink asks for daily use of AI coding tools. At Questrade, the engineer also builds ways for AI agents to query platform data with the same permissions and audit logging as direct access. [Flink](https://jobs.smartrecruiters.com/Flink3/744000158245919) · [Questrade](https://job-boards.greenhouse.io/questrade/jobs/4529677009)

### Years of Experience

Of the 324 postings, 204 state a minimum number of years and 120 (37.0%) state none.

The split across all 324:

- 1 to 2 years: 47 postings (14.5%)
- 3 to 5 years: 99 (30.6%), or 48.5% of the 204 that state a number
- 6 to 8 years: 47 (14.5%)
- 9 or more years: 9 (2.8%)

The table is [experience_years_date_valid.csv](../analysis/current/output/2026-12-05/experience_years_date_valid.csv).

### Tables to Check

Each of these files has the denominator and a 95% interval for every row:

- [tools_date_valid.csv](../analysis/current/output/2026-12-05/tools_date_valid.csv) - every tool, practice and cloud platform for the 324 postings within their listed dates
- [tools.csv](../analysis/current/output/2026-12-05/tools.csv) - the same for all 851 postings
- [tools_by_seniority.csv](../analysis/current/output/2026-12-05/tools_by_seniority.csv) and [tools_by_city.csv](../analysis/current/output/2026-12-05/tools_by_city.csv) - splits by seniority and city
- [coverage.md](../analysis/current/output/2026-12-05/coverage.md) - the limits of the snapshot

Of the 851 postings, 67.2% were found by the New York search, 25.6% by London, 6.7% by Berlin and 4.0% by Amsterdam. A posting found in several cities counts in each, so pooled rates mostly reflect New York. Cells with fewer than 10 mentions are flagged `small_cell` in the CSV files, and I read those as a handful of postings.

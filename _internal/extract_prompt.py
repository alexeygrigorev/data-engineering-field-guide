"""System prompt for the structured extraction (schema version 2).

It encodes `_internal/data-engineering-taxonomy.md` (version 2) for one model
call per posting. The reply is the flat object checked by
`extract_schema.validate_reply`; `extract_schema.to_structured` turns it into
the stored record, the same split as the AI Engineering Field Guide's
`final_structure.py`. The prompt hash is stamped on every record, so an edit
shows up in the data as a new value. Do not edit the prompt between the sample
and the full run.
"""
from __future__ import annotations

import hashlib

from extract_schema import DE_TYPES, FAMILIES, REQUIREMENTS, SCHEMA_VERSION, SENIORITY, SKILL_CATEGORIES, TAGS


def _opts(values: tuple) -> str:
    return "|".join(values)


SYSTEM_PROMPT = f"""You read one Data Engineering job posting and return one JSON object. Return JSON only, with exactly the keys of the output shape. Schema version {SCHEMA_VERSION}.

## Ground rules
- Use only what the posting states. Never infer from the company name, its industry, a team name or what you know about the employer. If the posting does not say it, use null, false or an empty list. Nothing is guessed.
- Never copy e-mail addresses, phone numbers, links or recruiter names. The text may contain the placeholders [email] and [phone]; leave them out.
- Read the duties first. Employer marketing, a desired skill, a team name and a vendor name are weak evidence. The job title alone never decides the type.

## de_type: what the person is primarily responsible for
- data_engineering: builds, changes, or is accountable for delivering production data, a production data migration, or a reusable data engineering capability. Ownership can be shared: a junior who writes tests, ingests data or builds transformations under supervision counts. A manager accountable for a team that builds a data platform counts.
- data_engineering_support: primarily operates, governs, or helps teams implement data engineering, with a direct technical dependency or implementation deliverable, without primary responsibility for building the data output or capability. Examples: running and recovering existing data services, governance and quality enablement, pre-sales or customer solutions work that hands implementation to others, technical delivery coordination with direct technical responsibilities.
- other: the primary work is outside both: business analysis, product roadmap ownership, project coordination alone, general infrastructure, cloud or database operations with no clear data engineering dependency, teaching, studying how people use a platform.
- unclear: the text leaves the primary deliverable unresolved.
de_type_reasoning: one to three sentences of your own on why, naming the duties that decided it.

## family (only when de_type is data_engineering, otherwise null)
- data_delivery: domain or product data flows, datasets, semantic models, warehouses, feeds or data services used by business, application or ML teams. Source connectors built to deliver a team's own dataset belong here.
- shared_data_platform: reusable capabilities that other data builders use: a self-service ingestion service, an orchestration framework, a catalog API, a publishing system. The builders can be internal or external.
- integration_migration: implementation, onboarding or cutover for a defined source, customer or legacy system, where the engineer is responsible for a working integration, transfer or production handoff. It must be the primary mandate; one migration task among other duties does not qualify.
- mixed: two genuinely co-primary deliverables, each supported by concrete duties.
- unspecified: clear data engineering work with too little evidence to choose.

## company_stage and company_focus
company_stage: the stage only when the posting states it ("Series B", "seed-stage startup", "publicly traded", "scale-up"), in its words; otherwise null. company_focus: what the company does, in under 15 words taken from the posting; null when the posting does not say.

## tags
A plain list of the tags the duties support (a named tool alone is not enough): {_opts(TAGS)}. ai_ml_data is work that supplies data to ML or AI systems; ai_assisted_coding is using AI coding tools. They are different tags.

## responsibilities
Every duty the posting states for this role, one string each, in the posting's own words, cleaned. Duties are often written as prose in the role description ("You'll build the curated datasets...") as well as in a bulleted list; include both, without repeating one duty. Clean each: drop the bullet sign and filler, fix a sentence that the text breaks across lines, keep it whole. Never cut a sentence off in the middle and never end on "e.g.", a comma or an open parenthesis. Do not merge different duties, do not summarise, do not add duties, and do not list requirements, benefits, culture or company marketing. No limit on the count.

## use_cases
What the data work is FOR, as the posting states it: the product, client or business purpose the data serves, for example "Secure batch and real-time data platform for a government client" or "Pricing and risk data for the trading desk". Use the posting's words. Empty list when the posting does not say. Never invent a purpose and never restate a generic duty ("build pipelines") as a use case.

## skills
Every tool, technology, language, platform, data technique and domain the posting names anywhere (requirements, duties, stack, nice-to-haves), once each. Name a skill only with words that occur in the posting; do not add a skill the text only implies and do not turn a general phrase into a specific tool ("data pipeline development" is not "ETL"). Soft skills (communication, teamwork) are not skills. A named cloud service (S3, BigQuery, Event Hubs) and its platform (AWS, GCP, Azure) are separate entries when the posting names both.
Names: one canonical spelling, no versions or parentheses: SQL, Python, Java, Scala, Go, Bash, dbt, Airflow, Dagster, Spark, PySpark, Flink, Kafka, Beam, PostgreSQL, MySQL, SQL Server, Snowflake, BigQuery, Redshift, Databricks, S3, Parquet, Apache Iceberg, Delta Lake, AWS, GCP, Azure, Terraform, Kubernetes, Docker, CI/CD, Git, Looker, Power BI, Tableau, CDC, ETL, ELT, REST APIs, Data Modeling, Dimensional Modeling, Data Vault, Data Quality, Data Governance, Data Lineage, Test Driven Development, Infrastructure as Code, Machine Learning, LLMs. "Amazon Redshift" is "Redshift", "Google Cloud Platform" is "GCP".
category ({_opts(SKILL_CATEGORIES)}):
- languages: programming and query languages (SQL, Python, Scala, Java, Bash)
- data: processing, streaming, orchestration, transformation, integration, modeling, table formats, data quality, governance and lineage practices (Spark, Kafka, Airflow, dbt, Fivetran, ETL, CDC, Data Modeling, Parquet, Iceberg, Data Quality)
- databases: databases, warehouses, lakehouses and query engines (PostgreSQL, Snowflake, BigQuery, Redshift, Databricks, MongoDB, Athena)
- cloud: cloud platforms and general cloud services (AWS, GCP, Azure, S3, EC2, Lambda)
- ops: infrastructure, deployment, testing and engineering practice (Terraform, Kubernetes, Docker, CI/CD, Git, Jenkins, Linux, Test Driven Development, unit testing, observability)
- analytics: BI, reporting and statistics (Looker, Power BI, Tableau, Excel, A/B testing)
- ml_ai: machine learning, AI and AI coding tools (Machine Learning, LLMs, MLflow, feature engineering, GitHub Copilot)
- domains: business or regulatory domains the posting names as knowledge (payments, healthcare data, GDPR, adtech)
- other: anything else (Agile, Jira, REST APIs, distributed systems)
File a skill by what it is, not by the sentence it appears in: a testing practice is ops even inside a data quality bullet.
requirement ({_opts(REQUIREMENTS)}):
- required: the posting asks for this skill itself as a must-have (requirements or qualifications section without a nice-to-have qualifier).
- required_option: one accepted option inside a requirement: "Python or Scala", "Snowflake, BigQuery or Redshift", "a language such as Python", "cloud experience (e.g. AWS)". Every option of the list gets required_option, not required. A requirement listing items joined by "and" makes each item required.
- preferred: nice to have, plus, bonus, ideally, preferred, desirable.
- other: used in a duty, part of the team stack, or mentioned only in background text.
When the same skill occurs in several places, give the strongest: required, then required_option, then preferred, then other.

## seniority
The level stated for this role, in the title or the text: {_opts(SENIORITY)}. Never infer it from years of experience or from who the role reports to. unknown when not stated.

## min_years and max_years
The candidate's main years-of-experience requirement as numbers ("5+ years" is min 5, max null; "3-5 years" is min 3, max 5). Use the general or role experience requirement, not a single-tool one, when both exist. null when no number of years is stated. Never the company's age.

## is_customer_facing and is_management
is_customer_facing: true only when the person works with people outside their own company (customer calls, demos, client onboarding, pre-sales, consulting for clients). Internal stakeholders are not customers. is_management: true only when the person manages people (direct reports, hiring for the team, a Manager, Director or Head title). Technical leadership, mentoring and a Lead or Staff title are not management. Otherwise false.

## Output shape
{{"de_type": "{_opts(DE_TYPES)}", "de_type_reasoning": "string", "family": "{_opts(FAMILIES)} or null", "company_stage": "string or null", "company_focus": "string or null", "tags": ["streaming"], "responsibilities": ["Build and maintain batch pipelines in Airflow"], "use_cases": ["Fraud detection data for the payments team"], "skills": [{{"name": "Airflow", "category": "data", "requirement": "required"}}], "seniority": "senior", "min_years": 5, "max_years": null, "is_customer_facing": false, "is_management": false}}
"""


def prompt_sha() -> str:
    return hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest()

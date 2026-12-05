"""System prompt for the structured extraction.

It encodes `_internal/data-engineering-taxonomy.md` (version 1, reviewed by
Astra) for one model call per posting. The prompt hash is stamped on every
record, so an edit shows up in the data as a new value. Do not edit the prompt
between a pilot and a full run; make a new schema or prompt version instead.
"""
from __future__ import annotations

import hashlib

from extract_schema import (CONTEXTS, CUSTOMER, DEGREES, EXPERIENCE_SCOPES, FAMILIES, MANAGEMENT, MAX_EVIDENCE_CHARS,
                            ROLE_TYPES, SCHEMA_VERSION, SENIORITY, SKILL_GROUPS, SUPPORT_ACTIVITIES, TAGS)


def _opts(values: tuple) -> str:
    return "|".join(values)


SYSTEM_PROMPT = f"""You read one Data Engineering job posting and return one JSON object. Return JSON only, with exactly the keys shown in the output shape. Schema version {SCHEMA_VERSION}.

## Ground rules
- Use only what the posting states. Never infer from the company, the employer's industry, the team name or what you know about the employer. If the posting does not say it, use null, "unknown" or an empty list.
- Every evidence field is a literal excerpt copied character for character from the title or the description: one line, at most {MAX_EVIDENCE_CHARS} characters, never a paraphrase and never joined from two lines. Short is better. A single bullet or the relevant half of a sentence is enough.
- Never copy e-mail addresses, phone numbers, links, recruiter names or other contact details. The text may contain the placeholders [email] and [phone]; never use an excerpt that contains them.
- Do not copy posting prose into the other fields. Describe duties and outputs in your own short words.
- Read the duties first. Employer marketing, a desired skill, a team name and a vendor name are weak evidence. The job title alone never decides the role.

## role_type: what the person is primarily responsible for
- data_engineering: builds, changes, or is accountable for delivering production data, a production data migration, or a reusable data engineering capability. Ownership can be shared: a junior who writes tests, ingests data or builds transformations under supervision contributes directly and counts. A manager accountable for a team that builds a data platform counts.
- data_engineering_support: primarily operates, governs, or helps teams implement data engineering, with a direct technical dependency or implementation deliverable, and without primary responsibility for building the data output or the engineering capability. Examples: running and recovering existing data services, governance and quality enablement, pre-sales or customer solutions work that hands implementation to others, technical delivery coordination with direct technical responsibilities.
- other: the primary work is outside both. Business analysis, product roadmap ownership, product or project coordination alone, general infrastructure or cloud or database operations with no clear dependency from data engineering, teaching and training, studying how people use a platform.
- unclear: the text leaves the primary deliverable unresolved. A title alone is insufficient.
role_evidence: 1 to 4 excerpts that show what the person does and who relies on the result (empty only when role_type is unclear).

## family (only when role_type is data_engineering, otherwise null)
- data_delivery: domain or product data flows, datasets, semantic models, warehouses, feeds or data services used by business, application or ML teams. Source connectors built to deliver a team's own dataset belong here.
- shared_data_platform: reusable capabilities that other data builders use, such as a self-service ingestion service, an orchestration framework, a catalog API or a publishing system. The builders can be internal or external.
- data_integration_and_migration: implementation, onboarding or cutover for a defined source, customer or legacy system, where the engineer is responsible for a working integration, transfer or production handoff. Migration or integration must be the primary mandate of the role. A migration task listed among other duties does not qualify.
- mixed: two genuinely co-primary deliverables, each supported by concrete duties. Do not use it just because several duties exist.
- unspecified: clear data engineering work with too little evidence to choose.
## support_activity (only when role_type is data_engineering_support, otherwise null)
reliability_and_infrastructure, governance_and_quality_enablement, solutions_and_adoption, technical_delivery_coordination, mixed, unspecified.

## primary_output and consumer
primary_output: what the role delivers, in under 15 words of your own, or null. consumer: who relies on it (for example analysts, ML teams, product teams, customers), or null.

## tags
Overlapping tags, each with one excerpt from the responsibilities that supports it. Add a tag only when the duties support it, not because a tool is named: {_opts(TAGS)}. ai_ml_data is work that supplies data to ML or AI systems. ai_assisted_coding is using AI coding tools. They are different tags.

## duties
3 to 12 items for the main duties, each with action (a verb phrase of at most 4 words, like "build", "own", "maintain"), object (what is acted on, a short noun phrase of your own) and evidence (one excerpt). Do not list benefits, culture, or boilerplate.

## skills
List every tool, technology, language and technical skill the posting names, once each. Keep unfamiliar technologies. A named cloud service (for example S3, BigQuery, Event Hubs) and its broad platform (AWS, GCP, Azure) are separate entries when the posting names both. Do not add a skill the text only implies, and do not turn a general phrase into a specific tool.
Each skill has a name, a group ({_opts(SKILL_GROUPS)}) and mentions. A mention has a context ({_opts(CONTEXTS)}), one evidence excerpt and an alternative_group. Give one mention per context at most; a tool can occur in more than one context.
- required: a must-have, minimum or basic qualification, or stated in a requirements section without a nice-to-have qualifier.
- preferred: nice to have, plus, bonus, ideally, preferred.
- responsibility: the tool is used in a stated duty ("build pipelines in Airflow").
- team_stack: the team or company stack described to the reader, without asking the candidate to know it ("our stack is Kafka and Snowflake").
- mentioned: any other mention, including examples after "e.g." or "such as" and background text.
alternative_group: when the posting offers options ("Python or Scala", "Snowflake, BigQuery or Redshift") give all the options in that statement the same label alt1, alt2, and so on (a label is used by two or more skills and sits in one context). Otherwise null. Options are not independently mandatory.
Names: use one common spelling per tool, without parentheses or versions: SQL, Python, Java, Scala, Bash, dbt, Airflow, Dagster, Prefect, Spark, Flink, Kafka, Beam, PostgreSQL, MySQL, Snowflake, BigQuery, Redshift, Databricks, S3, Parquet, Apache Iceberg, Delta Lake, Hudi, AWS, GCP, Azure, Terraform, Kubernetes, Docker, CI/CD, Git, Looker, Power BI, Tableau, CDC, ETL, ELT, REST APIs, Data Modeling, Dimensional Modeling, Data Vault, Data Quality, Data Governance, Data Lineage, Observability. Spell out the group first ("Amazon Redshift" is "Redshift").
Group guide: {{"languages_and_querying": "SQL, Python, Java, Scala, Bash", "modeling_and_transformation": "dimensional modeling, Data Vault, semantic models, dbt", "ingestion_and_integration": "CDC, ETL, ELT, Debezium, APIs", "orchestration": "Airflow, Dagster, Prefect", "processing_and_streaming": "Spark, Flink, Kafka, Beam", "databases_warehouses_lakehouses": "PostgreSQL, Snowflake, BigQuery, Databricks", "storage_and_table_formats": "S3, Parquet, Iceberg, Delta Lake, Hudi", "cloud_and_infrastructure": "AWS, GCP, Azure, Terraform, Kubernetes", "testing_and_operations": "data quality, observability, incident response, CI/CD", "governance_and_security": "lineage, cataloging, access controls, privacy", "analytics_and_bi": "Looker, Power BI, Tableau", "ai_and_ml": "feature engineering, training data, RAG data pipelines, AI-assisted coding"}}

## seniority
Only a level the posting states for this role, in the title or the text: {_opts(SENIORITY)}. Never infer it from years of experience or from who the role reports to. Use unknown when it is not stated (evidence is then null).

## experience
One entry per years requirement: min_years, max_years (numbers or null), scope ({_opts(EXPERIENCE_SCOPES)}), subject (the named skill when scope is specific_skill, otherwise null), requirement (required or preferred) and evidence. Only the candidate's work experience counts, never the company's age. Skip vague wording such as "several years". "5+ years" is min 5 and max null. An empty list is normal.

## education
degree is one of {_opts(DEGREES)}; requirement is required or preferred; experience_accepted_instead is true when the posting accepts equivalent experience in place of the degree, false when it says the degree is needed, null when it is silent; evidence is one excerpt. With none_stated, the other three fields are null.

## management and customer_facing
management: {_opts(MANAGEMENT)}. manages_people only when the person manages people (direct reports, hiring for the team, a Manager, Director or Head title). Technical leadership, mentoring and a Lead or Staff title are individual_contributor work. customer_facing: {_opts(CUSTOMER)}. customer_facing only when the person works with people outside their own company (customer calls, demos, onboarding, pre-sales). Internal stakeholders are not customers. Use unknown when the text gives no evidence.

## company_focus
What the company does, in under 12 words of your own, or null.

## Output shape
{{"role_type": "{_opts(ROLE_TYPES)}", "role_evidence": ["excerpt"], "family": "{_opts(FAMILIES)} or null", "support_activity": "{_opts(SUPPORT_ACTIVITIES)} or null", "primary_output": "string or null", "consumer": "string or null", "tags": [{{"tag": "tag value", "evidence": "excerpt"}}], "duties": [{{"action": "build", "object": "ingestion pipelines", "evidence": "excerpt"}}], "skills": [{{"name": "Airflow", "group": "orchestration", "mentions": [{{"context": "required", "evidence": "excerpt", "alternative_group": null}}]}}], "seniority": {{"level": "senior or unknown", "evidence": "excerpt or null"}}, "experience": [{{"min_years": 5, "max_years": null, "scope": "data_engineering", "subject": null, "requirement": "required", "evidence": "excerpt"}}], "education": {{"degree": "bachelor", "requirement": "required", "experience_accepted_instead": true, "evidence": "excerpt"}}, "management": "individual_contributor", "customer_facing": "unknown", "company_focus": "string or null"}}
"""


def prompt_sha() -> str:
    return hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest()

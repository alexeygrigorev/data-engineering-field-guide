# Data Engineering Job Taxonomy, Version 1

I read the December 5, 2026 Built In descriptions across title groups and checked cases where the title and duties pointed in different directions. The review included data products, platform services, customer implementations, reliability, governance, streaming, AI-related data, and people management. Astra checked the proposal against additional postings before I froze the rules below.

The input snapshot has 1,249 fetched job IDs and 1,219 rows after duplicate removal. Its existing title-screen fields belong to collection. The LLM classification is a separate description-based field. Keep the two labels so disagreements can be inspected.

## Top-Level Role

| Value | Evidence in duties |
|---|---|
| `data_engineering` | Builds, changes, or is accountable for delivering production data, a production data migration, or a reusable data engineering capability. |
| `data_engineering_support` | Primarily operates, governs, or helps teams implement data engineering, with a direct technical dependency or implementation deliverable and without primary responsibility for building the data output or engineering capability. |
| `other` | The primary work is outside both scopes. Examples include business analysis, product roadmap ownership, general infrastructure and teaching. |
| `unclear` | Available text leaves the primary deliverable unresolved. A title alone is insufficient. |

Ownership can be shared. A junior writing tests, ingesting data or developing transformations under supervision contributes directly to engineering delivery. Treat employer marketing, a desired skill, a team name and a vendor name as weak evidence. First read what the person is expected to do and who relies on the result.

Keep management and customer-facing work as separate dimensions. A manager accountable for a team building a data platform can be data engineering. Coordination with direct technical responsibilities can be support. Product or project coordination alone belongs in other. Record management and customer-facing status as unknown when there is no evidence.

## Primary Family Within Data Engineering

| Value | Primary deliverable |
|---|---|
| `data_delivery` | Domain or product data flows, datasets, semantic models, warehouses, feeds, or data services used by business, application, or ML teams. |
| `shared_data_platform` | Reusable capabilities other data builders use, such as a self-service ingestion service, orchestration framework, catalog API, or publishing system. Builders can be internal or external. |
| `data_integration_and_migration` | Implementation, onboarding or cutover for a defined source, customer or legacy system. The engineer is responsible for a working integration, transfer, or production handoff. |
| `mixed` | Two genuinely co-primary deliverables, each supported by concrete duties. |
| `unspecified` | Clear data engineering work with insufficient evidence to select a family. |

Apply a primary family only to data engineering. A reusable ingestion product for data builders is shared platform. A bespoke connector and production onboarding for a customer is integration. Source connectors used to deliver a team's domain dataset are part of data delivery.

Within support, optional labels identify the main activity: `reliability_and_infrastructure`, `governance_and_quality_enablement`, `solutions_and_adoption`, `technical_delivery_coordination`, `mixed`, and `unspecified`. Generic cloud or database operations without a clear dependency from data engineering belong in other.

## Tags and Skills

Tags can overlap on one posting. Include them only where the responsibilities support them. The useful dimensions are ingestion and integration, modeling and metrics, warehousing and lakehouse, streaming, operational data serving, quality and reliability, governance and security, self-service platform work, migration, client implementation, and AI/ML data. AI-assisted coding is a different tag from work that supplies data to ML or AI systems.

Extract both tools and skills. Normalize aliases once per posting, retain meaningful vendor service names, and attach the contexts in which each mention appears.

| Skill group | Examples |
|---|---|
| Languages and querying | SQL, Python, Java, Scala, Bash |
| Data modeling and transformation | dimensional modeling, Data Vault, semantic models, dbt |
| Ingestion and integration | CDC, ETL, ELT, Debezium, APIs |
| Orchestration | Airflow, Dagster, Prefect |
| Processing and streaming | Spark, Flink, Kafka, Beam |
| Databases, warehouses and lakehouses | PostgreSQL, Snowflake, BigQuery, Databricks |
| Storage and table formats | S3, Parquet, Iceberg, Delta Lake, Hudi |
| Cloud and infrastructure | AWS, GCP, Azure, Terraform, Kubernetes |
| Testing and operations | data quality, observability, incident response, CI/CD |
| Governance and security | lineage, cataloging, access controls, privacy |
| Analytics and BI | Looker, Power BI, Tableau |
| AI and ML | feature engineering, training data, RAG data pipelines, AI-assisted coding |

Use `required`, `preferred`, `responsibility`, `team_stack`, or `mentioned` as evidence contexts. A tool can occur in more than one context. A requirement offering Python or Scala yields one alternative group, with two options. Do not count both as independently mandatory. Treat an explicitly named cloud service and a broad cloud platform as distinct when the posting names both. Keep unfamiliar technologies with explicit evidence.

For each record retain the source job ID, the actual role and family evidence, primary output and consumer when stated, and duties as action and object. Keep seniority and experience separate. Record years with their scope and any degree or experience alternative. Leave missing information empty or unknown. Short evidence spans should be locatable in the raw YAML. No employer contact details are needed in extracted evidence.

## Boundary Examples

- The junior at [Daintta](https://builtin.com/job/data-engineer-analyst/12138830) helps ingest and model data and tests the result. It is data delivery under supervision.
- [Machinify](https://builtin.com/job/staff-data-engineer-core-migrations/10017738) owns a production migration through go-live. It is data integration and migration.
- [Spotify](https://builtin.com/job/backend-engineer-ii-data-platform/11402070) builds catalog and lineage services data teams use to publish and find datasets. It is shared data platform.
- [N26](https://builtin.com/job/site-reliability-engineer-data-platform/12184057) is a reliability and infrastructure case. The duties center on storage operations and provisioning for product teams.
- The [customer data engineer](https://builtin.com/job/customer-data-engineer-pre-sales/12130509) hands mappings to implementation. This is solutions and adoption support.
- [Wise](https://builtin.com/job/lead-analyst-ic3-data-platform/12602768) uses analysis to study how people work with its platform. The platform is the subject of analysis and the role belongs in other.
- The [streaming and metrics role](https://builtin.com/job/senior-data-engineer/12003980) delivers Event Hubs ingestion and curated semantic metrics. Streaming is a tag on data delivery.
- The [ML data delivery role](https://builtin.com/job/machine-learning-data-engineer-llm-generative-ai/11830387) delivers data for fine-tuning, evaluation and retrieval. AI/ML data is a tag on data delivery.

## Audit

Astra’s purposive examples are in [taxonomy-diagnostic.csv](taxonomy-diagnostic.csv). Keep them separate from a stratified holdout. For tuning and verification, freeze IDs by duplicate cluster before changing prompts. Compare description labels against independently read clauses on those same IDs. Report counts for unclear and mixed cases, disagreements across classes, and the denominator for each measured result. Separately report visible postings and the group within the dates listed on Built In. Title labels and regex skill counts are useful comparison baselines.

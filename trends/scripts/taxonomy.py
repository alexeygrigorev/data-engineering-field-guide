"""Data Engineering skills, tools, and AI/agentic mention taxonomy.

Deterministic regex patterns with strict word boundaries to minimize false positives.
Designed to coordinate with Data Engineering current-analysis categories while remaining
reproducible and auditable across historical archives.
"""
from __future__ import annotations

import re

# (term_id, display_name, category, regex_pattern)
TAXONOMY: list[tuple[str, str, str, str]] = [
    # Languages
    ("python", "Python", "language", r"\bpython\b"),
    ("sql", "SQL", "language", r"\bsql\b"),
    ("scala", "Scala", "language", r"\bscala\b"),
    ("java", "Java", "language", r"\bjava\b(?!\s*script)"),
    ("golang", "Go", "language", r"\b(?:golang|go\s+(?:programming|language|services|backend))\b|(?<=[\s,/(])Go(?=[,\s/)])"),
    ("rust", "Rust", "language", r"\brust\b"),
    # Warehouses & Lakehouses
    ("snowflake", "Snowflake", "warehouse_lakehouse", r"\bsnowflake\b"),
    ("databricks", "Databricks", "warehouse_lakehouse", r"\bdatabricks\b"),
    ("bigquery", "BigQuery", "warehouse_lakehouse", r"\bbig\s*query\b"),
    ("redshift", "Redshift", "warehouse_lakehouse", r"\bredshift\b"),
    ("clickhouse", "ClickHouse", "warehouse_lakehouse", r"\bclickhouse\b"),
    ("duckdb", "DuckDB", "warehouse_lakehouse", r"\bduckdb\b"),
    ("microsoft_fabric", "Microsoft Fabric", "warehouse_lakehouse", r"\b(?:microsoft|ms)\s+fabric\b"),
    # Table Formats & Lakehouse Storage
    ("iceberg", "Apache Iceberg", "table_format", r"\b(?:apache\s+)?iceberg\b"),
    ("delta_lake", "Delta Lake", "table_format", r"\bdelta\s+lake\b"),
    ("hudi", "Apache Hudi", "table_format", r"\b(?:apache\s+)?hudi\b"),
    ("parquet", "Parquet", "table_format", r"\bparquet\b"),
    # Transformation & Modeling
    ("dbt", "dbt", "transformation", r"\bdbt\b"),
    ("data_modeling", "Data Modeling", "transformation", r"\bdata\s+model(?:ing|ling)\b|\bdimensional\s+model(?:ing|ling)\b|\bstar\s+schema\b"),
    # Orchestration
    ("airflow", "Apache Airflow", "orchestration", r"\b(?:apache\s+)?airflow\b"),
    ("dagster", "Dagster", "orchestration", r"\bdagster\b"),
    ("prefect", "Prefect", "orchestration", r"\bprefect\b"),
    # Processing & Streaming
    ("spark", "Apache Spark / PySpark", "processing_streaming", r"\b(?:apache\s+)?(?:py)?spark\b"),
    ("kafka", "Apache Kafka", "processing_streaming", r"\b(?:apache\s+)?kafka\b|\bconfluent\b"),
    ("flink", "Apache Flink", "processing_streaming", r"\b(?:apache\s+)?flink\b"),
    ("trino_presto", "Trino / Presto", "processing_streaming", r"\b(?:trino|presto(?:db)?)\b"),
    ("cdc_debezium", "CDC / Debezium", "processing_streaming", r"\bdebezium\b|\bchange\s+data\s+capture\b|\bcdc\b"),
    ("polars", "Polars", "processing_streaming", r"\bpolars\b"),
    # Ingestion / ELT
    ("fivetran", "Fivetran", "ingestion", r"\bfivetran\b"),
    ("airbyte", "Airbyte", "ingestion", r"\bairbyte\b"),
    ("aws_glue", "AWS Glue", "ingestion", r"\b(?:aws\s+)?glue\b"),
    # Cloud Platforms
    ("aws", "AWS", "cloud", r"\b(?:aws|amazon\s+web\s+services)\b"),
    ("gcp", "GCP", "cloud", r"\b(?:gcp|google\s+cloud(?:\s+platform)?)\b"),
    ("azure", "Azure", "cloud", r"\b(?:microsoft\s+)?azure\b"),
    # Infrastructure, DevOps & Governance
    ("kubernetes", "Kubernetes", "infra_devops", r"\b(?:kubernetes|k8s)\b"),
    ("docker", "Docker", "infra_devops", r"\bdocker\b"),
    ("terraform", "Terraform", "infra_devops", r"\bterraform\b"),
    ("cicd", "CI/CD", "infra_devops", r"\bci\s*/\s*cd\b|\bcontinuous\s+integration\b|\bgithub\s+actions\b"),
    ("data_quality", "Data Quality / Testing", "governance", r"\bdata\s+quality\b|\bgreat\s+expectations\b|\bsoda\s+(?:core|cloud)\b|\bmonte\s+carlo\b"),
    ("data_governance", "Data Governance / Catalog", "governance", r"\bdata\s+governance\b|\bunity\s+catalog\b|\bdata\s+catalog\b|\bcollibra\b|\bpurview\b|\bdatahub\b|\bopenmetadata\b"),
    ("data_contracts", "Data Contracts", "governance", r"\bdata\s+contract(?:s)?\b"),
    # AI / LLM / Agentic signals in Data Engineering
    ("ai_ml_any", "Any AI / ML mention", "ai_signal", r"\b(?:artificial\s+intelligence|machine\s+learning|generative\s+ai|gen\s*ai|llm|llms|large\s+language\s+model|ai\s*/\s*ml|ml\s*/\s*ai|\bai\b)\b"),
    ("llm_genai", "LLM / GenAI", "ai_signal", r"\b(?:llm|llms|large\s+language\s+models?|gen\s*ai|generative\s+ai)\b"),
    ("rag_vector", "RAG / Vector DB", "ai_signal", r"\b(?:retrieval[\s\-]+augmented|\brag\b|vector\s+(?:database|db|store|search)|pinecone|weaviate|qdrant|pgvector)\b"),
    ("agentic_ai", "AI Agents / Agentic", "ai_signal", r"\b(?:ai\s+agents?|agentic(?:\s+(?:ai|workflows?|systems?|pipelines?))?|multi[\s\-]?agent|mcp|model\s+context\s+protocol)\b"),
    ("ai_dev_tools", "AI Coding Tools", "ai_signal", r"\b(?:claude\s+code|cursor\s+(?:ai|ide)?|github\s+copilot|copilot|windsurf|codex|ai[\s\-]+assisted\s+(?:coding|development)|ai\s+coding\s+(?:tools?|assistants?))\b"),
]

_COMPILED: list[tuple[str, str, str, re.Pattern[str]]] = [
    (
        tid,
        label,
        cat,
        re.compile(pat, 0 if tid == "golang" else re.I),
    )
    for tid, label, cat, pat in TAXONOMY
]


def extract_terms(title: str, description: str) -> list[str]:
    """Return sorted list of matching taxonomy term_ids for a job posting."""
    text = f"{title or ''}\n{description or ''}"
    hits: list[str] = []
    for tid, _label, _cat, rx in _COMPILED:
        if rx.search(text):
            hits.append(tid)
    return hits


def taxonomy_meta() -> dict[str, dict[str, str]]:
    return {
        tid: {"id": tid, "label": label, "category": cat}
        for tid, label, cat, _pat in TAXONOMY
    }

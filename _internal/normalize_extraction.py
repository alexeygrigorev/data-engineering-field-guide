"""Deterministic clean-up of a model reply before validation (schema version 2).

* drop keys outside the contract;
* map skill spellings to one canonical name per skill (`ALIASES`);
* file known skills in their category (`CATEGORY`), whatever the model chose.
  Known v1 error: "Test Driven Development" filed as data quality; it is an
  engineering practice and belongs in `ops`;
* merge duplicate skill entries, keeping the strongest requirement;
* reset a seniority level that neither the title nor the text states.

Every change is returned as a note; the notes go to the run ledger.
"""
from __future__ import annotations

import re

from extract_schema import REPLY_KEYS, REQUIREMENTS, SKILL_CATEGORIES, TAGS

ALIASES = {
    # cloud platforms
    "google cloud platform": "GCP", "google cloud": "GCP", "google cloud platform (gcp)": "GCP", "gcp": "GCP",
    "amazon web services": "AWS", "amazon web services (aws)": "AWS", "aws": "AWS",
    "microsoft azure": "Azure", "azure": "Azure", "azure cloud": "Azure",
    # services and stores
    "amazon s3": "S3", "aws s3": "S3", "amazon redshift": "Redshift", "aws redshift": "Redshift",
    "google bigquery": "BigQuery", "gcp bigquery": "BigQuery", "aws glue": "Glue", "aws lambda": "Lambda",
    "amazon athena": "Athena", "aws athena": "Athena", "amazon ec2": "EC2", "aws ec2": "EC2",
    "amazon rds": "RDS", "aws rds": "RDS", "amazon kinesis": "Kinesis", "aws kinesis": "Kinesis",
    "amazon emr": "EMR", "aws emr": "EMR", "amazon dynamodb": "DynamoDB", "aws dynamodb": "DynamoDB",
    "azure data factory (adf)": "Azure Data Factory", "adf": "Azure Data Factory",
    "postgres": "PostgreSQL", "postgresql": "PostgreSQL", "mssql": "SQL Server", "microsoft sql server": "SQL Server",
    "ms sql server": "SQL Server", "ms sql": "SQL Server", "mongodb": "MongoDB", "mongo": "MongoDB",
    "snowflake": "Snowflake", "databricks": "Databricks", "nosql databases": "NoSQL", "nosql": "NoSQL",
    "iceberg": "Apache Iceberg", "apache iceberg": "Apache Iceberg", "delta lake": "Delta Lake",
    "elasticsearch": "Elasticsearch", "elastic search": "Elasticsearch", "opensearch": "OpenSearch",
    # processing and orchestration
    "apache spark": "Spark", "spark": "Spark", "apache kafka": "Kafka", "kafka": "Kafka",
    "apache airflow": "Airflow", "airflow": "Airflow", "apache flink": "Flink", "apache beam": "Beam",
    "dbt core": "dbt", "dbt cloud": "dbt", "dbt (data build tool)": "dbt", "data build tool": "dbt", "dbt": "dbt",
    "pyspark": "PySpark", "spark sql": "Spark SQL", "sparksql": "Spark SQL",
    "etl pipelines": "ETL", "etl processes": "ETL", "elt pipelines": "ELT",
    "change data capture": "CDC", "change data capture (cdc)": "CDC",
    "data modelling": "Data Modeling", "data modeling": "Data Modeling",
    "dimensional modelling": "Dimensional Modeling", "dimensional modeling": "Dimensional Modeling",
    "data warehouse": "Data Warehousing", "data warehousing": "Data Warehousing", "data warehouses": "Data Warehousing",
    "data lake": "Data Lakes", "data lakes": "Data Lakes", "datalake": "Data Lakes", "big query": "BigQuery",
    "lineage": "Data Lineage", "data lineage": "Data Lineage", "semantic layers": "Semantic Layer",
    "data visualisation": "Data Visualization", "data visualization": "Data Visualization",
    # ops
    "k8s": "Kubernetes", "kubernetes": "Kubernetes", "docker": "Docker", "terraform": "Terraform",
    "ci/cd pipelines": "CI/CD", "ci/cd": "CI/CD", "ci cd": "CI/CD", "continuous integration": "CI/CD",
    "test-driven development": "Test Driven Development", "test driven development": "Test Driven Development",
    "tdd": "Test Driven Development", "test driven development (tdd)": "Test Driven Development",
    "infrastructure as code": "Infrastructure as Code", "infrastructure-as-code": "Infrastructure as Code",
    "iac": "Infrastructure as Code", "infrastructure as code (iac)": "Infrastructure as Code",
    "github actions": "GitHub Actions", "git": "Git",
    # languages and APIs
    "rest api": "REST APIs", "rest apis": "REST APIs", "restful apis": "REST APIs", "restful api": "REST APIs",
    "python": "Python", "sql": "SQL", "java": "Java", "scala": "Scala", "golang": "Go", "go": "Go",
    "bash scripting": "Bash", "bash": "Bash", "t-sql": "T-SQL", "tsql": "T-SQL", "javascript": "JavaScript",
    "typescript": "TypeScript",
    # analytics and AI
    "power bi": "Power BI", "powerbi": "Power BI", "microsoft power bi": "Power BI", "tableau": "Tableau",
    "looker": "Looker", "machine learning": "Machine Learning", "ml": "Machine Learning",
    "a/b testing": "A/B Testing", "ab testing": "A/B Testing",
    "large language models": "LLMs", "llm": "LLMs", "llms": "LLMs", "large language models (llms)": "LLMs",
    "generative ai": "Generative AI", "genai": "Generative AI", "gen ai": "Generative AI",
}

# Canonical name -> category. Overrides the model for these skills.
CATEGORY = {
    **{n: "languages" for n in ("SQL", "Python", "Java", "Scala", "Go", "Bash", "R", "T-SQL", "JavaScript",
                                "TypeScript", "C#", "C++", "Rust", "Kotlin", "PL/SQL", "Spark SQL")},
    **{n: "data" for n in ("Spark", "PySpark", "Kafka", "Airflow", "Flink", "Beam", "dbt", "Dagster", "Prefect",
                           "ETL", "ELT", "CDC", "Data Modeling", "Dimensional Modeling", "Data Vault", "Data Quality",
                           "Data Governance", "Data Lineage", "Parquet", "Avro", "Apache Iceberg", "Delta Lake",
                           "Hudi", "Fivetran", "Airbyte", "Debezium", "Glue", "Azure Data Factory", "Kinesis", "EMR",
                           "Data Pipelines", "Data Warehousing", "Data Lakes", "Lakehouse", "Streaming",
                           "Data Catalog", "Hadoop", "Hive", "Pandas", "Informatica", "SSIS", "Talend", "Pub/Sub",
                           "Dataflow", "Event Hubs", "Unity Catalog", "Great Expectations", "Batch Processing")},
    **{n: "databases" for n in ("PostgreSQL", "MySQL", "SQL Server", "Oracle", "Snowflake", "BigQuery", "Redshift",
                                "Databricks", "MongoDB", "Cassandra", "DynamoDB", "Elasticsearch", "OpenSearch",
                                "Redis", "NoSQL", "Athena", "RDS", "ClickHouse", "Synapse", "Azure Synapse",
                                "Trino", "Presto", "Neo4j", "Cosmos DB", "Teradata", "DuckDB", "Microsoft Fabric",
                                "Relational Databases")},
    **{n: "cloud" for n in ("AWS", "GCP", "Azure", "S3", "EC2", "Lambda", "Azure Data Lake Storage", "ADLS",
                            "Google Cloud Storage", "Cloud Functions", "IAM", "ECS", "EKS", "SQS", "SNS")},
    **{n: "ops" for n in ("Terraform", "Kubernetes", "Docker", "CI/CD", "Git", "GitHub Actions", "Jenkins",
                          "Ansible", "Packer", "Linux", "Windows", "Test Driven Development", "Infrastructure as Code",
                          "Observability", "Monitoring", "Unit Testing", "DevOps", "DataOps", "GitLab CI",
                          "CloudFormation", "Helm", "Datadog", "Grafana", "Prometheus", "Drone", "Testing")},
    **{n: "analytics" for n in ("Looker", "Power BI", "Tableau", "Excel", "LookML", "Qlik", "Superset",
                                "Metabase", "Statistics", "A/B Testing", "DAX")},
    **{n: "ml_ai" for n in ("Machine Learning", "LLMs", "Generative AI", "MLflow", "Feature Engineering",
                            "RAG", "Vector Databases", "PyTorch", "TensorFlow", "scikit-learn", "MLOps",
                            "AI Coding Assistants", "GitHub Copilot", "Cursor", "Claude Code", "AI")},
    **{n: "other" for n in ("Agile", "Scrum", "Jira", "REST APIs", "APIs", "Distributed Systems", "VS Code",
                            "Salesforce", "SharePoint", "Django", "FastAPI", "Flask", "React")},
    # reviewed after the version 2 sample audit
    **{n: "ops" for n in ("RBAC", "GitHub", "GitLab", "Bicep", "Incident Response", "On-call", "SDLC")},
    **{n: "cloud" for n in ("Entra ID", "Key Vault", "Managed Identities", "Secrets Manager", "GKE", "AWS Batch")},
    **{n: "data" for n in ("Data Masking", "Encryption", "Access Controls", "Data Security", "Segment", "Snowplow",
                           "Dataproc", "AWS MWAA", "Semantic Layer", "Medallion Architecture", "Snowpark")},
    **{n: "analytics" for n in ("Amplitude", "Mixpanel", "Power Query", "Dashboards", "Business Intelligence",
                                "Direct Lake", "Data Visualization")},
    **{n: "databases" for n in ("OneLake", "Azure SQL")},
    **{n: "ops" for n in ("Splunk", "OpenTelemetry", "Azure DevOps", "HA/DR", "Version Control", "Automated Testing",
                          "Integration Testing", "Code Review")},
    **{n: "data" for n in ("Monte Carlo", "pandas", "Polars", "Reverse ETL", "Lake Formation", "Data Encryption",
                           "Data Classification", "Data Minimization", "Lakehouse Architecture", "Point-in-time Data",
                           "Big Data Engineering", "Enterprise Data Architecture", "OpenMetadata", "Data Contracts",
                           "Collibra", "Alation", "Microsoft Purview", "Cloud Composer", "Dataform", "Coalesce",
                           "Hightouch", "Census", "Stitch", "JSON", "XML", "CSV", "dlt")},
    **{n: "analytics" for n in ("Streamlit", "Data Analysis", "QuickSight", "Sigma", "Omni", "Google Analytics",
                                "Reporting", "Forecasting")},
    **{n: "ml_ai" for n in ("MCP", "Snowflake Cortex", "Azure OpenAI", "Claude", "Prompt Engineering", "Vector Search",
                            "Embeddings", "LangChain", "LangGraph", "Vertex AI", "Amazon Bedrock")},
    **{n: "cloud" for n in ("Aurora", "Step Functions", "Cloud Run", "Azure Functions")},
    **{n: "other" for n in ("HubSpot", "NetSuite", "Marketo", "Salesforce CRM", "Salesforce Marketing Cloud", "Stripe",
                            "CrowdStrike", "SentinelOne", "Okta", "Microsoft Sentinel", "Google SecOps", "Jupyter",
                            "Jupyter Notebook", "GraphQL", "German", "English", "SAP", "Workday", "ServiceNow",
                            "Confluence", "Power Automate")},
    # reviewed after the full version 2 run (audit-v2.md list of unreviewed skills)
    **{n: "languages" for n in ("SAS", "PowerShell", "KQL")},
    **{n: "ops" for n in ("Access Controls", "ABAC", "FinOps", "Cloud Cost Optimization", "pytest", "Kibana")},
    **{n: "data" for n in ("Time-series", "Entity Resolution", "Big Data", "Distributed Data Processing",
                           "Logstash", "Kimball", "Data Mesh", "Redpanda", "RudderStack", "Pulsar", "NiFi", "Hadoop")},
    **{n: "analytics" for n in ("Cube", "Hex", "Domo", "Lightdash", "SSRS")},
    **{n: "ml_ai" for n in ("Recommendation Systems", "SageMaker", "FAISS", "Gemini", "Codex")},
    **{n: "databases" for n in ("Milvus", "Pinecone", "Qdrant", "Weaviate", "pgvector", "LanceDB", "Bigtable",
                                "Spanner", "AlloyDB", "DB2", "Starburst")},
}
ALIASES.update({
    "jira": "Jira", "agile/scrum": "Agile", "role-based access": "RBAC", "role-based access control": "RBAC",
    "role based access control (rbac)": "RBAC", "polars": "Polars", "openmetadata": "OpenMetadata",
    "reverse etl": "Reverse ETL", "reverse-etl": "Reverse ETL", "quicksight": "QuickSight", "c#.net": "C#",
    "c#/.net": "C#", "transact-sql": "T-SQL", "cloud dataflow": "Dataflow", "google cloud dataflow": "Dataflow",
    "google dataflow": "Dataflow", "azure key vault": "Key Vault", "microsoft entra id": "Entra ID",
    "managed identity": "Managed Identities", "aws aurora": "Aurora", "amazon aurora": "Aurora",
    "version control systems": "Version Control", "version control": "Version Control",
    "model context protocol (mcp)": "MCP", "model context protocol": "MCP", "aws bedrock": "Amazon Bedrock",
    "bedrock": "Amazon Bedrock", "microsoft fabric": "Microsoft Fabric", "fabric": "Microsoft Fabric",
    "apache hadoop": "Hadoop", "apache nifi": "NiFi", "nifi": "NiFi", "pandas": "pandas",
    "pytest": "pytest", "azure event hubs": "Event Hubs", "azure adls gen 2": "ADLS", "adls gen2": "ADLS",
    "anthropic claude": "Claude", "pgvector": "pgvector", "access control": "Access Controls",
})

_LEVEL_WORDS = {"intern": r"intern|apprentice|working student|werkstudent", "junior": r"\bjuniors?\b|\bjr\b|entry[- ]level|graduate",
                "mid": r"\bmid(?:dle)?[ -]?(?:level)?\b|\bintermediate\b", "senior": r"\bseniors?\b|\bsr\b",
                "staff": r"\bstaff\b", "principal": r"\bprincipal\b", "lead": r"\blead\b",
                "manager": r"\bmanager\b|\bmanaging\b|\bhead of\b", "director": r"\bdirector\b|\bvp\b|\bvice president\b"}
_RANK = {r: i for i, r in enumerate(REQUIREMENTS)}


# lower-case product names that keep their spelling
LOWERCASE_NAMES = {"dbt", "pandas", "numpy", "scikit-learn", "polars", "pytest", "uv", "kubectl", "dlt", "boto3",
                   "pyarrow", "duckdb", "pgvector", "jq", "cron", "awk", "sed", "vim", "pip", "conda", "terraform"}
SMALL_WORDS = {"and", "or", "of", "for", "to", "in", "on", "as", "with", "the", "a", "an", "via"}
US_SPELLING = ((re.compile(r"isation"), "ization"), (re.compile(r"Isation"), "Ization"),
               (re.compile(r"(?<=[aeiou])lling"), "ling"), (re.compile(r"(?<=[aeiou])lled(?![a-z])"), "led"))


def canonical(name: str) -> str:
    """One spelling per skill: the alias table, else US spelling and title case for plain lower-case phrases."""
    name = " ".join(name.split())
    if name.casefold() in ALIASES:
        return ALIASES[name.casefold()]
    for pattern, replacement in US_SPELLING:
        name = pattern.sub(replacement, name)
    if " " in name and name[1:] == name[1:].lower() or name == name.lower() and name not in LOWERCASE_NAMES:
        name = " ".join(w if w in SMALL_WORDS and i else w[:1].upper() + w[1:] for i, w in enumerate(name.split(" ")))
    return ALIASES.get(name.casefold(), name)


def normalize_reply(reply, title: str, description: str):
    """Return (reply, notes). Leaves anything it does not recognise for the validator to reject."""
    if not isinstance(reply, dict):
        return reply, []
    notes = []
    extra = set(reply) - REPLY_KEYS
    if extra:
        reply = {k: v for k, v in reply.items() if k in REPLY_KEYS}
        notes.append(f"discarded fields outside the schema: {sorted(extra)}")
    if isinstance(reply.get("tags"), list):
        kept = [t for t in dict.fromkeys(reply["tags"]) if t in TAGS]
        if len(kept) != len(reply["tags"]):
            notes.append("dropped unknown or repeated tags")
        reply["tags"] = kept
    for key in ("responsibilities", "use_cases"):
        if isinstance(reply.get(key), list):
            reply[key] = [" ".join(x.split()).rstrip(" ;,") for x in reply[key] if isinstance(x, str) and x.strip()]
    skills = reply.get("skills")
    if isinstance(skills, list) and all(isinstance(s, dict) and isinstance(s.get("name"), str) for s in skills):
        merged: dict[str, dict] = {}
        for s in skills:
            name = canonical(s["name"])
            if name != " ".join(s["name"].split()):
                notes.append(f"skill {s['name']!r} -> {name!r}")
            cat = CATEGORY.get(name, s.get("category"))
            if cat != s.get("category") and s.get("category") in SKILL_CATEGORIES:
                notes.append(f"skill {name!r} category {s.get('category')} -> {cat}")
            s = {**s, "name": name, "category": cat}
            key = name.casefold()
            if key in merged:
                old = merged[key]
                if _RANK.get(s.get("requirement"), 99) < _RANK.get(old.get("requirement"), 99):
                    old["requirement"] = s.get("requirement")
                notes.append(f"duplicate skill {name!r} merged")
            else:
                merged[key] = s
        reply["skills"] = list(merged.values())
    level = reply.get("seniority")
    pattern = _LEVEL_WORDS.get(level) if isinstance(level, str) else None
    if pattern and not re.search(pattern, title, re.I) and not re.search(pattern, description, re.I):
        reply["seniority"] = "unknown"
        notes.append(f"seniority {level} is not stated in the title or text; reset to unknown")
    return reply, notes

"""Pattern dictionary for tools, platforms and other named things employers mention.

Every entry is matched against one unit of a job description (a bullet or a
sentence). Counting is by explicit mention only: a posting that names Databricks
does not count as naming Spark unless it writes "Spark".

Fields of an entry:
  name     label used in the output tables; two entries may share a label when
           one name needs two rules (see Apache Spark)
  group    table the entry is reported in
  pattern  regex for an explicit mention
  example  a short phrase the pattern must match (tests/test_taxonomy.py checks
           every entry against it, which also catches typos in the hints)
  hints    lower-case substrings; the regex only runs when one of them is in the
           lower-cased unit, which keeps the pass over a corpus cheap
  context  optional regex that must also match the same unit. Short or ambiguous
           names such as "Go" and "R" only count next to other languages
  not_     optional regex on the 40 characters before a match; the match is
           discarded when it matches (idioms such as "tip of the iceberg")
  implies  optional cloud platform that a first-party service implies ("AWS",
           "Azure" or "GCP"); used for the inferred-platform table only

GROUPS lists the groups in output order. To add a tool, add one entry here with
an example phrase; nothing else needs to change.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    name: str
    group: str
    pattern: str
    example: str
    hints: tuple[str, ...]
    context: str | None = None
    not_: str | None = None
    implies: str | None = None


@dataclass(frozen=True)
class Compiled:
    entry: Entry
    rx: re.Pattern
    context_rx: re.Pattern | None
    not_rx: re.Pattern | None


LANG = "Languages"
WAREHOUSE = "Warehouses and databases"
PROCESS = "Processing and transformation"
FORMATS = "Open table formats and files"
ORCHESTRATION = "Orchestration and ingestion"
STREAMING = "Streaming"
CLOUD = "Cloud platforms"
CLOUDSERVICE = "Cloud services"
DEVOPS = "DevOps and infrastructure"
BI = "BI and visualization"
QUALITY = "Data quality, observability and governance tools"
AI = "AI and ML tools"
CONCEPT = "Skills and practices"

GROUPS = (LANG, WAREHOUSE, PROCESS, FORMATS, ORCHESTRATION, STREAMING, CLOUD, CLOUDSERVICE,
          DEVOPS, BI, QUALITY, AI, CONCEPT)

# "Go" counts as the language only in a list of technologies.
_GO_CONTEXT = (
    r"\b[Gg]o[Ll]ang\b"
    r"|\bGo\b(?=\s*[,;/)|+]|\s+and\b|\s+or\b|\s*$|\s+is\b|\s+(?:development|programming|language|experience)\b)"
    r"|\b(?:Python|SQL|Java|Scala|Kotlin|Rust|Kubernetes|Kafka)\b[^.;]{0,40}\bGo\b"
)
# "R" counts as a language next to another language or with a language word after it.
_R_CONTEXT = (
    r"\bR\b\s*[,/+]\s*(?:Python|SQL|SAS|Spark|Rust|Julia)"
    r"|\b(?:Python|SQL|SAS|Spark|Julia)\s*(?:/|\+|,| and )\s*R\b"
    r"|\bR (?:programming|language|scripts?|packages?|code|development|data frames?)\b"
    r"|\bRStudio\b|\bin R(?!&)|\bwith R\b|\busing R\b|\bR and (?:Python|SQL|SAS)\b|\bShiny\b"
)
_ENGLISH = (
    r"(?i)\benglish\b(?=[^.;]{0,40}\b(?:fluent|proficien|native|speaking|spoken|language|communication|skills|level)\b)"
    r"|\b(?:fluent|proficient|native|business|excellent|advanced)\w* (?:in |level )?english\b"
    r"|\benglish (?:language|skills|proficiency|fluency)\b"
)
_GERMAN = (
    r"(?i)\bgerman\b(?=[^.;]{0,40}\b(?:fluent|proficien|native|speaking|spoken|language|communication|skills|level)\b)"
    r"|\b(?:fluent|proficient|native|business|excellent|advanced)\w* (?:in |level )?german\b"
    r"|\bgerman (?:language|skills|proficiency|fluency)\b"
)

DOMAINS = (
    "fintech", "financial services", "banking", "insurance", "healthcare", "health care",
    "pharmaceuticals", "life sciences", "e-commerce", "ecommerce", "retail", "gaming", "adtech",
    "advertising", "marketing", "telecommunications", "logistics", "supply chain", "energy",
    "mobility", "automotive", "travel", "media", "hospitality", "cybersecurity", "biotech",
    "real estate", "edtech", "payments", "investment", "capital markets", "asset management",
    "private equity", "cryptocurrency", "blockchain", "manufacturing", "transportation",
    "delivery", "sports", "betting", "semiconductor", "aerospace", "defense", "public sector",
    "government", "utilities", "consulting",
)


def _domain_entries() -> tuple[Entry, ...]:
    """One entry per industry for "experience in <industry>" phrasing."""
    names = "|".join(re.escape(d) for d in DOMAINS)
    pattern = (r"(?i)\b(?:experience|background|knowledge|understanding|familiarity) (?:in|of|with|within) "
               r"(?:the )?(" + names + r")\b(?: industry| sector| domain)?")
    return tuple(
        Entry("Domain experience: " + d, CONCEPT, pattern, "experience in " + d + " companies", (d[:5],))
        for d in DOMAINS
    )


ENTRIES: tuple[Entry, ...] = (
    # --- languages -----------------------------------------------------------------
    Entry("SQL", LANG, r"(?i)\bsql\b|\bt-sql\b|\bpl/sql\b", "Advanced SQL and data modeling", ("sql",)),
    Entry("Python", LANG, r"(?i)\bpython\b|\bpyspark\b", "Proficient in Python", ("python", "pyspark")),
    Entry("Java", LANG, r"(?i)\bjava\b|\bjvm\b|\bjdk\b|\bspring boot\b|\bjakarta ee\b|\bj2ee\b", "Java or Scala", ("java", "jvm", "jdk", "spring")),
    Entry("Scala", LANG, r"(?i)\bscala\b", "Scala programming", ("scala",)),
    Entry("Kotlin", LANG, r"(?i)\bkotlin\b", "Kotlin", ("kotlin",)),
    Entry("Go", LANG, r"\bGo\b|\b[Gg]o[Ll]ang\b", "Python, Go, and SQL", ("go",), context=_GO_CONTEXT),
    Entry("Rust", LANG, r"(?i)\brust\b", "Rust", ("rust",)),
    Entry("C# / .NET", LANG, r"(?i)\bc\s*#(?!\w)|\bf#(?!\w)|\.net\b|\basp\.?net\b|\bnet\s+core\b|\bpower\s?shell\b|\bpwsh\b",
          "C# and .NET", ("c#", ".net", "asp.net", "net core", "f#", "powershell", "pwsh")),
    Entry("C / C++", LANG, r"(?i)\bc/c\+\+|\bc\+\+", "C++", ("c++",)),
    Entry("JavaScript / TypeScript", LANG, r"(?i)\bjavascript\b|\btypescript\b|\bnode(?:\.js|js)?\b", "TypeScript and Node.js", ("javascript", "typescript", "node")),
    Entry("R", LANG, r"\bR\b", "Python, R, and SQL", ("r",), context=_R_CONTEXT),
    Entry("Shell / Bash", LANG, r"(?i)\bshell (?:scripting|scripts?)\b|\bbash\b|\bzsh\b", "Bash and shell scripting", ("shell", "bash", "zsh")),
    Entry("Ruby", LANG, r"(?i)\bruby\b", "Ruby", ("ruby",)),
    Entry("PHP", LANG, r"(?i)\bphp\b|\blaravel\b", "PHP and Laravel", ("php", "laravel")),
    Entry("Perl", LANG, r"(?i)\bperl\b", "Perl", ("perl",)),
    Entry("MATLAB", LANG, r"(?i)\bmatlab\b", "MATLAB", ("matlab",)),
    Entry("SAS", LANG, r"\bSAS\b", "SAS", ("sas",)),
    Entry("VBA / Excel", LANG, r"\bExcel\b|(?i:\bvba\b|\bms excel\b|\bmacros?\b|\bexcel (?:skills|formulas?|spreadsheets?)\b)",
          "Advanced Excel and VBA", ("excel", "vba", "macro")),
    Entry("Julia", LANG, r"\bJulia\b", "Julia", ("julia",),
          not_=r"\b(?:contact|email|reach)\b[^.]{0,30}$"),
    Entry("ABAP / COBOL", LANG, r"(?i)\babap\b|\bcobol\b", "ABAP and COBOL", ("abap", "cobol")),
    Entry("kdb+/q", LANG, r"(?i)\bkdb\b", "kdb+", ("kdb",)),

    # --- warehouses and databases --------------------------------------------------
    Entry("Snowflake", WAREHOUSE, r"(?i)\bsnowflake\b(?![- ]schema)", "Snowflake", ("snowflake",)),
    Entry("BigQuery", WAREHOUSE, r"(?i)\bbig\s?query\b", "BigQuery", ("bigquery", "big query"), implies="GCP"),
    Entry("Redshift", WAREHOUSE, r"(?i)\bredshift\b", "Redshift", ("redshift",), implies="AWS"),
    Entry("Azure Synapse / Microsoft Fabric", WAREHOUSE,
          r"(?i)\bsynapse\b|microsoft fabric\b|\bms fabric\b|\bfabric\b(?=[^.;]{0,30}\b(?:data factory|onedrive|power bi|lakehouse|notebooks?|warehouse)\b)",
          "Azure Synapse", ("synapse", "fabric"), implies="Azure"),
    Entry("Teradata", WAREHOUSE, r"(?i)\bteradata\b", "Teradata", ("teradata",)),
    Entry("ClickHouse", WAREHOUSE, r"(?i)\bclickhouse\b", "ClickHouse", ("clickhouse",)),
    Entry("PostgreSQL", WAREHOUSE, r"(?i)\bpostgres(?:ql)?\b", "PostgreSQL", ("postgres",)),
    Entry("MySQL / MariaDB", WAREHOUSE, r"(?i)\bmysql\b|\bmariadb\b", "MySQL", ("mysql", "mariadb")),
    Entry("SQL Server", WAREHOUSE, r"(?i)\bsql\s*server\b|\bmssql\b", "SQL Server", ("sql server", "mssql")),
    Entry("Oracle", WAREHOUSE, r"(?i)\boracle\b", "Oracle", ("oracle",)),
    Entry("MongoDB", WAREHOUSE, r"(?i)\bmongodb\b", "MongoDB", ("mongodb",)),
    Entry("Cassandra", WAREHOUSE, r"(?i)\bcassandra\b", "Cassandra", ("cassandra",)),
    Entry("Redis", WAREHOUSE, r"(?i)\bredis\b", "Redis", ("redis",)),
    Entry("Elasticsearch / OpenSearch", WAREHOUSE, r"(?i)\belasticsearch\b|\bopensearch\b", "Elasticsearch", ("elasticsearch", "opensearch")),
    Entry("DynamoDB", WAREHOUSE, r"(?i)\bdynamodb\b", "DynamoDB", ("dynamodb",), implies="AWS"),
    Entry("SAP HANA / BW", WAREHOUSE, r"(?i)\bsap\b(?![a-z])|\bhana\b", "SAP HANA", ("sap", "hana")),
    Entry("HBase", WAREHOUSE, r"(?i)\bhbase\b", "HBase", ("hbase",)),
    Entry("Neo4j", WAREHOUSE, r"(?i)\bneo4j\b", "Neo4j", ("neo4j",)),
    Entry("Dremio / Trino / Presto / Impala", WAREHOUSE, r"(?i)\bdremio\b|\btrino\b|\bpresto\b|\bimpala\b",
          "Trino and Presto", ("dremio", "trino", "presto", "impala")),
    Entry("Other OLAP engines (Pinot, Druid, StarRocks)", WAREHOUSE, r"(?i)\bstarrocks\b|apache pinot|\bpinot\b(?! noir)|apache druid",
          "Apache Pinot", ("starrocks", "pinot", "druid")),
    Entry("TimescaleDB / InfluxDB", WAREHOUSE, r"(?i)\btimescale(?:db)?\b|\binfluxdb\b", "InfluxDB", ("timescale", "influxdb")),

    # --- processing and transformation ---------------------------------------------
    Entry("Apache Spark", PROCESS,
          r"\bSpark\b|\bPySpark\b|(?i:apache spark|spark (?:sql|structured streaming|streaming|core|clusters?|jobs?|dataframes?))",
          "Apache Spark and PySpark", ("spark",)),
    Entry("Apache Spark", PROCESS, r"(?-i:\bspark\b)", "python, sql, spark, airflow", ("spark",),
          context=r"(?i)\b(python|sql|pyspark|databricks|kafka|airflow|hadoop|hive|scala|aws|azure|gcp|snowflake|dbt|etl|data (?:pipeline|warehouse|lake|engineering))\b"),
    Entry("Databricks", PROCESS, r"(?i)\bdatabricks\b", "Databricks", ("databricks",)),
    Entry("Hadoop", PROCESS, r"(?i)\bhadoop\b", "Hadoop", ("hadoop",)),
    Entry("Hive", PROCESS, r"(?i)\bhive\b", "Hive", ("hive",)),
    Entry("MapReduce", PROCESS, r"(?i)\bmapreduce\b|\bmap reduce\b", "MapReduce", ("mapreduce", "map reduce")),
    Entry("YARN / HDFS", PROCESS, r"\bYARN\b|\bHDFS\b", "HDFS and YARN", ("yarn", "hdfs")),
    Entry("dbt", PROCESS, r"(?i)\bdbt\b", "dbt", ("dbt",)),
    Entry("SQLMesh / Dataform", PROCESS, r"(?i)\bsqlmesh\b|\bdataform\b", "SQLMesh", ("sqlmesh", "dataform")),
    Entry("Informatica", PROCESS, r"(?i)\binformatica\b|\bpowercenter\b|\bidmc\b|\biics\b", "Informatica PowerCenter", ("informatica", "powercenter", "idmc", "iics")),
    Entry("Talend", PROCESS, r"(?i)\btalend\b", "Talend", ("talend",)),
    Entry("SSIS", PROCESS, r"(?i)\bssis\b", "SSIS", ("ssis",), implies="Azure"),
    Entry("Matillion", PROCESS, r"(?i)\bmatillion\b", "Matillion", ("matillion",)),
    Entry("Legacy ETL suites (DataStage, Pentaho, Ab Initio, ODI)", PROCESS,
          r"(?i)\bdatastage\b|\bpentaho\b|\bab initio\b|\boracle data integrator\b", "IBM DataStage", ("datastage", "pentaho", "ab initio", "data integrator")),
    Entry("Alteryx / KNIME", PROCESS, r"(?i)\balteryx\b|\bknime\b", "Alteryx", ("alteryx", "knime")),
    Entry("pandas", PROCESS, r"(?i)\bpandas\b", "pandas", ("pandas",)),
    Entry("Polars", PROCESS, r"(?i)\bpolars\b", "Polars", ("polars",)),
    Entry("NumPy", PROCESS, r"(?i)\bnumpy\b", "NumPy", ("numpy",)),
    Entry("Dask", PROCESS, r"(?i)\bdask\b", "Dask", ("dask",)),
    Entry("Ray", PROCESS, r"(?i)\bray\b(?=[^.;]{0,30}\b(?:clusters?|distributed|tune|serve)\b)", "Ray clusters", ("ray",)),
    Entry("DuckDB", PROCESS, r"(?i)\bduckdb\b", "DuckDB", ("duckdb",)),
    Entry("Apache Beam / Google Dataflow", PROCESS, r"(?i)apache beam\b|\bdataflow\b", "Google Cloud Dataflow", ("beam", "dataflow"), implies="GCP"),

    # --- open table formats and files ----------------------------------------------
    Entry("Delta Lake", FORMATS,
          r"(?i)\bdelta\s+lake\b|\bdelta\s+live\s+tables?\b|\bdeltalake\b|\bdatabricks delta\b|\bdelta (?:tables?|format|sharing|io)\b",
          "Delta Lake", ("delta",)),
    Entry("Apache Iceberg", FORMATS, r"(?i)\biceberg\b", "Apache Iceberg", ("iceberg",), not_=r"\btip of (?:the )?$"),
    Entry("Apache Hudi", FORMATS, r"(?i)\bhudi\b", "Apache Hudi", ("hudi",)),
    Entry("Parquet", FORMATS, r"(?i)\bparquet\b", "Parquet files", ("parquet",), not_=r"\b(?:oak|wood|floor(?:ing)?s?) $"),
    Entry("Avro", FORMATS, r"(?i)\bavro\b", "Avro", ("avro",)),
    Entry("ORC", FORMATS, r"(?i)\borc (?:format|files?)\b", "ORC format", ("orc",)),
    Entry("Protobuf", FORMATS, r"(?i)\bprotobuf\b|\bprotocol buffers?\b", "Protobuf", ("protobuf", "protocol buffer")),
    Entry("Apache Arrow", FORMATS, r"(?i)apache arrow\b|\bpyarrow\b", "Apache Arrow", ("arrow",)),

    # --- orchestration and ingestion ------------------------------------------------
    Entry("Airflow", ORCHESTRATION, r"(?i)\bairflow\b|\bmwaa\b|\bcloud composer\b", "Apache Airflow", ("airflow", "mwaa", "composer")),
    Entry("Dagster", ORCHESTRATION, r"(?i)\bdagster\b", "Dagster", ("dagster",)),
    Entry("Prefect", ORCHESTRATION, r"(?i)\bprefect\b", "Prefect", ("prefect",)),
    Entry("Luigi", ORCHESTRATION, r"(?i)\bluigi\b", "Luigi", ("luigi",)),
    Entry("Control-M", ORCHESTRATION, r"(?i)\bcontrol-?m\b", "BMC Control-M", ("control-m", "controlm")),
    Entry("Oozie / Azkaban", ORCHESTRATION, r"(?i)\boozie\b|\bazkaban\b", "Oozie", ("oozie", "azkaban")),
    Entry("Azure Data Factory", ORCHESTRATION, r"(?i)\bazure data factory\b|\bdata factory\b|\badf\b", "Azure Data Factory", ("data factory", "adf"), implies="Azure"),
    Entry("AWS Step Functions", ORCHESTRATION, r"(?i)\bstep functions\b", "AWS Step Functions", ("step functions",), implies="AWS"),
    Entry("n8n / Kestra / Mage", ORCHESTRATION, r"(?i)\bn8n\b|\bkestra\b|\bmage\.ai\b", "Kestra and n8n", ("n8n", "kestra", "mage")),
    Entry("SnapLogic", ORCHESTRATION, r"(?i)\bsnaplogic\b", "SnapLogic", ("snaplogic",)),
    Entry("Fivetran", ORCHESTRATION, r"(?i)\bfivetran\b", "Fivetran", ("fivetran",)),
    Entry("Airbyte", ORCHESTRATION, r"(?i)\bairbyte\b", "Airbyte", ("airbyte",)),
    Entry("Other loaders (Stitch, Hevo, Hightouch)", ORCHESTRATION,
          r"(?i)\bhevo\b|\bhightouch\b|\bstitch\b(?=[^.;]{0,25}\b(?:data|loader|etl)\b)", "Hevo and Hightouch", ("hevo", "hightouch", "stitch")),

    # --- streaming ------------------------------------------------------------------
    Entry("Kafka", STREAMING, r"(?i)\bkafka\b|\bconfluent\b", "Apache Kafka", ("kafka", "confluent")),
    Entry("Apache Flink", STREAMING, r"(?i)\bflink\b", "Apache Flink", ("flink",)),
    Entry("Spark Structured Streaming", STREAMING, r"(?i)spark (?:structured )?streaming", "Spark Structured Streaming", ("streaming",)),
    Entry("Amazon Kinesis", STREAMING, r"(?i)\bkinesis\b", "Amazon Kinesis", ("kinesis",), implies="AWS"),
    Entry("Google Pub/Sub", STREAMING, r"(?i)\bpub\s*/?\s*sub\b", "Google Pub/Sub", ("pub/sub", "pubsub", "pub sub"), implies="GCP"),
    Entry("Azure Event Hubs", STREAMING, r"(?i)\bevent hubs?\b", "Azure Event Hubs", ("event hub",), implies="Azure"),
    Entry("Apache Pulsar", STREAMING, r"(?i)\bpulsar\b", "Apache Pulsar", ("pulsar",)),
    Entry("RabbitMQ", STREAMING, r"(?i)\brabbitmq\b", "RabbitMQ", ("rabbitmq",)),
    Entry("Kafka Connect / Debezium / NiFi", STREAMING, r"(?i)\bkafka connect\b|\bdebezium\b|\bnifi\b", "Debezium and Kafka Connect", ("kafka connect", "debezium", "nifi")),
    Entry("Schema Registry", STREAMING, r"(?i)\bschema registry\b", "Confluent Schema Registry", ("schema registry",)),

    # --- cloud platforms and first-party services -----------------------------------
    Entry("AWS", CLOUD, r"(?i)\baws\b|amazon web services", "AWS", ("aws", "amazon web services")),
    Entry("Microsoft Azure", CLOUD, r"(?i)\bazure\b", "Azure", ("azure",)),
    Entry("Google Cloud (GCP)", CLOUD, r"(?i)\bgcp\b|google cloud", "GCP", ("gcp", "google cloud")),
    Entry("Other clouds (Oracle, IBM, Alibaba)", CLOUD, r"(?i)oracle cloud|\boci\b|ibm cloud|alibaba cloud|\baliyun\b|\bmaxcompute\b",
          "Oracle Cloud", ("oracle cloud", "oci", "ibm cloud", "alibaba", "aliyun", "maxcompute")),
    Entry("AWS Glue", CLOUDSERVICE, r"(?i)aws\s+glue\b|\bglue\b(?=\s*(?:catalog|jobs?|tables?|studio))", "AWS Glue", ("glue",), implies="AWS"),
    Entry("Amazon S3", CLOUDSERVICE, r"\bS3\b|\bs3://", "Amazon S3", ("s3",), implies="AWS"),
    Entry("Amazon EMR", CLOUDSERVICE, r"\bEMR\b", "Amazon EMR", ("emr",), implies="AWS"),
    Entry("AWS Lambda", CLOUDSERVICE, r"(?i)\baws\s+lambda\b|\blambda\b(?=[^.;]{0,40}\baws\b)", "AWS Lambda", ("lambda",), implies="AWS"),
    Entry("Amazon Athena", CLOUDSERVICE, r"(?i)\bathena\b", "Amazon Athena", ("athena",), implies="AWS"),
    Entry("Amazon RDS / Aurora", CLOUDSERVICE, r"(?i)\brds\b|amazon aurora\b|\baurora\b(?=[^.;]{0,25}\b(?:postgres|mysql|rds)\b)", "Amazon RDS", ("rds", "aurora"), implies="AWS"),
    Entry("Amazon SQS / SNS", CLOUDSERVICE, r"(?i)\bsqs\b|\bsns\b", "SQS and SNS", ("sqs", "sns"), implies="AWS"),
    Entry("Amazon CloudWatch", CLOUDSERVICE, r"(?i)\bcloudwatch\b", "CloudWatch", ("cloudwatch",), implies="AWS"),
    Entry("Google Cloud Storage", CLOUDSERVICE, r"(?i)\bcloud storage\b|\bgcs\b", "Google Cloud Storage", ("cloud storage", "gcs"), implies="GCP"),
    Entry("Google Dataproc", CLOUDSERVICE, r"(?i)\bdataproc\b", "Dataproc", ("dataproc",), implies="GCP"),
    Entry("BigLake", CLOUDSERVICE, r"(?i)\bbiglake\b", "BigLake", ("biglake",), implies="GCP"),
    Entry("Cloud Spanner / Bigtable", CLOUDSERVICE, r"(?i)\bcloud spanner\b|\bspanner\b|\bbigtable\b", "Bigtable", ("spanner", "bigtable"), implies="GCP"),
    Entry("Azure SQL Database", CLOUDSERVICE, r"(?i)\bazure sql\b|\bcloud sql\b", "Azure SQL Database", ("azure sql", "cloud sql")),
    Entry("Azure Cosmos DB", CLOUDSERVICE, r"(?i)\bcosmos\s*db\b", "Cosmos DB", ("cosmos",), implies="Azure"),
    Entry("Azure Data Lake Storage", CLOUDSERVICE, r"(?i)\badls\b|azure data lake", "Azure Data Lake Storage", ("adls", "azure data lake"), implies="Azure"),
    Entry("Azure Functions", CLOUDSERVICE, r"(?i)\bazure functions\b", "Azure Functions", ("azure functions",), implies="Azure"),

    # --- devops and infrastructure --------------------------------------------------
    Entry("Docker / containers", DEVOPS, r"(?i)\bdocker\b|\bcontaineri[sz]\w*|\bcontainerd\b|\bpodman\b", "Docker", ("docker", "container", "podman")),
    Entry("Kubernetes", DEVOPS, r"(?i)\bkubernetes\b|\bk8s\b|\beks\b|\baks\b|\bgke\b", "Kubernetes", ("kubernetes", "k8s", "eks", "aks", "gke")),
    Entry("Terraform / IaC", DEVOPS, r"(?i)\bterraform\b|\bopen tofu\b|\bpulumi\b|\bcloudformation\b|\bcdk\b|infrastructure as code|\biac\b",
          "Terraform", ("terraform", "tofu", "pulumi", "cloudformation", "cdk", "infrastructure as code", "iac")),
    Entry("CI/CD", DEVOPS,
          r"(?i)\bci/cd\b|\bcicd\b|continuous (?:integration|delivery|deployment)|\bgithub actions\b|\bgitlab ci\b|\bjenkins\b|\bcircleci\b|\bazure pipelines\b|\bteamcity\b|\bbuildkite\b|\bargo\s?cd\b|\bspinnaker\b|\bbamboo\b",
          "CI/CD pipelines", ("ci/cd", "cicd", "continuous", "actions", "gitlab", "jenkins", "circleci", "pipelines", "teamcity", "buildkite", "argo", "spinnaker", "bamboo")),
    Entry("Azure DevOps", DEVOPS, r"(?i)\bazure devops\b", "Azure DevOps", ("azure devops",), implies="Azure"),
    Entry("Git", DEVOPS, r"(?i)\bgit\b", "Git", ("git",)),
    Entry("Linux / Unix", DEVOPS, r"(?i)\blinux\b|\bunix\b", "Linux", ("linux", "unix")),

    # --- BI and visualization -------------------------------------------------------
    Entry("Tableau", BI, r"(?i)\btableau\b", "Tableau", ("tableau",)),
    Entry("Power BI", BI, r"(?i)\bpower\s?bi\b|\bpbi\b|\bssrs\b|\bssas\b", "Power BI", ("power bi", "powerbi", "pbi", "ssrs", "ssas"), implies="Azure"),
    Entry("Looker", BI, r"(?i)\blooker\b", "Looker", ("looker",), implies="GCP"),
    Entry("Qlik", BI, r"(?i)\bqlik\b", "Qlik Sense", ("qlik",)),
    Entry("Metabase", BI, r"(?i)\bmetabase\b", "Metabase", ("metabase",)),
    Entry("Superset", BI, r"(?i)\bsuperset\b", "Apache Superset", ("superset",)),
    Entry("ThoughtSpot", BI, r"(?i)\bthoughtspot\b", "ThoughtSpot", ("thoughtspot",)),
    Entry("MicroStrategy / Cognos / OBIEE", BI, r"(?i)\bmicrostrategy\b|\bcognos\b|\bobiee\b", "Cognos", ("microstrategy", "cognos", "obiee")),
    Entry("Lightdash", BI, r"(?i)\blightdash\b", "Lightdash", ("lightdash",)),
    Entry("Streamlit / Dash / Plotly", BI, r"(?i)\bstreamlit\b|\bplotly\b|\bdash\b(?=[^.;]{0,20}\b(?:app|dashboard|apps|dashboards)\b)",
          "Streamlit", ("streamlit", "plotly", "dash")),

    # --- data quality, observability and governance ----------------------------------
    Entry("Great Expectations", QUALITY, r"(?i)great expectations", "Great Expectations", ("great expectations",)),
    Entry("Soda", QUALITY, r"(?i)\bsoda(?:core|\.core|\s+core|\s+data|\s+check)\b|\bSoda\b(?=[^.;]{0,40}(?:quality|checks|observability))", "Soda Core", ("soda",)),
    Entry("Monte Carlo", QUALITY, r"(?i)monte\s+carlo\b(?=[^.;]{0,60}(?:data|observability|quality|monitor))", "Monte Carlo data observability", ("monte carlo",)),
    Entry("Atlan / Collibra / Alation", QUALITY, r"(?i)\batlan\b|\bcollibra\b|\balation\b", "Collibra and Alation", ("atlan", "collibra", "alation")),
    Entry("DataHub / Amundsen / OpenMetadata", QUALITY, r"(?i)\bdatahub\b|\bamundsen\b|\bopenmetadata\b", "DataHub", ("datahub", "amundsen", "openmetadata")),
    Entry("Microsoft Purview", QUALITY, r"(?i)\bpurview\b", "Microsoft Purview", ("purview",), implies="Azure"),
    Entry("Databricks Unity Catalog", QUALITY, r"(?i)unity catalog\b", "Unity Catalog", ("unity catalog",)),
    Entry("Datadog", QUALITY, r"(?i)\bdatadog\b", "Datadog", ("datadog",)),
    Entry("Grafana", QUALITY, r"(?i)\bgrafana\b", "Grafana", ("grafana",)),
    Entry("Prometheus", QUALITY, r"(?i)\bprometheus\b", "Prometheus", ("prometheus",)),
    Entry("New Relic", QUALITY, r"(?i)\bnew relic\b", "New Relic", ("new relic",)),
    Entry("Splunk", QUALITY, r"(?i)\bsplunk\b", "Splunk", ("splunk",)),
    Entry("OpenLineage / Marquez", QUALITY, r"(?i)\bopenlineage\b|\bmarquez\b", "OpenLineage", ("openlineage", "marquez")),
    Entry("Apache Atlas", QUALITY, r"(?i)apache atlas\b", "Apache Atlas", ("atlas",)),

    # --- AI and ML -------------------------------------------------------------------
    Entry("MLflow", AI, r"(?i)\bmlflow\b", "MLflow", ("mlflow",)),
    Entry("Kubeflow", AI, r"(?i)\bkubeflow\b", "Kubeflow", ("kubeflow",)),
    Entry("Amazon SageMaker", AI, r"(?i)\bsagemaker\b", "Amazon SageMaker", ("sagemaker",), implies="AWS"),
    Entry("Google Vertex AI", AI, r"(?i)\bvertex ai\b", "Vertex AI", ("vertex",), implies="GCP"),
    Entry("AWS Bedrock", AI, r"(?i)\bamazon bedrock\b|\baws bedrock\b|\bbedrock\b(?=[^.;]{0,40}\b(?:aws|claude|llm|models?)\b)", "Amazon Bedrock", ("bedrock",), implies="AWS"),
    Entry("Azure OpenAI", AI, r"(?i)\bazure openai\b", "Azure OpenAI", ("azure openai",), implies="Azure"),
    Entry("OpenAI", AI, r"(?i)\bopenai\b", "OpenAI API", ("openai",)),
    Entry("Other model APIs (Anthropic, Gemini, Mistral, Cohere)", AI, r"(?i)\banthropic\b|\bclaude\b|\bgemini\b|\bmistral\b|\bcohere\b",
          "Anthropic Claude and Gemini APIs", ("anthropic", "claude", "gemini", "mistral", "cohere")),
    Entry("Vector databases", AI, r"(?i)\bvector (?:db|databases?|stores?|search)\b|\bpinecone\b|\bweaviate\b|\bqdrant\b|\bfaiss\b|\bpgvector\b|\bmilvus\b|\bchroma\b",
          "vector databases such as Pinecone", ("vector", "pinecone", "weaviate", "qdrant", "faiss", "pgvector", "milvus", "chroma")),
    Entry("LangChain / LlamaIndex / agent frameworks", AI, r"(?i)\blangchain\b|\bllamaindex\b|\bllama index\b|\bcrewai\b|\bautogen\b|\blanggraph\b",
          "LangChain and LlamaIndex", ("langchain", "llamaindex", "llama index", "crewai", "autogen", "langgraph")),
    Entry("ML libraries (PyTorch, TensorFlow, scikit-learn, XGBoost)", AI,
          r"(?i)\bpytorch\b|\btensorflow\b|\bscikit-learn\b|\bsklearn\b|\bxgboost\b|\blightgbm\b|\bcatboost\b",
          "PyTorch and scikit-learn", ("pytorch", "tensorflow", "scikit", "sklearn", "xgboost", "lightgbm", "catboost")),
    Entry("Hugging Face", AI, r"(?i)hugging ?face\b", "Hugging Face", ("hugging",)),
    Entry("Feature store", AI, r"(?i)\bfeature (?:store|stores|serving)\b", "feature store", ("feature store", "feature serving")),

    # --- skills and practices (no product name) --------------------------------------
    Entry("Data modeling", CONCEPT,
          r"(?i)\bdata model(l)?ing\b|\bdimensional model(l)?ing\b|\bstar schema\b|\bsnowflake schema\b|\bdata vault\b|\b3nf\b|\bthird normal form\b|\bschema design\b|\bentity[- ]relationship\b|\bdata models?\b(?=[^.;]{0,30}\b(?:design|dimensional|conceptual|logical|physical)\b)",
          "dimensional data modeling", ("model", "schema", "vault", "3nf", "normal form", "entity")),
    Entry("ETL / ELT", CONCEPT, r"(?i)\betl\b|\belt\b|extract,? transform,? (?:and )?load", "ETL and ELT pipelines", ("etl", "elt", "transform")),
    Entry("Data pipelines", CONCEPT, r"(?i)(?<!ci/cd )(?<!deployment )(?<!sales )(?<!recruitment )(?<!hiring )(?<!billing )(?<!rendering )\bpipelines?\b",
          "data pipelines", ("pipeline",)),
    Entry("Data warehouse", CONCEPT, r"(?i)\bdata warehous(?:e|ing)\b|\bdwh\b|\bwarehouses?\b(?=[^.;]{0,50}\b(?:data|snowflake|bigquery|redshift|sql|lakehouse|databricks)\b)",
          "data warehouse", ("warehouse", "dwh")),
    Entry("Data lake / lakehouse", CONCEPT, r"(?i)\bdata lakes?\b|\bdatalakes?\b|\blakehouse\b", "data lakehouse", ("lake",)),
    Entry("Data quality", CONCEPT, r"(?i)\bdata quality\b|\bdata validation\b|\bdata tests?\b|\bdata integrity\b|\bdata reliability\b|\breconcil(?:iation|e)\b",
          "data quality checks", ("quality", "validation", "integrity", "reliability", "reconcil")),
    Entry("Testing", CONCEPT, r"(?i)\bunit tests?\b|\btest[- ]driven\b|\btdd\b|\bautomated tests?\b|\bintegration tests?\b|\bpytest\b|\btesting\b|\bunittest\b|\bjunit\b",
          "unit testing", ("test",)),
    Entry("Data governance", CONCEPT,
          r"(?i)\bdata governance\b|\bdata catalog(?:s|ing|ue)?\b|\bmetadata management\b|\bdata lineage\b|\bdata contracts?\b|\bmaster data management\b|\bdata stewards?\b|\bdata ownership\b|\bdata classification\b",
          "data governance", ("governance", "catalog", "metadata", "lineage", "contract", "master data", "steward", "ownership", "classification")),
    Entry("Data security and privacy", CONCEPT,
          r"(?i)\bdata security\b|\bdata privacy\b|\bgdpr\b|\bccpa\b|\bhipaa\b|\bpii\b|\bdata protection\b|\baccess controls?\b|\bencryption\b|\bsox\b|\bpci[- ]dss\b",
          "data privacy and GDPR", ("security", "privacy", "gdpr", "ccpa", "hipaa", "pii", "protection", "access control", "encryption", "sox", "pci")),
    Entry("Real-time / streaming", CONCEPT, r"(?i)\breal[- ]time\b|\bstreaming\b|\bnear[- ]real[- ]time\b|\bevent[- ]driven\b", "real-time data", ("real-time", "real time", "streaming", "event-driven")),
    Entry("Orchestration", CONCEPT, r"(?i)\borchestrat(?:e|es|ed|ion|ing)\b|\bjob schedul(?:e|es|ed|ing)\b|\bworkflow (?:management|orchestration)\b", "workflow orchestration", ("orchestrat", "schedul", "workflow")),
    Entry("Cloud (any)", CONCEPT, r"(?i)(?<!dbt )\bcloud\b", "cloud data platforms", ("cloud",)),
    Entry("DevOps / SRE", CONCEPT, r"(?i)\bdevops\b|\bsite reliability\b|\bsre\b|\bmlops\b|\bplatform engineering\b", "DevOps practices", ("devops", "reliability", "sre", "mlops", "platform engineering")),
    Entry("Cost optimization", CONCEPT, r"(?i)\bcost optimi[sz]ation\b|\bfinops\b|\bcost efficiency\b|\bcost[- ]effective(?:ly)?\b|\bcloud costs?\b|\broi\b|\bspending\b|\breduce costs?\b",
          "cost optimization", ("cost", "finops", "roi", "spending")),
    Entry("Stakeholder collaboration", CONCEPT,
          r"(?i)\bstakeholders?\b|\bcross[- ]functional\b|\bbusiness (?:teams|partners|users|stakeholders)\b|\bpartner(?:ing)? with\b|\bwork(?:ing)? closely with\b|\bliais",
          "work with stakeholders", ("stakeholder", "cross-functional", "cross functional", "business teams", "business partners", "business users", "partner", "closely", "liais")),
    Entry("Communication", CONCEPT, r"(?i)\bcommunicat(?:e|es|ed|ion|ing|or)\b", "strong communication skills", ("communicat",)),
    Entry("Mentoring and leadership", CONCEPT,
          r"(?i)\bmentor(?:ing|ship|s)?\b|\bcoach(?:ing)?\b|\btechnical leadership\b|\bcode reviews?\b|\bonboard(?:ing)?\b|\bsupervis\w*|\blead(?:ing)? (?:a team|junior|engineers|technical)\b",
          "mentor junior engineers", ("mentor", "coach", "leadership", "code review", "onboard", "supervis", "lead")),
    Entry("Documentation / best practices", CONCEPT, r"(?i)\bdocument(?:ation|ing)\b|\bbest practices\b|\bstandards\b|\btechnical (?:documentation|specs)\b|\bspecifications\b",
          "document best practices", ("document", "best practice", "standard", "specification")),
    Entry("Analytics enablement", CONCEPT,
          r"(?i)\benable (?:the )?(?:business|analytics|analysts|data teams)|\bself[- ]service\b|\bdata democratization\b|\bdata consumers\b|\bdata products?\b|\bserve (?:the )?(?:business|analytics|stakeholders)",
          "enable self-service analytics", ("enable the business", "enable business", "enable analytics", "enable analysts", "self-service", "self service", "democratiz", "data consumers", "data product", "serve the business")),
    Entry("Operations / troubleshooting / on-call", CONCEPT,
          r"(?i)\bon[- ]call\b|\bincidents?\b|\btroubleshoot\w*|\broot cause\b|\bdebug(?:ging)?\b|\bslas?\b|\boperational (?:excellence|support|issues)\b",
          "participate in on-call rotations", ("on-call", "on call", "incident", "troubleshoot", "root cause", "debug", "sla", "operational")),
    Entry("Architecture", CONCEPT, r"(?i)\barchitect(?:ure|ural|ing)?\b|\btechnical strategy\b|\bevaluate (?:new )?technolog|\btechnology (?:selection|choices|roadmap)\b|\bsystem design\b",
          "data architecture", ("architect", "strategy", "evaluate", "selection", "system design")),
    Entry("End-to-end ownership", CONCEPT, r"(?i)\bend[- ]to[- ]end\b|\bownership\b|\bown(?:ing)?\s+(?:the )?(?:data|pipelines?|platform|infrastructure)\b",
          "end-to-end ownership", ("end-to-end", "end to end", "ownership", "own ")),
    Entry("Software engineering practices", CONCEPT, r"(?i)\bsoftware engineering\b|\bclean code\b|\bcode quality\b|\bversion control\b|\bobject[- ]oriented\b|\bdata structures?\b|\balgorithms?\b",
          "software engineering best practices", ("software engineering", "clean code", "code quality", "version control", "object-oriented", "data structure", "algorithm")),
    Entry("Generative AI", CONCEPT, r"\bGen ?AI\b|(?i:generative ai)", "generative AI", ("genai", "gen ai", "generative")),
    Entry("LLMs", CONCEPT, r"\bLLMs?\b|(?i:large language models?)", "LLMs", ("llm", "large language")),
    Entry("RAG", CONCEPT, r"\bRAG\b|(?i:retrieval[- ]augmented generation)", "RAG pipelines", ("rag", "retrieval")),
    Entry("AI agents", CONCEPT, r"(?i)\bai agents?\b|agentic", "AI agents", ("ai agent", "agentic")),
    Entry("Embeddings", CONCEPT, r"(?i)\bembeddings?\b", "embeddings", ("embedding",)),
    Entry("Machine learning", CONCEPT, r"(?i)\bmachine learning\b|\bML\b", "machine learning", ("machine learning", "ml")),
    Entry("Artificial intelligence", CONCEPT, r"\bAI\b|(?i:artificial intelligence)", "AI", ("ai", "artificial")),
    Entry("AI coding assistants (Copilot, Cursor, Claude Code, Codex)", CONCEPT,
          r"(?i)\bcopilot\b|\bcursor\b|\bwindsurf\b|\bclaude code\b|\bcodex\b|\bai[- ]assisted (?:coding|development)|\bai (?:coding |pair )?assistants?\b|\bvibe coding\b",
          "GitHub Copilot and Cursor", ("copilot", "cursor", "windsurf", "claude code", "codex", "ai-assisted", "ai assisted", "ai assistant", "vibe coding")),
    Entry("Fine-tuning", CONCEPT, r"(?i)fine[- ]tun", "fine-tuning", ("fine-tun", "fine tun")),
    Entry("Neural networks / deep learning", CONCEPT, r"(?i)\bneural networks?\b|deep learning", "deep learning", ("neural", "deep learning")),

    # --- education, language and way of working --------------------------------------
    Entry("Bachelor's degree", CONCEPT, r"(?i)\bbachelor'?s?\b|\bb\.?\s?sc\.?\b|\bundergraduate degree\b|\bb\.?eng\b", "Bachelor's degree", ("bachelor", "bsc", "b.sc", "undergraduate", "b.eng")),
    Entry("Master's degree", CONCEPT, r"(?i)\bmaster'?s\b(?=\s+(?:degree|s))|\bmsc\b|\bm\.?\s?sc\b|\bgraduate degree\b", "Master's degree", ("master", "msc", "m.sc", "graduate degree")),
    Entry("PhD", CONCEPT, r"(?i)\bph\.?d\b|\bdoctorate\b", "PhD", ("phd", "ph.d", "doctorate")),
    Entry("English (language skill)", CONCEPT, _ENGLISH, "fluent English", ("english",)),
    Entry("German (language skill)", CONCEPT, _GERMAN, "fluent German", ("german",)),
    Entry("Work authorization / visa", CONCEPT, r"(?i)\bvisa sponsorship\b|\bwork authorization\b|\bwork permit\b|\bauthorized to work\b|\beu citizenship\b|\bno sponsorship\b|\bsponsorship\b|\brelocat\w*",
          "visa sponsorship", ("visa", "authorization", "permit", "authorized", "citizenship", "sponsorship", "relocat")),
    Entry("Agile ways of working", CONCEPT, r"(?i)\bagile\b|\bscrum\b|\bkanban\b|\bjira\b|\bokrs?\b|\bsprints?\b", "Agile and Scrum", ("agile", "scrum", "kanban", "jira", "okr", "sprint")),
) + _domain_entries()

# What a responsibilities section talks about. Matched only in units that sit in
# a responsibilities section (or in the whole description when there is none).
RESPONSIBILITY_GROUPS: tuple[tuple[str, str, str, str], ...] = (
    ("pipelines", "Build and maintain data pipelines", r"(?i)\bpipelines?\b|\b(?:build|develop|design|creat|implement|maintain|own|operat)\w*[^.;]{0,80}\b(?:etl|elt|ingestion|batch|streaming)\b", "Build and maintain data pipelines"),
    ("modeling", "Data modeling and schema design", r"(?i)\bdata model|dimensional|\bschema\b|\bdata vault\b|\bnormali[sz]", "design dimensional data models"),
    ("warehouse", "Data warehouse and lakehouse development", r"(?i)\bdata warehous|\bwarehous|\blakehouse\b|\bdata lake\b|\bdwh\b|\bsnowflake\b|\bbigquery\b|\bredshift\b|\bdatabricks\b", "build the data warehouse"),
    ("orchestration", "Orchestration and scheduling", r"(?i)\borchestrat|\bschedul|\bworkflow", "orchestrate workflows"),
    ("ingestion", "Data ingestion and integration", r"(?i)\bingest|\bintegrat(?:e|es|ed|ing|ion)\b|\bextract|\bcapture|\bcdc\b|\bapis?\b", "ingest data from source systems"),
    ("quality", "Data quality, testing and monitoring", r"(?i)\bdata quality|\bquality\b|\bvalidat|\btest|\bmonitor|\breconcil|\bobservab|\balert", "monitor data quality"),
    ("governance", "Data governance, catalog and lineage", r"(?i)\bgovernance|\bcatalog|\blineage|\bmetadata|\bdata contract|\bclassif|\bcomplian|\bpolic", "data governance"),
    ("performance", "Performance and cost optimization", r"(?i)\boptimi[sz]|\btun(?:e|ing)\b|\bperformance\b|\bcost\b|\befficien|\bscalab", "optimize pipeline performance"),
    ("streaming", "Real-time and streaming data", r"(?i)\breal[- ]time|\bstreaming\b|\bevent[- ]driven|\bnear[- ]real[- ]time", "real-time streaming"),
    ("cloud_infra", "Cloud infrastructure and platform engineering", r"(?i)\bcloud\b|\binfrastructure\b|\bci/cd\b|\bdeploy|\biac\b|infrastructure as code|\bkubernetes\b|\bdocker\b|\bplatform\b|\bdevops\b", "deploy infrastructure on the cloud"),
    ("security", "Data security and privacy", r"(?i)\bsecurity\b|\bprivacy\b|\bgdpr\b|\bpii\b|\bcomplian|\baccess control|\bencrypt", "data security and privacy"),
    ("ml_ai", "Support machine learning and AI workloads", r"(?i:\bmachine learning\b|\bml\b|\bfeature (?:store|pipeline)|\btraining data\b|\bvector\b)|\bAI\b|\bRAG\b|\bLLMs?\b", "support machine learning teams"),
    ("analytics", "Analytics, BI and reporting support", r"(?i)\banalytic|\banalysts?\b|\bself[- ]service\b|\breporting\b|\bdashboard|\bBI\b|\bdata products?\b", "support analytics and reporting"),
    ("stakeholders", "Stakeholder collaboration and communication", r"(?i)\bstakeholder|\bcollaborat|\bcross[- ]functional|\bcommunicat|\bpartner|\bwork(?:ing)? closely|\bliais|\bbusiness (?:teams|partners|users|requirements)", "collaborate with stakeholders"),
    ("documentation", "Documentation and standards", r"(?i)\bdocument|\bbest practice|\bstandard|\bspecification", "document data pipelines"),
    ("leadership", "Mentoring and technical leadership", r"(?i)\bmentor|\bcoach|\blead(?:ership|ing)?\b|\bguide\b|\bonboard|\bsupervis|\bgrow\b|\bcode review", "mentor team members"),
    ("operations", "Operations, troubleshooting and on-call", r"(?i)\bon[- ]call|\bincident|\btroubleshoot|\broot cause|\bdebug|\bsla\b|\breliab|\boperational\b|\boperat(?:e|es|ed|ing)\b|\bmaintain|\bmainten", "troubleshoot production issues"),
    ("architecture", "Architecture and technology decisions", r"(?i)\barchitect|\btechnical strategy|\bevaluate\b|\btechnology (?:selection|choices|roadmap)|\bsystem design|\bdesign\b|\broadmap", "design the data architecture"),
    ("ownership", "End-to-end ownership", r"(?i)\bend[- ]to[- ]end\b|\bownership\b|\bown\b", "own pipelines end-to-end"),
)

@dataclass(frozen=True)
class Compiled:
    entry: Entry
    rx: re.Pattern
    context_rx: re.Pattern | None
    not_rx: re.Pattern | None


def compile_entry(entry: Entry) -> Compiled:
    return Compiled(entry, re.compile(entry.pattern), re.compile(entry.context) if entry.context else None,
                    re.compile(entry.not_) if entry.not_ else None)


COMPILED: tuple[Compiled, ...] = tuple(compile_entry(e) for e in ENTRIES)
RESPONSIBILITIES: tuple[tuple[str, str, re.Pattern, str], ...] = tuple(
    (code, label, re.compile(rx), example) for code, label, rx, example in RESPONSIBILITY_GROUPS
)
BY_NAME: dict[str, Entry] = {}
for _e in ENTRIES:
    BY_NAME.setdefault(_e.name, _e)

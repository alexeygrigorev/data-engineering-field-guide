# Current requirements: generated tables for snapshot 2026-12-05

Analysis set: 851 core individual-contributor postings with readable text. Every percentage below has this denominator unless a row says otherwise. Small cells are flagged in the CSV files.

## Denominators

- 2878: listing cards (one per search hit, repeats included) (every card on every walked page)
- 2406: distinct job ids in the listings (a card found by several searches is one id)
- 1157: ids dropped by the title policy (never fetched; rule ids in the coverage report)
- 1249: ids kept as core or adjacent (fetched in the detail crawl)
- 1219: primary postings after cross-posting dedup (30 later copies set aside)
- 1216: postings with a description (0 without text, 3 too short)
- 934: usable core postings (title policy core and readable text)
- -74: minus management titles (people-management roles such as Manager, Data Engineer)
- -9: minus talent-pool ads (collects candidates, not an open role)
- 851: analysis set (core individual-contributor postings in the all-visible tables)

## Requirements in postings still within their listed dates

Built In supplied a validity date on or after the snapshot date for 324 of the 851 analyzed postings. 527 had an earlier date and 0 had no usable date. These counts use calendar dates and include postings with a deadline on the collection day.

- Data pipelines was named in 267 of 324 postings (82.4%), including 152 in a mandatory context and 19 in a preferred context.
- Python was named in 239 of 324 postings (73.8%), including 186 in a mandatory context and 21 in a preferred context.
- SQL was named in 230 of 324 postings (71.0%), including 186 in a mandatory context and 14 in a preferred context.
- AWS was named in 158 of 324 postings (48.8%), including 97 in a mandatory context and 46 in a preferred context.
- Apache Spark was named in 115 of 324 postings (35.5%), including 69 in a mandatory context and 32 in a preferred context.
- Databricks was named in 110 of 324 postings (34.0%), including 69 in a mandatory context and 29 in a preferred context.
- Airflow was named in 103 of 324 postings (31.8%), including 55 in a mandatory context and 32 in a preferred context.
- Snowflake was named in 96 of 324 postings (29.6%), including 51 in a mandatory context and 30 in a preferred context.
- dbt was named in 91 of 324 postings (28.1%), including 50 in a mandatory context and 23 in a preferred context.


## Most mentioned tools and platforms in all visible postings

Mention count, share of the analysis set, and how many of those mentions sit in a mandatory or a preferred context.

- Python: 642 (75.4%; 95% interval 72.4% to 78.2%), mandatory in 491, preferred in 61, unspecified in 90
- SQL: 582 (68.4%; 95% interval 65.2% to 71.4%), mandatory in 454, preferred in 37, unspecified in 91
- AWS: 409 (48.1%; 95% interval 44.7% to 51.4%), mandatory in 254, preferred in 106, unspecified in 49
- CI/CD: 314 (36.9%; 95% interval 33.7% to 40.2%), mandatory in 176, preferred in 60, unspecified in 78
- Apache Spark: 308 (36.2%; 95% interval 33.0% to 39.5%), mandatory in 186, preferred in 74, unspecified in 48
- Airflow: 287 (33.7%; 95% interval 30.6% to 37.0%), mandatory in 158, preferred in 80, unspecified in 49
- Snowflake: 265 (31.1%; 95% interval 28.1% to 34.3%), mandatory in 163, preferred in 69, unspecified in 33
- dbt: 249 (29.3%; 95% interval 26.3% to 32.4%), mandatory in 143, preferred in 57, unspecified in 49
- Databricks: 248 (29.1%; 95% interval 26.2% to 32.3%), mandatory in 155, preferred in 68, unspecified in 25
- Microsoft Azure: 238 (28.0%; 95% interval 25.1% to 31.1%), mandatory in 160, preferred in 53, unspecified in 25
- Terraform / IaC: 218 (25.6%; 95% interval 22.8% to 28.7%), mandatory in 114, preferred in 60, unspecified in 44
- Google Cloud (GCP): 215 (25.3%; 95% interval 22.5% to 28.3%), mandatory in 121, preferred in 64, unspecified in 30
- Kafka: 203 (23.9%; 95% interval 21.1% to 26.8%), mandatory in 105, preferred in 63, unspecified in 35
- Kubernetes: 174 (20.4%; 95% interval 17.9% to 23.3%), mandatory in 92, preferred in 53, unspecified in 29
- BigQuery: 156 (18.3%; 95% interval 15.9% to 21.1%), mandatory in 88, preferred in 34, unspecified in 34
- PostgreSQL: 145 (17.0%; 95% interval 14.7% to 19.7%), mandatory in 84, preferred in 28, unspecified in 33
- Docker / containers: 141 (16.6%; 95% interval 14.2% to 19.2%), mandatory in 82, preferred in 32, unspecified in 27
- Git: 126 (14.8%; 95% interval 12.6% to 17.4%), mandatory in 89, preferred in 15, unspecified in 22
- Amazon S3: 115 (13.5%; 95% interval 11.4% to 16.0%), mandatory in 72, preferred in 18, unspecified in 25
- Redshift: 115 (13.5%; 95% interval 11.4% to 16.0%), mandatory in 66, preferred in 34, unspecified in 15
- Java: 113 (13.3%; 95% interval 11.2% to 15.7%), mandatory in 87, preferred in 12, unspecified in 14
- Dagster: 108 (12.7%; 95% interval 10.6% to 15.1%), mandatory in 60, preferred in 32, unspecified in 16
- Other model APIs (Anthropic, Gemini, Mistral, Cohere): 94 (11.0%; 95% interval 9.1% to 13.3%), mandatory in 36, preferred in 25, unspecified in 33
- Delta Lake: 82 (9.6%; 95% interval 7.8% to 11.8%), mandatory in 50, preferred in 23, unspecified in 9
- Scala: 80 (9.4%; 95% interval 7.6% to 11.5%), mandatory in 60, preferred in 11, unspecified in 9
- Apache Flink: 78 (9.2%; 95% interval 7.4% to 11.3%), mandatory in 40, preferred in 22, unspecified in 16
- Apache Iceberg: 75 (8.8%; 95% interval 7.1% to 10.9%), mandatory in 38, preferred in 22, unspecified in 15
- Power BI: 72 (8.5%; 95% interval 6.8% to 10.5%), mandatory in 40, preferred in 20, unspecified in 12
- JavaScript / TypeScript: 66 (7.8%; 95% interval 6.1% to 9.7%), mandatory in 33, preferred in 10, unspecified in 23
- Go: 64 (7.5%; 95% interval 5.9% to 9.5%), mandatory in 37, preferred in 12, unspecified in 15

## Skills and practices named

- Data pipelines: 674 (79.2%), mandatory in 382, preferred in 53
- Stakeholder collaboration: 603 (70.9%), mandatory in 241, preferred in 25
- Documentation / best practices: 589 (69.2%), mandatory in 228, preferred in 50
- Artificial intelligence: 574 (67.5%), mandatory in 237, preferred in 106
- Cloud (any): 553 (65.0%), mandatory in 355, preferred in 88
- Architecture: 497 (58.4%), mandatory in 197, preferred in 28
- Communication: 488 (57.3%), mandatory in 349, preferred in 32
- End-to-end ownership: 481 (56.5%), mandatory in 202, preferred in 18
- Data quality: 432 (50.8%), mandatory in 182, preferred in 23
- Mentoring and leadership: 428 (50.3%), mandatory in 181, preferred in 21
- Operations / troubleshooting / on-call: 377 (44.3%), mandatory in 142, preferred in 22
- Software engineering practices: 347 (40.8%), mandatory in 212, preferred in 22
- Real-time / streaming: 342 (40.2%), mandatory in 141, preferred in 78
- Data modeling: 341 (40.1%), mandatory in 259, preferred in 25
- Orchestration: 341 (40.1%), mandatory in 176, preferred in 75
- ETL / ELT: 325 (38.2%), mandatory in 197, preferred in 26
- Testing: 325 (38.2%), mandatory in 149, preferred in 18
- Data governance: 295 (34.7%), mandatory in 112, preferred in 71
- Machine learning: 287 (33.7%), mandatory in 98, preferred in 81
- Data security and privacy: 269 (31.6%), mandatory in 108, preferred in 65

Context labels: 82.3% of 8178 tool mentions carry a mandatory or preferred label (4834 mandatory, 1893 preferred, 1451 unspecified only).

## Data-engineer titles and software-engineer titles

The collector's title policy has two kinds of core titles: data engineer titles (rules C1, C3, C4) and 'engineer, data' titles (rule C2, mostly software engineers on a data platform). The hand check of the title policy found the second kind debatable, so the main tools are shown for each rule.

- C1-data-engineer: 665 postings (78.1% of the analysis set)
- C2-engineer-data: 168 postings (19.7% of the analysis set)
- C3-data-platform-infra-pipeline-eng: 1 postings (0.1% of the analysis set)
- C4-etl-bigdata: 17 postings (2.0% of the analysis set)
- Python: C1 541 (81.4%), C2 94 (56.0%), C3 1 (100.0%), C4 6 (35.3%)
- SQL: C1 516 (77.6%), C2 62 (36.9%), C3 1 (100.0%), C4 3 (17.6%)
- AWS: C1 336 (50.5%), C2 69 (41.1%), C3 0 (0.0%), C4 4 (23.5%)
- CI/CD: C1 267 (40.2%), C2 43 (25.6%), C3 1 (100.0%), C4 3 (17.6%)
- Apache Spark: C1 259 (38.9%), C2 43 (25.6%), C3 0 (0.0%), C4 6 (35.3%)
- Airflow: C1 248 (37.3%), C2 36 (21.4%), C3 1 (100.0%), C4 2 (11.8%)
- Snowflake: C1 226 (34.0%), C2 38 (22.6%), C3 1 (100.0%), C4 0 (0.0%)
- dbt: C1 217 (32.6%), C2 31 (18.5%), C3 0 (0.0%), C4 1 (5.9%)
- Databricks: C1 214 (32.2%), C2 30 (17.9%), C3 0 (0.0%), C4 4 (23.5%)
- Microsoft Azure: C1 211 (31.7%), C2 22 (13.1%), C3 0 (0.0%), C4 5 (29.4%)

## Seniority (from the title)

- intern: 6 (0.7%), median stated minimum 1 years
- junior: 12 (1.4%), median stated minimum 2 years
- mid: 5 (0.6%), median stated minimum 2 years
- senior: 291 (34.2%), median stated minimum 5 years
- staff+: 138 (16.2%), median stated minimum 7 years
- lead: 54 (6.3%), median stated minimum 5 years
- management: 0 (0.0%)
- unmarked: 345 (40.5%), median stated minimum 3 years

## Years of experience

- not stated: 286 (33.6% of the analysis set)
- 1-2: 103 (12.1% of the analysis set), 18.2% of postings that state a number
- 3-5: 317 (37.3% of the analysis set), 56.1% of postings that state a number
- 6-8: 111 (13.0% of the analysis set), 19.6% of postings that state a number
- 9+: 32 (3.8% of the analysis set), 5.7% of postings that state a number
- 0 or other: 2 (0.2% of the analysis set), 0.4% of postings that state a number

## Geography

- search city (a posting found by several cities counts in each), New York: 572 (67.2%)
- search city (a posting found by several cities counts in each), London: 218 (25.6%)
- search city (a posting found by several cities counts in each), Berlin: 57 (6.7%)
- search city (a posting found by several cities counts in each), Amsterdam: 34 (4.0%)
- country of the posting location, USA: 542 (63.7%)
- country of the posting location, GBR: 188 (22.1%)
- country of the posting location, DEU: 42 (4.9%)
- country of the posting location, CAN: 22 (2.6%)
- country of the posting location, NLD: 20 (2.4%)
- country of the posting location, GRC: 11 (1.3%)
- country of the posting location, POL: 3 (0.4%)
- country of the posting location, ESP: 3 (0.4%)
- country of the posting location, IRL: 2 (0.2%)
- country of the posting location, MAR: 2 (0.2%)
- country of the posting location, SWE: 2 (0.2%)
- country of the posting location, LUX: 2 (0.2%)
- country of the posting location, MYS: 1 (0.1%)
- country of the posting location, CHL: 1 (0.1%)
- country of the posting location, IND: 1 (0.1%)
- country of the posting location, PAN: 1 (0.1%)
- country of the posting location, ROU: 1 (0.1%)
- country of the posting location, VAT: 1 (0.1%)
- country of the posting location, ISR: 1 (0.1%)
- country of the posting location, PRT: 1 (0.1%)
- country of the posting location, FRA: 1 (0.1%)
- country of the posting location, AUT: 1 (0.1%)
- country of the posting location, MEX: 1 (0.1%)
- country of the posting location, CHE: 1 (0.1%)
- remote flag, remote: 444 (52.2%)
- remote flag, not remote: 407 (47.8%)
- multi-location posting, one location: 641 (75.3%)
- multi-location posting, several locations: 210 (24.7%)
- work authorization or relocation mentioned, not mentioned: 726 (85.3%)
- work authorization or relocation mentioned, mentioned: 125 (14.7%)

## Responsibility patterns (tentative: keyword groups found in the responsibilities section)

745 of 851 postings have a responsibilities section; the others are matched on the whole description and counted separately in the CSV.

- Build and maintain data pipelines: 627 (73.7%)
- Data modeling and schema design: 330 (38.8%)
- Data warehouse and lakehouse development: 369 (43.4%)
- Orchestration and scheduling: 347 (40.8%)
- Data ingestion and integration: 548 (64.4%)
- Data quality, testing and monitoring: 683 (80.3%)
- Data governance, catalog and lineage: 439 (51.6%)
- Performance and cost optimization: 586 (68.9%)
- Real-time and streaming data: 199 (23.4%)
- Cloud infrastructure and platform engineering: 676 (79.4%)
- Data security and privacy: 359 (42.2%)
- Support machine learning and AI workloads: 434 (51.0%)
- Analytics, BI and reporting support: 544 (63.9%)
- Stakeholder collaboration and communication: 647 (76.0%)
- Documentation and standards: 547 (64.3%)
- Mentoring and technical leadership: 492 (57.8%)
- Operations, troubleshooting and on-call: 684 (80.4%)
- Architecture and technology decisions: 689 (81.0%)
- End-to-end ownership: 427 (50.2%)

## Cloud platforms

- AWS: named in 409 (48.1%); named or implied by a first-party service in 448 (52.6%)
- Azure: named in 238 (28.0%); named or implied by a first-party service in 271 (31.8%)
- GCP: named in 215 (25.3%); named or implied by a first-party service in 298 (35.0%)

## Adjacent roles kept apart from the core figures

- A0-stack-specific: 7 postings, for example Senior Lead Software Engineer - Market Data - AWS / Snowflake | JAVA and Scala/ Apache Spark developer . | Java developer with Scala/Spark
- A1-data-eng-management: 72 postings, for example Data Engineering Manager | Senior Product Manager, Data Platform | Head of Data Platform
- A2-analytics-bi-engineer: 128 postings, for example Senior Analytics Engineer | Analytics Engineer | Principal Analytics Engineer
- A3-data-architect: 27 postings, for example Data Architect | Data Modeler | Data Architect, Next Platform
- A4-database-engineer: 8 postings, for example Database Architect | Database Administrator (DBA) | Database Engineer - Forward Deployed
- A5-ml-data-platform: 5 postings, for example Senior Data & AI Platform Engineer | Data & AI Platform Engineer | Senior Data & AI Platform Engineer Remote (m/f/d)
- A6-data-platform-role: 35 postings, for example Data Platform Architect | Senior Test Engineer – Cloud & Data Platforms | Senior Systems Administrator / Data Platform SME

## Coverage

Coverage check for snapshot 2026-12-05: usable with caveats.

- WARN: Site cap suspected (about 40 pages) for: newyork/Data Engineer (39 pages, 927 ids). The search probably has more results than Built In served, so that city is under-covered and ordered by the site's ranking.
- OK: All 20 (city, query) walks completed; 2878 results counted across queries, including IDs seen in more than one query.
- OK: 1216 of 1219 primary postings are usable (99.8%); 3 fetched texts are under 200 characters and are excluded.
- OK: 827 of 934 postings (88.5%) have a requirements heading, 489 (52.4%) a nice-to-have heading, 821 (87.9%) a responsibilities heading.
- OK: 11 postings (1.2%) have no mandatory or preferred marker anywhere; their mentions count as unspecified.
- OK: 82.5% of tool mentions carry a mandatory or preferred label (5257 mandatory, 2089 preferred, 1557 unspecified only).
- WARN: New York accounts for 640 of 964 city-tagged core postings (66.4%). A pooled rate is mostly that city's rate; use the per-city table.
- OK: 604 employers for 851 postings; the largest has 1.3%, the ten largest 8.1%. 462 employers have one posting.
- WARN: 17 postings share company and title with another posting (15 pairs); each counts once, so an employer that repeats a wording is weighted more than once.
- OK: 9 talent-pool ads removed from core; 74 management-titled postings are reported separately.
- OK: Crawl complete for this snapshot: all 1219 primary postings were fetched; 3 texts are too short to use.
- OK: 1216 of 1216 usable postings carry a posting date, from 2025-05-08 to 2026-12-05; 0 carry none.
- OK: The current titles.py reproduces every stored label (1216 usable postings checked).

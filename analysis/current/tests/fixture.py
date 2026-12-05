"""A small synthetic collector snapshot with hand-written postings.

The files have the shape the collector publishes; every description is written
for these tests, so nothing here quotes a real posting.
"""
from __future__ import annotations

import gzip
import json
from pathlib import Path

POSTINGS = [
    # id, title, company, role_class, title_rule, cities, queries, detail_status, description html
    ("101", "Senior Data Engineer", "Northwind Analytics", "core", "C1-data-engineer", "london", "Data Engineer", "ok", """
<h2>About the role</h2><p>We are looking for a senior data engineer to join our platform team.</p>
<h2>What you'll do</h2><ul><li>Build and maintain data pipelines with Airflow and dbt</li>
<li>Design dimensional data models in Snowflake</li></ul>
<h2>What you'll need</h2><ul><li>5+ years of experience in data engineering</li>
<li>Strong SQL and Python</li><li>Experience with AWS (S3, Glue)</li></ul>
<h2>Nice to have</h2><ul><li>Knowledge of Databricks is a plus</li><li>Spark streaming</li></ul>
<p>We offer flexible working and 30 days of holiday after 10 years with us.</p>"""),
    ("102", "Data Engineer", "Harbour Freight", "core", "C1-data-engineer", "berlin|amsterdam", "Data Engineer|ETL", "ok", """
<p>Data Engineer</p><p>We need someone who can own our Azure Data Factory pipelines. Ideally you know Databricks.
Python is required; Spark is a plus. You will have worked with stakeholders for three years.</p>"""),
    ("103", "Manager, Data Engineer", "Globex", "core", "C1-data-engineer", "newyork", "Data Engineer", "ok", """
<h2>Requirements</h2><ul><li>8+ years of experience with SQL and people management</li></ul>"""),
    ("104", "Analytics Engineer", "Initech", "adjacent", "A2-analytics-bi-engineer", "london", "Analytics Engineer", "ok", """
<h2>What you bring</h2><ul><li>3 years of dbt and SQL</li></ul>"""),
    ("105", "Data Engineer (Talent Pool)", "Staffing Partners", "core", "C1-data-engineer", "london", "Data Engineer", "ok", """
<p>Please note: This is not a live vacancy. By applying, you're expressing interest in future opportunities.</p>
<h2>Requirements</h2><ul><li>Python and SQL</li></ul>"""),
    ("106", "Data Engineer II", "Umbrella Health", "core", "C1-data-engineer", "newyork", "Data Engineer", "ok", """
<h2>Qualifications</h2><ul><li>2-3 years of experience with SQL</li><li>Familiarity with Kafka is a bonus</li></ul>"""),
    ("107", "Data Engineer", "Rekall", "core", "C1-data-engineer", "berlin", "ETL", "ok", """
<p>We spark joy. Ready to go. Join our R&amp;D team. That is the tip of the iceberg.
We use snowflake schema design and oak parquet flooring. JavaScript developer. NoSQL stores.</p>
<h2>Technical skills</h2><ul><li>Python, R, and SQL</li><li>Golang</li></ul>"""),
    ("108", "Lead Data Engineer", "Wayne Logistics", "core", "C1-data-engineer", "amsterdam", "Data Engineer", "ok", """
<h2>Responsibilities</h2><ul><li>Mentor two engineers and own the data warehouse</li></ul>"""),
    ("109", "Graduate Data Engineer", "Stark Industries", "core", "C1-data-engineer", "london", "Data Engineer", "ok", """
<h2>What you'll need</h2><ul><li>A degree and some SQL</li></ul>"""),
    ("110", "Data Engineer", "Hooli", "core", "C1-data-engineer", "newyork", "Data Engineer", "error: HTTP 500", ""),
    ("111", "Data Engineer", "Pied Piper", "core", "C1-data-engineer", "newyork", "Data Engineer", "ok", "<p>Too short.</p>"),
]

CARDS = [
    # id, title, company, city, query, page
    ("101", "Senior Data Engineer", "Northwind Analytics", "london", "Data Engineer", 1),
    ("101", "Senior Data Engineer", "Northwind Analytics", "london", "Data Engineering", 1),
    ("102", "Data Engineer", "Harbour Freight", "berlin", "Data Engineer", 1),
    ("102", "Data Engineer", "Harbour Freight", "amsterdam", "Data Engineer", 1),
    ("103", "Manager, Data Engineer", "Globex", "newyork", "Data Engineer", 1),
    ("104", "Analytics Engineer", "Initech", "london", "Analytics Engineer", 1),
    ("105", "Data Engineer (Talent Pool)", "Staffing Partners", "london", "Data Engineer", 2),
    ("106", "Data Engineer II", "Umbrella Health", "newyork", "Data Engineer", 1),
    ("107", "Data Engineer", "Rekall", "berlin", "ETL", 1),
    ("108", "Lead Data Engineer", "Wayne Logistics", "amsterdam", "Data Engineer", 1),
    ("109", "Graduate Data Engineer", "Stark Industries", "london", "Data Engineer", 2),
    ("110", "Data Engineer", "Hooli", "newyork", "Data Engineer", 2),
    ("111", "Data Engineer", "Pied Piper", "newyork", "Data Engineer", 2),
    ("201", "Data Scientist", "Soylent", "london", "Data Engineer", 1),
    ("202", "Machine Learning Engineer", "Cyberdyne", "london", "Data Engineer", 1),
]
EXCLUDED = [("201", "Data Scientist", "Soylent", "london", "X1-analyst-scientist"),
            ("202", "Machine Learning Engineer", "Cyberdyne", "london", "X0-no-data-engineering-term")]

COVERAGE = [
    {"city": "london", "query": "Data Engineer", "pages_fetched": 3, "cards": 7, "unique_ids": 7, "status": "complete", "error": None},
    {"city": "london", "query": "Data Engineering", "pages_fetched": 2, "cards": 1, "unique_ids": 1, "status": "complete", "error": None},
    {"city": "london", "query": "Analytics Engineer", "pages_fetched": 2, "cards": 1, "unique_ids": 1, "status": "complete", "error": None},
    {"city": "berlin", "query": "Data Engineer", "pages_fetched": 2, "cards": 1, "unique_ids": 1, "status": "complete", "error": None},
    {"city": "berlin", "query": "ETL", "pages_fetched": 2, "cards": 1, "unique_ids": 1, "status": "complete", "error": None},
    {"city": "amsterdam", "query": "Data Engineer", "pages_fetched": 2, "cards": 2, "unique_ids": 2, "status": "complete", "error": None},
    {"city": "newyork", "query": "Data Engineer", "pages_fetched": 3, "cards": 5, "unique_ids": 5, "status": "complete", "error": None},
]


def detail_record(job_id: str, html: str, locations: list[str]) -> dict:
    return dict(zip(DETAIL_KEYS, [job_id, f"https://builtin.com/job/x/{job_id}", "2026-12-05T10:00:00Z", "", "", "2026-11-20", "",
                                  locations, False, [], "FULL_TIME", "Software", None, html]))


# Column order of job-market/data/<date>/postings_dedup.csv. tests/test_pipeline.py
# checks this against the real file when a snapshot is present.
POSTING_COLUMNS = ["id", "source", "link", "scraped_date", "title", "company", "role_class", "title_rule", "date_posted_raw",
                   "valid_through_raw", "search_cities", "locations", "in_city_location_match", "location_overlap", "remote",
                   "card_work_type", "employment_type", "industry", "salary_raw", "has_description", "detail_status",
                   "search_queries", "dedup_group_size", "is_primary", "duplicate_of"]
DETAIL_KEYS = ["id", "link", "fetched_at", "title", "company", "date_posted_raw", "valid_through_raw", "locations", "remote",
               "applicant_countries", "employment_type", "industry", "salary", "description_html"]
CARD_KEYS = ["id", "title", "link", "company", "card_location", "card_work_type", "search_city", "search_query", "page", "scraped_date"]


def write_snapshot(root: Path, complete: bool = True) -> Path:
    data = root / "job-market" / "data" / "2026-12-05"
    data.mkdir(parents=True)
    fields = POSTING_COLUMNS
    import csv
    with (data / "postings_dedup.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for job_id, title, company, cls, rule, cities, queries, status, html in POSTINGS:
            fetched = status == "ok" and (complete or job_id < "106")
            # a failed fetch stays failed; a crawl still running leaves the rest unfetched
            csv_status = status if status.startswith("error") else ("ok" if fetched else "not-fetched")
            cities_list = cities.split("|")
            writer.writerow({
                "id": job_id, "source": "Built In", "link": f"https://builtin.com/job/x/{job_id}", "scraped_date": "2026-12-05",
                "title": title, "company": company, "role_class": cls, "title_rule": rule, "date_posted_raw": "",
                "valid_through_raw": "", "search_cities": cities, "locations": "",
                "in_city_location_match": "|".join(cities_list[:1]), "location_overlap": int(len(cities_list) > 1),
                "remote": 0, "card_work_type": "", "employment_type": "", "industry": "", "salary_raw": "",
                "has_description": int(fetched), "detail_status": csv_status,
                "search_queries": queries, "dedup_group_size": 1, "is_primary": 1, "duplicate_of": "",
            })
    with (data / "descriptions.jsonl.gz").open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
            for job_id, title, company, cls, rule, cities, queries, status, html in POSTINGS:
                if status == "ok" and (complete or job_id < "106"):
                    gz.write((json.dumps({"id": job_id, "description_html": html}) + "\n").encode())
    with (data / "detail.jsonl").open("w", encoding="utf-8") as fh:
        for job_id, title, company, cls, rule, cities, queries, status, html in POSTINGS:
            if status == "ok" and (complete or job_id < "106"):
                loc = {"london": ["London, England, GBR"], "berlin": ["Berlin, Berlin, DEU"], "amsterdam": ["Amsterdam, North Holland, NLD"],
                       "newyork": ["New York, New York, USA"]}[cities.split("|")[0]]
                fh.write(json.dumps(detail_record(job_id, html, loc)) + "\n")
    with (data / "listing_cards.jsonl").open("w", encoding="utf-8") as fh:
        for job_id, title, company, city, query, page in CARDS:
            fh.write(json.dumps(dict(zip(CARD_KEYS, [job_id, title, f"https://builtin.com/job/x/{job_id}", company, "", "",
                                                  city, query, page, "2026-12-05"]))) + "\n")
    (data / "coverage_listing.json").write_text(json.dumps(COVERAGE), encoding="utf-8")
    with (data / "excluded_hits.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["id", "title", "company", "search_cities", "rule", "link"])
        for job_id, title, company, city, rule in EXCLUDED:
            writer.writerow([job_id, title, company, city, rule, f"https://builtin.com/job/x/{job_id}"])
    return data


POLICY = '''
import re
RULES = [
    ("X1-analyst-scientist", "excluded", r"\\bdata (analyst|scientist)\\b"),
    ("C1-data-engineer", "core", r"\\bdata\\s+engineer"),
    ("A2-analytics-bi-engineer", "adjacent", r"\\banalytics\\s+engineer\\b"),
]


def classify(title):
    t = " ".join((title or "").lower().split())
    for rule, cls, rx in RULES:
        if re.search(rx, t):
            return cls, rule
    return "excluded", "X0-no-data-engineering-term"
'''

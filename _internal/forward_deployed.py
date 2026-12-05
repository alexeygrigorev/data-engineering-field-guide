"""Export FDE matches from the existing snapshot and historical datasets."""
import csv
import gzip
import html
import json
import re
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
DATE = "2026-12-05"
TERM = re.compile(r"forward[\s\-‐‑–—]+deploy(?:ed|ment|ing)?\b|\bFDEs?\b", re.I)
# Reviewed against the original descriptions. These passages describe this job.
SELF_DESCRIBED = {"12066201", "12593456", "12593463", "12861383"}
FIELDS = (
    "source", "job_id", "company", "title", "posted_date", "coverage", "role",
    "family", "fde_title", "fde_description", "customer_integration_proxy", "url",
)


def jsonl(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def snapshot():
    source = ROOT / "job-market" / "data" / DATE
    structured = ROOT / "job-market" / "data_structured" / DATE
    cards = {row["id"]: row for row in jsonl(source / "listing_cards.jsonl")}
    detail = {row["id"]: row for row in jsonl(source / "detail.jsonl")}
    with (structured / "index.csv").open(encoding="utf-8", newline="") as file:
        index = {row["job_id"]: row for row in csv.DictReader(file)}
    with (source / "excluded_hits.csv").open(encoding="utf-8", newline="") as file:
        excluded = {row["id"] for row in csv.DictReader(file)}
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    for job_id, card in sorted(cards.items(), key=lambda item: int(item[0])):
        page = detail.get(job_id, {})
        row = index.get(job_id, {})
        title = page.get("title") or card["title"]
        title_match = bool(TERM.search(title) or TERM.search(card["title"]))
        text = html.unescape(re.sub(r"<[^>]+>", " ", page.get("description_html") or ""))
        mention = (
            "self_described" if job_id in SELF_DESCRIBED else
            "mention" if TERM.search(text) else ""
        )
        proxy = False
        if row.get("family") == "data_integration_and_migration":
            position = yaml.load(
                (structured / row["yaml_file"]).read_text(encoding="utf-8"), Loader=loader
            )["position"]
            proxy = position["management"] != "manages_people" and position["customer_facing"] == "customer_facing"
        if title_match or mention or proxy:
            yield dict(
                source="builtin_snapshot", job_id=job_id, company=card["company"], title=title,
                posted_date=(page.get("date_posted_raw") or "")[:10],
                coverage=row.get("coverage") or ("title_screen_excluded" if job_id in excluded else "unstructured"),
                role=row.get("role_type", ""), family=row.get("family", ""),
                fde_title=int(title_match), fde_description=mention,
                customer_integration_proxy=int(proxy), url=card["link"],
            )


def historical():
    for name in ("builtin_archive_de_clean", "hn_whoishiring_de_clean"):
        for row in jsonl(ROOT / "trends" / "data" / f"{name}.jsonl.gz"):
            if not "2025-11" <= (row.get("posted_month") or "") <= "2026-11":
                continue
            title_match = bool(TERM.search(row["title"]))
            mention = "mention" if TERM.search(row.get("description") or "") else ""
            if title_match or mention:
                yield dict(
                    source=row["provider"], job_id=row["job_id"], company=row["company"], title=row["title"],
                    posted_date=row["posted_date"], coverage="historical", role=row["role"], family="",
                    fde_title=int(title_match), fde_description=mention, customer_integration_proxy="", url=row["url"],
                )


if __name__ == "__main__":
    path = ROOT / "analysis" / "current" / "output" / DATE / "forward_deployed.csv"
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(snapshot())
        writer.writerows(historical())

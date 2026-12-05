#!/usr/bin/env python3
"""Convert one collector snapshot into one raw YAML file per posting.

Mechanical step before the LLM extraction. No model, no network. It reads the
published collector files in job-market/data/<date>/ and writes

  job-market/data_raw/<date>/<job_id>_<company>_<title>.yaml   one per title-screened record
  job-market/data_raw/<date>/manifest.json                     counts, hashes and audits

The folder layout, the file name pattern and the `job_id` key match the
sibling AI Engineering Field Guide, so job_id joins and date folders line up.
The record keeps every collected field: the title-screen class and rule, the
dates exactly as Built In served them, locations, search provenance, dedup
fields and the source link. The description is converted from HTML to text
with the same function the analysis loader uses; the SHA-256 of the original
HTML ties each record to descriptions.jsonl.gz.

  python _internal/raw_yaml.py build 2026-12-05    write the files
  python _internal/raw_yaml.py check 2026-12-05    rebuild in memory and compare; exit 1 on any difference
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis" / "current"))
from pipeline.loader import html_to_text  # noqa: E402  the analysis loader's HTML-to-text
from common import (DATA_DIR, RAW_DIR, as_of_status, atomic_write_text, dump_yaml, sha256_bytes,  # noqa: E402
                    sha256_file)

SOURCE = "Built In"
MIN_DESCRIPTION_CHARS = 200  # same threshold as the analysis loader
RAW_SCHEMA_VERSION = 1


def file_stem(job_id: str, company: str, title: str) -> str:
    """`<job_id>_<company>_<title>` reduced to ASCII; the id keeps it unique."""
    def clean(text: str) -> str:
        ascii_text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
        return re.sub(r"[^A-Za-z0-9]+", "_", ascii_text).strip("_")
    return f"{job_id}_{clean(company)}_{clean(title)}".strip("_")[:110].rstrip("_")


def _split(value: str) -> list[str]:
    return [v for v in (value or "").split("|") if v]


# ---------- sources ----------

def read_sources(date: str) -> dict:
    d = DATA_DIR / date
    with gzip.open(d / "postings.csv.gz", "rt", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    detail = {}
    with (d / "detail.jsonl").open(encoding="utf-8", newline="") as f:  # iterate on \n only, not U+2028
        detail_lines = list(f)
    for line in detail_lines:
        if line.strip():
            rec = json.loads(line)
            detail[rec["id"]] = rec
    html = {}
    with gzip.open(d / "descriptions.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            html[rec["id"]] = rec["description_html"]
    with (d / "excluded_hits.csv").open(encoding="utf-8", newline="") as f:
        excluded = list(csv.DictReader(f))
    with (d / "listing_cards.jsonl").open(encoding="utf-8", newline="") as f:
        cards = [json.loads(x) for x in f if x.strip()]
    return {"rows": rows, "detail": detail, "html": html, "excluded": excluded, "cards": cards}


def raw_record(row: dict, detail: dict, html: str, date: str) -> dict:
    """One raw posting record. Source values are kept as served; nothing is inferred."""
    text = html_to_text(html)
    rec = {
        "job_id": row["id"],
        "title": row["title"],
        "company": row["company"],
        "source": row["source"],
        "url": row["link"],
        "scraped_date": row["scraped_date"],
        "fetched_at": detail.get("fetched_at"),
        # title screen, a collection decision made from the title alone
        "role_class": row["role_class"],
        "title_rule": row["title_rule"],
        # dates exactly as Built In served them
        "date_posted": row["date_posted_raw"] or None,
        "valid_through": row["valid_through_raw"] or None,
        "locations": detail.get("locations") or _split(row["locations"]),
        "remote": bool(detail.get("remote")),
        "applicant_countries": detail.get("applicant_countries") or [],
        "work_type": row["employment_type"] or None,
        "card_work_type": row["card_work_type"] or None,
        "industry": detail.get("industry") or row["industry"] or None,  # a list or a string, as served
        "salary": detail.get("salary"),
        # search provenance
        "search_cities": _split(row["search_cities"]),
        "search_queries": _split(row["search_queries"]),
        "in_city_location_match": _split(row["in_city_location_match"]),
        "location_overlap": row["location_overlap"] == "1",
        # cross-posting dedup, decided by collection
        "dedup_group_size": int(row["dedup_group_size"]),
        "is_primary": row["is_primary"] == "1",
        "duplicate_of": row["duplicate_of"] or None,
        "detail_status": row["detail_status"],
        "description_html_sha256": sha256_bytes(html.encode("utf-8")),
        "description_chars": len(text),
        "description": text,
    }
    return rec


def build_records(date: str, src: dict) -> list[tuple[str, dict]]:
    out = []
    for row in src["rows"]:
        jid = row["id"]
        out.append((file_stem(jid, row["company"], row["title"]) + ".yaml",
                    raw_record(row, src["detail"][jid], src["html"][jid], date)))
    out.sort(key=lambda x: (int(x[1]["job_id"]), x[0]))
    return out


def audit_sources(date: str, src: dict) -> dict:
    """Facts the conversion must preserve. Each failure is listed, never silently fixed."""
    problems = []
    row_ids = [r["id"] for r in src["rows"]]
    if len(row_ids) != len(set(row_ids)):
        problems.append("duplicate ids in postings.csv.gz")
    for jid in row_ids:
        if jid not in src["detail"]:
            problems.append(f"{jid}: no detail record")
        elif jid not in src["html"]:
            problems.append(f"{jid}: no description in descriptions.jsonl.gz")
        elif src["detail"][jid]["description_html"] != src["html"][jid]:
            problems.append(f"{jid}: detail.jsonl and descriptions.jsonl.gz differ")
    excluded_ids = {r["id"] for r in src["excluded"]}
    if excluded_ids & set(row_ids):
        problems.append("ids both excluded and kept")
    card_ids = {c["id"] for c in src["cards"]}
    if card_ids != excluded_ids | set(row_ids):
        problems.append("listing card ids differ from kept + excluded ids")
    return {"problems": problems, "kept_ids": len(row_ids), "excluded_ids": len(excluded_ids),
            "listing_card_unique_ids": len(card_ids), "listing_cards": len(src["cards"])}


def manifest(date: str, src: dict, records: list[tuple[str, dict]]) -> dict:
    audit = audit_sources(date, src)
    primary = [r for _, r in records if r["is_primary"]]
    eligible = [r for r in primary if r["description_chars"] >= MIN_DESCRIPTION_CHARS]
    def status_counts(rs):
        return dict(sorted(Counter(as_of_status(r["valid_through"], date) for r in rs).items()))
    files = {name: sha256_file(DATA_DIR / date / name) for name in
             ("postings.csv.gz", "detail.jsonl", "descriptions.jsonl.gz", "excluded_hits.csv", "listing_cards.jsonl")}
    return {
        "raw_schema_version": RAW_SCHEMA_VERSION,
        "date": date,
        "as_of": date,
        "source": SOURCE,
        "inputs_sha256": files,
        "records": len(records),
        "by_role_class": dict(sorted(Counter(r["role_class"] for _, r in records).items())),
        "primary": len(primary),
        "set_aside_cross_postings": len(records) - len(primary),
        "short_description_primary": len(primary) - len(eligible),
        "extractable": len(eligible),
        "exclusion_audit": {
            "listing_cards": audit["listing_cards"],
            "distinct_listing_ids": audit["listing_card_unique_ids"],
            "title_screen_kept": audit["kept_ids"],
            "title_screen_excluded": audit["excluded_ids"],
            "excluded_by_rule": dict(sorted(Counter(r["rule"] for r in src["excluded"]).items())),
            "excluded_hits_file": "job-market/data/%s/excluded_hits.csv" % date,
            "note": "Excluded ids get no YAML. excluded_hits.csv lists each with its rule and link.",
        },
        "valid_through_coverage": {
            "rule": "valid_through date on or after as_of; the time of day is ignored",
            "all_records": status_counts([r for _, r in records]),
            "primary": status_counts(primary),
            "extractable": status_counts(eligible),
            "extractable_by_role_class": {
                cls: status_counts([r for r in eligible if r["role_class"] == cls])
                for cls in sorted({r["role_class"] for r in eligible})},
        },
        "audit_problems": audit["problems"],
    }


def render(date: str) -> tuple[dict[str, str], dict]:
    src = read_sources(date)
    records = build_records(date, src)
    names = [n for n, _ in records]
    if len(names) != len(set(names)):
        raise SystemExit("file name collision")
    files = {name: dump_yaml(rec) for name, rec in records}
    man = manifest(date, src, records)
    return files, man


def cmd_build(date: str) -> int:
    files, man = render(date)
    if man["audit_problems"]:
        print("source audit failed:", *man["audit_problems"][:10], sep="\n  ")
        return 1
    out = RAW_DIR / date
    out.mkdir(parents=True, exist_ok=True)
    keep = set(files) | {"manifest.json"}
    for stale in out.glob("*"):
        if stale.name not in keep and stale.suffix in (".yaml", ".json"):
            stale.unlink()
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    (out / "manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n",
                                       encoding="utf-8", newline="\n")
    print(f"wrote {len(files)} raw YAML files and manifest.json to {out}")
    return 0


def cmd_check(date: str) -> int:
    files, man = render(date)
    out = RAW_DIR / date
    problems = list(man["audit_problems"])
    on_disk = {p.name for p in out.glob("*.yaml")}
    problems += [f"missing {n}" for n in sorted(set(files) - on_disk)]
    problems += [f"unexpected {n}" for n in sorted(on_disk - set(files))]
    for name, text in files.items():
        p = out / name
        if p.exists() and p.read_bytes() != text.encode("utf-8"):
            problems.append(f"differs from rebuild: {name}")
    mp = out / "manifest.json"
    expected = json.dumps(man, indent=2, ensure_ascii=False) + "\n"
    if not mp.exists() or mp.read_bytes() != expected.encode("utf-8"):
        problems.append("manifest.json differs from rebuild")
    if problems:
        print(f"{len(problems)} problems", *problems[:20], sep="\n  ")
        return 1
    print(f"ok: {len(files)} raw YAML files match the rebuild")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["build", "check"])
    ap.add_argument("date")
    a = ap.parse_args(argv)
    return {"build": cmd_build, "check": cmd_check}[a.command](a.date)


if __name__ == "__main__":
    sys.exit(main())

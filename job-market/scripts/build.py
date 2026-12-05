#!/usr/bin/env python3
"""Merge listing cards + detail pages into the published tables.

Outputs (data/<date>/):
  postings.csv.gz     one row per Built In job id, role-classified (core/adjacent), deduped by id
  postings_dedup.csv  core+adjacent rows after cross-posting dedup (is_primary=1)
  excluded_hits.csv   search hits dropped by the title policy (id, title, company, city, rule, link)
  descriptions.jsonl.gz  description HTML keyed by id (private-repo use only; never publish prose)
  coverage.json       per-city/query listing coverage + per-city record counts, failures
  summary.json        aggregate figures
"""
from __future__ import annotations
import csv, gzip, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from titles import classify

ROOT = Path(__file__).resolve().parent.parent
CITY_TOKENS = {"london": ["london"], "berlin": ["berlin"], "newyork": ["new york", "brooklyn", "manhattan"],
               "amsterdam": ["amsterdam"], "paris": ["paris"], "dublin": ["dublin"], "toronto": ["toronto"],
               "munich": ["munich", "münchen"], "chicago": ["chicago"], "sf_bay_area": ["san francisco", "bay area", "oakland", "san jose", "palo alto"]}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def main(date: str):
    d = ROOT / "data" / date
    cards = defaultdict(lambda: {"cities": [], "queries": []})
    for l in (d / "listing_cards.jsonl").open():
        c = json.loads(l)
        r = cards[c["id"]]
        r.update({k: c[k] for k in ("id", "title", "link", "company", "card_location", "card_work_type", "scraped_date")})
        if c["search_city"] not in r["cities"]:
            r["cities"].append(c["search_city"])
        if c["search_query"] not in r["queries"]:
            r["queries"].append(c["search_query"])
    det = {}
    if (d / "detail.jsonl").exists():
        for l in (d / "detail.jsonl").open():
            x = json.loads(l)
            det[x["id"]] = x
    rows, excluded, descs = [], [], {}
    for jid, c in cards.items():
        cls, rule = classify(c["title"])
        if cls == "excluded":
            excluded.append({"id": jid, "title": c["title"], "company": c["company"], "search_cities": "|".join(c["cities"]),
                             "rule": rule, "link": c["link"]})
            continue
        x = det.get(jid, {})
        locs = x.get("locations") or ([c["card_location"]] if c["card_location"] else [])
        loc_text = " ".join(locs).lower() + " " + c["card_location"].lower()
        in_city = [k for k in c["cities"] if any(t in loc_text for t in CITY_TOKENS.get(k, [k]))]
        if x.get("description_html"):
            descs[jid] = x["description_html"]
        rows.append({
            "id": jid, "source": "Built In", "link": c["link"], "scraped_date": c["scraped_date"],
            "title": x.get("title") or c["title"], "company": x.get("company") or c["company"],
            "role_class": cls, "title_rule": rule,
            "date_posted_raw": x.get("date_posted_raw", ""), "valid_through_raw": x.get("valid_through_raw", ""),
            "search_cities": "|".join(c["cities"]), "locations": "|".join(locs),
            "in_city_location_match": "|".join(in_city), "location_overlap": int(len(c["cities"]) > 1),
            "remote": int(bool(x.get("remote"))), "card_work_type": c["card_work_type"],
            "employment_type": x.get("employment_type", ""), "industry": x.get("industry", ""),
            "salary_raw": json.dumps(x["salary"]) if x.get("salary") else "",
            "has_description": int(jid in descs), "detail_status": "ok" if x and not x.get("error") else ("error: " + x["error"] if x else "not-fetched"),
            "search_queries": "|".join(c["queries"]),
        })
    # cross-posting dedup: same company+title+first location -> keep lowest id
    groups = defaultdict(list)
    for r in rows:
        groups[(norm(r["company"]), norm(r["title"]), norm(r["locations"].split("|")[0]))].append(r)
    for g in groups.values():
        g.sort(key=lambda r: int(r["id"]) if r["id"].isdigit() else 0)
        for i, r in enumerate(g):
            r["dedup_group_size"] = len(g)
            r["is_primary"] = int(i == 0)
            r["duplicate_of"] = g[0]["id"] if i else ""
    rows.sort(key=lambda r: (r["role_class"], r["search_cities"], r["id"]))
    fields = list(rows[0])
    with gzip.open(d / "postings.csv.gz", "wt", newline="") as f:
        w = csv.DictWriter(f, fields); w.writeheader(); w.writerows(rows)
    with (d / "postings_dedup.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fields); w.writeheader(); w.writerows(r for r in rows if r["is_primary"])
    ex_f = ["id", "title", "company", "search_cities", "rule", "link"]
    with (d / "excluded_hits.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, ex_f); w.writeheader(); w.writerows(sorted(excluded, key=lambda r: r["id"]))
    with gzip.open(d / "descriptions.jsonl.gz", "wt") as f:
        for k, v in descs.items():
            f.write(json.dumps({"id": k, "description_html": v}, ensure_ascii=False) + "\n")
    cov_listing = json.loads((d / "coverage_listing.json").read_text())
    prim = [r for r in rows if r["is_primary"]]
    per_city = {}
    for city in sorted({k for r in rows for k in r["search_cities"].split("|")}):
        mine = [r for r in prim if city in r["search_cities"].split("|")]
        per_city[city] = {
            "hits_all_classes": sum(1 for c in cards.values() if city in c["cities"]),
            "excluded_hits": sum(1 for e in excluded if city in e["search_cities"].split("|")),
            "core_dedup": sum(r["role_class"] == "core" for r in mine),
            "adjacent_dedup": sum(r["role_class"] == "adjacent" for r in mine),
            "location_matches_city": sum(city in r["in_city_location_match"].split("|") for r in mine),
            "detail_failures": sum(r["detail_status"] != "ok" for r in mine),
        }
    cov = {"date": d.name, "listing": cov_listing, "per_city": per_city}
    (d / "coverage.json").write_text(json.dumps(cov, indent=1))
    summ = {"date": d.name, "unique_ids_seen": len(cards), "excluded_hits": len(excluded), "records": len(rows),
            "deduped_records": len(prim), "cross_posting_duplicates_removed": len(rows) - len(prim),
            "by_class": dict(Counter(r["role_class"] for r in prim)),
            "records_in_multiple_search_cities": sum(r["location_overlap"] for r in rows),
            "with_posting_date": sum(bool(r["date_posted_raw"]) for r in prim), "per_city": per_city}
    (d / "summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])

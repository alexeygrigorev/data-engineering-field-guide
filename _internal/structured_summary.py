"""Rebuild role, skill and audit tables from the published structured postings.

The `de_*` tables describe the data engineering postings within their listed
dates (role_type data_engineering, end date on or after the snapshot date). They
join the structured records with the per-posting labels of the title-based
analysis (`postings.jsonl.gz`: title seniority and responsibility keyword groups),
so the keyword and seniority rules stay the ones in `analysis/current/pipeline`.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from common import ROOT, STRUCTURED_DIR, as_of_status
from extract_schema import ROLE_TYPES

SKILL_ALIASES = {
    "amazon web services": "AWS",
    "apache airflow": "Airflow",
    "apache kafka": "Kafka",
    "apache spark": "Apache Spark",
    "azure": "Microsoft Azure",
    "data modelling": "Data Modeling",
    "gcp": "Google Cloud",
    "google bigquery": "BigQuery",
    "google cloud platform": "Google Cloud",
    "google cloud (gcp)": "Google Cloud",
    "microsoft sql server": "SQL Server",
    "mssql": "SQL Server",
    "spark": "Apache Spark",
}
SKILL_CONTEXT_COLUMNS = (
    "any", "required_standalone", "required_option", "preferred_standalone",
    "preferred_option", "responsibility", "team_stack", "mentioned",
)
EARLY_LEVELS = ("intern", "junior", "mid")
# position.seniority.level values in schema version 1 records
SENIORITY_LEVELS = ("intern", "junior", "mid", "senior", "staff", "principal", "lead", "manager", "director", "unknown")
TITLE_LEVELS = ("intern", "junior", "mid", "senior", "staff+", "lead", "management", "unmarked")
# Keyword groups matched against the extracted `consumer` phrase (who uses the output).
CONSUMER_GROUPS = (
    ("analysts", "Analysts and analytics or BI teams", r"analyst|analytics|\bBI\b|business intelligence|reporting"),
    ("data_scientists", "Data scientists", r"data scien"),
    ("ml_ai", "Machine learning and AI teams or systems", r"machine learning|\bML\b|\bAI\b|\bLLM"),
    ("product", "Product teams and product managers", r"\bproduct (?:teams?|managers?|owners?|engineer\w*|stakeholders?|leaders?|partners?|groups?|org\w*|functions?)|\bproduct(?:,| and)"),
    ("engineers", "Software, platform and other engineering teams", r"engineer|developer"),
    ("business", "Business functions (finance, operations, marketing, risk and similar)", r"business|financ|operations|marketing|sales|\brisk\b|executive|leadership|compliance|actuar|clinical|trading"),
    ("customers", "External customers or clients", r"customer|client"),
)


def load_postings(folder):
    postings = {}
    for path in sorted(folder.glob("*.yaml")):
        posting = yaml.safe_load(path.read_text(encoding="utf-8"))
        job_id = posting["meta"]["job_id"]
        if job_id in postings:
            raise ValueError(f"duplicate structured posting: {job_id}")
        postings[job_id] = posting
    if not postings:
        raise ValueError(f"no structured postings in {folder}")
    return postings


def details(postings):
    labels = Counter(posting["position"]["role_type"] for posting in postings)
    return {
        "postings": len(postings),
        "role_types": {label: labels[label] for label in ROLE_TYPES},
        "engineering_families": dict(sorted(Counter(
            posting["position"]["family"] for posting in postings
            if posting["position"]["role_type"] == "data_engineering"
        ).items())),
        "support_activities": dict(sorted(Counter(
            posting["position"]["support_activity"] or "unspecified" for posting in postings
            if posting["position"]["role_type"] == "data_engineering_support"
        ).items())),
        "role_types_by_title_screen": {
            title_class: dict(sorted(Counter(
                posting["position"]["role_type"] for posting in postings
                if posting["meta"]["role_class"] == title_class
            ).items()))
            for title_class in sorted({posting["meta"]["role_class"] for posting in postings})
        },
    }


def summarize_skills(postings, cohort):
    counts = defaultdict(Counter)
    spellings = defaultdict(Counter)
    groups = defaultdict(Counter)
    for posting in postings:
        per_posting = defaultdict(set)
        for skill in posting["position"]["skills"]:
            name = SKILL_ALIASES.get(skill["name"].casefold(), skill["name"])
            key = name.casefold()
            spellings[key][name] += 1
            groups[key][skill["group"]] += 1
            for mention in skill["mentions"]:
                context = mention["context"]
                if context in ("required", "preferred"):
                    kind = "option" if mention["alternative_group"] else "standalone"
                    context = f"{context}_{kind}"
                per_posting[key].add(context)
        for key, contexts in per_posting.items():
            counts[key].update(contexts | {"any"})
    return [
        {
            "cohort": cohort,
            "skill": spellings[key].most_common(1)[0][0],
            "skill_group": groups[key].most_common(1)[0][0],
            "postings": len(postings),
            **{name: tally[name] for name in SKILL_CONTEXT_COLUMNS},
        }
        for key, tally in sorted(
            counts.items(), key=lambda item: (-item[1]["required_standalone"], -item[1]["any"], item[0])
        )
    ]


def compare_labels(postings, path):
    with path.open(encoding="utf-8", newline="") as stream:
        labels = list(csv.DictReader(stream))
    expected_roles = Counter()
    matched_roles = Counter()
    confusions = defaultdict(Counter)
    disagreements = []
    matched_family = matched_joint = expected_family = 0
    for label in labels:
        if label["scoring"] != "score":
            continue
        job_id = label["job_id"]
        position = postings[job_id]["position"]
        expected = label["role_type"]
        family = label["de_family"] or None
        actual = position["role_type"]
        actual_family = position["family"]
        role_matches = expected == actual
        family_matches = family == actual_family
        expected_roles[expected] += 1
        matched_roles[expected] += role_matches
        confusions[expected][actual] += 1
        matched_joint += role_matches and family_matches
        if family is not None:
            expected_family += 1
            matched_family += role_matches and family_matches
        if not (role_matches and family_matches):
            disagreements.append({
                "job_id": job_id,
                "expected_role": expected,
                "observed_role": actual,
                "expected_family": family,
                "observed_family": actual_family,
            })
    return {
        "reviewed": len(labels),
        "unscored": dict(sorted(Counter(
            label["scoring"] for label in labels if label["scoring"] != "score"
        ).items())),
        "scored": sum(expected_roles.values()),
        "role_agreement": sum(matched_roles.values()),
        "role_and_family_agreement": matched_joint,
        "engineering_family_agreement": matched_family,
        "engineering_family_scored": expected_family,
        "by_expected_role": {
            label: {"agreed": matched_roles[label], "scored": count}
            for label, count in sorted(expected_roles.items())
        },
        "confusion": {label: dict(sorted(counts.items())) for label, counts in sorted(confusions.items())},
        "disagreements": disagreements,
    }


def write_rows(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def load_labels(out):
    """Per-posting labels of the title-based analysis, keyed by job ID."""
    with gzip.open(out / "postings.jsonl.gz", "rt", encoding="utf-8") as stream:
        return {row["job_id"]: row for row in map(json.loads, stream)}


def responsibility_names(out):
    with (out / "responsibilities_date_valid.csv").open(encoding="utf-8", newline="") as stream:
        return {row["code"]: row["responsibility"] for row in csv.DictReader(stream)}


def pct(count, total):
    return round(100 * count / total, 1) if total else None


def de_responsibility_rows(engineering, labels, names):
    total = len(engineering)
    counts, section = Counter(), Counter()
    for posting in engineering:
        label = labels[posting["meta"]["job_id"]]
        for code in label["responsibilities"]:
            counts[code] += 1
            section[code] += label["responsibility_basis"] == "section"
    return [
        {"code": code, "responsibility": name, "count": counts[code], "postings": total,
         "pct": pct(counts[code], total), "in_responsibilities_section": section[code],
         "whole_description_fallback": counts[code] - section[code]}
        for code, name in sorted(names.items(), key=lambda item: (-counts[item[0]], item[0]))
    ]


def de_seniority_rows(engineering, labels):
    total = len(engineering)
    title = Counter(labels[p["meta"]["job_id"]]["seniority"] for p in engineering)
    stated = Counter(p["position"]["seniority"]["level"] for p in engineering)
    rows = [{"source": "title", "level": level, "count": title[level], "postings": total,
             "pct": pct(title[level], total)} for level in TITLE_LEVELS]
    rows += [{"source": "stated", "level": level, "count": stated[level], "postings": total,
              "pct": pct(stated[level], total)} for level in SENIORITY_LEVELS]
    return rows


def de_early_career_rows(engineering, labels, as_of):
    """Every data engineering posting labeled intern, junior or mid by its title or by the extraction."""
    rows = []
    for posting in sorted(engineering, key=lambda p: int(p["meta"]["job_id"])):
        meta, position = posting["meta"], posting["position"]
        title_level = labels[meta["job_id"]]["seniority"]
        stated = position["seniority"]["level"]
        if title_level not in EARLY_LEVELS and stated not in EARLY_LEVELS:
            continue
        years = [e["min_years"] for e in position["experience"]
                 if e["requirement"] == "required" and e["min_years"] is not None]
        required = sorted({s["name"] for s in position["skills"]
                           if any(m["context"] == "required" for m in s["mentions"])}, key=str.casefold)
        rows.append({
            "job_id": meta["job_id"],
            "title": position["title"],
            "company": posting["company"]["name"],
            "within_dates": as_of_status(meta["valid_through"], as_of) == "valid_on_as_of",
            "title_level": title_level,
            "stated_level": stated,
            "family": position["family"],
            "min_years_required": min(years) if years else None,
            "degree": position["education"]["degree"],
            "degree_requirement": position["education"]["requirement"],
            "required_skills": "|".join(required),
            "url": meta["url"],
        })
    return rows


def de_consumer_rows(engineering):
    total = len(engineering)
    rows = []
    for code, name, pattern in CONSUMER_GROUPS:
        rx = re.compile(pattern, re.I)
        count = sum(bool(rx.search(p["position"]["consumer"] or "")) for p in engineering)
        rows.append({"code": code, "consumer": name, "count": count, "postings": total, "pct": pct(count, total)})
    return rows


def write_index(folder, postings):
    rows = []
    for job_id, posting in sorted(postings.items(), key=lambda item: int(item[0])):
        position = posting["position"]
        meta = posting["meta"]
        rows.append({
            "job_id": job_id,
            "title": position["title"],
            "company": posting["company"]["name"],
            "role_type": position["role_type"],
            "family": position["family"],
            "support_activity": position["support_activity"],
            "coverage": meta["coverage"]["status"],
            "valid_through": meta["valid_through"],
            "url": meta["url"],
            "yaml_file": meta["raw_file"],
        })
    write_rows(folder / "index.csv", rows[0].keys(), rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("date")
    parser.add_argument("--structured", type=Path)
    args = parser.parse_args()
    folder = args.structured or STRUCTURED_DIR / args.date
    postings = load_postings(folder)
    visible = list(postings.values())
    within_dates = [
        posting for posting in visible
        if as_of_status(posting["meta"]["valid_through"], args.date) == "valid_on_as_of"
    ]
    summary, skill_rows, tag_rows = {}, [], []
    for cohort, records in (("visible", visible), ("within_dates", within_dates)):
        summary[cohort] = details(records)
        engineering = [
            posting for posting in records if posting["position"]["role_type"] == "data_engineering"
        ]
        skill_rows.extend(summarize_skills(engineering, cohort))
        if cohort == "within_dates":
            for family in sorted({posting["position"]["family"] for posting in engineering}):
                group = [posting for posting in engineering if posting["position"]["family"] == family]
                skill_rows.extend(summarize_skills(group, f"{cohort}/{family}"))
            for tag in ("streaming", "ai_ml_data"):
                group = [p for p in engineering if tag in {t["tag"] for t in p["position"]["tags"]}]
                skill_rows.extend(summarize_skills(group, f"{cohort}/tag:{tag}"))
            within_engineering = engineering
            support = [p for p in records if p["position"]["role_type"] == "data_engineering_support"]
            skill_rows.extend(summarize_skills(support, f"{cohort}/data_engineering_support"))
        tags = Counter(
            tag["tag"] for posting in engineering for tag in posting["position"]["tags"]
        )
        tag_rows.extend(
            {"cohort": cohort, "tag": name, "postings_with_tag": count, "postings": len(engineering)}
            for name, count in sorted(tags.items(), key=lambda item: (-item[1], item[0]))
        )
    audit = {
        name: compare_labels(postings, ROOT / "_internal" / f"taxonomy-{name}.csv")
        for name in ("diagnostic", "holdout")
    }
    out = ROOT / "analysis" / "current" / "output" / args.date
    out.mkdir(parents=True, exist_ok=True)
    (out / "llm_roles.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    (out / "llm_audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8", newline="\n")
    write_rows(out / "llm_skill_contexts.csv",
               ("cohort", "skill", "skill_group", "postings", *SKILL_CONTEXT_COLUMNS), skill_rows)
    write_rows(out / "llm_tags.csv", ("cohort", "tag", "postings_with_tag", "postings"), tag_rows)
    labels = load_labels(out)
    write_rows(out / "de_responsibilities.csv",
               ("code", "responsibility", "count", "postings", "pct", "in_responsibilities_section",
                "whole_description_fallback"),
               de_responsibility_rows(within_engineering, labels, responsibility_names(out)))
    write_rows(out / "de_seniority.csv", ("source", "level", "count", "postings", "pct"),
               de_seniority_rows(within_engineering, labels))
    write_rows(out / "de_consumers.csv", ("code", "consumer", "count", "postings", "pct"),
               de_consumer_rows(within_engineering))
    all_engineering = [p for p in visible if p["position"]["role_type"] == "data_engineering"]
    write_rows(out / "de_early_career.csv",
               ("job_id", "title", "company", "within_dates", "title_level", "stated_level", "family",
                "min_years_required", "degree", "degree_requirement", "required_skills", "url"),
               de_early_career_rows(all_engineering, labels, args.date))
    write_index(folder, postings)


if __name__ == "__main__":
    main()

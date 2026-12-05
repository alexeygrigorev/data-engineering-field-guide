"""Rebuild role, skill and audit tables from the published structured postings."""
from __future__ import annotations

import argparse
import csv
import json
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
    write_index(folder, postings)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build the current-requirements analysis from a collector snapshot.

    python run.py all --data ../job-market/data/2026-12-05 --out output/2026-12-05
    python run.py check --data ../job-market/data/2026-12-05 --out output/2026-12-05
    python run.py sample --data ... --n 30 --seed 20261205 --sheet hand_labels/sample_2026-12-05.csv
    python run.py score --data ... --labels hand_labels/sample_2026-12-05.csv --titles hand_labels/titles_2026-12-05.csv

all      classify every posting and write the tables, coverage report and summary
check    rebuild into a temporary directory and fail if the committed output differs
sample   draw the reproducible hand-check sample and write a sheet of job ids
titles   draw a blind, stratified sheet of titles for checking the role policy
score    compare hand labels with the classifiers and write validation.md/json
show     print the text of given job ids for the hand-check (never written to disk)

The input is never modified and nothing is fetched from the network.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import sys
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from pipeline import aggregate as ag  # noqa: E402
from pipeline import classify, coverage, loader, validate  # noqa: E402
from pipeline.roles import RolePolicyError, load_role_policy  # noqa: E402

DEFAULT_POLICY = HERE.parent.parent / "job-market" / "scripts" / "titles.py"


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8", newline="\n")
        return
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False, sort_keys=False) + "\n", encoding="utf-8", newline="\n")


def load(args) -> tuple[loader.Snapshot, list[classify.Record], object | None, str | None]:
    snapshot = loader.load_snapshot(Path(args.data), min_chars=args.min_chars, live=args.live)
    policy = digest = None
    if args.role_policy and args.role_policy.lower() != "none":
        try:
            policy, digest = load_role_policy(args.role_policy)
        except RolePolicyError as exc:
            print(f"warning: {exc}", file=sys.stderr)
    records = classify.build_records(snapshot.usable, policy)
    return snapshot, records, policy, digest


def date_valid_analysis(snapshot: loader.Snapshot, analysis: list[classify.Record]):
    cutoff = date.fromisoformat(snapshot.date)
    validity = {posting.job_id: posting.valid_through for posting in snapshot.postings}
    result = []
    counts = Counter()
    for record in analysis:
        raw = validity.get(record.job_id)
        try:
            end = date.fromisoformat((raw or "")[:10])
        except ValueError:
            counts["unknown"] += 1
            continue
        if end < cutoff:
            counts["expired_before_snapshot"] += 1
        else:
            counts["valid_on_snapshot_date"] += 1
            result.append(record)
    return result, counts


def build_outputs(snapshot: loader.Snapshot, records: list[classify.Record], out: Path, policy_digest: str | None,
                  live: bool) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    core_all = [r for r in records if r.role_class == "core"]
    analysis = ag.analysis_set(records)
    date_valid, validity_counts = date_valid_analysis(snapshot, analysis)
    tables: dict[str, list[dict]] = {}
    tables["date_validity"] = [
        {"status": status, **ag.rate(validity_counts[status], len(analysis))}
        for status in ("valid_on_snapshot_date", "expired_before_snapshot", "unknown")
    ]
    tables["tools_date_valid"] = ag.tool_rows(date_valid)
    tables["experience_years_date_valid"] = ag.years_rows(date_valid)
    tables["responsibilities_date_valid"] = ag.responsibility_rows(date_valid)[1]

    tables["denominators"] = ag.denominator_rows(snapshot, records)
    tables["role_classes"] = ag.role_rows(records)
    tables["tools"] = ag.tool_rows(analysis)
    top = [row["name"] for row in tables["tools"][:25]]
    top_tools = [row["name"] for row in tables["tools"] if row["group"] != "Skills and practices"][:20]
    tables["tools_by_city"] = ag.by_city(analysis, top_tools)
    tables["tools_by_seniority"] = ag.by_seniority(analysis, top_tools[:15])
    tables["tools_by_title_rule"] = ag.by_title_rule(analysis, top_tools[:20])
    tables["seniority"] = ag.seniority_rows(analysis)
    tables["experience_years"] = ag.years_rows(analysis)
    tables["geography"] = ag.geography_rows(analysis)
    with_section, tables["responsibilities"] = ag.responsibility_rows(analysis)
    tables["cloud_platforms"] = ag.cloud_rows(analysis)
    tables["companies"] = ag.company_rows(analysis)
    tables["adjacent_titles"] = ag.role_rows([r for r in records if r.role_class == "adjacent"])
    for name, rows in tables.items():
        write_csv(out / f"{name}.csv", rows)

    cov = coverage.coverage_report(snapshot, records, with_policy=policy_digest is not None)
    write_json(out / "coverage.json", cov)
    (out / "coverage.md").write_text(coverage.render_coverage(cov), encoding="utf-8", newline="\n")

    # per-posting labels without any posting text, for audit and rescoring
    # (mtime=0 keeps the archive byte-identical between runs)
    with open(out / "postings.jsonl.gz", "wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
            for r in records:
                gz.write((json.dumps(r.to_dict(), ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))

    manifest = {
        "snapshot_date": snapshot.date,
        "input_sha256": loader.input_digest(snapshot.directory, live=live),
        "min_description_chars": snapshot.min_chars,
        "role_policy_sha256": policy_digest,
        "analysis_set": len(analysis),
        "valid_on_snapshot_date": len(date_valid),
        "validity_rule": "validThrough calendar date on or after the snapshot date",
        "small_cell_rule": {"count_below": ag.SMALL_COUNT, "denominator_below": ag.SMALL_DENOM},
        "interval": "95% Wilson",
    }
    write_json(out / "manifest.json", manifest)
    summary = render_summary(snapshot, records, analysis, tables, cov, with_section)
    (out / "SUMMARY.md").write_text(summary, encoding="utf-8", newline="\n")
    return tables


def _pct(value) -> str:
    return "n/a" if value is None else f"{value:.1f}%"


def render_summary(snapshot, records, analysis, tables, cov, with_section: int) -> str:
    """Generated numbers only; the narrative page cites them."""
    n = len(analysis)
    tool_rows = tables["tools"]
    named = [r for r in tool_rows if r["group"] != "Skills and practices"]
    practices = [r for r in tool_rows if r["group"] == "Skills and practices"]
    lines = [
        f"# Current requirements: generated tables for snapshot {snapshot.date}", "",
        f"Analysis set: {n} core individual-contributor postings with readable text. Every percentage below has this "
        "denominator unless a row says otherwise. Small cells are flagged in the CSV files.", "",
        "## Denominators", "",
    ]
    for row in tables["denominators"]:
        lines.append(f"- {row['count']}: {row['step']} ({row['note']})")
    validity = {row["status"]: row["count"] for row in tables["date_validity"]}
    date_valid = validity["valid_on_snapshot_date"]
    lines += [
        "", "## Requirements in postings still within their listed dates", "",
        f"Built In supplied a validity date on or after the snapshot date for {date_valid} of the {n} analyzed postings. "
        f"{validity['expired_before_snapshot']} had an earlier date and {validity['unknown']} had no usable date. "
        "These counts use calendar dates and include postings with a deadline on the collection day.", "",
    ]
    for row in tables["tools_date_valid"]:
        if row["name"] in ("Python", "SQL", "AWS", "Apache Spark", "Airflow", "Snowflake", "dbt", "Databricks", "Data pipelines"):
            lines.append(f"- {row['name']} was named in {row['count']} of {date_valid} postings "
                         f"({_pct(row['pct'])}), including {row['mandatory']} in a mandatory context "
                         f"and {row['preferred']} in a preferred context.")
    lines.append("")
    lines += ["", "## Most mentioned tools and platforms in all visible postings", "",
              "Mention count, share of the analysis set, and how many of those mentions sit in a mandatory or a preferred context.", ""]
    for row in named[:30]:
        lines.append(f"- {row['name']}: {row['count']} ({_pct(row['pct'])}; 95% interval {_pct(row['ci_low'])} to {_pct(row['ci_high'])}), "
                     f"mandatory in {row['mandatory']}, preferred in {row['preferred']}, unspecified in {row['unspecified']}")
    lines += ["", "## Skills and practices named", ""]
    for row in practices[:20]:
        lines.append(f"- {row['name']}: {row['count']} ({_pct(row['pct'])}), mandatory in {row['mandatory']}, preferred in {row['preferred']}")
    split = ag.context_split(analysis)
    lines += ["", f"Context labels: {_pct(split['labeled_pct'])} of {split['mentions']} tool mentions carry a mandatory or preferred label "
              f"({split['mandatory']} mandatory, {split['preferred']} preferred, {split['unspecified_only']} unspecified only).", ""]
    lines += ["## Data-engineer titles and software-engineer titles", "",
              "The collector's title policy has two kinds of core titles: data engineer titles (rules C1, C3, C4) and "
              "'engineer, data' titles (rule C2, mostly software engineers on a data platform). The hand check of the title "
              "policy found the second kind debatable, so the main tools are shown for each rule.", ""]
    rule_counts = Counter(r.role_rule for r in analysis)
    for rule, count in sorted(rule_counts.items()):
        lines.append(f"- {rule}: {count} postings ({_pct(ag.rate(count, n)['pct'])} of the analysis set)")
    by_rule = {(r["title_rule"], r["name"]): r for r in tables["tools_by_title_rule"]}
    for row_named in named[:10]:
        name = row_named["name"]
        parts = []
        for rule in sorted(rule_counts):
            row = by_rule.get((rule, name))
            parts.append(f"{rule.split('-')[0]} {row['count']} ({_pct(row['pct'])})" if row else f"{rule.split('-')[0]} 0")
        lines.append(f"- {name}: " + ", ".join(parts))
    lines += ["", "## Seniority (from the title)", ""]
    for row in tables["seniority"]:
        med = row.get("median_years_stated")
        extra = f", median stated minimum {med} years" if med is not None else ""
        lines.append(f"- {row['seniority']}: {row['count']} ({_pct(row['pct'])}){extra}")
    lines += ["", "## Years of experience", ""]
    for row in tables["experience_years"]:
        extra = f", {_pct(row['pct_of_stated'])} of postings that state a number" if row.get("pct_of_stated") is not None else ""
        lines.append(f"- {row['years']}: {row['count']} ({_pct(row['pct'])} of the analysis set){extra}")
    lines += ["", "## Geography", ""]
    for row in tables["geography"]:
        lines.append(f"- {row['dimension']}, {row['value']}: {row['count']} ({_pct(row['pct'])})")
    lines += ["", "## Responsibility patterns (tentative: keyword groups found in the responsibilities section)", "",
              f"{with_section} of {n} postings have a responsibilities section; the others are matched on the whole "
              "description and counted separately in the CSV.", ""]
    for row in tables["responsibilities"]:
        lines.append(f"- {row['responsibility']}: {row['count']} ({_pct(row['pct'])})")
    lines += ["", "## Cloud platforms", ""]
    for row in tables["cloud_platforms"]:
        lines.append(f"- {row['platform']}: named in {row['count']} ({_pct(row['pct'])}); named or implied by a first-party service in "
                     f"{row['explicit_or_first_party_service']} ({_pct(row['inferred_pct'])})")
    lines += ["", "## Adjacent roles kept apart from the core figures", ""]
    for row in tables["adjacent_titles"]:
        lines.append(f"- {row['rule']}: {row['count']} postings, for example {row['example_titles']}")
    lines += ["", "## Coverage", ""]
    lines.append(coverage.render_coverage(cov).rstrip())
    return "\n".join(lines) + "\n"


def cmd_all(args) -> int:
    snapshot, records, _policy, digest = load(args)
    build_outputs(snapshot, records, Path(args.out), digest, args.live)
    print(f"wrote {args.out}: analysis set {len(ag.analysis_set(records))} of {len(snapshot.postings)} primary postings")
    return 0


def cmd_check(args) -> int:
    snapshot, records, _policy, digest = load(args)
    committed = Path(args.out)
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp) / "out"
        build_outputs(snapshot, records, fresh, digest, args.live)
        differences = []
        for path in sorted(fresh.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(fresh)
            other = committed / rel
            if not other.is_file():
                differences.append(f"{rel}: missing from {committed}")
            elif path.suffix == ".gz":
                # zlib builds can encode the same JSONL into different gzip streams.
                if gzip.decompress(other.read_bytes()) != gzip.decompress(path.read_bytes()):
                    differences.append(f"{rel}: differs")
            elif other.read_text(encoding="utf-8") != path.read_text(encoding="utf-8"):
                differences.append(f"{rel}: differs")
        if differences:
            print("output is not reproducible from the current inputs:")
            for d in differences:
                print("  " + d)
            return 1
    print(f"ok: {committed} reproduces the same tables from {args.data}")
    return 0


def cmd_sample(args) -> int:
    snapshot, records, _policy, _digest = load(args)
    sample = validate.draw_postings(records, args.n, args.seed)
    rows = [{"job_id": r.job_id, "title": r.title, "company": r.company, "link": r.url or "",
             "search_cities": "|".join(r.search_cities)} for r in sample]
    write_csv(Path(args.sheet), rows)
    print(f"wrote {args.sheet}: {len(rows)} postings, seed {args.seed}")
    return 0


def title_items(snapshot: loader.Snapshot) -> list[tuple[str, str, str, str, str, str]]:
    """(job_id, title, predicted class, rule, company, link) for every kept id
    and every hit the title policy excluded."""
    items = [(p.job_id, p.title, p.role_class, p.title_rule, p.company, p.url or "") for p in snapshot.postings]
    excluded = snapshot.directory / loader.EXCLUDED_FILE
    if excluded.is_file():
        with excluded.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                items.append((row["id"], row["title"], "excluded", row["rule"], row["company"], row["link"]))
    return items


def cmd_titles(args) -> int:
    """Blind sheet: the predicted class is not on it, and the rows are shuffled."""
    import random
    snapshot, _records, _policy, _digest = load(args)
    items = title_items(snapshot)
    sizes = dict(rule.split("=", 1) for rule in args.size)
    sizes = {rule: int(n) for rule, n in sizes.items()}
    drawn = validate.draw_titles([(i[0], i[1], i[3]) for i in items], args.per_rule, args.seed, sizes)
    by_id = {i[0]: i for i in items}
    rows = [{"job_id": j, "title": by_id[j][1], "company": by_id[j][4], "link": by_id[j][5]} for j, _t, _r in drawn]
    random.Random(args.seed + 1).shuffle(rows)
    write_csv(Path(args.sheet), rows)
    print(f"wrote {args.sheet}: {len(rows)} titles, seed {args.seed}, {len(sizes) or 'default'} per rule")
    return 0


def cmd_score(args) -> int:
    snapshot, records, _policy, _digest = load(args)
    labels = validate.read_labels(args.labels)
    summary = validate.score(records, labels)
    title_check, mismatches = ({}, [])
    if args.titles:
        title_rows = validate.read_labels(args.titles)
        hand = {row["job_id"]: row["value"].strip() for row in title_rows if row["field"] == "role"}
        title_check, mismatches = validate.score_titles(title_items(snapshot), hand)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "validation.json", {"postings": summary, "titles": title_check,
                                         "title_disagreements": [{"job_id": i[0], "title": i[1], "predicted": i[2], "rule": i[3]}
                                                                 for i in mismatches]})
    (out / "validation.md").write_text(validate.render_validation(summary, title_check, mismatches), encoding="utf-8")
    print((out / "validation.md").read_text(encoding="utf-8"))
    return 0


def cmd_show(args) -> int:
    snapshot, _records, _policy, _digest = load(args)
    texts = {p.job_id: p for p in snapshot.postings}
    for job_id in args.job_ids:
        p = texts.get(job_id)
        if p is None:
            print(f"=== {job_id}: not in snapshot")
            continue
        print(f"=== {job_id} | {p.title} | {p.company} | {p.url}")
        print(p.description)
        print()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--data", required=True, help="job-market/data/<date> directory")
    common.add_argument("--role-policy", default=str(DEFAULT_POLICY) if DEFAULT_POLICY.is_file() else None,
                        help="collector title policy (job-market/scripts/titles.py), used to detect label drift; 'none' disables it")
    common.add_argument("--live", action="store_true", help="read descriptions from detail.jsonl of a running crawl")
    common.add_argument("--min-chars", type=int, default=loader.MIN_DESCRIPTION_CHARS,
                        help="postings with less description text than this are left out of every denominator")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("all", "check"):
        s = sub.add_parser(name, parents=[common])
        s.add_argument("--out", required=True)
        s.set_defaults(func=cmd_all if name == "all" else cmd_check)
    s = sub.add_parser("sample", parents=[common])
    s.add_argument("--n", type=int, default=30)
    s.add_argument("--seed", type=int, default=20261205)
    s.add_argument("--sheet", required=True)
    s.set_defaults(func=cmd_sample)
    s = sub.add_parser("score", parents=[common])
    s.add_argument("--labels", required=True)
    s.add_argument("--titles")
    s.add_argument("--out", required=True)
    s.set_defaults(func=cmd_score)
    s = sub.add_parser("titles", parents=[common])
    s.add_argument("--per-rule", type=int, default=12)
    s.add_argument("--size", action="append", default=[], help="RULE=N titles for one rule, for example X0-no-data-engineering-term=60")
    s.add_argument("--seed", type=int, default=20261205)
    s.add_argument("--sheet", required=True)
    s.set_defaults(func=cmd_titles)
    s = sub.add_parser("show", parents=[common])
    s.add_argument("job_ids", nargs="+")
    s.set_defaults(func=cmd_show)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

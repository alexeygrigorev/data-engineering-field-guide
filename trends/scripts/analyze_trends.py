"""Analyze trailing 12-month Data Engineering trends within comparable cohorts.

Key methodological guardrails:
1. Built In archive (`builtin_archive`) and Hacker News (`hn_whoishiring`) are NEVER pooled.
2. Within Built In archive, primary cohort comparisons group by `posted_month` (original
   publication date) and also report `capture_month` sensitivity checks.
3. Quarterly tables show every observed cohort. The comparison uses full calendar
   quarters only. Tests and confidence intervals describe an exploratory screen
   within the archived sample; the capture process does not support market inference.
"""
from __future__ import annotations

import collections
import csv
import gzip
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from taxonomy import TAXONOMY, taxonomy_meta

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

MIN_COHORT_N = 30
MIN_MONTH_N = 30

# Trailing 12-month study window: Nov 2025 through Nov 2026
WINDOW_MONTHS = [
    "2025-11", "2025-12",
    "2026-01", "2026-02", "2026-03",
    "2026-04", "2026-05", "2026-06",
    "2026-07", "2026-08", "2026-09",
    "2026-10", "2026-11",
]

QUARTERS = [
    ("2025-Q4", ["2025-11", "2025-12"]),
    ("2026-Q1", ["2026-01", "2026-02", "2026-03"]),
    ("2026-Q2", ["2026-04", "2026-05", "2026-06"]),
    ("2026-Q3", ["2026-07", "2026-08", "2026-09"]),
    ("2026-Q4", ["2026-10", "2026-11"]),
]


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 0.0
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    margin = (z / denom) * math.sqrt((p * (1.0 - p) / n) + (z * z) / (4.0 * n * n))
    return max(0.0, center - margin), min(1.0, center + margin)


def two_prop_ztest(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float]:
    """Return (z_stat, two_sided_p_value) for p2 - p1."""
    if n1 <= 0 or n2 <= 0:
        return 0.0, 1.0
    p1 = k1 / n1
    p2 = k2 / n2
    p_pool = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2))
    if se == 0.0:
        return 0.0, 1.0
    z = (p2 - p1) / se
    p_val = math.erfc(abs(z) / math.sqrt(2.0))
    return z, p_val


def evaluate_change(k1: int, n1: int, k2: int, n2: int) -> dict:
    """Describe a two-cohort difference and its unadjusted exploratory screen."""
    p1 = (k1 / n1 * 100.0) if n1 else 0.0
    p2 = (k2 / n2 * 100.0) if n2 else 0.0
    delta_pp = p2 - p1
    z, p_val = two_prop_ztest(k1, n1, k2, n2)
    ci1 = wilson_ci(k1, n1)
    ci2 = wilson_ci(k2, n2)
    if n1 < MIN_COHORT_N or n2 < MIN_COHORT_N:
        status = "insufficient_n"
        passes_unadjusted_screen = False
    elif p_val < 0.05 and abs(delta_pp) >= 3.0:
        status = "exploratory_increase" if delta_pp > 0 else "exploratory_decrease"
        passes_unadjusted_screen = True
    else:
        status = "does_not_pass_screen"
        passes_unadjusted_screen = False
    return {
        "k1": k1,
        "n1": n1,
        "pct1": round(p1, 2),
        "ci1_pct": [round(ci1[0] * 100.0, 2), round(ci1[1] * 100.0, 2)],
        "k2": k2,
        "n2": n2,
        "pct2": round(p2, 2),
        "ci2_pct": [round(ci2[0] * 100.0, 2), round(ci2[1] * 100.0, 2)],
        "delta_pp": round(delta_pp, 2),
        "z_stat": round(z, 3),
        "p_value": round(p_val, 4),
        "passes_unadjusted_screen": passes_unadjusted_screen,
        "claim_status": status,
    }


def load_jsonl_gz(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def summarize_provider(rows: list[dict], provider: str, date_field: str = "posted_month") -> dict:
    in_window = [r for r in rows if r.get(date_field) in WINDOW_MONTHS]
    by_month: dict[str, list[dict]] = {m: [] for m in WINDOW_MONTHS}
    for r in in_window:
        by_month[r[date_field]].append(r)

    monthly_rows = []
    for m in WINDOW_MONTHS:
        rs = by_month[m]
        n = len(rs)
        term_counts = collections.Counter(t for r in rs for t in r.get("terms", []))
        role_counts = collections.Counter(r.get("role", "") for r in rs)
        monthly_rows.append(
            {
                "provider": provider,
                "month": m,
                "n": n,
                "meets_min_n": n >= MIN_MONTH_N,
                "roles": dict(role_counts),
                "terms": {
                    tid: {
                        "k": term_counts[tid],
                        "pct": round(term_counts[tid] / n * 100.0, 2) if n else 0.0,
                    }
                    for tid, _, _, _ in TAXONOMY
                },
            }
        )

    quarterly = {}
    for qname, months in QUARTERS:
        rs = [r for m in months for r in by_month[m]]
        n = len(rs)
        term_counts = collections.Counter(t for r in rs for t in r.get("terms", []))
        role_counts = collections.Counter(r.get("role", "") for r in rs)
        quarterly[qname] = {
            "months": months,
            "n": n,
            "meets_min_n": n >= MIN_COHORT_N,
            "roles": dict(role_counts),
            "terms": {
                tid: {
                    "k": term_counts[tid],
                    "pct": round(term_counts[tid] / n * 100.0, 2) if n else 0.0,
                    "ci_pct": [round(x * 100.0, 2) for x in wilson_ci(term_counts[tid], n)],
                }
                for tid, _, _, _ in TAXONOMY
            },
        }

    # Partial quarters stay in the coverage tables, outside the paired comparison.
    valid_qs = [q for q, months in QUARTERS if len(months) == 3 and quarterly[q]["meets_min_n"]]
    comparison = None
    if len(valid_qs) >= 2:
        q_early, q_late = valid_qs[0], valid_qs[-1]
        n1, n2 = quarterly[q_early]["n"], quarterly[q_late]["n"]
        term_changes = {}
        for tid, label, cat, _ in TAXONOMY:
            k1 = quarterly[q_early]["terms"][tid]["k"]
            k2 = quarterly[q_late]["terms"][tid]["k"]
            ev = evaluate_change(k1, n1, k2, n2)
            ev["label"] = label
            ev["category"] = cat
            term_changes[tid] = ev
        comparison = {
            "early_quarter": q_early,
            "late_quarter": q_late,
            "early_n": n1,
            "late_n": n2,
            "terms": term_changes,
        }

    overall_n = len(in_window)
    overall_terms = collections.Counter(t for r in in_window for t in r.get("terms", []))
    overall_roles = collections.Counter(r.get("role", "") for r in in_window)
    overall_regions = collections.Counter(r.get("region", "") for r in in_window)
    overall_cities = collections.Counter(c for r in in_window for c in r.get("cities", []))

    return {
        "provider": provider,
        "date_field": date_field,
        "total_clean_rows": len(rows),
        "in_window_rows": overall_n,
        "out_of_window_rows": len(rows) - overall_n,
        "overall_roles": dict(overall_roles),
        "overall_regions": dict(overall_regions),
        "overall_cities": dict(overall_cities),
        "overall_terms": {
            tid: {
                "label": label,
                "category": cat,
                "k": overall_terms[tid],
                "pct": round(overall_terms[tid] / overall_n * 100.0, 2) if overall_n else 0.0,
                "ci_pct": [round(x * 100.0, 2) for x in wilson_ci(overall_terms[tid], overall_n)],
            }
            for tid, label, cat, _ in TAXONOMY
        },
        "monthly": monthly_rows,
        "quarterly": quarterly,
        "early_vs_late": comparison,
    }


def main() -> None:
    bi_rows = load_jsonl_gz(DATA_DIR / "builtin_archive_de_clean.jsonl.gz")
    hn_rows = load_jsonl_gz(DATA_DIR / "hn_whoishiring_de_clean.jsonl.gz")

    metrics = {
        "window_months": WINDOW_MONTHS,
        "min_cohort_n": MIN_COHORT_N,
        "taxonomy": taxonomy_meta(),
        "builtin_archive_by_posted_month": summarize_provider(bi_rows, "builtin_archive", "posted_month"),
        "builtin_archive_by_capture_month": summarize_provider(bi_rows, "builtin_archive", "capture_month"),
        "builtin_archive_data_engineer_title_by_posted_month": summarize_provider(
            [row for row in bi_rows if row.get("role") == "data_engineer"],
            "builtin_archive_data_engineer_title", "posted_month",
        ),
        "builtin_archive_us_only_posted_month": summarize_provider(
            [r for r in bi_rows if r.get("region") == "US"], "builtin_archive_us", "posted_month"
        ),
        "hn_whoishiring_by_posted_month": summarize_provider(hn_rows, "hn_whoishiring", "posted_month"),
    }

    (DATA_DIR / "trends_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Write monthly_summary.csv
    key_terms = [
        "python", "sql", "spark", "airflow", "dbt", "snowflake", "databricks", "bigquery",
        "kafka", "iceberg", "aws", "gcp", "azure", "ai_ml_any", "llm_genai", "agentic_ai", "ai_dev_tools",
    ]
    with (DATA_DIR / "monthly_summary.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["provider", "date_basis", "month", "n", "meets_min_n"] + [f"{t}_pct" for t in key_terms])
        for section_key in ["builtin_archive_by_posted_month", "builtin_archive_by_capture_month", "hn_whoishiring_by_posted_month"]:
            sec = metrics[section_key]
            for mrow in sec["monthly"]:
                w.writerow(
                    [sec["provider"], sec["date_field"], mrow["month"], mrow["n"], mrow["meets_min_n"]]
                    + [mrow["terms"][t]["pct"] for t in key_terms]
                )

    # Write quarterly_cohorts.csv
    with (DATA_DIR / "quarterly_cohorts.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["provider", "term_id", "label", "category"] + [f"{q}_pct" for q, _ in QUARTERS] + ["comparison_start", "comparison_end", "delta_pp", "unadjusted_p_value", "screen_status"])
        sec = metrics["builtin_archive_by_posted_month"]
        evl = sec["early_vs_late"]
        for tid, label, cat, _ in TAXONOMY:
            q_vals = [sec["quarterly"][q]["terms"][tid]["pct"] for q, _ in QUARTERS]
            if evl:
                tc = evl["terms"][tid]
                tail = [evl["early_quarter"], evl["late_quarter"], tc["delta_pp"], tc["p_value"], tc["claim_status"]]
            else:
                tail = ["", "", "", "", "insufficient_n"]
            w.writerow(["builtin_archive", tid, label, cat] + q_vals + tail)

    print("Wrote trends/data/trends_metrics.json, monthly_summary.csv, quarterly_cohorts.csv")


if __name__ == "__main__":
    main()

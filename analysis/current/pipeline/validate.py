"""Hand-checked validation of the classifiers.

The check has two parts, both drawn with a fixed seed so anyone can redraw them:

  titles   a stratified sample of titles from every decision of the title policy
           (core, adjacent, excluded by each rule), labeled by hand from the
           title alone
  postings a random sample of readable postings, read in full and labeled by
           hand for role, seniority, years, every tool named with its context,
           responsibility patterns and whether the ad is for a talent pool

Labels are stored in long form (one row per posting and field) under
hand_labels/, without posting text. score() compares them with the classifiers
and returns counts, confusion matrices and the ids of every disagreement.
"""
from __future__ import annotations

import csv
import random
from collections import Counter, defaultdict
from dataclasses import dataclass

from .classify import Record

CONTEXTS = ("mandatory", "preferred", "unspecified")


@dataclass
class Draw:
    """A reproducible sample with the reason each item was drawn."""
    seed: int
    items: list[Record]


def draw_postings(records: list[Record], n: int, seed: int) -> list[Record]:
    """Random sample of postings, stratified by role class in proportion."""
    rng = random.Random(seed)
    by_class: dict[str, list[Record]] = defaultdict(list)
    for r in records:
        by_class[r.role_class].append(r)
    total = len(records)
    out: list[Record] = []
    for cls in sorted(by_class):
        pool = sorted(by_class[cls], key=lambda r: r.job_id)
        take = round(n * len(pool) / total)
        out += rng.sample(pool, min(take, len(pool)))
    while len(out) < n:
        rest = [r for r in records if r not in out]
        if not rest:
            break
        out.append(rng.choice(rest))
    return sorted(out, key=lambda r: r.job_id)


def draw_titles(titles: list[tuple[str, str, str]], per_rule: int, seed: int,
                sizes: dict[str, int] | None = None) -> list[tuple[str, str, str]]:
    """Sample titles per rule of the title policy. `titles` holds
    (job_id, title, rule); `sizes` overrides `per_rule` for single rules."""
    rng = random.Random(seed)
    by_rule: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for item in titles:
        by_rule[item[2]].append(item)
    out = []
    for rule in sorted(by_rule):
        pool = sorted(by_rule[rule])
        n = (sizes or {}).get(rule, per_rule)
        out += rng.sample(pool, min(n, len(pool)))
    return sorted(out, key=lambda x: x[2] + x[1])


def write_labels(path, rows: list[dict], fields: tuple[str, ...] = ("job_id", "field", "value", "note")) -> None:
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_labels(path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as fh:
        return [dict(row) for row in csv.DictReader(fh)]


def _pairs(rows: list[dict], field: str) -> dict[str, set[str]]:
    out: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        if row["field"] == field and row["value"].strip():
            out[row["job_id"]].add(row["value"].strip())
    return out


def _pair_metrics(pred: dict[str, set[str]], hand: dict[str, set[str]]) -> dict:
    tp = fp = fn = 0
    errors: list[dict] = []
    for job_id in sorted(set(pred) | set(hand)):
        p, h = pred.get(job_id, set()), hand.get(job_id, set())
        tp += len(p & h)
        for x in sorted(p - h):
            fp += 1
            errors.append({"job_id": job_id, "value": x, "kind": "false_positive"})
        for x in sorted(h - p):
            fn += 1
            errors.append({"job_id": job_id, "value": x, "kind": "false_negative"})
    return {"true_positive": tp, "false_positive": fp, "false_negative": fn,
            "precision": round(100 * tp / (tp + fp), 1) if tp + fp else None,
            "recall": round(100 * tp / (tp + fn), 1) if tp + fn else None,
            "errors": errors}


def _single_metrics(pred: dict[str, str], hand: dict[str, str]) -> dict:
    confusion: dict[tuple[str, str], int] = Counter()
    agree = 0
    for job_id in sorted(set(pred) & set(hand)):
        p, h = "not stated" if pred[job_id] is None else str(pred[job_id]), "not stated" if hand[job_id] is None else str(hand[job_id])
        confusion[(h, p)] += 1
        agree += p == h
    n = sum(confusion.values())
    by_hand: dict[str, Counter] = defaultdict(Counter)
    by_pred: dict[str, Counter] = defaultdict(Counter)
    for (h, p), k in confusion.items():
        by_hand[h][p] += k
        by_pred[p][h] += k
    per_class = {}
    for cls in sorted(set(by_hand) | set(by_pred)):
        tp = confusion.get((cls, cls), 0)
        per_class[cls] = {
            "hand_count": sum(by_hand[cls].values()), "predicted_count": sum(by_pred[cls].values()),
            "recall_pct": round(100 * tp / sum(by_hand[cls].values()), 1) if sum(by_hand[cls].values()) else None,
            "precision_pct": round(100 * tp / sum(by_pred[cls].values()), 1) if sum(by_pred[cls].values()) else None,
        }
    return {
        "n": n, "agreement_pct": round(100 * agree / n, 1) if n else None,
        "per_class": per_class,
        "disagreements": _disagreement_list(pred, hand),
    }


def _disagreement_list(pred: dict[str, str], hand: dict[str, str]) -> list[dict]:
    out = []
    for job_id in sorted(set(pred) & set(hand)):
        p, h = pred[job_id], hand[job_id]
        if ("not stated" if p is None else str(p)) != ("not stated" if h is None else str(h)):
            out.append({"job_id": job_id, "hand": h, "predicted": p})
    return out


def score(records: list[Record], rows: list[dict]) -> dict:
    """Compare hand labels with the classifiers' output."""
    by_id = {r.job_id: r for r in records}
    labeled = {row["job_id"] for row in rows}
    sample = [by_id[j] for j in sorted(labeled) if j in by_id]
    out: dict = {"postings_checked": len(sample), "job_ids": [r.job_id for r in sample]}

    hand_role = _first(rows, "role")
    out["role"] = _single_metrics({r.job_id: r.role_class for r in sample}, hand_role)

    hand_sen = _first(rows, "seniority")
    out["seniority"] = _single_metrics({r.job_id: r.seniority for r in sample}, hand_sen)

    hand_years = {j: (None if v.lower() in ("none", "not stated", "") else v) for j, v in _first(rows, "years").items()}
    pred_years = {r.job_id: (None if r.years_min is None else str(r.years_min)) for r in sample}
    years = _single_metrics(pred_years, hand_years)
    exact_near = {"exact": 0, "within_one": 0, "only_one_side_stated": 0, "both_stated_but_far": 0}
    for job_id in sorted(set(pred_years) & set(hand_years)):
        p, h = pred_years[job_id], hand_years[job_id]
        if p is None and h is None:
            exact_near["exact"] += 1
        elif p is None or h is None:
            exact_near["only_one_side_stated"] += 1
        elif abs(int(p) - int(h)) <= 1:
            exact_near["exact" if p == h else "within_one"] += 1
        else:
            exact_near["both_stated_but_far"] += 1
    years["distance"] = exact_near
    out["years"] = years

    # named tools, platforms and services; the keyword practices are keyword
    # proxies by design and are not part of this check
    pred_tools = {r.job_id: {f"{m.name}={m.context}" for m in r.mentions if m.group != "Skills and practices"} for r in sample}
    hand_tools = {j: {v for v in vals} for j, vals in _pairs(rows, "tool").items()}
    tool_names = _pair_metrics({j: {v.split("=")[0] for v in s} for j, s in pred_tools.items() if j in hand_tools},
                               {j: {v.split("=")[0] for v in s} for j, s in hand_tools.items()})
    ctx_conf: Counter = Counter()
    for job_id in sorted(set(pred_tools) & set(hand_tools)):
        p_all = {v.split("=")[0]: v.split("=")[1] for v in pred_tools[job_id]}
        h_all = {v.split("=")[0]: v.split("=")[1] for v in hand_tools[job_id]}
        for name in sorted(set(p_all) & set(h_all)):
            ctx_conf[(h_all[name], p_all[name])] += 1
    ctx_n = sum(ctx_conf.values())
    ctx_agree = sum(k for (h, p), k in ctx_conf.items() if h == p)
    mand_agree = sum(k for (h, p), k in ctx_conf.items() if (h == "mandatory") == (p == "mandatory"))
    tool_names["context"] = {
        "n": ctx_n, "agreement_pct": round(100 * ctx_agree / ctx_n, 1) if ctx_n else None,
        "mandatory_vs_rest_agreement_pct": round(100 * mand_agree / ctx_n, 1) if ctx_n else None,
        "confusion_hand_to_predicted": {f"{h}->{p}": k for (h, p), k in sorted(ctx_conf.items())},
    }
    out["tools"] = tool_names

    hand_resp = _pairs(rows, "responsibility")
    out["responsibilities"] = _pair_metrics({r.job_id: set(r.responsibilities) for r in sample}, hand_resp)

    hand_pool = _first(rows, "talent_pool_ad")
    out["talent_pool_ad"] = _single_metrics({r.job_id: ("yes" if r.pool_ad else "no") for r in sample}, hand_pool)
    return out


def score_titles(items: list[tuple[str, str, str, str]], hand: dict[str, str]) -> tuple[dict, list]:
    """items: (job_id, title, predicted class, rule); hand: job_id -> hand class.
    Returns the metrics, with agreement per policy rule, and the disagreements."""
    by_id = {i[0]: i for i in items}
    sample = [by_id[j] for j in sorted(hand) if j in by_id]
    metrics = _single_metrics({i[0]: i[2] for i in sample}, hand)
    by_rule: dict[str, list[int]] = {}
    for i in sample:
        d = by_rule.setdefault(i[3], [0, 0])
        d[0] += hand[i[0]] == i[2]
        d[1] += 1
    metrics["by_rule"] = {r: {"agree": a, "n": n, "agreement_pct": round(100 * a / n, 1)} for r, (a, n) in sorted(by_rule.items())}
    pairs = Counter(f"{hand[i[0]]} -> {i[2]}" for i in sample if hand[i[0]] != i[2])
    metrics["disagreement_pairs"] = dict(pairs.most_common())
    return metrics, [i for i in sample if hand[i[0]] != i[2]]


def _first(rows: list[dict], field: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for row in rows:
        if row["field"] == field and row["value"].strip() and row["job_id"] not in out:
            out[row["job_id"]] = row["value"].strip()
    return out


def render_validation(summary: dict, title_check: dict, mismatches: list) -> str:
    def pct(x):
        return "n/a" if x is None else f"{x:.1f}%"

    def classes(block: dict) -> str:
        return "; ".join(f"{c}: {v['recall_pct']}% recalled, {v['precision_pct']}% precise ({v['hand_count']} by hand, "
                         f"{v['predicted_count']} predicted)" for c, v in block.get("per_class", {}).items())

    lines = [f"Hand-checked sample: {summary['postings_checked']} postings read in full.", ""]
    r = summary["role"]
    lines.append(f"- Role class: agreement {pct(r['agreement_pct'])} over {r['n']} postings. {classes(r)}")
    s = summary["seniority"]
    lines.append(f"- Seniority from title: agreement {pct(s['agreement_pct'])} over {s['n']} postings.")
    y = summary["years"]
    d = y["distance"]
    lines.append(f"- Years of experience: exact {d['exact']}, within one year {d['within_one']}, "
                 f"stated on one side only {d['only_one_side_stated']}, far apart {d['both_stated_but_far']} (of {y['n']}).")
    t = summary["tools"]
    lines.append(f"- Tools named: precision {pct(t['precision'])}, recall {pct(t['recall'])} over {t['true_positive']} correct, "
                 f"{t['false_positive']} spurious and {t['false_negative']} missed (posting, tool) pairs.")
    c = t["context"]
    lines.append(f"- Mandatory / preferred / unspecified on tools found by both: agreement {pct(c['agreement_pct'])}, "
                 f"mandatory-versus-rest {pct(c['mandatory_vs_rest_agreement_pct'])} over {c['n']} pairs.")
    p = summary["responsibilities"]
    lines.append(f"- Responsibility patterns: precision {pct(p['precision'])}, recall {pct(p['recall'])}.")
    a = summary["talent_pool_ad"]
    lines.append(f"- Talent-pool flag: agreement {pct(a['agreement_pct'])} over {a['n']} postings.")
    lines += ["", f"Title-only role check: {title_check['n']} titles, three-class agreement {pct(title_check['agreement_pct'])}. "
              + classes(title_check)]
    lines.append("- Disagreements (hand -> policy): " + "; ".join(f"{k}: {v}" for k, v in title_check.get("disagreement_pairs", {}).items()))
    lines.append("- Agreement by policy rule: " + "; ".join(f"{rule} {v['agree']}/{v['n']}" for rule, v in title_check.get("by_rule", {}).items()))
    return "\n".join(lines) + "\n"

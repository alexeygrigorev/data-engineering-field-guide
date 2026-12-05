"""Count tables in which every rate carries its denominator.

The analysis set is the postings the collector's title policy classes as
"core", that have enough description text to read, that are not people-management
titles and that are not talent-pool ads. Every table states that denominator.
Each rate carries a 95% Wilson interval and a small-cell flag, so a rate computed
from a handful of postings is never presented like one computed from hundreds.
"""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from typing import Callable, Iterable

from .classify import YEAR_BANDS, SENIORITY_BUCKETS, Record
from .segments import MANDATORY, PREFERRED, UNSPECIFIED
from .taxonomy import GROUPS

SMALL_COUNT = 10   # a cell with fewer mentions than this is flagged
SMALL_DENOM = 30   # a cell with a smaller denominator than this is flagged
Z = 1.96           # 95%


def analysis_set(records: Iterable[Record]) -> list[Record]:
    """Core postings with readable text, minus management titles and talent-pool ads."""
    return [r for r in records if r.role_class == "core" and r.seniority != "management" and not r.pool_ad]


def excluded_from_core(records: Iterable[Record]) -> dict[str, list[Record]]:
    core = [r for r in records if r.role_class == "core"]
    return {
        "management_title": [r for r in core if r.seniority == "management"],
        "talent_pool_ad": [r for r in core if r.seniority != "management" and r.pool_ad],
    }


def wilson(count: int, denominator: int) -> tuple[float | None, float | None]:
    if denominator <= 0:
        return None, None
    p = count / denominator
    z2 = Z * Z
    centre = (p + z2 / (2 * denominator)) / (1 + z2 / denominator)
    half = Z * math.sqrt(p * (1 - p) / denominator + z2 / (4 * denominator * denominator)) / (1 + z2 / denominator)
    return round(100 * max(0.0, centre - half), 1), round(100 * min(1.0, centre + half), 1)


def rate(count: int, denominator: int) -> dict:
    low, high = wilson(count, denominator)
    return {
        "count": count,
        "denominator": denominator,
        "pct": round(100 * count / denominator, 1) if denominator else None,
        "ci_low": low,
        "ci_high": high,
        "small_cell": bool(count < SMALL_COUNT or denominator < SMALL_DENOM),
    }


def norm_text(text: str) -> str:
    ascii_ = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", ascii_.lower()).strip()


def repost_key(record: Record) -> tuple[str, str]:
    return norm_text(record.company), norm_text(record.title)


def denominator_rows(snapshot, records: list[Record]) -> list[dict]:
    """The funnel from listing hits to the analysis set."""
    usable = snapshot.usable
    core = [r for r in records if r.role_class == "core"]
    dropped = excluded_from_core(records)
    n = analysis_set(records)
    rows = [
        ("listing cards (one per search hit, repeats included)", snapshot.listing_cards, "every card on every walked page"),
        ("distinct job ids in the listings", snapshot.listing_unique_ids, "a card found by several searches is one id"),
        ("ids dropped by the title policy", snapshot.excluded_hits, "never fetched; rule ids in the coverage report"),
        ("ids kept as core or adjacent", snapshot.listing_unique_ids - snapshot.excluded_hits, "fetched in the detail crawl"),
        ("primary postings after cross-posting dedup", len(snapshot.postings), f"{snapshot.non_primary_rows} later copies set aside"),
        ("postings with a description", len(usable), f"{len(snapshot.no_description)} without text, {len(snapshot.short_description)} too short"),
        ("usable core postings", len(core), "title policy core and readable text"),
        ("minus management titles", -len(dropped["management_title"]), "people-management roles such as Manager, Data Engineer"),
        ("minus talent-pool ads", -len(dropped["talent_pool_ad"]), "collects candidates, not an open role"),
        ("analysis set", len(n), "core individual-contributor postings; the denominator of every rate below"),
    ]
    return [{"step": step, "count": count, "note": note} for step, count, note in rows]


def role_rows(records: list[Record]) -> list[dict]:
    c = Counter((r.role_class, r.role_rule) for r in records)
    out = []
    for (role_class, rule), n in sorted(c.items()):
        titles = Counter(r.title for r in records if r.role_class == role_class and r.role_rule == rule)
        out.append({"role_class": role_class, "rule": rule, "count": n,
                    "example_titles": " | ".join(t for t, _ in titles.most_common(3))})
    return out


def tool_rows(records: list[Record], group: str | None = None, top: int | None = None) -> list[dict]:
    """Mentions per entry with mandatory, preferred and unspecified counts."""
    n = len(records)
    by_name: dict[str, list] = {}
    for r in records:
        for m in r.mentions:
            by_name.setdefault(m.name, []).append(m)
    out = []
    for name, ms in by_name.items():
        if group is not None and ms[0].group != group:
            continue
        row = {"group": ms[0].group, "name": name, **rate(len(ms), n)}
        row["mandatory"] = sum(1 for m in ms if MANDATORY in m.contexts)
        row["preferred"] = sum(1 for m in ms if PREFERRED in m.contexts and MANDATORY not in m.contexts)
        row["unspecified"] = sum(1 for m in ms if m.contexts == [UNSPECIFIED])
        row["in_responsibilities_section"] = sum(1 for m in ms if "resp" in m.sections)
        row["in_tech_stack_section"] = sum(1 for m in ms if "stack" in m.sections)
        out.append(row)
    out.sort(key=lambda r: (-r["count"], r["name"]))
    return out[:top] if top else out


def context_split(records: list[Record]) -> dict:
    """How many tool mentions can be labeled mandatory or preferred at all."""
    total = mand = pref = unlab = 0
    for r in records:
        for m in r.mentions:
            if m.group == "Skills and practices":
                continue
            total += 1
            if MANDATORY in m.contexts:
                mand += 1
            elif PREFERRED in m.contexts:
                pref += 1
            if m.contexts == [UNSPECIFIED]:
                unlab += 1
    return {"mentions": total, "mandatory": mand, "preferred": pref, "unspecified_only": unlab,
            "labeled_pct": round(100 * (total - unlab) / total, 1) if total else None}


def by_city(records: list[Record], names: list[str], top: int = 20) -> list[dict]:
    """Mention counts and rates of the top tools per search city. A posting
    found by several city searches counts in each of those cities."""
    groups: dict[str, list[Record]] = {}
    for r in records:
        for city in r.search_cities or ["unknown"]:
            groups.setdefault(city, []).append(r)
    out = []
    for city in sorted(groups):
        rows = {row["name"]: row for row in tool_rows(groups[city])}
        for name in names[:top]:
            row = rows.get(name)
            count = row["count"] if row else 0
            out.append({"city": city, "name": name, **rate(count, len(groups[city])),
                        "mandatory": row["mandatory"] if row else 0})
    return out


def by_seniority(records: list[Record], names: list[str], top: int = 12) -> list[dict]:
    groups: dict[str, list[Record]] = {}
    for r in records:
        groups.setdefault(r.seniority, []).append(r)
    out = []
    for bucket in SENIORITY_BUCKETS:
        if bucket not in groups:
            continue
        rows = {row["name"]: row for row in tool_rows(groups[bucket])}
        for name in names[:top]:
            row = rows.get(name)
            count = row["count"] if row else 0
            out.append({"seniority": bucket, "name": name, **rate(count, len(groups[bucket]))})
    return out


def by_title_rule(records: list[Record], names: list[str], top: int = 20) -> list[dict]:
    """Mention counts and rates of the top tools per rule of the title policy,
    so 'Data Engineer' titles and 'Software Engineer, Data' titles can be read
    apart."""
    groups: dict[str, list[Record]] = {}
    for r in records:
        groups.setdefault(r.role_rule, []).append(r)
    out = []
    for rule in sorted(groups):
        rows = {row["name"]: row for row in tool_rows(groups[rule])}
        for name in names[:top]:
            row = rows.get(name)
            count = row["count"] if row else 0
            out.append({"title_rule": rule, "name": name, **rate(count, len(groups[rule])),
                        "mandatory": row["mandatory"] if row else 0})
    return out


def seniority_rows(records: list[Record]) -> list[dict]:
    n = len(records)
    out = []
    for b in SENIORITY_BUCKETS:
        rs = [r for r in records if r.seniority == b]
        out.append({"seniority": b, **rate(len(rs), n),
                    "years_stated_pct": round(100 * sum(1 for r in rs if r.years_min is not None) / len(rs), 1) if rs else None,
                    "median_years_stated": sorted(r.years_min for r in rs if r.years_min is not None)[len([r for r in rs if r.years_min is not None]) // 2]
                    if any(r.years_min is not None for r in rs) else None})
    return out


def years_rows(records: list[Record]) -> list[dict]:
    n = len(records)
    stated = [r for r in records if r.years_min is not None]
    out = [{"years": "not stated", **rate(n - len(stated), n), "pct_of_stated": None}]
    for label, lo, hi in YEAR_BANDS:
        k = sum(1 for r in stated if lo <= (r.years_min or 0) <= hi)
        out.append({"years": label, **rate(k, n), "pct_of_stated": round(100 * k / len(stated), 1) if stated else None})
    other = len(stated) - sum(int(row["count"]) for row in out[1:])
    if other:
        out.append({"years": "0 or other", **rate(other, n), "pct_of_stated": round(100 * other / len(stated), 1) if stated else None})
    return out


def geography_rows(records: list[Record]) -> list[dict]:
    n = len(records)
    out = [{"dimension": "search city (a posting found by several cities counts in each)", "value": v, **rate(k, n)}
           for v, k in Counter(c for r in records for c in (r.search_cities or ["unknown"])).most_common()]
    out += [{"dimension": "country of the posting location", "value": v, **rate(k, n)}
            for v, k in Counter(r.country or "not stated" for r in records).most_common()]
    out += [{"dimension": "remote flag", "value": v, **rate(k, n)}
            for v, k in Counter("remote" if r.remote else "not remote" for r in records).most_common()]
    out += [{"dimension": "multi-location posting", "value": v, **rate(k, n)}
            for v, k in Counter("several locations" if r.multi_location else "one location" for r in records).most_common()]
    out += [{"dimension": "work authorization or relocation mentioned", "value": v, **rate(k, n)}
            for v, k in Counter("mentioned" if r.mention("Work authorization / visa") else "not mentioned" for r in records).most_common()]
    return out


def responsibility_rows(records: list[Record]) -> tuple[int, list[dict]]:
    from .taxonomy import RESPONSIBILITIES
    n = len(records)
    with_section = sum(1 for r in records if r.responsibility_basis == "section")
    out = []
    for code, label, _rx, _example in RESPONSIBILITIES:
        rs = [r for r in records if code in r.responsibilities]
        out.append({"code": code, "responsibility": label, **rate(len(rs), n),
                    "in_responsibilities_section": sum(1 for r in rs if r.responsibility_basis == "section"),
                    "whole_description_fallback": sum(1 for r in rs if r.responsibility_basis != "section")})
    return with_section, out


def cloud_rows(records: list[Record]) -> list[dict]:
    """Platform named explicitly, or implied by any first-party service."""
    from .taxonomy import COMPILED
    implies: dict[str, set[str]] = {}
    for c in COMPILED:
        if c.entry.implies:
            implies.setdefault(c.entry.name, set()).add(c.entry.implies)
    explicit_name = {"AWS": "AWS", "Azure": "Microsoft Azure", "GCP": "Google Cloud (GCP)"}
    n = len(records)
    out = []
    for platform, entry in explicit_name.items():
        named = inferred = both = 0
        for r in records:
            names = {m.name for m in r.mentions}
            has_named = entry in names
            has_inferred = any(platform in implies.get(x, ()) for x in names)
            named += has_named
            inferred += has_named or has_inferred
            both += has_named and has_inferred
        row = rate(named, n)
        out.append({"platform": platform, **row, "explicit_or_first_party_service": inferred,
                    "inferred_pct": round(100 * inferred / n, 1) if n else None, "both": both})
    return out


def company_rows(records: list[Record], top: int = 15) -> list[dict]:
    n = len(records)
    c = Counter(r.company for r in records)
    return [{"company": company, "count": k, "pct": round(100 * k / n, 1) if n else None} for company, k in c.most_common(top)]


def concentration(records: list[Record]) -> dict:
    n = len(records)
    c = Counter(r.company for r in records)
    top1 = c.most_common(1)[0][1] if c else 0
    top10 = sum(k for _, k in c.most_common(10))
    return {"companies": len(c), "postings": n, "top1_share_pct": round(100 * top1 / n, 1) if n else None,
            "top10_share_pct": round(100 * top10 / n, 1) if n else None,
            "companies_with_one_posting": sum(1 for k in c.values() if k == 1)}


def reposts(records: list[Record]) -> dict:
    keys = Counter(repost_key(r) for r in records)
    return {"postings": len(records), "distinct_company_title_pairs": len(keys),
            "extra_copies": sum(k - 1 for k in keys.values()),
            "pairs_with_multiple_postings": sum(1 for k in keys.values() if k > 1)}


def industry_rows(records: list[Record], top: int = 15) -> list[dict]:
    c = Counter(r.industry or "not stated" for r in records)
    return [{"industry": k, "count": n} for k, n in c.most_common(top)]


def example_links(records: list[Record], name: str, k: int = 3, context: str | None = MANDATORY) -> list[str]:
    """Direct links to postings that mention an entry, for citing examples."""
    out = []
    for r in records:
        m = r.mention(name)
        if m and (context is None or context in m.contexts) and r.url:
            out.append(r.url)
        if len(out) >= k:
            break
    return out

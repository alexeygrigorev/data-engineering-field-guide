"""Coverage validation: what the snapshot can and cannot say.

Every check returns ok, warn or fail with the numbers behind it, so a reader
can see whether a difference between cities or tools could come from the
collection rather than from the market.
"""
from __future__ import annotations

from collections import Counter, defaultdict

from . import aggregate as ag
from .classify import Record
from .loader import Card, Snapshot, load_cards

SITE_CAP_PAGES = 35   # Built In stops serving new cards near 40 pages on busy searches


def _check(status: str, text: str) -> dict:
    return {"status": status, "detail": text}


def listing_coverage(snapshot: Snapshot) -> tuple[list[dict], list[dict]]:
    """One row per (city, query) and the checks that follow from them."""
    cards = load_cards(snapshot.directory)
    per_page: dict[tuple[str, str, int], int] = Counter((c.city, c.query, c.page) for c in cards)
    rows = []
    for cov in snapshot.coverage_listing:
        city, query = cov["city"], cov["query"]
        pages = sorted(p for (ci, q, p) in per_page if ci == city and q == query)
        last = per_page.get((city, query, pages[-1]), 0) if pages else 0
        typical = Counter(per_page[(city, query, p)] for p in pages).most_common(1)[0][0] if pages else 0
        rows.append({
            "city": city, "query": query, "pages_fetched": cov.get("pages_fetched"),
            "pages_with_new_cards": len(pages), "cards": cov.get("cards"), "unique_ids": cov.get("unique_ids"),
            "status": cov.get("status"), "error": cov.get("error"),
            "cards_on_last_page": last, "typical_page_size": typical,
            "site_cap_suspected": bool(len(pages) >= SITE_CAP_PAGES and last >= 0.5 * typical and cov.get("status") == "complete"),
        })
    checks = []
    flagged = [r for r in rows if r["site_cap_suspected"]]
    if flagged:
        checks.append(_check("warn", "Site cap suspected (about 40 pages) for: " + "; ".join(
            f"{r['city']}/{r['query']} ({r['pages_with_new_cards']} pages, {r['unique_ids']} ids)" for r in flagged)
            + ". The search probably has more results than Built In served, so that city is under-covered and ordered by the site's ranking."))
    not_complete = [r for r in rows if r["status"] != "complete"]
    if not_complete:
        checks.append(_check("fail", "Listing walk not complete for: " + "; ".join(f"{r['city']}/{r['query']} ({r['status']})" for r in not_complete)))
    else:
        checks.append(_check("ok", f"All {len(rows)} (city, query) walks completed; {sum(r['unique_ids'] for r in rows)} results counted across queries, including IDs seen in more than one query."))
    return rows, checks


def overlap(snapshot: Snapshot) -> dict:
    """How much the searches repeat each other."""
    cards = load_cards(snapshot.directory)
    cities: dict[str, set[str]] = defaultdict(set)
    queries: dict[str, set[str]] = defaultdict(set)
    per_id_cities: dict[str, set[str]] = defaultdict(set)
    per_id_queries: dict[str, set[str]] = defaultdict(set)
    for c in cards:
        cities[c.city].add(c.job_id)
        queries[c.query].add(c.job_id)
        per_id_cities[c.job_id].add(c.city)
        per_id_queries[c.job_id].add(c.query)
    return {
        "cards": len(cards),
        "unique_ids": len(per_id_cities),
        "ids_in_several_cities": sum(1 for s in per_id_cities.values() if len(s) > 1),
        "ids_in_several_queries": sum(1 for s in per_id_queries.values() if len(s) > 1),
        "per_city_unique_ids": {k: len(v) for k, v in sorted(cities.items())},
        "per_query_unique_ids": {k: len(v) for k, v in sorted(queries.items())},
    }


def title_policy(snapshot: Snapshot) -> list[dict]:
    """Ids per city at each decision of the title policy."""
    rows = []
    per_city_all = Counter()
    per_city_excluded = Counter()
    for c in load_cards(snapshot.directory):
        per_city_all[c.city] += 1
    from .loader import EXCLUDED_FILE
    import csv
    path = snapshot.directory / EXCLUDED_FILE
    if path.is_file():
        with path.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                for city in (row.get("search_cities") or "").split("|"):
                    if city:
                        per_city_excluded[city] += 1
    kept = Counter()
    for p in snapshot.postings:
        for city in p.search_cities:
            kept[(city, p.role_class)] += 1
    for city in sorted(per_city_all):
        rows.append({"city": city, "listing_ids": per_city_all[city], "excluded_by_title_policy": per_city_excluded[city],
                     "core": kept[(city, "core")], "adjacent": kept[(city, "adjacent")]})
    return rows


def detail_fetch(snapshot: Snapshot) -> list[dict]:
    """Fetch failures and texts too short to read (a crawl still running is
    reported by completeness)."""
    checks = []
    rep = snapshot.report()
    total = rep["primary_postings"]
    short = rep[f"short_description_under_{snapshot.min_chars}_chars"]
    usable = rep["usable"]
    failed = {k: v for k, v in snapshot.fetch_status.items() if k != "not-fetched"}
    failed_n = sum(failed.values())
    if failed_n:
        checks.append(_check("warn", f"{failed_n} postings could not be read ({failed}); they are outside every denominator."))
    if total:
        checks.append(_check("ok", f"{usable} of {total} primary postings are usable ({100 * usable / total:.1f}%); "
                                    f"{short} fetched texts are under {snapshot.min_chars} characters and are excluded."))
    else:
        checks.append(_check("fail", "No postings."))
    return checks


def structure(records: list[Record]) -> list[dict]:
    """Can the text be labeled at all?"""
    n = len(records)
    if not n:
        return [_check("fail", "Empty analysis set.")]
    req = sum(1 for r in records if r.has_req_section)
    pref = sum(1 for r in records if r.has_pref_section)
    resp = sum(1 for r in records if r.has_resp_section)
    unlabeled = sum(1 for r in records if r.n_units_labeled == 0)
    split = ag.context_split(records)
    checks = [
        _check("ok", f"{req} of {n} postings ({100 * req / n:.1f}%) have a requirements heading, {pref} ({100 * pref / n:.1f}%) a nice-to-have heading, "
                     f"{resp} ({100 * resp / n:.1f}%) a responsibilities heading."),
        _check("warn" if unlabeled / n > 0.25 else "ok",
               f"{unlabeled} postings ({100 * unlabeled / n:.1f}%) have no mandatory or preferred marker anywhere; their mentions count as unspecified."),
        _check("ok", f"{split['labeled_pct']}% of tool mentions carry a mandatory or preferred label ({split['mandatory']} mandatory, "
                     f"{split['preferred']} preferred, {split['unspecified_only']} unspecified only)."),
    ]
    return checks


def composition(records: list[Record], snapshot: Snapshot) -> tuple[dict, list[dict]]:
    """Who is in the analysis set, and how the set differs from the listings."""
    n_set = ag.analysis_set(records)
    n = len(n_set)
    cities_set = Counter(c for r in n_set for c in (r.search_cities or ["unknown"]))
    cities_all = Counter(c for r in records if r.role_class == "core" for c in (r.search_cities or ["unknown"]))
    countries = Counter(r.country or "not stated" for r in n_set)
    conc = ag.concentration(n_set)
    dropped = {k: len(v) for k, v in ag.excluded_from_core(records).items()}
    facts = {
        "analysis_set": n,
        "excluded_from_core": dropped,
        "by_search_city": dict(cities_set.most_common()),
        "by_country": dict(countries.most_common()),
        "remote_share": round(100 * sum(1 for r in n_set if r.remote) / n, 1) if n else None,
        "multi_location_share": round(100 * sum(1 for r in n_set if r.multi_location) / n, 1) if n else None,
        "seniority": dict(Counter(r.seniority for r in n_set).most_common()),
        "reposts": ag.reposts(n_set),
        "concentration": conc,
        "top_companies": ag.company_rows(n_set, 10),
        "industries": ag.industry_rows(n_set, 10),
        "with_posting_date": sum(1 for r in n_set if r.date_posted),
        "posting_month": dict(sorted(Counter((r.date_posted or "")[:7] for r in n_set if r.date_posted).items())),
    }
    checks = []
    if cities_all:
        biggest_city, biggest_n = cities_all.most_common(1)[0]
        share = 100 * biggest_n / sum(cities_all.values())
        checks.append(_check("warn" if share > 50 else "ok",
                             f"{biggest_city} accounts for {biggest_n} of {sum(cities_all.values())} city-tagged core postings ({share:.1f}%). "
                             "A pooled rate is mostly that city's rate; use the per-city table."))
    checks.append(_check("warn" if (conc["top1_share_pct"] or 0) > 5 else "ok",
                         f"{conc['companies']} employers for {n} postings; the largest has {conc['top1_share_pct']}%, the ten largest {conc['top10_share_pct']}%. "
                         f"{conc['companies_with_one_posting']} employers have one posting."))
    rep = ag.reposts(n_set)
    if rep["extra_copies"]:
        checks.append(_check("warn", f"{rep['extra_copies']} postings share company and title with another posting ({rep['pairs_with_multiple_postings']} pairs); "
                                    "each counts once, so an employer that repeats a wording is weighted more than once."))
    else:
        checks.append(_check("ok", "No two postings in the analysis set share employer and title."))
    if dropped["talent_pool_ad"]:
        checks.append(_check("ok", f"{dropped['talent_pool_ad']} talent-pool ads removed from core; {dropped['management_title']} management-titled postings are reported separately."))
    return facts, checks


def completeness(records: list[Record], snapshot: Snapshot) -> list[dict]:
    """Is the crawl finished, and if not, how is the partial set biased?"""
    checks = []
    total = len(snapshot.postings)
    pending = [p for p in snapshot.postings if p.detail_status == "not-fetched"]
    if pending:
        usable_ids = {p.job_id for p in snapshot.usable}
        city_missing = Counter(c for p in pending for c in (p.search_cities or ["unknown"]))
        city_all = Counter(c for p in snapshot.postings for c in (p.search_cities or ["unknown"]))
        parts = ", ".join(f"{c} {city_missing.get(c, 0)}/{city_all.get(c, 0)}" for c in sorted(city_all))
        checks.append(_check("fail", f"INCOMPLETE CRAWL: {len(pending)} of {total} primary postings are not fetched yet ({total - len(pending)} fetched). "
                                     f"Not fetched by search city: {parts}. The collector fetches in listing order, so the usable set "
                                     "over-represents the cities and postings listed first. Rates from this state must not be published."))
    else:
        checks.append(_check("ok", f"Crawl complete for this snapshot: all {total} primary postings were fetched; "
                                   f"{len(snapshot.short_description)} texts are too short to use."))
    dates = [r.date_posted for r in records if r.date_posted]
    if dates and records:
        checks.append(_check("ok", f"{len(dates)} of {len(records)} usable postings carry a posting date, from {min(dates)} to {max(dates)}; "
                                     f"{sum(1 for r in records if not r.date_posted)} carry none."))
    return checks


def policy_drift(records: list[Record]) -> list[dict]:
    """Do the stored labels still match the policy file as it is now?"""
    drifted = [r for r in records if r.policy_role_class and r.policy_role_class != r.role_class]
    if drifted:
        return [_check("warn", f"{len(drifted)} of {len(records)} usable postings are labeled differently by the current titles.py than in postings_dedup.csv "
                               "(the collector should rebuild); this run uses the stored labels.")]
    return [_check("ok", f"The current titles.py reproduces every stored label ({len(records)} usable postings checked).")]


def coverage_report(snapshot: Snapshot, records: list[Record], with_policy: bool) -> dict:
    listing_rows, checks = listing_coverage(snapshot)
    facts, comp_checks = composition(records, snapshot)
    checks += detail_fetch(snapshot)
    checks += structure([r for r in records if r.role_class == "core"])
    checks += comp_checks
    checks += completeness(records, snapshot)
    if with_policy:
        checks += policy_drift(records)
    failed = [c for c in checks if c["status"] == "fail"]
    warned = [c for c in checks if c["status"] == "warn"]
    return {
        "date": snapshot.date,
        "verdict": "incomplete" if failed else ("usable with caveats" if warned else "usable"),
        "load": snapshot.report(),
        "listing": listing_rows,
        "overlap": overlap(snapshot),
        "title_policy_by_city": title_policy(snapshot),
        "excluded_by_rule": snapshot.excluded_by_rule,
        "composition": facts,
        "checks": checks,
    }


def render_coverage(report: dict, max_checks: int | None = None) -> str:
    lines = [f"Coverage check for snapshot {report['date']}: {report['verdict']}.", ""]
    checks = report["checks"] if max_checks is None else report["checks"][:max_checks]
    for c in checks:
        lines.append(f"- {c['status'].upper()}: {c['detail']}")
    return "\n".join(lines) + "\n"

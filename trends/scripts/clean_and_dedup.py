"""Deterministic cleaning, published-vs-capture date auditing, and 3-stage deduplication
for Data Engineering historical trend datasets.

Keeps Built In historical archive (`provider="builtin_archive"`) and Hacker News
Who is hiring (`provider="hn_whoishiring"`) strictly separate.
"""
from __future__ import annotations

import collections
import datetime as dt
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from regions import cities_of, resolve_regions
from roles import role_of
from taxonomy import extract_terms

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"
DATA_DIR = ROOT / "data"

PLACEHOLDER_PATTERNS = re.compile(
    r"^(\s*|\.+|description\s+here|\$\{desc\})$",
    re.I,
)
ISO_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def norm_key(s: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())


def content_hash(title: str, company: str, desc: str) -> str:
    payload = f"{norm_key(title)}|{norm_key(company)}|{re.sub(r'\s+', ' ', (desc or '').strip().lower())[:2000]}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def parse_iso_date(s: str | None) -> dt.date | None:
    if not s:
        return None
    m = ISO_DATE.match(s.strip()[:10])
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def parse_capture_date(ts: str | None) -> dt.date | None:
    if not ts or len(ts) < 8 or not ts[:8].isdigit():
        return None
    try:
        return dt.date(int(ts[:4]), int(ts[4:6]), int(ts[6:8]))
    except ValueError:
        return None


def is_placeholder(desc: str | None) -> bool:
    d = (desc or "").strip()
    return len(d) < 80 or bool(PLACEHOLDER_PATTERNS.match(d))


def clean_builtin_records(raw_records: list[dict]) -> tuple[list[dict], dict]:
    """Clean and 3-stage deduplicate Built In archive records.

    Stages:
      0. Validate title role (must match Data Engineering role_of) and non-placeholder description.
      1. Deduplicate by (archive_provider, job_id or canonical url), keeping earliest posted_date / capture_timestamp.
      2. Deduplicate by content_hash (normalized title|company|description[:2000]).
      3. Deduplicate reposts by (norm(company), norm(title), sorted(locations)), keeping earliest posted_date / capture_timestamp.
    """
    audit = collections.Counter()
    audit["raw_in"] = len(raw_records)

    valid: list[dict] = []
    for rec in raw_records:
        if not rec:
            audit["rejected_null"] += 1
            continue
        title = (rec.get("title") or "").strip()
        desc = (rec.get("description") or "").strip()
        if is_placeholder(desc):
            audit["rejected_placeholder_or_short"] += 1
            continue
        r = role_of(title)
        if not r:
            audit["rejected_non_de_title"] += 1
            continue

        locs = rec.get("locations") or ([] if not rec.get("location") else [rec["location"]])
        primary_region, regions_all = resolve_regions(locs, remote=bool(rec.get("remote")))
        cities = cities_of(locs)

        posted_d = parse_iso_date(rec.get("posted_date"))
        cap_d = parse_capture_date(rec.get("capture_timestamp"))
        lag_days = (cap_d - posted_d).days if (posted_d and cap_d) else None
        posted_month = f"{posted_d.year:04d}-{posted_d.month:02d}" if posted_d else ""
        capture_month = rec.get("capture_month") or (f"{cap_d.year:04d}-{cap_d.month:02d}" if cap_d else "")

        cleaned = {
            "job_id": str(rec.get("job_id") or ""),
            "provider": "builtin_archive",
            "archive_source": rec.get("archive_source") or "unknown",
            "crawl_id": rec.get("crawl_id") or "",
            "archive_ref": rec.get("archive_ref") or "",
            "title": title,
            "company": (rec.get("company") or "").strip(),
            "role": r,
            "locations": locs,
            "n_locations": len(locs),
            "region": primary_region,
            "regions_all": regions_all,
            "cities": cities,
            "remote": bool(rec.get("remote")),
            "employment_type": rec.get("employment_type") or "",
            "posted_date": posted_d.isoformat() if posted_d else "",
            "posted_month": posted_month,
            "capture_timestamp": rec.get("capture_timestamp") or "",
            "capture_month": capture_month,
            "capture_minus_posted_days": lag_days,
            "month_basis": "posted_date" if posted_month else "capture_month",
            "url": (rec.get("url") or "").split("?")[0],
            "description": desc,
            "desc_len": len(desc),
            "content_hash": content_hash(title, rec.get("company") or "", desc),
            "terms": extract_terms(title, desc),
            "dup_ids": [],
        }
        valid.append(cleaned)

    def sort_key(x: dict) -> tuple[str, str, str]:
        return (
            x["posted_date"] or "9999-99-99",
            x["capture_timestamp"] or "99999999999999",
            x["job_id"],
        )

    valid.sort(key=sort_key)

    # Stage 1: dedup by (job_id or url)
    by_id: dict[str, dict] = {}
    stage1: list[dict] = []
    for row in valid:
        k = row["job_id"] or row["url"]
        if k in by_id:
            audit["dedup_stage1_job_id"] += 1
            by_id[k]["dup_ids"].append(f"{row['crawl_id']}:{row['job_id']}")
        else:
            by_id[k] = row
            stage1.append(row)

    # Stage 2: dedup by content_hash
    by_hash: dict[str, dict] = {}
    stage2: list[dict] = []
    for row in stage1:
        h = row["content_hash"]
        if h in by_hash:
            audit["dedup_stage2_content_hash"] += 1
            by_hash[h]["dup_ids"].append(row["job_id"])
        else:
            by_hash[h] = row
            stage2.append(row)

    # Stage 3: dedup reposts by (norm(company), norm(title), sorted(norm(locs)))
    by_repost: dict[tuple[str, str, tuple[str, ...]], dict] = {}
    stage3: list[dict] = []
    for row in stage2:
        rk = (
            norm_key(row["company"]),
            norm_key(row["title"]),
            tuple(sorted(norm_key(l) for l in row["locations"])),
        )
        if rk[0] and rk[1] and rk in by_repost:
            audit["dedup_stage3_repost"] += 1
            by_repost[rk]["dup_ids"].append(row["job_id"])
        else:
            if rk[0] and rk[1]:
                by_repost[rk] = row
            stage3.append(row)

    audit["clean_out"] = len(stage3)
    return stage3, dict(audit)


def clean_hn_records(raw_records: list[dict]) -> tuple[list[dict], dict]:
    audit = collections.Counter()
    audit["raw_in"] = len(raw_records)
    seen: set[str] = set()
    out: list[dict] = []
    for rec in raw_records:
        jid = rec.get("job_id") or ""
        if jid in seen:
            audit["dedup_job_id"] += 1
            continue
        seen.add(jid)
        rec["terms"] = extract_terms(rec.get("title") or "", rec.get("description") or "")
        rec["desc_len"] = len(rec.get("description") or "")
        rec["dup_ids"] = []
        out.append(rec)
    audit["clean_out"] = len(out)
    return out, dict(audit)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_jsonl_gz(path: Path, rows: list[dict]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    canonical = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows).encode("utf-8")
    with gzip.open(path, "wb", compresslevel=9) as gz:
        gz.write(canonical)
    return hashlib.sha256(canonical).hexdigest()


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    raw_builtin: list[dict] = []
    for p in [CACHE / "cc_builtin" / "cc_builtin_raw.jsonl", CACHE / "wb_builtin" / "wb_builtin_raw.jsonl"]:
        if p.exists():
            with p.open("r", encoding="utf-8") as fh:
                for ln in fh:
                    if ln.strip():
                        obj = json.loads(ln)
                        if obj.get("record"):
                            raw_builtin.append(obj["record"])

    clean_builtin, builtin_audit = clean_builtin_records(raw_builtin)
    bi_path = DATA_DIR / "builtin_archive_de_clean.jsonl.gz"
    bi_canon_sha = write_jsonl_gz(bi_path, clean_builtin)

    raw_hn: list[dict] = []
    hn_raw_path = CACHE / "hn_hiring" / "hn_whoishiring_raw.jsonl"
    if hn_raw_path.exists():
        with hn_raw_path.open("r", encoding="utf-8") as fh:
            for ln in fh:
                if ln.strip():
                    raw_hn.append(json.loads(ln))
    clean_hn, hn_audit = clean_hn_records(raw_hn)
    hn_path = DATA_DIR / "hn_whoishiring_de_clean.jsonl.gz"
    hn_canon_sha = write_jsonl_gz(hn_path, clean_hn)

    lags = [r["capture_minus_posted_days"] for r in clean_builtin if r["capture_minus_posted_days"] is not None]
    lags.sort()
    def pct(arr: list[int], q: float) -> int | None:
        if not arr:
            return None
        return arr[min(len(arr) - 1, int(len(arr) * q))]

    manifest = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "providers": {
            "builtin_archive": {
                "file": "data/builtin_archive_de_clean.jsonl.gz",
                "canonical_jsonl_sha256": bi_canon_sha,
                "gz_sha256": sha256_file(bi_path),
                "audit": builtin_audit,
                "by_archive_source": dict(collections.Counter(r["archive_source"] for r in clean_builtin)),
                "by_role": dict(collections.Counter(r["role"] for r in clean_builtin)),
                "by_region": dict(collections.Counter(r["region"] for r in clean_builtin)),
                "by_city": dict(collections.Counter(c for r in clean_builtin for c in r["cities"])),
                "by_capture_month": dict(sorted(collections.Counter(r["capture_month"] for r in clean_builtin).items())),
                "by_posted_month": dict(sorted(collections.Counter(r["posted_month"] or "MISSING" for r in clean_builtin).items())),
                "date_audit": {
                    "missing_posted_date": sum(1 for r in clean_builtin if not r["posted_date"]),
                    "posted_eq_capture_month": sum(1 for r in clean_builtin if r["posted_month"] and r["posted_month"] == r["capture_month"]),
                    "posted_gt_90d_before_capture": sum(1 for x in lags if x > 90),
                    "posted_gt_365d_before_capture": sum(1 for x in lags if x > 365),
                    "capture_minus_posted_days_p10_p50_p90": [pct(lags, 0.1), pct(lags, 0.5), pct(lags, 0.9)],
                },
            },
            "hn_whoishiring": {
                "file": "data/hn_whoishiring_de_clean.jsonl.gz",
                "canonical_jsonl_sha256": hn_canon_sha,
                "gz_sha256": sha256_file(hn_path),
                "audit": hn_audit,
                "by_role": dict(collections.Counter(r["role"] for r in clean_hn)),
                "by_region": dict(collections.Counter(r["region"] for r in clean_hn)),
                "by_posted_month": dict(sorted(collections.Counter(r["posted_month"] for r in clean_hn).items())),
            },
        },
    }
    (DATA_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"builtin_clean": len(clean_builtin), "hn_clean": len(clean_hn)}, indent=2))


if __name__ == "__main__":
    main()

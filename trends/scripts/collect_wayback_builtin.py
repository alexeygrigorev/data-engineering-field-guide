"""Targeted Wayback Machine backfill for Built In Data Engineering postings
during the Jul-Sep 2026 Common Crawl gap (2026-07-01 to 2026-09-30).

Uses Wayback CDX API with polite 1.5s pacing and caches results under trends/.cache/.
Cost: $0.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archive_client as a
import builtin_parse as bp
from roles import role_of, slug_of

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "wb_builtin"
CDX_OUT = CACHE / "wb_julsep_cdx.jsonl"
RAW_OUT = CACHE / "wb_builtin_raw.jsonl"


def dump_cdx(from_ts: str = "20260701", to_ts: str = "20260930") -> list[dict]:
    CACHE.mkdir(parents=True, exist_ok=True)
    if CDX_OUT.exists() and CDX_OUT.stat().st_size > 0:
        return [json.loads(ln) for ln in CDX_OUT.open("r", encoding="utf-8") if ln.strip()]
    rows = a.cdx(
        {
            "url": "builtin.com/job/",
            "matchType": "prefix",
            "from": from_ts,
            "to": to_ts,
            "filter": "statuscode:200",
            "fl": "timestamp,original,statuscode,mimetype,digest",
            "collapse": "urlkey",
        }
    )
    assert isinstance(rows, list)
    with CDX_OUT.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return rows


def main(max_fetch: int = 200) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    cdx_rows = dump_cdx()
    by_jid: dict[str, dict] = {}
    for r in cdx_rows:
        url = r.get("original") or ""
        slug, jid = slug_of(url)
        if jid and role_of(slug):
            if jid not in by_jid or r["timestamp"] < by_jid[jid]["timestamp"]:
                by_jid[jid] = r
    print(f"[wb] cdx_total={len(cdx_rows)} de_slug_unique={len(by_jid)}", flush=True)

    done_keys: set[str] = set()
    if RAW_OUT.exists():
        for ln in RAW_OUT.open("r", encoding="utf-8"):
            if ln.strip():
                done_keys.add(json.loads(ln)["key"])

    todo = [(jid, r) for jid, r in sorted(by_jid.items()) if f"wb:{jid}" not in done_keys][:max_fetch]
    ok = 0
    with RAW_OUT.open("a", encoding="utf-8") as out:
        for jid, r in todo:
            key = f"wb:{jid}"
            ts = r["timestamp"]
            orig = r["original"]
            try:
                html_body = a.wayback_raw(ts, orig)
                rec = bp.parse_job_html(html_body, fallback_url=orig)
                if rec:
                    if not rec["job_id"]:
                        rec["job_id"] = jid
                    rec["provider"] = "builtin_archive"
                    rec["archive_source"] = "wayback"
                    rec["crawl_id"] = f"wayback-{ts[:6]}"
                    rec["capture_timestamp"] = ts
                    rec["capture_month"] = f"{ts[:4]}-{ts[4:6]}"
                    rec["archive_ref"] = f"https://web.archive.org/web/{ts}id_/{orig}"
                    rec["slug_role"] = role_of(slug_of(orig)[0])
                    rec["title_role"] = role_of(rec["title"])
                    ok += 1
                row = {"key": key, "job_id": jid, "record": rec}
            except Exception as e:
                row = {"key": key, "job_id": jid, "record": None, "error": str(e)}
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
    print(f"[wb] fetched={len(todo)} parsed_ok={ok}", flush=True)


if __name__ == "__main__":
    main()

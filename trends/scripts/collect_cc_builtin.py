"""Collect trailing 12-month Built In Data Engineering job postings from Common Crawl.

Stage 1: Binary-search Common Crawl ZipNum cluster.idx on data.commoncrawl.org for
`com,builtin)/job/` across monthly crawls (CC-MAIN-2025-43 through CC-MAIN-2026-47).
Stage 2: Filter HTTP 200 captures whose URL slug matches Data Engineering roles
(`roles.role_of(slug)`), fetch the WARC record via HTTPS Range request, and parse
schema.org JSON-LD JobPosting.

Resumable: caches ZipNum index dumps and fetched records under trends/.cache/.
Cost: $0 (public HTTPS range reads from data.commoncrawl.org).
"""
from __future__ import annotations

import gzip
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archive_client as a
import builtin_parse as bp
from roles import role_of, slug_of

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "cc_builtin"
CDX_DIR = CACHE / "cdx"
RAW_OUT = CACHE / "cc_builtin_raw.jsonl"

BASE = "https://data.commoncrawl.org/cc-index/collections/{c}/indexes/"
PREFIX = "com,builtin)/job/"
END = "com,builtin)/job0"

# 14 crawls spanning late Oct 2025 through Nov 2026 (full trailing 12-month window)
DEFAULT_CRAWLS = [
    "CC-MAIN-2025-43",
    "CC-MAIN-2025-47",
    "CC-MAIN-2025-51",
    "CC-MAIN-2026-04",
    "CC-MAIN-2026-08",
    "CC-MAIN-2026-12",
    "CC-MAIN-2026-17",
    "CC-MAIN-2026-21",
    "CC-MAIN-2026-25",
    "CC-MAIN-2026-30",
    "CC-MAIN-2026-34",
    "CC-MAIN-2026-39",
    "CC-MAIN-2026-43",
    "CC-MAIN-2026-47",
]


def _rng(url: str, start: int, end: int) -> bytes:
    return a.get(url, headers={"Range": f"bytes={start}-{end}"}, binary=True)


def _line_at(url: str, pos: int, total: int) -> tuple[int | None, str | None]:
    chunk = _rng(url, pos, min(pos + 4095, total - 1)).decode("utf-8", "replace")
    if pos > 0:
        nl = chunk.find("\n")
        if nl < 0:
            return None, None
        start = pos + nl + 1
        chunk = chunk[nl + 1 :]
    else:
        start = pos
    return start, chunk.split("\n", 1)[0]


def zipnum_blocks(crawl: str, prefix: str = PREFIX, end: str = END) -> list[list[str]]:
    url = BASE.format(c=crawl) + "cluster.idx"
    total = a.head_size(url)
    lo, hi = 0, total
    while hi - lo > 8192:
        mid = (lo + hi) // 2
        _, line = _line_at(url, mid, total)
        if line is None or line.split(" ", 1)[0] >= prefix:
            hi = mid
        else:
            lo = mid
    out: list[list[str]] = []
    prev: list[str] | None = None
    pos = lo
    while True:
        data = _rng(url, pos, min(pos + 65535, total - 1)).decode("utf-8", "replace")
        lines = data.split("\n")
        if pos > 0 and pos == lo:
            lines = lines[1:]
        last_complete = lines[:-1] if pos + 65536 < total else lines
        for ln in last_complete:
            if not ln:
                continue
            key = ln.split(" ", 1)[0]
            f = ln.split("\t")
            if key < prefix:
                prev = f
                continue
            if prev is not None and not out:
                out.append(prev)
            if key >= end:
                return out
            out.append(f)
        if pos + 65536 >= total:
            return out
        pos = pos + len(data.encode("utf-8")) - len(lines[-1].encode("utf-8"))


def dump_crawl_cdx(crawl: str) -> Path:
    CDX_DIR.mkdir(parents=True, exist_ok=True)
    dest = CDX_DIR / f"{crawl}.jsonl"
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    rows = []
    for f in zipnum_blocks(crawl):
        _, fname, off, length = f[0], f[1], int(f[2]), int(f[3])
        raw = _rng(BASE.format(c=crawl) + fname, off, off + length - 1)
        for ln in gzip.decompress(raw).decode("utf-8", "replace").splitlines():
            key, ts, js = ln.split(" ", 2)
            if not key.startswith(PREFIX):
                continue
            j = json.loads(js)
            rows.append(
                {
                    "timestamp": ts,
                    "url": j.get("url"),
                    "status": j.get("status"),
                    "mime": j.get("mime"),
                    "length": j.get("length"),
                    "offset": j.get("offset"),
                    "filename": j.get("filename"),
                }
            )
    tmp = dest.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    tmp.replace(dest)
    return dest


def fetch_one(crawl: str, jid: str, r: dict) -> dict:
    key = f"{crawl}:{jid}"
    try:
        html_body = a.cc_record(r["filename"], r["offset"], r["length"])
        rec = bp.parse_job_html(html_body, fallback_url=r["url"])
        if rec:
            if not rec["job_id"]:
                rec["job_id"] = jid
            rec["provider"] = "builtin_archive"
            rec["archive_source"] = "common_crawl"
            rec["crawl_id"] = crawl
            rec["capture_timestamp"] = r["timestamp"]
            rec["capture_month"] = f"{r['timestamp'][:4]}-{r['timestamp'][4:6]}"
            rec["archive_ref"] = f"{r['filename']}@{r['offset']}+{r['length']}"
            rec["slug_role"] = role_of(slug_of(r["url"])[0])
            rec["title_role"] = role_of(rec["title"])
        return {"key": key, "crawl": crawl, "job_id": jid, "record": rec}
    except Exception as e:
        return {"key": key, "crawl": crawl, "job_id": jid, "record": None, "error": str(e)}


def main(crawls: list[str] | None = None, max_workers: int = 3) -> None:
    crawls = crawls or DEFAULT_CRAWLS
    CACHE.mkdir(parents=True, exist_ok=True)

    done_keys: set[str] = set()
    if RAW_OUT.exists():
        with RAW_OUT.open("r", encoding="utf-8") as fh:
            for ln in fh:
                if ln.strip():
                    done_keys.add(json.loads(ln)["key"])

    stats = []
    for crawl in crawls:
        cdx_path = dump_crawl_cdx(crawl)
        total_rows = 0
        ok_200 = 0
        by_jid: dict[str, dict] = {}
        with cdx_path.open("r", encoding="utf-8") as fh:
            for ln in fh:
                total_rows += 1
                r = json.loads(ln)
                if str(r.get("status")) != "200":
                    continue
                ok_200 += 1
                slug, jid = slug_of(r.get("url") or "")
                if jid and role_of(slug):
                    if jid not in by_jid or r["timestamp"] < by_jid[jid]["timestamp"]:
                        by_jid[jid] = r
        todo = [(jid, r) for jid, r in sorted(by_jid.items()) if f"{crawl}:{jid}" not in done_keys]
        fetched_ok = 0
        if todo:
            with RAW_OUT.open("a", encoding="utf-8") as out, ThreadPoolExecutor(max_workers=max_workers) as ex:
                futs = [ex.submit(fetch_one, crawl, jid, r) for jid, r in todo]
                for fut in as_completed(futs):
                    res = fut.result()
                    if res.get("record"):
                        fetched_ok += 1
                    out.write(json.dumps(res, ensure_ascii=False) + "\n")
                    out.flush()
                    done_keys.add(res["key"])
        row_stat = {
            "crawl": crawl,
            "cdx_total": total_rows,
            "cdx_200": ok_200,
            "de_slug_unique_jids": len(by_jid),
            "newly_fetched": len(todo),
            "newly_parsed_ok": fetched_ok,
        }
        stats.append(row_stat)
        print(json.dumps(row_stat), flush=True)

    (CACHE / "cc_collect_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or None)

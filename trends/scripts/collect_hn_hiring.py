"""Collect Hacker News 'Who is hiring?' monthly threads (Nov 2025 - Nov 2026)
for Data Engineering roles via the public Algolia HN API.

Kept strictly separately labeled (`provider="hn_whoishiring"`) as an independent
corroboration source, matching the Agentic Engineering Field Guide methodology.
Cost: $0, no authentication required.
"""
from __future__ import annotations

import html as htmlmod
import json
import re
import sys
import urllib.parse
from pathlib import Path

from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archive_client as a
from regions import cities_of, resolve_regions
from roles import role_of

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache" / "hn_hiring"
RAW_OUT = CACHE / "hn_whoishiring_raw.jsonl"

TARGET_MONTHS = [
    ("2025-11", "November 2025"),
    ("2025-12", "December 2025"),
    ("2026-01", "January 2026"),
    ("2026-02", "February 2026"),
    ("2026-03", "March 2026"),
    ("2026-04", "April 2026"),
    ("2026-05", "May 2026"),
    ("2026-06", "June 2026"),
    ("2026-07", "July 2026"),
    ("2026-08", "August 2026"),
    ("2026-09", "September 2026"),
    ("2026-10", "October 2026"),
    ("2026-11", "November 2026"),
]


def html_to_text(s: str) -> str:
    if not s:
        return ""
    soup = BeautifulSoup(htmlmod.unescape(s), "html.parser")
    for p in soup.find_all("p"):
        p.insert_before("\n")
    return re.sub(r"\n{3,}", "\n\n", soup.get_text()).strip()


def find_thread_id(month_label: str) -> tuple[str | None, str | None]:
    q = urllib.parse.urlencode(
        {
            "query": f"Ask HN: Who is hiring? ({month_label})",
            "tags": "story,author_whoishiring",
            "hitsPerPage": 5,
        }
    )
    data = json.loads(a.get(f"https://hn.algolia.com/api/v1/search?{q}"))
    for hit in data.get("hits", []):
        title = hit.get("title") or ""
        if "who is hiring?" in title.lower() and month_label.lower() in title.lower():
            return str(hit["objectID"]), title
    return None, None


def fetch_top_level_comments(story_id: str) -> list[dict]:
    """Fetch top-level comments on a Who is hiring thread via Algolia."""
    out: list[dict] = []
    page = 0
    while True:
        q = urllib.parse.urlencode(
            {
                "tags": f"comment,story_{story_id}",
                "hitsPerPage": 500,
                "page": page,
            }
        )
        data = json.loads(a.get(f"https://hn.algolia.com/api/v1/search?{q}"))
        hits = data.get("hits", [])
        for h in hits:
            if str(h.get("parent_id")) == str(story_id):
                out.append(h)
        if page + 1 >= data.get("nbPages", 0):
            break
        page += 1
    return out


def parse_hn_comment(hit: dict, month: str, story_id: str) -> dict | None:
    text = html_to_text(hit.get("comment_text") or "")
    if len(text) < 40:
        return None
    first_line = text.splitlines()[0].strip()
    # Match DE role in first line (header) or explicitly in body
    r = role_of(first_line) or role_of(text[:600])
    if not r:
        return None
    parts = [p.strip() for p in first_line.split("|") if p.strip()]
    company = parts[0][:120] if parts else (hit.get("author") or "")
    locs = parts[1:] if len(parts) > 1 else [first_line]
    remote = bool(re.search(r"\bremote\b", first_line, re.I))
    primary_region, regions_all = resolve_regions(locs, remote=remote)
    created = (hit.get("created_at") or "")[:10]
    cid = str(hit.get("objectID") or "")
    return {
        "job_id": f"hn-{cid}",
        "provider": "hn_whoishiring",
        "archive_source": "hn_algolia_api",
        "crawl_id": f"hn-story-{story_id}",
        "title": first_line[:240],
        "company": company,
        "role": r,
        "locations": locs[:5],
        "region": primary_region,
        "regions_all": regions_all,
        "cities": cities_of(locs),
        "remote": remote,
        "posted_date": created,
        "posted_month": month,
        "capture_month": month,
        "month_basis": "published_thread",
        "url": f"https://news.ycombinator.com/item?id={cid}",
        "description": text,
    }


def main() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    thread_stats: list[dict] = []
    for month, label in TARGET_MONTHS:
        sid, title = find_thread_id(label)
        if not sid:
            thread_stats.append({"month": month, "story_id": None, "top_comments": 0, "de_matched": 0})
            print(f"[hn] {month}: thread not found", flush=True)
            continue
        comments = fetch_top_level_comments(sid)
        matched = 0
        for c in comments:
            rec = parse_hn_comment(c, month, sid)
            if rec:
                records.append(rec)
                matched += 1
        st = {
            "month": month,
            "story_id": sid,
            "thread_title": title,
            "top_comments": len(comments),
            "de_matched": matched,
        }
        thread_stats.append(st)
        print(json.dumps(st), flush=True)

    with RAW_OUT.open("w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    (CACHE / "hn_collect_stats.json").write_text(json.dumps(thread_stats, indent=2), encoding="utf-8")
    print(f"[hn] total_de_records={len(records)}", flush=True)


if __name__ == "__main__":
    main()

"""Polite HTTP clients for free historical web archives and public APIs.

Adapted from research-dump/agentic-engineering-field-guide/data/historical/scripts/archive_client.py.
Rate-limited per host with exponential backoff on 429/5xx.
"""
from __future__ import annotations

import gzip
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

UA = "data-engineering-field-guide-trends/0.1 (polite archive research)"
MIN_INTERVAL = {
    "web.archive.org": 1.5,
    "index.commoncrawl.org": 1.0,
    "data.commoncrawl.org": 0.15,
    "hn.algolia.com": 0.25,
}
_last: dict[str, float] = {}
_lock = threading.Lock()


class ArchiveError(Exception):
    pass


def _wait(host: str) -> None:
    gap = MIN_INTERVAL.get(host, 1.0)
    with _lock:
        now = time.time()
        slot = max(now, _last.get(host, 0.0) + gap)
        _last[host] = slot
    if slot > now:
        time.sleep(slot - now)


def get(url: str, headers: dict[str, str] | None = None, retries: int = 6,
        timeout: int = 120, binary: bool = False):
    host = urllib.parse.urlparse(url).netloc
    h = {"User-Agent": UA}
    if headers:
        h.update(headers)
    delay = 5
    last_err: Exception | None = None
    for _ in range(retries):
        _wait(host)
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
            if body[:2] == b"\x1f\x8b" and not binary:
                body = gzip.decompress(body)
            if not binary:
                text = body.decode("utf-8", "replace")
                if "Temporarily Offline" in text[:3000] and "Internet Archive" in text[:3000]:
                    raise ArchiveError("IA temporarily offline")
                return text
            return body
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code == 404:
                raise
            if e.code not in (429, 500, 502, 503, 504):
                raise
        except (ArchiveError, urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            last_err = e
        time.sleep(delay)
        delay = min(delay * 2, 180)
    raise ArchiveError(f"giving up on {url}: {last_err}")


def head_size(url: str, timeout: int = 60) -> int:
    host = urllib.parse.urlparse(url).netloc
    _wait(host)
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return int(r.headers["Content-Length"])


def cdx(params: dict) -> list[dict] | int:
    """Wayback CDX query. Returns list of dict rows or page count."""
    p = dict(params)
    p.setdefault("output", "json")
    url = "https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(p, doseq=True)
    text = get(url)
    if p.get("showNumPages"):
        return int(re.findall(r"\d+", text)[-1])
    if not text.strip():
        return []
    rows = json.loads(text)
    if not rows:
        return []
    head = rows[0]
    return [dict(zip(head, r)) for r in rows[1:]]


def wayback_raw(timestamp: str, original: str) -> str:
    """Original archived bytes (id_ = no Wayback toolbar/rewrite)."""
    return get(f"https://web.archive.org/web/{timestamp}id_/{original}")


def cc_record(filename: str, offset: int | str, length: int | str) -> str:
    rng = f"bytes={int(offset)}-{int(offset) + int(length) - 1}"
    raw = get("https://data.commoncrawl.org/" + filename, headers={"Range": rng}, binary=True)
    data = gzip.decompress(raw)
    parts = data.split(b"\r\n\r\n", 2)
    return parts[2].decode("utf-8", "replace") if len(parts) == 3 else ""

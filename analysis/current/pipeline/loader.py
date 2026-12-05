"""Load one collector snapshot from job-market/data/<date>/ into records.

The collector publishes:

  postings_dedup.csv      one row per primary Built In job id with the title
                          policy's role_class and title_rule, search cities and
                          queries, dedup fields and detail_status
  descriptions.jsonl.gz   {"id": ..., "description_html": ...} per fetched posting
  listing_cards.jsonl     one row per listing card per (city, query, page)
  coverage_listing.json   pages, cards and status per (city, query)
  excluded_hits.csv       search hits the title policy dropped, with the rule id
  detail.jsonl            the raw fetch log (also the live file while a crawl runs)

While a crawl is still running the descriptions can be read from detail.jsonl
instead of the published archive. Every posting without usable description text
is reported with a reason; nothing is dropped silently. The description is
converted from HTML to plain text here; posting prose is never written to the
output tables.

A directory without postings_dedup.csv is read in the older shape of the sibling
Field Guides (one YAML or JSONL record per posting with a plain-text
description, plus a listing CSV with id, link and city). Those records carry no
role class; the title policy then supplies it.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

import yaml

POSTINGS_FILE = "postings_dedup.csv"
DESCRIPTIONS_FILE = "descriptions.jsonl.gz"
DETAIL_FILE = "detail.jsonl"
CARDS_FILE = "listing_cards.jsonl"
COVERAGE_FILE = "coverage_listing.json"
EXCLUDED_FILE = "excluded_hits.csv"

MIN_DESCRIPTION_CHARS = 200


@dataclass
class Posting:
    job_id: str
    title: str
    company: str
    url: str | None
    description: str
    role_class: str
    title_rule: str
    search_cities: list[str] = field(default_factory=list)
    search_queries: list[str] = field(default_factory=list)
    locations: list[str] = field(default_factory=list)
    in_city_location_match: list[str] = field(default_factory=list)
    location_overlap: bool = False
    remote: bool | None = None
    employment_type: str | None = None
    industry: str | None = None
    salary_raw: str | None = None
    date_posted: str | None = None
    valid_through: str | None = None
    detail_status: str | None = None
    dedup_group_size: int = 1


@dataclass
class Card:
    job_id: str
    title: str
    company: str
    city: str
    query: str
    page: int


@dataclass
class Snapshot:
    directory: Path
    date: str
    postings: list[Posting]                 # primary postings, sorted by id
    min_chars: int
    non_primary_rows: int = 0
    listing_cards: int = 0
    listing_unique_ids: int = 0
    excluded_hits: int = 0
    excluded_by_rule: dict[str, int] = field(default_factory=dict)
    coverage_listing: list[dict] = field(default_factory=list)
    no_description: list[str] = field(default_factory=list)       # job ids: never fetched or failed
    fetch_status: dict[str, int] = field(default_factory=dict)    # detail_status -> count
    short_description: list[str] = field(default_factory=list)    # under min_chars

    @property
    def usable(self) -> list[Posting]:
        """Postings with enough description text to read."""
        return [p for p in self.postings if len(p.description) >= self.min_chars]

    @property
    def core(self) -> list[Posting]:
        return [p for p in self.usable if p.role_class == "core"]

    def report(self) -> dict:
        return {
            "date": self.date,
            "primary_postings": len(self.postings),
            "non_primary_duplicates": self.non_primary_rows,
            "listing_cards": self.listing_cards,
            "listing_unique_ids": self.listing_unique_ids,
            "excluded_hits": self.excluded_hits,
            "excluded_by_rule": self.excluded_by_rule,
            "detail_status": dict(sorted(self.fetch_status.items())),
            "no_description": len(self.no_description),
            f"short_description_under_{self.min_chars}_chars": len(self.short_description),
            "usable": len(self.usable),
            "usable_core": len(self.core),
            "usable_adjacent": sum(1 for p in self.usable if p.role_class == "adjacent"),
        }


class _TextExtractor(HTMLParser):
    """HTML to text: block elements and list items start a new line; a <br>
    inside a list item continues it on an indented line."""
    BLOCKS = {"p", "div", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "table",
              "tr", "blockquote", "pre", "header", "footer", "dl", "dt", "dd", "li"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.in_li = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag == "li":
            self.out.append("\n- ")
            self.in_li += 1
        elif tag == "br":
            self.out.append("\n  " if self.in_li else "\n")
        elif tag in self.BLOCKS:
            self.out.append("\n\n")
        elif tag in ("td", "th"):
            self.out.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag == "li":
            self.in_li = max(0, self.in_li - 1)
        elif tag in self.BLOCKS:
            self.out.append("\n\n")

    def handle_data(self, data: str) -> None:
        self.out.append(data)


def html_to_text(html: str) -> str:
    parser = _TextExtractor()
    try:
        parser.feed(html or "")
        parser.close()
    except Exception:  # malformed markup: keep whatever was collected
        pass
    text = "".join(parser.out).replace("\xa0", " ").replace("\u200b", "")
    out: list[str] = []
    for raw in text.split("\n"):
        continuation = raw.startswith("  ") and bool(raw.strip())
        line = " ".join(raw.split())
        if not line:
            if out and out[-1] != "":
                out.append("")
            continue
        out.append(("  " + line) if continuation else line)
    while out and out[0] == "":
        out.pop(0)
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out)


def _split(value: str | None) -> list[str]:
    if not value:
        return []
    return [v.strip() for v in value.split("|") if v.strip()]


def _text(value: str | None) -> str | None:
    if value is None:
        return None
    text = " ".join(str(value).split())
    return text or None


def _flag(value: str | None) -> bool | None:
    if value in ("0", "1"):
        return value == "1"
    return None


def _norm_id(value) -> str | None:
    text = "" if value is None else str(value).strip()
    if text.endswith(".0") and text[:-2].isdigit():
        text = text[:-2]
    return text or None


def _looks_like_html(text: str) -> bool:
    return bool(re.search(r"<(?:p|br|li|div|ul|ol|h[1-6])\b", text, re.I))


def posting_from_legacy(raw: dict) -> Posting | None:
    """One posting in the sibling Field Guides' record shape."""
    job_id = _norm_id(raw.get("job_id") if raw.get("job_id") is not None else raw.get("id"))
    description = raw.get("description")
    if job_id is None or not isinstance(description, str):
        return None
    location = _text(raw.get("location"))
    locations = [_text(x) for x in (raw.get("locations") or [])]
    locations = [x for x in locations if x] or ([location] if location else [])
    city = _text(raw.get("city"))
    posted = raw.get("posted_date")
    if hasattr(posted, "isoformat"):
        posted = posted.isoformat()
    return Posting(
        job_id=job_id,
        title=_text(raw.get("title")) or "",
        company=_text(raw.get("company")) or "",
        url=_text(raw.get("url") or raw.get("link")),
        description=html_to_text(description) if _looks_like_html(description) else description,
        role_class="",
        title_rule="",
        search_cities=[city] if city else [],
        locations=locations,
        remote=raw.get("remote") if isinstance(raw.get("remote"), bool) else None,
        employment_type=_text(raw.get("work_type") or raw.get("employment_type")),
        industry=_text(raw.get("industry")),
        date_posted=_text(posted),
    )


def _legacy_records(path: Path):
    if path.suffix == ".jsonl":
        yield from _read_jsonl(path)
        return
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    yield from data if isinstance(data, list) else [data]


def _load_legacy(directory: Path, min_chars: int) -> Snapshot:
    snapshot = Snapshot(directory=directory, date=directory.name, postings=[], min_chars=min_chars)
    seen: dict[str, Posting] = {}
    for path in sorted(p for p in directory.rglob("*") if p.suffix in (".yaml", ".yml", ".jsonl") and p.is_file()):
        try:
            for raw in _legacy_records(path):
                if isinstance(raw, dict):
                    posting = posting_from_legacy(raw)
                    if posting is not None and posting.job_id not in seen:
                        seen[posting.job_id] = posting
        except Exception as exc:
            snapshot.fetch_status[f"error: {type(exc).__name__} in {path.name}"] = 1
    listing: dict[str, dict] = {}
    for path in sorted(directory.rglob("*.csv")):
        try:
            with path.open(encoding="utf-8", newline="") as fh:
                reader = csv.DictReader(fh)
                if not {"id", "link"} <= set(reader.fieldnames or []):
                    continue
                for row in reader:
                    job_id = _norm_id(row.get("id"))
                    if job_id:
                        listing.setdefault(job_id, row)
        except (OSError, UnicodeDecodeError):
            continue
    for job_id, posting in seen.items():
        row = listing.get(job_id)
        if row is not None:
            posting.search_cities = [_text(row["city"])] if _text(row.get("city")) else posting.search_cities
            posting.url = posting.url or _text(row.get("link"))
        if not posting.description.strip():
            snapshot.no_description.append(job_id)
        elif len(posting.description) < min_chars:
            snapshot.short_description.append(job_id)
    snapshot.postings = list(seen.values())
    snapshot.listing_unique_ids = len(listing)
    return snapshot


def _read_jsonl(path: Path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as fh:  # type: ignore[operator]
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def read_descriptions(directory: Path, live: bool = False) -> dict[str, str]:
    """Map job id -> description HTML. The published archive is used unless
    `live` asks for the fetch log of a crawl that is still running."""
    path = directory / (DETAIL_FILE if live else DESCRIPTIONS_FILE)
    if not path.is_file():
        return {}
    html: dict[str, str] = {}
    for rec in _read_jsonl(path):
        if rec.get("description_html"):
            html[str(rec["id"])] = rec["description_html"]
    return html


def read_details(directory: Path) -> dict[str, dict]:
    """Map job id -> fetch-log record. The postings table is built by the
    collector at one point in time; the fetch log is the fresher source for
    postings that were still being fetched when the table was built."""
    path = directory / DETAIL_FILE
    if not path.is_file():
        return {}
    out: dict[str, dict] = {}
    for rec in _read_jsonl(path):
        if not rec.get("error"):
            out[str(rec["id"])] = rec
    return out


def _detail_status(rec: dict | None, row_status: str | None) -> str | None:
    if rec is None:
        return row_status
    return "ok" if rec.get("description_html") else "no JobPosting JSON-LD"


def _salary(rec: dict) -> str | None:
    value = rec.get("salary")
    if isinstance(value, dict):
        value = value.get("value", value)
    return _text(json.dumps(value)) if value not in (None, "", {}) else None


def _status_key(status: str | None) -> str | None:
    if not status or status == "ok":
        return None
    if status.startswith("error"):
        return "error: " + status.split(":", 1)[-1].strip()[:70]
    return status


def load_snapshot(directory: Path, min_chars: int = MIN_DESCRIPTION_CHARS, live: bool = False) -> Snapshot:
    directory = Path(directory)
    postings_path = directory / POSTINGS_FILE
    if not postings_path.is_file():
        legacy = _load_legacy(directory, min_chars)
        if legacy.postings or legacy.listing_unique_ids:
            return legacy
        raise FileNotFoundError(
            f"{postings_path} not found and no postings in the sibling Field Guides' shape under {directory}. "
            "The analysis reads a collector snapshot; run the collector first "
            "(job-market/scripts/collect.py, then build.py <date>) or point --data at job-market/data/<date>."
        )
    html = read_descriptions(directory, live=live)
    details = read_details(directory)
    snapshot = Snapshot(directory=directory, date=directory.name, postings=[], min_chars=min_chars)
    with postings_path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row.get("is_primary") == "0":
                snapshot.non_primary_rows += 1
                continue
            job_id = str(row["id"]).strip()
            detail = details.get(job_id)
            text = html_to_text(html.get(job_id) or (detail or {}).get("description_html", ""))
            status = _detail_status(detail, _text(row.get("detail_status")))
            key = _status_key(status)
            if key:
                snapshot.fetch_status[key] = snapshot.fetch_status.get(key, 0) + 1
            if not text.strip():
                snapshot.no_description.append(job_id)
            elif len(text) < min_chars:
                snapshot.short_description.append(job_id)
            snapshot.postings.append(Posting(
                job_id=job_id,
                title=_text((detail or {}).get("title")) or _text(row.get("title")) or "",
                company=_text((detail or {}).get("company")) or _text(row.get("company")) or "",
                url=_text(row.get("link")),
                description=text,
                role_class=(row.get("role_class") or "").strip(),
                title_rule=(row.get("title_rule") or "").strip(),
                search_cities=_split(row.get("search_cities")),
                search_queries=_split(row.get("search_queries")),
                locations=[x for x in ((detail or {}).get("locations") or _split(row.get("locations"))) if x],
                in_city_location_match=_split(row.get("in_city_location_match")),
                location_overlap=row.get("location_overlap") == "1",
                remote=bool((detail or {}).get("remote")) if detail else _flag(row.get("remote")),
                employment_type=_text((detail or {}).get("employment_type")) or _text(row.get("employment_type")),
                industry=_text((detail or {}).get("industry")) or _text(row.get("industry")),
                salary_raw=(_salary(detail) if detail else None) or _text(row.get("salary_raw")),
                date_posted=_text((detail or {}).get("date_posted_raw")) or _text(row.get("date_posted_raw")),
                valid_through=_text((detail or {}).get("valid_through_raw")) or _text(row.get("valid_through_raw")),
                detail_status=status,
                dedup_group_size=int(row.get("dedup_group_size") or 1),
            ))
    snapshot.postings.sort(key=lambda p: p.job_id)
    grouped_copies = sum(max(0, p.dedup_group_size - 1) for p in snapshot.postings)
    snapshot.non_primary_rows = max(snapshot.non_primary_rows, grouped_copies)
    cards = load_cards(directory)
    snapshot.listing_cards = len(cards)
    snapshot.listing_unique_ids = len({c.job_id for c in cards})
    snapshot.excluded_hits, snapshot.excluded_by_rule = load_excluded(directory)
    cov = directory / COVERAGE_FILE
    if cov.is_file():
        snapshot.coverage_listing = json.loads(cov.read_text(encoding="utf-8"))
    return snapshot


def load_cards(directory: Path) -> list[Card]:
    path = directory / CARDS_FILE
    if not path.is_file():
        return []
    return [Card(str(rec["id"]), rec.get("title") or "", rec.get("company") or "", rec.get("search_city") or "",
                 rec.get("search_query") or "", int(rec.get("page") or 0)) for rec in _read_jsonl(path)]


def load_excluded(directory: Path) -> tuple[int, dict[str, int]]:
    path = directory / EXCLUDED_FILE
    if not path.is_file():
        return 0, {}
    by_rule: dict[str, int] = {}
    n = 0
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            rule = row.get("rule") or "unknown"
            by_rule[rule] = by_rule.get(rule, 0) + 1
            n += 1
    return n, dict(sorted(by_rule.items(), key=lambda kv: -kv[1]))


def input_digest(directory: Path, live: bool = False) -> str:
    """Hash the snapshot contents independently of checkout line endings."""
    h = hashlib.sha256()
    for name in (POSTINGS_FILE, DETAIL_FILE if live else DESCRIPTIONS_FILE, CARDS_FILE, COVERAGE_FILE, EXCLUDED_FILE):
        path = Path(directory) / name
        if path.is_file():
            h.update(name.encode())
            content = path.read_bytes()
            if path.suffix != ".gz":
                content = content.replace(b"\r\n", b"\n")
            h.update(hashlib.sha256(content).digest())
    return h.hexdigest()

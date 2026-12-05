"""Check Markdown links and anchors, the archived study and headline totals.

Run from anywhere: python _internal/check_docs.py
Exit code 1 when any check fails.
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "archive" / "chatgpt-study-2026-12-05-ru.md"
ARCHIVE_SHA256 = "27b6275c12bf908a739bec9ac6b7e923f498fedf385cc7595a96a700aec313df"
ARCHIVE_SIZE = 72273
ARCHIVE_BLOB = "fdaca2ddfd10b441dfb6e2a9de4156e611e78618"

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
SKIP_DIRS = {".git", ".local", "node_modules", "__pycache__", ".pytest_cache"}

# Totals that must appear in the reader pages: (file, text)
TOTALS = [
    ("README.md", "2,406"),
    ("README.md", "998"),
    ("README.md", "831"),
    ("README.md", "1,216"),
    ("job-market/README.md", "2,878"),
    ("job-market/README.md", "2,406"),
    ("job-market/README.md", "1,249"),
    ("job-market/README.md", "1,219"),
    ("job-market/README.md", "851"),
    ("job-market/README.md", "998"),
    ("role/04-trends.md", "831"),
]


def slug(text: str) -> str:
    text = re.sub(r"`([^`]*)`", r"\1", text).lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.strip().replace(" ", "-")


def anchors(path: Path) -> set[str]:
    out: set[str] = set()
    seen: dict[str, int] = {}
    in_fence = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEADING.match(line)
        if m:
            s = slug(m.group(2))
            n = seen.get(s, 0)
            seen[s] = n + 1
            out.add(s if n == 0 else f"{s}-{n}")
    return out


def markdown_files() -> list[Path]:
    files = []
    for p in ROOT.rglob("*.md"):
        rel = p.relative_to(ROOT)
        if set(rel.parts) & SKIP_DIRS or rel.parts[0] == "archive" and p == ARCHIVE:
            continue
        files.append(p)
    return sorted(files)


def check_links(errors: list[str]) -> int:
    count = 0
    for md in markdown_files():
        text = re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)
        for target in LINK.findall(text):
            if re.match(r"[a-z]+:", target):
                continue
            count += 1
            path_part, _, frag = target.partition("#")
            dest = md if not path_part else (md.parent / unquote(path_part)).resolve()
            if not dest.exists():
                errors.append(f"{md.relative_to(ROOT)}: missing target {target}")
                continue
            if frag and dest.suffix == ".md" and frag not in anchors(dest):
                errors.append(f"{md.relative_to(ROOT)}: missing anchor {target}")
    return count


def check_archive(errors: list[str]) -> None:
    data = ARCHIVE.read_bytes()
    if len(data) != ARCHIVE_SIZE:
        errors.append(f"archive size {len(data)} != {ARCHIVE_SIZE}")
    if hashlib.sha256(data).hexdigest() != ARCHIVE_SHA256:
        errors.append("archive SHA-256 differs from the pinned upstream file")
    blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    if blob != ARCHIVE_BLOB:
        errors.append(f"archive git blob id {blob} != {ARCHIVE_BLOB}")


def check_totals(errors: list[str]) -> None:
    for name, needle in TOTALS:
        text = (ROOT / name).read_text(encoding="utf-8")
        if needle not in text:
            errors.append(f"{name}: expected total {needle} not found")


def check_generated(errors: list[str]) -> None:
    """The generated denominators must still carry the totals the reader pages quote."""
    import csv

    path = ROOT / "analysis/current/output/2026-12-05/denominators.csv"
    counts = {r["step"]: int(r["count"]) for r in csv.DictReader(path.open(encoding="utf-8"))}
    expected = {
        "listing cards (one per search hit, repeats included)": 2878,
        "distinct job ids in the listings": 2406,
        "ids kept as core or adjacent": 1249,
        "primary postings after cross-posting dedup": 1219,
        "analysis set": 851,
    }
    for step, n in expected.items():
        if counts.get(step) != n:
            errors.append(f"denominators.csv: {step} is {counts.get(step)}, pages quote {n}")


def main() -> int:
    errors: list[str] = []
    n = check_links(errors)
    check_archive(errors)
    check_totals(errors)
    check_generated(errors)
    for e in errors:
        print("FAIL", e)
    print(f"{n} relative links checked, {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

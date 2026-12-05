"""Data Engineering role scope filter and URL slug parser.

Matches titles and Built In URL slugs for Data Engineering roles:
- data_engineering_manager
- analytics_engineer
- data_platform_engineer
- data_architect
- bi_etl_engineer
- data_engineer

Explicitly excludes non-DE data roles (Data Scientist, Data Analyst, ML Engineer)
unless they also carry a Data Engineering title.
"""
from __future__ import annotations

import re

ROLE_PATTERNS = [
    (
        "data_engineering_manager",
        r"\b("
        r"(director|head|vp|manager|lead)[\s,\-]+(of[\s\-]+)?data[\s\-]+(engineering|platform)"
        r"|data[\s\-]+(engineering|platform)[\s\-]+(manager|director|head|lead)"
        r")\b",
    ),
    (
        "analytics_engineer",
        r"\banalytics[\s\-]+engineer(ing)?\b",
    ),
    (
        "data_platform_engineer",
        r"\b("
        r"data[\s\-]+platform[\s\-]+engineer(ing)?"
        r"|data[\s\-]+infrastructure[\s\-]+engineer(ing)?"
        r"|data[\s\-]+reliability[\s\-]+engineer(ing)?"
        r"|data[\s\-]+ops[\s\-]+engineer(ing)?"
        r"|dataops[\s\-]+engineer(ing)?"
        r"|streaming[\s\-]+data[\s\-]+engineer(ing)?"
        r"|cloud[\s\-]+data[\s\-]+engineer(ing)?"
        r")\b",
    ),
    (
        "data_architect",
        r"\b("
        r"(enterprise|cloud|solutions|principal|staff|lead|senior|sr\.?)?[\s\-]*data[\s\-]+architect"
        r"|data[\s\-]+warehouse[\s\-]+architect"
        r"|lakehouse[\s\-]+architect"
        r")\b",
    ),
    (
        "bi_etl_engineer",
        r"\b("
        r"etl[\s\-]+(developer|engineer)"
        r"|elt[\s\-]+(developer|engineer)"
        r"|data[\s\-]+warehouse[\s\-]+(developer|engineer)"
        r"|business[\s\-]+intelligence[\s\-]+engineer"
        r"|bi[\s\-]+(data[\s\-]+)?engineer"
        r"|big[\s\-]+data[\s\-]+(developer|engineer)"
        r"|data[\s\-]+pipeline[\s\-]+engineer"
        r"|data[\s\-]+integration[\s\-]+engineer"
        r")\b",
    ),
    (
        "data_engineer",
        r"\b("
        r"data[\s\-]+engineer(ing)?"
        r"|dateningenieur(in)?"
        r")\b",
    ),
]

# Negative exclusions for ambiguous matches (e.g. "Data Center Engineer", "Data Entry")
EXCLUDE_PATTERNS = re.compile(
    r"\b("
    r"data[\s\-]+cent(er|re)[\s\-]+engineer"
    r"|data[\s\-]+entry"
    r"|data[\s\-]+annotation"
    r"|data[\s\-]+label(ing|ling)"
    r"|clinical[\s\-]+data[\s\-]+manager"
    r"|master[\s\-]+data[\s\-]+(analyst|specialist|coordinator)"
    r"|data[\s\-]+privacy[\s\-]+(officer|counsel|attorney)"
    r")\b",
    re.I,
)

_COMPILED = [(k, re.compile(p, re.I)) for k, p in ROLE_PATTERNS]


def role_of(text: str | None) -> str | None:
    """Return first matching Data Engineering role bucket for a title or URL slug, else None."""
    if not text:
        return None
    t = text.replace("_", " ").replace("/", " ")
    if EXCLUDE_PATTERNS.search(t):
        return None
    for k, rx in _COMPILED:
        if rx.search(t):
            return k
    return None


def slug_of(url: str) -> tuple[str, str]:
    """Parse https://builtin.com/job/<slug>/<id> (or /job/<category>/<slug>/<id>)."""
    parts = url.split("?")[0].rstrip("/").split("/")
    try:
        i = parts.index("job")
    except ValueError:
        return "", ""
    rest = parts[i + 1 :]
    if len(rest) >= 2 and rest[-1].isdigit():
        return rest[-2], rest[-1]
    return "", ""

"""Label one posting: role class, seniority, years of experience, tools,
responsibilities and geography. All labels are rules; the hand-check in
validate.py measures how often they are right.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import segments as seg
from .loader import Posting
from .roles import RolePolicy
from .taxonomy import COMPILED, RESPONSIBILITIES, Entry

# --- seniority ------------------------------------------------------------------------
_INTERN = re.compile(r"(?i)\b(intern(?:ship|s)?|trainee|working student|apprentice|co-?op)\b")
_MANAGEMENT = re.compile(r"(?i)\b(manager|management|director|head of|vp|vice president|chief|supervisor)\b")
_STAFF = re.compile(r"(?i)\b(staff|principal|distinguished|expert)\b")
_LEAD = re.compile(r"(?i)\b(lead|team lead|tech(?:nical)? lead)\b")
_SENIOR = re.compile(r"(?i)\b(senior|sr)\b")
_JUNIOR = re.compile(r"(?i)\b(junior|jr|entry[- ]level|graduate|associate|beginner|fresher)\b")
_GRADE = re.compile(r"(?i)\b(?:engineer|developer|analyst|scientist|architect)\s*(i|ii|iii|iv|[1-4])\s*(?:\([^)]*\))?\s*$")
_LEVEL_FIELD = {"entry level": "junior", "mid level": "mid", "senior level": "senior", "expert/leader": "staff+"}
SENIORITY_BUCKETS = ("intern", "junior", "mid", "senior", "staff+", "lead", "management", "unmarked")

# --- years of experience ----------------------------------------------------------------
_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
          "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20}
_NUM = r"\d{1,2}|" + "|".join(_WORDS)
_YEARS = re.compile(
    r"(?i)\b(?P<a>" + _NUM + r")\s*(?:\+|plus|or more)?\s*(?:-|\u2013|\u2014|to)?\s*(?P<b>\d{1,2})?\s*\+?\s*"
    r"(?:years?|yrs?|jahre)(?!\s*(?:old|of age|alt))"
)
YEAR_BANDS = (("1-2", 1, 2), ("3-5", 3, 5), ("6-8", 6, 8), ("9+", 9, 10_000))

# --- location ----------------------------------------------------------------------------
COUNTRY_NAMES = {
    "ALB": "Albania", "AND": "Andorra", "ARE": "United Arab Emirates", "ARG": "Argentina", "AUS": "Australia",
    "AUT": "Austria", "BEL": "Belgium", "BGD": "Bangladesh", "BGR": "Bulgaria", "BIH": "Bosnia and Herzegovina",
    "BLR": "Belarus", "BRA": "Brazil", "CAN": "Canada", "CHE": "Switzerland", "CHL": "Chile", "CHN": "China",
    "COL": "Colombia", "CZE": "Czechia", "DEU": "Germany", "DNK": "Denmark", "EGY": "Egypt", "ESP": "Spain",
    "EST": "Estonia", "FIN": "Finland", "FRA": "France", "GBR": "United Kingdom", "GRC": "Greece",
    "HKG": "Hong Kong", "HRV": "Croatia", "HUN": "Hungary", "IDN": "Indonesia", "IND": "India", "IRL": "Ireland",
    "ISL": "Iceland", "ISR": "Israel", "ITA": "Italy", "JPN": "Japan", "KEN": "Kenya", "KOR": "South Korea",
    "LTU": "Lithuania", "LUX": "Luxembourg", "LVA": "Latvia", "MAR": "Morocco", "MDA": "Moldova", "MKD": "North Macedonia",
    "MLT": "Malta", "MNE": "Montenegro", "MEX": "Mexico", "MYS": "Malaysia", "NGA": "Nigeria", "NLD": "Netherlands",
    "NOR": "Norway", "NZL": "New Zealand", "PAK": "Pakistan", "PER": "Peru", "PHL": "Philippines", "POL": "Poland",
    "PRT": "Portugal", "QAT": "Qatar", "ROU": "Romania", "RUS": "Russia", "SAU": "Saudi Arabia", "SER": "Serbia",
    "SGP": "Singapore", "SVK": "Slovakia", "SVN": "Slovenia", "SWE": "Sweden", "THA": "Thailand", "TUR": "Turkey",
    "TWN": "Taiwan", "UKR": "Ukraine", "URY": "Uruguay", "USA": "United States", "VNM": "Vietnam", "ZAF": "South Africa",
}
SEARCH_CITY_NAMES = {"newyork": "New York", "sf_bay_area": "San Francisco Bay Area", "new york": "New York"}


# A posting that collects candidates rather than fills one open role.
_POOL_AD = re.compile(
    r"(?i)this is not (?:a|an) (?:live|active|open) vacanc|not (?:a|an) (?:live|active|open) (?:role|position|vacancy)"
    r"|expression of interest|talent (?:pool|pipeline|community)|future opportunities|upcoming (?:roles|positions|vacancies|openings)"
    r"|anticipated (?:openings|positions|roles)|building (?:a|our) (?:talent )?pipeline (?:of|for)"
)


@dataclass
class Mention:
    name: str
    group: str
    contexts: list[str] = field(default_factory=list)      # distinct, mandatory < preferred < unspecified
    sections: list[str] = field(default_factory=list)      # distinct section kinds
    evidence: str = ""                                    # the matched words, for audit

    @property
    def context(self) -> str:
        """Single label for tables: mandatory, else preferred, else unspecified."""
        return self.contexts[0] if self.contexts else seg.UNSPECIFIED


@dataclass
class Record:
    job_id: str
    title: str
    company: str
    url: str | None
    location: str | None              # first place from the posting page, as written
    country: str | None               # ISO-3166 alpha-3 code of that place
    search_cities: list[str]
    remote: bool | None
    multi_location: bool
    employment_type: str | None
    industry: str | None
    date_posted: str | None
    dedup_group_size: int
    desc_chars: int
    role_class: str                   # the collector's label at collection time
    role_rule: str
    policy_role_class: str | None     # the same title under the policy file as it is now
    seniority: str
    seniority_source: str
    years_min: int | None
    years_context: str | None
    n_units: int
    n_units_labeled: int
    has_req_section: bool
    has_resp_section: bool
    has_pref_section: bool
    mentions: list[Mention]
    responsibilities: list[str]
    responsibility_basis: str
    pool_ad: bool                      # collects candidates, not an open role

    def mention(self, name: str) -> Mention | None:
        return next((m for m in self.mentions if m.name == name), None)

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["mentions"] = [m.__dict__ for m in self.mentions]
        return d


def seniority_from_title(title: str, level: str | None = None) -> tuple[str, str]:
    """Return (bucket, source). Buckets: intern, junior, mid, senior, staff+,
    lead, management, unmarked. A level field is used only when the title
    carries no level word."""
    if _INTERN.search(title):
        return "intern", "title"
    if _MANAGEMENT.search(title):
        return "management", "title"
    if _STAFF.search(title):
        return "staff+", "title"
    if _LEAD.search(title):
        return "lead", "title"
    if _SENIOR.search(title):
        return "senior", "title"
    if _JUNIOR.search(title):
        return "junior", "title"
    m = _GRADE.search(title)
    if m:
        return {"i": "junior", "1": "junior", "ii": "mid", "2": "mid"}.get(m.group(1).lower(), "senior"), "title"
    if level and level.lower() in _LEVEL_FIELD:
        return _LEVEL_FIELD[level.lower()], "level_field"
    return "unmarked", "none"


def years_of_experience(units: list[seg.Unit]) -> tuple[int | None, str | None]:
    """Smallest number of years a posting asks for, with its context. A number
    in a mandatory context wins over a number found elsewhere."""
    found: list[tuple[int, str]] = []
    for unit in units:
        if unit.section in ("other", "stack"):  # company history ("we have been around for 10 years")
            continue
        for m in _YEARS.finditer(unit.text):
            a = _WORDS.get(m.group("a").lower())
            if a is None:
                a = int(m.group("a"))
            values = [a] + ([int(m.group("b"))] if m.group("b") else [])
            found.append((min(values), unit.context_at(m.start())))
    if not found:
        return None, None
    mandatory = [n for n, c in found if c == seg.MANDATORY]
    chosen = min(mandatory) if mandatory else min(n for n, _ in found)
    context = seg.MANDATORY if mandatory else next(c for n, c in found if n == chosen)
    return chosen, context


def find_mentions(text: str) -> list[tuple[Entry, int, str]]:
    """Entries explicitly named in one unit: (entry, position, matched words)."""
    low = text.lower()
    out: list[tuple[Entry, int, str]] = []
    for c in COMPILED:
        entry = c.entry
        if not any(h in low for h in entry.hints):
            continue
        if c.context_rx is not None and not c.context_rx.search(text):
            continue
        m = c.rx.search(text)
        if m is None:
            continue
        if c.not_rx is not None:
            m = None
            for candidate in c.rx.finditer(text):
                before = text[max(0, candidate.start() - 40):candidate.start()]
                if not c.not_rx.search(before):
                    m = candidate
                    break
            if m is None:
                continue
        out.append((entry, m.start(), m.group(0)))
    return out


def split_location(location: str | None) -> tuple[str | None, str | None]:
    """'London, England, GBR' -> ('London, England', 'GBR')."""
    if not location:
        return None, None
    parts = [p.strip() for p in location.split(",") if p.strip()]
    if parts and len(parts[-1]) == 3 and parts[-1].isupper():
        return ", ".join(parts[:-1]) or None, parts[-1]
    return location, None


def display_city(city: str | None) -> str | None:
    if not city:
        return None
    key = city.strip().lower()
    if key in SEARCH_CITY_NAMES:
        return SEARCH_CITY_NAMES[key]
    return city.replace("_", " ").strip().title()


def country_name(code: str | None) -> str | None:
    return COUNTRY_NAMES.get(code or "", code) if code else None


def responsibilities(units: list[seg.Unit]) -> tuple[list[str], str]:
    """Responsibility patterns found in the responsibilities section; when the
    posting has no such section, in the whole description (basis says which)."""
    resp_units = [u for u in units if u.section == "resp"]
    basis = "section" if resp_units else "whole description"
    pool = resp_units or units
    found = [code for code, _label, rx, _example in RESPONSIBILITIES if any(rx.search(u.text) for u in pool)]
    return found, basis


def classify_posting(posting: Posting, role_policy: RolePolicy | None = None) -> Record:
    units = seg.split_units(posting.description)
    seniority, seniority_source = seniority_from_title(posting.title)
    years_min, years_context = years_of_experience(units)

    by_name: dict[str, Mention] = {}
    for unit in units:
        for entry, pos, matched in find_mentions(unit.text):
            m = by_name.get(entry.name)
            if m is None:
                m = Mention(entry.name, entry.group)
                by_name[entry.name] = m
            ctx = unit.context_at(pos)
            if ctx not in m.contexts:
                m.contexts.append(ctx)
            if unit.section not in m.sections:
                m.sections.append(unit.section)
            if not m.evidence:
                m.evidence = matched
    order = {seg.MANDATORY: 0, seg.PREFERRED: 1, seg.UNSPECIFIED: 2}
    mentions = sorted(by_name.values(), key=lambda m: m.name)
    for m in mentions:
        m.contexts.sort(key=lambda c: order[c])

    location, country = split_location(posting.locations[0] if posting.locations else None)
    resp, resp_basis = responsibilities(units)
    policy_class, policy_rule = role_policy(posting.title) if role_policy else (None, None)
    role_class = posting.role_class or policy_class or "unclassified"
    role_rule = posting.title_rule or policy_rule or "none"
    return Record(
        job_id=posting.job_id,
        title=posting.title,
        company=posting.company,
        url=posting.url,
        location=location,
        country=country,
        search_cities=[display_city(c) or c for c in posting.search_cities],
        remote=posting.remote,
        multi_location=len(posting.locations) > 1,
        employment_type=posting.employment_type,
        industry=posting.industry,
        date_posted=posting.date_posted,
        dedup_group_size=posting.dedup_group_size,
        desc_chars=len(posting.description),
        role_class=role_class,
        role_rule=role_rule,
        policy_role_class=policy_class,
        seniority=seniority,
        seniority_source=seniority_source,
        years_min=years_min,
        years_context=years_context,
        n_units=len(units),
        n_units_labeled=sum(1 for u in units if u.context in (seg.MANDATORY, seg.PREFERRED)),
        has_req_section=seg.has_section(units, "req"),
        has_resp_section=seg.has_section(units, "resp"),
        has_pref_section=seg.has_section(units, "pref"),
        mentions=mentions,
        responsibilities=resp,
        responsibility_basis=resp_basis,
        pool_ad=bool(_POOL_AD.search(posting.description)),
    )


def build_records(postings: list[Posting], role_policy: RolePolicy | None = None) -> list[Record]:
    return [classify_posting(p, role_policy) for p in postings]

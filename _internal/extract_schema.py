"""Output contract for the structured Data Engineering posting records (schema version 2).

Two layers share this file, mirroring the AI Engineering Field Guide's
`final_structure.py`:

* the LLM reply: one flat JSON object, checked by `validate_reply`. Every skill
  name, responsibility and use case must be supported by the text the model
  saw (see `support`). Anything the posting does not state stays null, false
  or an empty list;
* the stored record: `company`, `position` and `meta`, built by
  `to_structured` and checked by `validate_record`.

The rules follow `_internal/data-engineering-taxonomy.md`. Change a value list
here, in `extract_prompt.py` and in the taxonomy together, and bump
SCHEMA_VERSION: the version is stamped on every stored record.
"""
from __future__ import annotations

import hashlib
import re

SCHEMA_VERSION = 2

DE_TYPES = ("data_engineering", "data_engineering_support", "other", "unclear")
FAMILIES = ("data_delivery", "shared_data_platform", "integration_migration", "mixed", "unspecified")
TAGS = ("ingestion_and_integration", "modeling_and_metrics", "warehousing_and_lakehouse", "streaming",
        "operational_data_serving", "quality_and_reliability", "governance_and_security",
        "self_service_platform", "migration", "client_implementation", "ai_ml_data", "ai_assisted_coding")
SKILL_CATEGORIES = ("languages", "data", "databases", "cloud", "ops", "analytics", "ml_ai", "domains", "other")
# How the posting asks for a skill. Only `required` lands in skills_required:
# an accepted option ("Python or Scala", "such as Snowflake") is not a standalone requirement.
REQUIREMENTS = ("required", "required_option", "preferred", "other")
SENIORITY = ("intern", "junior", "mid", "senior", "staff", "principal", "lead", "manager", "director", "unknown")

MAX_PHRASE_CHARS = 300
MAX_REASONING_CHARS = 600
MAX_SKILLS = 90
MAX_ITEMS = 40
# share of a phrase's content words that must occur in the posting
MIN_RESPONSIBILITY_SUPPORT = 0.6
MIN_USE_CASE_SUPPORT = 0.5

REPLY_KEYS = {"de_type", "de_type_reasoning", "family", "company_stage", "company_focus", "tags",
              "responsibilities", "use_cases", "skills", "seniority", "min_years", "max_years",
              "is_customer_facing", "is_management"}

REDACTION = re.compile(r"\[(?:email|phone)\]")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"(?<![\w.])(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)|\d{2,4})[\s.-]\d{3,4}[\s.-]\d{3,4}(?!\w)")
_URL = re.compile(r"https?://|www\.", re.I)
YEAR_WORDS = {
    word: value for value, word in enumerate(
        ("zero one two three four five six seven eight nine ten eleven twelve "
         "thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty").split()
    )
}
_NUM = rf"(?:\d+(?:\.\d+)?|{'|'.join(YEAR_WORDS)})"
YEARS_PHRASE = re.compile(
    rf"\b({_NUM})(?:\s*\+)?(?:\s*(?:-|–|to|or)\s*({_NUM}))?(?:\s*\+)?\s*(?:\(\d+\)\s*)?(?:or more\s+|plus\s+)?"
    rf"(?:[a-z-]+\s+){{0,2}}"
    rf"(?:years?|yrs?)\b",
    re.I,
)


class Invalid(ValueError):
    """A reply or record that breaks the contract. The message goes back to the model."""


def redact(text: str) -> str:
    """Replace e-mail addresses and phone numbers before text reaches the provider."""
    return _PHONE.sub("[phone]", _EMAIL.sub("[email]", text))


def has_contact_data(span: str) -> bool:
    return bool(REDACTION.search(span) or _EMAIL.search(span) or _PHONE.search(span) or _URL.search(span))


def text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------- support of a phrase by the posting text ----------

STOPWORDS = set("""a an and are as at be by for from in into is it its of on or our the their this to with
we you your will within across using use via per etc e g eg i e ie including such other both all any new
who what which that these those has have can may must should would well also plus within""".split())
_TOKEN = re.compile(r"[a-z0-9]+(?:[+#]+|\.(?:js|net)\b)?")
TRANSLATE = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "‑": "-"})

# Text forms a canonical skill name may take in a posting, besides its own spelling.
TEXT_FORMS = {
    "GCP": ["google cloud platform", "google cloud"],
    "AWS": ["amazon web services"],
    "Azure": ["microsoft azure"],
    "PostgreSQL": ["postgres"],
    "Kubernetes": ["k8s"],
    "CI/CD": ["continuous integration", "continuous delivery", "continuous deployment", "ci cd", "ci", "cd"],
    "REST APIs": ["rest api", "restful"],
    "Power BI": ["powerbi"],
    "Apache Iceberg": ["iceberg"],
    "SQL Server": ["mssql", "ms sql", "microsoft sql server", "t-sql", "tsql"],
    "ETL": ["extract transform load", "extract, transform", "etl/elt", "elt/etl"],
    "ELT": ["etl/elt", "elt/etl"],
    "Machine Learning": ["ml", "machine-learning"],
    "LLMs": ["llm", "large language model"],
    "Generative AI": ["genai", "gen ai", "generative"],
    "Test Driven Development": ["tdd", "test driven", "test-driven"],
    "Infrastructure as Code": ["iac", "infrastructure-as-code"],
    "Data Modeling": ["data modelling", "data model", "modeling", "modelling"],
    "Dimensional Modeling": ["dimensional modelling", "dimensional model", "kimball", "star schema"],
    "NoSQL": ["nosql", "no-sql"],
    "Shell Scripting": ["shell", "bash"],
    "Git": ["github", "gitlab", "version control"],
    "Data Warehousing": ["data warehouse", "data warehouses", "warehousing"],
    "Data Lakes": ["data lake", "data lakes"],
    "Lakehouse": ["lakehouse"],
    "Streaming": ["stream processing", "real-time", "real time", "streaming"],
    "Distributed Systems": ["distributed system", "distributed computing", "distributed data"],
    "APIs": ["api", "apis"],
    "Data Pipelines": ["data pipeline"],
    "Spark": ["pyspark", "spark"],
    "Databricks": ["databricks"],
    "Microsoft Fabric": ["fabric"],
    "Agile": ["agile", "scrum"],
    "Data Lineage": ["lineage"],
    "Data Quality": ["data validation", "quality checks", "quality management"],
    "A/B Testing": ["a/b", "ab test", "ab testing", "a b test", "split test"],
    "Data Lakes": ["datalake", "data lake"],
    "BigQuery": ["big query"],
    "RBAC": ["role based access", "role-based access"],
    "T-SQL": ["transact-sql", "tsql"],
    "Managed Identities": ["managed identity"],
    "Version Control": ["version control"],
}


_SPELLING = ((re.compile(r"isation"), "ization"), (re.compile(r"(?<=[aeiou])lling"), "ling"),
             (re.compile(r"(?<=[aeiou])lled(?![a-z])"), "led"), (re.compile(r"analys(?=e|ing)"), "analyz"))


def norm_text(text: str) -> str:
    """Lower case, plain punctuation, US spelling ("modelling" and "modeling" compare equal)."""
    text = text.translate(TRANSLATE).lower().replace("'", "")
    for pattern, replacement in _SPELLING:
        text = pattern.sub(replacement, text)
    return " ".join(_TOKEN.findall(text))


_SUFFIXES = ("ations", "ation", "ments", "ment", "ings", "ing", "ies", "ied", "ers", "er", "ed", "es", "s", "ly")


def stem(token: str) -> str:
    """A light suffix stripper: modeling, modelling and models share one stem."""
    if not token.isalpha() or len(token) <= 4:
        return token
    for _ in range(2):
        for suffix in _SUFFIXES:
            if token.endswith(suffix) and len(token) - len(suffix) >= 3 and not (suffix == "s" and token.endswith("ss")):
                token = token[: -len(suffix)]
                break
    if len(token) > 4 and token.endswith("e"):
        token = token[:-1]
    if len(token) > 3 and token[-1] == token[-2]:
        token = token[:-1]
    return token


def stems(text: str) -> list[str]:
    return [stem(t) for t in norm_text(text).split()]


def _contains(seq: list[str], sub: list[str], slack: int = 0) -> bool:
    """`sub` occurs in order in `seq` with at most `slack` other words in between."""
    n = len(sub)
    if n == 0:
        return False
    if not slack or n == 1:
        return any(seq[i:i + n] == sub for i in range(len(seq) - n + 1))
    for i, token in enumerate(seq):
        if token != sub[0]:
            continue
        j, k = i + 1, 1
        while k < n and j < len(seq) and j - i < n + slack:
            if seq[j] == sub[k]:
                k += 1
            j += 1
        if k == n:
            return True
    return False


class Source:
    """Normalized views of one posting, so repeated support checks stay cheap."""

    def __init__(self, title: str, description: str):
        self.raw = f"{title}\n{description}"
        self.norm = f" {norm_text(self.raw)} "
        self.stems = stems(self.raw)
        self.stem_set = set(self.stems)

    def has_phrase(self, phrase: str, slack: int = 0) -> bool:
        """The phrase occurs as a run of words, allowing case, punctuation and inflection changes."""
        n = norm_text(phrase)
        if not n:
            return False
        if f" {n} " in self.norm:
            return True
        return _contains(self.stems, stems(phrase), slack)

    def ends_line(self, phrase: str) -> bool:
        """The posting itself has this text as the end of a line (so an odd ending is the source's own)."""
        return bool(re.search(re.escape(phrase) + r"[ \t]*(?:\n|$)", self.raw))

    def word_support(self, phrase: str) -> float:
        """Share of the phrase's content words (stemmed) found anywhere in the posting."""
        words = [s for s in stems(phrase) if s not in STOPWORDS and not s.isdigit()]
        if not words:
            return 1.0
        return sum(w in self.stem_set for w in words) / len(words)


def skill_support(name: str, source: Source) -> str | None:
    """'literal' when the name itself occurs, 'alias' when a known text form occurs, else None.

    The words of a multi-word name may be split by up to three other words
    ("relational and NoSQL databases" supports "Relational Databases").
    """
    if source.has_phrase(name, slack=6 if name.lower().startswith("data ") else 3):
        return "literal"
    for form in TEXT_FORMS.get(name, ()):
        if source.has_phrase(form):
            return "alias"
    # the name carries a vendor prefix the text leaves out ("Apache Iceberg" for "Iceberg")
    words = norm_text(name).split()
    if len(words) > 1 and words[0] in ("apache", "amazon", "aws", "azure", "google", "microsoft") \
            and source.has_phrase(" ".join(words[1:])):
        return "alias"
    return None


def phrase_support(phrase: str, source: Source) -> tuple[str, float]:
    """('literal'|'near_literal'|'paraphrase', share of content words found)."""
    share = source.word_support(phrase)
    if source.has_phrase(phrase):
        return "literal", 1.0
    return ("near_literal" if share >= 0.8 else "paraphrase"), round(share, 2)


_CUT_END = re.compile(r"(?:[,;:(\-/&]|\b(?:and|or|the|of|a|an|e\.g|eg|i\.e|such as|including))\s*$", re.I)


def looks_cut_off(phrase: str) -> bool:
    return bool(_CUT_END.search(phrase)) or phrase.count("(") != phrase.count(")")


def year_numbers(text: str) -> set[float]:
    """Every number that the posting uses in a years phrase ("5+ years", "three to five years")."""
    out: set[float] = set()
    for pair in YEARS_PHRASE.findall(text):
        for value in pair:
            if value:
                out.add(float(YEAR_WORDS.get(value.lower(), value)))
    return out


# ---------- reply ----------

def _need(cond: bool, message: str) -> None:
    if not cond:
        raise Invalid(message)


def _enum(value, allowed: tuple, field: str, nullable: bool = False) -> None:
    if value is None and nullable:
        return
    _need(isinstance(value, str) and value in allowed, f"{field} must be one of {list(allowed)}; got {value!r}")


def _phrase(value, field: str, nullable: bool = False, limit: int = MAX_PHRASE_CHARS) -> str | None:
    if value is None and nullable:
        return None
    _need(isinstance(value, str) and value.strip(), f"{field} must be a non-empty string")
    value = " ".join(value.split())
    _need(len(value) <= limit, f"{field} is {len(value)} characters; keep it under {limit}")
    _need(not has_contact_data(value), f"{field} must not contain e-mail, phone or links")
    return value


def _years(value, field: str):
    if value is None:
        return None
    _need(isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 40,
          f"{field} must be a number between 0 and 40 or null")
    return int(value) if float(value).is_integer() else value


def validate_reply(reply, title: str, description: str, dropped: list | None = None) -> dict:
    """Check an LLM reply against the contract and return the cleaned reply.

    `title` and `description` are the exact texts the model saw. Raises Invalid
    with a message the model can act on. With a `dropped` list (the last
    attempts of a posting), a skill, responsibility or use case the text does
    not support and a years value it does not state are removed instead and
    described in `dropped`: removing an unsupported item never adds a guess.
    """
    def drop_or_raise(cond: bool, message: str) -> bool:
        if cond:
            return False
        if dropped is None:
            raise Invalid(message)
        dropped.append(message.split(";")[0])
        return True

    _need(isinstance(reply, dict), "the reply must be a JSON object")
    _need(set(reply) == REPLY_KEYS,
          f"wrong keys; missing {sorted(REPLY_KEYS - set(reply))}, unexpected {sorted(set(reply) - REPLY_KEYS)}")
    source = Source(title, description)
    out: dict = {}

    _enum(reply["de_type"], DE_TYPES, "de_type")
    out["de_type"] = reply["de_type"]
    out["de_type_reasoning"] = _phrase(reply["de_type_reasoning"], "de_type_reasoning", limit=MAX_REASONING_CHARS)
    _enum(reply["family"], FAMILIES, "family", nullable=True)
    if out["de_type"] == "data_engineering":
        _need(reply["family"] is not None, "family is required when de_type is data_engineering")
    else:
        _need(reply["family"] is None, "family must be null unless de_type is data_engineering")
    out["family"] = reply["family"]
    out["company_stage"] = _phrase(reply["company_stage"], "company_stage", nullable=True, limit=80)
    out["company_focus"] = _phrase(reply["company_focus"], "company_focus", nullable=True, limit=160)

    tags = reply["tags"]
    _need(isinstance(tags, list), "tags must be a list")
    for t in tags:
        _enum(t, TAGS, "tag")
    _need(len(set(tags)) == len(tags), "a tag is repeated")
    out["tags"] = list(tags)

    for key, minimum in (("responsibilities", MIN_RESPONSIBILITY_SUPPORT), ("use_cases", MIN_USE_CASE_SUPPORT)):
        items = reply[key]
        _need(isinstance(items, list) and len(items) <= MAX_ITEMS, f"{key} must be a list of at most {MAX_ITEMS}")
        cleaned = []
        for i, item in enumerate(items):
            item = _phrase(item, f"{key} {i}")
            if drop_or_raise(not looks_cut_off(item) or source.ends_line(item),
                             f"{key} {i} looks cut off: {item[-60:]!r}; give the complete sentence"):
                continue
            share = source.word_support(item)
            if drop_or_raise(share >= minimum, f"{key} {i} is not supported by the posting (only {share:.0%} of its "
                                               f"words occur there): {item[:80]!r}; use the posting's own wording or drop it"):
                continue
            if item.casefold() in {c.casefold() for c in cleaned}:
                continue  # an exact repeat carries no information
            cleaned.append(item)
        out[key] = cleaned

    skills = reply["skills"]
    _need(isinstance(skills, list) and len(skills) <= MAX_SKILLS, f"skills must be a list of at most {MAX_SKILLS}")
    out["skills"], names, unsupported = [], set(), []
    for i, s in enumerate(skills):
        _need(isinstance(s, dict) and set(s) == {"name", "category", "requirement"},
              f"skill {i}: needs name, category and requirement")
        name = _phrase(s["name"], f"skill {i} name", limit=60)
        _need(name.casefold() not in names, f"skill {name!r} is listed twice")
        names.add(name.casefold())
        _enum(s["category"], SKILL_CATEGORIES, f"skill {name} category")
        _enum(s["requirement"], REQUIREMENTS, f"skill {name} requirement")
        if skill_support(name, source) is None:
            unsupported.append(name)
            if dropped is not None:
                dropped.append(f"skill {name!r} does not occur in the posting")
                continue
        out["skills"].append({"name": name, "category": s["category"], "requirement": s["requirement"]})
    _need(dropped is not None or not unsupported, f"these skill names do not occur in the posting: {unsupported[:8]}; name only skills "
                           f"the posting names, in its own words (canonical spelling is fine)")

    _enum(reply["seniority"], SENIORITY, "seniority")
    out["seniority"] = reply["seniority"]

    lo, hi = _years(reply["min_years"], "min_years"), _years(reply["max_years"], "max_years")
    _need(lo is None or hi is None or lo <= hi, "min_years exceeds max_years")
    found = year_numbers(f"{title}\n{description}")
    for v, field in ((lo, "min_years"), (hi, "max_years")):
        if drop_or_raise(v is None or float(v) in found, f"{field} {v} does not appear in a years phrase of the posting"):
            lo, hi = (None, hi) if field == "min_years" else (lo, None)
    out["min_years"], out["max_years"] = lo, hi

    for key in ("is_customer_facing", "is_management"):
        _need(isinstance(reply[key], bool), f"{key} must be true or false")
        out[key] = reply[key]
    return out


# ---------- stored record ----------

def skills_map(skills: list[dict], only_required: bool = False) -> dict:
    out = {c: [] for c in SKILL_CATEGORIES}
    for s in skills:
        if not only_required or s["requirement"] == "required":
            out[s["category"]].append(s["name"])
    return out


def to_structured(reply: dict, raw: dict) -> tuple[dict, dict]:
    """Flat reply -> (company, position), the AI guide's StructuredJob shape plus the data engineering fields."""
    company = {"name": raw["company"], "stage": reply["company_stage"], "focus": reply["company_focus"]}
    position = {
        "title": raw["title"],
        "de_type": {"type": reply["de_type"], "reasoning": reply["de_type_reasoning"]},
        "family": reply["family"],
        "tags": reply["tags"],
        "responsibilities": reply["responsibilities"],
        "use_cases": reply["use_cases"],
        "skills": skills_map(reply["skills"]),
        "skills_required": skills_map(reply["skills"], only_required=True),
        "seniority": reply["seniority"],
        "years_experience": {"min": reply["min_years"], "max": reply["max_years"]},
        "is_customer_facing": reply["is_customer_facing"],
        "is_management": reply["is_management"],
    }
    return company, position


RECORD_TOP = {"company", "position", "meta"}
COMPANY_KEYS = {"name", "stage", "focus"}
POSITION_KEYS = {"title", "de_type", "family", "tags", "responsibilities", "use_cases", "skills", "skills_required",
                 "seniority", "years_experience", "is_customer_facing", "is_management"}
META_KEYS = {"job_id", "url", "scraped_date", "locations", "date_posted", "valid_through", "coverage", "remote",
             "work_type", "role_class", "title_rule", "model", "prompt_sha", "schema_version", "text_sha256",
             "extracted_at"}


def validate_record(record, raw: dict, source_text: str) -> None:
    """Check a stored structured record against its raw record. Raises Invalid.

    Re-runs the reply checks on the stored values, so a hand edit or a stale
    file shows up here. `source_text` is the text the model saw (see
    extract_llm.model_input).
    """
    _need(isinstance(record, dict) and set(record) == RECORD_TOP, "record needs company, position and meta")
    pos, meta, company = record["position"], record["meta"], record["company"]
    _need(isinstance(meta, dict) and meta.get("schema_version") == SCHEMA_VERSION,
          f"schema_version {meta.get('schema_version') if isinstance(meta, dict) else None} is not {SCHEMA_VERSION}")
    _need(set(company) == COMPANY_KEYS, f"company keys differ: {sorted(set(company) ^ COMPANY_KEYS)}")
    _need(set(pos) == POSITION_KEYS, f"position keys differ: {sorted(set(pos) ^ POSITION_KEYS)}")
    _need(set(meta) == META_KEYS, f"meta keys differ: {sorted(set(meta) ^ META_KEYS)}")
    _need(meta["job_id"] == raw["job_id"], "meta.job_id differs from the raw record")
    _need(company["name"] == raw["company"], "company.name differs from the raw record")
    _need(pos["title"] == raw["title"], "position.title differs from the raw record")
    for key in ("url", "scraped_date", "role_class", "title_rule", "date_posted", "valid_through", "locations",
                "remote", "work_type"):
        _need(meta[key] == raw[key], f"meta.{key} differs from the raw record")
    _need(meta["text_sha256"] == text_sha256(source_text), "meta.text_sha256 does not match the raw text")
    _need(set(pos["skills"]) == set(SKILL_CATEGORIES) == set(pos["skills_required"]), "skill maps need every category")
    required = {(c, n) for c in SKILL_CATEGORIES for n in pos["skills_required"][c]}
    listed = {(c, n) for c in SKILL_CATEGORIES for n in pos["skills"][c]}
    _need(required <= listed, "skills_required names a skill missing from skills")
    reply = {
        "de_type": pos["de_type"]["type"], "de_type_reasoning": pos["de_type"]["reasoning"], "family": pos["family"],
        "company_stage": company["stage"], "company_focus": company["focus"], "tags": pos["tags"],
        "responsibilities": pos["responsibilities"], "use_cases": pos["use_cases"],
        "skills": [{"name": n, "category": c, "requirement": "required" if (c, n) in required else "other"}
                   for c in SKILL_CATEGORIES for n in pos["skills"][c]],
        "seniority": pos["seniority"], "min_years": pos["years_experience"]["min"],
        "max_years": pos["years_experience"]["max"], "is_customer_facing": pos["is_customer_facing"],
        "is_management": pos["is_management"],
    }
    cleaned = validate_reply(reply, raw["title"], source_text)
    _need(to_structured(cleaned, raw) == (company, pos), "stored values differ from their validated form")

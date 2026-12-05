"""Output contract for the structured Data Engineering posting records.

Two layers share this file:

* the LLM reply: one JSON object, checked by `validate_reply`. Every evidence
  span must be a short literal excerpt of the title or description. Anything
  the posting does not state stays null, unknown or an empty list;
* the stored record: the reply plus deterministic fields, checked by
  `validate_record`.

The rules follow `_internal/data-engineering-taxonomy.md`. Change a value list
here, in `extract_prompt.py` and in the taxonomy together, and bump
SCHEMA_VERSION: the version is stamped on every stored record.
"""
from __future__ import annotations

import re

SCHEMA_VERSION = 1

ROLE_TYPES = ("data_engineering", "data_engineering_support", "other", "unclear")
FAMILIES = ("data_delivery", "shared_data_platform", "data_integration_and_migration", "mixed", "unspecified")
SUPPORT_ACTIVITIES = ("reliability_and_infrastructure", "governance_and_quality_enablement",
                      "solutions_and_adoption", "technical_delivery_coordination", "mixed", "unspecified")
TAGS = ("ingestion_and_integration", "modeling_and_metrics", "warehousing_and_lakehouse", "streaming",
        "operational_data_serving", "quality_and_reliability", "governance_and_security",
        "self_service_platform", "migration", "client_implementation", "ai_ml_data", "ai_assisted_coding")
SKILL_GROUPS = ("languages_and_querying", "modeling_and_transformation", "ingestion_and_integration",
                "orchestration", "processing_and_streaming", "databases_warehouses_lakehouses",
                "storage_and_table_formats", "cloud_and_infrastructure", "testing_and_operations",
                "governance_and_security", "analytics_and_bi", "ai_and_ml", "other")
CONTEXTS = ("required", "preferred", "responsibility", "team_stack", "mentioned")
SENIORITY = ("intern", "junior", "mid", "senior", "staff", "principal", "lead", "manager", "director", "unknown")
EXPERIENCE_SCOPES = ("data_engineering", "data_or_analytics", "software_engineering", "specific_skill",
                     "leadership", "other", "unspecified")
REQUIREMENTS = ("required", "preferred")
DEGREES = ("none_stated", "bachelor", "master", "doctorate", "any_degree")
MANAGEMENT = ("manages_people", "individual_contributor", "unknown")
CUSTOMER = ("customer_facing", "internal", "unknown")

MAX_EVIDENCE_CHARS = 200
MAX_PHRASE_CHARS = 140
MAX_SKILLS = 70
MAX_DUTIES = 12

REPLY_KEYS = {"role_type", "role_evidence", "family", "support_activity", "primary_output", "consumer",
              "tags", "duties", "skills", "seniority", "experience", "education", "management",
              "customer_facing", "company_focus"}

REDACTION = re.compile(r"\[(?:email|phone)\]")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"(?<![\w.])(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)|\d{2,4})[\s.-]\d{3,4}[\s.-]\d{3,4}(?!\w)")
_URL = re.compile(r"https?://|www\.", re.I)
_YEARS_EVIDENCE = re.compile(r"year|yr|month|decade", re.I)
OPTION_WORDS = re.compile(r"\bor\b|\bone of\b|\bany of\b|\bsuch as\b|\be\.g\.|\bequivalent\b", re.I)
YEAR_WORDS = {
    word: value for value, word in enumerate(
        ("zero one two three four five six seven eight nine ten eleven twelve "
         "thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty").split()
    )
}
_YEAR_WORD = "|".join(YEAR_WORDS)
YEAR_WORD_PATTERN = re.compile(
    rf"\b({_YEAR_WORD})(?:\s+to\s+({_YEAR_WORD}))?\s+(?:or more\s+)?(?:years?|yrs?)\b",
    re.I,
)
MONTH_COUNT = re.compile(
    r"\b(\d+(?:\.\d+)?)(?:\s*(?:to|[-–])\s*(\d+(?:\.\d+)?))?"
    r"\s*(?:\+\s*|or more\s+)?months?\b",
    re.I,
)


class Invalid(ValueError):
    """A reply or record that breaks the contract. The message goes back to the model."""


def redact(text: str) -> str:
    """Replace e-mail addresses and phone numbers before text reaches the provider."""
    return _PHONE.sub("[phone]", _EMAIL.sub("[email]", text))


def has_contact_data(span: str) -> bool:
    return bool(REDACTION.search(span) or _EMAIL.search(span) or _PHONE.search(span) or _URL.search(span))


def _need(cond: bool, message: str) -> None:
    if not cond:
        raise Invalid(message)


def _enum(value, allowed: tuple, field: str, nullable: bool = False) -> None:
    if value is None and nullable:
        return
    _need(isinstance(value, str) and value in allowed, f"{field} must be one of {list(allowed)}; got {value!r}")


def check_span(span, sources: tuple[str, ...], field: str) -> str:
    """One evidence span: a short single-line literal excerpt, free of contact data."""
    _need(isinstance(span, str) and span.strip(), f"{field}: evidence is required")
    span = span.strip()
    _need(len(span) <= MAX_EVIDENCE_CHARS, f"{field}: evidence is {len(span)} characters; keep it under {MAX_EVIDENCE_CHARS}")
    _need("\n" not in span, f"{field}: evidence must come from one line")
    _need(not has_contact_data(span), f"{field}: evidence must not contain e-mail, phone or links")
    _need(any(span in s for s in sources), f"{field}: evidence is not a literal excerpt of the posting: {span[:80]!r}")
    return span


def _phrase(value, field: str, nullable: bool = False) -> str | None:
    if value is None and nullable:
        return None
    _need(isinstance(value, str) and value.strip(), f"{field} must be a non-empty string")
    value = " ".join(value.split())
    _need(len(value) <= MAX_PHRASE_CHARS, f"{field} is {len(value)} characters; keep it under {MAX_PHRASE_CHARS}")
    _need(not has_contact_data(value), f"{field} must not contain e-mail, phone or links")
    return value


def _years(value, field: str) -> float | int | None:
    if value is None:
        return None
    _need(isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 60,
          f"{field} must be a number between 0 and 60 or null")
    return value


def validate_reply(reply, title: str, description: str) -> dict:
    """Check an LLM reply against the contract and return the cleaned reply.

    `title` and `description` are the exact texts the model saw; evidence is
    checked against them. Raises Invalid with a message the model can act on.
    """
    _need(isinstance(reply, dict), "the reply must be a JSON object")
    _need(set(reply) == REPLY_KEYS,
          f"wrong keys; missing {sorted(REPLY_KEYS - set(reply))}, unexpected {sorted(set(reply) - REPLY_KEYS)}")
    sources = (description, title)
    out: dict = {}

    _enum(reply["role_type"], ROLE_TYPES, "role_type")
    out["role_type"] = reply["role_type"]
    spans = reply["role_evidence"]
    _need(isinstance(spans, list) and len(spans) <= 4, "role_evidence must be a list of at most 4 spans")
    out["role_evidence"] = [check_span(s, sources, "role_evidence") for s in spans]
    if out["role_type"] != "unclear":
        _need(out["role_evidence"], "role_evidence needs at least one span unless role_type is unclear")

    _enum(reply["family"], FAMILIES, "family", nullable=True)
    if out["role_type"] == "data_engineering":
        _need(reply["family"] is not None, "family is required when role_type is data_engineering")
    else:
        _need(reply["family"] is None, "family must be null unless role_type is data_engineering")
    out["family"] = reply["family"]
    _enum(reply["support_activity"], SUPPORT_ACTIVITIES, "support_activity", nullable=True)
    if out["role_type"] != "data_engineering_support":
        _need(reply["support_activity"] is None, "support_activity must be null unless role_type is data_engineering_support")
    out["support_activity"] = reply["support_activity"]
    out["primary_output"] = _phrase(reply["primary_output"], "primary_output", nullable=True)
    out["consumer"] = _phrase(reply["consumer"], "consumer", nullable=True)

    tags, seen = [], set()
    _need(isinstance(reply["tags"], list) and len(reply["tags"]) <= len(TAGS), "tags must be a short list")
    for t in reply["tags"]:
        _need(isinstance(t, dict) and set(t) == {"tag", "evidence"}, "each tag needs exactly tag and evidence")
        _enum(t["tag"], TAGS, "tag")
        _need(t["tag"] not in seen, f"tag {t['tag']} is repeated")
        seen.add(t["tag"])
        tags.append({"tag": t["tag"], "evidence": check_span(t["evidence"], sources, f"tag {t['tag']}")})
    out["tags"] = tags

    duties = reply["duties"]
    _need(isinstance(duties, list) and len(duties) <= MAX_DUTIES, f"duties must be a list of at most {MAX_DUTIES}")
    out["duties"] = []
    for i, d in enumerate(duties):
        _need(isinstance(d, dict) and set(d) == {"action", "object", "evidence"}, f"duty {i}: needs action, object and evidence")
        action = _phrase(d["action"], f"duty {i} action")
        _need(len(action.split()) <= 4, f"duty {i}: action is a verb phrase of at most 4 words")
        out["duties"].append({"action": action, "object": _phrase(d["object"], f"duty {i} object"),
                              "evidence": check_span(d["evidence"], sources, f"duty {i}")})

    skills = reply["skills"]
    _need(isinstance(skills, list) and len(skills) <= MAX_SKILLS, f"skills must be a list of at most {MAX_SKILLS}")
    out["skills"] = []
    alt_users: dict[str, set[str]] = {}
    alt_context: dict[str, str] = {}
    alt_evidence: dict[str, list[str]] = {}
    names: set[str] = set()
    for i, s in enumerate(skills):
        _need(isinstance(s, dict) and set(s) == {"name", "group", "mentions"}, f"skill {i}: needs name, group and mentions")
        name = _phrase(s["name"], f"skill {i} name")
        _need(len(name) <= 60, f"skill {i}: name is too long")
        _need(name.casefold() not in names, f"skill {name!r} is listed twice; merge its mentions")
        names.add(name.casefold())
        _enum(s["group"], SKILL_GROUPS, f"skill {name} group")
        ms = s["mentions"]
        _need(isinstance(ms, list) and 1 <= len(ms) <= 5, f"skill {name}: give 1 to 5 mentions")
        mentions, kinds = [], set()
        for m in ms:
            _need(isinstance(m, dict) and set(m) == {"context", "evidence", "alternative_group"},
                  f"skill {name}: each mention needs context, evidence and alternative_group")
            _enum(m["context"], CONTEXTS, f"skill {name} context")
            _need(m["context"] not in kinds, f"skill {name}: context {m['context']} appears twice; keep one mention per context")
            kinds.add(m["context"])
            span = check_span(m["evidence"], sources, f"skill {name}")
            group = m["alternative_group"]
            if group is not None:
                _need(isinstance(group, str) and re.fullmatch(r"alt\d{1,2}", group), f"skill {name}: alternative_group looks like alt1")
                _need(alt_context.setdefault(group, m["context"]) == m["context"],
                      f"{group} mixes contexts; one alternative group sits in one context")
                alt_users.setdefault(group, set()).add(name.casefold())
                alt_evidence.setdefault(group, []).append(span)
            mentions.append({"context": m["context"], "evidence": span, "alternative_group": group})
        out["skills"].append({"name": name, "group": s["group"], "mentions": mentions})
    for group, users in alt_users.items():
        _need(
            len(users) >= 2 or any(OPTION_WORDS.search(span) for span in alt_evidence[group]),
            f"{group} has only one skill and lacks evidence of an alternative",
        )

    sen = reply["seniority"]
    _need(isinstance(sen, dict) and set(sen) == {"level", "evidence"}, "seniority needs level and evidence")
    _enum(sen["level"], SENIORITY, "seniority level")
    if sen["level"] == "unknown":
        _need(sen["evidence"] is None, "seniority evidence must be null when the level is unknown")
        out["seniority"] = {"level": "unknown", "evidence": None}
    else:
        out["seniority"] = {"level": sen["level"], "evidence": check_span(sen["evidence"], sources, "seniority")}

    exps = reply["experience"]
    _need(isinstance(exps, list) and len(exps) <= 8, "experience must be a list of at most 8 entries")
    out["experience"] = []
    for i, e in enumerate(exps):
        keys = {"min_years", "max_years", "scope", "subject", "requirement", "evidence"}
        _need(isinstance(e, dict) and set(e) == keys, f"experience {i}: needs {sorted(keys)}")
        lo, hi = _years(e["min_years"], f"experience {i} min_years"), _years(e["max_years"], f"experience {i} max_years")
        _need(lo is not None or hi is not None, f"experience {i}: give min_years or max_years, or drop the entry")
        _need(lo is None or hi is None or lo <= hi, f"experience {i}: min_years exceeds max_years")
        _enum(e["scope"], EXPERIENCE_SCOPES, f"experience {i} scope")
        subject = _phrase(e["subject"], f"experience {i} subject", nullable=True)
        _need((e["scope"] == "specific_skill") == (subject is not None), f"experience {i}: subject is set exactly when scope is specific_skill")
        _enum(e["requirement"], REQUIREMENTS, f"experience {i} requirement")
        span = check_span(e["evidence"], sources, f"experience {i}")
        _need(_YEARS_EVIDENCE.search(span), f"experience {i}: the evidence must contain the years phrase")
        digits = {float(x) for x in re.findall(r"\d+(?:\.\d+)?", span)}
        digits.update(YEAR_WORDS[word.casefold()] for pair in YEAR_WORD_PATTERN.findall(span) for word in pair if word)
        digits.update(float(number) / 12 for pair in MONTH_COUNT.findall(span) for number in pair if number)
        if digits:
            for v in (lo, hi):
                _need(v is None or float(v) in digits, f"experience {i}: {v} does not appear in its evidence")
        out["experience"].append({"min_years": lo, "max_years": hi, "scope": e["scope"], "subject": subject,
                                  "requirement": e["requirement"], "evidence": span})

    edu = reply["education"]
    _need(isinstance(edu, dict) and set(edu) == {"degree", "requirement", "experience_accepted_instead", "evidence"},
          "education needs degree, requirement, experience_accepted_instead and evidence")
    _enum(edu["degree"], DEGREES, "education degree")
    if edu["degree"] == "none_stated":
        _need(all(edu[k] is None for k in ("requirement", "experience_accepted_instead", "evidence")),
              "education: with none_stated, requirement, experience_accepted_instead and evidence are null")
        out["education"] = {"degree": "none_stated", "requirement": None, "experience_accepted_instead": None, "evidence": None}
    else:
        _enum(edu["requirement"], REQUIREMENTS, "education requirement")
        _need(edu["experience_accepted_instead"] in (True, False, None), "experience_accepted_instead is true, false or null")
        out["education"] = {"degree": edu["degree"], "requirement": edu["requirement"],
                            "experience_accepted_instead": edu["experience_accepted_instead"],
                            "evidence": check_span(edu["evidence"], sources, "education")}

    _enum(reply["management"], MANAGEMENT, "management")
    _enum(reply["customer_facing"], CUSTOMER, "customer_facing")
    out["management"], out["customer_facing"] = reply["management"], reply["customer_facing"]
    out["company_focus"] = _phrase(reply["company_focus"], "company_focus", nullable=True)
    return out


RECORD_TOP = {"company", "position", "meta"}
POSITION_KEYS = {"title", "role_type", "role_evidence", "family", "support_activity", "primary_output", "consumer",
                 "tags", "duties", "skills", "seniority", "experience", "education", "management", "customer_facing"}
META_REQUIRED = {"job_id", "url", "scraped_date", "role_class", "title_rule", "date_posted", "valid_through",
                 "coverage", "model", "prompt_sha", "schema_version", "text_sha256", "extracted_at", "raw_file"}


def validate_record(record, raw: dict, source_text: str) -> None:
    """Check a stored structured record against its raw record. Raises Invalid.

    Re-runs the reply checks on the stored values, so a hand edit or a stale
    file shows up here. `source_text` is the text the model saw (see
    extract_llm.model_input).
    """
    _need(isinstance(record, dict) and set(record) == RECORD_TOP, "record needs company, position and meta")
    pos, meta, company = record["position"], record["meta"], record["company"]
    _need(set(pos) == POSITION_KEYS, f"position keys differ: {sorted(set(pos) ^ POSITION_KEYS)}")
    _need(META_REQUIRED <= set(meta), f"meta lacks {sorted(META_REQUIRED - set(meta))}")
    _need(meta["job_id"] == raw["job_id"], "meta.job_id differs from the raw record")
    _need(meta["schema_version"] == SCHEMA_VERSION, f"schema_version {meta['schema_version']} is not {SCHEMA_VERSION}")
    _need(company.get("name") == raw["company"], "company.name differs from the raw record")
    _need(pos["title"] == raw["title"], "position.title differs from the raw record")
    for key in ("url", "scraped_date", "role_class", "title_rule", "date_posted", "valid_through"):
        _need(meta[key] == raw[key], f"meta.{key} differs from the raw record")
    _need(meta["text_sha256"] == text_sha256(source_text), "meta.text_sha256 does not match the raw text")
    reply = {k: pos[k] for k in POSITION_KEYS - {"title"}}
    reply["company_focus"] = company.get("focus")
    # stored skills carry the same shape as the reply
    cleaned = validate_reply(reply, raw["title"], source_text)
    _need(cleaned == {**reply, "company_focus": cleaned["company_focus"]}, "stored values differ from their validated form")


def text_sha256(text: str) -> str:
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

"""Normalize explicit structure while keeping the model's source evidence."""
from __future__ import annotations

import re
from collections import defaultdict
from itertools import count

from extract_schema import MAX_EVIDENCE_CHARS, OPTION_WORDS, REPLY_KEYS, TAGS

PUNCTUATION = {
    char: f"[{equivalents}]"
    for equivalents in ("'‘’", '"“”', "-–—")
    for char in equivalents
}


def split_alternatives(skills):
    """Split a reused label when distinct literal clauses each list choices."""
    groups = defaultdict(list)
    for skill in skills:
        for mention in skill.get("mentions", []):
            if isinstance(mention, dict) and isinstance(mention.get("alternative_group"), str):
                groups[mention["alternative_group"]].append(mention)
    replacements = {}
    for label, mentions in groups.items():
        by_context = defaultdict(list)
        for mention in mentions:
            if isinstance(mention.get("context"), str):
                by_context[mention["context"]].append(mention)
        if sum(map(len, by_context.values())) != len(mentions):
            continue
        subgroups = []
        for context_mentions in by_context.values():
            by_clause = defaultdict(list)
            for mention in context_mentions:
                if isinstance(mention.get("evidence"), str):
                    by_clause[mention["evidence"].strip()].append(mention)
            if (
                len(by_clause) > 1
                and all(len(options) >= 2 for options in by_clause.values())
                and sum(map(len, by_clause.values())) == len(context_mentions)
            ):
                subgroups.extend(by_clause.values())
            else:
                subgroups.append(context_mentions)
        if len(subgroups) > 1:
            replacements[label] = subgroups
    if not replacements:
        return []
    next_id = count(1)
    for label, mentions in groups.items():
        for subgroup in replacements.get(label, (mentions,)):
            normalized = f"alt{next(next_id)}"
            for mention in subgroup:
                mention["alternative_group"] = normalized
    return [f"reused alternative labels split by context or source clause: {', '.join(replacements)}"]


def source_excerpt(span, title, description, trim=False):
    """Find a unique source spelling after typography or case changes."""
    if not isinstance(span, str) or not span.strip():
        return span
    phrase = span.strip()
    if "\n" in phrase:
        return span
    if phrase in title or phrase in description:
        if len(phrase) > MAX_EVIDENCE_CHARS and trim:
            prefix = phrase[:MAX_EVIDENCE_CHARS]
            return prefix.rpartition(" ")[0] or prefix
        return phrase
    if len(phrase) > MAX_EVIDENCE_CHARS:
        return span
    pattern = r"[^\S\n]+".join(
        "".join(PUNCTUATION.get(char, re.escape(char)) for char in word)
        for word in phrase.split()
    )
    matches = {
        hit.group()
        for source in (title, description)
        for hit in re.finditer(pattern, source, flags=re.IGNORECASE)
    }
    return matches.pop() if len(matches) == 1 else span


def align_evidence(reply, title, source):
    role_spans = reply.get("role_evidence")
    if isinstance(role_spans, list):
        reply["role_evidence"] = [source_excerpt(span, title, source, trim=True) for span in role_spans]
    duties = reply.get("duties")
    if isinstance(duties, list):
        for duty in duties:
            if isinstance(duty, dict) and "evidence" in duty:
                duty["evidence"] = source_excerpt(duty["evidence"], title, source, trim=True)
    fields = [reply.get(key) for key in ("seniority", "education")]
    for key in ("tags", "experience", "skills"):
        items = reply.get(key)
        if not isinstance(items, list):
            continue
        if key == "skills":
            for skill in items:
                if isinstance(skill, dict) and isinstance(skill.get("mentions"), list):
                    fields.extend(skill["mentions"])
        else:
            fields.extend(items)
    for field in fields:
        if isinstance(field, dict) and "evidence" in field:
            field["evidence"] = source_excerpt(field["evidence"], title, source)


def clean_reply_shape(reply, title, source=""):
    """Correct formatting omissions that don't change what an ad states."""
    if not isinstance(reply, dict):
        return reply, []
    notes = []
    extra = set(reply) - REPLY_KEYS
    if extra:
        reply = {key: value for key, value in reply.items() if key in REPLY_KEYS}
        notes.append("discarded fields outside the schema")
    seniority = reply.get("seniority")
    if isinstance(seniority, dict):
        if seniority.get("level") == "unknown":
            seniority["evidence"] = None
        elif seniority.get("evidence") == f"Title: {title}":
            seniority["evidence"] = title
    education = reply.get("education")
    if isinstance(education, dict) and education.get("degree") == "none_stated":
        reply["education"] = {
            "degree": "none_stated", "requirement": None,
            "experience_accepted_instead": None, "evidence": None,
        }
    if isinstance(reply.get("experience"), list):
        reply["experience"] = [
            item for item in reply["experience"]
            if not isinstance(item, dict)
            or item.get("min_years") is not None
            or item.get("max_years") is not None
        ]
    if isinstance(reply.get("tags"), list):
        reply["tags"] = [tag for tag in reply["tags"] if isinstance(tag, dict) and tag.get("tag") in TAGS]
    align_evidence(reply, title, source)
    skills = reply.get("skills")
    if isinstance(skills, list) and all(isinstance(skill, dict) for skill in skills):
        for skill in skills:
            mentions = skill.get("mentions")
            if not isinstance(mentions, list):
                continue
            for mention in mentions:
                if isinstance(mention, dict):
                    context = mention.get("context")
                    evidence = mention.get("evidence")
                    if context not in ("required", "preferred") or (
                        isinstance(evidence, str) and not OPTION_WORDS.search(evidence)
                    ):
                        mention.setdefault("alternative_group", None)
        if all(isinstance(skill.get("mentions"), list) for skill in skills):
            notes.extend(split_alternatives(skills))
    return reply, notes

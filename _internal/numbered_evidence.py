"""Resolve model line references to literal excerpts of the posting."""
from __future__ import annotations

import hashlib
import json
import re

from claude_extract import ClaudeCodeProvider, ProviderReply

EVIDENCE_INSTRUCTIONS = """
Represent every evidence quote (including role_evidence items) with a single source label such as L12 instead of copying the quote. The labels identify the exact literal excerpts. T is the job title. Use only a label that directly supports that field. Keep the same JSON keys, labels and skill context rules. Return one JSON object. Do not copy the job text into the evidence fields and do not use labels for any other field.
"""

EVIDENCE_PROMPT_SHA256 = hashlib.sha256(EVIDENCE_INSTRUCTIONS.encode("utf-8")).hexdigest()


def parse_json(text):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    return json.loads(text)


def excerpts(description):
    parts = []
    for line in re.split(r"\n|•", description):
        rest = line.strip()
        while len(rest) > 160:
            cut = rest.rfind(" ", 0, 161)
            cut = cut if cut > 40 else 160
            parts.append(rest[:cut])
            rest = rest[cut:].lstrip()
        if rest:
            parts.append(rest)
    return {f"L{idx}": span for idx, span in enumerate(parts, 1)}


def resolve_excerpt(value, source_spans):
    if isinstance(value, str) and re.fullmatch(r"T|L[0-9]+", value.strip()):
        return source_spans.get(value.strip())
    return value


def rewrite_evidence(value, source_spans):
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "evidence":
                value[key] = resolve_excerpt(child, source_spans)
            elif key == "role_evidence" and isinstance(child, list):
                value[key] = [resolve_excerpt(span, source_spans) for span in child]
            else:
                rewrite_evidence(child, source_spans)
    elif isinstance(value, list):
        for child in value:
            rewrite_evidence(child, source_spans)


class NumberedProvider(ClaudeCodeProvider):
    evidence_prompt_sha256 = EVIDENCE_PROMPT_SHA256

    def complete(self, system, user):
        header, _, description = user.partition("\n\nDescription:\n")
        source_spans = excerpts(description)
        numbered_text = "\n".join(f"{key} {span}" for key, span in source_spans.items())
        source_spans["T"] = header.splitlines()[0].removeprefix("Title: ")
        result = super().complete(system + EVIDENCE_INSTRUCTIONS, f"{header}\n\nDescription with evidence labels:\n{numbered_text}")
        try:
            reply = parse_json(result.text)
        except ValueError:
            return result
        rewrite_evidence(reply, source_spans)
        return ProviderReply(json.dumps(reply, ensure_ascii=False), result.usage, result.request_id,
                             result.model, result.finish_reason)

"""Which postings count as data engineering roles.

The role policy decides the denominator of every table, so it lives in one
place and is imported by path rather than copied. The collector owns the policy
file (job-market/scripts/titles.py) and exposes:

    classify(title) -> (role_class, rule_id)

with role_class one of "core" (data engineering itself), "adjacent" (related
roles kept apart from the core figures) or "excluded" (a search hit that is not
a data engineering role). Every record stores the rule id so a decision can be
re-run and audited.
"""
from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path
from typing import Callable

ROLE_CLASSES = ("core", "adjacent", "excluded")

RolePolicy = Callable[[str], tuple[str, str]]


class RolePolicyError(RuntimeError):
    pass


def load_role_policy(path: Path | str) -> tuple[RolePolicy, str]:
    """Import the title policy from an explicit path and check its shape.

    Returns the policy and the sha256 of the file, which the run manifest
    records so a table can be traced to the exact policy version.
    """
    path = Path(path)
    if not path.is_file():
        raise RolePolicyError(
            f"role policy not found: {path}. Point --role-policy at the collector's title policy "
            "(expected job-market/scripts/titles.py with classify(title) -> (role_class, rule_id))."
        )
    spec = importlib.util.spec_from_file_location("_field_guide_title_policy", path)
    if spec is None or spec.loader is None:
        raise RolePolicyError(f"cannot import role policy from {path}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:  # the policy file is the collector's; report, do not patch
        raise RolePolicyError(f"role policy {path} failed to import: {type(exc).__name__}: {exc}") from exc
    classify = getattr(module, "classify", None)
    if not callable(classify):
        raise RolePolicyError(f"role policy {path} has no classify(title) function")

    def policy(title: str) -> tuple[str, str]:
        role_class, rule = classify(title or "")
        if role_class not in ROLE_CLASSES:
            raise RolePolicyError(f"role policy returned {role_class!r} for {title!r}; expected one of {ROLE_CLASSES}")
        return role_class, str(rule)

    policy("Data Engineer")
    digest = hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()
    return policy, digest

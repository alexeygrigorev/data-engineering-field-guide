"""Deterministic checks for the raw conversion, the output contract and the runner.

    python -m pytest -q _internal/test_extract.py

No network. The runner tests use a scripted provider and a temporary output folder.
"""
from __future__ import annotations

import copy
import csv
import gzip
import json
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract_llm as ex  # noqa: E402
import extract_schema as sch  # noqa: E402
import raw_yaml  # noqa: E402
from common import DATA_DIR, RAW_DIR  # noqa: E402

DATE = "2026-12-05"


@pytest.fixture(scope="module", autouse=True)
def ensure_raw():
    if not any((RAW_DIR / DATE).glob("*.yaml")):
        assert raw_yaml.cmd_build(DATE) == 0


@pytest.fixture(scope="module")
def raw():
    return ex.load_raw(DATE)


# ---------- raw conversion ----------

def test_raw_yaml_matches_a_rebuild():
    files, man = raw_yaml.render(DATE)
    assert man["audit_problems"] == []
    on_disk = {p.name for p in (RAW_DIR / DATE).glob("*.yaml")}
    assert on_disk == set(files)
    for name, text in files.items():
        assert (RAW_DIR / DATE / name).read_bytes() == text.encode("utf-8")
    assert (RAW_DIR / DATE / "manifest.json").read_text(encoding="utf-8") == json.dumps(man, indent=2, ensure_ascii=False) + "\n"


def test_raw_yaml_is_lossless(raw):
    with gzip.open(DATA_DIR / DATE / "postings.csv.gz", "rt", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(raw) == 1249
    html = {}
    with gzip.open(DATA_DIR / DATE / "descriptions.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            html[r["id"]] = r["description_html"]
    for row in rows:
        _, rec = raw[row["id"]]
        assert rec["url"] == row["link"] and rec["title"] == row["title"] and rec["company"] == row["company"]
        assert rec["role_class"] == row["role_class"] and rec["title_rule"] == row["title_rule"]
        assert (rec["date_posted"] or "") == row["date_posted_raw"]
        assert (rec["valid_through"] or "") == row["valid_through_raw"]
        assert "|".join(rec["search_cities"]) == row["search_cities"]
        assert "|".join(rec["search_queries"]) == row["search_queries"]
        assert rec["is_primary"] == (row["is_primary"] == "1")
        assert (rec["duplicate_of"] or "") == row["duplicate_of"]
        assert rec["dedup_group_size"] == int(row["dedup_group_size"])
        assert rec["description_html_sha256"] == raw_yaml.sha256_bytes(html[row["id"]].encode("utf-8"))
        assert rec["description"] == raw_yaml.html_to_text(html[row["id"]])


def test_raw_files_follow_the_ai_guide_layout(raw):
    for jid, (name, rec) in raw.items():
        assert name.startswith(jid + "_") and name.endswith(".yaml") and len(name) < 130
        assert rec["job_id"] == jid and isinstance(jid, str)
    assert len({n for n, _ in raw.values()}) == len(raw)


def test_exclusion_audit_reconciles():
    man = json.loads((RAW_DIR / DATE / "manifest.json").read_text(encoding="utf-8"))
    audit = man["exclusion_audit"]
    assert audit["title_screen_kept"] + audit["title_screen_excluded"] == audit["distinct_listing_ids"] == 2406
    assert sum(audit["excluded_by_rule"].values()) == audit["title_screen_excluded"] == 1157
    assert man["primary"] == 1219 and man["extractable"] == 1216 and man["set_aside_cross_postings"] == 30


def test_as_of_status():
    s = raw_yaml.as_of_status
    assert s("2026-12-05T01:00:00+00:00", DATE) == "valid_on_as_of"
    assert s("2026-12-04T23:59:59+00:00", DATE) == "expired_before_as_of"
    assert s(None, DATE) == "unknown" and s("soon", DATE) == "unknown"


# ---------- contract ----------

TITLE = "Senior Data Engineer"
TEXT = "\n".join([
    "We build the data platform.",
    "- Build and own batch pipelines in Airflow and Spark",
    "- 5+ years of experience in data engineering",
    "- Python or Scala",
    "- Nice to have: dbt",
    "Bachelor's degree or equivalent experience",
    "Contact jobs@example.com",
])


def good_reply():
    mention = lambda ctx, ev, alt=None: {"context": ctx, "evidence": ev, "alternative_group": alt}
    return {
        "role_type": "data_engineering", "role_evidence": ["Build and own batch pipelines in Airflow and Spark"],
        "family": "data_delivery", "support_activity": None, "primary_output": "batch pipelines", "consumer": None,
        "tags": [{"tag": "ingestion_and_integration", "evidence": "Build and own batch pipelines in Airflow and Spark"}],
        "duties": [{"action": "build", "object": "batch pipelines", "evidence": "Build and own batch pipelines in Airflow and Spark"}],
        "skills": [
            {"name": "Airflow", "group": "orchestration", "mentions": [mention("responsibility", "Build and own batch pipelines in Airflow and Spark")]},
            {"name": "Python", "group": "languages_and_querying", "mentions": [mention("required", "Python or Scala", "alt1")]},
            {"name": "Scala", "group": "languages_and_querying", "mentions": [mention("required", "Python or Scala", "alt1")]},
            {"name": "dbt", "group": "modeling_and_transformation", "mentions": [mention("preferred", "Nice to have: dbt")]},
        ],
        "seniority": {"level": "senior", "evidence": "Senior Data Engineer"},
        "experience": [{"min_years": 5, "max_years": None, "scope": "data_engineering", "subject": None,
                        "requirement": "required", "evidence": "5+ years of experience in data engineering"}],
        "education": {"degree": "bachelor", "requirement": "required", "experience_accepted_instead": True,
                      "evidence": "Bachelor's degree or equivalent experience"},
        "management": "individual_contributor", "customer_facing": "unknown", "company_focus": None,
    }


def check(reply):
    return sch.validate_reply(reply, TITLE, TEXT)


def test_good_reply_validates():
    out = check(good_reply())
    assert out["skills"][1]["mentions"][0]["alternative_group"] == "alt1"
    assert out["seniority"]["level"] == "senior"


def test_named_option_keeps_its_context_when_an_alternative_is_stated():
    reply = good_reply()
    del reply["skills"][2]
    out = check(reply)
    assert out["skills"][1]["mentions"][0]["alternative_group"] == "alt1"


@pytest.mark.parametrize("evidence,minimum,maximum", [
    ("1. Four years of experience in data engineering", 4, None),
    ("Two to five years of experience in data engineering", 2, 5),
    ("Ten or more years of software engineering experience", 10, None),
])
def test_spelled_out_years_are_valid(evidence, minimum, maximum):
    reply = good_reply()
    reply["experience"][0].update(min_years=minimum, max_years=maximum, evidence=evidence)
    out = sch.validate_reply(reply, TITLE, TEXT + "\n" + evidence)
    assert out["experience"][0]["min_years"] == minimum
    assert out["experience"][0]["max_years"] == maximum


def test_months_in_the_excerpt_can_be_recorded_as_years():
    reply = good_reply()
    evidence = "18 or more months at a small company"
    reply["experience"][0].update(min_years=1.5, evidence=evidence)
    out = sch.validate_reply(reply, TITLE, TEXT + "\n" + evidence)
    assert out["experience"][0]["min_years"] == 1.5


@pytest.mark.parametrize("mutate,message", [
    (lambda r: r.update(role_type="engineer"), "role_type"),
    (lambda r: r.update(family=None), "family is required"),
    (lambda r: r.update(support_activity="mixed"), "support_activity must be null"),
    (lambda r: r.update(role_evidence=["Build things"]), "literal excerpt"),
    (lambda r: r.update(role_evidence=["Contact jobs@example.com"]), "e-mail"),
    (lambda r: r.update(role_evidence=["We build the data platform.\n- Build and own"]), "one line"),
    (lambda r: r.update(role_evidence=["x" * 300]), "keep it under"),
    (lambda r: r["skills"][2].update(name="python"), "listed twice"),
    (lambda r: r["skills"][3]["mentions"][0].update(alternative_group="alt2"), "alt2 has only one skill"),
    (lambda r: r["skills"][3]["mentions"][0].update(context="optional"), "context"),
    (lambda r: r["skills"][0]["mentions"].append(copy.deepcopy(r["skills"][0]["mentions"][0])), "appears twice"),
    (lambda r: r["experience"][0].update(min_years=7), "does not appear"),
    (lambda r: r["experience"][0].update(scope="specific_skill"), "subject"),
    (lambda r: r["experience"][0].update(min_years=None), "min_years or max_years"),
    (lambda r: r["seniority"].update(evidence=None), "evidence is required"),
    (lambda r: r.pop("management"), "wrong keys"),
    (lambda r: r.update(extra=1), "wrong keys"),
    (lambda r: r["tags"].append({"tag": "ingestion_and_integration", "evidence": "We build the data platform."}), "repeated"),
    (lambda r: r["education"].update(degree="none_stated"), "none_stated"),
])
def test_bad_reply_is_rejected(mutate, message):
    reply = good_reply()
    mutate(reply)
    with pytest.raises(sch.Invalid, match=message):
        check(reply)


def test_only_data_engineering_gets_a_family():
    reply = good_reply()
    reply.update(role_type="other", family=None, role_evidence=["We build the data platform."])
    assert check(reply)["family"] is None
    reply.update(family="data_delivery")
    with pytest.raises(sch.Invalid):
        check(reply)


def test_redaction_removes_contact_data():
    text = "Mail jobs@example.com or call +1 212 555 0100 today."
    out = sch.redact(text)
    assert "@" not in out and "555" not in out and "[email]" in out and "[phone]" in out
    with pytest.raises(sch.Invalid):
        sch.check_span("[email]", ("[email]",), "x")


def test_aliases_and_duplicates_are_merged_before_validation():
    reply = good_reply()
    reply["skills"].append({"name": "Apache Airflow", "group": "orchestration", "mentions": [
        {"context": "preferred", "evidence": "Nice to have: dbt", "alternative_group": None}]})
    fixed, notes = ex.normalize_reply(reply)
    assert [s["name"] for s in fixed["skills"]].count("Airflow") == 1
    assert {m["context"] for m in fixed["skills"][0]["mentions"]} == {"responsibility", "preferred"}
    assert notes
    check(fixed)


def test_seniority_without_support_resets():
    clean = check(good_reply())
    assert ex.guard_reply(clean, "Data Engineer") == [] or clean["seniority"]["level"] == "unknown"
    clean = check(good_reply())
    clean["seniority"] = {"level": "staff", "evidence": "Senior Data Engineer"}
    assert ex.guard_reply(clean, TITLE)
    assert clean["seniority"] == {"level": "unknown", "evidence": None}


# ---------- runner ----------

class Scripted:
    """Provider that answers from a list of callables, one per request."""
    model = ex.MODEL

    def __init__(self, *steps):
        self.steps, self.calls, self.systems = list(steps), 0, []

    def complete(self, system, user):
        self.systems.append(system)
        step = self.steps[min(self.calls, len(self.steps) - 1)]
        self.calls += 1
        return step(user)


def reply_for(user: str) -> dict:
    """A valid reply built from the first usable lines of the description the model was shown."""
    body = user.split("Description:\n", 1)[1]
    lines = [l.strip() for l in body.split("\n") if 30 < len(l.strip()) < 150 and not sch.has_contact_data(l.strip())]
    ev = lines[0]
    return {"role_type": "unclear", "role_evidence": [], "family": None, "support_activity": None, "primary_output": None,
            "consumer": None, "tags": [], "duties": [{"action": "work", "object": "unspecified", "evidence": ev}],
            "skills": [], "seniority": {"level": "unknown", "evidence": None}, "experience": [],
            "education": {"degree": "none_stated", "requirement": None, "experience_accepted_instead": None, "evidence": None},
            "management": "unknown", "customer_facing": "unknown", "company_focus": None}


def ok_step(user):
    return ex.ProviderReply(json.dumps(reply_for(user)), {"prompt_tokens": 10, "completion_tokens": 5}, "req-1", ex.MODEL, "stop")


def run(tmp_path, provider, *args):
    a = ex.parser().parse_args(["run", DATE, "--out", str(tmp_path), "--workers", "2", *args])
    return ex.cmd_run(a, provider)


def first_ids(raw, n):
    todo, _ = ex.targets(raw)
    return ",".join(r["job_id"] for _, r in todo[:n])


def test_run_writes_valid_records_and_resumes(tmp_path, raw):
    ids = first_ids(raw, 3)
    prov = Scripted(ok_step)
    assert run(tmp_path, prov, "--ids", ids) == 0
    files = sorted((tmp_path / DATE).glob("*.yaml"))
    assert len(files) == 3 and prov.calls == 3
    todo, _ = ex.targets(raw)
    for name, rec in todo[:3]:
        status, _ = ex.stored_status(tmp_path / DATE / name, rec, ex.MODEL)
        assert status == "done"
        record = yaml.safe_load((tmp_path / DATE / name).read_text(encoding="utf-8"))
        assert record["meta"]["job_id"] == rec["job_id"] and record["meta"]["role_class"] == rec["role_class"]
        assert record["meta"]["coverage"]["as_of"] == DATE
        assert "description" not in json.dumps(record)
    before = {p.name: p.read_bytes() for p in files}
    assert run(tmp_path, prov, "--ids", ids) == 0
    assert prov.calls == 3 and {p.name: p.read_bytes() for p in files} == before
    assert not list((tmp_path / DATE).glob(".*.tmp"))


def test_rerun_after_deleting_a_record_uses_the_cache(tmp_path, raw):
    ids = first_ids(raw, 2)
    prov = Scripted(ok_step)
    run(tmp_path, prov, "--ids", ids)
    victim = sorted((tmp_path / DATE).glob("*.yaml"))[0]
    victim.unlink()
    run(tmp_path, prov, "--ids", ids)
    assert prov.calls == 2 and victim.exists()


def test_invalid_reply_is_retried_with_feedback_then_recorded_as_failed(tmp_path, raw, monkeypatch):
    monkeypatch.setattr(ex.time, "sleep", lambda s: None)
    bad = lambda user: ex.ProviderReply(json.dumps({"role_type": "nonsense"}), {}, "r", ex.MODEL, "stop")
    ids = first_ids(raw, 1)
    prov = Scripted(bad, ok_step)
    assert run(tmp_path, prov, "--ids", ids) == 0
    assert prov.calls == 2 and "was rejected" in prov.systems[1]
    rec = yaml.safe_load(next((tmp_path / DATE).glob("*.yaml")).read_text(encoding="utf-8"))
    assert rec["meta"]["attempts"] == 2

    out2 = tmp_path / "b"
    prov = Scripted(bad)
    assert run(out2, prov, "--ids", ids, "--attempts", "3") == 1
    assert prov.calls == 3 and not list((out2 / DATE).glob("*.yaml"))
    man = ex.write_manifest(DATE, out2 / DATE, ex.MODEL)
    assert man["counts"]["structured"] == 0 and man["failures"][0]["job_id"] == ids
    assert man["run"]["request_failures"] == 1 and man["run"]["requests"] == 3


def test_made_up_evidence_is_never_written(tmp_path, raw, monkeypatch):
    monkeypatch.setattr(ex.time, "sleep", lambda s: None)
    def invented(user):
        r = reply_for(user)
        r["duties"][0]["evidence"] = "Design the intergalactic ledger"
        return ex.ProviderReply(json.dumps(r), {}, "r", ex.MODEL, "stop")
    assert run(tmp_path, Scripted(invented), "--ids", first_ids(raw, 1), "--attempts", "2") == 1
    assert not list((tmp_path / DATE).glob("*.yaml"))


def test_credential_failure_stops_the_run(tmp_path, raw):
    def refuse(user):
        raise ex.FatalProviderError("provider refused the credential (HTTP 401)")
    assert run(tmp_path, Scripted(refuse), "--ids", first_ids(raw, 3)) == 1
    assert not list((tmp_path / DATE).glob("*.yaml"))


def test_other_model_is_flagged_stale_and_kept(tmp_path, raw):
    ids = first_ids(raw, 1)
    run(tmp_path, Scripted(ok_step), "--ids", ids)
    path = next((tmp_path / DATE).glob("*.yaml"))
    record = yaml.safe_load(path.read_text(encoding="utf-8"))
    record["meta"]["model"] = "other-model"
    path.write_text(ex.dump_yaml(record), encoding="utf-8")
    prov = Scripted(ok_step)
    assert run(tmp_path, prov, "--ids", ids) == 0 and prov.calls == 0
    assert yaml.safe_load(path.read_text(encoding="utf-8"))["meta"]["model"] == "other-model"
    cache = tmp_path / DATE / ".cache"
    for f in cache.glob("*.json"):
        f.unlink()
    assert run(tmp_path, prov, "--ids", ids, "--redo-stale") == 0 and prov.calls == 1
    assert yaml.safe_load(path.read_text(encoding="utf-8"))["meta"]["model"] == ex.MODEL


def test_hand_edited_record_fails_validation(tmp_path, raw):
    ids = first_ids(raw, 1)
    run(tmp_path, Scripted(ok_step), "--ids", ids)
    path = next((tmp_path / DATE).glob("*.yaml"))
    record = yaml.safe_load(path.read_text(encoding="utf-8"))
    record["position"]["duties"][0]["evidence"] = "not in the posting"
    path.write_text(ex.dump_yaml(record), encoding="utf-8")
    _, problems = ex.validate_all(DATE, tmp_path / DATE, ex.MODEL)
    assert any("invalid" in p for p in problems)


def test_manifest_counts_come_from_files_and_ledger(tmp_path, raw):
    ids = first_ids(raw, 4)
    run(tmp_path, Scripted(ok_step), "--ids", ids)
    man = ex.write_manifest(DATE, tmp_path / DATE, ex.MODEL)
    assert man["counts"]["structured"] == 4 and man["counts"]["targets"] == 1216
    assert man["counts"]["set_aside_cross_posted_copy"] == 30 and man["counts"]["set_aside_short_description"] == 3
    assert man["counts"]["failed_or_missing"] == 1212 and len(man["failures"]) == 1212
    assert man["run"]["requests"] == 4 and man["run"]["prompt_tokens"] == 40
    assert man["model"] == ex.MODEL and man["prompt_sha256"] == ex.prompt_sha()
    assert sum(man["distributions"]["role_type"].values()) == 4
    again = ex.build_manifest(DATE, tmp_path / DATE, ex.MODEL)
    assert again == man


def test_prompt_and_schema_agree_on_the_value_lists():
    for value in (*sch.ROLE_TYPES, *sch.FAMILIES, *sch.TAGS, *sch.SKILL_GROUPS, *sch.CONTEXTS, *sch.SENIORITY):
        assert value in ex.SYSTEM_PROMPT, value


def test_dotenv_value_is_read_without_the_rest(tmp_path):
    env = tmp_path / ".env"
    env.write_text("OTHER=1\nexport ZAI_API_KEY='abc123'\n", encoding="utf-8")
    assert ex.read_dotenv_value(env, "ZAI_API_KEY") == "abc123"
    assert ex.read_dotenv_value(env, "MISSING") is None


def test_rate_limit_waits_do_not_use_up_attempts(tmp_path, raw):
    def limited(user):
        raise ex.RateLimited("HTTP 429 rate limited")
    prov = Scripted(limited, limited, limited, ok_step)
    _, rec = ex.targets(raw)[0][0]
    result = ex.extract_posting(rec, prov, attempts=2, sleep=lambda s: None)
    assert result["ok"] and result["attempts"] == 1 and prov.calls == 4
    assert result["errors"].count("HTTP 429 rate limited") == 3


def test_shared_label_is_split_across_distinct_requirements():
    mentions = [
        {"alternative_group": "alt1", "context": "required", "evidence": evidence}
        for evidence in (
            "Proficiency in Python or Java.",
            "Proficiency in Python or Java.",
            "Experience with AWS or Azure.",
            "Experience with AWS or Azure.",
        )
    ]
    reply = {"skills": [{"mentions": [mention]} for mention in mentions]}
    _, notes = ex.clean_reply_shape(reply, "")
    assert [mention["alternative_group"] for mention in mentions] == ["alt1", "alt1", "alt2", "alt2"]
    assert notes


def test_excerpt_alignment_keeps_the_source_spelling():
    reply = {"role_evidence": ["you will build Python pipelines", "you will manage the team"]}
    cleaned, _ = ex.clean_reply_shape(reply, "", "You will build Python pipelines for customers.")
    assert cleaned["role_evidence"] == ["You will build Python pipelines", "you will manage the team"]


def test_numbered_evidence_resolves_to_the_posting():
    from numbered_evidence import excerpts, rewrite_evidence

    text = "Build and test Python pipelines.\n\nWork with product teams.•Review data quality."
    reply = {"role_evidence": ["L1"], "duties": [{"evidence": "L2"}, {"evidence": "L99"}]}
    rewrite_evidence(reply, excerpts(text))
    assert reply["role_evidence"] == ["Build and test Python pipelines."]
    assert reply["duties"] == [{"evidence": "Work with product teams."}, {"evidence": None}]

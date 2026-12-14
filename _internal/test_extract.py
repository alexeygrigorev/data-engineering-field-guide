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
import normalize_extraction as nx  # noqa: E402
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



# ---------- contract (schema version 2) ----------

TITLE = "Senior Data Engineer"
TEXT = "\n".join([
    "We build the data platform for a government client.",
    "- Build and own batch pipelines in Airflow and Spark",
    "- Test Driven Development with appropriate tools and frameworks",
    "- 5+ years of experience in data engineering",
    "- Python or Scala",
    "- Strong SQL",
    "- Nice to have: dbt, Google Cloud Platform",
    "Contact jobs@example.com",
])


def good_reply():
    skill = lambda name, cat, req: {"name": name, "category": cat, "requirement": req}
    return {
        "de_type": "data_engineering", "de_type_reasoning": "Builds and owns batch pipelines.",
        "family": "data_delivery", "company_stage": None, "company_focus": None,
        "tags": ["ingestion_and_integration"],
        "responsibilities": ["Build and own batch pipelines in Airflow and Spark",
                             "Test Driven Development with appropriate tools and frameworks"],
        "use_cases": ["Data platform for a government client"],
        "skills": [skill("Airflow", "data", "other"), skill("Spark", "data", "other"),
                   skill("Python", "languages", "required_option"), skill("Scala", "languages", "required_option"),
                   skill("SQL", "languages", "required"), skill("dbt", "data", "preferred"),
                   skill("GCP", "cloud", "preferred"), skill("Test Driven Development", "ops", "other")],
        "seniority": "senior", "min_years": 5, "max_years": None,
        "is_customer_facing": False, "is_management": False,
    }


def check(reply):
    return sch.validate_reply(reply, TITLE, TEXT)


def test_good_reply_validates_and_structures():
    out = check(good_reply())
    raw = {"title": TITLE, "company": "Acme"}
    company, position = sch.to_structured(out, raw)
    assert company == {"name": "Acme", "stage": None, "focus": None}
    assert position["de_type"] == {"type": "data_engineering", "reasoning": "Builds and owns batch pipelines."}
    assert position["skills"]["languages"] == ["Python", "Scala", "SQL"]
    # an accepted option is not a standalone requirement
    assert position["skills_required"]["languages"] == ["SQL"]
    assert position["skills"]["ops"] == ["Test Driven Development"]
    assert position["years_experience"] == {"min": 5, "max": None}
    assert set(position["skills"]) == set(sch.SKILL_CATEGORIES)


def _set(key, value):
    def mutate(r):
        r[key] = value
    return mutate


@pytest.mark.parametrize("mutate,message", [
    (_set("de_type", "engineering"), "de_type must be one of"),
    (_set("family", None), "family is required"),
    (_set("tags", ["warehousing"]), "tag must be one of"),
    (_set("responsibilities", ["Design the intergalactic ledger for martian customers"]), "not supported by the posting"),
    (_set("responsibilities", ["Build and own batch pipelines in Airflow and"]), "looks cut off"),
    (_set("responsibilities", ["Build pipelines (e.g. batch"]), "looks cut off"),
    (_set("use_cases", ["Fraud detection for a retail bank"]), "not supported by the posting"),
    (_set("min_years", 7), "min_years 7 does not appear"),
    (_set("is_management", "unknown"), "must be true or false"),
    (lambda r: r["skills"].append({"name": "Kubernetes", "category": "ops", "requirement": "required"}),
     "do not occur in the posting"),
    (lambda r: r["skills"].append({"name": "SQL", "category": "languages", "requirement": "required"}), "listed twice"),
    (lambda r: r["skills"].append({"name": "Bash", "category": "shell", "requirement": "required"}), "category must be one of"),
    (lambda r: r.pop("seniority"), "wrong keys"),
])
def test_bad_reply_is_rejected(mutate, message):
    reply = good_reply()
    mutate(reply)
    with pytest.raises(sch.Invalid, match=message):
        check(reply)


def test_only_data_engineering_gets_a_family():
    reply = good_reply()
    reply["de_type"] = "other"
    with pytest.raises(sch.Invalid, match="family must be null"):
        check(reply)
    reply["family"] = None
    assert check(reply)["family"] is None


@pytest.mark.parametrize("phrase,numbers", [
    ("5+ years of experience", {5}), ("3-5 years in data", {3, 5}), ("three to five years", {3, 5}),
    ("at least two (2) years", {2}), ("10 or more years", {10}),
])
def test_years_phrases(phrase, numbers):
    assert sch.year_numbers(phrase) == numbers


def test_redaction_removes_contact_data():
    text = "Write to jobs@example.com or call +44 20 7946 0958."
    red = sch.redact(text)
    assert "example.com" not in red and "7946" not in red and "[email]" in red and "[phone]" in red


@pytest.mark.parametrize("name,support", [
    ("Airflow", "literal"), ("GCP", "alias"), ("Test Driven Development", "literal"), ("CI/CD", None),
    ("Data Modeling", None), ("ETL", None),
])
def test_skill_support(name, support):
    assert sch.skill_support(name, sch.Source(TITLE, TEXT)) == support


# ---------- normalization ----------

def test_aliases_categories_and_duplicates():
    reply = good_reply()
    reply["skills"] = [
        {"name": "Google Cloud Platform", "category": "other", "requirement": "preferred"},
        {"name": "GCP", "category": "cloud", "requirement": "required"},
        # known v1 misfile: TDD was filed as data quality
        {"name": "Test-Driven Development", "category": "data", "requirement": "other"},
        {"name": "Apache Spark", "category": "databases", "requirement": "other"},
    ]
    cleaned, notes = nx.normalize_reply(reply, TITLE, TEXT)
    assert cleaned["skills"] == [
        {"name": "GCP", "category": "cloud", "requirement": "required"},
        {"name": "Test Driven Development", "category": "ops", "requirement": "other"},
        {"name": "Spark", "category": "data", "requirement": "other"},
    ]
    assert any("merged" in n for n in notes) and any("-> ops" in n for n in notes)
    check(cleaned)


def test_category_map_uses_known_categories():
    assert set(nx.CATEGORY.values()) <= set(sch.SKILL_CATEGORIES)
    assert nx.CATEGORY["Test Driven Development"] == "ops"
    assert all(nx.canonical(alias) == canon for alias, canon in nx.ALIASES.items())


def test_unstated_seniority_resets():
    reply = good_reply()
    reply["seniority"] = "staff"
    cleaned, notes = nx.normalize_reply(reply, TITLE, TEXT)
    assert cleaned["seniority"] == "unknown" and notes


def test_unknown_keys_and_tags_are_dropped():
    reply = good_reply()
    reply["extra"] = 1
    reply["tags"] = ["streaming", "streaming", "nonsense"]
    cleaned, notes = nx.normalize_reply(reply, TITLE, TEXT)
    assert "extra" not in cleaned and cleaned["tags"] == ["streaming"] and len(notes) == 2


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
    """A valid reply built from the first usable line of the description the model was shown."""
    body = user.split("Description:\n", 1)[1]
    lines = [l.strip() for l in body.split("\n")
             if 30 < len(l.strip()) < 150 and not sch.has_contact_data(l.strip()) and not sch.looks_cut_off(l.strip())]
    return {"de_type": "unclear", "de_type_reasoning": "Test reply.", "family": None, "company_stage": None,
            "company_focus": None, "tags": [], "responsibilities": [lines[0]], "use_cases": [], "skills": [],
            "seniority": "unknown", "min_years": None, "max_years": None,
            "is_customer_facing": False, "is_management": False}


def ok_step(user):
    return ex.ProviderReply(json.dumps(reply_for(user)), {"prompt_tokens": 10, "completion_tokens": 5}, "req-1", ex.MODEL, "end_turn")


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
        assert set(record) == {"company", "position", "meta"}
        assert set(record["meta"]) == sch.META_KEYS and set(record["position"]) == sch.POSITION_KEYS
        assert record["meta"]["schema_version"] == 2 and record["meta"]["model"] == "glm-5.3-flash via api.z.ai/api/anthropic"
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
    bad = lambda user: ex.ProviderReply(json.dumps({"de_type": "nonsense"}), {}, "r", ex.MODEL, "end_turn")
    ids = first_ids(raw, 1)
    prov = Scripted(bad, ok_step)
    assert run(tmp_path, prov, "--ids", ids) == 0
    assert prov.calls == 2 and "was rejected" in prov.systems[1]

    out2 = tmp_path / "b"
    prov = Scripted(bad)
    assert run(out2, prov, "--ids", ids, "--attempts", "3") == 1
    assert prov.calls == 3 and not list((out2 / DATE).glob("*.yaml"))
    man = ex.write_manifest(DATE, out2 / DATE, ex.MODEL)
    assert man["counts"]["structured"] == 0 and man["failures"][0]["job_id"] == ids
    assert man["run"]["request_failures"] == 1 and man["run"]["requests"] == 3


def test_invented_duty_is_never_written(tmp_path, raw, monkeypatch):
    monkeypatch.setattr(ex.time, "sleep", lambda s: None)
    def invented(user):
        r = reply_for(user)
        r["responsibilities"] = ["Design the intergalactic ledger for martian customers"]
        return ex.ProviderReply(json.dumps(r), {}, "r", ex.MODEL, "end_turn")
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
    for f in (tmp_path / DATE / ".cache").glob("*.json"):
        f.unlink()
    assert run(tmp_path, prov, "--ids", ids, "--redo-stale") == 0 and prov.calls == 1
    assert yaml.safe_load(path.read_text(encoding="utf-8"))["meta"]["model"] == ex.record_model(ex.MODEL)


def test_v1_record_is_invalid_and_gets_replaced(tmp_path, raw):
    ids = first_ids(raw, 1)
    run(tmp_path, Scripted(ok_step), "--ids", ids)
    path = next((tmp_path / DATE).glob("*.yaml"))
    record = yaml.safe_load(path.read_text(encoding="utf-8"))
    record["meta"]["schema_version"] = 1
    path.write_text(ex.dump_yaml(record), encoding="utf-8")
    todo, _ = ex.targets(raw)
    assert ex.stored_status(path, todo[0][1], ex.MODEL)[0] == "invalid"


def test_hand_edited_record_fails_validation(tmp_path, raw):
    ids = first_ids(raw, 1)
    run(tmp_path, Scripted(ok_step), "--ids", ids)
    path = next((tmp_path / DATE).glob("*.yaml"))
    record = yaml.safe_load(path.read_text(encoding="utf-8"))
    record["position"]["skills"]["ops"] = ["Kubernetes"]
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
    assert man["model"] == ex.record_model(ex.MODEL) and man["prompt_sha256"] == ex.prompt_sha()
    assert sum(man["distributions"]["de_type"].values()) == 4
    assert ex.build_manifest(DATE, tmp_path / DATE, ex.MODEL) == man


def test_prompt_and_schema_agree_on_the_value_lists():
    for value in (*sch.DE_TYPES, *sch.FAMILIES, *sch.TAGS, *sch.SKILL_CATEGORIES, *sch.REQUIREMENTS, *sch.SENIORITY):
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


def test_last_attempts_drop_unsupported_items_instead_of_failing():
    reply = good_reply()
    reply["skills"].append({"name": "Kubernetes", "category": "ops", "requirement": "required"})
    reply["responsibilities"].append("Design the intergalactic ledger for martian customers")
    reply["min_years"] = 7
    dropped = []
    out = sch.validate_reply(reply, TITLE, TEXT, dropped)
    assert "Kubernetes" not in [s["name"] for s in out["skills"]]
    assert len(out["responsibilities"]) == 2 and out["min_years"] is None and len(dropped) == 3


def test_cut_off_ending_is_allowed_when_the_posting_line_ends_there():
    text = "Responsibilities\n- Work with analysts on\n- Build pipelines in Airflow"
    reply = good_reply()
    reply["responsibilities"], reply["use_cases"], reply["skills"], reply["min_years"] = ["Work with analysts on"], [], [], None
    reply["responsibilities"] = ["Work with analysts and"]
    with pytest.raises(sch.Invalid, match="cut off"):
        sch.validate_reply(reply, TITLE, text)
    reply["responsibilities"] = ["Build pipelines in Airflow"]
    assert sch.validate_reply(reply, TITLE, text)["responsibilities"] == ["Build pipelines in Airflow"]

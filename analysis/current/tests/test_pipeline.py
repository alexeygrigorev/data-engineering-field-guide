"""End to end on the synthetic snapshot: loading, labels, coverage, validation
and byte-for-byte reproducibility.
"""
import csv
import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest

import fixture
import run
from pipeline import aggregate as ag, classify, coverage, loader, validate
from pipeline.roles import RolePolicyError, load_role_policy
from pipeline.segments import MANDATORY, PREFERRED, UNSPECIFIED


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    return fixture.write_snapshot(tmp_path_factory.mktemp("repo"), complete=True)


@pytest.fixture(scope="module")
def loaded(data):
    snapshot = loader.load_snapshot(data, min_chars=20)
    return snapshot, classify.build_records(snapshot.usable)


def records_by_id(loaded):
    return {r.job_id: r for r in loaded[1]}


def test_html_to_text_makes_headings_blocks_and_bullets():
    text = loader.html_to_text("<h2>Role</h2><p>Intro</p><ul><li>One<br>two</li><li>Three</li></ul><p>&amp; done</p>")
    assert text == "Role\n\nIntro\n\n- One\n  two\n- Three\n\n& done"


def test_snapshot_report(data):
    rep = loader.load_snapshot(data, min_chars=20).report()
    assert rep["primary_postings"] == 11
    assert rep["listing_cards"] == 15 and rep["listing_unique_ids"] == 13
    assert rep["excluded_hits"] == 2
    assert rep["excluded_by_rule"] == {"X0-no-data-engineering-term": 1, "X1-analyst-scientist": 1}
    assert rep["no_description"] == 1            # 110 failed to fetch
    assert rep["detail_status"] == {"error: HTTP 500": 1}
    assert rep["short_description_under_20_chars"] == 1   # 111 too short
    assert rep["usable"] == 9 and rep["usable_core"] == 8


def test_labels_per_posting(loaded):
    recs = records_by_id(loaded)
    r = recs["101"]
    assert (r.seniority, r.years_min, r.years_context) == ("senior", 5, "mandatory")
    assert r.country == "GBR" and r.location == "London, England"
    assert r.mention("SQL").context == MANDATORY
    assert r.mention("Airflow").context == UNSPECIFIED      # named under What you'll do, not as a requirement
    assert r.mention("Airflow").sections == ["resp"]
    assert r.mention("Databricks").context == PREFERRED and r.mention("Apache Spark").context == PREFERRED
    assert r.mention("AWS").context == MANDATORY and r.mention("Amazon S3").context == MANDATORY
    assert r.responsibility_basis == "section" and "pipelines" in r.responsibilities
    assert r.has_req_section and r.has_resp_section and r.has_pref_section and not r.pool_ad

    r = recs["102"]
    assert (r.seniority, r.years_min) == ("unmarked", 3)
    assert r.mention("Azure Data Factory").context == MANDATORY     # "We need someone who can own ..."
    assert r.mention("Databricks").context == PREFERRED              # "Ideally"
    assert r.mention("Python").context == MANDATORY and r.mention("Apache Spark").context == PREFERRED
    assert sorted(r.search_cities) == ["Amsterdam", "Berlin"]

    assert recs["103"].seniority == "management"
    assert recs["104"].role_class == "adjacent" and recs["104"].years_min == 3
    assert recs["105"].pool_ad
    assert (recs["106"].seniority, recs["106"].years_min) == ("mid", 2)
    assert recs["108"].seniority == "lead" and recs["109"].seniority == "junior"


def test_ambiguities_do_not_match(loaded):
    r = records_by_id(loaded)["107"]
    names = {m.name for m in r.mentions}
    assert not ({"Apache Spark", "Apache Iceberg", "Snowflake", "Java", "Oracle"} & names)
    assert {"Data modeling", "JavaScript / TypeScript", "Python", "R", "SQL", "Go"} <= names
    assert "Cloud (any)" not in names


def test_analysis_set_and_denominators(loaded):
    snapshot, records = loaded
    ids = {r.job_id for r in ag.analysis_set(records)}
    assert ids == {"101", "102", "106", "107", "108", "109"}
    rows = {r["step"]: r["count"] for r in ag.denominator_rows(snapshot, records)}
    assert rows["analysis set"] == 6
    assert rows["minus management titles"] == -1 and rows["minus talent-pool ads"] == -1


def test_coverage_verdicts(data, loaded, tmp_path_factory):
    snapshot, records = loaded
    report = coverage.coverage_report(snapshot, records, with_policy=False)
    assert report["verdict"] == "usable with caveats"
    assert not [c for c in report["checks"] if c["status"] == "fail"]
    assert any("1 postings could not be read" in c["detail"] for c in report["checks"])
    partial_dir = fixture.write_snapshot(tmp_path_factory.mktemp("partial"), complete=False)
    partial = loader.load_snapshot(partial_dir, min_chars=20)
    partial_records = classify.build_records(partial.usable)
    partial_report = coverage.coverage_report(partial, partial_records, with_policy=False)
    assert partial_report["verdict"] == "incomplete"
    assert any("INCOMPLETE CRAWL" in c["detail"] for c in partial_report["checks"])


def test_site_cap_is_flagged(data, loaded, monkeypatch):
    snapshot, records = loaded
    # a busy search: 39 pages that each yield new cards, as on a site-capped result list
    fake = [loader.Card("9%04d" % i, "Data Engineer", "C", "london", "Data Engineer", 1 + i // 25) for i in range(950)]
    monkeypatch.setattr(coverage, "load_cards", lambda directory: fake)
    monkeypatch.setitem(snapshot.coverage_listing[0], "pages_fetched", 40)
    monkeypatch.setitem(snapshot.coverage_listing[0], "cards", 950)
    monkeypatch.setitem(snapshot.coverage_listing[0], "unique_ids", 950)
    rows, checks = coverage.listing_coverage(snapshot)
    assert rows[0]["site_cap_suspected"] and rows[0]["pages_with_new_cards"] == 38
    assert any("Site cap suspected" in c["detail"] for c in checks)
    assert not rows[1]["site_cap_suspected"]


def test_role_policy_adapter(tmp_path):
    path = tmp_path / "titles.py"
    path.write_text(fixture.POLICY)
    policy, digest = load_role_policy(path)
    assert policy("Data Engineer") == ("core", "C1-data-engineer")
    assert policy("Sales Manager") == ("excluded", "X0-no-data-engineering-term")
    assert len(digest) == 64
    with pytest.raises(RolePolicyError):
        load_role_policy(tmp_path / "missing.py")
    bad = tmp_path / "bad.py"
    bad.write_text("def classify(t):\n    return 'nope', 'x'\n")
    with pytest.raises(RolePolicyError):
        load_role_policy(bad)


def test_snapshot_validity_respects_the_collection_date(loaded):
    snapshot, records = loaded
    validity = {records[0].job_id: "2026-12-04T20:00:00Z", records[1].job_id: "2026-12-05"}
    postings = [replace(posting, valid_through=validity.get(posting.job_id)) for posting in snapshot.postings]
    valid, counts = run.date_valid_analysis(replace(snapshot, postings=postings), records[:3])
    assert [record.job_id for record in valid] == [records[1].job_id]
    assert counts == {"expired_before_snapshot": 1, "valid_on_snapshot_date": 1, "unknown": 1}


def test_run_all_is_reproducible_and_check_passes(data, tmp_path):
    out_a, out_b = tmp_path / "a", tmp_path / "b"
    policy = tmp_path / "titles.py"
    policy.write_text(fixture.POLICY)
    assert run.main(["all", "--data", str(data), "--out", str(out_a), "--role-policy", str(policy), "--min-chars", "20"]) == 0
    assert run.main(["all", "--data", str(data), "--out", str(out_b), "--role-policy", str(policy), "--min-chars", "20"]) == 0
    files_a = sorted(p.name for p in out_a.iterdir())
    assert files_a == sorted(p.name for p in out_b.iterdir())
    assert files_a == sorted(["adjacent_titles.csv", "cloud_platforms.csv", "companies.csv", "coverage.json", "coverage.md",
                              "denominators.csv", "experience_years.csv", "geography.csv", "manifest.json", "postings.jsonl.gz",
                              "responsibilities.csv", "role_classes.csv", "seniority.csv", "SUMMARY.md", "tools.csv",
                              "tools_by_city.csv", "tools_by_seniority.csv", "tools_by_title_rule.csv",
                              "date_validity.csv", "tools_date_valid.csv", "experience_years_date_valid.csv",
                              "responsibilities_date_valid.csv"])
    for name in files_a:
        assert (out_a / name).read_bytes() == (out_b / name).read_bytes(), name
    assert run.main(["check", "--data", str(data), "--out", str(out_a), "--role-policy", str(policy), "--min-chars", "20"]) == 0
    # a changed table is detected
    (out_a / "tools.csv").write_text((out_a / "tools.csv").read_text() + "\n", encoding="utf-8")
    assert run.main(["check", "--data", str(data), "--out", str(out_a), "--role-policy", str(policy), "--min-chars", "20"]) == 1


def test_output_never_contains_posting_prose(data, tmp_path):
    out = tmp_path / "o"
    run.main(["all", "--data", str(data), "--out", str(out), "--role-policy", "none", "--min-chars", "20"])
    blob = b"".join(p.read_bytes() for p in out.iterdir())
    for phrase in (b"join our platform team", b"flexible working", b"Harbour Freight pipelines"):
        assert phrase not in blob


def test_summary_numbers_match_the_tables(data, tmp_path):
    out = tmp_path / "s"
    run.main(["all", "--data", str(data), "--out", str(out), "--role-policy", "none", "--min-chars", "20"])
    tools = {r["name"]: r for r in csv.DictReader((out / "tools.csv").open(encoding="utf-8"))}
    summary = (out / "SUMMARY.md").read_text(encoding="utf-8")
    assert "Analysis set: 6 core" in summary
    assert f"SQL: {tools['SQL']['count']} (" in summary
    assert json.loads((out / "manifest.json").read_text())["analysis_set"] == 6


def test_sample_is_reproducible_and_score_reports_errors(loaded, tmp_path):
    snapshot, records = loaded
    a = [r.job_id for r in validate.draw_postings(records, 5, 20261205)]
    b = [r.job_id for r in validate.draw_postings(records, 5, 20261205)]
    assert a == b and len(a) == 5
    sheet = tmp_path / "sheet.csv"
    assert run.main(["sample", "--data", str(snapshot.directory), "--n", "5", "--seed", "20261205", "--sheet", str(sheet),
                     "--role-policy", "none", "--min-chars", "20"]) == 0
    rows = list(csv.DictReader(sheet.open(encoding="utf-8")))
    assert [r["job_id"] for r in rows] == a

    recs = records_by_id(loaded)
    # Hand labels equal the classifier's output for posting 101, except that the
    # reviewer also found Teradata, did not count SQL, and read Python as preferred.
    labels = [{"job_id": "101", "field": "role", "value": "core"},
              {"job_id": "101", "field": "seniority", "value": "senior"},
              {"job_id": "101", "field": "years", "value": "5"}]
    for m in recs["101"].mentions:
        if m.name != "SQL" and m.group != "Skills and practices":
            context = "preferred" if m.name == "Python" else m.context
            labels.append({"job_id": "101", "field": "tool", "value": f"{m.name}={context}"})
    labels += [{"job_id": "101", "field": "tool", "value": "Teradata=mandatory"},
               {"job_id": "102", "field": "role", "value": "core"},
               {"job_id": "102", "field": "years", "value": "not stated"}]
    labels += [{"job_id": j, "field": "responsibility", "value": code} for j in ("101", "102") for code in recs[j].responsibilities]
    result = validate.score(loaded[1], labels)
    tools = result["tools"]
    found = len([m for m in recs["101"].mentions if m.group != "Skills and practices"])
    assert result["postings_checked"] == 2
    assert result["role"]["agreement_pct"] == 100.0
    assert (tools["false_positive"], tools["false_negative"]) == (1, 1)
    assert tools["precision"] == round(100 * (found - 1) / found, 1)
    assert {(e["kind"], e["value"]) for e in tools["errors"]} == {("false_positive", "SQL"), ("false_negative", "Teradata")}
    expected = Counter(f"{m.context}->{m.context}" for m in recs["101"].mentions
                       if m.name not in ("SQL", "Python") and m.group != "Skills and practices")
    expected["preferred->mandatory"] += 1
    assert tools["context"]["confusion_hand_to_predicted"] == dict(expected)
    assert result["years"]["distance"]["only_one_side_stated"] == 1
    assert (result["responsibilities"]["precision"], result["responsibilities"]["recall"]) == (100.0, 100.0)


def test_legacy_per_posting_records_are_read(tmp_path):
    data = tmp_path / "data_raw" / "2026-11-06"
    data.mkdir(parents=True)
    (data / "1_A_Data_Engineer.yaml").write_text(
        "job_id: 1\ntitle: Data Engineer\ncompany: A\nlocation: Berlin, DEU\nurl: https://builtin.com/job/x/1\n"
        "description: |\n  Requirements\n\n  - 3+ years of SQL\n  - Python required\n", encoding="utf-8")
    (data / "records.jsonl").write_text("\n".join(json.dumps(r) for r in [
        {"id": 2, "title": "Data Engineer", "company": "B", "location": "London, GBR", "remote": True,
         "description": "<p>Requirements</p><ul><li>Airflow required</li></ul>"},
        {"id": 3, "title": "Data Engineer", "company": "C", "description": "short"},
        {"id": 4, "title": "Data Engineer", "company": "D", "description": None},
    ]) + "\n", encoding="utf-8")
    (data / "all_jobs_dedup.csv").write_text("id,link,city,scraped_date\n2,https://builtin.com/job/x/2,london,2026-11-06\n",
                                             encoding="utf-8")
    snapshot = loader.load_snapshot(data, min_chars=20)
    assert [p.job_id for p in snapshot.postings] == ["1", "2", "3"]
    assert snapshot.postings[0].locations == ["Berlin, DEU"]
    assert snapshot.postings[1].search_cities == ["london"] and snapshot.postings[1].remote is True
    assert snapshot.postings[2].job_id in snapshot.short_description and snapshot.listing_unique_ids == 1
    policy = load_role_policy_path(tmp_path)
    records = classify.build_records(snapshot.usable, policy)
    assert [r.role_class for r in records] == ["core", "core"]       # no stored label: the policy supplies it
    assert records[0].mention("SQL").context == MANDATORY and records[1].mention("Airflow").context == MANDATORY


def load_role_policy_path(tmp_path):
    path = tmp_path / "titles.py"
    path.write_text(fixture.POLICY)
    return load_role_policy(path)[0]


REAL_DATA = Path(__file__).resolve().parents[3] / "job-market" / "data"


def test_fixture_matches_the_real_snapshot_shape():
    """The synthetic fixture must keep the columns and keys the collector writes."""
    files = sorted(REAL_DATA.glob("*/postings_dedup.csv")) if REAL_DATA.is_dir() else []
    if not files:
        pytest.skip("no collector snapshot under job-market/data")
    latest = files[-1].parent
    with files[-1].open(encoding="utf-8") as fh:
        assert fh.readline().rstrip("\r\n") == ",".join(fixture.POSTING_COLUMNS)
    detail = latest / "detail.jsonl"
    if detail.is_file():
        with detail.open(encoding="utf-8") as fh:
            first = json.loads(fh.readline())
        assert list(first) == fixture.DETAIL_KEYS
    cards = latest / "listing_cards.jsonl"
    if cards.is_file():
        with cards.open(encoding="utf-8") as fh:
            assert list(json.loads(fh.readline())) == fixture.CARD_KEYS


def test_real_snapshot_is_read_without_parse_failures():
    files = sorted(REAL_DATA.glob("*/postings_dedup.csv")) if REAL_DATA.is_dir() else []
    if not files:
        pytest.skip("no collector snapshot under job-market/data")
    snapshot = loader.load_snapshot(files[-1].parent)
    assert snapshot.postings
    assert not [k for k in snapshot.fetch_status if k.startswith("error: ") and "in " in k]
    for record in classify.build_records(snapshot.usable[:50]):
        assert record.role_class in ("core", "adjacent") and record.n_units >= 1


def test_titles_sheet_is_blind_and_reproducible(data, tmp_path):
    args = ["titles", "--data", str(data), "--per-rule", "2", "--seed", "1", "--role-policy", "none",
            "--min-chars", "20"]
    sheet_a, sheet_b = tmp_path / "a.csv", tmp_path / "b.csv"
    assert run.main(args + ["--sheet", str(sheet_a)]) == 0
    assert run.main(args + ["--sheet", str(sheet_b)]) == 0
    rows = list(csv.DictReader(sheet_a.open(encoding="utf-8")))
    assert sheet_a.read_bytes() == sheet_b.read_bytes()
    assert set(rows[0]) == {"job_id", "title", "company", "link"}     # nothing reveals the predicted class
    ids = {r["job_id"] for r in rows}
    assert any(i.startswith("1") for i in ids) and {"201", "202"} <= ids   # kept ids and excluded hits are both drawn

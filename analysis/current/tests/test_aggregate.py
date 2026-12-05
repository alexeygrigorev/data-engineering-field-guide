"""Rates, denominators and the analysis set."""
import dataclasses

from pipeline import aggregate as ag
from pipeline.classify import Mention, Record
from pipeline.segments import MANDATORY, PREFERRED, UNSPECIFIED


def _rec(job_id, role="core", seniority="unmarked", pool=False, mentions=(), cities=("London",)) -> Record:
    return Record(job_id=job_id, title="Data Engineer", company="C" + job_id, url=None, location=None, country=None,
                  search_cities=list(cities), remote=None, multi_location=False, employment_type=None, industry=None,
                  date_posted=None, dedup_group_size=1, desc_chars=500, role_class=role, role_rule="r",
                  policy_role_class=role, seniority=seniority, seniority_source="title", years_min=None, years_context=None,
                  n_units=5, n_units_labeled=2, has_req_section=True, has_resp_section=False, has_pref_section=False,
                  mentions=list(mentions), responsibilities=[], responsibility_basis="section", pool_ad=pool)


def test_wilson_interval_and_small_cell_flag():
    row = ag.rate(1, 2)
    assert row["pct"] == 50.0 and row["small_cell"] is True
    assert (row["ci_low"], row["ci_high"]) == (9.5, 90.5)
    assert ag.rate(0, 0)["pct"] is None
    assert ag.rate(60, 100)["small_cell"] is False
    assert ag.rate(9, 500)["small_cell"] is True


def test_analysis_set_drops_management_and_talent_pool_ads():
    recs = [_rec("1"), _rec("2", seniority="management"), _rec("3", pool=True), _rec("4", role="adjacent")]
    assert [r.job_id for r in ag.analysis_set(recs)] == ["1"]
    dropped = ag.excluded_from_core(recs)
    assert [r.job_id for r in dropped["management_title"]] == ["2"]
    assert [r.job_id for r in dropped["talent_pool_ad"]] == ["3"]


def test_tool_rows_count_mandatory_preferred_and_unspecified():
    def m(name, contexts, group="Languages"):
        return Mention(name, group, list(contexts), ["req"], name)
    recs = [_rec("1", mentions=[m("SQL", [MANDATORY]), m("Python", [MANDATORY, PREFERRED])]),
            _rec("2", mentions=[m("SQL", [UNSPECIFIED]), m("Go", [PREFERRED], "Languages")]),
            _rec("3", mentions=[])]
    rows = {r["name"]: r for r in ag.tool_rows(recs)}
    assert rows["SQL"]["count"] == 2 and rows["SQL"]["pct"] == 66.7
    assert (rows["SQL"]["mandatory"], rows["SQL"]["preferred"], rows["SQL"]["unspecified"]) == (1, 0, 1)
    assert rows["Python"]["mandatory"] == 1 and rows["Python"]["preferred"] == 0  # mandatory wins over preferred
    assert rows["Go"]["small_cell"] is True
    assert rows["SQL"]["denominator"] == 3


def test_context_split_ignores_practices():
    recs = [_rec("1", mentions=[Mention("SQL", "Languages", [MANDATORY]), Mention("Data pipelines", "Skills and practices", [UNSPECIFIED])])]
    assert ag.context_split(recs) == {"mentions": 1, "mandatory": 1, "preferred": 0, "unspecified_only": 0, "labeled_pct": 100.0}


def test_by_city_counts_a_posting_in_each_of_its_search_cities():
    recs = [_rec("1", cities=("London", "Berlin"), mentions=[Mention("SQL", "Languages", [MANDATORY])]),
            _rec("2", cities=("London",))]
    rows = {(r["city"], r["name"]): r for r in ag.by_city(recs, ["SQL"])}
    assert rows[("London", "SQL")]["count"] == 1 and rows[("London", "SQL")]["denominator"] == 2
    assert rows[("Berlin", "SQL")]["count"] == 1 and rows[("Berlin", "SQL")]["denominator"] == 1


def test_years_rows_report_not_stated_against_the_full_denominator():
    recs = [dataclasses.replace(_rec(str(i)), years_min=y) for i, y in enumerate([None, 2, 4, 7, 12])]
    rows = {r["years"]: r for r in ag.years_rows(recs)}
    assert rows["not stated"]["count"] == 1 and rows["not stated"]["denominator"] == 5
    assert (rows["1-2"]["count"], rows["3-5"]["count"], rows["6-8"]["count"], rows["9+"]["count"]) == (1, 1, 1, 1)


def test_cloud_rows_report_explicit_and_inferred():
    def m(name, group="Cloud platforms"):
        return Mention(name, group, [UNSPECIFIED], ["req"], name)
    recs = [_rec("1", mentions=[m("AWS")]), _rec("2", mentions=[m("Amazon S3", "Cloud services")]), _rec("3", mentions=[])]
    rows = {r["platform"]: r for r in ag.cloud_rows(recs)}
    assert rows["AWS"]["count"] == 1 and rows["AWS"]["explicit_or_first_party_service"] == 2
    assert rows["Azure"]["inferred_pct"] == 0.0


def test_reposts_and_concentration():
    a = _rec("1")
    b = dataclasses.replace(_rec("2"), company=a.company, title=a.title)
    assert ag.reposts([a, b])["extra_copies"] == 1
    assert ag.concentration([a, b, _rec("3")])["top1_share_pct"] == 66.7

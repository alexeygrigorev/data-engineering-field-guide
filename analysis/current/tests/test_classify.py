"""Seniority, years of experience, mentions, locations and responsibility patterns."""
import pytest

from pipeline import classify
from pipeline.classify import (Record, find_mentions, responsibilities, seniority_from_title, split_location,
                               years_of_experience)
from pipeline.loader import Posting
from pipeline.segments import split_units


@pytest.mark.parametrize("title,expected", [
    ("Senior Data Engineer", "senior"), ("Sr. Data Engineer", "senior"), ("Staff Data Engineer", "staff+"),
    ("Principal Data Engineer", "staff+"), ("Lead Data Engineer", "lead"), ("Data Engineering Lead", "lead"),
    ("Manager, Data Engineer", "management"), ("Director of Data Engineering", "management"),
    ("Junior Data Engineer", "junior"), ("Graduate Data Engineer", "junior"), ("Data Engineer Intern", "intern"),
    ("Data Engineer II", "mid"), ("Data Engineer III", "senior"), ("Data Engineer", "unmarked"),
    ("Senior Lead Data Engineer", "lead"), ("Data Engineer II (Remote)", "mid"),
])
def test_seniority_from_title(title, expected):
    assert seniority_from_title(title)[0] == expected


def test_level_field_is_only_a_fallback():
    assert seniority_from_title("Data Engineer", "Senior level") == ("senior", "level_field")
    assert seniority_from_title("Junior Data Engineer", "Expert/Leader") == ("junior", "title")


@pytest.mark.parametrize("text,expected", [
    ("5+ years of experience in data engineering", 5),
    ("3-5 years of professional experience", 3),
    ("At least seven years building pipelines", 7),
    ("Minimum of 2 years with SQL. 5 years with Python", 2),
    ("3 to 6 yrs experience", 3),
])
def test_years_found(text, expected):
    assert years_of_experience(split_units("Requirements\n\n- " + text))[0] == expected


def test_years_absent_and_company_history_ignored():
    assert years_of_experience(split_units("About us\n\nWe have been around for 10 years."))[0] is None
    assert years_of_experience(split_units("Requirements\n\n- A degree in a technical field"))[0] is None


def test_mandatory_context_wins_for_years():
    text = "Nice to have\n\n- 1 year with Databricks\n\nRequirements\n\n- 4+ years of experience"
    years, context = years_of_experience(split_units(text))
    assert (years, context) == (4, "mandatory")


def test_split_location():
    assert split_location("London, England, GBR") == ("London, England", "GBR")
    assert split_location("HKG") == (None, "HKG")
    assert split_location("Remote") == ("Remote", None)
    assert split_location(None) == (None, None)


def test_find_mentions_returns_positions():
    hits = find_mentions("Build pipelines with Airflow and dbt")
    assert sorted(e.name for e, _, _ in hits) == ["Airflow", "Data pipelines", "dbt"]
    assert all(text == "Airflow" for e, _, text in hits if e.name == "Airflow")


def test_responsibilities_use_the_section_when_present():
    units = split_units("What you'll do\n\n- Build pipelines\n\nAbout us\n\nWe value mentoring.")
    codes, basis = responsibilities(units)
    assert basis == "section"
    assert "pipelines" in codes and "leadership" not in codes
    codes, basis = responsibilities(split_units("You will mentor engineers and build pipelines."))
    assert basis == "whole description" and "leadership" in codes


def _record(title: str, description: str, **kwargs) -> Record:
    return classify.classify_posting(Posting(
        job_id="1", title=title, company="C", url=None, description=description, role_class="core", title_rule="r", **kwargs))


def test_mention_contexts_are_merged_and_sorted():
    r = _record("Data Engineer", "Requirements\n\n- SQL and Python\n\nNice to have\n\n- Python\n\nAbout us\n\nWe use dbt.")
    assert r.mention("SQL").contexts == ["mandatory"]
    assert r.mention("Python").contexts == ["mandatory", "preferred"]
    assert r.mention("dbt").contexts == ["unspecified"]
    assert (r.has_req_section, r.has_pref_section, r.has_resp_section) == (True, True, False)


def test_talent_pool_flag():
    r = _record("Data Engineer", "Please note: This is not a live vacancy. By applying, you're expressing interest in future opportunities.")
    assert r.pool_ad
    assert not _record("Data Engineer", "Join our team of 50 data engineers.").pool_ad


def test_policy_class_is_recorded_separately_from_the_stored_label():
    from pipeline.loader import Posting
    posting = Posting("1", "Data Engineer", "C", None, "SQL.", "core", "r")
    r = classify.classify_posting(posting, lambda t: ("adjacent", "x"))
    assert (r.role_class, r.policy_role_class) == ("core", "adjacent")

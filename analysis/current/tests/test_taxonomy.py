"""The pattern dictionary: every entry must match its own example, and known
ambiguities must not match.
"""
import pytest

from pipeline.classify import find_mentions
from pipeline.taxonomy import BY_NAME, COMPILED, ENTRIES, GROUPS, RESPONSIBILITIES


def names_in(text: str) -> set[str]:
    return {e.name for e, _, _ in find_mentions(text)}


def test_every_entry_matches_its_example():
    missing = [c.entry.name for c in COMPILED if c.entry.name not in names_in(c.entry.example)]
    assert missing == []


def test_examples_contain_a_hint_so_the_prefilter_lets_the_regex_run():
    bad = [c.entry.name for c in COMPILED if not any(h in c.entry.example.lower() for h in c.entry.hints)]
    assert bad == []


def test_hints_are_lower_case_and_every_group_is_listed():
    for entry in ENTRIES:
        assert all(h == h.lower() for h in entry.hints), entry.name
        assert entry.group in GROUPS, entry.name
        assert entry.hints, entry.name


@pytest.mark.parametrize("text,expected", [
    ("we spark joy and innovation", set()),
    ("python, sql, spark, airflow", {"Python", "SQL", "Apache Spark", "Airflow"}),
    ("Experience with Snowflake", {"Snowflake"}),
    ("snowflake schema design", {"Data modeling"}),
    ("Strong Java and JavaScript", {"Java", "JavaScript / TypeScript"}),
    ("NoSQL and MySQL", {"MySQL / MariaDB"}),
    ("the tip of the iceberg", set()),
    ("oak parquet flooring", set()),
    ("ready to go to market", set()),
    ("Python, Go, and SQL", {"Python", "Go", "SQL"}),
    ("our R&D team", set()),
    ("proficiency in R", {"R"}),
    ("Experience with Databricks", {"Databricks"}),
    ("Experience with Databricks and Spark", {"Databricks", "Apache Spark"}),
    ("dbt Cloud", {"dbt"}),
    ("AWS Glue and Amazon S3", {"AWS", "AWS Glue", "Amazon S3"}),
    ("azure data factory", {"Azure Data Factory", "Microsoft Azure"}),
    ("Google BigQuery", {"BigQuery"}),
    ("a beam of light", set()),
    ("the AI era", {"Artificial intelligence"}),
    ("cloud data platforms on AWS", {"AWS", "Cloud (any)"}),
    ("html and xml files", set()),
    ("CI/CD pipelines", {"CI/CD"}),
    ("sales pipelines", set()),
    ("build data pipelines", {"Data pipelines"}),
    ("Amazon Athena and EMR", {"Amazon Athena", "Amazon EMR"}),
])
def test_known_matches_and_non_matches(text, expected):
    assert expected <= names_in(text)


def test_entries_with_a_shared_name_are_merged_by_name():
    assert sum(1 for e in ENTRIES if e.name == "Apache Spark") == 2
    assert BY_NAME["Apache Spark"].group == "Processing and transformation"


def test_responsibility_examples_match():
    for code, label, rx, example in RESPONSIBILITIES:
        assert rx.search(example), code
        assert label, code


def test_ai_responsibility_is_case_sensitive_for_ai():
    rx = next(r for code, _l, r, _e in RESPONSIBILITIES if code == "ml_ai")
    assert rx.search("support AI teams")
    assert rx.search("machine learning pipelines")
    assert not rx.search("maintain the said pipeline")

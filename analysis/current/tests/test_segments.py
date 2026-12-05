"""Section headings, inline markers and the context spans they produce."""
from pipeline import segments as seg
from pipeline.segments import classify_heading, context_spans, split_units


def contexts(text: str, inherited: str = seg.UNSPECIFIED) -> list[tuple[str, str]]:
    """(text slice, context) for each span."""
    out = []
    for start, end, ctx in context_spans(text, inherited):
        out.append((text[start:end].strip(), ctx))
    return out


def context_of(text: str, needle: str, inherited: str = seg.UNSPECIFIED) -> str:
    spans = context_spans(text, inherited)
    pos = text.index(needle)
    for start, end, ctx in spans:
        if start <= pos < end:
            return ctx
    raise AssertionError(needle)


def test_heading_kinds():
    assert classify_heading("What you'll do") == "resp"
    assert classify_heading("Responsibilities:") == "resp"
    assert classify_heading("The Role") == "resp"
    assert classify_heading("Requirements") == "req"
    assert classify_heading("What you'll need to succeed") == "req"
    assert classify_heading("Basic qualifications:") == "req"
    assert classify_heading("Who we are looking for") == "req"
    assert classify_heading("Nice to have") == "pref"
    assert classify_heading("Preferred qualifications:") == "pref"
    assert classify_heading("Bonus points") == "pref"
    assert classify_heading("Requirements and nice to haves") == "req"
    assert classify_heading("Our tech stack") == "stack"
    assert classify_heading("Tools we use:") == "stack"
    assert classify_heading("Essential duties") == "resp"
    assert classify_heading("About us") == "other"
    assert classify_heading("What we offer") == "other"
    assert classify_heading("Benefits") == "other"


def test_sections_and_inherited_context():
    text = ("What you'll do\n\n- Build pipelines with Airflow\n\nWhat you'll need\n\n- Strong SQL\n"
            "- Python\n\nNice to have\n\n- Databricks\n\nAbout us\n\nWe use Kafka.")
    units = split_units(text)
    assert [(u.text, u.section, u.context) for u in units] == [
        ("Build pipelines with Airflow", "resp", "unspecified"),
        ("Strong SQL", "req", "mandatory"),
        ("Python", "req", "mandatory"),
        ("Databricks", "pref", "preferred"),
        ("We use Kafka.", "other", "unspecified"),
    ]


def test_trailing_predicates_label_their_own_subject():
    assert context_of("Python is required, Spark is a plus", "Python") == "mandatory"
    assert context_of("Python is required, Spark is a plus", "Spark") == "preferred"
    assert context_of("Experience with AWS, GCP, or Azure is a plus", "AWS") == "preferred"
    assert context_of("Airflow (preferred), dbt (required)", "Airflow") == "preferred"
    assert context_of("Airflow (preferred), dbt (required)", "dbt") == "mandatory"
    assert context_of("Kafka is not required", "Kafka") == "preferred"
    assert context_of("Kafka is not required", "Kafka is not") == "preferred"


def test_leading_markers_label_what_follows():
    assert context_of("Ideally you have experience with Airflow", "Airflow") == "preferred"
    assert context_of("Nice to have: Spark and Databricks", "Databricks") == "preferred"
    assert context_of("Must have Python; Spark is a bonus", "Python") == "mandatory"
    assert context_of("Must have Python; Spark is a bonus", "Spark") == "preferred"
    assert context_of("You must know SQL", "SQL") == "mandatory"
    assert context_of("It would be great if you know Go", "Go") == "preferred"


def test_contrast_word_starts_a_new_scope():
    assert context_of("Ideally you know Airflow, but Python is required", "Airflow") == "preferred"
    assert context_of("Ideally you know Airflow, but Python is required", "Python") == "mandatory"


def test_unstructured_text_stays_unspecified():
    spans = contexts("We work with Snowflake and dbt every day.")
    assert {ctx for _, ctx in spans} == {"unspecified"}


def test_inherited_section_context_wins_when_no_marker():
    assert context_of("Experience with Terraform", "Terraform", inherited=seg.MANDATORY) == "mandatory"


def test_abbreviations_do_not_end_a_sentence():
    units = split_units("Experience with cloud tools (e.g. AWS, GCP) is required.")
    assert len(units) == 1
    assert units[0].context_at(units[0].text.index("AWS")) == "mandatory"


def test_list_items_and_indented_continuations():
    text = "Requirements:\n- 3+ years of Python\n  and SQL\n- Experience with Airflow\nWhat we offer\n- 30 days off"
    units = split_units(text)
    assert [u.section for u in units] == ["req", "req", "other"]
    assert units[0].text == "3+ years of Python and SQL"


def test_heading_without_blank_line_before_a_bullet_list():
    units = split_units("About the role\nWe are a fintech company.\nRequirements\n- SQL\n- Python")
    assert [u.section for u in units] == ["resp", "req", "req"]


def test_wrapped_prose_line_is_not_a_heading():
    text = ("About us\nWe are a consulting company and we need people\nwho care about the data platform\nand its users.\n"
            "Requirements\n- SQL")
    units = split_units(text)
    # the wrapped lines are separate units, but none of them is taken for a heading
    assert [u.section for u in units] == ["other", "other", "req"]


def test_known_limit_mixed_clause():
    # A trailing predicate reaches back to the previous marker, so the first tool
    # is over-labeled here. The hand-check measures how often this happens.
    assert context_of("Ideally you know Airflow, GCP is required", "Airflow") == "mandatory"

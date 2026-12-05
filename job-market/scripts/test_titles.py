from titles import classify

CASES = {
    "Senior Data Engineer": "core", "Software Engineer, Data Platform": "core", "ETL Developer": "core",
    "Data Engineering Manager": "adjacent", "Analytics Engineer": "adjacent", "Senior Software Engineer - Spark": "adjacent",
    "Data Analyst": "excluded", "Data Scientist": "excluded", "Frontend Engineer": "excluded",
}

def test_cases():
    for t, want in CASES.items():
        assert classify(t)[0] == want, t

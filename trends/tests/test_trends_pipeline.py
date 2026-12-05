"""Targeted local tests for the Data Engineering trends pipeline and committed artifacts."""
from __future__ import annotations

import gzip
import json
import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
TRENDS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import analyze_trends as at
import clean_and_dedup as cd
import regions
import roles
import taxonomy


class TestRoles(unittest.TestCase):
    def test_positive_de_roles(self) -> None:
        self.assertEqual(roles.role_of("Senior Data Engineer"), "data_engineer")
        self.assertEqual(roles.role_of("senior-data-engineer-remote"), "data_engineer")
        self.assertEqual(roles.role_of("Analytics Engineer"), "analytics_engineer")
        self.assertEqual(roles.role_of("Staff Data Platform Engineer"), "data_platform_engineer")
        self.assertEqual(roles.role_of("Cloud Data Architect"), "data_architect")
        self.assertEqual(roles.role_of("Business Intelligence Engineer"), "bi_etl_engineer")
        self.assertEqual(roles.role_of("ETL Developer"), "bi_etl_engineer")
        self.assertEqual(roles.role_of("Data Engineering Manager"), "data_engineering_manager")
        self.assertEqual(roles.role_of("Head of Data Engineering"), "data_engineering_manager")

    def test_negative_non_de_roles(self) -> None:
        self.assertIsNone(roles.role_of("Senior Software Engineer"))
        self.assertIsNone(roles.role_of("Data Scientist"))
        self.assertIsNone(roles.role_of("Data Analyst"))
        self.assertIsNone(roles.role_of("Machine Learning Engineer"))
        self.assertIsNone(roles.role_of("Data Center Engineer"))
        self.assertIsNone(roles.role_of("Data Entry Specialist"))

    def test_slug_of(self) -> None:
        self.assertEqual(
            roles.slug_of("https://builtin.com/job/senior-data-engineer/1234567?utm=x"),
            ("senior-data-engineer", "1234567"),
        )
        self.assertEqual(roles.slug_of("https://builtin.com/jobs"), ("", ""))


class TestRegions(unittest.TestCase):
    def test_iso3_and_cities(self) -> None:
        self.assertEqual(regions.resolve_regions(["London, GBR"]), ("UK", ["UK"]))
        self.assertEqual(regions.resolve_regions(["Berlin, DEU"]), ("DE", ["DE"]))
        self.assertEqual(regions.resolve_regions(["Amsterdam, NLD"]), ("EU", ["EU"]))
        self.assertEqual(regions.resolve_regions(["New York, NY, USA"]), ("US", ["US"]))
        self.assertEqual(regions.resolve_regions(["Remote"], remote=True), ("REMOTE", ["REMOTE"]))
        self.assertEqual(regions.cities_of(["New York, NY", "London, GBR", "Amsterdam, NLD"]), ["newyork", "london", "amsterdam"])


class TestTaxonomy(unittest.TestCase):
    def test_word_boundary_precision(self) -> None:
        terms = set(taxonomy.extract_terms("Data Engineer", "We use Python, SQL, dbt, Snowflake, Apache Iceberg, and Airflow on AWS."))
        for expected in ("python", "sql", "dbt", "snowflake", "iceberg", "airflow", "aws"):
            self.assertIn(expected, terms)
        self.assertNotIn("golang", terms)
        self.assertNotIn("java", terms)

    def test_no_false_positive_go_or_java(self) -> None:
        terms = set(taxonomy.extract_terms("Data Engineer", "Good communication skills and JavaScript experience."))
        self.assertNotIn("golang", terms)
        self.assertNotIn("java", terms)

    def test_ai_signals(self) -> None:
        terms = set(taxonomy.extract_terms("Data Engineer", "Build RAG pipelines for LLMs and agentic workflows using Claude Code."))
        for expected in ("ai_ml_any", "llm_genai", "rag_vector", "agentic_ai", "ai_dev_tools"):
            self.assertIn(expected, terms)


class TestCleanAndDedup(unittest.TestCase):
    def test_three_stage_dedup_and_placeholder_rejection(self) -> None:
        base_desc = "We are looking for a Senior Data Engineer with Python, SQL, Snowflake, dbt, Airflow, and AWS experience building reliable pipelines."
        raw = [
            {
                "job_id": "1",
                "title": "Senior Data Engineer",
                "company": "Acme",
                "locations": ["New York, NY"],
                "posted_date": "2026-01-10",
                "capture_timestamp": "20260120120000",
                "capture_month": "2026-01",
                "archive_source": "common_crawl",
                "crawl_id": "CC-MAIN-2026-04",
                "url": "https://builtin.com/job/senior-data-engineer/1",
                "description": base_desc,
            },
            # Stage 1 duplicate (same job_id, later capture)
            {
                "job_id": "1",
                "title": "Senior Data Engineer",
                "company": "Acme",
                "locations": ["New York, NY"],
                "posted_date": "2026-01-10",
                "capture_timestamp": "20260220120000",
                "capture_month": "2026-02",
                "archive_source": "common_crawl",
                "crawl_id": "CC-MAIN-2026-08",
                "url": "https://builtin.com/job/senior-data-engineer/1",
                "description": base_desc,
            },
            # Stage 3 repost (different job_id & desc, same company+title+location)
            {
                "job_id": "2",
                "title": "Senior Data Engineer",
                "company": "Acme",
                "locations": ["New York, NY"],
                "posted_date": "2026-03-01",
                "capture_timestamp": "20260315120000",
                "capture_month": "2026-03",
                "archive_source": "common_crawl",
                "crawl_id": "CC-MAIN-2026-12",
                "url": "https://builtin.com/job/senior-data-engineer/2",
                "description": base_desc + " Updated requirements for Q1 hiring cycle.",
            },
            # Placeholder description (rejected)
            {
                "job_id": "3",
                "title": "Data Engineer",
                "company": "Beta",
                "locations": ["London, GBR"],
                "posted_date": "2026-01-15",
                "capture_timestamp": "20260120120000",
                "capture_month": "2026-01",
                "archive_source": "common_crawl",
                "crawl_id": "CC-MAIN-2026-04",
                "url": "https://builtin.com/job/data-engineer/3",
                "description": "${desc}",
            },
            # Non-DE title (rejected)
            {
                "job_id": "4",
                "title": "Frontend Software Engineer",
                "company": "Gamma",
                "locations": ["Berlin, DEU"],
                "posted_date": "2026-01-15",
                "capture_timestamp": "20260120120000",
                "capture_month": "2026-01",
                "archive_source": "common_crawl",
                "crawl_id": "CC-MAIN-2026-04",
                "url": "https://builtin.com/job/frontend-engineer/4",
                "description": base_desc,
            },
        ]
        cleaned, audit = cd.clean_builtin_records(raw)
        self.assertEqual(len(cleaned), 1)
        self.assertEqual(cleaned[0]["job_id"], "1")
        self.assertEqual(cleaned[0]["capture_minus_posted_days"], 10)
        self.assertEqual(audit["dedup_stage1_job_id"], 1)
        self.assertEqual(audit["dedup_stage3_repost"], 1)
        self.assertEqual(audit["rejected_placeholder_or_short"], 1)
        self.assertEqual(audit["rejected_non_de_title"], 1)


class TestStatisticalGuardrails(unittest.TestCase):
    def test_suppresses_small_n_and_noise(self) -> None:
        # Small denominator -> insufficient_n
        small = at.evaluate_change(5, 10, 9, 10)
        self.assertFalse(small["passes_unadjusted_screen"])
        self.assertEqual(small["claim_status"], "insufficient_n")

        # Large denominator, tiny difference -> does_not_pass_screen
        noise = at.evaluate_change(50, 100, 52, 100)
        self.assertFalse(noise["passes_unadjusted_screen"])
        self.assertEqual(noise["claim_status"], "does_not_pass_screen")

        # Large denominator, large difference -> exploratory_increase
        sig = at.evaluate_change(20, 150, 65, 150)
        self.assertTrue(sig["passes_unadjusted_screen"])
        self.assertEqual(sig["claim_status"], "exploratory_increase")


class TestCommittedArtifacts(unittest.TestCase):
    def test_manifest_and_datasets_consistent(self) -> None:
        manifest_path = DATA_DIR / "manifest.json"
        if not manifest_path.exists():
            self.skipTest("manifest.json not generated yet")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

        bi_path = DATA_DIR / "builtin_archive_de_clean.jsonl.gz"
        hn_path = DATA_DIR / "hn_whoishiring_de_clean.jsonl.gz"
        self.assertTrue(bi_path.exists())
        self.assertTrue(hn_path.exists())

        with gzip.open(bi_path, "rt", encoding="utf-8") as fh:
            bi_rows = [json.loads(ln) for ln in fh if ln.strip()]
        with gzip.open(hn_path, "rt", encoding="utf-8") as fh:
            hn_rows = [json.loads(ln) for ln in fh if ln.strip()]

        self.assertEqual(len(bi_rows), manifest["providers"]["builtin_archive"]["audit"]["clean_out"])
        self.assertEqual(len(hn_rows), manifest["providers"]["hn_whoishiring"]["audit"]["clean_out"])

        # Separate provider labels and zero duplicate primary IDs
        self.assertTrue(all(r["provider"] == "builtin_archive" for r in bi_rows))
        self.assertTrue(all(r["provider"] == "hn_whoishiring" for r in hn_rows))
        self.assertEqual(len({r["job_id"] for r in bi_rows}), len(bi_rows))
        self.assertEqual(len({r["job_id"] for r in hn_rows}), len(hn_rows))

        # Required reports exist
        for name in [
            "README.md",
            "01-stack-and-skills-over-time.md",
            "02-role-mix-and-geography.md",
            "03-provenance-and-limits.md",
        ]:
            self.assertTrue((TRENDS_DIR / name).exists(), f"Missing {name}")


if __name__ == "__main__":
    unittest.main()

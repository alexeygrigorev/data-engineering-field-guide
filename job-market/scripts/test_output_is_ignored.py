"""Scrape output that is not for git lives only in gitignored folders.

An `git add -A` in the AI guide pushed 3,210 raw job pages and eval batches on 2026-12-18:
the `.gitignore` rule there was anchored at the repository root and did not match the real
folder, so every new page showed as untracked. Alexey (2026-12-19): «untracked files
shouldn't be pushed … use only gitignored folders». This test refuses both halves here.
"""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

RULE_DOC = "_internal/README.md"
RULE = "gitignored folders"

# Output a run creates and git never takes. A new output folder is added here first:
# the test then fails until `.gitignore` covers it.
NOT_FOR_GIT = (
    "job-market/data_raw/2026-12-25/1234567_Company_Title.yaml",
    "job-market/data_structured/2026-12-25/.cache/1234567.json",
    "job-market/data_structured/2026-12-25/run-ledger.jsonl",
    ".local/scratch/posting_sheet.csv",
)


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


def unignored_output():
    return [name for name in NOT_FOR_GIT if git("check-ignore", "-q", name).returncode != 0]


def tracked_ignored():
    """Tracked files that match an ignore rule: output pushed by mistake."""
    listed = git("ls-files", "-ci", "--exclude-standard", "-z")
    assert listed.returncode == 0, listed.stderr
    return [name for name in listed.stdout.split("\0") if name]


class OutputTest(unittest.TestCase):
    def test_readme_keeps_the_rule(self):
        self.assertIn(RULE, (ROOT / RULE_DOC).read_text(encoding="utf-8"), f"{RULE_DOC} lost the rule")

    def test_output_is_ignored(self):
        self.assertEqual(unignored_output(), [], "add these output files' folders to .gitignore")

    def test_no_output_is_tracked(self):
        self.assertEqual(tracked_ignored(), [], "output that .gitignore excludes is tracked; take it out of the commit")


if __name__ == "__main__":
    unittest.main()

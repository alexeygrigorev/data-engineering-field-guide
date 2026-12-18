"""The guide's instruction docs never ask for a robots.txt or Terms of Use check.

That wording stopped the Built In collection in the AI guide. Alexey (2026-12-17):
"we don't check robots". This test refuses it here.
"""
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# The docs that state the rule. Each one must keep it and stay tracked.
RULE_DOCS = ("_internal/collection.md", "_internal/README.md")
RULE = "we don't check robots"


def instruction_docs():
    """Every tracked agent file, command, technical note and the two READMEs a collection session reads."""
    listed = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True, check=True)
    return tuple(
        name for name in listed.stdout.splitlines()
        if name in RULE_DOCS or name in ("AGENTS.md", "CLAUDE.md", "README.md", "job-market/README.md")
        or (name.startswith(".claude/") and name.endswith(".md"))
        or name.endswith(("/AGENTS.md", "/CLAUDE.md"))
        or ("/_internal/" in f"/{name}" and name.endswith(".md"))
    )


DOCS = instruction_docs()

# A line that brings up a source's robots.txt, robots in the crawl sense, ToS or Terms of Use.
# A neutral sentence about them was read as a preflight that stops the collection, so any mention counts.
# The line carrying RULE is the rule itself and is skipped.
STOP_WORDING = (
    r"robots?\.txt",
    r"\brobots?\b.{0,80}(scrap|crawl|fetch|collect|access|spider|http)",
    r"(scrap|crawl|fetch|collect|access|spider|http).{0,80}\brobots?\b",
    r"\btos\b",
    r"terms? of (use|service)",
    r"robots?\W{0,12}(and|or|/)\W{0,6}(tos|terms)",
    r"robots.{0,60}(disallow|refus|prohibit|forbid|restrict|not permitted|suspend|circumvent)",
    r"(disallow|refus|prohibit|forbid|restrict|circumvent).{0,60}robots",
    r"permitted fetch",
    r"refuses collection",
)

# Sentences that stopped or could stop the Built In collection before the rule.
REMOVED = (
    "Built In's `robots.txt` disallows the `/jobs*?search=` pattern and its Community Terms of Use prohibit automated access.",
    "if the documented source refuses collection, stop and provide the exact evidence",
    "Check `robots.txt` before scraping.",
    "Confirm the site's Terms of Service allow automated collection.",
)


def stop_lines(text):
    kept = (line for line in text.splitlines() if RULE not in line)
    return [line for line in kept if any(re.search(pattern, line, re.I) for pattern in STOP_WORDING)]


class DocsTest(unittest.TestCase):
    def test_rule_docs_keep_the_rule(self):
        for name in RULE_DOCS:
            with self.subTest(doc=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                self.assertIn(RULE, text, f"{name} lost the rule")

    def test_every_rule_doc_is_tracked(self):
        self.assertEqual(sorted(set(RULE_DOCS) - set(DOCS)), [], "an instruction doc is gone or renamed")

    def test_docs_bring_up_no_robots_or_tos(self):
        for name in DOCS:
            with self.subTest(doc=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                self.assertEqual(stop_lines(text), [], f"{name} brings up a robots.txt or Terms of Use check")

    def test_removed_sentences_are_recognized(self):
        for sentence in REMOVED:
            with self.subTest(sentence=sentence[:40]):
                self.assertEqual(stop_lines(sentence), [sentence])

    def test_the_rule_line_itself_passes(self):
        rule = "No `robots.txt` or Terms of Use check comes before the collection or stops it (Alexey, 2026-12-17: «we don't check robots»)."
        self.assertEqual(stop_lines(rule), [])


if __name__ == "__main__":
    unittest.main()

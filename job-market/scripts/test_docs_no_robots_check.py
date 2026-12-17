"""The guide's instruction docs never ask for a robots.txt or Terms of Use check.

That wording stopped the Built In collection in the AI guide. Alexey (2026-12-17):
"we don't check robots". This test refuses it here.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ("README.md", "job-market/README.md") + tuple(
    sorted(f"_internal/{path.name}" for path in (ROOT / "_internal").glob("*.md"))
)
RULE = "we don't check robots"

# A line that treats a source's robots.txt or Terms of Use as a reason to check, stop or ask.
# The line carrying RULE is the rule itself and is skipped.
STOP_WORDING = (
    r"robots?\W{0,12}(and|or|/)\W{0,6}(tos|terms)",
    r"robots.{0,60}(disallow|refus|prohibit|forbid|restrict|not permitted|suspend|circumvent)",
    r"(disallow|refus|prohibit|forbid|restrict|circumvent).{0,60}robots",
    r"terms of use\W{0,80}(restrict|prohibit|forbid)\w*\W{0,60}(automated|scrap|crawl|collect|access)",
    r"permitted fetch",
    r"refuses collection",
)

# The sentence that stopped the Built In collection before the rule.
REMOVED = (
    "Built In's `robots.txt` disallows the `/jobs*?search=` pattern and its Community Terms of Use prohibit automated access.",
    "if the documented source refuses collection, stop and provide the exact evidence",
)


def stop_lines(text):
    kept = (line for line in text.splitlines() if RULE not in line)
    return [line for line in kept if any(re.search(pattern, line, re.I) for pattern in STOP_WORDING)]


class DocsTest(unittest.TestCase):
    def test_docs_carry_no_stop_wording(self):
        for name in DOCS:
            with self.subTest(doc=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                self.assertEqual(stop_lines(text), [], f"{name} asks for a robots.txt or Terms of Use check")

    def test_removed_sentences_are_recognized(self):
        for sentence in REMOVED:
            with self.subTest(sentence=sentence[:40]):
                self.assertEqual(stop_lines(sentence), [sentence])


if __name__ == "__main__":
    unittest.main()

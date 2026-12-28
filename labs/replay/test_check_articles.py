"""Regression tests for offline article checks. No product or network access."""

import subprocess
import unittest
from unittest.mock import patch

from check_articles import ROOT, check_target, evidence_section, normalized, numeric_signature


REPO = "https://github.com/Munsik/engineering-notes"
LAB = f"[Setup]({REPO}/tree/main/labs/replay)"
FILES = ["access1", "access2"]
RUNS = " ".join(
    f"[Run]({REPO}/blob/main/labs/replay/results/{name}.json)" for name in FILES
)
INTRO = f"{LAB}\n\n## Results\n2 and 4\n"


class ArticleLinks(unittest.TestCase):
    def test_current_and_archived_links_on_one_row(self):
        sha = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
        pinned = LAB.replace("/main/", f"/{sha}/")
        runs = RUNS.replace("/main/", f"/{sha}/")
        for setup in (LAB, pinned, f"{pinned} {LAB}", f"{LAB} {pinned}"):
            with self.subTest(setup=setup):
                text = INTRO + setup + " " + runs
                self.assertIn("2 and 4", evidence_section(text, FILES, "article"))

    def test_missing_or_ambiguous_evidence(self):
        row = f"{LAB} {RUNS}"
        for bad in (
            LAB,
            row.replace("access2", "access1"),
            row.replace("/tree/main/", "/tree/abcd/"),
            row.replace("/blob/main/", "/blob/latest/"),
            row.replace("/blob/main/", "/tree/main/"),
            row.replace(REPO, "https://example.org"),
            row + "\n" + row,
        ):
            with self.subTest(row=bad), self.assertRaises(AssertionError):
                evidence_section(INTRO + bad, FILES, "article")

    def test_changed_capture_bytes(self):
        with patch("subprocess.check_output", side_effect=[b"blob\n", b"changed"]):
            with self.assertRaises(AssertionError):
                check_target("blob", "1" * 40, "labs/replay/results/access1.json")

    def test_date_and_interval_are_still_compared(self):
        def numbers(text):
            return numeric_signature(normalized(text))

        ko = numbers("12월 18일 0.5초 3.079초")
        en = "December 18 every half second 3.079 seconds"
        self.assertEqual(ko, {"12": 1, "18": 1, "0.5": 1, "3.079": 1})
        self.assertEqual(ko, numbers(en))
        for old, new in (
            ("December", "November"),
            ("half second", "0.6 seconds"),
            ("3.079", "3.099"),
        ):
            self.assertNotEqual(ko, numbers(en.replace(old, new)))
        self.assertFalse(numbers(LAB.replace("/main/", "/" + "7" * 40 + "/")))


if __name__ == "__main__":
    unittest.main()

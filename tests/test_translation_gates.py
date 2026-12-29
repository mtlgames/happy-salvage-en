import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import check_reviews
import movies


class TestTranslationGates(unittest.TestCase):
    def test_open_or_stale_review_findings_fail(self):
        report = "#### Critical\n- 1:2 - a - b\n#### Important\n- exe:80AB - c\n#### Minor\n- 1:3 - d\n===FIXES===\n- 1:9 - x\n"
        self.assertEqual(check_reviews.findings(report), [("1:2", "Critical"), ("exe:80AB", "Important")])
        found = {("r1", "1:2"): {"severity": "Critical", "reviewed": "old"}}
        row = lambda disposition, reason="": {("r1", "1:2"): {"reviewed": "old", "disposition": disposition, "reason": reason}}
        check = lambda ledger, now: len(check_reviews.problems(found, ledger, {"1:2": now}))
        self.assertEqual(check({}, "new"), 1)
        self.assertEqual(check(row("fixed"), "new"), 0)
        self.assertEqual(check(row("fixed"), "old"), 1)
        self.assertEqual(check(row("kept"), "old"), 1)
        self.assertEqual(check(row("kept", "D11 softens it"), "old"), 0)
        self.assertEqual(check(row("kept", "D11 softens it"), "new"), 1)

    def test_wide_rows_hold_the_exact_shortfall(self):
        entries = batches.index()
        entry = entries["item:61"]
        self.assertEqual(batches.width_problems(entry, entry["en"]), [])
        self.assertIn("docs/wide.tsv", batches.width_problems(entry, "Fits")[0])  # a stale flag
        self.assertTrue(batches.width_problems(entries["item:3"], "A name far too long for its cell"))

    def test_subtitles_on_screen_together_must_not_overlap(self):
        a = {"key": "a", "frame": "10", "end": "20", "rect": "0,0,10,10"}
        self.assertEqual(movies.clashes([a, dict(a, key="b", frame="21", end="30")]), [])
        self.assertEqual(movies.clashes([a, dict(a, key="b", rect="0,10,10,10")]), [])
        self.assertEqual(len(movies.clashes([a, dict(a, key="b", frame="20", end="30")])), 1)


if __name__ == "__main__":
    unittest.main()

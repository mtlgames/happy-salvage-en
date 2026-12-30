import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import check_reviews
import movies
import story_review


class TestTranslationGates(unittest.TestCase):
    def test_open_or_stale_review_findings_fail(self):
        report = "#### Critical\n- 1:2 - a - b\n#### Important\n- exe:80AB - c\n#### Minor\n- 1:3 - d\n===FIXES===\n- 1:9 - x\n"
        self.assertEqual(check_reviews.findings(report), [("1:2", "Critical"), ("exe:80AB", "Important")])
        plain = "### Issues\n\n#### Critical\n\nNone in the 367 marked entries.\n\n#### Important\n\n6920:7 - a - b\n\n6920:15 - c 6920:16\n\n#### Minor\n\n6920:26 - d\n"
        self.assertEqual(check_reviews.findings(plain), [("6920:7", "Important"), ("6920:15", "Important")])
        for unread in ("Alma's plea is lost.", "* no id here", "None of the callbacks hold - see 6920:7"):
            self.assertRaises(ValueError, check_reviews.findings, plain.replace("6920:7 - a - b", unread))
        self.assertRaises(ValueError, check_reviews.findings, "#### Critical\nNone.\n")
        found = {("r1", "1:2"): {"severity": "Critical", "reviewed": "old"}}
        row = lambda disposition, reason="": {("r1", "1:2"): {"reviewed": "old", "disposition": disposition, "reason": reason}}
        check = lambda ledger, now: len(check_reviews.problems(found, ledger, {"1:2": now}))
        self.assertEqual(check({}, "new"), 1)
        self.assertEqual(check(row("fixed"), "new"), 0)
        self.assertEqual(check(row("fixed"), "old"), 1)
        self.assertEqual(check(row("kept"), "old"), 1)
        self.assertEqual(check(row("kept", "D11 softens it"), "old"), 0)
        self.assertEqual(check(row("kept", "D11 softens it"), "new"), 1)

    def test_chapters_mark_the_branches_of_a_choice(self):
        entries = [e for _, _, es in batches.docs() for e in es if e["_row"].get("source") == "15511.TXT"]
        paths = batches.branches(entries)
        self.assertEqual(paths["15511:9"], "-- SELECT_WINDOW\n")
        self.assertEqual(paths["15511:11"], "-- IF ($SELECT == 1) THEN\n")
        self.assertEqual(paths["15511:17"], "-- ENDIF\n-- IF ($SELECT == 2) THEN\n")

    def test_a_story_report_on_older_text_is_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            chapter = tmp / "01_a.txt"
            chapter.write_text("Let it slide", encoding="utf-8")
            report = tmp / "01_a.md"
            self.assertEqual(story_review.stale(tmp, tmp), [chapter])
            report.write_text(f"reviewed {hashlib.sha1(chapter.read_bytes()).hexdigest()}\n### Issues\n", encoding="utf-8")
            self.assertEqual(story_review.stale(tmp, tmp), [])
            chapter.write_text("Don't say anything", encoding="utf-8")
            self.assertEqual(story_review.stale(tmp, tmp), [chapter])

    def test_wide_rows_hold_the_exact_shortfall(self):
        entries = batches.index()
        entry = entries["item:61"]
        self.assertEqual(batches.width_problems(entry, entry["en"]), [])
        with mock.patch.dict(batches.WIDE, {"item:61": "20 bytes, room for 17"}):
            self.assertIn("docs/wide.tsv", batches.width_problems(entry, "Fits")[0])  # a stale flag
        self.assertTrue(batches.width_problems(entries["item:3"], "A name far too long for its cell"))

    def test_subtitles_on_screen_together_must_not_overlap(self):
        a = {"key": "a", "frame": "10", "end": "20", "rect": "0,0,10,10"}
        self.assertEqual(movies.clashes([a, dict(a, key="b", frame="21", end="30")]), [])
        self.assertEqual(movies.clashes([a, dict(a, key="b", rect="0,10,10,10")]), [])
        self.assertEqual(len(movies.clashes([a, dict(a, key="b", frame="20", end="30")])), 1)


if __name__ == "__main__":
    unittest.main()

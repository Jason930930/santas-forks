"""Offline: python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from santa import report, sleigh, story  # noqa: E402


def path(label, value, p, coal, dig=None, parent="same"):
    out = {"status": "ok", "fork": {"label": label}, "result": {"metric_value": value, "p_value": p}, "coal": coal, "compared_parent": parent}
    return {**out, "dig": {"paths": dig}} if dig else out


def ride(question, paths):
    return {"question": question, "paths": paths, "baseline": {"result": {"metric_name": "m", "metric_value": 0.24, "p_value": 0.004}}}


class Report(unittest.TestCase):
    def test_coal_and_a_dig_that_brings_it_back(self):
        r = report.build(ride("q?", [path("League", 0.1, 0.24, True, [path("Games", 0.25, 0.005, False, parent="changed")]), path("Position", 0.28, 0.002, False)]))
        self.assertIn("holds unless you choose “League”", r["bottom"])
        self.assertIn("Add “Games” to that, and it comes back", r["bottom"])
        self.assertIn(("Other chimneys", "1 🎁 · 1 🪨"), r["lines"])

    def test_all_gifts(self):
        self.assertIn("held down every chimney", report.build(ride("q?", [path("A", 0.2, 0.01, False)]))["bottom"])

    def test_chinese_question_gets_a_chinese_report(self):
        r = report.build(ride("學費越貴收入越高嗎？", [path("A", 0.1, 0.3, True)]))
        self.assertEqual(r["title"], "🎄 聖誕老公公的報告")
        self.assertIn("「A」", r["bottom"])

    def test_every_saved_demo(self):
        for r in sleigh.load_reports():
            self.assertTrue(report.build(r)["bottom"])


class Story(unittest.TestCase):
    def test_chapters_never_skip_a_number_or_show_an_empty_one(self):
        plain = {**ride("q?", [path("A", 0.2, 0.01, False)]), "checkpoint": "cp"}
        self.assertEqual(story.chapters(plain), ["wish", "first", "scout", "down", "route", "report"])
        alone = {**ride("q?", []), "checkpoint": None}
        self.assertEqual(story.chapters(alone), ["wish", "first", "scout", "report"])

    def test_coal_is_dug_before_gifts(self):
        kid = [path("K", 0.1, 0.2, True)]
        r = ride("q?", [path("Gift", 0.2, 0.01, False, kid), path("Coal", 0.1, 0.3, True, kid)])
        self.assertEqual([p["fork"]["label"] for p in story.digs(r)], ["Coal", "Gift"])
        self.assertIn("“Coal”", story.narrate(r, "dig", story.digs(r)[0]))

    def test_every_line_in_both_languages(self):
        self.assertEqual(set(story.WORDS["en"]), set(story.WORDS["zh"]))
        for r in sleigh.load_reports():
            for q in (r["question"], "學費越貴收入越高嗎？"):
                for c in story.chapters(r):
                    said = story.narrate({**r, "question": q}, c, story.digs(r)[0] if c == "dig" else None)
                    self.assertTrue(said and "{" not in said, said)

    def test_a_ride_saved_without_its_options_lists_what_ran(self):
        r = {**ride("q?", [{**path("A", 0.2, 0.01, False), "reason": "why"}])}
        found, full = story.options(r)
        self.assertEqual((len(found), full), (1, False))


if __name__ == "__main__":
    unittest.main()

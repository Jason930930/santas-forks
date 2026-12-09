"""Offline: python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from santa import report, sleigh  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()

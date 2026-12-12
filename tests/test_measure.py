"""Every chimney says which kind of number it reports, so a slope is never read as a correlation. Offline."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from santa import engine, sleigh  # noqa: E402
from santa import forks as fk  # noqa: E402


def res(v, p=0.01, kind=None, name="x"):
    r = {"metric_name": name, "metric_value": v, "p_value": p, "n": 10, "assumptions": []}
    if kind:
        r["metric_kind"] = kind
    return r


def fork(kind, **kw):
    return fk.Fork(f"{kind}1", kind, "z", "label", "why", **kw)


class Kind(unittest.TestCase):
    def test_saved_kind_wins(self):
        self.assertEqual(fk.kind_of(res(1, kind="slope", name="correlation")), "slope")

    def test_old_results_are_read_from_their_name(self):
        for name, kind in [("Pearson correlation coefficient", "correlation"), ("partial skin tone red cards corr", "partial_correlation"),
                           ("sentiment return spearman correlation", "rank_correlation"), ("Rank-biserial correlation (new vs old)", "rank_correlation"),
                           ("sentiment return regression slope", "slope"), ("Skin tone effect on red cards", "slope"),
                           ("Difference in mean accidents", "difference"), ("Motorbike vs van accident rate log-ratio", "log_ratio"),
                           ("讀書時數", None)]:
            self.assertEqual(fk.kind_of(res(1, name=name)), kind, name)

    def test_engine_accepts_a_known_kind_or_none(self):
        engine.check_result(b'{"metric_name": "r", "metric_value": 0.5, "p_value": 0.1, "n": 9, "assumptions": [], "metric_kind": "correlation"}')
        engine.check_result(b'{"metric_name": "r", "metric_value": 0.5, "p_value": 0.1, "n": 9, "assumptions": []}')  # scripts saved before
        with self.assertRaises(ValueError):
            engine.check_result(b'{"metric_name": "r", "metric_value": 0.5, "p_value": 0.1, "n": 9, "assumptions": [], "metric_kind": "vibes"}')


class Expected(unittest.TestCase):
    def test_a_control_turns_a_correlation_into_a_partial_one(self):
        self.assertEqual(fk.expected_kinds(fork("confounder"), "correlation"), {"partial_correlation"})
        self.assertEqual(fk.expected_kinds(fork("confounder"), "slope"), {"slope", "log_ratio"})  # a logistic coefficient is a log odds ratio

    def test_a_changed_method_may_change_the_kind(self):
        self.assertEqual(fk.expected_kinds(fork("test"), "correlation"), {"rank_correlation"})
        self.assertIn("log_ratio", fk.expected_kinds(fork("model"), "slope"))

    def test_data_changes_keep_the_kind(self):
        self.assertEqual(fk.expected_kinds(fork("outliers", prep="df = df"), "correlation"), {"correlation"})

    def test_nothing_is_expected_of_an_unknown_kind(self):
        self.assertIsNone(fk.expected_kinds(fork("confounder"), None))


class Compare(unittest.TestCase):
    def test_sizes_of_different_kinds_are_not_compared(self):
        # Without a test only the size tells answers apart, and 0.5 against 9 means nothing across kinds.
        self.assertEqual(fk.compare(res(0.5, None, "correlation"), res(9, None, "slope")), "same")
        self.assertEqual(fk.compare(res(0.5, None, "slope"), res(9, None, "slope")), "changed")


class Retry(unittest.TestCase):
    """A chimney that reports the wrong kind gets one more try, told what was wrong."""

    def ride(self, kinds):
        base = {"run_id": "r", "question": "q", "csv_key": "k", "code": "base", "result": res(0.5, kind="correlation")}
        asked = []

        def vary(llm, info, question, code, change, failed=None, kinds=None):
            asked.append(failed)
            return f"script{len(asked)}"

        runs = iter([(res(1.0, kind=k), None) for k in kinds])
        client = mock.Mock()
        client.read.return_value = b"png"
        with mock.patch.object(sleigh, "vary", vary), mock.patch.object(sleigh, "run_script", lambda *a, **k: next(runs)), \
                mock.patch.object(sleigh, "write_conclusion", lambda *a: "c"), mock.patch.object(sleigh, "save"):
            out = sleigh.run_path(fork("confounder", change="control for z"), client, None, base, "info", lambda *a: None)
        return out, asked

    def test_right_kind_first_time(self):
        out, asked = self.ride(["partial_correlation"])
        self.assertEqual((out["status"], len(asked)), ("ok", 1))

    def test_wrong_kind_is_retried_once_with_the_reason(self):
        out, asked = self.ride(["slope", "partial_correlation"])
        self.assertEqual(len(asked), 2)
        self.assertIn("partial_correlation", asked[1][1])
        self.assertEqual(fk.kind_of(out["result"]), "partial_correlation")

    def test_still_wrong_is_kept_and_marked(self):
        out, asked = self.ride(["slope", "slope"])
        self.assertEqual((out["status"], len(asked)), ("ok", 2))
        self.assertEqual(fk.kind_of(out["result"]), "slope")


class Shown(unittest.TestCase):
    def test_report_names_a_different_kind(self):
        from santa import report
        main = res(0.5, kind="correlation")
        self.assertNotIn("slope", report.number(res(2.0, kind="correlation"), main, "en"))
        self.assertIn("slope", report.number(res(2.0, kind="slope"), main, "en"))
        self.assertIn("斜率", report.number(res(2.0, kind="slope"), main, "zh"))

    def test_page_warns_only_when_kinds_differ(self):
        from santa import story
        w = story.WORDS["en"]
        self.assertIsNone(story.measure_note(w, res(0.5, kind="correlation"), res(0.4, name="Pearson r")))
        self.assertIn("slope", story.measure_note(w, res(0.5, kind="correlation"), res(2.0, kind="slope")))
        self.assertIsNone(story.measure_note(w, res(0.5, name="讀書時數"), res(2.0, kind="slope")))  # unknown: say nothing

    def test_correlations_share_a_scale(self):
        from santa import report
        self.assertIsNone(report.different_kind(res(0.5, kind="correlation"), res(0.4, kind="partial_correlation")))
        self.assertEqual(fk.compare(res(0.5, None, "correlation"), res(0.1, None, "rank_correlation")), "changed")

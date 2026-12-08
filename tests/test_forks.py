"""Offline: python -m unittest discover tests"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import pandas as pd  # noqa: E402

from santa import forks as fk  # noqa: E402

CODE = "df['x']; df['y']"


def res(v, p=0.01):
    return {"metric_value": v, "p_value": p, "n": 10}


def apply(fork, df):
    with tempfile.TemporaryDirectory() as d:
        src, dst, script = Path(d, "a.csv"), Path(d, "b.csv"), Path(d, "prep.py")
        df.to_csv(src, index=False)
        script.write_text(fk.prep_script(fork), "utf-8")
        subprocess.run([sys.executable, str(script)], check=True,
                       env={**os.environ, "SRC_CSV": str(src), "CSV_PATH": str(dst)})
        return pd.read_csv(dst)


class Detect(unittest.TestCase):
    def kinds(self, df, code=CODE):
        return sorted(f.kind for f in fk.detect(df, code))

    def test_clean_data_has_no_forks(self):
        self.assertEqual(self.kinds(pd.DataFrame({"x": range(1, 21), "y": range(1, 21)})), [])

    def test_outlier_is_dropped(self):
        df = pd.DataFrame({"x": [*range(1, 20), 500], "y": range(1, 21)})
        fork = next(f for f in fk.detect(df, CODE) if f.kind == "outliers")
        self.assertEqual(apply(fork, df)["x"].tolist(), list(range(1, 20)))

    def test_outlier_path_keeps_missing_rows(self):
        df = pd.DataFrame({"x": [*range(1, 20), 500, None], "y": range(1, 22)})
        fork = next(f for f in fk.detect(df, CODE) if f.kind == "outliers")
        self.assertEqual(len(apply(fork, df)), 20)

    def test_missing_is_imputed(self):
        df = pd.DataFrame({"x": [None, None, *range(3, 21)], "y": range(1, 21)})
        fork = next(f for f in fk.detect(df, CODE) if f.kind == "impute")
        out = apply(fork, df)
        self.assertEqual(out["x"].isna().sum(), 0)
        self.assertEqual(out["x"][0], df["x"].median())

    def test_awkward_column_names(self):
        col = "it's \"x\""
        df = pd.DataFrame({col: [*range(1, 20), 500]})
        fork = fk.Fork("outliers1", "outliers", col, "", "", f"df = df[df[{col!r}] < 100]")
        self.assertEqual(len(apply(fork, df)), 19)

    def test_unused_columns_only_matter_as_confounders(self):
        df = pd.DataFrame({"x": range(1, 21), "y": range(1, 21), "g": ["a", "b"] * 10, "z": [11, 2, 19, 8, 15, 4, 17, 6, 13, 500, 1, 12, 9, 20, 3, 16, 5, 18, 7, 14]})
        self.assertEqual(self.kinds(df), ["confounder"])

    def test_related_unused_number_is_a_confounder(self):
        df = pd.DataFrame({"x": range(1, 21), "y": range(1, 21), "z": range(20, 0, -1)})
        self.assertEqual(self.kinds(df), ["confounder"])


class Choose(unittest.TestCase):
    forks = [fk.Fork(f"f{i}", "log", "x", "", f"why{i}") for i in range(5)]

    class LLM:
        def __init__(self, text):
            self.text = text

        def complete(self, _):
            return self.text

    def test_uses_the_pick_and_ignores_unknown_ids(self):
        got = fk.choose(self.LLM('ok [{"id":"f4","reason":"r"},{"id":"nope","reason":"r"}]'), "q", self.forks)
        self.assertEqual([f.id for f, _ in got], ["f4", "f0", "f1"])
        self.assertEqual(got[0][1], "r")

    def test_falls_back_on_nonsense(self):
        got = fk.choose(self.LLM("sorry"), "q", self.forks)
        self.assertEqual([f.id for f, _ in got], ["f0", "f1", "f2"])

    def test_every_kind_gets_a_turn(self):
        forks = [fk.Fork(f"{k}{i}", k, "x", "l", "w") for k, i in [("outliers", 1), ("confounder", 1), ("confounder", 2), ("log", 1)]]
        got = fk.choose(self.LLM('[{"id":"confounder2","reason":"r"},{"id":"confounder1","reason":"r"}]'), "q", forks)
        self.assertEqual([f.id for f, _ in got], ["confounder2", "outliers1", "log1"])


class RatingScale(unittest.TestCase):
    def test_end_of_a_scale_is_not_an_outlier(self):
        import pandas as pd

        df = pd.DataFrame({"a": [i % 9 / 20 for i in range(95)] + [0.75] * 5})
        self.assertEqual(fk.detect(df, '"a"'), [])
        df = pd.DataFrame({"a": [i % 9 / 20 for i in range(95)] + [-999] * 5})
        self.assertEqual([f.kind for f in fk.detect(df, '"a"')], ["outliers"])


class Score(unittest.TestCase):
    def test_compare(self):
        for base, other, want in [
            (res(1), res(5), "same"),
            (res(1), res(-1), "reversed"),
            (res(1), res(-1, 0.5), "changed"),
            (res(-1, 0.2), res(1, 0.6), "same"),  # neither shows anything
            (res(-1, 0.2), res(1), "changed"),
            (res(100, None), res(110, None), "same"),
            (res(100, None), res(150, None), "changed"),
        ]:
            self.assertEqual(fk.compare(base, other), want, (base, other))

    def test_two_of_three(self):
        self.assertEqual(fk.score(res(1), [res(2), res(-1)]), {"agree": 2, "total": 3, "percent": 67})

    def test_nothing_to_compare_is_not_100_percent(self):
        self.assertIsNone(fk.score(res(1), [])["percent"])


if __name__ == "__main__":
    unittest.main()

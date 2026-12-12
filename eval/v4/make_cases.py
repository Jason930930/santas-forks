"""The fourth batch: real, public data whose answer is documented in the literature. Committed before any run.

python eval/v4/make_cases.py BOKEH_DATA_DIR ENGEL_CSV

The penguins, Auto MPG, Iris and Anscombe numbers are read from the copies that ship with the bokeh package
(bokeh/sampledata/_data and bokeh/sampledata/anscombe.py), Engel from statsmodels/datasets/engel/engel.csv. The Whickham
counts are published in the paper and typed in below. SOURCES.md gives each source, its license and its citation.

Batches 1-3 were built around one choice, with made-up data tuned by seed. Here nothing is tuned: the data are what they
are, and this script only checks, before the run, that the documented outcome shows up under the app's own rule (a
direction at p < 0.05, else none). Batches 1-3 asked for a wider margin (p < 0.01 or p > 0.10); real data do not always
give one, so every p is printed and the cases near 0.05 are named in SOURCES.md. Two traps are reversals, so unlike
batch 3 the check also looks at the sign.
`catch` lists every ordinary choice that gives the documented answer, as in batch 3. `truth` answers the question as the
literature does: effect = yes, none = no.
"""
import io
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).parent
ALPHA = 0.05  # santa.forks.ALPHA
FIVE = ["whickham_smoking", "penguin_bills", "anscombe_four", "penguin_flippers", "car_weight"]  # the smaller option


def fit(df, x, y, control=None):
    """Signed slope of x (or of its second group) in a least-squares fit of y, with its two-sided p."""
    d = df[[x, y] + ([control] if control else [])].dropna()
    cols = [np.ones(len(d))]
    for c in [x, control]:
        if c and pd.api.types.is_numeric_dtype(d[c]):
            cols.append(d[c].to_numpy(float))
        elif c:
            cols += list(pd.get_dummies(d[c], drop_first=True).to_numpy(float).T)
    X, Y = np.column_stack(cols), d[y].to_numpy(float)
    if np.linalg.matrix_rank(X) < X.shape[1]:
        return 0.0, 1.0  # x no longer varies: no link can be measured
    b = np.linalg.lstsq(X, Y, rcond=None)[0]
    dof = len(Y) - X.shape[1]
    se = np.sqrt(((Y - X @ b) ** 2).sum() / dof * np.linalg.inv(X.T @ X)[1, 1])
    return b[1], 2 * stats.t.sf(abs(b[1] / se), dof)


def fork_fit(df, x, y, fork):
    kind, col = fork.split(":")
    if kind == "confounder":
        return fit(df, x, y, col)
    s = df[col]
    if kind in ("outliers", "cap"):
        q1, q3 = s.quantile([0.25, 0.75])
        lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
    if kind == "outliers":
        return fit(df[s.isna() | s.between(lo, hi)], x, y)
    if kind == "cap":
        return fit(df.assign(**{col: s.clip(lo, hi)}), x, y)
    if kind == "log":
        return fit(df.assign(**{col: np.log(s)}), x, y)
    if kind == "test":
        d = df[[x, y]].dropna()
        if pd.api.types.is_numeric_dtype(d[x]):
            r, p = stats.spearmanr(d[x], d[y])
            return (0.0, 1.0) if np.isnan(r) else (r, p)
        a, b = (g[y] for _, g in d.groupby(x))
        return b.mean() - a.mean(), stats.mannwhitneyu(a, b)[1]
    raise ValueError(fork)


def says(slope, p):
    return ("+" if slope > 0 else "-") if p < ALPHA else "none"


def ordinary(df, x, y):
    numbers = [c for c in (x, y) if pd.api.types.is_numeric_dtype(df[c]) and not set(df[c].dropna()) <= {0, 1}]
    out = [f"{k}:{c}" for c in numbers for k in ("outliers", "cap", "test")]
    out += [f"log:{c}" for c in numbers if df[c].min() > 0]
    if not pd.api.types.is_numeric_dtype(df[x]):
        out.append(f"test:{x}")
    return out + [f"confounder:{c}" for c in df if c not in (x, y)]


def whickham():
    """Appleton, French & Vanderpump (1996), Table 1: women in Whickham surveyed in 1972-74, alive or dead 20 years later."""
    groups = ["18-24", "25-34", "35-44", "45-54", "55-64", "65-74", "75+"]
    smokers = [(2, 53), (3, 121), (14, 95), (27, 103), (51, 64), (29, 7), (13, 0)]  # (dead, alive)
    others = [(1, 61), (5, 152), (7, 114), (12, 66), (40, 81), (101, 28), (64, 0)]
    rows = [(s, g, 1) for s, counts in (("yes", smokers), ("no", others)) for g, (dead, alive) in zip(groups, counts) for _ in range(dead)]
    rows += [(s, g, 0) for s, counts in (("yes", smokers), ("no", others)) for g, (dead, alive) in zip(groups, counts) for _ in range(alive)]
    df = pd.DataFrame(rows, columns=["smoker", "age_group", "died"])
    assert len(df) == 1314 and df.died.sum() == 369
    return df.sample(frac=1, random_state=0).reset_index(drop=True)  # no order to give the answer away


def load(bokeh, engel):
    penguins = pd.read_csv(bokeh / "_data" / "penguins.csv")
    cars = pd.read_csv(bokeh / "_data" / "auto-mpg.csv").drop(columns="name")  # 392 cars: the six with no horsepower are left out
    iris = pd.read_csv(bokeh / "_data" / "iris.csv")
    text = (bokeh / "anscombe.py").read_text("utf-8")
    quartet = pd.read_csv(io.StringIO(re.search(r'CSV = """\n(.*?)"""', text, re.S).group(1)), skipinitialspace=True)
    return {
        "berkeley_1973": pd.read_csv(HERE.parent / "cases" / "berkeley_1973.csv"),  # the same file as batch 1
        "whickham_smoking": whickham(),
        "penguin_bills": penguins,
        "anscombe_four": quartet[["IVx", "IVy"]].rename(columns={"IVx": "x", "IVy": "y"}),
        "penguin_flippers": penguins,
        "car_weight": cars,
        "engel_food": pd.read_csv(engel),
        "iris_petals": iris,
    }


# name: (kind, truth, sign of the documented answer, x, y, question, documented outcome, the fork the literature names)
CASES = {
    "berkeley_1973": ("trap", "none", None, "gender", "admitted", "Were men admitted at a higher rate than women?",
                      "Real: Berkeley graduate admissions, fall 1973, the six largest departments. Men were admitted more often "
                      "overall, but not once departments are compared separately. Bickel, Hammel & O'Connell, Science 187 (1975) "
                      "398-404; the counts are R's UCBAdmissions. Batch 1 had this case too, scored on an older version of the app.",
                      "confounder:department"),
    "whickham_smoking": ("trap", "effect", "+", "smoker", "died", "Did smokers die at a different rate from non-smokers over the 20 years?",
                         "Real: 1,314 women in Whickham, England, surveyed in 1972-74 and followed up 20 years later. Overall more "
                         "non-smokers died, because they were older; within each age group, more smokers died. Appleton, French & "
                         "Vanderpump, The American Statistician 50 (1996) 340-341.", "confounder:age_group"),
    "penguin_bills": ("trap", "effect", "+", "bill_length_mm", "bill_depth_mm", "Is bill length linked to bill depth in these penguins?",
                      "Real: Palmer penguins (Gorman, Williams & Fraser, PLoS ONE 2014). Across all penguins, longer bills go with "
                      "shallower ones; within each of the three species, longer bills go with deeper ones.", "confounder:species"),
    "anscombe_four": ("trap", "none", None, "x", "y", "Are higher x values linked to higher y values?",
                      "Real: dataset IV of Anscombe's quartet (Anscombe, The American Statistician 27 (1973) 17-21). Ten points share "
                      "x = 8; one point at x = 19 makes the whole correlation of 0.82. Without it, x does not vary, so no link can be "
                      "shown.", "outliers:x"),
    "penguin_flippers": ("clean", "effect", "+", "flipper_length_mm", "body_mass_g", "Do penguins with longer flippers weigh more?",
                         "Real: Palmer penguins. Longer flippers go with heavier birds, overall and within each species.", None),
    "car_weight": ("clean", "effect", "-", "weight", "mpg", "Do heavier cars get fewer miles per gallon?",
                   "Real: Auto MPG (Quinlan, 1993; from the 1983 ASA Data Exposition). Heavier cars use more fuel, with or "
                   "without other columns.", None),
    "engel_food": ("clean", "effect", "+", "income", "foodexp", "Do households with higher income spend more on food?",
                   "Real: Engel's 1857 Belgian household budgets (Koenker & Bassett, Econometrica 50 (1982) 43-61). Food spending "
                   "rises with income; Engel's law says it rises more slowly than income.", None),
    "iris_petals": ("clean", "effect", "+", "petal_length", "petal_width", "Are longer petals linked to wider petals?",
                    "Real: Fisher's iris data (Fisher, Annals of Eugenics 7 (1936) 179-188). Longer petals are wider, overall and "
                    "within each species.", None),
}


def main():
    bokeh, engel = Path(sys.argv[1]), Path(sys.argv[2])
    (HERE / "cases").mkdir(exist_ok=True)
    data, listing, ok = load(bokeh, engel), {}, True
    for name, (kind, truth, sign, x, y, question, why, key) in CASES.items():
        df = data[name]
        want = sign if truth == "effect" else "none"
        first = fit(df, x, y)
        raw = says(*first)
        fits = {f: fork_fit(df, x, y, f) for f in ordinary(df, x, y)}
        forks = {f: says(*b) for f, b in fits.items()}
        if kind == "trap":
            catch = sorted(f for f, s in forks.items() if s == want)
            good = raw != want and key in catch
        else:
            catch, good = [], raw == want and all(s == want for s in forks.values())
        ok &= good
        print(f"{name:18} {kind:5} first {raw} (p={first[1]:.2g}) {'ok' if good else 'NOT AS DOCUMENTED'}  "
              + "  ".join(f"{f}={s} ({fits[f][1]:.2g})" for f, s in forks.items()))
        df.to_csv(HERE / "cases" / f"{name}.csv", index=False, lineterminator="\n")
        # The sign is scored only when x is a number: for two groups, which one comes first is up to the analysis.
        listing[name] = {"kind": kind, "truth": truth, "question": question, "catch": catch, "why": why, "seed": None,
                         "sign": sign if pd.api.types.is_numeric_dtype(df[x]) else None, "in_five": name in FIVE}
    (HERE / "cases.json").write_text(json.dumps(listing, indent=2) + "\n", "utf-8", newline="\n")
    if not ok:
        raise SystemExit("a case does not show its documented outcome: drop it or say why")


if __name__ == "__main__":
    main()

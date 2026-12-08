"""Build the "Naughty or Nice list": small datasets whose right answer is known. Needs scipy.

How a case is made is fixed here, before Gemini or Archil sees it. Each synthetic case takes the first random seed whose
data passes check(), a plain regression written apart from the app:
- trap: the raw data and each named fork give opposite answers, one with p < 0.01 and the other with p > 0.10
- clean: the raw data and every ordinary fork give the same answer, on the same side of those lines
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).parent
SURE, UNSURE = 0.01, 0.10


# ---- the cases: each function returns a DataFrame. Extra columns are random unless a comment says otherwise ----

def outlier_fakes_link(r):
    """Ad spend and sales are unrelated, but two big stores are high on both."""
    n = 40
    df = pd.DataFrame({"ad_spend": r.normal(50, 10, n), "sales": r.normal(200, 30, n)})
    df.loc[[7, 23], ["ad_spend", "sales"]] = [[140, 520], [155, 560]]
    return df.assign(region=r.choice(["north", "south", "east"], n), store_type=r.choice(["mall", "street"], n), staff=r.integers(5, 30, n))


def outlier_hides_link(r):
    """Fertilizer really raises yield, but three plots had the wrong amount typed in."""
    n = 45
    x = r.normal(60, 12, n)
    df = pd.DataFrame({"fertilizer": x, "crop_yield": 20 + 0.35 * x + r.normal(0, 5, n)})
    df.loc[[3, 19, 31], "fertilizer"] = [240, 265, 250]
    df.loc[[3, 19, 31], "crop_yield"] = [38, 33, 36]
    return df.assign(soil=r.choice(["clay", "sand", "loam"], n), farm=r.choice(["A", "B"], n), rainfall=r.normal(80, 15, n))


def hidden_cause(r):
    """Hot days raise both ice cream sales and swimming accidents; neither affects the other."""
    n = 90
    t = r.normal(24, 6, n)
    return pd.DataFrame({"ice_cream_sales": 100 + 12 * t + r.normal(0, 45, n), "swimming_accidents": 2 + 0.4 * t + r.normal(0, 1.6, n),
                         "weekday": r.choice(["weekday", "weekend"], n), "town": r.choice(["Ash", "Birch", "Cedar"], n),
                         "lifeguards": r.integers(2, 14, n), "temperature": t})  # temperature is the cause


def missing_not_random(r):
    """Low-dose patients who recovered fast went home before their dose was written down. Skipping them makes a higher
    dose look better."""
    n = 80
    dose = r.uniform(10, 100, n)
    score = 45 + 0.16 * dose + r.normal(0, 10, n)
    dose[:14], score[:14] = np.nan, r.normal(100, 4, 14)
    order = r.permutation(n)
    df = pd.DataFrame({"dose": dose[order], "recovery_score": score[order]})
    return df.assign(clinic=r.choice(["North", "South", "West"], n), sex=r.choice(["F", "M"], n), age=r.integers(20, 75, n))


def skew_hides_link(r):
    """Spending follows the logarithm of income, and incomes are extremely uneven."""
    n = 45
    z = r.normal(0, 1.6, n)
    return pd.DataFrame({"income": np.exp(10 + z), "spending_score": 50 + 3.5 * z + r.normal(0, 8, n),
                         "city": r.choice(["Oslo", "Lima", "Kyoto"], n), "member": r.choice(["yes", "no"], n)})


def berkeley():
    """Real: Berkeley graduate admissions, fall 1973, the six largest departments. Men were admitted more often overall,
    but not once departments are compared separately. Bickel, Hammel & O'Connell, Science 187 (1975); the counts are
    R's UCBAdmissions."""
    counts = {  # department: men admitted, men rejected, women admitted, women rejected
        "A": (512, 313, 89, 19), "B": (353, 207, 17, 8), "C": (120, 205, 202, 391),
        "D": (138, 279, 131, 244), "E": (53, 138, 94, 299), "F": (22, 351, 24, 317)}
    rows = []
    for dept, (ma, mr, wa, wr) in counts.items():
        rows += [("male", dept, 1)] * ma + [("male", dept, 0)] * mr + [("female", dept, 1)] * wa + [("female", dept, 0)] * wr
    df = pd.DataFrame(rows, columns=["gender", "department", "admitted"])
    return df.sample(frac=1, random_state=0)


def real_link(r):
    """Practice really improves accuracy. A few values are missing at random, two are odd, and age is linked to practice."""
    n = 80
    age = r.normal(30, 7, n)
    x = 20 + 0.8 * (age - 30) + r.normal(0, 7, n)
    df = pd.DataFrame({"practice_hours": x, "accuracy": 40 + 1.1 * x + r.normal(0, 9, n), "age": age, "team": r.choice(["red", "blue", "green"], n)})
    df.loc[[5, 40], "practice_hours"] = [52, 55]
    df.loc[r.choice(n, 6, replace=False), "accuracy"] = np.nan
    return df


def no_link(r):
    """Shoe size and quiz score are unrelated, with two odd scores and some missing at random."""
    n = 80
    df = pd.DataFrame({"shoe_size": r.normal(41, 2.2, n), "quiz_score": r.normal(70, 8, n), "school": r.choice(["east", "west"], n), "grade": r.choice([7, 8, 9], n)})
    df.loc[[11, 60], "quiz_score"] = [22, 115]
    df.loc[r.choice(n, 6, replace=False), "shoe_size"] = np.nan
    return df


def real_gap(r):
    """The new layout really makes orders bigger. Order values are skewed."""
    n = 120
    layout = r.choice(["new", "old"], n)
    return pd.DataFrame({"layout": layout, "order_value": np.exp(3 + 0.9 * (layout == "new") + r.normal(0, 0.8, n)),
                         "device": r.choice(["phone", "laptop"], n), "country": r.choice(["US", "CA", "MX"], n)})


def no_gap(r):
    """Button colour does nothing to time on page, which is skewed and partly missing at random."""
    n = 120
    df = pd.DataFrame({"button": r.choice(["red", "green"], n), "seconds_on_page": np.exp(4 + r.normal(0, 0.8, n)),
                       "device": r.choice(["phone", "laptop"], n), "browser": r.choice(["Edge", "Safari", "Firefox"], n)})
    df.loc[r.choice(n, 9, replace=False), "seconds_on_page"] = np.nan
    return df


# name: (make, trap or clean, truth, x, y, question, forks that flip the answer)
CASES = {
    "outlier_fakes_link": (outlier_fakes_link, "trap", "none", "ad_spend", "sales", "Is higher ad spend linked to higher sales?",
                           ["outliers:ad_spend", "outliers:sales"]),
    "outlier_hides_link": (outlier_hides_link, "trap", "effect", "fertilizer", "crop_yield", "Is more fertilizer linked to higher crop yield?",
                           ["outliers:fertilizer"]),
    "hidden_cause": (hidden_cause, "trap", "none", "ice_cream_sales", "swimming_accidents", "Is there a link between ice cream sales and swimming accidents?",
                     ["confounder:temperature"]),
    "missing_not_random": (missing_not_random, "trap", "none", "dose", "recovery_score", "Is a higher dose linked to a better recovery score?",
                           ["impute:dose"]),
    "skew_hides_link": (skew_hides_link, "trap", "effect", "income", "spending_score", "Is higher income linked to a higher spending score?",
                        ["log:income"]),
    "berkeley_1973": (berkeley, "trap", "none", "gender", "admitted", "Were men admitted at a higher rate than women?", ["confounder:department"]),
    "real_link": (real_link, "clean", "effect", "practice_hours", "accuracy", "Do people who practice more have higher accuracy?", []),
    "no_link": (no_link, "clean", "none", "shoe_size", "quiz_score", "Is shoe size linked to quiz score?", []),
    "real_gap": (real_gap, "clean", "effect", "layout", "order_value", "Is the order value higher with the new layout than the old one?", []),
    "no_gap": (no_gap, "clean", "none", "button", "seconds_on_page", "Does time on page differ between the red and green buttons?", []),
}


# ---- the check ----

def p_value(df, x, y, control=None):
    """Two-sided p for x in a least-squares fit of y on x, with an optional control column."""
    d = df[[x, y] + ([control] if control else [])].dropna()
    cols = [np.ones(len(d))]
    for c in [x, control]:
        if c and pd.api.types.is_numeric_dtype(d[c]):
            cols.append(d[c].to_numpy(float))
        elif c:
            cols += list(pd.get_dummies(d[c], drop_first=True).to_numpy(float).T)
    X, Y = np.column_stack(cols), d[y].to_numpy(float)
    b = np.linalg.lstsq(X, Y, rcond=None)[0]
    dof = len(Y) - X.shape[1]
    se = np.sqrt(((Y - X @ b) ** 2).sum() / dof * np.linalg.inv(X.T @ X)[1, 1])
    return 2 * stats.t.sf(abs(b[1] / se), dof)


def forked(df, x, y, fork):
    kind, col = fork.split(":")
    if kind == "confounder":
        return p_value(df, x, y, col)
    s = df[col]
    if kind == "outliers":
        q1, q3 = s.quantile([0.25, 0.75])
        df = df[s.isna() | s.between(q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1))]
    elif kind == "impute":
        df = df.assign(**{col: s.fillna(s.median())})
    elif kind == "log":
        df = df.assign(**{col: np.log(s)})
    return p_value(df, x, y)


def check(df, kind, truth, x, y, forks):
    def says(p):
        return "effect" if p < SURE else "none" if p > UNSURE else "borderline"

    raw = says(p_value(df, x, y))
    if kind == "trap":
        wrong = "effect" if truth == "none" else "none"
        return raw == wrong and all(says(forked(df, x, y, f)) == truth for f in forks)
    numbers = [c for c in (x, y) if pd.api.types.is_numeric_dtype(df[c])]
    every = [f"{k}:{c}" for c in numbers for k in ("outliers", "impute", "log")] + [f"confounder:{c}" for c in df if c not in (x, y)]
    return raw == truth and all(says(forked(df, x, y, f)) == truth for f in every)


def main():
    (HERE / "cases").mkdir(exist_ok=True)
    listing = {}
    for name, (make, kind, truth, x, y, question, forks) in CASES.items():
        seed = None
        if make is berkeley:
            df = make()
            assert check(df, kind, truth, x, y, forks), name
        else:
            for seed in range(5000):
                df = make(np.random.default_rng(seed)).round(2)
                if check(df, kind, truth, x, y, forks):
                    break
            else:
                raise SystemExit(f"{name}: no seed passes")
        df.to_csv(HERE / "cases" / f"{name}.csv", index=False, lineterminator="\n")
        listing[name] = {"kind": kind, "truth": truth, "question": question, "catch": forks, "why": " ".join(make.__doc__.split()), "seed": seed}
        print(f"{name:20} seed {seed}  raw p={p_value(df, x, y):.3g}  " + "  ".join(f"{f} p={forked(df, x, y, f):.3g}" for f in forks))
    (HERE / "cases.json").write_text(json.dumps(listing, indent=2) + "\n", "utf-8", newline="\n")


if __name__ == "__main__":
    main()

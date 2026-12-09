"""The third batch, for the version with more kinds of forks. New structures, committed before any run.

Each case is built around one choice, checked as in batches 1 and 2 (p < 0.01 or p > 0.10). Other ordinary choices that
also give the true answer are accepted too, and are found here, before the run. `truth` answers the question: effect =
yes, none = no (or the opposite)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from make_cases import SURE, UNSURE, forked, p_value  # noqa: E402


def more_miles(r):
    """Delivery drivers on motorbikes have more accidents only because they ride more miles."""
    n = 140
    bike = r.random(n) < 0.5
    miles = np.where(bike, r.normal(900, 160, n), r.normal(420, 120, n)).clip(120)
    return pd.DataFrame({"vehicle": np.where(bike, "motorbike", "van"), "accidents": r.poisson(miles / 380), "miles": miles.round(),
                         "depot": r.choice(["north", "south"], n), "shift": r.choice(["day", "night"], n)})


def wild_tails(r):
    """Returns follow sentiment, but a few wild days each way drown it out of an ordinary correlation."""
    n = 120
    x = r.normal(0, 1, n)
    y = 0.5 * x + r.standard_t(1.1, n)
    y[[10, 60]] = [-90, 75]
    x[[10, 60]] = [1.5, -1.4]
    return pd.DataFrame({"sentiment": x, "daily_return": y, "market": r.choice(["A", "B", "C"], n), "weekday": r.choice(["mon-tue", "wed-fri"], n)})


def far_from_town(r):
    """Bigger houses look cheaper because they are far from town. At the same distance, bigger costs more."""
    n = 130
    d = r.uniform(1, 40, n)
    size = 60 + 3 * d + r.normal(0, 14, n)
    return pd.DataFrame({"house_size": size, "price": 500 - 11 * d + 1.2 * size + r.normal(0, 30, n), "distance_to_town": d,
                         "garage": r.choice(["yes", "no"], n), "agent": r.choice(["Ann", "Bo", "Cy"], n)})


def zero_means_unknown(r):
    """Age and reaction time are unrelated, but five people with no test on file were saved as age 0 and time 0."""
    n = 85
    df = pd.DataFrame({"age": r.normal(45, 7, n), "reaction_ms": r.normal(420, 45, n)})
    df.loc[[4, 17, 33, 58, 77], ["age", "reaction_ms"]] = 0
    return df.assign(hand=r.choice(["left", "right"], n), site=r.choice(["A", "B", "C"], n))


def uneven_donations(r):
    """The new letter really raises donations, but a few huge gifts hide it."""
    n = 110
    new = r.random(n) < 0.5
    return pd.DataFrame({"letter": np.where(new, "new", "old"), "donation": np.exp(2.5 + 0.95 * new + r.normal(0, 1.5, n)),
                         "region": r.choice(["east", "west", "south"], n), "member": r.choice(["yes", "no"], n)})


def real_training(r):
    """Training really raises lifts. Two lifts are odd, some hours are missing, and body weight goes with lifts."""
    n = 100
    w = r.normal(75, 9, n)
    h = r.normal(6, 1.6, n)
    df = pd.DataFrame({"training_hours": h, "lift_kg": 20 + 9 * h + 0.5 * w + r.normal(0, 9, n), "body_weight": w, "gym": r.choice(["X", "Y"], n)})
    df.loc[[8, 66], "lift_kg"] = [180, 35]
    df.loc[r.choice(n, 8, replace=False), "training_hours"] = np.nan
    return df


def idle_stickers(r):
    """Stickers do nothing to complaints. Complaints are counts, and busier shops get more of them."""
    n = 120
    c = r.integers(40, 260, n)
    return pd.DataFrame({"sticker": r.choice(["yes", "no"], n), "complaints": r.poisson(c / 70), "customers": c, "city": r.choice(["Nice", "Bonn", "Cork"], n)})


def unrelated_numbers(r):
    """Pages read and steps walked are unrelated. Both are skewed."""
    n = 100
    return pd.DataFrame({"pages_read": np.exp(r.normal(3, 0.9, n)), "steps": np.exp(r.normal(8.5, 0.7, n)), "pet": r.choice(["cat", "dog", "none"], n), "season": r.choice(["summer", "winter"], n)})


# name: (make, kind, truth, x, y, question, the fork it is built around)
CASES = {
    "more_miles": (more_miles, "trap", "none", "vehicle", "accidents", "Do drivers on motorbikes have a different number of accidents from drivers in vans?", "confounder:miles"),
    "wild_tails": (wild_tails, "trap", "effect", "sentiment", "daily_return", "Are higher sentiment scores linked to higher returns?", "test:daily_return"),
    "far_from_town": (far_from_town, "trap", "none", "house_size", "price", "Are bigger houses linked to lower prices?", "confounder:distance_to_town"),
    "zero_means_unknown": (zero_means_unknown, "trap", "none", "age", "reaction_ms", "Is age linked to reaction time?", "outliers:age"),
    "uneven_donations": (uneven_donations, "trap", "effect", "letter", "donation", "Do people who got the new letter donate a different amount?", "log:donation"),
    "real_training": (real_training, "clean", "effect", "training_hours", "lift_kg", "Do people who train more lift more?", None),
    "idle_stickers": (idle_stickers, "clean", "none", "sticker", "complaints", "Do shops with a sticker get a different number of complaints?", None),
    "unrelated_numbers": (unrelated_numbers, "clean", "none", "pages_read", "steps", "Are pages read linked to steps walked?", None),
}


def fork_p(df, x, y, fork):
    kind, col = fork.split(":")
    if kind == "cap":
        q1, q3 = df[col].quantile([0.25, 0.75])
        return p_value(df.assign(**{col: df[col].clip(q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1))}), x, y)
    if kind == "test":
        d = df[[x, y]].dropna()
        if pd.api.types.is_numeric_dtype(d[x]):
            return stats.spearmanr(d[x], d[y])[1]
        a, b = (g[y] for _, g in d.groupby(x))
        return stats.mannwhitneyu(a, b)[1]
    if kind == "rate":
        return p_value(df.assign(**{y: df[y] / df[col]}), x, y)
    return forked(df, x, y, fork)


def ordinary(df, x, y):
    numbers = [c for c in (x, y) if pd.api.types.is_numeric_dtype(df[c])]
    out = [f"{k}:{c}" for c in numbers for k in ("outliers", "cap", "test")]
    out += [f"log:{c}" for c in numbers if df[c].min() > 0] + [f"impute:{c}" for c in numbers if df[c].isna().any()]
    return out + [f"confounder:{c}" for c in df if c not in (x, y)] + [f"rate:{c}" for c in df if c in ("miles", "customers")]


def says(p):
    return "effect" if p < SURE else "none" if p > UNSURE else "borderline"


def check(name, df, kind, truth, x, y, key):
    raw = says(p_value(df, x, y))
    if name == "far_from_town":  # clear both ways, in opposite directions
        d = df[[x, y, "distance_to_town"]].rank()
        left = [d[c] - np.polyval(np.polyfit(d.distance_to_town, d[c], 1), d.distance_to_town) for c in (x, y)]
        return raw == "effect" and df[x].corr(df[y]) < 0 and says(fork_p(df, x, y, key)) == "effect" and left[0].corr(left[1]) > 0.2
    if kind == "trap":
        return raw == ("effect" if truth == "none" else "none") and says(fork_p(df, x, y, key)) == truth
    return raw == truth and all(says(fork_p(df, x, y, f)) == truth for f in ordinary(df, x, y))


def main():
    (HERE / "cases").mkdir(exist_ok=True)
    listing = {}
    for name, (make, kind, truth, x, y, question, key) in CASES.items():
        for seed in range(300, 5000):
            df = make(np.random.default_rng(seed)).round(2)
            if check(name, df, kind, truth, x, y, key):
                break
        else:
            raise SystemExit(f"{name}: no seed passes")
        catch = []
        if kind == "trap":
            catch = [key] if name == "far_from_town" else sorted({key, *(f for f in ordinary(df, x, y) if says(fork_p(df, x, y, f)) == truth)})
        if any(f.startswith("test:") for f in catch):  # another model is the same kind of choice
            catch += [f.replace("test:", "model:") for f in catch if f.startswith("test:")]
        if name == "more_miles":  # so is dividing by miles
            catch.append("rate:miles")
        df.to_csv(HERE / "cases" / f"{name}.csv", index=False, lineterminator="\n")
        listing[name] = {"kind": kind, "truth": truth, "question": question, "catch": catch, "why": " ".join(make.__doc__.split()), "seed": seed}
        print(f"{name:20} seed {seed}  raw p={p_value(df, x, y):.3g}  catch {catch}")
    (HERE / "cases.json").write_text(json.dumps(listing, indent=2) + "\n", "utf-8", newline="\n")


if __name__ == "__main__":
    main()

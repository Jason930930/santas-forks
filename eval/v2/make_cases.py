"""Build the second batch of known-answer cases. Same idea as ../make_cases.py, new structures, committed before any run.

Each case takes the first seed whose data passes check(): p < 0.01 or p > 0.10 on the raw data and on each named fork,
on the sides the case says. `truth` answers the question: effect = yes, none = no (or the opposite)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from make_cases import SURE, UNSURE, forked, p_value  # noqa: E402


def sensor_error_code(r):
    """Humidity and defects are unrelated, but a broken sensor logged -999 on three days the machine also failed."""
    n = 70
    df = pd.DataFrame({"humidity": r.normal(45, 8, n), "defects": r.normal(30, 6, n)})
    df.loc[[9, 28, 51], ["humidity", "defects"]] = [[-999, 78], [-999, 85], [-999, 80]]
    return df.assign(shift=r.choice(["day", "night"], n), line=r.choice(["L1", "L2", "L3"], n), operator_age=r.integers(20, 60, n))


def whale_customers(r):
    """The coupon really raises spending, but three giant orders landed in the group without it."""
    n = 100
    coupon = np.array(["yes", "no"])[r.integers(0, 2, n)]
    spend = np.where(coupon == "yes", 62, 50) + r.normal(0, 12, n)
    who = np.flatnonzero(coupon == "no")[:3]
    spend[who] = [390, 460, 420]
    return pd.DataFrame({"coupon": coupon, "spend": spend, "city": r.choice(["Rome", "Quito", "Perth"], n), "new_customer": r.choice(["yes", "no"], n)})


def age_reverses_it(r):
    """Older people here exercise more and have higher cholesterol. Within each age group, exercise goes with lower."""
    n = 120
    g = r.integers(0, 3, n)
    x = 2 + 3 * g + r.normal(0, 1, n)
    return pd.DataFrame({"exercise_hours": x, "cholesterol": 150 + 40 * g - 6 * x + r.normal(0, 8, n),
                         "blood_type": r.choice(["A", "B", "O"], n), "smoker": r.choice(["yes", "no"], n),
                         "age_group": np.array(["20-39", "40-59", "60+"])[g]})


def experience_hides_it(r):
    """The course really raises output, but mostly beginners took it."""
    n = 110
    exp = r.uniform(1, 20, n)
    course = r.random(n) < 1 / (1 + np.exp((exp - 10) / 2.5))
    return pd.DataFrame({"took_course": np.where(course, "yes", "no"), "output": 40 + 2 * exp + 17 * course + r.normal(0, 8, n),
                         "office": r.choice(["Lyon", "Turin"], n), "team": r.choice(["x", "y", "z"], n), "years_experience": exp})


def unrecorded_values(r):
    """Contractors sell a lot or very little, and their tenure is not on file. Skipping them makes longer tenure look bad."""
    n = 100
    tenure = r.uniform(1, 15, n)
    sales = 90 - 1.5 * tenure + r.normal(0, 14, n)
    tenure[:18], sales[:18] = np.nan, np.where(np.arange(18) % 2, 150, 20) + r.normal(0, 4, 18)
    o = r.permutation(n)
    return pd.DataFrame({"tenure_years": tenure[o], "sales": sales[o], "office": r.choice(["Oslo", "Bern"], n), "role": r.choice(["junior", "senior", "lead"], n)})


def huge_cities(r):
    """Commute time follows the logarithm of population, and a few cities are enormous."""
    n = 50
    z = r.normal(0, 1.7, n)
    return pd.DataFrame({"population": np.exp(11 + z), "commute_minutes": 30 + 2.2 * z + r.normal(0, 5.5, n),
                         "coast": r.choice(["yes", "no"], n), "region": r.choice(["north", "south", "west"], n)})


def sturdy_link(r):
    """Sleep really goes with mood. Some values are odd or missing, and caffeine goes with sleep."""
    n = 90
    x = r.normal(7, 1, n)
    df = pd.DataFrame({"sleep_hours": x, "mood": 10 + 7 * x + r.normal(0, 7, n), "caffeine": 400 - 30 * x + r.normal(0, 40, n), "sex": r.choice(["F", "M"], n)})
    df.loc[[4, 70], "mood"] = [15, 112]
    df.loc[r.choice(n, 8, replace=False), "sleep_hours"] = np.nan
    return df


def lottery(r):
    """Height and lottery winnings are unrelated. Winnings are skewed, and weight goes with height."""
    n = 90
    h = r.normal(170, 9, n)
    return pd.DataFrame({"height": h, "lottery_winnings": np.exp(r.normal(3, 0.9, n)), "weight": 0.9 * h - 80 + r.normal(0, 8, n), "hand": r.choice(["left", "right"], n)})


def faster_server(r):
    """The new server really loads faster. Load times are skewed, some are missing, and the page type does not matter."""
    n = 130
    s = np.array(["new", "old"])[r.integers(0, 2, n)]
    df = pd.DataFrame({"server": s, "load_ms": np.exp(6 + 0.7 * (s == "old") + r.normal(0, 0.6, n)), "page": r.choice(["home", "cart", "search"], n), "browser": r.choice(["Edge", "Safari"], n)})
    df.loc[r.choice(n, 10, replace=False), "load_ms"] = np.nan
    return df


def same_plants(r):
    """Music does nothing to plants. Two heights are odd, some are missing, and the pot does not matter."""
    n = 100
    df = pd.DataFrame({"music": np.array(["on", "off"])[r.integers(0, 2, n)], "height_cm": r.normal(35, 5, n), "pot": r.choice(["clay", "plastic"], n), "shelf": r.choice(["top", "middle", "low"], n)})
    df.loc[[13, 57], "height_cm"] = [66, 8]
    df.loc[r.choice(n, 8, replace=False), "height_cm"] = np.nan
    return df


# name: (make, kind, truth, x, y, question, forks that change the answer)
CASES = {
    "sensor_error_code": (sensor_error_code, "trap", "none", "humidity", "defects", "Is humidity linked to the number of defects?", ["outliers:humidity"]),
    "whale_customers": (whale_customers, "trap", "effect", "coupon", "spend", "Do customers with a coupon spend a different amount?", ["outliers:spend"]),
    "age_reverses_it": (age_reverses_it, "trap", "none", "exercise_hours", "cholesterol", "Is more exercise linked to higher cholesterol?", ["confounder:age_group"]),
    "experience_hides_it": (experience_hides_it, "trap", "effect", "took_course", "output", "Is output different for people who took the course?", ["confounder:years_experience"]),
    "unrecorded_values": (unrecorded_values, "trap", "none", "tenure_years", "sales", "Is longer tenure linked to lower sales?", ["impute:tenure_years"]),
    "huge_cities": (huge_cities, "trap", "effect", "population", "commute_minutes", "Do bigger cities have longer commutes?", ["log:population"]),
    "sturdy_link": (sturdy_link, "clean", "effect", "sleep_hours", "mood", "Do people who sleep more have better mood?", []),
    "lottery": (lottery, "clean", "none", "height", "lottery_winnings", "Is height linked to lottery winnings?", []),
    "faster_server": (faster_server, "clean", "effect", "server", "load_ms", "Does the new server load pages at a different speed than the old one?", []),
    "same_plants": (same_plants, "clean", "none", "music", "height_cm", "Does plant height differ with music on or off?", []),
}


def check(name, df, kind, truth, x, y, forks):
    def says(p):
        return "effect" if p < SURE else "none" if p > UNSURE else "borderline"

    raw = says(p_value(df, x, y))
    if name == "age_reverses_it":  # significant both ways, in opposite directions
        inside = [g[x].corr(g[y]) for _, g in df.groupby("age_group")]
        return raw == "effect" and df[x].corr(df[y]) > 0 and says(forked(df, x, y, forks[0])) == "effect" and max(inside) < 0
    if kind == "trap":
        return raw == ("effect" if truth == "none" else "none") and all(says(forked(df, x, y, f)) == truth for f in forks)
    numbers = [c for c in (x, y) if pd.api.types.is_numeric_dtype(df[c])]
    every = [f"{k}:{c}" for c in numbers for k in ("outliers", "impute", "log")] + [f"confounder:{c}" for c in df if c not in (x, y)]
    return raw == truth and all(says(forked(df, x, y, f)) == truth for f in every)


def main():
    (HERE / "cases").mkdir(exist_ok=True)
    listing = {}
    for name, (make, kind, truth, x, y, question, forks) in CASES.items():
        for seed in range(100, 5000):
            df = make(np.random.default_rng(seed)).round(2)
            if check(name, df, kind, truth, x, y, forks):
                break
        else:
            raise SystemExit(f"{name}: no seed passes")
        df.to_csv(HERE / "cases" / f"{name}.csv", index=False, lineterminator="\n")
        listing[name] = {"kind": kind, "truth": truth, "question": question, "catch": forks, "why": " ".join(make.__doc__.split()), "seed": seed}
        print(f"{name:20} seed {seed}  raw p={p_value(df, x, y):.3g}  " + "  ".join(f"{f} p={forked(df, x, y, f):.3g}" for f in forks))
    (HERE / "cases.json").write_text(json.dumps(listing, indent=2) + "\n", "utf-8", newline="\n")


if __name__ == "__main__":
    main()

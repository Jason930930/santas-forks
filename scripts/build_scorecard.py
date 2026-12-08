"""Build data/college_scorecard_demo.csv from the US Department of Education's College Scorecard.

Which colleges are kept was fixed before any result was seen: open, main campus, mostly bachelor's degrees."""
import io
import sys
import zipfile
from pathlib import Path

import httpx
import pandas as pd

URL = "https://ed-public-download.scorecard.network/downloads/Most-Recent-Cohorts-Institution_11022026.zip"
OUT = Path(__file__).resolve().parent.parent / "data/college_scorecard_demo.csv"
RENAME = {"INSTNM": "college", "STABBR": "state", "CONTROL": "ownership", "COSTT4_A": "annual_cost",
          "MD_EARN_WNE_P10": "median_earnings", "ADM_RATE": "admission_rate", "UGDS": "undergraduates"}

local = Path(sys.argv[1]) if len(sys.argv) > 1 else None  # an already downloaded zip
if local and local.exists():
    raw = local.read_bytes()
else:
    raw = httpx.get(URL, timeout=300, follow_redirects=True).raise_for_status().content
    if local:
        local.write_bytes(raw)
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    name = max((i for i in z.infolist() if i.filename.lower().endswith(".csv")), key=lambda i: i.file_size)
    with z.open(name) as f:
        df = pd.read_csv(f, usecols=[*RENAME, "MAIN", "PREDDEG", "CURROPER"], low_memory=False,
                         na_values=["PrivacySuppressed", "PS"])
print(name.filename, len(df), "institutions")
df = df[(df.CURROPER == 1) & (df.MAIN == 1) & (df.PREDDEG == 3)][list(RENAME)].rename(columns=RENAME)
df["ownership"] = df["ownership"].map({1: "public", 2: "private nonprofit", 3: "for-profit"})
df["selectivity"] = pd.cut(df.admission_rate, [0, .25, .5, .75, 1], labels=["under 25%", "25-50%", "50-75%", "over 75%"],
                           include_lowest=True).astype(object).fillna("not reported")
df = df[df[["annual_cost", "median_earnings"]].notna().any(axis=1)]
df.sort_values("college").to_csv(OUT, index=False)
print(OUT.name, len(df), "rows")
print(df.describe().round(2).to_string())
print("missing share\n", df.isna().mean().round(3).to_string())
print(df.ownership.value_counts().to_string(), "\n", df.selectivity.value_counts().to_string())

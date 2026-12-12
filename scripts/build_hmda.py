"""Build data/hmda_sample.csv from public HMDA data (CFPB / FFIEC HMDA Data Browser, https://ffiec.cfpb.gov/data-browser/).

python scripts/build_hmda.py [path to the downloaded CSV]

Oregon, 2025: home purchase applications that were approved (originated) or denied, first lien only. The public HMDA
file is already modified by the CFPB to protect applicants' privacy. We also leave out census tract, race, ethnicity,
sex and age, keep the 10 lenders with the most applications by their public LEI code and group the rest as "other".
A fixed-seed sample of 20,000 applications keeps the file small."""
import sys
from pathlib import Path

import httpx
import pandas as pd

URL = "https://ffiec.cfpb.gov/v2/data-browser-api/view/csv?states=OR&years=2025&actions_taken=1,3&loan_purposes=1"
OUT = Path(__file__).resolve().parent.parent / "data" / "hmda_sample.csv"
ROWS, SEED = 20_000, 2026
LOAN_TYPES = {1: "conventional", 2: "FHA", 3: "VA", 4: "USDA"}
OCCUPANCY = {1: "primary home", 2: "second home", 3: "investment"}
DTI = {"<20%": 15, "20%-<30%": 25, "30%-<36%": 33, "50%-60%": 55, ">60%": 65}  # HMDA gives ranges outside 36-49; we use their middles

local = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if local and local.exists():
    source = local
else:
    source = local or Path("hmda_or_2025.csv")
    source.write_bytes(httpx.get(URL, timeout=600, follow_redirects=True).raise_for_status().content)
df = pd.read_csv(source, low_memory=False)
df = df[(df.lien_status == 1) & df.action_taken.isin([1, 3]) & (df.loan_purpose == 1)]
print(len(df), "first-lien home purchase applications")
top = df.lei.value_counts().index[:10]
dti = df.debt_to_income_ratio.astype(str).map(lambda v: DTI.get(v, pd.to_numeric(v, errors="coerce")))
out = pd.DataFrame({
    "income": df.income,  # thousands of dollars a year, as reported
    "denied": (df.action_taken == 3).astype(int),
    "debt_to_income": dti,
    "loan_amount": df.loan_amount,
    "loan_to_value": pd.to_numeric(df.loan_to_value_ratio, errors="coerce"),  # "Exempt" becomes empty
    "property_value": pd.to_numeric(df.property_value, errors="coerce"),
    "loan_type": df.loan_type.map(LOAN_TYPES),
    "occupancy": df.occupancy_type.map(OCCUPANCY),
    "lender": df.lei.where(df.lei.isin(top), "other"),
    "county": df.county_code.astype("Int64").astype(str),
})
out = out.sample(n=ROWS, random_state=SEED).sort_index().reset_index(drop=True)
OUT.parent.mkdir(exist_ok=True)
out.to_csv(OUT, index=False)
print(f"{OUT.name}: {len(out)} rows, {len(out.columns)} columns, {out.denied.mean():.1%} denied")

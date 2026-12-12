"""Build data/sba_7a_sample.csv from the SBA's 7(a) FOIA loan data (US public domain, https://data.sba.gov/dataset/7a-504-foia).

python scripts/build_sba.py [path to the downloaded CSV]

Kept: loans approved in FY2010-FY2019 that have a final outcome, paid in full or charged off. Loans still being repaid,
cancelled or exempt are left out, so later years hold more short loans. Left out: every name, street, city, ZIP code
and franchise, for borrowers and banks alike. A fixed-seed sample of 20,000 loans keeps the file small."""
import sys
from pathlib import Path

import httpx
import pandas as pd

URL = "https://data.sba.gov/sites/default/files/uploaded_resources/FOIA_7a_FY2010_FY2019_asof_260930.csv"
OUT = Path(__file__).resolve().parent.parent / "data" / "sba_7a_sample.csv"
ROWS, SEED = 20_000, 2026
USE = ["BorrState", "GrossApproval", "SBAGuaranteedApproval", "ApprovalFY", "ProcessingMethod", "InitialInterestRate",
       "FixedorVariableInterestInd", "TermInMonths", "NaicsCode", "BusinessType", "BusinessAge", "LoanStatus", "RevolverStatus",
       "JobsSupported"]
PROGRAMS = {"SBA Express Program": "express", "Patriot Express Loans": "express", "Community Express": "express",
            "Preferred Lenders Program": "preferred lender", "7a General": "standard"}  # anything else: other
AGES = {"Startup, Loan Funds will Open Business": "startup", "New, Less than 1 Year old": "under 2 years",
        "New Business or 2 years or less": "under 2 years", "Less than 3 years old but at least 2": "2 to 5 years",
        "Less than 4 years old but at least 3": "2 to 5 years", "Less than 5 years old but at least 4": "2 to 5 years",
        "Existing or more than 2 years old": "over 2 years", "Existing, 5 or more years": "5 years or more",
        "Change of Ownership": "change of ownership"}  # anything else: unknown

local = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if local and local.exists():
    source = local
else:
    source = local or Path("FOIA_7a_FY2010_FY2019.csv")
    with httpx.stream("GET", URL, timeout=900, follow_redirects=True) as r, source.open("wb") as f:
        for chunk in r.raise_for_status().iter_bytes():
            f.write(chunk)
df = pd.read_csv(source, usecols=USE, dtype=str)
df = df[df.LoanStatus.str.strip().isin(["P I F", "CHGOFF"])]
print(len(df), "loans with a final outcome")
num = {c: pd.to_numeric(df[c], errors="coerce") for c in ("GrossApproval", "SBAGuaranteedApproval", "InitialInterestRate", "TermInMonths", "JobsSupported")}
out = pd.DataFrame({
    "interest_rate": num["InitialInterestRate"],
    "charged_off": (df.LoanStatus.str.strip() == "CHGOFF").astype(int),
    "term_months": num["TermInMonths"],
    "loan_amount": num["GrossApproval"],
    "sba_share": (num["SBAGuaranteedApproval"] / num["GrossApproval"]).round(2),
    "fixed_rate": df.FixedorVariableInterestInd.map({"F": 1, "V": 0}),
    "revolver": df.RevolverStatus.map({"Y": 1, "N": 0}),
    "program": df.ProcessingMethod.map(PROGRAMS).fillna("other"),
    "business_type": df.BusinessType.str.lower(),
    "business_age": df.BusinessAge.map(AGES).fillna("unknown"),
    "sector": df.NaicsCode.str[:2],  # NAICS sector, such as 72 for food and lodging
    "state": df.BorrState,
    "approval_year": pd.to_numeric(df.ApprovalFY, errors="coerce"),
    "jobs": num["JobsSupported"],
})
out = out.sample(n=ROWS, random_state=SEED).sort_index().reset_index(drop=True)
OUT.parent.mkdir(exist_ok=True)
out.to_csv(OUT, index=False)
print(f"{OUT.name}: {len(out)} rows, {len(out.columns)} columns, {out.charged_off.mean():.1%} charged off")

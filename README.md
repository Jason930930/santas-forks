# Santa's Forks

AI analysis conclusions can flip with small choices like dropping outliers; Santa's Forks runs every path and scores how robust the conclusion is.

![Four chimneys side by side: one choice changes the answer](docs/screenshot.png)

## What it found in real data

1,713 US colleges that mainly award bachelor's degrees, asked two questions:

**Do graduates of private nonprofit colleges earn more than graduates of public colleges?** One lump of coal.

| Chimney | Private minus public, per year | p | Colleges |
|---|---|---|---|
| Main: the data as it came | +$1,586 | 0.062 | 1,575 |
| Fill in missing earnings | +$1,384 | 0.092 | 1,651 |
| Control for selectivity | -$286 | 0.74 | 1,575 |
| **Control for annual cost** 🪨 | **-$17,603** | < 0.001 | 1,507 |

Overall there is no clear gap. Among colleges that cost the same, private graduates earn much less. Which of these answers your question is worth a look before you quote either.

**Do graduates of more expensive colleges earn more?** Four of four chimneys say yes (correlations from 0.42 to 0.66). This shows a link, not that cost causes earnings.

The first question was picked for the demo because its answer changes. The chimneys themselves came from the rules and the AI model.

Data: [College Scorecard](https://collegescorecard.ed.gov/data/), US Department of Education, updated November 2, 2026. `scripts/build_scorecard.py` rebuilds the file. Earnings are the median ten years after entry, for students who received federal aid.

## Run

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env   # only if you have no .env yet; then fill in the keys
.venv\Scripts\streamlit run app.py
```

The saved demo ride opens without any keys. New rides need them.

Checks:

```powershell
.venv\Scripts\python scripts\smoke_test.py
.venv\Scripts\python scripts\run_forks.py
.venv\Scripts\python -m unittest discover tests
```

Without `GEMINI_API_KEY`, the smoke test uses a scripted stand-in for the LLM and still runs everything on Archil.

Note: on Gemini's free tier, Google may use what you send (column names and the first rows of the CSV) to improve its products. Use public or anonymous data.

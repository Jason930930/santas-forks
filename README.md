# Santa's Forks

AI analysis conclusions can flip with small choices like dropping outliers; Santa's Forks runs every path and scores how robust the conclusion is.

![Four chimneys side by side: one choice changes the answer](docs/screenshot.png)

The data in the screenshot is made up.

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

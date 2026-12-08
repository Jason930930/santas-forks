# Santa's Forks 🎅

**An AI data analyst makes small choices for you, like whether to drop outliers, and one of them can change the answer. Santa's Forks tries each choice and shows you which ones matter.**

Built for the Archil Holiday Hackathon.

![Santa flies over four chimneys. Three gifts and one lump of coal come out of the fireplaces.](docs/chimneys.gif)

Santa is the analyst, and each choice is a chimney:

- 🎁 **Gift:** this path reaches the same answer as the main one.
- 🪨 **Coal:** this path changes the answer. Check it before you trust either.

[Full screenshot](docs/screenshot.png)

## What it found in real data

We asked two questions about 1,713 US colleges that mainly award bachelor's degrees.

### Do graduates of more expensive colleges earn more? 🎁🎁🎁🎁

| Chimney | Correlation of cost and earnings | p | Colleges |
|---|---|---|---|
| Main: the data as it came | +0.55 | < 0.001 | 1,547 |
| Control for ownership (public or private) | +0.66 | < 0.001 | 1,547 |
| Control for admission rate | +0.44 | < 0.001 | 1,401 |
| Control for selectivity | +0.42 | < 0.001 | 1,547 |

Every path says yes. That is a link, not proof that cost causes earnings. Admission rate and selectivity measure nearly the same thing, so treat those two as one check.

### Do private nonprofit graduates earn more than public ones? 🎁🎁🎁🪨

| Chimney | Private minus public, per year | p | Colleges |
|---|---|---|---|
| Main: the data as it came | +$1,586 | 0.062 | 1,575 |
| Fill in missing earnings | +$1,384 | 0.092 | 1,651 |
| Control for selectivity | -$286 | 0.74 | 1,575 |
| **Control for annual cost** 🪨 | **-$17,603** | < 0.001 | 1,507 |

Compared directly, there is no clear gap. Compared at the same annual cost, private graduates earn much less. Both are fair questions, and a single AI answer would have shown you only one.

We found the second question by exploring the data for one whose answer changes. The data was not adjusted to produce it, and Gemini picked the chimneys.

## Does it work?

We tested it on ten small datasets whose answer is known. Six are traps, where one choice flips the answer. Four are clean, where no ordinary choice should.

**It caught 4 of 6 traps, with 0 false alarms in 4 clean cases.**

| Trap | Main answer | Coal on the right chimney? |
|---|---|---|
| Berkeley admissions, 1973 (real): the gap goes away within departments | wrong | 🪨 caught |
| A hidden cause: hot days raise ice cream sales and accidents | wrong | 🪨 caught |
| Missing values that are not random | wrong | 🪨 caught |
| Skewed incomes hide a link | wrong | 🪨 caught |
| Two outliers fake a link | wrong | missed |
| Typing errors hide a link | wrong | missed |

The rules found the risky choice in all six traps. In both misses, Gemini did not pick it as one of its three chimneys. In the app you can tick it yourself.

The main answer is wrong in every trap because we built or chose them that way. The main path uses the data as it came, so this does not compare us with an AI that checks its own work. It is one run on a small set. Nine datasets are made up by us, who also wrote the rules.

We committed the cases and scoring rules before the first run, and kept the first finished run of each. [Every result](eval/results.md) · [How the cases are made](eval/make_cases.py)

## How it works

1. **Main chimney.** Gemini reads the column names and first rows, and writes a pandas script. It runs on Archil. If it crashes, Gemini sees the error and tries again, up to twice.
2. **Find the forks.** Rules look for outliers, missing values, heavy skew and possible confounders in the columns that matter.
3. **Pick the chimneys.** Gemini suggests up to three and says why. You can change the selection.
4. **Branch.** One checkpoint, then one Archil branch per chimney. Most chimneys run the same script on changed data, so the choice is the only difference. Controlling for a column needs an edited script.
5. **Compare.** A path agrees if it has the same direction and the same significance (p < 0.05) as the main one. If there is no test, the number must be within 20%. Otherwise it is coal.

Conclusions are written after the numbers are in. In an early test, Gemini wrote "significant positive correlation" into its script before running it, and the result was -0.43.

## How it uses Archil

| Feature | Use |
|---|---|
| Checkpoint | Freezes the data and packages at the fork |
| Branches | One per chimney, so paths cannot overwrite each other |
| Serverless `exec` | Runs the AI's code in Archil's sandbox, not on your computer |
| Disk | Keeps each path's script, data, result and chart; pandas is installed once and every branch inherits it |

A branch has its own disk ID, so the Python SDK can run code on it directly, from Windows too.

## Run it

Tested with Python 3.12 on Windows. The saved demo opens without any keys:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\streamlit run app.py
```

To ask your own questions:

1. Copy `.env.example` to `.env`. Add an Archil API key and a free [Gemini key](https://aistudio.google.com/apikey).
2. Set `DISK_ID` and `REGION` in `santa/archil_client.py` to your own Archil disk.

Questions can be in any language, and the conclusions follow it.

Tests:

```powershell
.venv\Scripts\python -m unittest discover tests      # offline
.venv\Scripts\python scripts\smoke_test.py --offline # needs Archil, not Gemini
.venv\Scripts\python eval\run_eval.py --score         # rescore the saved test runs, no keys
```

## Limits

- **Agreement is not correctness.** Every path can share the same flaw, and the coal can be the better answer.
- **The count depends on the chimneys.** Two that make nearly the same change count twice, so look at which one is coal, not at the score.
- **p < 0.05 is a blunt line.** 0.049 and 0.051 count as different answers.
- **The AI can be wrong.** Each chimney shows its full script so you can check it.
- **Your data goes to Google.** Gemini gets your question, the column names, the first rows and any error messages. On the free tier, Google may use them to improve its products, so use public or anonymous data.
- **Branches stay.** The Archil CLI cannot delete branches or checkpoints. Finished paths are reused, and everything created is listed in `archil_manifest.jsonl`.

## Data

[College Scorecard](https://collegescorecard.ed.gov/data/), US Department of Education, updated November 2, 2026. It is public data; its data.gov listings variously name CC0 and CC BY. `scripts/build_scorecard.py` rebuilds our file: open main campuses that mainly award bachelor's degrees. Each row is a college, so the results describe colleges, not individual graduates. Earnings are the median ten years after entry, for former students who are working. Cost is the published annual cost, before financial aid.

`data/sample.csv` is 12 made-up students, for a quick tour.

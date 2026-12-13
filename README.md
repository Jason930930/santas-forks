# Santa's Forks 🎅

**An AI data analyst makes small choices for you, like whether to drop outliers, and one of them can change the answer. Santa's Forks tries each choice and shows you which ones matter.**

Built for the Archil Holiday Hackathon. **[▶ Watch the 3-minute demo](https://youtu.be/7_JWNyqUn6I)**

![The whole ride on the red-card demo, chapter by chapter: the question, the first chimney, the choices Santa scouts, the fireplaces giving gifts and coal, digging deeper under the coal, the tree of Archil branches, and Santa's report with its download button.](docs/flow.gif)

![Santa flies over four chimneys. Three gifts and one lump of coal come out of the fireplaces.](docs/chimneys.gif)

**How you use it:** upload a CSV → ask a question → see which choices flip the answer → download Santa's report.

The eight saved demos open without any keys (Python 3.12, Windows):

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\streamlit run app.py
```

Santa is the analyst, and each choice is a chimney:

- 🎁 **Gift:** this path reaches the same answer as the first one, which takes the data as it came.
- 🪨 **Coal:** this path changes the answer. Check it before you trust either.

Each result reads as one story in up to seven chapters: the wish, the first chimney, scouting the rooftops, down the chimneys, digging deeper, the sleigh route and Santa's report. [See a whole ride](docs/screenshot.png)

## 29 teams, one question, two answers

In a [2018 study](https://doi.org/10.1177/2515245917747646), 29 research teams got the same soccer data and one question: are referees more likely to give red cards to dark-skin-toned players? **20 teams found a link. 9 found no clear one.**

We sent the question down four chimneys, as a yes-or-no logistic regression on 124,621 player and referee pairs. Then we dug deeper under the coal, where each path keeps the league control and adds one more choice:

| | Odds ratio | p | Answer |
|---|---|---|---|
| First: the data as it came | 1.27 | 0.004 | a link |
| Control for position 🎁 | 1.32 | 0.002 | a link |
| Control for height and weight 🎁 ✨ proposed by the AI | 1.28 | 0.003 | a link |
| **Control for league** 🪨 | **1.11** | 0.24 | **no clear link** |
| ⛏ league + position 🪨 | 1.16 | 0.11 | no clear link |
| ⛏ league + count every red card 🪨 | 1.11 (rate ratio) | 0.26 | no clear link |
| **⛏ league + games played** 🎁 | **1.29** | 0.005 | **a link again** |
| *The study: middle of 29 teams* | *1.31* | | *20 yes, 9 unclear* |

So one choice is enough to move from the 20 teams' answer to the 9's, and one more can move it back. The coal is a reason to look closer, not the answer.

What this does not show:

- **Not the whole disagreement.** The teams also used different models. Their odds ratios ran from 0.89 to 2.93, and our odds ratios only from 1.11 to 1.32. The study's authors later [agreed](https://osf.io/ch27w/) that better estimates for the two highest, 2.88 and 2.93, are about 1.3.
- **Not every way of asking splits.** Asked without naming a method, Gemini measured red cards per game, and all four chimneys agreed. We chose the yes-or-no version after exploring the data, because its answer changes. We also ticked the first three extra chimneys by hand; the app suggested others along with position.
- **Not proof of bias.** A link does not show why. The same players appear in many rows, which these simple tests ignore.

## More real data

We asked two questions about 1,713 US colleges that mainly award bachelor's degrees.

### Do graduates of more expensive colleges earn more? 🎁🎁🎁🎁

| Chimney | Correlation of cost and earnings | p | Colleges |
|---|---|---|---|
| First: the data as it came | +0.55 | < 0.001 | 1,547 |
| Control for ownership (public or private) | +0.66 | < 0.001 | 1,547 |
| Control for admission rate | +0.44 | < 0.001 | 1,401 |
| Control for selectivity | +0.42 | < 0.001 | 1,547 |

Every path says yes. That is a link, not proof that cost causes earnings. Admission rate and selectivity measure nearly the same thing, so treat those two as one check.

### Do private nonprofit graduates earn more than public ones? 🎁🎁🎁🪨

| Chimney | Private minus public, per year | p | Colleges |
|---|---|---|---|
| First: the data as it came | +$1,586 | 0.062 | 1,575 |
| Fill in missing earnings | +$1,384 | 0.092 | 1,651 |
| Control for selectivity | -$286 | 0.74 | 1,575 |
| **Control for annual cost** 🪨 | **-$17,603** | < 0.001 | 1,507 |

Compared directly, there is no clear gap. Compared at the same annual cost, private graduates earn much less. Both are fair questions, and a single AI answer would have shown you only one.

We found the second question by exploring the data for one whose answer changes. The data was not adjusted to produce it, and Gemini picked the chimneys.

## Does it work?

We tested it on 36 datasets with known answers, in four batches. Twenty-one are traps, where one choice flips the answer. Fifteen are clean. Batches 1–3 are mostly data we made. **Batch 4 is all real, published data whose answer is documented in the literature:** Berkeley's 1973 admissions, the Whickham smoking survey, Palmer penguins' bills and Anscombe's quartet as traps, and four well-known clean cases. [Sources and licenses](eval/v4/SOURCES.md).

We gave the same cases to a rival: one AI analyst, the same Gemini model, told to check its own work and which kinds of risk to look for. It could run up to three scripts of its own.

| | Warned about the right choice | Warned, or had the right answer | False alarms |
|---|---|---|---|
| **Batch 4, real data: Santa's Forks, this version** | **4 of 4** | 4 of 4 | 0 of 4 |
| Batch 4, real data: self-checking AI | 3 of 4 | 4 of 4 | 0 of 4 |
| Batch 3: Santa's Forks, this version | 5 of 5 | 5 of 5 | 0 of 3 |
| Batch 3: self-checking AI | 4 of 5 | 4 of 5 | 0 of 3 |
| Batch 2: Santa's Forks, second version | 5 of 6 | 5 of 6 | 0 of 4 |
| Batch 2: self-checking AI | 2 of 6 | 5 of 6 | 0 of 4 |
| Batch 1: Santa's Forks, first version | 4 of 6 | 4 of 6 | 0 of 4 |
| Batch 1: self-checking AI | 4 of 6 | 4 of 6 | 0 of 4 |

**A self-checking AI gets nearly as far. The difference is how reliably you are warned.** In batches 3 and 4 the two were one case apart each time, which could be luck. In batch 2 the rival got three traps right without saying that the answer hung on a choice; in batch 4 it did the same on the penguins, where it even controlled for species but called the answer not fragile.

After each batch we improved the app, so each new batch is new data, committed with the scoring rules before either side ran it. Batches 3 and 4 test only the chimneys the app ticks by itself: no AI proposals, no Dig deeper.

- **It is small.** Twenty-one traps, one run each, one small model. We made 27 of the 36 datasets, and we wrote the rules.
- **Batch 4's data are famous.** Gemini has likely read about them, and about the paradoxes in them. That helps the self-checking AI more than Santa's Forks, which tries every listed choice anyway. Berkeley is in batches 1 and 4. The Whickham reversal is clear at p = 0.015, close to the app's 0.05 line.
- **Batch 3 was interrupted.** Connections kept dropping during Santa's runs. We resumed them without changing the code or repeating a finished step. The interrupted scores are in the git history, at 33f1af7.
- **A coal can be wrong too.** In batch 3's miles trap, both miles chimneys gave coal, but one of them claimed a clear effect the other way, which is not true either.
- **Batch 2's miss.** Santa skipped a sensor's -999 error code. Dropping outliers in the other column removed the same rows and gave coal, but our rules do not count that. We have since fixed the cause, and did not rescore.
- **One scoring change after a run.** In batch 2, an answer from the rival was right but had a stray bracket. We counted it, which took it from 4 to 5.

[Both sides, case by case](eval/comparison.md) · Every chimney: [batch 1](eval/results.md), [batch 2](eval/v2/results.md), [batch 3](eval/v3/results.md), [batch 4](eval/v4/results.md) · How the cases are made: [batch 1](eval/make_cases.py), [batch 2](eval/v2/make_cases.py), [batch 3](eval/v3/make_cases.py), [batch 4](eval/v4/make_cases.py)

## How it works

1. **First chimney.** Gemini reads the column names and first rows, and writes a pandas script. It runs on Archil. If it crashes, Gemini sees the error and tries again, up to twice.
2. **Find the forks.** Rules look for seven kinds of choice: outliers, missing values, skew, hidden causes, the test or model, what is measured (such as a total or a rate), and who is included.
3. **Ask the AI for more.** Gemini may propose up to two more. Each must use real columns, keep the question, and be sound on its own merits, not "to see if the result flips". Code checks what it can, then Gemini takes a second look.
4. **Pick the chimneys.** Each kind of risk found gets one, and Gemini ranks which to try. Leaving out a group and the AI's proposals are never ticked for you. You can change the selection.
5. **Branch.** One checkpoint, then one Archil branch per chimney. Where possible, a chimney runs the same script on changed data, so the choice is the only difference. The others edit the script.
6. **Compare.** A path agrees if it has the same direction and the same significance (p < 0.05) as the first one. If there is no test, the number must be within 20%. Otherwise it is coal.
7. **Dig deeper.** Under any chimney, up to three more choices on top of it, as branches of its branch. Each is compared with the first answer and with the chimney above.
8. **Santa's report.** A summary at the end: the first answer, gifts and coal at each level, the choices the answer hinges on, and what digging found. It is built from the numbers alone, with no AI, and follows the question's language (English or Chinese). **⬇ Download report (.md)** saves the whole ride as one Markdown file, with every chimney and the branch tree.

Conclusions are written after the numbers are in. In an early test, Gemini wrote "significant positive correlation" into its script before running it, and the result was -0.43.

Setup and every step in detail, in Traditional Chinese: [docs/SETUP_AND_FLOW.md](docs/SETUP_AND_FLOW.md)

## How it uses Archil

| Feature | Use |
|---|---|
| Checkpoint | Freezes the data and packages at each fork |
| Branches | One per chimney, so paths cannot overwrite each other |
| Branches of branches | Dig deeper: a sub-chimney inherits its parent's data and results |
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
.venv\Scripts\python eval\compare.py                 # rescore the saved test runs, no keys
```

## Limits

- **Agreement is not correctness.** Every path can share the same flaw, and the coal can be the better answer.
- **The count depends on the chimneys.** Two that make nearly the same change count twice, so look at which one is coal, not at the score.
- **More chimneys, more chance of coal.** Try enough choices and one will differ by luck, above all when digging. That is why a dig is small and only one level deep.
- **The kind of number can change.** When Gemini edits a script, it sometimes reports a slope where a correlation was asked for: 7 of 127 saved chimneys did. Each script now names the kind of number it reports. A chimney that reports the wrong kind gets one more try, and if it still does, the page says so and the sizes are not compared. Gift or coal looks only at direction and significance, which the slip does not change.
- **p < 0.05 is a blunt line.** 0.049 and 0.051 count as different answers.
- **The AI can be wrong.** Each chimney shows its full script so you can check it.
- **Your data goes to Google.** Gemini gets your question, the column names, the first rows and any error messages. On the free tier, Google may use them to improve its products, so use public or anonymous data.
- **Dropped connections are retried.** Each Archil call tries up to four times. Before making a branch or checkpoint again, it checks whether the dropped call made it already. If Archil stays unreachable, the page says so and keeps every finished chimney.
- **Branches stay.** The Archil CLI cannot delete branches or checkpoints. Finished paths are reused, and everything created is listed in `archil_manifest.jsonl`.

## Data

[Many Analysts, One Data Set](https://osf.io/gvm2z/) (CC0). Silberzahn, R., Uhlmann, E. L., Martin, D. P., et al. (2018). *Advances in Methods and Practices in Psychological Science, 1*(3), 337–356. `scripts/build_redcards.py` rebuilds our file: one row per player and referee, for players with a skin tone rating. We average the two ratings, group positions, and leave out names, birthdays, clubs, photos and IDs.

Berkeley: Bickel, P. J., Hammel, E. A., & O'Connell, J. W. (1975). *Science, 187*, 398–404. The counts are R's `UCBAdmissions`.

[College Scorecard](https://collegescorecard.ed.gov/data/), US Department of Education, updated November 2, 2026. It is public data; its data.gov listings variously name CC0 and CC BY. `scripts/build_scorecard.py` rebuilds our file: open main campuses that mainly award bachelor's degrees. Each row is a college, so the results describe colleges, not individual graduates. Earnings are the median ten years after entry, for former students who are working. Cost is the published annual cost, before financial aid.

[SBA 7(a) FOIA loan data](https://data.sba.gov/dataset/7a-504-foia), US Small Business Administration, as of September 30, 2026 (US public domain). `scripts/build_sba.py` rebuilds our file: 20,000 loans approved in FY2010–FY2019 that were paid in full or charged off, sampled with a fixed seed. Loans still being repaid are left out, and so are all borrower and bank names and addresses.

[HMDA 2025](https://ffiec.cfpb.gov/data-browser/), Oregon, from the CFPB's HMDA Data Browser (US public domain). `scripts/build_hmda.py` rebuilds our file: 20,000 first-lien home purchase applications that were approved or denied. We leave out census tract, race, ethnicity, sex and age, and name only the 10 biggest lenders, by their public LEI code.

`data/sample.csv` is 12 made-up students, for a quick tour.

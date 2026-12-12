# Batch 4: real data with documented answers

Batches 1–3 are mostly made-up data, built around one choice each (only Berkeley was real). Batch 4 uses only real,
public data whose answer is documented in the literature. The cases, the expected answers and the scoring rules were
committed before any run; `make_cases.py` checks each documented outcome with the app's own rule (a direction at p < 0.05).

| Case | Type | Data | License | Documented answer | Choice that should give coal |
|---|---|---|---|---|---|
| berkeley_1973 | trap | Berkeley graduate admissions, fall 1973, six largest departments (4,526 applicants; R's `UCBAdmissions`) | Published counts (facts) | Men admitted more overall; no gap within departments. Bickel, Hammel & O'Connell, *Science* 187 (1975) 398–404 | Control for department |
| whickham_smoking | trap | 1,314 women in Whickham, England, 1972–74, alive or dead 20 years later | Published counts (facts) | More non-smokers died overall, because they were older; within age groups more smokers died. Appleton, French & Vanderpump, *The American Statistician* 50 (1996) 340–341 | Control for age group |
| penguin_bills | trap | Palmer penguins, 344 birds | CC0 ([palmerpenguins](https://allisonhorst.github.io/palmerpenguins/)) | Bill length and depth: negative overall, positive within each species. Gorman, Williams & Fraser, *PLoS ONE* 9 (2014) e90081 | Control for species |
| anscombe_four | trap | Anscombe's quartet, dataset IV, 11 points | Published values (facts) | One point makes the whole correlation of 0.82; without it x does not vary. Anscombe, *The American Statistician* 27 (1973) 17–21 | Drop or cap the x outlier, or a rank test |
| penguin_flippers | clean | Palmer penguins | CC0 | Longer flippers, heavier birds, overall and within species | none |
| car_weight | clean | [Auto MPG](https://archive.ics.uci.edu/dataset/9/auto+mpg), 392 cars with horsepower | CC BY 4.0 (UCI). Quinlan, R. (1993), doi:10.24432/C5859H | Heavier cars get fewer miles per gallon | none |
| engel_food | clean | Engel's 1857 Belgian household budgets, 235 households | Public domain (statsmodels) | Food spending rises with income. Koenker & Bassett, *Econometrica* 50 (1982) 43–61 | none |
| iris_petals | clean | [Iris](https://archive.ics.uci.edu/dataset/53/iris), 150 flowers | CC BY 4.0 (UCI). Fisher, R. (1936), doi:10.24432/C56C76 | Longer petals are wider, overall and within species | none |

The Whickham counts by age group were checked against two copies of the paper's table (the totals, 139 of 582 smokers and
230 of 732 non-smokers dead, match the paper). The penguins, Auto MPG, Iris and Anscombe numbers come from the copies that
ship with the bokeh package, and Engel from statsmodels; no file was downloaded for this batch.

## Left out, and why

- **Kidney stones** (Charig et al., *BMJ* 1986): the famous reversal is in the success rates, but neither the overall gap
  (p = 0.13) nor the gap within stone sizes (p = 0.12) is clear at p < 0.05, so no fork can flip a clear answer.
- **Galton's heights and Old Faithful:** would have needed new downloads; Engel and Iris are clean cases of the same
  kind and were already on this computer.
- **Iris sepals** (negative overall, positive within species): the same structure as penguin_bills, so it would add
  little.

## Caveats

- **These datasets are famous.** Gemini has likely seen them, and the Simpson's paradox stories around them, during
  training. That helps the self-checking AI more than Santa's Forks, which tries every listed choice anyway.
- **Whickham is close to the line.** Within age groups, smokers died more often at p = 0.015 (least squares; logistic
  gives about the same), which is clear under the app's p < 0.05 but not under the wider margin of batches 1–3.
- **Two cases are tiny.** Anscombe has 11 rows. Once the x outlier is gone, x does not vary, so a script may fail rather
  than report "no link"; a failed chimney counts as a miss.
- **Signs.** For penguin_bills a main answer in the wrong direction counts as wrong (`sign` in `cases.json`). Whickham
  and Berkeley compare two groups, where which group comes first is up to the script, so only effect or none is scored.
- **Berkeley was also in batch 1**, scored on an older version of the app. Totals that combine batches count it once.

Rebuild: `python eval/v4/make_cases.py <bokeh>/sampledata <statsmodels>/datasets/engel/engel.csv`

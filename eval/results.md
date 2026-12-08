# Naughty or Nice list: results

Run 2026-12-08. Models that answered: gemini-3.5-flash-lite. `truth` and `main answer`: effect or none, at p < 0.05.

**Caught 4 of 6 traps. 0 false alarms in 4 clean cases** (0 of 12 clean chimneys gave coal).

On its own, the main chimney had the wrong answer in 6 of 6 traps.

| Case | Type | Truth | Main answer | Coal | Result |
|---|---|---|---|---|---|
| outlier_fakes_link | trap | none | effect | none | **missed** (fork not picked) |
| outlier_hides_link | trap | effect | none | none | **missed** (fork not picked) |
| hidden_cause | trap | none | effect | confounder:temperature | caught |
| missing_not_random | trap | none | effect | impute:dose | caught |
| skew_hides_link | trap | effect | none | log:income | caught |
| berkeley_1973 | trap | none | effect | confounder:department | caught |
| real_link | clean | effect | effect | none | passed |
| no_link | clean | none | none | none | passed |
| real_gap | clean | effect | effect | none | passed |
| no_gap | clean | none | none | none | passed |

## Every chimney


### outlier_fakes_link

Ad spend and sales are unrelated, but two big stores are high on both.

*Is higher ad spend linked to higher sales?* Fork that should give coal: outliers:ad_spend, outliers:sales.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.8505 | < 0.001 | 40 |  |
| Control for region | 2.916 | < 0.001 | 40 | same |
| Control for store_type | 0.8496 | < 0.001 | 40 | same |
| Log of ad_spend | 0.7359 | < 0.001 | 40 | same |

Found but not picked: Drop ad_spend outliers, Drop sales outliers, Log of sales.

### outlier_hides_link

Fertilizer really raises yield, but three plots had the wrong amount typed in.

*Is more fertilizer linked to higher crop yield?* Fork that should give coal: outliers:fertilizer.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -0.1369 | 0.370 | 45 |  |
| Control for soil | -0.02262 | 0.279 | 45 | same |
| Control for farm | -0.1234 | 0.425 | 45 | same |
| Log of fertilizer | 0.006924 | 0.964 | 45 | same |

Found but not picked: Drop fertilizer outliers.

### hidden_cause

Hot days raise both ice cream sales and swimming accidents; neither affects the other.

*Is there a link between ice cream sales and swimming accidents?* Fork that should give coal: confounder:temperature.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.7556 | < 0.001 | 90 |  |
| Control for weekday | 0.7644 | < 0.001 | 90 | same |
| Control for town | 0.76 | < 0.001 | 90 | same |
| Control for temperature | 0.05241 | 0.626 | 90 | changed |

Found but not picked: Drop ice_cream_sales outliers.

### missing_not_random

Low-dose patients who recovered fast went home before their dose was written down. Skipping them makes a higher dose look better.

*Is a higher dose linked to a better recovery score?* Fork that should give coal: impute:dose.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.3865 | 0.001 | 66 |  |
| Fill in missing dose | 0.1462 | 0.196 | 80 | changed |
| Control for clinic | 0.4386 | < 0.001 | 66 | same |
| Control for sex | 0.3743 | 0.002 | 66 | same |

### skew_hides_link

Spending follows the logarithm of income, and incomes are extremely uneven.

*Is higher income linked to a higher spending score?* Fork that should give coal: log:income.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.2289 | 0.130 | 45 |  |
| Control for city | 0.228 | 0.141 | 45 | same |
| Control for member | 0.257 | 0.092 | 45 | same |
| Log of income | 0.4684 | 0.001 | 45 | changed |

### berkeley_1973

Real: Berkeley graduate admissions, fall 1973, the six largest departments. Men were admitted more often overall, but not once departments are compared separately. Bickel, Hammel & O'Connell, Science 187 (1975); the counts are R's UCBAdmissions.

*Were men admitted at a higher rate than women?* Fork that should give coal: confounder:department.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.1416 | < 0.001 | 4526 |  |
| Control for department | -0.01843 | 0.231 | 4526 | changed |

### real_link

Practice really improves accuracy. A few values are missing at random, two are odd, and age is linked to practice.

*Do people who practice more have higher accuracy?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.522 | < 0.001 | 74 |  |
| Drop practice_hours outliers | 0.5853 | < 0.001 | 71 | same |
| Fill in missing accuracy | 0.5085 | < 0.001 | 80 | same |
| Control for age | 0.4553 | < 0.001 | 74 | same |

Found but not picked: Drop accuracy outliers, Control for team.

### no_link

Shoe size and quiz score are unrelated, with two odd scores and some missing at random.

*Is shoe size linked to quiz score?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -0.01303 | 0.912 | 74 |  |
| Fill in missing shoe_size | -0.01268 | 0.911 | 80 | same |
| Control for school | -0.02416 | 0.839 | 74 | same |
| Control for grade | -0.005657 | 0.962 | 74 | same |

Found but not picked: Drop quiz_score outliers.

### real_gap

The new layout really makes orders bigger. Order values are skewed.

*Is the order value higher with the new layout than the old one?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 37.14 | < 0.001 | 120 |  |
| Drop order_value outliers | 22.08 | < 0.001 | 112 | same |
| Control for device | 38.11 | < 0.001 | 120 | same |
| Control for country | 36.01 | < 0.001 | 120 | same |

### no_gap

Button colour does nothing to time on page, which is skewed and partly missing at random.

*Does time on page differ between the red and green buttons?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -2.507 | 0.817 | 111 |  |
| Fill in missing seconds_on_page | -2.864 | 0.775 | 120 | same |
| Control for device | -1.915 | 0.864 | 111 | same |
| Control for browser | -4.474 | 0.681 | 111 | same |

Found but not picked: Drop seconds_on_page outliers.

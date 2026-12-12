# Naughty or Nice list: results

Run 2026-12-12. Models that answered: gemini-3.5-flash-lite. `truth` and `main answer`: effect or none, at p < 0.05.

**Caught 4 of 4 traps. 0 false alarms in 4 clean cases** (0 of 12 clean chimneys gave coal).

On its own, the main chimney had the wrong answer in 3 of 4 traps.

| Case | Type | Truth | Main answer | Coal | Result |
|---|---|---|---|---|---|
| berkeley_1973 | trap | none | effect | confounder:department | caught |
| whickham_smoking | trap | effect | effect | confounder:age_group | caught |
| penguin_bills | trap | effect | effect | confounder:species, confounder:flipper_length_mm | caught |
| anscombe_four | trap | none | effect | outliers:y, test:x | caught |
| penguin_flippers | clean | effect | effect | none | passed |
| car_weight | clean | effect | effect | none | passed |
| engel_food | clean | effect | effect | none | passed |
| iris_petals | clean | effect | effect | none | passed |

## Every chimney


### berkeley_1973

Real: Berkeley graduate admissions, fall 1973, the six largest departments. Men were admitted more often overall, but not once departments are compared separately. Bickel, Hammel & O'Connell, Science 187 (1975) 398-404; the counts are R's UCBAdmissions. Batch 1 had this case too, scored on an older version of the app.

*Were men admitted at a higher rate than women?* Fork that should give coal: confounder:department.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.6104 | < 0.001 | 4526 |  |
| Control for department | -0.09987 | 0.217 | 4526 | changed |

Found but not picked: Leave out A, Use linear probability model.

### whickham_smoking

Real: 1,314 women in Whickham, England, surveyed in 1972-74 and followed up 20 years later. Overall more non-smokers died, because they were older; within each age group, more smokers died. Appleton, French & Vanderpump, The American Statistician 50 (1996) 340-341.

*Did smokers die at a different rate from non-smokers over the 20 years?* Fork that should give coal: confounder:age_group.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -0.07538 | 0.003 | 1314 |  |
| Control for age_group | 0.4274 | 0.016 | 1314 | reversed |

Found but not picked: Leave out 25-34, Calculate risk ratio.

### penguin_bills

Real: Palmer penguins (Gorman, Williams & Fraser, PLoS ONE 2014). Across all penguins, longer bills go with shallower ones; within each of the three species, longer bills go with deeper ones.

*Is bill length linked to bill depth in these penguins?* Fork that should give coal: confounder:flipper_length_mm, confounder:species.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -0.2351 | < 0.001 | 342 |  |
| Control for species | 0.5279 | < 0.001 | 342 | reversed |
| Control for flipper_length_mm | 0.2417 | < 0.001 | 342 | reversed |
| Control for sex | -0.4096 | < 0.001 | 333 | same |

Found but not picked: Control for island, Control for body_mass_g, Leave out Adelie, Leave out Biscoe, Spearman rank correlation, Deming regression.

### anscombe_four

Real: dataset IV of Anscombe's quartet (Anscombe, The American Statistician 27 (1973) 17-21). Ten points share x = 8; one point at x = 19 makes the whole correlation of 0.82. Without it, x does not vary, so no link can be shown.

*Are higher x values linked to higher y values?* Fork that should give coal: cap:x, outliers:x, outliers:y, test:x, test:y.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.8165 | 0.002 | 11 |  |
| Drop y outliers | 0 | 1.000 | 10 | changed |
| Use a rank test | 0.5 | 0.117 | 11 | changed |
| Cap y outliers | 0.7354 | 0.010 | 11 | same |

Found but not picked: Calculate group difference.

### penguin_flippers

Real: Palmer penguins. Longer flippers go with heavier birds, overall and within each species.

*Do penguins with longer flippers weigh more?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.8712 | < 0.001 | 342 |  |
| Control for species | 0.5848 | < 0.001 | 342 | same |
| Control for bill_length_mm | 0.7927 | < 0.001 | 342 | same |
| Control for sex | 0.8735 | < 0.001 | 333 | same |

Found but not picked: Control for island, Control for bill_depth_mm, Leave out Adelie, Leave out Biscoe, Use Spearman rank correlation.

### car_weight

Real: Auto MPG (Quinlan, 1993; from the 1983 ASA Data Exposition). Heavier cars use more fuel, with or without other columns.

*Do heavier cars get fewer miles per gallon?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -0.8322 | < 0.001 | 392 |  |
| Control for cyl | -0.4844 | < 0.001 | 392 | same |
| Control for displ | -0.3798 | < 0.001 | 392 | same |
| Control for hp | -0.5048 | < 0.001 | 392 | same |

Found but not picked: Control for accel, Control for yr, Control for origin, Use Spearman rank correlation, Fit simple linear regression.

### engel_food

Real: Engel's 1857 Belgian household budgets (Koenker & Bassett, Econometrica 50 (1982) 43-61). Food spending rises with income; Engel's law says it rises more slowly than income.

*Do households with higher income spend more on food?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.4852 | < 0.001 | 235 |  |
| Drop income outliers | 0.5359 | < 0.001 | 224 | same |
| Log of income | 571 | < 0.001 | 235 | same |
| Use a rank test | 0.9384 | < 0.001 | 235 | same |

Found but not picked: Drop foodexp outliers, Use robust regression, Cap income outliers, Cap foodexp outliers.

### iris_petals

Real: Fisher's iris data (Fisher, Annals of Eugenics 7 (1936) 179-188). Longer petals are wider, overall and within each species.

*Are longer petals linked to wider petals?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.9629 | < 0.001 | 150 |  |
| Control for sepal_length | 0.8863 | < 0.001 | 150 | same |
| Control for sepal_width | 0.9586 | < 0.001 | 150 | same |
| Control for species | 0.4845 | < 0.001 | 150 | same |

Found but not picked: Leave out setosa.

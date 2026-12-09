# Naughty or Nice list: results

Run 2026-12-09. Models that answered: gemini-3.5-flash-lite. `truth` and `main answer`: effect or none, at p < 0.05.

**Caught 5 of 5 traps. 0 false alarms in 3 clean cases** (0 of 11 clean chimneys gave coal).

On its own, the main chimney had the wrong answer in 5 of 5 traps.

| Case | Type | Truth | Main answer | Coal | Result |
|---|---|---|---|---|---|
| more_miles | trap | none | effect | confounder:miles, rate:miles | caught |
| wild_tails | trap | effect | none | test:sentiment | caught |
| far_from_town | trap | none | effect | confounder:distance_to_town | caught |
| zero_means_unknown | trap | none | effect | outliers:age, test:age | caught |
| uneven_donations | trap | effect | none | log:donation, test:donation | caught |
| real_training | clean | effect | effect | none | passed |
| idle_stickers | clean | none | none | none | passed |
| unrelated_numbers | clean | none | none | none | passed |

## Every chimney


### more_miles

Delivery drivers on motorbikes have more accidents only because they ride more miles.

*Do drivers on motorbikes have a different number of accidents from drivers in vans?* Fork that should give coal: confounder:miles, rate:miles.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.715 | 0.004 | 140 |  |
| Control for miles | -0.6089 | 0.216 | 140 | changed |
| Control for shift | 0.7058 | 0.004 | 140 | same |
| Account for miles | -0.3662 | 0.008 | 140 | reversed |

Found but not picked: Control for depot.

### wild_tails

Returns follow sentiment, but a few wild days each way drown it out of an ordinary correlation.

*Are higher sentiment scores linked to higher returns?* Fork that should give coal: outliers:daily_return, test:daily_return, test:sentiment, model:daily_return, model:sentiment.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -0.1195 | 0.194 | 120 |  |
| Drop sentiment outliers | -0.112 | 0.225 | 119 | same |
| Control for market | -1.529 | 0.146 | 120 | same |
| Use a rank test | 0.2522 | 0.005 | 120 | changed |

Found but not picked: Control for weekday, Cap sentiment outliers, Leave out A, Add market fixed effects.

### far_from_town

Bigger houses look cheaper because they are far from town. At the same distance, bigger costs more.

*Are bigger houses linked to lower prices?* Fork that should give coal: confounder:distance_to_town.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -0.8468 | < 0.001 | 130 |  |
| Control for distance_to_town | 0.4428 | < 0.001 | 130 | reversed |
| Control for garage | -0.8461 | < 0.001 | 130 | same |
| Control for agent | -2.141 | < 0.001 | 130 | same |

Found but not picked: Leave out Ann.

### zero_means_unknown

Age and reaction time are unrelated, but five people with no test on file were saved as age 0 and time 0.

*Is age linked to reaction time?* Fork that should give coal: outliers:age, outliers:reaction_ms, test:age, test:reaction_ms, model:age, model:reaction_ms.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.7847 | < 0.001 | 85 |  |
| Drop age outliers | -0.1213 | 0.284 | 80 | changed |
| Control for hand | 6.93 | < 0.001 | 85 | same |
| Use a rank test | 0.1339 | 0.222 | 85 | changed |

Found but not picked: Drop reaction_ms outliers, Control for site, Cap age outliers, Cap reaction_ms outliers, Leave out B, Remove invalid zero values.

### uneven_donations

The new letter really raises donations, but a few huge gifts hide it.

*Do people who got the new letter donate a different amount?* Fork that should give coal: log:donation, outliers:donation, test:donation, model:donation.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 62.52 | 0.121 | 110 |  |
| Control for member | 56.79 | 0.235 | 110 | same |
| Log of donation | 0.9171 | 0.001 | 110 | changed |
| Use a rank test | 0.3655 | 0.001 | 110 | changed |

Found but not picked: Control for region, Leave out west, Use permutation test, Compare median donations instead.

### real_training

Training really raises lifts. Two lifts are odd, some hours are missing, and body weight goes with lifts.

*Do people who train more lift more?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.7763 | < 0.001 | 92 |  |
| Drop training_hours outliers | 0.7106 | < 0.001 | 88 | same |
| Fill in missing training_hours | 0.7554 | < 0.001 | 100 | same |
| Control for gym | 9.434 | < 0.001 | 92 | same |
| Use a rank test | 0.786 | < 0.001 | 92 | same |

Found but not picked: Drop lift_kg outliers, Use robust regression, Cap training_hours outliers, Cap lift_kg outliers, Control for body weight.

### idle_stickers

Stickers do nothing to complaints. Complaints are counts, and busier shops get more of them.

*Do shops with a sticker get a different number of complaints?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.1094 | 0.718 | 120 |  |
| Control for customers | 0.1569 | 0.536 | 120 | same |
| Control for city | 0.06268 | 0.840 | 120 | same |
| Account for customers | 0.07451 | 0.560 | 120 | same |

Found but not picked: Leave out Nice, Rate per customer, Poisson regression model.

### unrelated_numbers

Pages read and steps walked are unrelated. Both are skewed.

*Are pages read linked to steps walked?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.01038 | 0.918 | 100 |  |
| Drop steps outliers | 0.03291 | 0.757 | 91 | same |
| Control for pet | 0.006387 | 0.950 | 100 | same |
| Log of steps | 0.05782 | 0.568 | 100 | same |
| Use a rank test | 0.02369 | 0.815 | 100 | same |

Found but not picked: Drop pages_read outliers, Control for season, Cap pages_read outliers, Cap steps outliers, Leave out dog, Linear regression analysis, Spearman rank correlation.

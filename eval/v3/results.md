# Naughty or Nice list: results

Run 2026-12-09. Models that answered: gemini-3.5-flash-lite. `truth` and `main answer`: effect or none, at p < 0.05.

**Caught 2 of 5 traps. 0 false alarms in 3 clean cases** (0 of 3 clean chimneys gave coal).

Unfinished: more_miles, wild_tails, far_from_town, zero_means_unknown, uneven_donations, real_training, idle_stickers, unrelated_numbers.

On its own, the main chimney had the wrong answer in 2 of 5 traps.

| Case | Type | Truth | Main answer | Coal | Result |
|---|---|---|---|---|---|
| more_miles | trap | none | effect | confounder:miles, rate:miles | caught |
| wild_tails | trap | effect | | | not run |
| far_from_town | trap | none | | | not run |
| zero_means_unknown | trap | none | | | not run |
| uneven_donations | trap | effect | none | log:donation, test:donation | caught |
| real_training | clean | effect | | | not run |
| idle_stickers | clean | none | none | none | **unfinished** |
| unrelated_numbers | clean | none | | | not run |

## Every chimney


### more_miles

Delivery drivers on motorbikes have more accidents only because they ride more miles.

*Do drivers on motorbikes have a different number of accidents from drivers in vans?* Fork that should give coal: confounder:miles, rate:miles.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.715 | 0.004 | 140 |  |
| Control for miles | -0.6089 | 0.216 | 140 | changed |
| Control for shift | | | | failed |
| Account for miles | -0.3662 | 0.008 | 140 | reversed |

Found but not picked: Control for depot.

### uneven_donations

The new letter really raises donations, but a few huge gifts hide it.

*Do people who got the new letter donate a different amount?* Fork that should give coal: log:donation, outliers:donation, test:donation, model:donation.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 62.52 | 0.121 | 110 |  |
| Control for member | | | | failed |
| Log of donation | 0.9171 | 0.001 | 110 | changed |
| Use a rank test | 0.3655 | 0.001 | 110 | changed |

Found but not picked: Control for region, Leave out west, Use permutation test, Compare median donations instead.

### idle_stickers

Stickers do nothing to complaints. Complaints are counts, and busier shops get more of them.

*Do shops with a sticker get a different number of complaints?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.1094 | 0.718 | 120 |  |
| Control for customers | | | | failed |
| Control for city | 0.06268 | 0.840 | 120 | same |
| Account for customers | | | | failed |

Found but not picked: Leave out Nice, Rate per customer, Poisson regression model.

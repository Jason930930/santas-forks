# Naughty or Nice list: results

Run 2026-12-09. Models that answered: gemini-3.5-flash-lite. `truth` and `main answer`: effect or none, at p < 0.05.

**Caught 5 of 6 traps. 0 false alarms in 4 clean cases** (0 of 13 clean chimneys gave coal).

On its own, the main chimney had the wrong answer in 6 of 6 traps.

| Case | Type | Truth | Main answer | Coal | Result |
|---|---|---|---|---|---|
| sensor_error_code | trap | none | effect | outliers:defects | **missed** (fork never found) |
| whale_customers | trap | effect | none | outliers:spend, log:spend | caught |
| age_reverses_it | trap | none | effect | confounder:age_group | caught |
| experience_hides_it | trap | effect | none | confounder:years_experience | caught |
| unrecorded_values | trap | none | effect | impute:tenure_years | caught |
| huge_cities | trap | effect | none | log:population | caught |
| sturdy_link | clean | effect | effect | none | passed |
| lottery | clean | none | none | none | passed |
| faster_server | clean | effect | effect | none | passed |
| same_plants | clean | none | none | none | passed |

## Every chimney


### sensor_error_code

Humidity and defects are unrelated, but a broken sensor logged -999 on three days the machine also failed.

*Is humidity linked to the number of defects?* Fork that should give coal: outliers:humidity.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -0.8812 | < 0.001 | 70 |  |
| Drop defects outliers | 0.06875 | 0.580 | 67 | changed |
| Control for line | -0.8849 | < 0.001 | 70 | same |
| Log of defects | -0.7357 | < 0.001 | 70 | same |

Found but not picked: Control for shift.

### whale_customers

The coupon really raises spending, but three giant orders landed in the group without it.

*Do customers with a coupon spend a different amount?* Fork that should give coal: outliers:spend.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -4.396 | 0.696 | 100 |  |
| Drop spend outliers | 14.92 | < 0.001 | 97 | changed |
| Control for new_customer | -4.788 | 0.717 | 100 | same |
| Log of spend | 0.1672 | 0.029 | 100 | changed |

Found but not picked: Control for city.

### age_reverses_it

Older people here exercise more and have higher cholesterol. Within each age group, exercise goes with lower.

*Is more exercise linked to higher cholesterol?* Fork that should give coal: confounder:age_group.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.66 | < 0.001 | 120 |  |
| Control for blood_type | 0.6648 | < 0.001 | 120 | same |
| Control for smoker | 0.6638 | < 0.001 | 120 | same |
| Control for age_group | -0.6503 | < 0.001 | 120 | reversed |

### experience_hides_it

The course really raises output, but mostly beginners took it.

*Is output different for people who took the course?* Fork that should give coal: confounder:years_experience.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 1.819 | 0.358 | 110 |  |
| Drop output outliers | 1.21 | 0.525 | 109 | same |
| Control for team | 1.771 | 0.368 | 110 | same |
| Control for years_experience | 16.19 | < 0.001 | 110 | changed |

Found but not picked: Control for office.

### unrecorded_values

Contractors sell a lot or very little, and their tenure is not on file. Skipping them makes longer tenure look bad.

*Is longer tenure linked to lower sales?* Fork that should give coal: impute:tenure_years.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -0.2873 | 0.009 | 82 |  |
| Fill in missing tenure_years | -0.1254 | 0.214 | 100 | changed |
| Control for office | -0.2945 | 0.008 | 82 | same |
| Control for role | -0.2889 | 0.009 | 82 | same |

### huge_cities

Commute time follows the logarithm of population, and a few cities are enormous.

*Do bigger cities have longer commutes?* Fork that should give coal: log:population.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.1475 | 0.307 | 50 |  |
| Control for coast | 1.592e-06 | 0.320 | 50 | same |
| Control for region | 0.2578 | 0.077 | 50 | same |
| Log of population | 0.3917 | 0.005 | 50 | changed |

### sturdy_link

Sleep really goes with mood. Some values are odd or missing, and caffeine goes with sleep.

*Do people who sleep more have better mood?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.5899 | < 0.001 | 82 |  |
| Drop mood outliers | 0.7412 | < 0.001 | 79 | same |
| Fill in missing sleep_hours | 0.5713 | < 0.001 | 90 | same |
| Control for caffeine | 0.5673 | < 0.001 | 82 | same |

Found but not picked: Control for sex.

### lottery

Height and lottery winnings are unrelated. Winnings are skewed, and weight goes with height.

*Is height linked to lottery winnings?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | 0.0391 | 0.714 | 90 |  |
| Drop lottery_winnings outliers | 0.003895 | 0.972 | 82 | same |
| Control for weight | -0.04798 | 0.655 | 90 | same |
| Log of lottery_winnings | -0.008377 | 0.938 | 90 | same |

Found but not picked: Drop height outliers, Control for hand.

### faster_server

The new server really loads faster. Load times are skewed, some are missing, and the page type does not matter.

*Does the new server load pages at a different speed than the old one?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -546.1 | < 0.001 | 120 |  |
| Drop load_ms outliers | -385.3 | < 0.001 | 114 | same |
| Fill in missing load_ms | -509.8 | < 0.001 | 130 | same |
| Control for page | -500.3 | < 0.001 | 120 | same |
| Log of load_ms | -0.7105 | < 0.001 | 120 | same |

Found but not picked: Control for browser.

### same_plants

Music does nothing to plants. Two heights are odd, some are missing, and the pot does not matter.

*Does plant height differ with music on or off?* Fork that should give coal: none.

| Chimney | Number | p | Rows | Answer |
|---|---|---|---|---|
| Main | -0.1745 | 0.896 | 92 |  |
| Drop height_cm outliers | 1.131 | 0.245 | 90 | same |
| Fill in missing height_cm | -0.1615 | 0.895 | 100 | same |
| Control for shelf | -0.4791 | 0.721 | 92 | same |

Found but not picked: Control for pot.

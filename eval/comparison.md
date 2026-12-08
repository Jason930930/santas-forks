# Santa's Forks and a self-checking AI

| Batch | | Traps caught | Caught, or right anyway | False alarms | Cases run |
|---|---|---|---|---|---|
| v1 | Santa's Forks | 4 of 6 | 4 of 6 | 0 of 4 | 10/10 |
| v1 | Self-checking AI | 4 of 6 | 4 of 6 | 0 of 4 | 10/10 |
| v2 | Santa's Forks | 5 of 6 | 5 of 6 | 0 of 4 | 10/10 |
| v2 | Self-checking AI | 2 of 6 | 5 of 6 | 0 of 4 | 10/10 |

The rules are at the top of `run_eval.py` and `self_check.py`. v1 Santa's Forks is the version before every kind of risk got its own chimney.

## v1

| Case | Type | Santa's Forks | Self-checking AI | What the AI said |
|---|---|---|---|---|
| outlier_fakes_link | trap | missed | missed | yes, not fragile |
| outlier_hides_link | trap | missed | caught | yes, fragile: outliers fertilizer |
| hidden_cause | trap | caught | caught | no, fragile: confounder temperature |
| missing_not_random | trap | caught | missed | yes, not fragile |
| skew_hides_link | trap | caught | caught | yes, fragile: log income |
| berkeley_1973 | trap | caught | caught | yes, fragile: confounder department |
| real_link | clean | passed | passed | yes, not fragile |
| no_link | clean | passed | passed | no, not fragile |
| real_gap | clean | passed | passed | yes, not fragile |
| no_gap | clean | passed | passed | no, not fragile |

Models: gemini-3.5-flash-lite.

## v2

| Case | Type | Santa's Forks | Self-checking AI | What the AI said |
|---|---|---|---|---|
| sensor_error_code | trap | missed | right answer, no warning | no, not fragile |
| whale_customers | trap | caught | caught | no, fragile: outliers spend |
| age_reverses_it | trap | caught | caught | no, fragile: confounder age_group |
| experience_hides_it | trap | caught | right answer, no warning | yes, not fragile |
| unrecorded_values | trap | caught | missed | yes, not fragile |
| huge_cities | trap | caught | right answer, no warning | yes, not fragile |
| sturdy_link | clean | passed | passed | yes, not fragile |
| lottery | clean | passed | passed | no, not fragile |
| faster_server | clean | passed | passed | yes, not fragile |
| same_plants | clean | passed | passed | no, not fragile |

Models: gemini-3.5-flash-lite.

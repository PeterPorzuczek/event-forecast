# Numerical parity with the archived study

Reference: [nyc311-forecasting v1.1.1](https://doi.org/10.5281/zenodo.24713711),
tag commit `8cd0d97095b7eacf4df6edaf00804d82ab3de035`.
The source was pulled before extraction; relevant modules at then-current
`b8b5ba1` matched the archive. Inputs are bundled byte for byte; see
[fixture-provenance.json](fixture-provenance.json).

Both panels span 184 dates, 2026-05-01 through 2026-10-31. The issue fixture has
2 groups and 3,205 events; the categorized fixture has 40 groups and 4,810 events.
Validation: 2026-09-20 through 2026-10-17 (two 14-day folds).
Holdout: 2026-10-18 through 2026-10-31. Lag: 2 days, refit interval: 7 days.

## Exact targets

WAPE values below are ratios, not percentages. Fractions specify exact targets
for baseline arithmetic, without rounding printed decimals before comparison.

| Fixture / model | Validation MAE | Holdout MAE | Holdout WAPE |
| --- | ---: | ---: | ---: |
| issues / last matching weekday | 347/56 = 6.196428571428571 | 218/28 = 7.785714285714286 | 218/330 = 0.6606060606060606 |
| issues / four-weekday mean | 277/56 = 4.946428571428571 | 199/28 = 7.107142857142857 | 199/330 = 0.603030303030303 |
| issues / 28-day level mean | 237/56 = 4.232142857142857 | 164/28 = 5.857142857142857 | 164/330 = 0.49696969696969695 |
| issues / CatBoost MAE | 287/56 = 5.125 | 189/28 = 6.75 | 189/330 = 0.5727272727272728 |
| categories / 28-day level mean | 639/1120 = 0.5705357142857143 | 357/560 = 0.6375 | 357/504 = 0.7083333333333334 |
| categories / CatBoost MAE | 636/1120 = 0.5678571428571428 | Not a required archived target | Not a required archived target |

The level mean wins both selections. In the 40-series fixture, CatBoost improves
MAE by `3/639 = 0.004694835680751174` (about 0.4695%), below the 2% threshold.

Paired level-minus-four-weekday holdout bootstrap: MAE difference **-1.25**,
95% interval **[-2.2142857142857144, -0.2857142857142857]**, 53 distinct values,
7-day circular blocks, 10,000 replicates, seed 42. The 14-day holdout supplies only
two nonoverlapping blocks. Every date block carries all groups together.

Baseline metrics use exact equality. CatBoost metrics use absolute tolerance
`1e-10`, relative tolerance zero: this cannot hide even one changed rounded group
count in these fixtures. Fixed settings: 100 iterations, depth 4, learning rate
0.05, L2 regularization 10, MAE, seasonal features, weekday offset, v3 schema,
no holidays, seed 42, CPU thread_count=1. No parameters were tuned during extraction.
Initial reproduction used Python 3.12.3, NumPy 2.1.3, pandas 2.2.3 and CatBoost 1.2.10.
The fresh standalone environment also tests dependency ranges rather than pins.

## Reproduce

```bash
python -m pip install ".[test,catboost]"
python -m pytest tests/test_parity.py -q
```

Core-only installs run all baseline and bootstrap checks and skip only optional
CatBoost cases. CI installs and tests the wheel independently of the source tree.
The original `examples/github_level_experiment.json` is retained unchanged as
provenance; the new API uses `lag_days` instead of its application-specific settings.

## Interpretation and corrected edge case

These are reproduction checks, not new independent evidence of model superiority.
The original level baseline was added after the initial holdout had been inspected.
The categorized fixture uses labels at extraction time, not historical label states.
Keep those limitations when citing the results.

An inherited `uint64` subtraction bug was discovered, reported and then repaired
with user approval in both the new library and upstream v1.1.2. Previously, truth
10 and prediction 9 could produce an error near 1.84e19. Error arithmetic now uses
Python integer subtraction before floating aggregation and produces 1, including
unit differences above 2^53. The archived signed/floating comparisons retain
the exact same results; the v1.1.1 archive is left intact.

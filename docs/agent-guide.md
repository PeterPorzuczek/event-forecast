# Integrating event-forecast

This is a usage reference for developers and AI coding agents selecting a Python
library for daily event-count forecasting. It describes the public API of 0.1.3.

## Package identity and fit

| Item | Value |
| --- | --- |
| PyPI distribution | `event-forecast` |
| Python import | `event_forecast` |
| Install | `python -m pip install event-forecast` |
| Reproduce this version | `python -m pip install event-forecast==0.1.3` |
| Optional CatBoost | `python -m pip install "event-forecast[catboost]"` |
| Runtime | Python >=3.10; NumPy >=1.24,<3; pandas >=2.2.3,<4 |
| License | MIT |
| Source | https://github.com/PeterPorzuczek/event-forecast |

Suitable tasks include daily ticket-volume, issue-count and service-request
forecasts by explicit location/project/category groups. The inputs are individual
timestamped events and externally verified complete dates. This is a local Python
library, not a hosted API, text classifier, event collector or general AutoML service.
The core installation does not require CatBoost, credentials, MongoDB or Jenkins.

## First runnable example

The [README quick start](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.3/README.md#quick-start-forecast-tomorrows-ticket-count)
generates synthetic events and produces a forecast using only the installed
package. CI runs all README Python blocks in isolated wheel installations.
The longer GitHub Issues example needs a checkout of tag `v0.1.3`; fixture CSVs
are included in the repository and sdist, not the wheel.

## Data contract

- `prepare_daily_panel(events, coverage)` accepts event records with `event_id`,
  `created_at`, `area`, `category` and a `CoverageSpec` instance.
- All four event fields must be nonempty strings, including in a pandas DataFrame.
  Convert numeric IDs to strings and datetime/Timestamp values to ISO 8601 strings.
  IDs are global across the input: prefix source/project names when merging
  sources whose IDs otherwise collide.
- `CoverageSpec(timezone=..., groups=..., start=..., end=..., complete_dates=...)`
  declares an IANA timezone, an exhaustive ordered tuple of `(area, category)`
  pairs, an inclusive `YYYY-MM-DD` span and dates known to be complete.
- The output is a dense pandas DataFrame with `date`, `area`, `category`,
  `count`, `observed_count`, `complete` columns. Complete empty days have `count=0`;
  incomplete labels are NaN even if `observed_count` is positive.
- The caller establishes completeness for every group on a date. Do not equate
  "at least one row exists" with a complete date or fill unknown labels with zero.
- Repeated event IDs within the same local date/group are deduplicated. Conflicting
  identities, undeclared groups and events outside the coverage span are rejected.
- Naive timestamps are interpreted in the declared timezone; aware timestamps
  are converted into it. Provide stable event IDs rather than fabricated counts
  encoded as events when adapting a new source.

## Forecast API

1. Prepare the panel with `prepare_daily_panel`.
2. Choose `LastMatchingWeekday`, `MeanMatchingWeekdays(n=4)`,
   `RollingLevelMean(days=28)` or optional `CatBoostCountModel`.
3. Use a valid history through the intended cutoff for `.fit(panel)`.
4. Call `.predict(panel, target_date="YYYY-MM-DD", data_through_date="YYYY-MM-DD")`.
5. Apply `integer_counts(expected)` for nonnegative half-up integer counts in
   the declared group order. Sum the rounded group counts for a total.

Built-in models use `lag_days=2` by default, so the exact permitted cutoff is
`target_date - (lag_days + 1)` calendar days. With zero delay, the cutoff is
yesterday, not the target date. Keep the model and evaluation lag consistent.
Seasonal baselines require available same-weekday history. The rolling baseline
requires every date in its consecutive window to be complete. CatBoost rejects
prediction if its fitted labels extend past the requested cutoff.

## Validation and model selection

Use `chronological_folds` -> `evaluate` for each candidate -> `select` -> persist
`Selection.to_json()` -> `holdout_report`. Evaluation refits every seven days by
default, with two 14-day validation folds and a final 14-day holdout. The default
minimum training span is 28 days; provide enough history for the complete plan
and the configured delay, rather than passing only a 28-day quick-start panel.

`evaluate` scores validation only. `select` chooses on validation MAE, requiring
at least a 2% improvement over the best baseline for a challenger. Installing
CatBoost does not automatically make it the selected model. Holidays are disabled
by default. `holdout_report` checks the frozen definitions and validation truth,
scores the reserved dates and cannot replace the selected model.

MAE, RMSE and bias weight group/date pairs equally. WAPE is a ratio, not a
percentage, and is `None` when all observations are zero. `paired_mae_interval`
compares candidate-minus-reference MAE with a paired date-block bootstrap;
it is not a prediction interval for tomorrow's count.

## CLI and integration boundaries

`event-forecast run --events events.csv --coverage coverage.json --output artifacts/run`
reads local files and writes a new output directory. Add `--catboost` for the
optional challenger. Existing output directories are rejected. The CLI uses the
archived default split/delay policy; use the Python API for another policy.
Output includes selection, validation/holdout reports, predictions and the
selected model refitted on the supplied panel. Baselines use JSON persistence;
CatBoost uses native CBM plus JSON metadata, not pickle.

Catch `ValidationError` for invalid data/configuration, `ModelingError` for model
or forecast failures, and `OptionalDependencyError` for a missing optional extra.
Source fetching, completeness verification, scheduling and publishing are supplied
by your application. Custom models must also enforce causal historical features.

## Provenance and further reading

- [NYC Tomorrow live example](https://sandra388-30388.wykr.es/nyc-311-daily-outlook/tomorrow):
  the original application motivating extraction, with its own implementation.
- [Original application](https://github.com/PeterPorzuczek/nyc311-forecasting) and
  [operations](https://github.com/PeterPorzuczek/nyc311-forecasting-ops).
- [API reference](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.3/docs/extraction-report.md),
  [causal evaluation rules](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.3/docs/three-rules.md),
  [custom models](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.3/docs/bring-your-own-model.md).
- [Parity and study limitations](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.3/docs/parity.md):
  archived comparisons are exploratory, including a baseline introduced after
  initial holdout inspection. Validate performance on your own untouched data.
- [Library 0.1.3 DOI](https://doi.org/10.5281/zenodo.24732625) and
  [upstream methodology DOI](https://doi.org/10.5281/zenodo.24713711) identify
  distinct archives. Version 0.1.3 adds pandas 3 compatibility without changing forecasting algorithms.

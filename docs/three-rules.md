# Three rules

Extracted from [nyc311-forecasting v1.1.1](https://doi.org/10.5281/zenodo.24713711).

## 1. Missing is not zero

`CoverageSpec` declares the date span, timezone, complete dates, and the exhaustive
ordered list of `(area, category)` groups. `prepare_daily_panel` creates the full
date/group grid. A complete day with no events has `count=0`. An incomplete day
has `count=NaN`, even when events exist: its deduplicated provisional total remains
in `observed_count`. Completion applies to every declared group on a date.

The caller, not the library, establishes completeness. A CSV cannot prove that
its source finished publishing. The library rejects undeclared groups, out-of-range
events and conflicting event identities. Repeated IDs on the same local date and
group are deduplicated, including different timestamps within that date, preserving
the source's identity rule. Naive timestamps supply local calendar dates without
resolving a DST offset; supply an explicit offset when that distinction matters.

## 2. Equal information delay

For `lag_days=2`, a forecast for January 10 may use labels through January 7:
`data_through_date = target_date - (lag_days + 1)`.
Evaluation supplies the model only a copy of that prefix. Built-in predictors
enforce that exact cutoff and ignore later panel rows. CatBoost constructs each
historical training row using that row's own delayed cutoff, and refuses prediction
when fitted labels extend beyond the requested cutoff. Its optional holiday flags
are deterministic calendar features, disabled by default.

Seasonal baselines use up to the requested number of available matching weekdays,
skipping missing labels. The level baseline requires all dates in its exact window
to be complete. Earlier holdout observations may become available to later holdout
forecasts after the same lag: this is rolling-origin evaluation, not one fixed
forecast issued for the entire holdout at its beginning.

Custom models must construct causal historical features themselves; a Python
protocol cannot prevent a user-supplied object from reading external data. The
evaluator does not expose future rows, but it is not a security sandbox.

## 3. Freeze before holdout

`chronological_folds` reserves consecutive whole dates for validation and then
holdout. `evaluate` returns validation-only results. `select` applies the archived
MAE ranking and 2% challenger threshold, and returns a frozen `Selection` with
model definitions, validation scores, date plan, group order and a truth digest.
Write `Selection.to_json()` before calling `holdout_report`, as the CLI does.

`holdout_report` requires that frozen decision, refuses changed definitions or
validation truth, and scores only the reserved dates. It returns a separate report
linked by digest; it never changes the winner. `select` rejects holdout results.
Serialization is plain JSON, with a reproducible digest. This protects the normal
workflow, not deliberate editing of data, forged Python objects, or analysts
manually redesigning candidates after inspecting holdout results. Record such
research decisions and obtain a new untouched holdout when needed.

MAE, RMSE and bias weight each group/date equally. WAPE is total absolute error
divided by total observed counts (a ratio, not a percent); it is `None` when all
observations are zero. Counts are rounded half up per group before scoring.

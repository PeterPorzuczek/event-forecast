# event-forecast

Daily event-count forecasting with explicit completeness, causal information delay,
and a model decision frozen before holdout scoring. A standalone extraction of
[nyc311-forecasting v1.1.1](https://doi.org/10.5281/zenodo.24713711).

[Citable archive of version 0.1.1](https://doi.org/10.5281/zenodo.24728948).

Python 3.10 or later. Core dependencies: NumPy and pandas. MIT licensed.

```bash
python -m pip install event-forecast
# Optional fixed CPU CatBoost candidate:
python -m pip install "event-forecast[catboost]"
```

## First example: missing is not zero

```python
import pandas as pd
from event_forecast import CoverageSpec, prepare_daily_panel

coverage = CoverageSpec(
    timezone="UTC", groups=(("project", "issue"),),
    start="2026-01-01", end="2026-01-03",
    complete_dates=("2026-01-01", "2026-01-02"),
)
events = [{"event_id": "1", "created_at": "2026-01-03T10:00:00Z",
           "area": "project", "category": "issue"}]
panel = prepare_daily_panel(events, coverage)
assert panel.loc[1, "count"] == 0  # Complete, with no events.
assert panel.loc[2, "observed_count"] == 1
assert pd.isna(panel.loc[2, "count"])  # Observed, but not a training label.
print(panel[["date", "count", "observed_count", "complete"]])
```

Events require `event_id`, `created_at`, `area`, `category`. Coverage declares all
area/category pairs and complete local dates. No category is added implicitly.
Naive timestamps are interpreted in the declared timezone; offset-aware timestamps
are converted into it. Completeness is never inferred from event rows.

## Validation, frozen selection, then holdout

Run from a repository checkout with the bundled, unchanged GitHub fixture:

```python
from pathlib import Path
from event_forecast import (
    LastMatchingWeekday, MeanMatchingWeekdays, RollingLevelMean, Selection,
    chronological_folds, evaluate, select, holdout_report, prepare_daily_panel,
)
from event_forecast.io import read_events, read_coverage

folder = Path("examples/github_issues_v1")
panel = prepare_daily_panel(read_events(folder / "events.csv"),
                            read_coverage(folder / "coverage.json"))
plan = chronological_folds(panel, lag_days=2)
candidates = [LastMatchingWeekday, MeanMatchingWeekdays, RollingLevelMean]
validation = [evaluate(candidate, panel, plan) for candidate in candidates]
selection = select(validation, min_improvement=0.02)
saved = selection.to_json().encode("utf-8")
Path("selection.json").write_bytes(saved)  # Before any holdout scoring.
restored = Selection.from_json(saved.decode("utf-8"))
report = holdout_report(restored, panel, candidates)
assert Path("selection.json").read_bytes() == saved
assert report.selected_model == "rolling_mean28"
assert report.selected.metrics.mae == 164 / 28
print(report.selected.metrics)
```

`evaluate` scores validation only. `select` refuses holdout results.
`holdout_report` checks the frozen candidate definitions and validation truth,
returns separate scores, and cannot choose a different winner. Each forecast uses
only dates through `target_date - (lag_days + 1)`, including historical feature
construction. Evaluation refits every seven days by default.

Append `CatBoostCountModel` to `candidates` to include the optional challenger
(after importing it from `event_forecast`). It uses seed 42, one CPU thread and
the archived fixed settings. A challenger needs at least 2% lower validation MAE
than the best baseline. Holidays are disabled unless explicitly enabled.

The local-file CLI runs the same policy and creates a new output directory:

```bash
event-forecast run --events examples/github_issues_v1/events.csv --coverage examples/github_issues_v1/coverage.json --output artifacts/github
# Add --catboost for the optional challenger.
```

Outputs include `selection.json` (written before holdout scoring), validation and
holdout JSON, holdout prediction CSVs and the selected model refitted on the supplied
panel. The CLI has the archived 2-day lag, 2 x 14-day validation and 14-day holdout
defaults; use the Python API for other policies. Predictions are nonnegative,
half-up rounded per group. Totals are sums of those rounded group counts.

## Documentation and verification

- [The three rules and their limits](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.1/docs/three-rules.md)
- [Bring your own model](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.1/docs/bring-your-own-model.md)
- [API, dependencies and extraction differences](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.1/docs/extraction-report.md)
- [Exact parity results and fixture provenance](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.1/docs/parity.md)
- [Building and publishing instructions](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.1/docs/publishing.md)
- [Changelog](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.1/CHANGELOG.md)

```bash
python -m pip install ".[test,catboost]"
python -m pytest
```

CI tests Linux, Windows and macOS with Python 3.10 through 3.13, both without
and with CatBoost. Every matrix cell builds distributions, checks their metadata,
installs the wheel into an isolated environment, and executes the README examples.

The archived GitHub study is exploratory: the level baseline was introduced after
an initial holdout inspection. Reproducing its numbers does not turn that earlier
research decision into an untouched confirmatory experiment. See the parity notes.

## Citation

Cite version 0.1.1 of this library as:

Porzuczek, P. (2026). *event-forecast 0.1.1: daily event-count forecasting with
explicit completeness and frozen model selection* (Version 0.1.1) [Computer software].
Zenodo. [https://doi.org/10.5281/zenodo.24728948](https://doi.org/10.5281/zenodo.24728948).

Use the version DOI when citing reproducible results. The
[concept DOI 10.5281/zenodo.24728947](https://doi.org/10.5281/zenodo.24728947)
covers all versions of this library. Machine-readable citation metadata is in
[CITATION.cff](https://github.com/PeterPorzuczek/event-forecast/blob/main/CITATION.cff).

Also cite the upstream archived methodology and data,
[DOI 10.5281/zenodo.24713711](https://doi.org/10.5281/zenodo.24713711),
when using the extracted methods or archived study fixtures.

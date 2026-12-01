# event-forecast: daily event-count forecasting in Python

**Forecast how many events will arrive each day, by location, project or category.**
`event-forecast` is a Python library for daily ticket volume, GitHub issue counts,
service requests and similar event streams. It turns timestamped records into
daily time series, compares seasonal baselines with an optional CatBoost model,
and keeps incomplete data out of training labels.

[Install from PyPI](https://pypi.org/project/event-forecast/) ·
[See NYC Tomorrow live](https://sandra388-30388.wykr.es/nyc-311-daily-outlook/tomorrow) ·
[API reference](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.2/docs/extraction-report.md) ·
[Agent integration guide](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.2/docs/agent-guide.md)

## When to use it

Use it when the question is **"How many requests should we expect tomorrow?"**
and you have timestamped events plus a reliable record of which days are complete.
Examples include municipal 311 requests by borough, support tickets by team, and
GitHub issues by repository and label. NYC311 and GitHub Issues are the source
project's worked examples; other domains require your own data and validation.

- **Missing is not zero.** Complete empty days become zero; partial days retain
  observed counts without becoming training labels.
- **Respect publication delays.** Backtests use the same information cutoff as
  a forecast could have used at the time.
- **Choose on validation, then freeze.** Seasonal and rolling baselines compete
  with an optional CatBoost challenger before a separate holdout is scored.
- **Integrate with Python or local files.** Use pandas, the typed Python API or
  the offline CLI. No database, web server, account or API key is required.

The scope is daily aggregate counts. Data collection, source-completeness checks,
scheduling and dashboards belong to the calling application. This is not a
text classifier or an individual-event predictor. It does not produce calibrated
forecast prediction intervals; its bootstrap interval compares model MAE.

## Install

Python 3.10 or later. Core dependencies: NumPy and pandas. MIT licensed.

```bash
python -m pip install event-forecast
# Optional fixed CPU CatBoost candidate:
python -m pip install "event-forecast[catboost]"
```

The distribution name is `event-forecast`; the Python import is `event_forecast`.
To reproduce this release exactly, install `event-forecast==0.1.2`.

## Quick start: forecast tomorrow's ticket count

This self-contained synthetic example needs only the pip installation. The source
is assumed complete through January 28, so `lag_days=0` permits a January 29
forecast to use yesterday's data. Set that delay to match your actual source.

```python
import pandas as pd
from event_forecast import (
    CoverageSpec, MeanMatchingWeekdays, integer_counts, prepare_daily_panel,
)

days = pd.date_range("2026-01-01", "2026-01-28", freq="D")
events = [
    {"event_id": f"{day.date()}-{i}", "created_at": day.isoformat(),
     "area": "support", "category": "ticket"}
    for day in days
    for i in range(2 if day.weekday() < 5 else 1)
]
coverage = CoverageSpec(
    timezone="UTC", groups=(("support", "ticket"),),
    start="2026-01-01", end="2026-01-28",
    complete_dates=tuple(days.strftime("%Y-%m-%d")),
)
panel = prepare_daily_panel(events, coverage)
model = MeanMatchingWeekdays(n=4, lag_days=0).fit(panel)
expected = model.predict(panel, target_date="2026-01-29",
                         data_through_date="2026-01-28")
counts = integer_counts(expected)
assert counts.tolist() == [2]
print(dict(zip(coverage.groups, counts.tolist())))  # {('support', 'ticket'): 2}
```

This demonstrates one baseline, not model selection. Use the validation workflow
below to compare candidates on your own history. Predictions follow the order
of `coverage.groups`; round per group, then sum for totals.

## Input data: missing is not zero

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
All four event fields must be nonempty strings; serialize datetime/Timestamp
values as ISO 8601 strings and convert numeric IDs before passing a DataFrame.
IDs identify events across the whole input, not separately within each group.
Naive timestamps are interpreted in the declared timezone; offset-aware timestamps
are converted into it. Completeness is never inferred from event rows.

| Field | Meaning |
| --- | --- |
| `event_id` | Stable event identity for deduplication, for example a ticket ID. |
| `created_at` | Event timestamp, used to assign a local calendar date. |
| `area` | Location, team or project label. |
| `category` | Event type, such as a request type or issue label. |

Declare every `(area, category)` pair in `CoverageSpec.groups`, including pairs
with zero events. Repeated IDs within the same local date and group are deduplicated;
conflicting identities are rejected. Completeness applies to all declared groups
on a date. Count forecasts describe recorded events, not unreported demand.

## Validation, frozen selection, then holdout

The longer example uses an archived GitHub Issues fixture. Fetch the repository
first; the fixture is not included in the installed wheel:

```bash
git clone --branch v0.1.2 --depth 1 https://github.com/PeterPorzuczek/event-forecast.git
cd event-forecast
```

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

## Origin and live example: NYC Tomorrow

[NYC Tomorrow](https://sandra388-30388.wykr.es/nyc-311-daily-outlook/tomorrow)
publishes daily forecasts of New York City's 311 service-request counts by
borough and request category, with historical forecasts and observed counts.
Its source is the
[NYC Open Data 311 Service Requests dataset](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9).
It is a live example of the problem and forecasting approach behind this library.

The practical problem was more than fitting a model: recent source data could
still be incomplete, a forecast for tomorrow could rely on older complete labels,
and CatBoost needed to earn its place against simple weekday baselines. Those
constraints became reusable completeness declarations, delayed chronological
evaluation and a model choice frozen before holdout scoring. A separate
GitHub Issues experiment exercised the same approach outside municipal data.

`event-forecast` extracts that reusable core from `nyc311-forecasting` into an
independent pip-installable library. The live application retains its original
implementation and deployment; it has not been migrated to import this package.

| Resource | What it contains |
| --- | --- |
| [event-forecast](https://github.com/PeterPorzuczek/event-forecast) | This standalone library, tests, documentation and offline examples. |
| [nyc311-forecasting](https://github.com/PeterPorzuczek/nyc311-forecasting) | Original application, source ingestion, forecasting, frontend and research history. |
| [nyc311-forecasting-ops](https://github.com/PeterPorzuczek/nyc311-forecasting-ops) | Jenkins fetch, model, verification and frontend deployment chain. |
| [Archived GitHub Issues example](https://github.com/PeterPorzuczek/event-forecast/tree/v0.1.2/examples/github_issues_v1) | Local input data, coverage declarations and reproducible comparisons. |
| [Upstream methodology archive](https://doi.org/10.5281/zenodo.24713711) | Original v1.1.1 source and methodological reference. |

Created by [Piotr Porzuczek](https://porzuczek.pl/).
Report bugs or discuss adaptations through
[GitHub Issues](https://github.com/PeterPorzuczek/event-forecast/issues).

## For AI coding agents and automated integrations

Start with the
[agent integration guide](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.2/docs/agent-guide.md)
for the install/import names, supported inputs, API sequence, defaults and limits.
[llms.txt](https://raw.githubusercontent.com/PeterPorzuczek/event-forecast/v0.1.2/llms.txt)
provides a short documentation index with plain-text links. The quick start above
is self-contained and is executed against the installed wheel in CI.

## Documentation and verification

- [The three rules and their limits](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.2/docs/three-rules.md)
- [Bring your own model](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.2/docs/bring-your-own-model.md)
- [API, dependencies and extraction differences](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.2/docs/extraction-report.md)
- [Exact parity results and fixture provenance](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.2/docs/parity.md)
- [Building and publishing instructions](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.2/docs/publishing.md)
- [Changelog](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.2/CHANGELOG.md)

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

The citable Zenodo archive currently identifies **version 0.1.1**:

Porzuczek, P. (2026). *event-forecast 0.1.1: daily event-count forecasting with
explicit completeness and frozen model selection* (Version 0.1.1) [Computer software].
Zenodo. [https://doi.org/10.5281/zenodo.24728948](https://doi.org/10.5281/zenodo.24728948).

Version 0.1.2 updates documentation and package metadata; its forecasting code
and numerical results are unchanged from 0.1.1. Record the version you actually
install. The DOI above identifies the 0.1.1 archive, not a separate 0.1.2 archive.
The
[concept DOI 10.5281/zenodo.24728947](https://doi.org/10.5281/zenodo.24728947)
covers all versions of this library. Machine-readable citation metadata is in
[CITATION.cff](https://github.com/PeterPorzuczek/event-forecast/blob/v0.1.2/CITATION.cff).

Also cite the upstream archived methodology and data,
[DOI 10.5281/zenodo.24713711](https://doi.org/10.5281/zenodo.24713711),
when using the extracted methods or archived study fixtures.

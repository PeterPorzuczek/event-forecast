# Extraction report, 0.1.3

The independent 0.1.1 library release is archived at
[DOI 10.5281/zenodo.24728948](https://doi.org/10.5281/zenodo.24728948).
Version 0.1.2 updates documentation and metadata without changing the forecasting
implementation. Its upstream methodology retains the separate DOI cited below.

Version 0.1.3 widens pandas support to major versions 2 and 3. The library is
an independent project without institutional affiliation. Forecasting algorithms
remain unchanged.

## Public API

All symbols below are imported from `event_forecast` unless qualified otherwise.

| Symbol | Contract |
| --- | --- |
| `CoverageSpec` | Frozen timezone, ordered groups, date span and complete dates; `from_json`/`to_json` perform no file I/O. |
| `prepare_daily_panel` | Build a dense daily panel; complete empty days are zero and incomplete labels stay NaN. |
| `ValidationError` | Typed invalid-data/configuration error, derived from ValueError. |
| `ModelingError` | Typed forecast/training failure, derived from ValueError. |
| `OptionalDependencyError` | Actionable missing-extra error, derived from ImportError. |
| `Model` | Runtime-checkable protocol: `fit(panel)` returns self; `predict(panel, target_date, data_through_date)` returns ordered expected counts. |
| `LastMatchingWeekday` | Last available matching weekday through the cutoff. |
| `MeanMatchingWeekdays` | Mean of up to n available matching weekdays; n=4 by default. |
| `RollingLevelMean` | Mean of an exact complete consecutive window; 28 days by default. |
| `CatBoostConfig` | Frozen settings for the optional archived CPU regressor, default seed 42, one thread and no holidays. |
| `CatBoostCountModel` | Shared count regressor with causal features and additive MAE or logarithmic Poisson offset. |
| `data_through_date` | Compute target date minus lag_days+1, with lag_days=2 by default. |
| `integer_counts` | Validate and half-up round nonnegative group forecasts to int64. |
| `ROUNDING_POLICY` | Stable identifier `nonnegative_round_half_up_per_group_v1`. |
| `Candidate` | Name a fresh custom-model factory and freeze its declared JSON parameters/baseline status. |
| `FoldPlan` | Immutable chronological validation and holdout dates, lag and refit policy. |
| `chronological_folds` | Reserve final whole dates: defaults 2x14 validation, 14 holdout, 28 minimum training days and 7-day refits. |
| `EvaluationResult` | Immutable scored records/metrics/phase; `.predictions` returns an independent DataFrame. |
| `evaluate` | Score a fresh-model factory on validation dates only. |
| `Selection` | Frozen decision, model definitions, scores, scope and truth digest, with safe JSON roundtrip. |
| `select` | Choose by validation MAE, requiring at least 2% gain for a challenger over the best baseline. |
| `HoldoutReport` | Separate scored comparisons linked to the frozen decision digest, with `.selected` access. |
| `holdout_report` | Verify each refit's definition against Selection, then score the reserved holdout without choosing a new winner. |
| `paired_mae_interval` | Paired circular date-block bootstrap of candidate-minus-reference MAE. |
| `__version__` | Package version `0.1.3`. |
| `io.read_events` | Read a local CSV while preserving string event IDs and labels. |
| `io.read_coverage` | Read an explicit local coverage JSON document. |
| `io.write_json` | Exclusively create a UTF-8 JSON file, refusing overwrites. |
| `io.save_model` | Save a fitted built-in baseline as JSON or CatBoost as native CBM plus JSON metadata. |
| `io.load_model` | Load only allowlisted formats, verify native checksum and feature names, never execute pickle. |
| `cli.main` | Local-file experiment entry point behind `event-forecast run`. |

Returned metrics contain MAE, RMSE, bias, WAPE and sample count. WAPE is a ratio
and is null when total observed count is zero. Group/date rows have equal MAE
weight; totals are sums of individually rounded group forecasts.

## Dependencies

Python >=3.10. Direct core runtime dependencies: `numpy>=1.24,<3` and
`pandas>=2.2.3,<4`. Optional runtime extra: `catboost>=1.2.10,<2`, imported only on
model fitting or native loading. Development test extra: `pytest>=8,<10`.
Build backend: `setuptools>=77` and `wheel`. Build/validation tools used by CI:
`build`, `twine`, `pytest`; local formatting uses `ruff`. They are not core runtime
requirements. Transitive dependencies are managed by each upstream package.
Application lockfiles are intentionally not copied into the library.
The pandas lower bound excludes releases that predate NumPy 2 compatibility;
the optional CatBoost lower bound is the version used for archived reproduction.

## Deliberately omitted

- Jenkins, runtime/process management, deployment and the ops repository: application orchestration.
- MongoDB, source fetching/revision admission and credentials: caller-owned acquisition/completeness.
- GitHub network exporter and live APIs: the package works entirely on caller-supplied local data.
- NYC categories, geographic maps, frontend and route handling: domain-specific application behavior.
- Git commit discovery, repository-root paths and internal artifact paths: a wheel must run anywhere.
- Pickle: replaced by allowlisted JSON and native CBM; arbitrary custom Python models own persistence.
- Tuning, dashboards and new models: outside the requested extraction.

## Differences from v1.1.1

1. Independent src-layout installable package and small typed API replace Config
   inheritance and the application experiment entry point. Neutral panel names are
   used throughout; there is no runtime NYC column rename layer.
2. Coverage is immutable and validated at its boundary. Archived `start_date` and
   `end_date` are accepted in coverage JSON alongside canonical `start`/`end`;
   conflicting aliases are rejected. Export metadata is ignored by coverage.
3. Explicit dense panel, complete-label, group-order, cutoff and candidate guards
   fail early. Insufficient split history raises an error rather than returning
   empty folds. Partial evaluation dates cannot silently disappear.
4. `evaluate` is validation-only; frozen Selection includes model configurations,
   validation truth digest and date/group scope. Holdout checks each new instance
   before fitting and refuses changed validation truth or model parameters.
   Mutable experiment dictionaries are replaced with frozen records. Custom-model
   declarations remain the caller's responsibility, not a sandbox guarantee.
5. CatBoost is lazy and optional. Failures are explicit exceptions; there is no
   infrastructure failure record or silent removal of a failed candidate. Seasonal
   baselines can still be run independently without installing the extra.
6. Holiday features default to none. Explicit `us_federal` preserves the original
   holiday calendar. Fixed GitHub experiment numeric settings/features are retained.
7. Baseline persistence is plain JSON; CatBoost uses CBM with JSON configuration,
   group order, fitted cutoff, feature names and checksum. All-zero models use JSON
   alone because the original algorithm fits no trees in that case. No pickle or
   automatic class import is allowed. Checksums detect corruption, not authenticity.
8. The local-file CLI uses the archived experiment defaults and a new output
   schema. It writes selection before holdout, refuses existing output directories
   and retains all successful candidate comparisons. Programmatic API parameters
   replace the old application configuration schema. The original configuration
   JSON is bundled as provenance, not interpreted as a new CLI configuration file.
9. With explicit user approval, the inherited unsigned-count bootstrap subtraction
   bug is corrected in this package and upstream v1.1.2. Python integer arithmetic
   preserves differences before floating aggregation; archived comparisons are unchanged. This is the
   sole intended numerical correction relative to v1.1.1. It is not model tuning.
10. Candidate rejection reason is named `challenger_gain_below_threshold` for
    custom models as well as CatBoost. Built-in candidate IDs, ranking/tie policy,
    2% rule, rounding, metric definitions and bootstrap sampling are preserved.
11. The CLI's saved final model is refitted on the supplied panel. For later
    predictions the caller still supplies a valid history and the required cutoff.
    No publication schedule, future network fetch or model registry is created.

v1.1.1 and its DOI remain the methodological reference. The user separately
authorized a versioned upstream repair after the inherited bug was reported;
neither the historical tag nor its archive is rewritten. The NYC deployment and
ops source are outside this work.

## Limits and open questions

- Version 0.1.1 was published to [PyPI](https://pypi.org/project/event-forecast/0.1.1/) on 2026-12-01;
  the publishing procedure and account setup are in [publishing.md](publishing.md).
- Completeness must come from the data owner. Retrospective CSVs do not recreate historical knowledge snapshots.
- Fixed-seed CatBoost metric parity is checked at absolute tolerance 1e-10; binary model bytes are not promised identical across platforms.
- The archived study introduced the level baseline after initial holdout inspection. Its comparisons remain exploratory.
- Floating arithmetic follows the existing numerical validation scale; integer counts beyond exact floating representation are not a high-precision arithmetic guarantee.

Exact reproduction values and data hashes are in [parity.md](parity.md) and
[fixture-provenance.json](fixture-provenance.json). Review findings and their
resolution are retained in [review-stop.md](review-stop.md).

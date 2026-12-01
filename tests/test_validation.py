from dataclasses import FrozenInstanceError, replace

import numpy as np
import pandas as pd
import pytest

from event_forecast import (
    CoverageSpec,
    prepare_daily_panel,
    LastMatchingWeekday,
    MeanMatchingWeekdays,
    RollingLevelMean,
    Candidate,
    chronological_folds,
    evaluate,
    select,
    holdout_report,
    Selection,
    ValidationError,
)


def panel():
    dates = pd.date_range("2026-01-01", periods=90).strftime("%Y-%m-%d").tolist()
    data = prepare_daily_panel([], CoverageSpec("UTC", [("a", "x")], dates[0], dates[-1], dates))
    data["count"] = data["observed_count"] = np.arange(90) % 7 + 10
    return data


def test_folds_and_frozen_selection_before_holdout(tmp_path):
    data = panel()
    folds = chronological_folds(data, min_train_days=28, folds=2, fold_days=7, holdout_days=14)
    assert len(folds.validation_dates) == 14 and len(folds.holdout) == 14
    assert max(folds.validation_dates) < min(folds.holdout)
    candidates = [LastMatchingWeekday, MeanMatchingWeekdays, RollingLevelMean]
    results = [evaluate(c, data, folds) for c in candidates]
    decision = select(results)
    path = tmp_path / "selection.json"
    path.write_bytes(decision.to_json().encode())
    saved = path.read_bytes()
    assert Selection.from_json(saved.decode()) == decision
    with pytest.raises(FrozenInstanceError):
        decision.selected_model = "changed"
    report = holdout_report(decision, data, candidates)
    assert path.read_bytes() == saved and decision.to_json().encode() == saved
    assert report.selection_digest == decision.digest
    with pytest.raises(ValidationError):
        select(report.comparisons)
    with pytest.raises(ValidationError):
        holdout_report(decision, data, [lambda: RollingLevelMean(days=7)])
    assert all(r.data_through_date < r.date for r in results[0].records)


def test_evaluation_truncates_fit_and_predict_inputs_and_checks_lag():
    data = panel()
    folds = chronological_folds(data, min_train_days=28, folds=1, fold_days=7, holdout_days=7)
    seen = []

    class Probe:
        def fit(self, panel):
            self.end = panel.date.max()
            return self

        def predict(self, panel, target_date, data_through_date):
            assert self.end <= data_through_date and panel.date.max() <= data_through_date
            seen.append((target_date, data_through_date))
            return np.array([10.0])

    result = evaluate(Candidate("probe", Probe), data, folds)
    assert len(seen) == 7 and result.metrics.n == 7
    with pytest.raises(ValidationError):
        evaluate(lambda: LastMatchingWeekday(lag_days=1), data, folds)


def test_selection_two_percent_rule_and_order_independent_ties():
    data = panel()
    folds = chronological_folds(data, folds=1, fold_days=7, holdout_days=7)
    base = evaluate(LastMatchingWeekday, data, folds)
    mean = evaluate(MeanMatchingWeekdays, data, folds)

    def score(result, mae):
        return replace(result, metrics=replace(result.metrics, mae=mae))

    challenger = replace(base, definition=replace(base.definition, name="custom", baseline=False))
    results = [score(base, 10), score(mean, 10), score(challenger, 9.9)]
    decision = select(results)
    assert decision.selected_model == "seasonal_naive"
    assert decision.reason == "challenger_gain_below_threshold"
    assert select(list(reversed(results))) == decision
    assert select([score(base, 10), score(challenger, 9.7)]).selected_model == "custom"


def test_incomplete_evaluation_label_rejected_not_omitted():
    data = panel()
    folds = chronological_folds(data, folds=1, fold_days=7, holdout_days=7)
    target = folds.validation_dates[0]
    data.loc[data.date == target, "count"] = np.nan
    data.loc[data.date == target, "complete"] = False
    with pytest.raises(ValidationError):
        evaluate(LastMatchingWeekday, data, folds)


def test_holdout_binds_every_refit_to_the_frozen_definition():
    data = panel()
    folds = chronological_folds(data, folds=1, fold_days=7, holdout_days=14)
    decision = select([evaluate(LastMatchingWeekday, data, folds)])
    calls = []

    def changing_factory():
        calls.append(1)
        model = LastMatchingWeekday()
        if len(calls) > 1:
            model.parameters = lambda: {"lag_days": 2, "changed_after_preflight": True}
            model.fit = lambda panel: pytest.fail("Changed definition must be rejected before fit")
        return model

    with pytest.raises(ValidationError, match="frozen"):
        holdout_report(decision, data, [changing_factory])

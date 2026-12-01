import csv
from pathlib import Path
from functools import lru_cache
from importlib.util import find_spec

import pytest

from event_forecast import (
    CoverageSpec,
    prepare_daily_panel,
    LastMatchingWeekday,
    MeanMatchingWeekdays,
    RollingLevelMean,
    chronological_folds,
    evaluate,
    select,
    holdout_report,
    paired_mae_interval,
)
from event_forecast import CatBoostCountModel

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@lru_cache
def example(name):
    folder = EXAMPLES / name
    spec = CoverageSpec.from_json((folder / "coverage.json").read_text(encoding="utf-8"))
    with (folder / "events.csv").open(encoding="utf-8", newline="") as stream:
        panel = prepare_daily_panel(csv.DictReader(stream), spec)
    return panel, chronological_folds(panel)


@lru_cache
def baseline_results(name):
    data, plan = example(name)
    candidates = [LastMatchingWeekday, MeanMatchingWeekdays, RollingLevelMean]
    validation = tuple(evaluate(c, data, plan) for c in candidates)
    selection = select(validation)
    return validation, selection, holdout_report(selection, data, candidates)


@pytest.mark.parity
def test_archived_github_issues_baselines_match_exactly():
    validation, selection, report = baseline_results("github_issues_v1")
    assert selection.plan.validation_dates[0] == "2026-09-20"
    assert selection.plan.validation_dates[-1] == "2026-10-17"
    assert selection.plan.holdout[0] == "2026-10-18" and selection.plan.holdout[-1] == "2026-10-31"
    assert selection.selected_model == "rolling_mean28"
    for result, absolute in zip(validation, [347, 277, 237], strict=True):
        assert result.metrics.mae == absolute / 56
    for result, absolute in zip(report.comparisons, [218, 199, 164], strict=True):
        assert result.metrics.mae == absolute / 28
        assert result.metrics.wape == absolute / 330


@pytest.mark.parity
def test_archived_category_level_mean_matches_exactly():
    validation, selection, report = baseline_results("github_categories")
    assert len(selection.groups) == 40
    assert validation[2].metrics.mae == 639 / 1120
    assert report.selected.metrics.mae == 357 / 560
    assert report.selected.metrics.wape == 357 / 504


@pytest.mark.parity
def test_archived_paired_circular_bootstrap_matches():
    _, _, report = baseline_results("github_issues_v1")
    comparison = paired_mae_interval(report.comparisons[2].predictions, report.comparisons[1].predictions)
    assert comparison["difference_mae"] == -1.25
    assert comparison["interval_95"] == pytest.approx([-2.2142857142857144, -0.2857142857142857], abs=1e-14)
    assert comparison["unique_bootstrap_differences"] == 53


@pytest.mark.parity
@pytest.mark.catboost
@pytest.mark.skipif(find_spec("catboost") is None, reason="optional CatBoost extra is not installed")
@pytest.mark.parametrize("dataset", ["github_issues_v1", "github_categories"])
def test_archived_catboost_with_fixed_seed_and_one_thread(dataset):
    data, plan = example(dataset)
    validation, _, _ = baseline_results(dataset)
    challenger = evaluate(CatBoostCountModel, data, plan)
    # This tolerance is below one rounded prediction error; it only permits
    # floating arithmetic variation, not a numerically different forecast.
    expected = 287 / 56 if dataset == "github_issues_v1" else 636 / 1120
    assert challenger.metrics.mae == pytest.approx(expected, abs=1e-10, rel=0)
    selected = select([*validation, challenger])
    assert selected.selected_model == "rolling_mean28"
    if dataset == "github_categories":
        assert selected.reason == "challenger_gain_below_threshold"
    else:
        report = holdout_report(selected, data, [RollingLevelMean, CatBoostCountModel])
        actual = report.comparisons[1].metrics
        assert actual.mae == pytest.approx(189 / 28, abs=1e-10, rel=0)
        assert actual.wape == pytest.approx(189 / 330, abs=1e-10, rel=0)

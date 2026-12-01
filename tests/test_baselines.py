import numpy as np
import pandas as pd
import pytest

from event_forecast import (
    LastMatchingWeekday,
    MeanMatchingWeekdays,
    RollingLevelMean,
    integer_counts,
    ValidationError,
    ModelingError,
)


def panel():
    return pd.DataFrame(
        dict(
            date=pd.date_range("2026-01-01", periods=35).strftime("%Y-%m-%d"),
            area="a",
            category="bug",
            count=np.arange(35),
            observed_count=np.arange(35),
            complete=True,
        )
    )


@pytest.mark.parametrize("factory", [LastMatchingWeekday, MeanMatchingWeekdays, RollingLevelMean])
def test_poison_after_cutoff_never_changes_predictions(factory):
    data = panel()
    model = factory().fit(data)
    before = model.predict(data, "2026-02-03", "2026-01-31")
    data.loc[data.date > "2026-01-31", ["count", "observed_count"]] = 10**12
    np.testing.assert_array_equal(before, model.predict(data, "2026-02-03", "2026-01-31"))
    with pytest.raises(ValidationError):
        model.predict(data, "2026-02-03", "2026-02-01")


def test_rolling_level_uses_exact_calendar_window_and_original_rounding():
    data = panel()
    model = RollingLevelMean().fit(data)
    assert model.predict(data, "2026-02-03", "2026-01-31").tolist() == [16.5]
    assert integer_counts(model.predict(data, "2026-02-03", "2026-01-31")).tolist() == [17]
    assert integer_counts([0, 0.49, 0.5, 1.5, 23.5, 24.49]).tolist() == [0, 0, 1, 2, 24, 24]
    assert integer_counts([0.5, 0.5]).sum() == 2


@pytest.mark.parametrize("bad", ["missing", "nan", "duplicate", "negative"])
def test_level_baseline_refuses_incomplete_window(bad):
    data = panel()
    model = RollingLevelMean().fit(data)
    if bad == "missing":
        data = data.drop(index=10)
    elif bad == "duplicate":
        data = pd.concat([data, data.iloc[[10]]])
    else:
        data.loc[10, "count"] = np.nan if bad == "nan" else -1
    with pytest.raises((ModelingError, ValidationError)):
        model.predict(data, "2026-02-03", "2026-01-31")


@pytest.mark.parametrize("bad", [[-1], [np.nan], [np.inf], [2**63]])
def test_invalid_predictions_rejected(bad):
    with pytest.raises(ModelingError):
        integer_counts(bad)

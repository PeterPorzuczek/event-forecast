from importlib.util import find_spec

import numpy as np
import pandas as pd
import pytest

from event_forecast import CatBoostConfig, CatBoostCountModel, ValidationError, data_through_date
from event_forecast._features import FeatureEngineer, calendar


def panel():
    return pd.DataFrame(
        dict(
            date=pd.date_range("2026-01-01", periods=60).strftime("%Y-%m-%d"),
            area="a",
            category="issue",
            count=np.arange(60) % 7 + 10,
            observed_count=np.arange(60) % 7 + 10,
            complete=True,
        )
    )


def test_holidays_default_off_and_training_uses_identical_cutoffs():
    config = CatBoostConfig()
    assert calendar("2026-12-25")["federal_holiday"] == 0
    assert calendar("2026-12-25", "us_federal")["federal_holiday"] == 1
    data = panel()
    fe = FeatureEngineer(config, (("a", "issue"),))
    frame = fe.training_frame(data)
    target = "2026-02-20"
    cutoff = data_through_date(target, config.lag_days)
    expected = fe.for_date(data, target, cutoff)
    actual = frame[frame.date == target].drop(columns="count").reset_index(drop=True)
    pd.testing.assert_frame_equal(actual, expected)
    data.loc[data.date > cutoff, ["count", "observed_count"]] = 10**12
    pd.testing.assert_frame_equal(expected, fe.for_date(data, target, cutoff))


@pytest.mark.catboost
@pytest.mark.skipif(find_spec("catboost") is None, reason="optional CatBoost extra is not installed")
def test_catboost_future_poison_invariance_and_training_cutoff_guard():
    data = panel()
    cutoff = "2026-02-19"
    target = "2026-02-22"
    model = CatBoostCountModel(CatBoostConfig(iterations=12)).fit(data[data.date <= cutoff])
    before = model.predict(data, target, cutoff)
    data.loc[data.date > cutoff, ["count", "observed_count"]] = 10**12
    np.testing.assert_array_equal(before, model.predict(data, target, cutoff))
    with pytest.raises(ValidationError):
        model.predict(data, "2026-02-20", "2026-02-17")

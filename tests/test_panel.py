import json

import pandas as pd
import pytest

from event_forecast import CoverageSpec, ValidationError, prepare_daily_panel


def coverage(**changes):
    return CoverageSpec(
        **dict(
            timezone="America/New_York",
            groups=(("TEAM_A", "Access"), ("TEAM_A", "OTHER")),
            start="2026-01-01",
            end="2026-01-03",
            complete_dates=("2026-01-01", "2026-01-02"),
            **changes,
        )
    )


def event(key="one", timestamp="2026-01-01T12:00:00", category="Access"):
    return dict(event_id=key, created_at=timestamp, area="TEAM_A", category=category)


def test_missing_is_not_zero_and_identity_deduplication():
    panel = prepare_daily_panel([event(), event(), event("two", "2026-01-03T12:00:00")], coverage())
    assert list(panel.columns) == ["date", "area", "category", "count", "observed_count", "complete"]
    assert panel["count"].iloc[:4].tolist() == [1, 0, 0, 0]
    assert panel["count"].iloc[4:].isna().all()
    assert panel.observed_count.tolist() == [1, 0, 0, 0, 1, 0]
    assert prepare_daily_panel([], coverage())["count"].iloc[:4].tolist() == [0, 0, 0, 0]


def test_dataframe_input_and_coverage_json_roundtrip():
    spec = coverage()
    assert CoverageSpec.from_json(spec.to_json()) == spec
    assert CoverageSpec.from_json(json.loads(spec.to_json())) == spec
    pd.testing.assert_frame_equal(
        prepare_daily_panel([event()], spec), prepare_daily_panel(pd.DataFrame([event()]), spec)
    )


@pytest.mark.parametrize(
    "bad",
    [
        [event(), event(timestamp="2026-01-02T12:00:00")],
        [event(category="Unknown")],
        [event(key="")],
        [event(timestamp=None)],
        [event(timestamp="2025-12-31T12:00:00")],
    ],
)
def test_typed_rejection_of_conflicting_or_undeclared_events(bad):
    with pytest.raises(ValidationError):
        prepare_daily_panel(bad, coverage())


@pytest.mark.parametrize(
    "instant,local_day",
    [
        ("2026-11-30T04:59:59Z", "2026-11-29"),
        ("2026-11-30T05:00:00Z", "2026-11-30"),
        ("2026-07-01T03:59:59Z", "2026-06-30"),
        ("2026-07-01T04:00:00Z", "2026-07-01"),
        ("2026-03-08T06:59:59Z", "2026-03-08"),
        ("2026-03-08T07:00:00Z", "2026-03-08"),
        ("2026-11-01T05:30:00Z", "2026-11-01"),
        ("2026-11-01T06:30:00Z", "2026-11-01"),
    ],
)
def test_calendar_boundaries_and_dst(instant, local_day):
    spec = CoverageSpec("America/New_York", [("TEAM_A", "Access")], local_day, local_day, [local_day])
    assert prepare_daily_panel([event(timestamp=instant)], spec)["count"].tolist() == [1]


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(start="2026-01-04"),
        dict(complete_dates=["2026-01-04"]),
        dict(groups=[("a", "b"), ("a", "b")]),
        dict(groups=[("a", "")]),
        dict(timezone="not-a-zone"),
    ],
)
def test_invalid_coverage_is_typed(kwargs):
    base = dict(timezone="UTC", groups=[("a", "b")], start="2026-01-01", end="2026-01-03", complete_dates=[])
    with pytest.raises(ValidationError):
        CoverageSpec(**(base | kwargs))

"""Causal seasonal and level baselines extracted from the archived implementation."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import numpy as np
import pandas as pd

from .coverage import as_date
from .errors import ModelingError
from .model import check_cutoff, nonnegative_int
from .panel import validate_panel


class MeanMatchingWeekdays:
    """Mean of up to n available matching weekdays through the declared cutoff."""

    is_baseline = True

    def __init__(self, n: int = 4, *, lag_days: int = 2) -> None:
        self.n = nonnegative_int(n, "n", 1)
        self.lag_days = nonnegative_int(lag_days, "lag_days")
        self.groups: tuple[tuple[str, str], ...] = ()

    @property
    def name(self) -> str:
        """Stable candidate identifier."""
        return f"weekday_mean{self.n}"

    def parameters(self) -> dict[str, Any]:
        """Return the serializable forecast definition, excluding fitted state."""
        return dict(n=self.n, lag_days=self.lag_days)

    def fit(self, panel: pd.DataFrame) -> MeanMatchingWeekdays:
        """Validate the panel and retain its declared group order."""
        self.groups = validate_panel(panel)
        return self

    def predict(self, panel: pd.DataFrame, target_date: str, data_through_date: str) -> np.ndarray:
        """Forecast without reading any counts after the declared cutoff."""
        check_cutoff(target_date, data_through_date, self.lag_days)
        if not self.groups:
            raise ModelingError("Fit the model before prediction")
        history = panel[(panel.date <= data_through_date) & (panel.date < target_date)]
        if validate_panel(history) != self.groups:
            raise ModelingError("Prediction group order differs from fitted group order")
        result = []
        for area, category in self.groups:
            series = (
                history[(history.area == area) & (history.category == category)]
                .dropna(subset=["count"])
                .sort_values("date")
            )
            same = series[series.date.map(lambda x: as_date(x).weekday() == as_date(target_date).weekday())]
            if same.empty:
                raise ModelingError(f"No available same-weekday history for {area}/{category}")
            result.append(float(np.mean(same["count"].tail(self.n))))
        return np.asarray(result)


class LastMatchingWeekday(MeanMatchingWeekdays):
    """Last available matching weekday through the declared cutoff."""

    def __init__(self, *, lag_days: int = 2) -> None:
        super().__init__(1, lag_days=lag_days)

    @property
    def name(self) -> str:
        """Stable archived candidate identifier."""
        return "seasonal_naive"

    def parameters(self) -> dict[str, Any]:
        """Return the serializable forecast definition."""
        return dict(lag_days=self.lag_days)


class RollingLevelMean:
    """Mean of an exact consecutive complete window ending at the cutoff."""

    is_baseline = True

    def __init__(self, days: int = 28, *, lag_days: int = 2) -> None:
        self.days = nonnegative_int(days, "days", 1)
        self.lag_days = nonnegative_int(lag_days, "lag_days")
        self.groups: tuple[tuple[str, str], ...] = ()

    @property
    def name(self) -> str:
        """Stable candidate identifier."""
        return f"rolling_mean{self.days}"

    def parameters(self) -> dict[str, Any]:
        """Return the serializable forecast definition."""
        return dict(days=self.days, lag_days=self.lag_days)

    def fit(self, panel: pd.DataFrame) -> RollingLevelMean:
        """Validate the panel and retain its group order."""
        self.groups = validate_panel(panel)
        return self

    def predict(self, panel: pd.DataFrame, target_date: str, data_through_date: str) -> np.ndarray:
        """Require every date in the window; never skip missing labels."""
        check_cutoff(target_date, data_through_date, self.lag_days)
        if not self.groups:
            raise ModelingError("Fit the model before prediction")
        cutoff = as_date(data_through_date)
        expected = {(cutoff - timedelta(days=i)).isoformat() for i in range(self.days)}
        history = panel[panel.date.isin(expected)]
        if validate_panel(history) != self.groups:
            raise ModelingError("Prediction group order differs from fitted group order")
        result = []
        for area, category in self.groups:
            series = history[(history.area == area) & (history.category == category)]
            values = series["count"].to_numpy(dtype=float)
            if (
                len(series) != self.days
                or set(series.date) != expected
                or not np.isfinite(values).all()
                or (values < 0).any()
            ):
                raise ModelingError(f"A complete {self.days} day window is required for {area}/{category}")
            result.append(float(np.mean(values)))
        return np.asarray(result)

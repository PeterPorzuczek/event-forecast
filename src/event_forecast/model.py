"""Model contract and information-cutoff helpers."""

from __future__ import annotations

from datetime import timedelta
from typing import Protocol, runtime_checkable

import numpy as np
import pandas as pd

from .coverage import as_date
from .errors import ValidationError


def nonnegative_int(value: int, name: str, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise ValidationError(f"{name} must be an integer >= {minimum}")
    return value


def data_through_date(target_date: str, lag_days: int = 2) -> str:
    """Return the latest available label date: target minus (lag_days + 1)."""
    nonnegative_int(lag_days, "lag_days")
    return (as_date(target_date) - timedelta(days=lag_days + 1)).isoformat()


def check_cutoff(target_date: str, through: str, lag_days: int) -> None:
    if as_date(through).isoformat() != data_through_date(target_date, lag_days):
        raise ValidationError("data_through_date must equal target_date - (lag_days + 1)")


@runtime_checkable
class Model(Protocol):
    """Fit an admitted panel and predict in its ordered (area, category) groups.

    predict returns nonnegative expected counts, before common integer rounding.
    Implementations must not use labels after data_through_date; causal training
    features must use the identical lag rule for each historical target.
    """

    def fit(self, panel: pd.DataFrame) -> Model:
        """Fit using only the supplied admitted history."""
        ...

    def predict(self, panel: pd.DataFrame, target_date: str, data_through_date: str) -> np.ndarray:
        """Return one expected count per ordered group using only the cutoff prefix."""
        ...

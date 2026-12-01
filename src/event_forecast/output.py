"""The archived integer count policy, applied once per group."""

from collections.abc import Sequence
import numpy as np

from .errors import ModelingError

ROUNDING_POLICY = "nonnegative_round_half_up_per_group_v1"


def integer_counts(expected: Sequence[float] | np.ndarray) -> np.ndarray:
    """Round nonnegative expected counts half-up; totals sum these rounded groups."""
    values = np.asarray(expected, dtype=float)
    if not np.isfinite(values).all() or (values < 0).any() or (values > 2**53 - 1).any():
        raise ModelingError("Invalid or unrepresentable expected event count")
    return np.floor(values + 0.5).astype(np.int64)

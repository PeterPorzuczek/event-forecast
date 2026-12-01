"""Chronological validation with the same information delay as prediction."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass
import hashlib
import json
from typing import Any, Literal

import numpy as np
import pandas as pd

from .coverage import as_date, date_range
from .errors import ValidationError, ModelingError
from .model import Model, data_through_date, nonnegative_int
from .output import integer_counts
from .panel import GROUP, validate_panel


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, indent=2, allow_nan=False)


@dataclass(frozen=True, slots=True)
class FoldPlan:
    """Immutable date folds and untouched holdout, with lag and refit policy."""

    folds: tuple[tuple[str, ...], ...]
    holdout: tuple[str, ...]
    min_train_days: int = 28
    lag_days: int = 2
    refit_days: int = 7

    def __post_init__(self) -> None:
        object.__setattr__(self, "folds", tuple(tuple(f) for f in self.folds))
        object.__setattr__(self, "holdout", tuple(self.holdout))
        for name in ("min_train_days", "refit_days"):
            nonnegative_int(getattr(self, name), name, 1)
        nonnegative_int(self.lag_days, "lag_days")
        if not self.folds or any(not f for f in self.folds) or not self.holdout:
            raise ValidationError("Nonempty validation folds and holdout are required")
        dates = self.validation_dates + self.holdout
        if dates != date_range(dates[0], dates[-1]):
            raise ValidationError("Validation then holdout must be consecutive, ordered and disjoint")

    @property
    def validation_dates(self) -> tuple[str, ...]:
        """Validation dates in chronological order."""
        return tuple(d for fold in self.folds for d in fold)


def chronological_folds(
    panel: pd.DataFrame,
    *,
    min_train_days: int = 28,
    folds: int = 2,
    fold_days: int = 14,
    holdout_days: int = 14,
    lag_days: int = 2,
    refit_days: int = 7,
) -> FoldPlan:
    """Reserve final holdout days after whole-date validation folds.

    The historical training prefix must contain at least min_train_days after
    applying the information delay. Insufficient history raises ValidationError.
    """
    validate_panel(panel)
    for name, value in [
        ("min_train_days", min_train_days),
        ("folds", folds),
        ("fold_days", fold_days),
        ("holdout_days", holdout_days),
    ]:
        nonnegative_int(value, name, 1)
    nonnegative_int(lag_days, "lag_days")
    values = sorted(panel.date.unique())
    needed = folds * fold_days + holdout_days
    if len(values) < needed + min_train_days + lag_days:
        raise ValidationError("Insufficient history for validation, holdout and information delay")
    chosen = values[-needed:-holdout_days]
    return FoldPlan(
        tuple(tuple(chosen[i : i + fold_days]) for i in range(0, len(chosen), fold_days)),
        tuple(values[-holdout_days:]),
        min_train_days,
        lag_days,
        refit_days,
    )


@dataclass(frozen=True, slots=True)
class Candidate:
    """Name a custom fresh-model factory; declare baseline status and JSON parameters.

    Built-in classes or zero-argument factories can be passed directly instead.
    For a custom model these parameters document the caller-owned configuration.
    """

    name: str
    factory: Callable[[], Model]
    baseline: bool = False
    parameters_json: str = "{}"

    def __post_init__(self) -> None:
        if (
            not isinstance(self.name, str)
            or not self.name.strip()
            or not callable(self.factory)
            or type(self.baseline) is not bool
        ):
            raise ValidationError("Candidate requires a name, factory and boolean baseline flag")
        try:
            data = json.loads(self.parameters_json)
            if not isinstance(data, dict):
                raise ValidationError("Candidate parameters must be a JSON object")
            object.__setattr__(self, "parameters_json", canonical(data))
        except (ValueError, TypeError) as exc:
            raise ValidationError("Invalid candidate JSON parameters") from exc


@dataclass(frozen=True, slots=True)
class ModelDefinition:
    """Serializable model identity, baseline status and immutable parameters."""

    name: str
    baseline: bool
    parameters_json: str


def create_candidate(value: Candidate | Callable[[], Model], lag_days: int) -> tuple[Model, ModelDefinition]:
    model = value.factory() if isinstance(value, Candidate) else value()
    if not isinstance(model, Model):
        raise ValidationError("Candidate must implement fit(panel) and predict(panel, target_date, data_through_date)")
    if getattr(model, "lag_days", lag_days) != lag_days:
        raise ValidationError("Model and evaluation must use identical lag_days")
    if isinstance(value, Candidate):
        definition = ModelDefinition(value.name, value.baseline, value.parameters_json)
    else:
        if not hasattr(model, "name") or not callable(getattr(model, "parameters", None)):
            raise ValidationError("Wrap custom model factories in Candidate with a stable name and parameters")
        definition = ModelDefinition(
            model.name, bool(getattr(model, "is_baseline", False)), canonical(model.parameters())
        )
    return model, definition


@dataclass(frozen=True, slots=True)
class Metrics:
    """Equal-weight group/day MAE, RMSE, bias and total-weighted WAPE."""

    mae: float
    rmse: float
    wape: float | None
    bias: float
    n: int


@dataclass(frozen=True, slots=True)
class Prediction:
    """One scored group/date forecast, preserving its information cutoff."""

    date: str
    area: str
    category: str
    y_true: int
    y_pred: int
    expected_count: float
    data_through_date: str


@dataclass(frozen=True, slots=True)
class EvaluationResult:
    """Immutable scored records; validation and holdout carry distinct phases."""

    definition: ModelDefinition
    phase: Literal["validation", "holdout"]
    plan: FoldPlan
    groups: tuple[tuple[str, str], ...]
    metrics: Metrics
    records: tuple[Prediction, ...]

    @property
    def predictions(self) -> pd.DataFrame:
        """Return a fresh DataFrame; editing it cannot alter the evaluation record."""
        return pd.DataFrame([asdict(r) for r in self.records])

    @property
    def truth_digest(self) -> str:
        """Hash the ordered scored truth, for matching candidate comparisons."""
        return hashlib.sha256(
            canonical([(r.date, r.area, r.category, r.y_true) for r in self.records]).encode()
        ).hexdigest()

    def to_dict(self) -> dict[str, Any]:
        """Return a serializable independent copy of the complete result."""
        return asdict(self)


def _evaluate(
    candidate: Candidate | Callable[[], Model],
    panel: pd.DataFrame,
    plan: FoldPlan,
    phase: Literal["validation", "holdout"],
    expected_definition: ModelDefinition | None = None,
) -> EvaluationResult:
    groups = validate_panel(panel)
    dates = plan.validation_dates if phase == "validation" else plan.holdout
    if not set(dates) <= set(panel.date):
        raise ValidationError("Evaluation dates are missing from the panel")
    records: list[Prediction] = []
    model: Model | None = None
    last_refit = None
    definition = None
    for target in dates:
        through = data_through_date(target, plan.lag_days)
        training = panel[panel.date <= through].copy()
        if training.date.nunique() < plan.min_train_days:
            raise ValidationError("Insufficient training dates after applying information delay")
        if model is None or (as_date(target) - last_refit).days >= plan.refit_days:
            fresh, new_definition = create_candidate(candidate, plan.lag_days)
            if expected_definition is not None and new_definition != expected_definition:
                raise ValidationError("Holdout model definition differs from the frozen Selection")
            if fresh is model or (definition is not None and definition != new_definition):
                raise ValidationError("Factory must return a fresh model with unchanged configuration")
            definition = new_definition
            model = fresh.fit(training)
            last_refit = as_date(target)
        expected = np.asarray(model.predict(training, target, through), dtype=float)
        if expected.shape != (len(groups),):
            raise ModelingError("Prediction must contain exactly one value per ordered group")
        predictions = integer_counts(expected)
        truth = panel[panel.date == target].set_index(GROUP)
        for (area, category), prediction, mean in zip(groups, predictions, expected, strict=True):
            label = truth.loc[(area, category)]
            actual = float(label["count"])
            if not label.complete or not np.isfinite(actual):
                raise ValidationError("Evaluation requires complete labels for every requested group and date")
            records.append(Prediction(target, area, category, int(actual), int(prediction), float(mean), through))
    actual = np.array([r.y_true for r in records], dtype=float)
    error = np.array([r.y_pred - r.y_true for r in records], dtype=float)
    metrics = Metrics(
        float(np.abs(error).mean()),
        float(np.sqrt(np.mean(error**2))),
        float(np.abs(error).sum() / actual.sum()) if actual.sum() else None,
        float(error.mean()),
        len(records),
    )
    return EvaluationResult(definition, phase, plan, groups, metrics, tuple(records))


def evaluate(candidate: Candidate | Callable[[], Model], panel: pd.DataFrame, plan: FoldPlan) -> EvaluationResult:
    """Evaluate chronological validation only, excluding holdout labels from training."""
    if not isinstance(plan, FoldPlan):
        raise ValidationError("An explicit FoldPlan is required")
    selection_panel = panel[panel.date < plan.holdout[0]].copy()
    return _evaluate(candidate, selection_panel, plan, "validation")

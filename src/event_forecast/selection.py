"""Frozen, serializable model selection performed before holdout scoring."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from typing import Any

import pandas as pd

from .errors import ValidationError
from .model import Model
from .validation import Candidate, EvaluationResult, FoldPlan, ModelDefinition, _evaluate, canonical, create_candidate


@dataclass(frozen=True, slots=True)
class ValidationScore:
    """A model definition and its validation MAE, frozen before holdout access."""

    definition: ModelDefinition
    mae: float


def _order(definition: ModelDefinition) -> tuple[int, str]:
    fixed = ["seasonal_naive", "weekday_mean4", "rolling_mean28", "catboost_poisson", "catboost_mae"]
    return (fixed.index(definition.name) if definition.name in fixed else len(fixed), definition.name)


@dataclass(frozen=True, slots=True)
class Selection:
    """Immutable model decision and validation provenance; no holdout metrics."""

    selected_model: str
    baseline: str
    reason: str
    improvement: float
    min_improvement: float
    scores: tuple[ValidationScore, ...]
    plan: FoldPlan
    groups: tuple[tuple[str, str], ...]
    validation_truth_digest: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "scores", tuple(self.scores))
        object.__setattr__(self, "groups", tuple(tuple(g) for g in self.groups))

    def to_json(self) -> str:
        """Serialize the decision; callers may save it before holdout evaluation."""
        return canonical(asdict(self))

    @classmethod
    def from_json(cls, text: str) -> Selection:
        """Load a JSON decision without executable deserialization."""
        try:
            data = json.loads(text)
            data["plan"] = FoldPlan(**data["plan"])
            data["scores"] = tuple(
                ValidationScore(ModelDefinition(**r["definition"]), r["mae"]) for r in data["scores"]
            )
            result = cls(**data)
            _validate_selection(result)
            return result
        except (KeyError, TypeError, ValueError) as exc:
            raise ValidationError("Invalid saved Selection") from exc

    @property
    def digest(self) -> str:
        """Stable SHA256 of the entire frozen JSON decision."""
        return hashlib.sha256(self.to_json().encode()).hexdigest()


def _decision(
    scores: tuple[ValidationScore, ...], threshold: float
) -> tuple[ValidationScore, ValidationScore, float, str]:
    baselines = [r for r in scores if r.definition.baseline]
    if not baselines:
        raise ValidationError("At least one valid baseline is required")

    def rank(r: ValidationScore) -> tuple[float, tuple[int, str]]:
        return round(r.mae, 10), _order(r.definition)

    base, best = min(baselines, key=rank), min(scores, key=rank)
    gain = (base.mae - best.mae) / base.mae if base.mae else 0.0
    reason = "lowest_selection_MAE"
    if not best.definition.baseline and gain < threshold:
        best, gain, reason = base, 0.0, "challenger_gain_below_threshold"
    return base, best, gain, reason


def _validate_selection(selection: Selection) -> None:
    if not math.isfinite(selection.min_improvement) or not 0 <= selection.min_improvement < 1:
        raise ValidationError("min_improvement must be in [0,1)")
    names = [r.definition.name for r in selection.scores]
    if (
        len(set(names)) != len(names)
        or not names
        or any(not math.isfinite(r.mae) or r.mae < 0 for r in selection.scores)
    ):
        raise ValidationError("Candidate names and finite nonnegative validation scores are required")
    base, best, gain, reason = _decision(selection.scores, selection.min_improvement)
    if (selection.selected_model, selection.baseline, selection.improvement, selection.reason) != (
        best.definition.name,
        base.definition.name,
        gain,
        reason,
    ):
        raise ValidationError("Saved selection does not follow its recorded validation rule")


def select(validation_results: Iterable[EvaluationResult], min_improvement: float = 0.02) -> Selection:
    """Freeze the best validation candidate; challengers must beat the best baseline by the threshold."""
    results = tuple(validation_results)
    if not results or any(not isinstance(r, EvaluationResult) or r.phase != "validation" for r in results):
        raise ValidationError("Selection accepts validation results only, never holdout results")
    first = results[0]
    if any((r.plan, r.groups, r.truth_digest) != (first.plan, first.groups, first.truth_digest) for r in results):
        raise ValidationError("Candidate validation dates, groups and observed values must match")
    scores = tuple(
        sorted((ValidationScore(r.definition, r.metrics.mae) for r in results), key=lambda r: _order(r.definition))
    )
    if not math.isfinite(min_improvement) or not 0 <= min_improvement < 1:
        raise ValidationError("min_improvement must be in [0,1)")
    base, best, gain, reason = _decision(scores, min_improvement)
    result = Selection(
        best.definition.name,
        base.definition.name,
        reason,
        gain,
        min_improvement,
        scores,
        first.plan,
        first.groups,
        first.truth_digest,
    )
    _validate_selection(result)
    return result


@dataclass(frozen=True, slots=True)
class HoldoutReport:
    """Holdout scores tied to a pre-existing frozen Selection digest."""

    selection_digest: str
    selected_model: str
    comparisons: tuple[EvaluationResult, ...]

    @property
    def selected(self) -> EvaluationResult:
        """Return the scored model chosen before holdout evaluation."""
        return next(r for r in self.comparisons if r.definition.name == self.selected_model)

    def to_dict(self) -> dict[str, Any]:
        """Return an independent JSON-compatible representation."""
        return asdict(self)


def holdout_report(
    selection: Selection, panel: pd.DataFrame, candidates: Iterable[Candidate | Callable[[], Model]]
) -> HoldoutReport:
    """Score recorded candidates on the reserved holdout without revising selection.

    The selected candidate must be present. Definitions, lag, group coverage and
    the recorded validation truth must match before holdout scoring begins.
    """
    if not isinstance(selection, Selection):
        raise ValidationError("Freeze a Selection before requesting a holdout report")
    _validate_selection(selection)
    digest = selection.digest
    candidates = tuple(candidates)
    definitions = [create_candidate(c, selection.plan.lag_days)[1] for c in candidates]
    known = {r.definition.name: r.definition for r in selection.scores}
    names = [d.name for d in definitions]
    if (
        selection.selected_model not in names
        or len(set(names)) != len(names)
        or any(known.get(d.name) != d for d in definitions)
    ):
        raise ValidationError(
            "Holdout candidates must match frozen validation definitions and include the selected model"
        )
    from .panel import validate_panel

    if validate_panel(panel) != selection.groups:
        raise ValidationError("Holdout panel group order differs from validation")
    truth = [
        (str(r.date), str(r.area), str(r.category), int(r.count))
        for day in selection.plan.validation_dates
        for area, category in selection.groups
        for r in panel[(panel.date == day) & (panel.area == area) & (panel.category == category)].itertuples()
    ]
    if hashlib.sha256(canonical(truth).encode()).hexdigest() != selection.validation_truth_digest:
        raise ValidationError("Validation observations changed after the selection was frozen")
    reports = tuple(
        _evaluate(c, panel, selection.plan, "holdout", definition)
        for c, definition in zip(candidates, definitions, strict=True)
    )
    if selection.digest != digest:
        raise ValidationError("Selection changed during holdout evaluation")
    return HoldoutReport(digest, selection.selected_model, reports)

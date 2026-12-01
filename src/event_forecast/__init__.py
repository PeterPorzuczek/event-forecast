"""Daily event forecasting with explicit coverage and causal information delays."""

from .coverage import CoverageSpec
from .errors import ModelingError, OptionalDependencyError, ValidationError
from .panel import prepare_daily_panel
from .baselines import LastMatchingWeekday, MeanMatchingWeekdays, RollingLevelMean
from .model import Model, data_through_date
from .output import integer_counts, ROUNDING_POLICY
from .validation import Candidate, FoldPlan, EvaluationResult, chronological_folds, evaluate
from .selection import Selection, HoldoutReport, select, holdout_report
from .comparison import paired_mae_interval
from .catboost_model import CatBoostConfig, CatBoostCountModel

__version__ = "0.1.3"
__all__ = ["CoverageSpec", "prepare_daily_panel", "ValidationError", "ModelingError", "OptionalDependencyError"]
__all__ += [
    "LastMatchingWeekday",
    "MeanMatchingWeekdays",
    "RollingLevelMean",
    "Model",
    "data_through_date",
    "integer_counts",
    "ROUNDING_POLICY",
]
__all__ += [
    "Candidate",
    "FoldPlan",
    "EvaluationResult",
    "chronological_folds",
    "evaluate",
    "Selection",
    "HoldoutReport",
    "select",
    "holdout_report",
]
__all__ += ["paired_mae_interval"]
__all__ += ["CatBoostConfig", "CatBoostCountModel"]

"""Optional CatBoost count model; importing this module does not import CatBoost."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
import pandas as pd

from ._features import FeatureEngineer, GROUP, CATEGORICAL
from .errors import ModelingError, OptionalDependencyError, ValidationError
from .model import check_cutoff, nonnegative_int
from .panel import validate_panel


def _catboost():
    try:
        from catboost import CatBoostRegressor, Pool
    except ImportError as exc:
        raise OptionalDependencyError('This candidate requires CatBoost. Install "event-forecast[catboost]".') from exc

    class CPUCountRegressor(CatBoostRegressor):
        def get_feature_importance(self, *args, **kwargs):
            kwargs.setdefault("thread_count", self.get_param("thread_count"))
            return super().get_feature_importance(*args, **kwargs)

    return CPUCountRegressor, Pool


@dataclass(frozen=True, slots=True)
class CatBoostConfig:
    """Fixed CPU model settings; defaults match the archived GitHub experiment.

    Holidays are disabled by default. Choose us_federal explicitly to enable
    the original holiday indicators. lag_days must match the evaluation plan.
    """

    lag_days: int = 2
    iterations: int = 100
    depth: int = 4
    learning_rate: float = 0.05
    l2_leaf_reg: float = 10.0
    loss: str = "MAE"
    feature_set: str = "seasonal"
    offset: bool = True
    min_feature_history_days: int = 28
    feature_schema: str = "v3"
    holiday_calendar: str = "none"
    seed: int = 42
    thread_count: int = 1

    def __post_init__(self) -> None:
        for name in ("iterations", "depth", "min_feature_history_days", "thread_count"):
            nonnegative_int(getattr(self, name), name, 1)
        nonnegative_int(self.lag_days, "lag_days")
        nonnegative_int(self.seed, "seed")
        if (
            self.depth > 10
            or not 0 < self.learning_rate <= 1
            or not np.isfinite(self.l2_leaf_reg)
            or self.l2_leaf_reg < 0
        ):
            raise ValidationError("Invalid CatBoost depth, learning rate or regularization")
        if (
            self.loss not in ("MAE", "Poisson")
            or self.feature_set not in ("legacy", "stationary", "seasonal")
            or type(self.offset) is not bool
        ):
            raise ValidationError("Invalid CatBoost loss, feature set or offset policy")
        if self.feature_schema not in ("v2", "v3") or self.holiday_calendar not in ("none", "us_federal"):
            raise ValidationError("Unknown feature schema or holiday calendar")


class CatBoostCountModel:
    """One shared causal count regressor across all declared area/category groups."""

    is_baseline = False

    def __init__(self, config: CatBoostConfig | None = None) -> None:
        self.config = config or CatBoostConfig()
        self.groups: tuple[tuple[str, str], ...] = ()
        self.fitted_through: str | None = None

    @property
    def name(self) -> str:
        """Stable archived candidate identifier."""
        return "catboost_" + self.config.loss.lower()

    @property
    def lag_days(self) -> int:
        """Availability delay used in historical feature construction and prediction."""
        return self.config.lag_days

    def parameters(self) -> dict[str, Any]:
        """Return the complete serializable model definition."""
        return asdict(self.config)

    def _matrix(self, frame: pd.DataFrame) -> pd.DataFrame:
        matrix = self.fe.matrix(frame)
        if self.config.feature_set != "legacy":
            matrix = matrix.drop(columns=["month", "year_sin", "year_cos", "history_days"])
        return matrix

    def _offset(self, frame: pd.DataFrame) -> np.ndarray:
        if not self.config.offset:
            return np.zeros(len(frame))
        level = frame.same_weekday_mean.to_numpy(dtype=float)
        if not np.isfinite(level).all():
            raise ModelingError("Count offset requires available weekday history")
        return np.log(np.maximum(level, 0.1)) if self.config.loss == "Poisson" else level

    def fit(self, panel: pd.DataFrame) -> CatBoostCountModel:
        """Fit admitted labels with causal features using the configured lag."""
        Regressor, Pool = _catboost()
        self.groups = validate_panel(panel)
        self.fe = FeatureEngineer(self.config, self.groups)
        frame = self.fe.training_frame(panel)
        frame = frame[(frame.history_days >= self.config.min_feature_history_days) & frame["count"].notna()]
        frame = frame.sort_values(["date", *GROUP]).reset_index(drop=True)
        if frame.empty:
            raise ModelingError("Insufficient count-model training labels")
        self.training_rows = len(frame)
        self.fitted_through = str(frame.date.max())
        self.columns = list(self._matrix(frame).columns)
        self.all_zero = bool((frame["count"] == 0).all())
        if not self.all_zero:
            cfg = self.config
            self.model = Regressor(
                loss_function=cfg.loss,
                iterations=cfg.iterations,
                depth=cfg.depth,
                learning_rate=cfg.learning_rate,
                l2_leaf_reg=cfg.l2_leaf_reg,
                thread_count=cfg.thread_count,
                random_seed=cfg.seed,
                task_type="CPU",
                has_time=True,
                allow_writing_files=False,
                verbose=False,
                allow_const_label=True,
                **({"boost_from_average": False} if cfg.offset else {}),
            )
            pool = Pool(
                self._matrix(frame),
                frame["count"].to_numpy(dtype=float),
                cat_features=[c for c in CATEGORICAL if c in self.columns],
                baseline=self._offset(frame) if cfg.offset else None,
                thread_count=cfg.thread_count,
            )
            self.model.fit(pool)
            self.feature_importance = dict(zip(self.columns, self.model.feature_importances_.tolist(), strict=True))
        else:
            self.feature_importance = {}
        return self

    def predict(self, panel: pd.DataFrame, target_date: str, data_through_date: str) -> np.ndarray:
        """Predict at the declared cutoff, rejecting weights trained beyond it."""
        check_cutoff(target_date, data_through_date, self.lag_days)
        if not self.fitted_through:
            raise ModelingError("Fit or load a model before prediction")
        if self.fitted_through > data_through_date:
            raise ValidationError("Model was fitted on labels after the requested data_through_date")
        available = panel[panel.date <= data_through_date]
        if validate_panel(available) != self.groups:
            raise ValidationError("Prediction group order differs from fitted group order")
        frame = self.fe.for_date(available, target_date, data_through_date)
        if self.all_zero:
            return np.zeros(len(frame))
        matrix = self._matrix(frame)[self.columns]
        margin = np.asarray(
            self.model.predict(matrix, prediction_type="RawFormulaVal", thread_count=self.config.thread_count),
            dtype=float,
        )
        margin += self._offset(frame)
        result = np.exp(margin) if self.config.loss == "Poisson" else np.maximum(margin, 0)
        if not np.isfinite(result).all() or (result < 0).any():
            raise ModelingError("Invalid count prediction scale")
        return result

"""Thin local I/O: JSON baselines and native CatBoost, never executable pickle."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd

from ._features import FeatureEngineer
from .baselines import LastMatchingWeekday, MeanMatchingWeekdays, RollingLevelMean
from .catboost_model import CatBoostConfig, CatBoostCountModel, _catboost
from .coverage import CoverageSpec, as_date
from .errors import ValidationError
from .model import Model
from .validation import canonical

_BASELINES = {
    "last_matching_weekday": LastMatchingWeekday,
    "mean_matching_weekdays": MeanMatchingWeekdays,
    "rolling_level_mean": RollingLevelMean,
}


def read_events(path: str | Path) -> pd.DataFrame:
    """Read an event CSV, preserving IDs and labels as strings."""
    with Path(path).open("r", encoding="utf-8", newline="") as stream:
        return pd.read_csv(stream, dtype=str, keep_default_na=False)


def read_coverage(path: str | Path) -> CoverageSpec:
    """Read a local explicit-coverage JSON document."""
    return CoverageSpec.from_json(Path(path).read_text(encoding="utf-8"))


def write_json(path: str | Path, document: Any) -> None:
    """Create a UTF-8 JSON file exclusively, without platform newline changes."""
    with Path(path).open("xb") as stream:
        stream.write((canonical(document) + "\n").encode("utf-8"))


def save_model(model: Model, directory: str | Path) -> None:
    """Save a fitted built-in model to a new directory; refuse overwrites.

    Custom models own their persistence. All-zero CatBoost candidates need only
    JSON, because the archived algorithm does not fit trees in that case.
    """
    kind = next((name for name, cls in _BASELINES.items() if type(model) is cls), None)
    if type(model) is CatBoostCountModel:
        kind = "catboost"
    if kind is None or not model.groups:
        raise ValidationError("Only fitted built-in models can be saved")
    if kind == "catboost" and not model.fitted_through:
        raise ValidationError("Fit the CatBoost model before saving")
    destination = Path(directory)
    destination.mkdir(parents=True, exist_ok=False)
    document = dict(format_version=1, kind=kind, parameters=model.parameters(), groups=model.groups)
    if kind == "catboost":
        document.update(
            fitted_through=model.fitted_through,
            columns=model.columns,
            all_zero=model.all_zero,
            training_rows=model.training_rows,
        )
        if not model.all_zero:
            native = destination / "model.cbm"
            model.model.save_model(str(native), format="cbm")
            document["sha256"] = hashlib.sha256(native.read_bytes()).hexdigest()
    write_json(destination / "model.json", document)


def load_model(directory: str | Path) -> Model:
    """Load only allowlisted JSON/native formats; never import a named class.

    A checksum detects damaged native files, not a malicious author. Custom
    Python objects and pickle files are not supported.
    """
    source = Path(directory)
    try:
        document = json.loads((source / "model.json").read_text(encoding="utf-8"))
        if not isinstance(document, dict) or document.get("format_version") != 1:
            raise ValidationError("Unsupported saved-model format")
        kind = document["kind"]
        if kind not in {*_BASELINES, "catboost"}:
            raise ValidationError("Unknown saved-model kind")
        groups = CoverageSpec("UTC", document["groups"], "2000-01-01", "2000-01-01", ()).groups
        if kind in _BASELINES:
            model = _BASELINES[kind](**document["parameters"])
            model.groups = groups
            return model
        config = CatBoostConfig(**document["parameters"])
        model = CatBoostCountModel(config)
        model.groups = groups
        model.fe = FeatureEngineer(config, groups)
        model.fitted_through = as_date(document["fitted_through"]).isoformat()
        model.columns = document["columns"]
        model.all_zero = document["all_zero"]
        model.training_rows = document["training_rows"]
        if (
            type(model.all_zero) is not bool
            or type(model.training_rows) is not int
            or model.training_rows < 1
            or not isinstance(model.columns, list)
            or not model.columns
            or any(not isinstance(c, str) for c in model.columns)
            or len(model.columns) != len(set(model.columns))
        ):
            raise ValidationError("Invalid native-model metadata")
        model.feature_importance = {}
        if not model.all_zero:
            native = source / "model.cbm"
            if hashlib.sha256(native.read_bytes()).hexdigest() != document.get("sha256"):
                raise ValidationError("Native-model checksum mismatch")
            Regressor, _ = _catboost()
            model.model = Regressor(thread_count=config.thread_count)
            model.model.load_model(str(native), format="cbm")
            if model.model.feature_names_ != model.columns:
                raise ValidationError("Native feature names disagree with JSON metadata")
        return model
    except (KeyError, TypeError, ValueError) as exc:
        raise ValidationError(f"Invalid saved model: {exc}") from exc

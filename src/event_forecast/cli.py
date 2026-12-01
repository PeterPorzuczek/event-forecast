"""Optional local-file experiment command; no network or repository assumptions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from . import (
    CatBoostCountModel,
    LastMatchingWeekday,
    MeanMatchingWeekdays,
    RollingLevelMean,
    chronological_folds,
    evaluate,
    holdout_report,
    prepare_daily_panel,
    select,
)
from .io import read_coverage, read_events, save_model, write_json


def main(argv: Sequence[str] | None = None) -> int:
    """Run the bundled experiment policy on caller-provided local input files."""
    parser = argparse.ArgumentParser(prog="event-forecast")
    subcommands = parser.add_subparsers(dest="command", required=True)
    run = subcommands.add_parser("run", help="Validate, freeze selection, then score holdout")
    run.add_argument("--events", type=Path, required=True)
    run.add_argument("--coverage", type=Path, required=True)
    run.add_argument("--output", type=Path, required=True)
    run.add_argument("--catboost", action="store_true", help="Include the optional fixed MAE challenger")
    args = parser.parse_args(argv)
    panel = prepare_daily_panel(read_events(args.events), read_coverage(args.coverage))
    plan = chronological_folds(panel)
    candidates = [LastMatchingWeekday, MeanMatchingWeekdays, RollingLevelMean]
    if args.catboost:
        candidates.append(CatBoostCountModel)
    results = [evaluate(candidate, panel, plan) for candidate in candidates]
    selection = select(results)
    args.output.mkdir(parents=True, exist_ok=False)
    # Persist the decision before the first holdout score is computed.
    write_json(args.output / "selection.json", json.loads(selection.to_json()))
    write_json(args.output / "validation.json", [result.to_dict() for result in results])
    report = holdout_report(selection, panel, candidates)
    write_json(args.output / "holdout.json", report.to_dict())
    for result in report.comparisons:
        result.predictions.to_csv(args.output / f"{result.definition.name}_holdout.csv", index=False)
    chosen = next(candidate for candidate in candidates if candidate().name == selection.selected_model)
    save_model(chosen().fit(panel), args.output / "model")
    print(f"Selected {selection.selected_model}; holdout MAE {report.selected.metrics.mae:.6f}")
    return 0

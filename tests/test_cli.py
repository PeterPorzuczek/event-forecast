import json
from pathlib import Path

import pytest

from event_forecast import Selection
from event_forecast import cli


def test_cli_persists_decision_before_even_a_failed_holdout(tmp_path, monkeypatch):
    fixture = Path(__file__).resolve().parents[1] / "examples/github_issues_v1"
    output = tmp_path / "run"

    def fail_after_check(selection, panel, candidates):
        saved = Selection.from_json((output / "selection.json").read_text())
        assert saved == selection
        assert not (output / "holdout.json").exists()
        raise RuntimeError("deliberate holdout failure")

    monkeypatch.setattr(cli, "holdout_report", fail_after_check)
    with pytest.raises(RuntimeError, match="deliberate holdout failure"):
        cli.main(
            [
                "run",
                "--events",
                str(fixture / "events.csv"),
                "--coverage",
                str(fixture / "coverage.json"),
                "--output",
                str(output),
            ]
        )
    assert json.loads((output / "selection.json").read_text())["selected_model"] == "rolling_mean28"

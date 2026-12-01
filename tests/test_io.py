import json
from importlib.util import find_spec

import numpy as np
import pandas as pd
import pytest

from event_forecast import (
    LastMatchingWeekday,
    MeanMatchingWeekdays,
    RollingLevelMean,
    CatBoostConfig,
    CatBoostCountModel,
    ValidationError,
)
from event_forecast.io import save_model, load_model


def test_event_reader_rejects_url_inputs_without_network(monkeypatch):
    import urllib.request
    from event_forecast.io import read_events

    def network_forbidden(*args, **kwargs):
        pytest.fail("A local-file reader must never attempt a network request")

    monkeypatch.setattr(urllib.request, "urlopen", network_forbidden)
    with pytest.raises(OSError):
        read_events("https://example.invalid/events.csv")


def panel():
    values = np.arange(60) % 7 + 10
    return pd.DataFrame(
        dict(
            date=pd.date_range("2026-01-01", periods=60).strftime("%Y-%m-%d"),
            area="a",
            category="issue",
            count=values,
            observed_count=values,
            complete=True,
        )
    )


@pytest.mark.parametrize("factory", [LastMatchingWeekday, MeanMatchingWeekdays, RollingLevelMean])
def test_baseline_json_roundtrip_and_no_overwrite(tmp_path, factory):
    data = panel()
    model = factory().fit(data)
    directory = tmp_path / "model"
    save_model(model, directory)
    assert sorted(p.name for p in directory.iterdir()) == ["model.json"]
    restored = load_model(directory)
    np.testing.assert_array_equal(
        model.predict(data, "2026-03-04", "2026-03-01"), restored.predict(data, "2026-03-04", "2026-03-01")
    )
    with pytest.raises(FileExistsError):
        save_model(model, directory)


def test_loading_rejects_executable_or_unknown_model_types(tmp_path):
    directory = tmp_path / "model"
    save_model(LastMatchingWeekday().fit(panel()), directory)
    path = directory / "model.json"
    document = json.loads(path.read_text())
    document["kind"] = "os.system"
    document["call"] = "touch owned"
    path.write_text(json.dumps(document))
    with pytest.raises(ValidationError):
        load_model(directory)
    assert not (tmp_path / "owned").exists()


@pytest.mark.catboost
@pytest.mark.skipif(find_spec("catboost") is None, reason="optional CatBoost extra is not installed")
def test_native_catboost_roundtrip_and_checksum(tmp_path):
    data = panel()
    model = CatBoostCountModel(CatBoostConfig(iterations=12)).fit(data)
    directory = tmp_path / "model"
    save_model(model, directory)
    assert sorted(p.name for p in directory.iterdir()) == ["model.cbm", "model.json"]
    restored = load_model(directory)
    np.testing.assert_array_equal(
        model.predict(data, "2026-03-04", "2026-03-01"), restored.predict(data, "2026-03-04", "2026-03-01")
    )
    with (directory / "model.cbm").open("ab") as stream:
        stream.write(b"corrupted")
    with pytest.raises(ValidationError, match="checksum"):
        load_model(directory)

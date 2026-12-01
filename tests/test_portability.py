import ast
import importlib.metadata
import os
from pathlib import Path
import subprocess
import sys

import event_forecast


def test_import_and_baseline_without_catboost_or_infrastructure():
    code = """
import sys
class DenyOptional:
    def find_spec(self, fullname, *args):
        if fullname.split('.')[0] in {'catboost', 'requests', 'pymongo', 'nyc311'}:
            raise ImportError('blocked optional dependency')
sys.meta_path.insert(0, DenyOptional())
from event_forecast import CatBoostCountModel, OptionalDependencyError
assert 'catboost' not in sys.modules
try:
    CatBoostCountModel().fit(None)
except OptionalDependencyError as exc:
    assert 'event-forecast[catboost]' in str(exc)
else:
    raise AssertionError('missing actionable optional-dependency error')
"""
    subprocess.run([sys.executable, "-c", code], check=True)


def test_package_has_no_network_or_application_imports():
    forbidden = {"requests", "pymongo", "nyc311", "subprocess", "pickle", "socket", "urllib", "http", "git"}
    package = Path(event_forecast.__file__).parent
    for path in package.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [name.name.split(".")[0] for name in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [(node.module or "").split(".")[0]]
            else:
                continue
            assert forbidden.isdisjoint(names), path.name
        assert "__file__" not in path.read_text(encoding="utf-8"), path.name


def test_core_ci_environment_is_really_without_catboost():
    if os.environ.get("EVENT_FORECAST_EXTRA") == "core":
        import importlib.util

        assert importlib.util.find_spec("catboost") is None


def test_installed_metadata_has_only_two_core_dependencies():
    requirements = importlib.metadata.requires("event-forecast")
    core = [r.split(";")[0].strip().lower() for r in requirements if ";" not in r]
    assert len(core) == 2
    assert any(r.startswith("numpy") for r in core)
    assert any(r.startswith("pandas") for r in core)

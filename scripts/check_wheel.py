"""Build-environment helper: install a wheel in a clean venv and run README code."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile
import venv
import zipfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--catboost", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    (wheel,) = (root / "dist").glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        assert "event_forecast/py.typed" in archive.namelist()
        assert not any(name.startswith(("nyc311/", "tests/", "examples/")) for name in archive.namelist())
    snippets = re.findall(r"```python\n(.*?)```", (root / "README.md").read_text(encoding="utf-8"), re.S)
    assert len(snippets) == 3  # Forecast quick start, completeness, frozen selection.
    with tempfile.TemporaryDirectory(prefix="event-forecast-wheel-") as temporary:
        environment = Path(temporary) / "environment"
        venv.create(environment, with_pip=True)
        python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        requirement = str(wheel) + ("[catboost]" if args.catboost else "")
        subprocess.run([str(python), "-m", "pip", "install", requirement], check=True)
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        assertion = (
            f"import importlib.util; assert (importlib.util.find_spec('catboost') is not None) is {args.catboost!r}"
        )
        subprocess.run([str(python), "-I", "-c", assertion], check=True, env=env)
        # -I rules out the checkout, current directory and inherited PYTHONPATH.
        # Keep fixture paths valid while redirecting the example's saved decision
        # into its temporary work directory to avoid changing the checkout.
        fixture_path = str(root / "examples/github_issues_v1")
        code = "\n\n".join(snippets).replace('Path("examples/github_issues_v1")', f"Path({fixture_path!r})")
        subprocess.run([str(python), "-I", "-c", code], cwd=temporary, check=True, env=env)
        subprocess.run(
            [
                str(python),
                "-I",
                "-c",
                "import event_forecast; from pathlib import Path; "
                f"assert Path(event_forecast.__file__).resolve().is_relative_to(Path({str(environment)!r}).resolve())",
            ],
            check=True,
            env=env,
        )


if __name__ == "__main__":
    main()

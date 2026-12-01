# Build and release instructions

No release has been uploaded to PyPI or TestPyPI as part of this extraction.
On 2026-12-01, the [PyPI JSON endpoint](https://pypi.org/pypi/event-forecast/json)
returned HTTP 404. The working name appears available; this is not a reservation.
Recheck it before any later publication. If it has become unavailable, discuss a
new name instead of silently publishing under another one.

From a clean checkout, use an isolated virtual environment:

```bash
python -m pip install ".[test,catboost]" build twine
python -m pytest
python -m build
python -m twine check dist/*
python scripts/check_wheel.py
python scripts/check_wheel.py --catboost
```

`python -m build` builds the sdist and a wheel from that sdist. CI runs the same
distribution checks on every OS/Python/extra combination. The wheel contains only
the package and metadata; the sdist also carries the documentation, tests, scripts
and bundled offline fixtures. No lockfile constrains a consuming application.

Only after explicit release authorization, use your own PyPI/TestPyPI credentials
or configure trusted publishing. Standard Twine commands for that future step are
`python -m twine upload --repository testpypi dist/*` and
`python -m twine upload dist/*`. These are instructions, not CI actions. The
workflow has read-only repository permissions and contains no publishing job.

See the official [PyPA packaging tutorial](https://packaging.python.org/en/latest/tutorials/packaging-projects/)
for account and trusted-publishing setup. Do not assign the upstream Zenodo DOI
to this package; a separate archive would require its own record.

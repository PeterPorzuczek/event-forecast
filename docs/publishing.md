# Build and release instructions

Version 0.1.3 allows pandas 2 and 3. Forecasting algorithms are unchanged.
The library has independent author metadata without institutional affiliation.
Its version DOI is https://doi.org/10.5281/zenodo.24732625. The previous
0.1.2 version is archived at https://doi.org/10.5281/zenodo.24732506.
Existing PyPI files and published archival files are never replaced.

Version 0.1.2 updates the README, discovery metadata, project links and integration
documentation. The forecasting implementation and dependencies are unchanged.
Its [PyPI page](https://pypi.org/project/event-forecast/0.1.2/) uses the README
from this release. The 0.1.1 Zenodo DOI below remains specific to that archive.
It was published on 2026-12-01 through
[this workflow run](https://github.com/PeterPorzuczek/event-forecast/actions/runs/46743234982).
The [GitHub release](https://github.com/PeterPorzuczek/event-forecast/releases/tag/v0.1.2)
includes the exact PyPI distributions, SHA256 sums and a public-index installation
verification report. The core install, all three README examples, CLI, CatBoost
extra and dependency check passed in a fresh environment.

Version 0.1.1 was published to [PyPI](https://pypi.org/project/event-forecast/0.1.1/)
on 2026-12-01 through [this workflow run](https://github.com/PeterPorzuczek/event-forecast/actions/runs/46723706826).
The GitHub repository is public. The earlier GitHub-only v0.1.0
tag and release assets remain unchanged. Forecasting code is identical apart
from the package version string.

## Build and verify locally

From a clean checkout, use an isolated virtual environment and an empty `dist/`:

```bash
python -m pip install ".[test,catboost]" build twine
python -m pytest
python -m build
python -m twine check dist/*
python scripts/check_wheel.py
python scripts/check_wheel.py --catboost
```

`python -m build` builds the sdist and a wheel from that sdist. CI checks the
distributions on Linux, Windows and macOS with Python 3.10 through 3.13, both
with and without CatBoost. The wheel contains only the package and metadata;
the sdist also carries documentation, tests, scripts and offline fixtures.
No lockfile constrains a consuming application.

## Configured Trusted Publisher

The PyPI project's [Publishing settings](https://pypi.org/manage/project/event-forecast/settings/publishing/)
contain an active GitHub publisher with these exact values:

| Field | Value |
| --- | --- |
| PyPI project name | `event-forecast` |
| Owner | `PeterPorzuczek` |
| Repository | `event-forecast` |
| Workflow filename | `publish.yml` |
| Environment | `pypi` |

The repository's `pypi` environment permits deployment from `v*` tags only.
The first successful upload created the PyPI project and converted the pending
publisher to an active one. Later releases use the same publisher; do not create
another pending publisher for this project.
See the official [PyPI setup guide](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).

## Release

Update the version in `pyproject.toml`, `src/event_forecast/__init__.py` and
`CITATION.cff`, update the changelog and versioned documentation links, and wait
for CI. A prior version's DOI must stay attached to that version, not be copied
as the DOI of a new release. To optionally test the publication workflow without
uploading:

```bash
gh workflow run publish.yml --ref main -f publish=false
```

After the checks pass, tag that commit with the exact package version and run
the following commands, replacing `v0.1.3` with the new release version:

```bash
git tag v0.1.3
git push origin v0.1.3
gh workflow run publish.yml --ref v0.1.3 -f publish=true
```

Pushing a tag alone does not publish. The workflow rebuilds and tests both
distributions before its separate upload job runs. Uploads require a matching
`v<version>` tag, the `pypi` environment and a configured Trusted Publisher.
Only the upload job has `id-token: write`; no long-lived PyPI token is stored.
PyPA's publish action includes provenance attestations. A dry run skips upload.
See the official [PyPI publishing guide](https://docs.pypi.org/trusted-publishers/using-a-publisher/).

After publication, verify the version and hashes through the
[PyPI JSON API](https://pypi.org/pypi/event-forecast/json), then install from
PyPI in a fresh environment and run the README examples. Attach the exact
uploaded distributions to the corresponding GitHub release.

Never reuse or move a published version tag. Do not assign the upstream Zenodo
DOI to this package.

## Zenodo archive

The independent 0.1.1 library release is archived at
[DOI 10.5281/zenodo.24728948](https://doi.org/10.5281/zenodo.24728948).
The [concept DOI 10.5281/zenodo.24728947](https://doi.org/10.5281/zenodo.24728947)
identifies all versions of this library. Use the version DOI for reproducible results.

The single `event-forecast-0.1.1.zip` archive contains all 52 tracked source files
from commit `c5d2957a3d4fc14eca86a02c41cb764a7aebfaa5`, byte-for-byte, plus a
`release-artifacts/` directory with the exact PyPI wheel and sdist, their SHA256
manifest, the public-index installation verification report and an archive manifest.
The public Zenodo download was compared with the prepared archive and is identical.
Its SHA256 is `85a293aa418fb8c8023ec46d5c1d74e9733dd89d123fa1c137fca55705370e0c`.

The record is public, has resource type Software and license MIT, and relates the
library to its GitHub/PyPI release and the upstream methodology DOI. Subsequent
archives should be created as new versions of this library's Zenodo record so
the concept DOI continues to identify the same project.

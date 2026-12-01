# Changelog

## 0.1.3 (2026-12-01)

- Allow pandas 3 while retaining pandas 2 support and Python 3.10 compatibility.
- Add explicit pandas 3 CI jobs on Linux, Windows and macOS with and without CatBoost.
- Remove institutional affiliation from the independent library citation metadata.
- Normalize personal Git contact metadata without changing historical source trees.
- Keep forecasting algorithms and archived evaluation settings unchanged.

## 0.1.2 (2026-12-01)

- Explain daily ticket, issue and service-request forecasting with a self-contained
  quick start, input contract and links to the NYC Tomorrow live application.
- Document the origin of the extracted library and link its original application,
  operations repository, data source, archived study and author.
- Add PyPI keywords, audience/topic classifiers and descriptive project links;
  distinguish the library's 0.1.1 DOI from the upstream methodology DOI.
- Add an agent integration guide and `llms.txt` documentation index, included in
  the sdist. Execute all three README Python examples in distribution checks.
- Forecasting algorithms, dependency requirements and numerical results are
  unchanged. The only runtime edit is the package version string.

## 0.1.1 (2026-12-01)

- Publish the first [PyPI release](https://pypi.org/project/event-forecast/0.1.1/) and document installation with
  `pip install event-forecast` and the optional `catboost` extra.
- Add a manually dispatched, tag-checked Trusted Publishing workflow with
  distribution tests, a separate OIDC upload job and PyPI attestations.
- Make the GitHub repository public. Preserve the existing v0.1.0 tag and assets.
- Archive version 0.1.1 on Zenodo with its own
  [DOI 10.5281/zenodo.24728948](https://doi.org/10.5281/zenodo.24728948),
  including the exact tagged source, published distributions and verification report.
- Forecasting code and numerical results are unchanged from 0.1.0;
  the only runtime edit is the package version string.

## 0.1.0 (2026-12-01)

Initial standalone extraction from `nyc311-forecasting` v1.1.1,
[DOI 10.5281/zenodo.24713711](https://doi.org/10.5281/zenodo.24713711).

- Explicit-coverage daily panels, causal seasonal and level baselines, original
  integer rounding and paired circular block bootstrap.
- Chronological evaluation, immutable JSON selection and separate holdout reports.
- Optional lazy CatBoost with causal neutral-column features and opt-in holidays.
- JSON/native CBM model persistence replacing executable pickle.
- Library packaging, offline CLI, archived parity fixtures and cross-platform CI.
- No changes to the running NYC deployment; extraction remains a separate package.
- After the initial extraction, an inherited unsigned-count subtraction bug was
  fixed with explicit user approval in both projects (upstream v1.1.2). Bootstrap
  errors now preserve Python integer subtraction before floating aggregation;
  archived example metrics are unchanged, including unit errors above 2^53.

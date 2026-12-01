# Offline fixtures

These are unchanged data files from `nyc311-forecasting` v1.1.1, archived at
[DOI 10.5281/zenodo.24713711](https://doi.org/10.5281/zenodo.24713711).
File hashes are recorded in [fixture-provenance.json](../docs/fixture-provenance.json).

- `github_issues_v1`: public issue-creation event totals for two repositories.
- `github_categories`: forty repository/category series from ten repositories;
  category labels describe extraction time, not historical label states.
- `github_level_experiment.json`: original application configuration retained as
  provenance; use the neutral Python API documented in the README to run the new library.

The manifests retain source URLs, dates and acquisition evidence. No network
exporter runs when importing, installing or testing the package. External data
retain their source terms; the MIT license covers the software extraction.

These snapshots are retrospective. Their explicit coverage declarations are
inputs to the experiment, not evidence that a different live feed is complete.

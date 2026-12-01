# Standalone event-forecast implementation plan

**Goal:** Extract the supplied v1.1.1 methodology into an independent 0.1.0 library without modifying either source repository or the running deployment.

**Architecture:** A src-layout package owns coverage validation, neutral panel preparation, cutoff-aware baselines and causal CatBoost features, immutable validation/selection records, paired comparisons, and safe JSON/native model persistence. Network export and application orchestration are excluded. Core depends only on NumPy and pandas; CatBoost is optional and lazy. Public functions return values, with filesystem work confined to I/O and CLI modules.

**Spec:** User attachment dated 2026-12-01 plus the explicit instruction to pull latest source changes and leave original code unchanged.

**Reference:** v1.1.1 is 8cd0d97095b7eacf4df6edaf00804d82ab3de035. Read-only source checkout after pull is b8b5ba1. Relevant extraction modules do not differ between these revisions. Source environment: Python3.12.3, NumPy2.1.3, pandas2.2.3, CatBoost1.2.10. PyPI event-forecast JSON endpoint returned404 on2026-12-01; this is a name check, not a reservation.

## Decisions

- `CoverageSpec` is immutable; its JSON reader accepts archived start_date/end_date as well as canonical start/end and rejects conflicting values. Explicit groups are never expanded or assigned an implicit OTHER.
- Baselines infer group order from a validated prepared panel at fit. Predictions enforce target minus lag_days+1; evaluation also truncates training to that cutoff. Built-in CatBoost refuses prediction with weights fitted after the requested cutoff.
- `chronological_folds` returns an immutable FoldPlan. `evaluate` returns validation-only immutable records; `select` rejects holdout records and freezes scores, scope, lag/refit policy and model specifications. `holdout_report` only scores dates after validation and checks the requested model definitions against the frozen record. The CLI writes selection.json before any holdout scoring.
- Candidate names retain neutral archived identifiers (seasonal_naive, weekday_mean4, rolling_mean28, catboost_mae). Public baseline classes have descriptive names. CatBoost feature names/column order retain their numeric meaning with neutral group/count columns; holiday flags default off.
- Save baselines as allowlisted JSON. CatBoost uses JSON metadata and its native CBM file; no dynamic imports or executable serialization on load.
- Bundle byte-identical GitHub event/coverage files and record hashes. Runtime dependencies use ranges; parity evidence records actual versions. Baselines must match exact archived rational metrics; CatBoost tolerance is documented and never tuned to mask differences.
- Create a private GitHub repository after local verification; run the requested24-cell OS/Python/extra CI matrix there. No PyPI/TestPyPI upload or Jenkins action.
- If extraction reveals an original bug or ambiguity, stop and describe it as explicitly requested.

## Tasks

- [x] Port panel/calendar/comparison tests; implement CoverageSpec, typed errors, panel and comparison.
- [x] Implement tested cutoff-aware baselines, original rounding, immutable folds/evaluation/selection/holdout.
- [x] Extract optional CatBoost features/model with one-thread deterministic parity and safe native persistence.
- [x] Reproduce both archived datasets and bootstrap; save exact numerical evidence and all deviations.
- [x] Add thin I/O/CLI, README quickstart/full experiment, custom-model and three-rules docs, license/citation/changelog.
- [x] Build/test wheel and sdist, clean core-only and extra installs, static import/dependency checks, fresh code review.
- [x] Create/push new private repository, run CI matrix and artifact checks, report API/dependencies/parity/limits and source clean status.

## Review focus

Empty complete days versus incomplete observations; duplicate/conflicting identities; timezone/DST date boundaries; poison values after each cutoff; immutable selection and no holdout reuse as validation; changed model parameters between selection and holdout; missing/untrusted model files; optional import without CatBoost; group order and exact rounding/parity; existing source repositories untouched.

## Ledger

2026-12-01: Source pulled (already up to date); source and operations working trees clean. New sibling repository initialized. No source modifications, server access or deployment commands used.

2026-12-01: Extraction paused under the user's explicit stop-on-original-bug instruction. Independent review and a second read-only reproduction confirmed unsigned integer underflow in upstream and extracted paired_mae_interval. See review-stop.md. No GitHub repository, commit, deployment or package publication has been made. This working tree is unfinished; a newly added regression test for the separate extraction-only holdout factory issue is intentionally failing pending implementation. Existing archived numerical parity tests passed before this finding.

2026-12-01: User authorized the unsigned arithmetic repair in both repositories and an upstream v1.1.2 release, retaining v1.1.1 unchanged. Regression tests reproduced the error before repair. A review caught float operand precision loss, so the final repair preserves Python integer arithmetic until the paired difference is computed. All 36 comparison tests passed and four archived full reports matched exactly. The new holdout guard is repaired and reviewed. Upstream fix committed as e9a6c727e64318b5249173ced9be43a9660595b3. Packaging, full standalone suite and final review are in progress. No Jenkins action or ops edits.

2026-12-01: Upstream v1.1.2 published with 216 successful hosted tests and exact archived comparison replay. Standalone final local suite: 91 passed, zero failures/errors/skips; NumPy2.5.5, pandas2.3.3, CatBoost1.2.10, Python3.12.3. Ruff, pip check, build, twine check, CLI and isolated core/extra README runs passed. Final review approved after a local-file-only CSV reader fix. Lower dependency bounds exclude pandas releases predating NumPy2 compatibility and retain the CatBoost version used in reproduction. Next: create the separate private repository and verify all 24 hosted matrix cells.

2026-12-01: Completed and published private GitHub release v0.1.0 at a90c29534e186566fa74f3f12936d60f7c16a56c. All 24 matrix cells passed in https://github.com/PeterPorzuczek/event-forecast/actions/runs/46714704034. The wheel checker now resolves filesystem aliases on macOS; one job was retried after waiting for a runner. Release assets include wheel, sdist, verification, full API/differences report, parity results, fixture provenance and SHA256 hashes. Downloaded assets were verified against the manifest. No PyPI/TestPyPI publication or Jenkins action. This final ledger update changes documentation only; the tested release tag remains fixed.

## Separately authorized public publication

2026-12-01: The user explicitly requested a public repository and actual PyPI
publication under `event-forecast`. Repository visibility was changed to public.
Version 0.1.1 updates installation documentation and adds a manually dispatched
Trusted Publishing workflow. The existing v0.1.0 tag and assets are preserved;
the only change under `src/` is `__version__`. The GitHub `pypi` environment
permits `v*` tags only. PyPI account binding and the first upload remain pending.

2026-12-01: Public publication completed. The user enabled PyPI 2FA and explicitly
requested publisher configuration and release completion. The GitHub publisher
is active for PeterPorzuczek/event-forecast, publish.yml, environment pypi.
Version 0.1.1 was uploaded from c5d2957a3d4fc14eca86a02c41cb764a7aebfaa5 by
https://github.com/PeterPorzuczek/event-forecast/actions/runs/46723706826.
All 24 matrix cells passed for that commit; the publication run passed 91 tests
and both clean wheel-installation modes before upload. A separate fresh Windows
environment installed 0.1.1 from public PyPI, ran both README examples and the CLI,
installed the CatBoost extra, and passed pip check. PyPI distribution hashes match
the exact CI artifacts attached to the GitHub release. The v0.1.0 tag and assets
remain unchanged. This completion entry and publication-status edits are
documentation only and do not move the tested v0.1.1 tag.

2026-12-01: At the user's explicit request, archived event-forecast 0.1.1 on
Zenodo as https://doi.org/10.5281/zenodo.24728948 (concept DOI:
10.5281/zenodo.24728947). The archive was constructed from the immutable v0.1.1
tag plus the exact published distributions and verification evidence. All 52
source files were checked against Git blobs; both distribution SHA256 hashes
match PyPI. The public Zenodo ZIP matches the local archive byte-for-byte
(435156 bytes, SHA256 85a293aa418fb8c8023ec46d5c1d74e9733dd89d123fa1c137fca55705370e0c).
Both DOI links resolve with HTTP 200 to the published record. README,
CITATION.cff and release documentation now identify this independent library DOI
while preserving the upstream reference DOI and existing release tags/assets.

2026-12-01: Published 0.1.2 to PyPI with a use-case-first README, a runnable forecast
quick start, discovery keywords/classifiers, project links and AI-agent integration
documentation. The live NYC Tomorrow link describes the original application;
its implementation remains separate. GitHub description/topics were updated.
Commit 8149c0ae671555c648bebcdd086ed00eb09f5ace passed all 24 CI configurations
and the publication workflow's 91 tests. Public PyPI metadata matches the source,
and fresh core/CatBoost installations passed the three README examples, CLI and
dependency checks. Exact distributions and verification evidence are attached to
the GitHub v0.1.2 release. Runtime changes are limited to the version string.
The existing 0.1.1 Zenodo archive and previous tags remain unchanged.

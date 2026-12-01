# Extraction paused on 2026-12-01

**Resolved on 2026-12-01:** the user explicitly authorized correcting the bug in
both projects, rechecking archived results and releasing upstream v1.1.2 while
preserving v1.1.1. The repair uses Python integer arithmetic through paired-error
subtraction, then floating aggregation; regression tests also preserve unit
differences above 2^53. The separate holdout factory guard is fixed and its test
passes. Upstream commit: `e9a6c727e64318b5249173ced9be43a9660595b3`.
All four stored GitHub/NYC comparison reports exactly match the archived reports.
The text below records the earlier stopping point, not the current release status.

The user explicitly instructed: "If porting exposes a bug or ambiguity in the original, stop and describe it."

## Confirmed inherited bug

`paired_mae_interval` validates a floating-point copy of the input but computes
prediction errors using the original Series dtypes. Unsigned subtraction can wrap.
For fourteen consecutive dates, one group, truth 10, candidate prediction 9 and
reference prediction 10, all stored as NumPy uint64:

| Implementation | Difference MAE | 95% interval |
| --- | ---: | --- |
| Original v1.1.1 algorithm | 1.8446744073709552e19 | [1.8446744073709552e19, 1.8446744073709552e19] |
| New extraction | 1.8446744073709552e19 | [1.8446744073709552e19, 1.8446744073709552e19] |
| Same inputs stored as int64 | 1.0 | [1.0, 1.0] |

This was independently reproduced against both local modules, with 7-day blocks
and 100 bootstrap replicates. The relevant upstream file is unchanged between
tag v1.1.1 and pulled HEAD b8b5ba1. No algorithm correction has been applied.

The bundled archived examples passed exact baseline parity and CatBoost metric
parity (absolute tolerance 1e-10, seed 42, one thread) before this finding. The bug
does not invalidate those successful reproduction checks; it affects other valid
input dtypes accepted by this API.

Proposed decision for the user: normalize numeric inputs before error subtraction
in the new library only, add the uint64 regression test and explicitly document
this difference from v1.1.1. Leave both original repositories unchanged. This
proposal has not been implemented.

## Separate extraction-only issue still to fix

The new holdout wrapper checks a throwaway candidate instance, then creates new
instances during evaluation without binding every definition to the frozen one.
A stateful factory can change parameters between those calls. The regression
`test_holdout_binds_every_refit_to_the_frozen_definition` currently fails, as
expected. Fix by checking each evaluated definition against Selection before fit.
This is not an upstream methodological change, but work stopped before applying
the fix because the inherited bug triggered the user's instruction.

## Remaining work

Resolve the explicit original-bug decision; fix and re-review the new factory
guard; complete extraction/parity report and fixture hashes; format and inspect
the package; build and test distributions in clean environments; create the new
private GitHub repository and run the 24-cell CI matrix. No PyPI/TestPyPI upload
or Jenkins action is authorized by this task.

Both source repositories had clean working trees at the stop check. The new
repository is local and uncommitted with no remote. Its code and docs must not yet
be represented as a finished or verified release.

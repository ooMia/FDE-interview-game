# Conditional development criteria v0.2 Implementation Plan

Goal: explicitly assume synthetic B behaves as a human rater for statistical calculations, freeze current statistics as regression criteria, and permit development/model connection without claiming real human validation.

User decision: the latest request explicitly authorizes revising the criteria using current A/B statistics and the B-as-human assumption. No additional human participation or design approval is a prerequisite for this change. Technical choice: add a separately versioned development policy alongside the preserved v0.1 evaluator.

Files: new `apps/server/src/server/evaluation/development.py`, new `apps/server/tests/evaluation/test_development.py`, new `docs/development-evaluation.md`, task and decision records; add a routing note in `docs/evaluation.md`. Personal submissions remain outside the repository.

- [x] Add failing tests: explicit assumption, immutable empirical floors, no source/origin rewriting, coverage regressions, incompatible studies, tampering, missing known-bad checks, CLI output and non-overwrite.
- [x] Run tests RED, then implement `freeze_baseline(collection, version, *, assume_b_human)` and `evaluate_development(baseline, collection, dataset, *, baseline_hash, assume_b_human)`.
- [x] CLI: `python -m server.evaluation.development freeze|evaluate`; current statistics become frozen floors/ceilings. Baseline reference originals, version and hash are retained; evaluate verifies the externally pinned hash and recomputes the baseline from originals.
- [x] G0 v0.2 checks executed deterministic/known-bad checks and no regression from empirical coverage/agreement/κ. Judge metrics are descriptive/deferred; absent judge is not reported as measured zero accuracy.
- [x] G1 development reuses existing mechanism rules with the explicit conditional G0; original human-protocol G0 remains in a separately labeled diagnostic report. G2/G3 effects and human validation are not granted.
- [x] Run GREEN, independent review, evaluation and complete server tests, focused static checks. Materialize the actual local baseline and report, verify replay, record resumption permissions and limits.

Limits: in-sample criteria are data-dependent, not independent validation; B is actually synthetic; current unresolved items remain unresolved; no production efficacy or human reliability claim. Same study/rubric required for comparisons. No commit/push, no changes to the user's three preexisting loop/probe files.

Verification: 16 new tests and 392 total server tests passed; focused Ruff/Pyright passed; independent review findings resolved; actual local v0.2 G0 PASS and development permissions emitted; report replay byte-identical. See the task record and development-evaluation.md for current policy.

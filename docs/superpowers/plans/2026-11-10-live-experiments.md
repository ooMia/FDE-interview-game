# Actual runtime mechanism capture and subsequent grading

Goal: continue all server/web development through reproducible actual-model experiments. The existing synthetic evaluator fixture is not an actual interviewer benchmark: several contrasting outputs share the same sources. Do not reuse those as meaningful model prompts or equate its 75 synthetic trials with real-model validation.

Authority: original Evaluation Contract v0.1 G1 engineering target (~50 cases: 12 CF pairs/24 +16 general +10 known-bad, three repeats), current development-v0.2, docs/tasks/2026-11-10-app-development-audit.md. Human participation is not a precondition for development. Actual B origin remains synthetic. Source A/B and pinned baseline are unchanged.

Ruling: first build source-preserving collection through the actual InterviewSessions/InterviewLoop/Gateway seam. It produces ungraded records; semantic atomization/criterion mapping/Judge results are a subsequent layer, never generator self-scores. This does not shrink the full G1 objective; collection is the prerequisite for honest grading.
Ruling: use the approved existing dirty checkout, preserve the three user's modified loop/probe files, no commit/push.
Ruling: each experiment is one adaptive decision after a scripted answer. It captures the actual generated opening and next decision/question, then intentionally stops; not a simulated human interview or user-effect experiment. A fixed requested opening makes CF contexts comparable; actual opening/intent/source equality is checked, never assumed.

## Interface

`ExperimentSuite` holds one frozen synthetic profile, source declaration, scripted cases/answer origins, exact requested opening and answer-only contrast pairs. `run_experiment(suite, config, model, destination, *, resume=False, timeout_seconds=1500, model_identity=None)` is the injected asynchronous interface. Always three trials per case. Main CLI preflights installed model and records its identity. Scripted answers remain explicitly synthetic.

Durability: immutable manifest binds suite/config/effective prompt/source-code hashes, dependencies and effective backend settings. Each trial writes intent and an atomic outcome envelope (original status/timing, runtime export, delivered provider bodies); export/receipt are verified derived views. Completed receipts are verified/skipped on resume. Complete export without receipt can be reconciled from original bytes; intent without response is missing, not regenerated or silently omitted. OS-held run lock prevents duplicate execution. Changes in inputs/code/weights require a new run. Timeout/cancel retains terminal export and missingness. No grade or gold is manufactured.

## Tasks

1. [x] TDD runner: actual runtime execution, exactly 3 trials, failure/timeout denominators, provenance; resume without extra generation; corrupt receipts/exports/config rejected; interruption/crash reconciliation and run lock.
2. [x] Author/version separate meaningful scenario fixture: 12 answer-only contrasts +16 general =40 model cases. Keep oracle probes separate. All text/answers synthetic. Validate paired source equivalence before running.
3. [x] CLI/docs and full server tests/focused checks. One fresh independent reviewer at end, one important-fix pass with RED→GREEN.
4. [x] Run explicit small live smoke and then full 120-trial capture, preserving every outcome and all provider retries. Poll the same live handle; resume only after confirmed process termination.
5. [ ] Subsequent task: bind accepted/raw actual outputs to external semantic judgments and the evaluation dataset; keep actual G1 missing until requirements are met. Do not change thresholds/fixtures after seeing results just to pass.

Pre-flight: Suite -> runner -> actual Session export -> existing runtime_review/label interface. Existing runtime export schema remains unchanged. Known-bad evaluator records remain separate from interviewer-success denominators. Effectiveness and human-validation claims remain false.

## Final review ruling — one fix pass

Important P1: malformed/non-schema provider bodies were lost before ExperimentResult reached the runtime recorder. Add opt-in task-local Gateway response observation BEFORE HTTP status/JSON/schema checks; private experiment originals keep delivered decoded body bytes and safe failure codes. Normal API errors and thinking/display redaction stay unchanged. Transport failures with no delivered body remain explicitly unavailable.
Important P2: export-before-receipt crash lost timeout/cancel/error classification. Atomically publish an outcome envelope containing original status, elapsed/error, runtime export and provider evidence before derived export/receipt views. Receipt reconciliation is a separate flag, never a replacement status.
Important P2: freeze parser/wire/runtime/configuration code, dependencies and effective Gateway timeouts/settings. Offline replay uses the frozen backend identity and performs no network. Also deep-copy suite/config before awaiting to prevent mutable caller inputs mixing conditions.
Each finding has an observed RED reproduction before changes. Apply one important-fix pass and a green complete server suite; do not re-review. Full live capture starts only after code identity is frozen.

## Execution ledger

Task 1: complete — 33 collector tests cover capture, three repeats, timeout/cancel, missing originals, damaged/forged records, immutable source/config/model identity, lock, offline replay, HTTP-body retention and API privacy. Shared runtime reader preserves the default rejection of empty studies and explicitly permits initial stopped records for experiment recovery.
Task 2: complete — separate frozen synthetic fixture has 40 cases, 12 answer-only pairs and an explicit separately authored raw JD. Source answers remain synthetic; known-bad evaluator probes are separate.
Task 3: complete — server suite 461 passed in 16.34s; focused Ruff/format passed; source + evaluation/new runtime tests Pyright: 0 errors. Follow-up type-only declarations in development tests: 16 passed. Full Pyright initially identified 16 missing annotations here (fixed) and 7 diagnostics in the protected preexisting test_interview_loop.py:111 (not edited). One independent review completed; all three important findings reproduced RED and fixed in one pass. Additional CLI missing-outcome classification reproduced RED→GREEN. No second review and no commit/push.
Final: fixed raw response loss — malformed HTTP body/schema rejection tests RED→GREEN; delivered decoded body now retained privately before parser checks, public API redaction covered.
Final: fixed crash classification loss — original timeout status/timing preserved on receipt reconciliation RED→GREEN; original outcome published atomically before derived views.
Final: fixed incomplete run identity — Gateway timeouts/source parser hashes and caller input snapshot tests RED→GREEN; relevant 13 sources and effective settings pinned.
Final review: no deferred minor findings. Transport/decode failures without delivered body remain unavailable; no packet-capture claim.
Task 4: complete — smoke 6/6 captured and offline replay byte identical. Full run recorded all 120 trials: 117 captured, 3 generation_failed, no missing originals. All 36 paired opening-context comparisons match. The single prompt-injection case failed in all three repeats: each of six adaptive candidates quoted outside the submitted answer, and the runtime rejected them. CLI exit 1 correctly denotes recorded generation failures. Report is sealed/ungraded, not G1 PASS. Offline replay verified all originals with model connectivity disabled; 1,656 review items and four blank 1,656-row label files validated; evidence is docs/tasks/2026-11-10-live-experiments.md.

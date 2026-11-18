# Capture bindings implementation plan

> **For agentic workers:** Use superpowers:executing-plans inline. This continues the approved evaluation design and live-experiments task 5; no new services/dependencies or math/threshold changes.

**Goal:** Bind verified actual model captures to explicitly supplied semantic atomization, criterion mapping and judgments, producing the existing evaluation Dataset without inventing gold or dropping failed trials.
**Architecture:** A new evaluation module owns offline sealed-capture validation, source/citation reconstruction, annotation input and Dataset construction. The existing 13 hashed collector/runtime source files remain unchanged so the completed 120-trial run remains replayable. CLI preparation/binding writes new folders only.
**Tech stack:** Existing Python/Pydantic/pytest; no dependencies or network inference.
**Spec:** docs/superpowers/specs/2026-11-10-evaluation-design.md (external semantic labels/data boundary/AC02,03,06,08); docs/superpowers/plans/2026-11-10-live-experiments.md task 5; development-evaluation.md.

## Constraints and rulings

- Existing A/B source and pinned baseline stay unchanged. B is synthetic; statistical human assumption remains conditional. No new human-data wait.
- Preserve existing user-modified loop/probe files, dirty checkout authorization and no commit/push.
- Implement `evaluation/bindings.py` plus its tests/docs. Reuse collector offline replay internally, never call a model or change captured output.
- Profile competencies are pre-existing practice criteria, not raw-JD facts. Derive Requirement/Criterion objects from their literal frame spans; external annotation chooses the criterion, never infer target/support from words.
- Atom spans cover observation/unknowns/reason with exact Unicode codepoint offsets; non-claim exclusions require reasons. Critical/evaluative classification is explicit. Missing support/question/gold stays missing. No automatic atomization or single-observation-as-one-gold-claim shortcut.
- Scope this adapter to the existing synthetic-scenario experiment suite; provided-source runtime exports retain their existing review interface. Do not silently label real participant data synthetic.
- Formal CF expected values were not pre-registered in the completed suite; do not manufacture post-capture expectations. Retain all pair/context facts and missingness; Dataset pairs stay empty in this version.
- Binding metadata declares annotator ID/origin. Dataset is synthetic, no human protocol or user-effect claims. It must not promote itself to validated human gold.

## Review focus

1. A changed/partial/forged source tree must fail offline verification, with no generation/reconciliation hidden in a read.
2. A stale annotation export hash, changed quote, source from another case or invented action must not bind.
3. Partial/overlapping/whitespace-only atomization cannot conceal missing semantic input; unknown and missing differ.
4. Generation failures remain raw_output=null in all three original trial slots; successful trials use stable case identity across repeats.
5. Post-capture labels/criteria cannot establish human gold or formal CF success; counts and missingness remain explicit.

## Tasks

### 1. Prepare verified source and blank bindings

Files: new `apps/server/src/server/evaluation/bindings.py`, new `apps/server/tests/evaluation/test_bindings.py`.
Interface: `async prepare_bindings(folder: Path) -> BindingPreparation` (annotations/context/facts).

- [x] RED tests: actual injected-runtime six-trial run prepares exactly six stable keys and preserves quote/text, blank origin/atoms/gold; incomplete/corrupt run rejected; no network/model calls and no original writes.
- [x] Implement sealed replay using frozen backend/model identity; source snapshot hash checks when materializing views; derive exact practice criterion frame citations.
- [x] GREEN targeted tests and whole server suite.

### 2. Bind explicit semantic annotations

Interface: `async bind_capture(folder: Path, annotations: BindingSet) -> BindingResult` (Dataset or explicit blocking missing fields, facts).

- [x] RED tests: blank preparation produces INCOMPLETE without Dataset; explicit test-only synthetic span labels bind to six original cases/trials/actions and preserve support=null/unknown; existing evaluate consumes Dataset.
- [x] RED adversarial tests: stale hash/run, omitted/duplicate/failed-trial annotations, overlap/gap/changed quote/unknown criterion or citation, irrelevant question judgment, incomplete critical/evaluative classifications.
- [x] Build artifacts from exact captured sources, original runtime exports and declared annotations. Preserve failed trials and original statuses. No automatic gold/CF labels or calibration reuse.
- [x] GREEN targeted tests and full suite.

### 3. CLI, docs and actual-data application

- [x] RED CLI tests: `prepare RUN DEST`, `bind RUN ANNOTATIONS DEST`, no overwrite, deterministic outputs; INCOMPLETE=2, invalid=3; no inference.
- [x] Add docs and commands; record binding versus evaluation missingness separately.
- [x] Full tests, focused static checks and graph refresh. One fresh review of this new adapter only, one important-fix pass; collector review is not reopened.
- [x] Apply preparation and blank binding to the real 120-trial archive; preserve all 120 and failures 3, no fake labels. Keep overall goal active if actual grading/required app acceptance remains unverified.

## Ledger

Prior goal turn: progress — real model 120-trial archive completed; raw failures preserved; 1,656-item review packet and offline reconstruction verified.
Current resumption: approval execution recovered after previous quota-related automatic-review failure; no action bypassed the check.
Ruling: this is the already approved external-label adapter/data-boundary work, not a new product or scoring design — use existing authorization and inline execution; cost if wrong is an annotation interface needing revision, not data mutation.

Task 1: complete — 4 initial RED→GREEN tests; sealed originals stay byte-identical and incomplete/corrupt trees fail.
Task 2: complete — initial binding/edge tests RED→GREEN. Additional timeout-after-decision fault injection reproduced wrong successful normalization RED, fixed to require original status captured; all 3 failed slots preserved. Unicode, nonclaim/classification, unknown/missing, immutable actions/citations and stale annotation tests pass.
Task 3: in progress — 28 adapter tests and full server 489 passed (26.33s); focused Ruff/format and strict server Pyright passed. Explicit fresh-process invalid-network-settings CLI regression passed. Independent read-only review of NEW adapter dispatched; prior collector review not reopened. Applying blank preparation to real 120 archive; no model calls or gold generated.

## Independent review and one fix pass

Two Important findings, no Critical/Minor: receipt payload was reopened but only its stored hash compared; a race could send a nominal read into run_experiment reconciliation. Both reproduced RED in review-red.log (2 failed). Fix uses frozen _identity plus pure sealed _replay, never the publishing/resume entry; every reopened receipt payload hash is recomputed and compared with the verified report snapshot. Collector's 13 source files remain untouched. One fix pass, no re-review.

Final: Ruling: linguistic truth of atoms/exclusions/criteria/support/question/gold remains external — structural coverage cannot establish truth; cost is label/calibration-dependent quality.
Final: Ruling: annotator origin/independence remains an operator declaration — no human protocol/validation is asserted; cost is no human validity claim.
Final: Ruling: formal CF and actual semantic quality remain ungraded where expectations/labels are missing — preserve original pair facts and missingness; cost is no full G1 conclusion yet.
Final: Ruling: real participant source workflows use the existing runtime-review interface — this adapter explicitly accepts synthetic scenarios only; cost is extending provenance before directly binding participant data.
Final: Ruling: prior collector/runtime/scoring behavior is not re-reviewed — frozen source/dependency identity and existing review evidence are retained; cost is matching-version replay for future code changes.
Final: Ruling: consistently forged/rehash-linked archives are outside authentication guarantees — hashes prove internal consistency, not people or signatures; cost is no external authenticity proof.
Final: Ruling: ordinary later changes after an authenticated snapshot is held do not alter that snapshot — re-opened bytes must be reauthenticated; cost is no assertion that the source folder stays unchanged after return.

Repository HEAD changed externally to d1952f8 during this phase, committing the adapter and previous work. This agent issued no commit/push or branch mutation; latest source/tests/docs fixes remain working-tree changes. Review package corrected to d1952f8 + current files.

Final: fixed receipt reauthentication — test_receipt_changed_after_verification_is_not_trusted_by_its_stored_hash RED→GREEN.
Final: fixed hidden write/reconciliation — test_preparation_never_reconciles_a_seal_removed_after_preflight RED→GREEN; absent files remain absent.
Final: suite 491/491 (26.05s), adapter 30/30 (10.37s), focused Ruff/format PASS and strict Pyright 0 errors. No deferred minors.
Task 3: complete — actual 120 archive prepared and blank binding reports 117 missing atomizations plus 2 metadata fields; all 484 original files unchanged; prepared payload equal before/after fixes. Overall semantic grading and app goal remain active, not achieved.

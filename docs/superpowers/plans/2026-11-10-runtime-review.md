# Runtime export → reusable review packet

Authority: approved evaluation implementation, development-v0.2, actual interview runtime, docs/labeling-cli.md. Continue the authorized server/web goal without another human gate.

Ruling: retain the existing authorized dirty checkout and preserve preexisting user changes; a new isolated checkout would omit the actual runtime being connected. Do not commit/push. Preserve human A and synthetic B source files and frozen baseline.

Interface: `build_study(export_text, *, study_id, rubric_version, source_origin, job_description_text=None) -> Study`; a CLI creates a new existing-format review kit plus verbatim input export and a manifest. Source origin is explicitly declared; no automatic human/provenance promotion.

Pre-flight: Task 1 consumes actual export contracts and produces Study; Task 2 consumes Study via existing collection.prepare and label CLI. Study allows only source artifacts; model candidates go in review items. No labels are generated and no new packet is silently applied to the old study-specific baseline.

## Task 1 — Capture validation and review material

- [x] RED: actual manager export is accepted; every question gets six existing question-judgment dimensions, accepted observations get support/deficit predicates, prior context excludes future answers. Non-BMP text and original whitespace are preserved.
- [x] RED: mismatched IDs/config/materials, duplicate JSON fields, missing decision call, invalid exact quote, nonterminal state and empty sessions reject safely.
- [x] GREEN: validate existing contracts and cross-record references, construct source-only Study without labels. Raw JD is optional explicit external source, never inferred from the profile.

## Task 2 — CLI and current artifacts

- [x] RED/GREEN: create a new packet; existing output is never overwritten, invalid input creates no directory, errors do not echo applicant content.
- [x] Reuse collection/label commands without changing their contracts; bind export/source bytes and study hash in manifest. Distinguish semantic review candidates from atomized final evaluation labels.
- [x] Run on the actual-model synthetic export; exercise interrupted/candidate and completed cases without modifying archived originals or frozen baseline.

## Task 3 — Verification and review

- [x] Server suite, focused static checks, command-driven labeling smoke, one fresh reviewer of this change, one important-fix pass if required.
- [x] Update usage, task ledger and actual missing-input limitations. Keep full app development goal active while required work remains.

## Preparation ledger — 2026-11-10

Actual repository application remains pending: automatic approval review failed because of its usage limit. No denial was bypassed. The source-preserving draft and tests were prepared in a separate writable snapshot; this is not evidence of application in the owning checkout.

Task 1: prepared and tested. Runtime/HTTP contracts are reused, exact temporal context and response JSON binding are validated. Original inputs and declared origin remain unchanged.
Task 2: prepared and tested. Actual archived synthetic completed/interrupted runs produced 8/6 review items. Existing label and merge commands accepted synthetic abstentions and retained INCOMPLETE/no gold.
Task 3: independent review complete, two important findings reproduced RED then fixed GREEN in one pass. Full context/practice/style binding and parsed-value/content/raw JSON binding now enforced. Final verification logs and patch are outside the repository under outputs/runtime-review-preparation-2026-11-10. Apply through the normal approval path when restored, then rerun the owning checkout's checks before checking completion boxes.

Ruling: stage a separate read-only source snapshot for preparation, not a substitute production checkout — actual writes remain blocked — cost: owning-checkout validation is still required after application.
Ruling: require parsed JSON equality while preserving each original response string — Unicode escaping/whitespace serialization can differ without a semantic mismatch — cost: this verifies representation consistency, not truth or model quality.

## Owning-checkout verification — complete

Normal automatic approval review recovered during a non-mutating `git apply --check`; the patch was then applied through that same approval path after all expected hashes matched. No approval was bypassed. Actual checkout server suite: 427 passed in 10.34s; changed-file Ruff/format clean; Pyright 0 errors/warnings; graph rebuilt and diff check passed. Actual commands created completed/interrupted packets with 8/6 items and ran existing label/merge with synthetic abstentions, retaining INCOMPLETE/no gold. The preparation-only status above is historical. See docs/tasks/2026-11-10-runtime-review.md and local outputs/runtime-review-2026-11-10 for final evidence.

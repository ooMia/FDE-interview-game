# Server and Web Interview Runtime Implementation Plan

Goal: complete the actual server/web path from JD and resume preparation through bounded interview, reflection, trace and export. Preserve the broader app objective; this plan bridges the currently stubbed PoC runtime and does not declare deferred product roadmap items complete.

Authority: conversation-poc-acceptance-2026-11-09.md, architecture.md, user-approved development-evaluation.md v0.2. Existing layout experiments remain available as an explicit lab; the app entry point must use actual server state.

Ruling: proceed natively from the existing approved implementation goal; no further human gold or design approval is needed to connect the apps. Tests use synthetic data, real-model behavior is tested separately when reachable. Do not alter the user's interview_loop.py, test_interview_loop.py or test_ollama_probe.py.

## Task 1 — Runtime and HTTP

- [x] Add failing public-interface tests for nonblocking creation, exact submissions, idempotency, stale question rejection, in-flight interruption/late results, safe generation failures, trace and reflection references.
- [x] Implement InterviewSessions over the existing InterviewLoop, with an injected model, background generation and exact request/response capture. Confirmed inputs survive generation failure and interruption. Retry a failed generation once; do not fabricate successful content.
- [x] Extend HTTP contracts compatibly with question history/source intent, limits, pre/post reflections and trace. Implement the five existing endpoints plus reflection and export. Sessions are explicitly process-local at this PoC stage; do not imply restart persistence.
- [x] Replace 501 expectations with actual route integration tests. Preserve HTTP error shapes and external-network-free testing.

## Task 2 — Actual Web Flow

- [x] Use the real Preparation and Experiment features; add a preparation handoff with selected JD order and exact materials.
- [x] New default app connects model configuration, pre-reflection, create/poll/answer/interrupt, results, user-authored reflections and JSON export. Keep layout lab separate and existing layout tests.
- [x] Busy/retry/stale-response handling must preserve drafts and IDs; no fabricated fallback questions, score or elapsed deadline. Preserve state across navigation. Sequential JDs create independent server sessions.
- [x] Write integration tests for creation payload, accepted answer, uncertainty/retry, interruption, reflection before model interpretation, export and next JD.

## Task 3 — Verification and Continuation

- [x] Server tests, focused static checks; web tests/check/build; actual browser navigation and server smoke run where available.
- [x] Independent review, reproduce/fix important issues with tests. Update architecture/app instructions and actual task evidence.
- [x] Audit original objective: distinguish implemented functionality, synthetic integration evidence, actual-model/hardware tests, and remaining roadmap work. Keep goal active when any required app work remains.

Evidence and scope audit: [runtime task](../../tasks/2026-11-10-interview-runtime.md). Actual-model initial failure and corrected run are both retained. Completion of this runtime plan does not close the broader development goal.

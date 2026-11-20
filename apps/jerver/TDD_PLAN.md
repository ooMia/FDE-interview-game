# JERver TDD Development Plan

## Principle: Bottom-Up TDD (Domain → Repository → Service → Controller)

Each layer is fully tested before moving to the next. No layer depends on untested lower layers.

---

## Test Story Template

See [TEST_STORY_TEMPLATE.md](TEST_STORY_TEMPLATE.md) for the story structure. Every test below must have a corresponding story that explains:

- **What** the test verifies
- **Why** it matters (user/business value)
- **How** units connect at boundaries (the "functionality" concept)
- **Risk**: What breaks without this test

---

## Phase 1: Domain Entities & JPA Mappings

### 1.1 Interview Entity

- [ ] **Test 1.1.1**: `@Entity` mapping, `@Id` UUID, `@Version` optimistic locking
  - **Story**: _As a system, I want each interview to have a globally unique, immutable identifier with optimistic locking, so that interviews can be reliably tracked across distributed services without collisions or lost updates._
  - **Boundary**: Domain → Repository (UUID flows as PK in save/findById)
  - **Risk**: Duplicate interviews, lost concurrent updates

- [ ] **Test 1.1.2**: `@Enumerated(STRING)` status persistence
  - **Story**: _As a domain model, I want interview status stored as readable strings (READY, GENERATING, COMPLETED, INTERRUPTED), so that database inspection and debugging are intuitive without enum ordinal mapping tables._
  - **Boundary**: Domain → Repository (status flows in queries like findByStatus)
  - **Risk**: Status corruption if ordinal changes, unreadable DB data

- [ ] **Test 1.1.3**: `@CreationTimestamp` / `@UpdateTimestamp` auto-population
  - **Story**: _As an auditor, I want created_at and updated_timestamps set automatically by the database, so that interview lifecycle timing is tamper-proof and requires no application-level clock coordination._
  - **Boundary**: Domain → Repository (timestamps flow in audit queries, sorting)
  - **Risk**: Missing audit trail, clock skew across instances

- [ ] **Test 1.1.4**: `@Version` increments on update
  - **Story**: _As a concurrent user, I want optimistic locking on interview updates, so that simultaneous modifications (e.g., answer submission + interrupt) are detected and prevented rather than silently overwriting each other._
  - **Boundary**: Domain → Repository → Service (version checked on every save)
  - **Risk**: Lost updates in concurrent answer submission/interrupt scenarios

### 1.2 InterviewQuestion Entity

- [ ] **Test 1.2.1**: `@Enumerated(STRING)` kind (REGULAR/CLARIFICATION)
  - **Story**: _As an interview engine, I want question kind stored as readable strings, so that question type logic (regular vs clarification) is explicit in data and queries without magic numbers._
  - **Boundary**: Domain → Repository (kind flows in countByInterviewIdAndKind)
  - **Risk**: Question type confusion, incorrect follow-up logic

- [ ] **Test 1.2.2**: Composite unique constraint (interview_id + question_order)
  - **Story**: _As a sequence generator, I want each interview to have exactly one question per order position, so that question numbering is deterministic and clients can reliably paginate through questions._
  - **Boundary**: Domain → Repository (enforced at DB level, surfaced as ConstraintViolationException)
  - **Risk**: Duplicate question orders, broken pagination, client sync issues

### 1.3 InterviewAnswer Entity

- [ ] **Test 1.3.1**: `@CreationTimestamp` received_at auto-population
  - **Story**: _As an evaluator, I want answer receipt time captured automatically at DB insert, so that response timing analysis (latency, timeouts) is accurate and cannot be manipulated by clients._
  - **Boundary**: Domain → Repository (received_at flows in findByInterviewIdOrderByReceivedAtAsc)
  - **Risk**: Unreliable timing data, cannot detect stalled interviews

- [ ] **Test 1.3.2**: `@Enumerated(STRING)` input_mode
  - **Story**: _As an analytics engine, I want input mode (TEXT, VOICE, CODE) stored as strings, so that modality-based analysis (voice vs text performance) works without enum mapping tables._
  - **Boundary**: Domain → Repository (input_mode flows in analytics queries)
  - **Risk**: Modality analytics broken, client UX adaptation fails

### 1.4 InterviewReflection Entity

- [ ] **Test 1.4.1**: Boolean fields persistence (was_known, useful)
  - **Story**: _As a learning system, I want reflection booleans (wasKnown, useful) persisted reliably, so that post-interview self-assessment aggregates into accurate skill gap analytics._
  - **Boundary**: Domain → Repository → Service (flows in submitReflections → generateFeedback)
  - **Risk**: Feedback generation uses wrong reflection data, analytics corrupted

### 1.5 InterviewDecision Entity

- [ ] **Test 1.5.1**: `@Enumerated(STRING)` action (CONFIRM/DEEPEN/TRANSITION)
  - **Story**: _As a supervisor model, I want decision actions stored as readable strings, so that the decision trail (confirm → deepen → transition) is auditable and the state machine is explicit in data._
  - **Boundary**: Domain → Repository → Service (flows in getResult → assembles decision trail)
  - **Risk**: Decision trail unreadable, result assembly fails

### 1.6 InterviewFeedback Entity

- [ ] **Test 1.6.1**: `@Enumerated(STRING)` status, unique constraint on interview_id
  - **Story**: _As a feedback orchestrator, I want exactly one feedback record per interview with status (PENDING, GENERATING, COMPLETED, FAILED), so that feedback generation is idempotent and clients can poll reliably._
  - **Boundary**: Domain → Repository → Service (unique constraint prevents duplicate feedback jobs)
  - **Risk**: Duplicate feedback generation, wasted model calls, inconsistent status

---

## Phase 2: Spring Data JPA Repositories

### 2.1 InterviewRepository

- [ ] **Test 2.1.1**: `findByInterviewId()` returns Optional
  - **Story**: _As a service layer, I want to look up an interview by its UUID and get an Optional, so that I can handle "not found" explicitly without null checks and map to 404 at the controller boundary._
  - **Boundary**: Repository → Service (Optional forces explicit presence check)
  - **Risk**: NullPointerException in service, 500 instead of 404

- [ ] **Test 2.1.2**: `findByProfileIdOrderByCreatedAtDesc()` pagination + sort
  - **Story**: _As a candidate, I want my interview history paginated and sorted newest-first, so that I can browse past interviews efficiently without loading thousands of records._
  - **Boundary**: Repository → Service → Controller (Page<Interview> flows to API response)
  - **Risk**: Unbounded result sets, OOM on large histories, poor UX

- [ ] **Test 2.1.3**: `findExpiredInterviews()` custom JPQL with params
  - **Story**: _As a cleanup job, I want to find interviews past their deadline with a parameterized query, so that the scheduler can reliably mark stale interviews as INTERRUPTED without scanning the entire table._
  - **Boundary**: Repository → Service (batch job calls this, updates status)
  - **Risk**: Stale interviews never cleaned up, resource leaks, incorrect state

- [ ] **Test 2.1.4**: `existsByInterviewId()` boolean query
  - **Story**: _As a controller, I want a fast existence check before creating related entities, so that I can return 409 Conflict early without loading the full interview entity._
  - **Boundary**: Repository → Service → Controller (boolean flows to validation logic)
  - **Risk**: Unnecessary entity loads, race conditions in creation

- [ ] **Test 2.1.5**: `countByProfileId()` count query
  - **Story**: _As a dashboard, I want a fast interview count per profile, so that summary statistics render without pagination overhead._
  - **Boundary**: Repository → Service → Controller (long flows to summary DTO)
  - **Risk**: Slow dashboard loads, unnecessary data transfer

### 2.2 InterviewQuestionRepository

- [ ] **Test 2.2.1**: `findByInterviewIdOrderByQuestionOrderAsc()`
  - **Story**: _As an interview engine, I want questions loaded in sequence order for a given interview, so that the client receives questions in the correct order for rendering._
  - **Boundary**: Repository → Service (List<Question> flows to snapshot assembly)
  - **Risk**: Questions displayed out of order, broken interview flow

- [ ] **Test 2.2.2**: `findByQuestionId()`
  - **Story**: _As an answer validator, I want to load a single question by its ID, so that I can verify the answer targets a valid question and check its kind (regular/clarification)._
  - **Boundary**: Repository → Service (Question flows to submitAnswer validation)
  - **Risk**: Answer submitted to non-existent question, data integrity violation

- [ ] **Test 2.2.3**: `countByInterviewIdAndKind()`
  - **Story**: _As a flow controller, I want to count regular vs clarification questions separately, so that I can enforce maxRegular and maxFollowups limits correctly._
  - **Boundary**: Repository → Service (counts flow to submitAnswer counter logic)
  - **Risk**: Limit enforcement broken, infinite follow-ups, quota bypass

### 2.3 InterviewAnswerRepository

- [ ] **Test 2.3.1**: `findByInterviewIdOrderByReceivedAtAsc()`
  - **Story**: _As a result assembler, I want answers in chronological order, so that the answer review timeline shows the actual conversation flow._
  - **Boundary**: Repository → Service (List<Answer> flows to getResult assembly)
  - **Risk**: Answers displayed out of order, broken conversation replay

- [ ] **Test 2.3.2**: `findBySubmissionId()`
  - **Story**: _As a retry mechanism, I want to find the answer by its client-generated submissionId, so that retries are idempotent and don't create duplicate answers._
  - **Boundary**: Repository → Service (Optional<Answer> flows to submitAnswer idempotency check)
  - **Risk**: Duplicate answers on retry, inflated question counts, incorrect state

- [ ] **Test 2.3.3**: `existsBySubmissionId()`
  - **Story**: _As a fast-path validator, I want a boolean existence check for submissionId, so that I can reject duplicates before any entity loading._
  - **Boundary**: Repository → Service (boolean flows to early validation)
  - **Risk**: Unnecessary loads, race condition window

### 2.4 InterviewReflectionRepository

- [ ] **Test 2.4.1**: `findByInterviewId()`
  - **Story**: _As a feedback generator, I want all reflections for an interview, so that the model can analyze self-assessment patterns across the entire session._
  - **Boundary**: Repository → Service (List<Reflection> flows to generateFeedback prompt)
  - **Risk**: Incomplete reflection data, feedback quality degraded

- [ ] **Test 2.4.2**: `findBySubmissionId()`
  - **Story**: _As a reflection validator, I want to find reflections by submissionId, so that I can verify reflections match the correct answer before saving._
  - **Boundary**: Repository → Service (Optional<Reflection> flows to submitReflections validation)
  - **Risk**: Reflections attached to wrong answers, corrupted feedback input

### 2.5 InterviewDecisionRepository

- [ ] **Test 2.5.1**: `findByInterviewIdOrderByDecisionIdAsc()`
  - **Story**: _As a result assembler, I want decisions in creation order, so that the decision trail (confirm → deepen → transition) reconstructs the supervisor's reasoning flow._
  - **Boundary**: Repository → Service (List<Decision> flows to getResult assembly)
  - **Risk**: Decision trail scrambled, supervisor reasoning lost

- [ ] **Test 2.5.2**: `findBySubmissionId()`
  - **Story**: _As a decision tracker, I want to find the decision triggered by a specific submission, so that I can link each answer to its supervisor action for audit purposes._
  - **Boundary**: Repository → Service (Optional<Decision> flows to audit logging)
  - **Risk**: Broken audit trail, cannot trace why a transition occurred

### 2.6 InterviewFeedbackRepository

- [ ] **Test 2.6.1**: `findByInterviewId()`
  - **Story**: _As a feedback poller, I want to fetch feedback by interviewId, so that clients can check generation status and retrieve completed feedback._
  - **Boundary**: Repository → Service → Controller (Optional<Feedback> flows to GET /feedback endpoint)
  - **Risk**: Feedback unretrievable, polling hangs, 404 on completed feedback

---

## Phase 3: Service Layer

### 3.1 InterviewService

- [ ] **Test 3.1.1**: `listInterviews()` → maps via InterviewMapper
  - **Story**: _As a dashboard, I want a paginated list of interview summaries, so that candidates see their history without loading full interview details._
  - **Boundary**: Service → Controller (Page<InterviewSummaryResponse> flows to GET /api/interviews)
  - **Risk**: N+1 queries loading full entities, slow dashboard, memory pressure

- [ ] **Test 3.1.2**: `createInterview()` → saves + assembles snapshot
  - **Story**: _As a candidate starting practice, I want to create an interview from a profile and receive a ready-to-answer snapshot, so that I can begin immediately without additional round-trips._
  - **Boundary**: Service → Repository (save Interview) → Mapper (assemble snapshot) → Controller (202 + snapshot)
  - **Risk**: Snapshot missing questions, wrong initial state, 500 on creation

- [ ] **Test 3.1.3**: `getInterview()` → loads all relations + assembles
  - **Story**: _As a client resuming an interview, I want the full interview state with all questions/answers/decisions, so that I can render the complete session without multiple API calls._
  - **Boundary**: Service → Repository (multiple findBy* calls) → Assembler (builds InterviewSnapshotResponse) → Controller
  - **Risk**: Incomplete state, missing relations, broken resume

- [ ] **Test 3.1.4**: `submitAnswer()` → validates state, saves, increments counter
  - **Story**: _As a candidate answering, I want my answer validated (interview active, question exists, not duplicated), saved with receipt timestamp, and the question counter incremented, so that the flow advances correctly and limits are enforced._
  - **Boundary**: Service → Repository (save Answer, load Question, update Interview counter) → Mapper (snapshot) → Controller
  - **Risk**: Invalid state transitions, counter desync, duplicate answers, limit bypass

- [ ] **Test 3.1.5**: `resumeInterview()` → delegates to model gateway
  - **Story**: _As a candidate resuming after interruption, I want the model to generate the next question from the current context, so that the interview continues naturally without restarting._
  - **Boundary**: Service → ModelGateway (async call) → Repository (save Question) → Mapper (snapshot) → Controller
  - **Risk**: Model gateway failure unhandled, question not saved, snapshot stale

- [ ] **Test 3.1.6**: `retryInterview()` → delegates to model gateway
  - **Story**: _As a candidate retrying a failed generation, I want the model to re-attempt question generation from the same context, so that transient failures don't require full interview restart._
  - **Boundary**: Service → ModelGateway (retry call) → Repository (save Question) → Mapper (snapshot) → Controller
  - **Risk**: Retry loops, duplicate questions, context loss

- [ ] **Test 3.1.7**: `interruptInterview()` → status change to INTERRUPTED
  - **Story**: _As a candidate pausing practice, I want to mark the interview as INTERRUPTED atomically, so that I can resume later from exactly the same state._
  - **Boundary**: Service → Repository (load Interview, update status, save) → Controller (200 + snapshot)
  - **Risk**: Status not persisted, concurrent modification lost, resume broken

- [ ] **Test 3.1.8**: `getResult()` → assembles full result
  - **Story**: _As a candidate completing practice, I want a complete result with all answers, reflections, decisions, and feedback, so that I can review my performance holistically._
  - **Boundary**: Service → Repository (load all relations) → Assembler (build InterviewResultResponse) → Controller
  - **Risk**: Missing data in result, incomplete feedback, broken review

- [ ] **Test 3.1.9**: `submitReflections()` → saves reflections, returns result
  - **Story**: _As a candidate reflecting, I want to submit self-assessment (wasKnown, useful) for each answer and receive the updated result, so that feedback generation has my input._
  - **Boundary**: Service → Repository (save Reflections) → Assembler (result with reflections) → Controller
  - **Risk**: Reflections not linked to answers, result missing reflections, feedback quality loss

- [ ] **Test 3.1.10**: `generateFeedback()` → delegates to model gateway
  - **Story**: _As a candidate seeking improvement, I want the supervisor model to generate structured feedback from my answers and reflections, so that I get actionable guidance._
  - **Boundary**: Service → ModelGateway (feedback prompt with answers+reflections) → Repository (save Feedback) → Controller (202 + result)
  - **Risk**: Feedback generation fails silently, incomplete feedback saved, timeout unhandled

- [ ] **Test 3.1.11**: `deleteInterview()` → cascade delete
  - **Story**: _As a candidate cleaning up, I want to delete an interview and all its questions/answers/reflections/decisions/feedback in one transaction, so that no orphan data remains._
  - **Boundary**: Service → Repository (delete Interview, cascades to all children) → Controller (200 + deleted confirmation)
  - **Risk**: Orphan records, FK constraint violations, storage leak

- [ ] **Test 3.1.12**: `exportInterview()` → delegates to assembler
  - **Story**: _As a candidate exporting practice, I want a portable snapshot of the entire interview, so that I can share or archive my session outside the platform._
  - **Boundary**: Service → Repository (load all) → Assembler (export format) → Controller (200 + export data)
  - **Risk**: Export missing data, format incompatible, large export OOM

### 3.2 ProfileService

- [ ] **Test 3.2.1**: `listProfiles()` → returns summaries
  - **Story**: _As a candidate choosing practice, I want a list of available profiles with key metadata (role, level, question count), so that I can select the right practice target._
  - **Boundary**: Service → Repository/Config (load profiles) → Mapper (summaries) → Controller
  - **Risk**: Empty list, missing metadata, stale profile data

- [ ] **Test 3.2.2**: `getProfile()` → throws if not found
  - **Story**: _As a candidate viewing a profile, I want the full profile detail or a clear 404, so that the UI can handle missing profiles gracefully._
  - **Boundary**: Service → Repository/Config (load profile) → Mapper (detail) → Controller (200 or 404)
  - **Risk**: Null returned instead of exception, 500 instead of 404

### 3.3 ModelService

- [ ] **Test 3.3.1**: `listModels()` → calls Ollama gateway
  - **Story**: _As an admin configuring interviews, I want to see available Ollama models, so that I can select the right model for question generation and feedback._
  - **Boundary**: Service → OllamaGateway (HTTP call) → Mapper (ModelListResponse) → Controller
  - **Risk**: Gateway down returns 500, model list stale, parsing failure

- [ ] **Test 3.3.2**: `showModel()` → calls Ollama gateway
  - **Story**: _As an admin inspecting a model, I want detailed model info (parameters, capabilities), so that I can verify model suitability for interview tasks._
  - **Boundary**: Service → OllamaGateway (HTTP call with model name) → Mapper (ModelDetailResponse) → Controller
  - **Risk**: Model not found handling, parameter parsing failure

### 3.4 RuntimeService

- [ ] **Test 3.4.1**: `getRuntime()` → reads from config properties
  - **Story**: _As a health check consumer, I want runtime configuration (version, build info, feature flags), so that monitoring and debugging have context._
  - **Boundary**: Service → ConfigProperties (read) → Mapper (RuntimeResponse) → Controller
  - **Risk**: Config not loaded, missing properties, serialization failure

---

## Phase 4: Controller Layer (WebMvcTest)

### 4.1 InterviewController

- [ ] **Test 4.1.1**: `GET /api/interviews` → 200 + list
  - **Story**: _As a dashboard, I want a paginated interview list with 200 OK, so that the UI renders history without errors._
  - **Boundary**: Controller → Service (mock) → MockMvc → JSON response
  - **Risk**: Wrong pagination params, serialization failure, 500 on empty list

- [ ] **Test 4.1.2**: `POST /api/interviews` → 202 + snapshot
  - **Story**: _As a candidate starting practice, I want 202 Accepted with the initial snapshot, so that the UI can immediately render the first question._
  - **Boundary**: Controller → Service (mock createInterview) → MockMvc → 202 + JSON
  - **Risk**: 201 instead of 202, missing snapshot fields, validation not triggered

- [ ] **Test 4.1.3**: `GET /api/interviews/{id}` → 200 + snapshot
  - **Story**: _As a client resuming, I want 200 with full snapshot or 404, so that the UI handles resume vs not-found correctly._
  - **Boundary**: Controller → Service (mock getInterview) → MockMvc → 200/404
  - **Risk**: 500 on not-found, UUID format validation missing, snapshot incomplete

- [ ] **Test 4.1.4**: `POST /api/interviews/{id}/answers` → 202 + snapshot
  - **Story**: _As a candidate answering, I want 202 with updated snapshot, so that the UI advances to the next question or shows completion._
  - **Boundary**: Controller → Service (mock submitAnswer) → MockMvc → 202/400/404/409
  - **Risk**: Wrong status codes, validation errors not 400, duplicate submission not 409

- [ ] **Test 4.1.5**: `POST /api/interviews/{id}/resume` → 202 + snapshot
  - **Story**: _As a candidate resuming, I want 202 with next question, so that interrupted sessions continue seamlessly._
  - **Boundary**: Controller → Service (mock resumeInterview) → MockMvc → 202/404/409
  - **Risk**: Wrong status for completed interviews, model gateway errors not 503

- [ ] **Test 4.1.6**: `POST /api/interviews/{id}/retry` → 202 + snapshot
  - **Story**: _As a candidate retrying, I want 202 with regenerated question, so that transient failures don't block progress._
  - **Boundary**: Controller → Service (mock retryInterview) → MockMvc → 202/404/409
  - **Risk**: Retry on non-generating state, infinite retry loop

- [ ] **Test 4.1.7**: `POST /api/interviews/{id}/interrupt` → 200 + snapshot
  - **Story**: _As a candidate pausing, I want 200 with interrupted snapshot, so that the UI shows paused state correctly._
  - **Boundary**: Controller → Service (mock interruptInterview) → MockMvc → 200/404/409
  - **Risk**: Wrong status for already-completed, optimistic lock not handled

- [ ] **Test 4.1.8**: `GET /api/interviews/{id}/result` → 200 + result
  - **Story**: _As a candidate reviewing, I want 200 with complete result, so that the review UI renders all data._
  - **Boundary**: Controller → Service (mock getResult) → MockMvc → 200/404
  - **Risk**: Result missing sections, serialization of nested objects fails

- [ ] **Test 4.1.9**: `POST /api/interviews/{id}/reflections` → 200 + result
  - **Story**: _As a candidate reflecting, I want 200 with updated result including reflections, so that the UI shows self-assessment impact._
  - **Boundary**: Controller → Service (mock submitReflections) → MockMvc → 200/400/404
  - **Risk**: Reflection validation not 400, result missing reflections

- [ ] **Test 4.1.10**: `POST /api/interviews/{id}/feedback` → 202 + result
  - **Story**: _As a candidate requesting feedback, I want 202 with feedback generation started, so that the UI can poll for completion._
  - **Boundary**: Controller → Service (mock generateFeedback) → MockMvc → 202/404/409
  - **Risk**: Wrong status for already-generating, feedback not triggered

- [ ] **Test 4.1.11**: `POST /api/interviews/{id}/delete` → 200 + deleted
  - **Story**: _As a candidate deleting, I want 200 with confirmation, so that the UI removes the interview from history._
  - **Boundary**: Controller → Service (mock deleteInterview) → MockMvc → 200/404
  - **Risk**: Delete not cascaded, 500 on FK violation

- [ ] **Test 4.1.12**: `GET /api/interviews/{id}/export` → 200 + snapshot
  - **Story**: _As a candidate exporting, I want 200 with portable interview data, so that I can download and archive my session._
  - **Boundary**: Controller → Service (mock exportInterview) → MockMvc → 200/404
  - **Risk**: Export format wrong, large response handling, missing data

### 4.2 ProfileController

- [ ] **Test 4.2.1**: `GET /api/profiles` → 200 + list
  - **Story**: _As a profile selector, I want 200 with profile summaries, so that the dropdown renders available practices._
  - **Boundary**: Controller → Service (mock listProfiles) → MockMvc → 200
  - **Risk**: Empty list handling, serialization failure

- [ ] **Test 4.2.2**: `GET /api/profiles/{id}` → 200 + detail
  - **Story**: _As a profile viewer, I want 200 with full detail or 404, so that the profile detail page works._
  - **Boundary**: Controller → Service (mock getProfile) → MockMvc → 200/404
  - **Risk**: 500 on not-found, detail missing fields

### 4.3 ModelController

- [ ] **Test 4.3.1**: `GET /api/models` → 200 + list
  - **Story**: _As a model selector, I want 200 with available Ollama models, so that the admin UI shows model options._
  - **Boundary**: Controller → Service (mock listModels) → MockMvc → 200
  - **Risk**: Gateway down not handled, 500 instead of 503

- [ ] **Test 4.3.2**: `POST /api/models/show` → 200 + detail
  - **Story**: _As a model inspector, I want 200 with model detail or 404, so that the admin can verify model specs._
  - **Boundary**: Controller → Service (mock showModel) → MockMvc → 200/404
  - **Risk**: Request body validation missing, 500 on gateway error

### 4.4 HealthController

- [ ] **Test 4.4.1**: `GET /api/health` → 200 + {"status":"ok"}
  - **Story**: _As a load balancer, I want 200 with status ok, so that the service is marked healthy._
  - **Boundary**: Controller → MockMvc → 200 + JSON
  - **Risk**: Health endpoint missing, wrong format, 500 on config error

### 4.5 RuntimeController

- [ ] **Test 4.5.1**: `GET /api/runtime` → 200 + config
  - **Story**: _As a debugger, I want 200 with runtime config, so that I can verify deployment version and features._
  - **Boundary**: Controller → Service (mock getRuntime) → MockMvc → 200
  - **Risk**: Config not loaded, sensitive data leaked, serialization failure

---

## Phase 5: Integration Tests (@SpringBootTest + Testcontainers)

### 5.1 Full Interview Flow

- [ ] **Test 5.1.1**: Create → Submit Answers → Reflect → Feedback → Result
  - **Story**: _As a candidate, I want to complete a full interview session end-to-end, so that all layers (domain → repository → service → controller → database) work together correctly._
  - **Boundary**: Controller → Service → Repository → Database (Testcontainers PostgreSQL) → back up
  - **Risk**: Cross-layer wiring broken, transaction boundaries wrong, cascade deletes fail, async gateways not integrated

### 5.2 Error Handling

- [ ] **Test 5.2.1**: GlobalExceptionHandler maps exceptions to ApiError
  - **Story**: _As an API consumer, I want consistent error responses (ApiError with code, message, details), so that clients can handle errors programmatically._
  - **Boundary**: ControllerAdvice → Exception → ApiError JSON
  - **Risk**: Inconsistent error formats, stack traces leaked, wrong HTTP status

- [ ] **Test 5.2.2**: Validation errors → 400
  - **Story**: _As a client sending invalid data, I want 400 with field-level errors, so that I can show precise validation messages to users._
  - **Boundary**: @Valid → MethodArgumentNotValidException → GlobalExceptionHandler → 400
  - **Risk**: 500 instead of 400, missing field errors, wrong error codes

- [ ] **Test 5.2.3**: Not found → 404
  - **Story**: _As a client requesting missing resources, I want 404 with clear message, so that I can distinguish "not found" from "server error"._
  - **Boundary**: Service throws EntityNotFoundException → GlobalExceptionHandler → 404
  - **Risk**: 500 instead of 404, exception not caught, message unclear

- [ ] **Test 5.2.4**: Conflict → 409
  - **Story**: _As a client creating duplicates, I want 409 Conflict, so that I can handle idempotency and retry logic correctly._
  - **Boundary**: DataIntegrityViolationException → GlobalExceptionHandler → 409
  - **Risk**: 500 instead of 409, unique constraint not surfaced, retry unsafe

- [ ] **Test 5.2.5**: Service unavailable → 503
  - **Story**: _As a client during model gateway downtime, I want 503 with retry-after, so that I can implement exponential backoff correctly._
  - **Boundary**: ModelGatewayException → GlobalExceptionHandler → 503 + Retry-After header
  - **Risk**: 500 instead of 503, no retry guidance, cascading failures

---

## Execution Order

```
# Phase 1: Domain
./gradlew test --tests "*Domain*Test"

# Phase 2: Repository
./gradlew test --tests "*Repository*Test"

# Phase 3: Service
./gradlew test --tests "*Service*Test"

# Phase 4: Controller
./gradlew test --tests "*Controller*Test"

# Phase 5: Integration
./gradlew test --tests "*Integration*Test"
```

---

## Rules

1. **Red-Green-Refactor** for each test
2. **No implementation without failing test**
3. **Test only public API** — no testing private methods
4. **Use `@DataJpaTest`** for repository tests (H2 + Testcontainers)
5. **Use `@WebMvcTest`** for controller tests (mock service layer)
6. **Use `@SpringBootTest`** only for integration tests
7. **AssertJ** for fluent assertions
8. **One test class per production class**
9. **Every test must have a story** — see [TEST_STORY_TEMPLATE.md](TEST_STORY_TEMPLATE.md)
10. **Story must explain boundary connections** — how data flows across layer boundaries

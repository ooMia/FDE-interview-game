# Jerver Interview Domain Completion Implementation Plan

> Historical plan (2026-11-20), not evidence of completed implementation. For current test commands and observed migration gaps, see [testing guide](../../../apps/jerver/docs/testing-guide.md) and [commit review](../../tasks/2026-11-30-jerver-commit-segmentation.md).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete the interview domain REST API with all repositories, MapStruct mappers, services, controllers, DTOs, exception handling, OpenAPI docs, and integration tests for the FDE 면접 연습 게임 Spring Boot backend.

**Architecture:** Layered Spring Boot 4.1.x architecture (controller → service → repository → domain). The domain entities, repositories, mappers, service interfaces, and controllers already exist with partial implementations. This plan completes the TODO implementations, activates the commented tests, and adds missing integration tests.

**Tech Stack:** Java 25, Spring Boot 4.1.2, Spring Data JPA, Spring WebMVC, Lombok, MapStruct 1.6.3, JUnit 5, Mockito, Testcontainers PostgreSQL, H2 (unit tests), springdoc-openapi 3.2.0, Palantir Java Format.

**Spec:** `.stories/jerver-migration-6.md` (story 6 of epic jerver-migration), `.stories/epics/jerver-migration.md`, `apps/jerver/AGENTS.md`, `apps/jerver/build.gradle.kts`

## Global Constraints

- Java 25 toolchain (build.gradle.kts:30-34)
- Spring Boot 4.1.x (webmvc starter, not web)
- MapStruct + Lombok: `lombok-mapstruct-binding` must be last in annotationProcessor
- H2 for unit tests (`default` profile), PostgreSQL for integration tests (`integration-test` profile with Testcontainers)
- PostgreSQL compatibility: no H2-unsupported features without architecture review (docs/postgresql-compatibility.md)
- Palantir Java Format (Google style) — `./gradlew spotlessApply` to fix
- Dependency Analysis plugin fails on unused/declared-but-unused deps
- Definition of Done: `./gradlew test` passes, `./gradlew spotlessCheck` passes, `./gradlew buildHealth` runs and its report is reviewed, integration test added for new endpoints, OpenAPI docs reflect new endpoints

## Review Focus

| Input / Failure Mode                                              | Expected Behavior             | Pinned In      |
| ----------------------------------------------------------------- | ----------------------------- | -------------- |
| Duplicate submissionId on answer submit                           | 409 Conflict with clear error | Task 3, Step 2 |
| Invalid questionId (not found or wrong interview)                 | 404 Not Found                 | Task 3, Step 2 |
| State transition violations (e.g., answer to COMPLETED interview) | 409 Conflict                  | Task 3, Step 2 |
| maxRegular / maxFollowups limits exceeded                         | 409 Conflict                  | Task 3, Step 2 |
| Concurrent modification (optimistic lock)                         | 409 or retry with @Version    | Task 4, Step 2 |

---

### Task 1: Complete InterviewServiceImpl TODO Methods

**Files:**

- Modify: `apps/jerver/src/main/java/com/fde/jerver/service/InterviewServiceImpl.java`
- Test: `apps/jerver/src/test/java/com/fde/jerver/service/InterviewServiceTest.java`

**Interfaces:**

- Consumes: `InterviewRepository`, `InterviewQuestionRepository`, `InterviewAnswerRepository`, `InterviewReflectionRepository`, `InterviewDecisionRepository`, `InterviewFeedbackRepository`, `InterviewMapper`, `InterviewResponseAssembler` (all already injected)
- Produces: Complete implementations for `resumeInterview()`, `retryInterview()`, `generateFeedback()`, `exportInterview()`

- [ ] **Step 1: Write failing tests for TODO methods**

```java
// In InterviewServiceTest.java - uncomment and implement:
@Test @DisplayName("Should delegate to model gateway and save generated question")
void shouldDelegateToModelGateway() { /* ... */ }

@Test @DisplayName("Should retry question generation from same context")
void shouldRetryFromSameContext() { /* ... */ }

@Test @DisplayName("Should delegate to model gateway with answers and reflections")
void shouldDelegateWithAnswersAndReflections() { /* ... */ }

@Test @DisplayName("Should return portable interview data")
void shouldReturnPortableData() { /* ... */ }
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd apps/jerver && ./gradlew test --tests "InterviewServiceTest" -q`
Expected: FAIL (tests are commented/unimplemented)

- [ ] **Step 3: Implement `resumeInterview()` in InterviewServiceImpl.java:125-132**

Replace TODO with: Load interview, validate status is INTERRUPTED, call model gateway to generate next question, save InterviewQuestion, update interview status to GENERATING, return snapshot.

- [ ] **Step 4: Implement `retryInterview()` in InterviewServiceImpl.java:136-143**

Replace TODO with: Load interview, validate status is GENERATING (failed), call model gateway to retry last question generation, save new InterviewQuestion, return snapshot.

- [ ] **Step 5: Implement `generateFeedback()` in InterviewServiceImpl.java:194-201**

Replace TODO with: Load interview with all relations, validate status is COMPLETED, call model gateway with interview data to generate feedback, save InterviewFeedback, return result.

- [ ] **Step 6: Implement `exportInterview()` in InterviewServiceImpl.java:214-217**

Replace TODO with: Load interview with all relations, assemble complete export DTO (new DTO needed), return portable format.

- [ ] **Step 7: Run tests to verify they pass**

Run: `cd apps/jerver && ./gradlew test --tests "InterviewServiceTest" -q`
Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add apps/jerver/src/main/java/com/fde/jerver/service/InterviewServiceImpl.java apps/jerver/src/test/java/com/fde/jerver/service/InterviewServiceTest.java
git commit -m "feat: complete InterviewServiceImpl TODO methods (resume, retry, feedback, export)"
```

---

### Task 2: Complete InterviewServiceTest with Full Test Implementations

**Files:**

- Modify: `apps/jerver/src/test/java/com/fde/jerver/service/InterviewServiceTest.java`

**Interfaces:**

- Consumes: All mocks already declared in test class
- Produces: Fully implemented unit tests covering all 12 service operations

- [ ] **Step 1: Implement all 12 nested test classes with concrete test cases**

For each nested class (ListInterviewsTests through ExportInterviewTests), replace commented code with working Mockito tests. Use `@Mock` repositories, `@InjectMocks` service, `given()` stubs, and AssertJ assertions.

Key test data builders needed:

- `Interview` with `@Builder` and audit fields
- `InterviewQuestion`, `InterviewAnswer`, `InterviewReflection`, `InterviewDecision`, `InterviewFeedback` builders
- DTO request/response builders

- [ ] **Step 2: Run all service tests**

Run: `cd apps/jerver && ./gradlew test --tests "InterviewServiceTest" -q`
Expected: PASS (all 30+ test methods)

- [ ] **Step 3: Commit**

```bash
git add apps/jerver/src/test/java/com/fde/jerver/service/InterviewServiceTest.java
git commit -m "test: complete InterviewServiceTest with all 12 operation test suites"
```

---

### Task 3: Complete InterviewControllerTest with Full Test Implementations

**Files:**

- Modify: `apps/jerver/src/test/java/com/fde/jerver/controller/InterviewControllerTest.java`

**Interfaces:**

- Consumes: `MockMvcTester`, `@MockitoBean InterviewService`
- Produces: Fully implemented controller slice tests for all 12 endpoints

- [ ] **Step 1: Implement all 12 nested test classes with concrete test cases**

For each nested class (GetInterviewsTests through ExportInterviewTests), replace commented code with working MockMvcTester tests. Test:

- Happy path: correct status code, response body structure
- Validation errors: 400 with ApiError
- Not found: 404 with ApiError
- Conflict: 409 with ApiError (duplicate submission, state violations, limits)
- JSON serialization/deserialization

- [ ] **Step 2: Run all controller tests**

Run: `cd apps/jerver && ./gradlew test --tests "InterviewControllerTest" -q`
Expected: PASS (all 25+ test methods)

- [ ] **Step 3: Commit**

```bash
git add apps/jerver/src/test/java/com/fde/jerver/controller/InterviewControllerTest.java
git commit -m "test: complete InterviewControllerTest with all 12 endpoint test suites"
```

---

### Task 4: Add Missing Domain Logic in Service (State Transitions, Limits, Cascades)

**Files:**

- Modify: `apps/jerver/src/main/java/com/fde/jerver/service/InterviewServiceImpl.java`
- Modify: `apps/jerver/src/test/java/com/fde/jerver/service/InterviewServiceTest.java`

**Interfaces:**

- Consumes: Existing repositories, domain entities with mutation methods
- Produces: Complete business logic for state machine, counter limits, cascade delete

- [ ] **Step 1: Add state transition validation in `submitAnswer()` (line 99-103)**

Enhance to check: interview status must be READY or GENERATING, question exists and belongs to interview, question kind matches remaining limit (regular vs followup), enforce `maxRegular` and `maxFollowups` from interview config.

- [ ] **Step 2: Add optimistic locking handling in `interruptInterview()` and other @Transactional methods**

The `@Version` field on Interview entity enables optimistic locking. Add retry logic or let OptimisticLockException propagate to GlobalExceptionHandler (maps to 409).

- [ ] **Step 3: Implement cascade delete in `deleteInterview()` (line 205-211)**

Current implementation only deletes Interview. Add explicit cascade: delete all child entities (questions, answers, reflections, decisions, feedback) before deleting interview, or verify JPA cascade configuration on relationships.

- [ ] **Step 4: Add missing domain relationships (JPA @OneToMany etc.)**

Check if domain entities need explicit `@OneToMany` relationships for cascade delete to work, or if repository-level deletion is preferred.

- [ ] **Step 5: Run service tests**

Run: `cd apps/jerver && ./gradlew test --tests "InterviewServiceTest" -q`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add apps/jerver/src/main/java/com/fde/jerver/service/InterviewServiceImpl.java apps/jerver/src/test/java/com/fde/jerver/service/InterviewServiceTest.java
git commit -m "feat: add state transitions, limit enforcement, cascade delete to InterviewService"
```

---

### Task 5: Complete Integration Test with Testcontainers PostgreSQL

**Files:**

- Modify: `apps/jerver/src/test/java/com/fde/jerver/integration/FullInterviewFlowIntegrationTest.java`
- Test: Same file

**Interfaces:**

- Consumes: `BaseIntegrationTest` (Testcontainers PostgreSQL), `WebTestClient`, real HTTP endpoints
- Produces: End-to-end integration test covering full interview flow

- [ ] **Step 1: Implement the full integration test flow**

Uncomment and implement the 5-step flow:

1. Create interview → 202, verify status READY
2. Submit answers loop → 202 each, verify state transitions
3. Submit reflections → 200
4. Generate feedback → 202
5. Get result → 200 with complete data

- [ ] **Step 2: Add test data fixtures**

Create valid `InterviewCreateRequest`, `AnswerSubmitRequest`, `ReflectionSubmitRequest` with all required fields matching DTO validation.

- [ ] **Step 3: Run integration test**

Run: `cd apps/jerver && ./gradlew integrationTest --tests "FullInterviewFlowIntegrationTest" -q`
Expected: PASS (requires Testcontainers, may need `testcontainers.reuse.enable=true`)

- [ ] **Step 4: Commit**

```bash
git add apps/jerver/src/test/java/com/fde/jerver/integration/FullInterviewFlowIntegrationTest.java
git commit -m "test: complete FullInterviewFlowIntegrationTest end-to-end flow"
```

---

### Task 6: Add Repository Integration Tests

**Files:**

- Modify: `apps/jerver/src/test/java/com/fde/jerver/repository/InterviewRepositoryTest.java` (and 5 other repository test files)
- Test: Same files

**Interfaces:**

- Consumes: `@DataJpaTest` with H2, TestEntityManager, repository beans
- Produces: Working repository tests for all 6 entities

- [ ] **Step 1: Implement repository tests for all 6 entities**

Each repository test file (`InterviewRepositoryTest`, `InterviewQuestionRepositoryTest`, `InterviewAnswerRepositoryTest`, `InterviewFeedbackRepositoryTest`, `InterviewDecisionRepositoryTest`, `InterviewReflectionRepositoryTest`) should test:

- Save and find by ID
- Custom query methods (findByInterviewUuid, findByInterviewIdOrderBy..., etc.)
- Existence checks
- Count queries
- Delete operations

- [ ] **Step 2: Run all repository tests**

Run: `cd apps/jerver && ./gradlew test --tests "*RepositoryTest" -q`
Expected: PASS (all 6 test classes)

- [ ] **Step 3: Commit**

```bash
git add apps/jerver/src/test/java/com/fde/jerver/repository/*RepositoryTest.java
git commit -m "test: complete repository integration tests for all 6 entities"
```

---

### Task 7: Add Entity Unit Tests (JPA Mapping, Auditing)

**Files:**

- Modify: `apps/jerver/src/test/java/com/fde/jerver/domain/InterviewEntityTest.java` (and 5 other entity test files)
- Test: Same files

**Interfaces:**

- Consumes: `@DataJpaTest` or plain JUnit with TestEntityManager
- Produces: Unit tests for entity mapping, auditing, validation

- [ ] **Step 1: Implement entity tests for all 6 entities**

Each entity test should verify:

- Persistence and retrieval of all fields
- `@CreatedDate` / `@LastModifiedDate` auto-population
- `@Version` optimistic locking
- `@PrePersist` UUID generation (Interview)
- Enum persistence (STRING)
- Unique constraints
- Column definitions (TEXT, nullable, etc.)

- [ ] **Step 2: Run all entity tests**

Run: `cd apps/jerver && ./gradlew test --tests "*EntityTest" -q`
Expected: PASS (all 6 test classes)

- [ ] **Step 3: Commit**

```bash
git add apps/jerver/src/test/java/com/fde/jerver/domain/*EntityTest.java
git commit -m "test: complete entity unit tests for all 6 interview entities"
```

---

### Task 8: Verify OpenAPI Documentation and Build

**Files:**

- Verify: `apps/jerver/src/main/java/com/fde/jerver/controller/InterviewController.java` (OpenAPI annotations)
- Test: `./gradlew spotlessCheck`, `./gradlew buildHealth`, `./gradlew test`

**Interfaces:**

- Consumes: All controller `@Operation`, `@ApiResponse`, `@Tag` annotations
- Produces: Complete OpenAPI spec at `/api/swagger-ui.html`

- [ ] **Step 1: Run format check**

Run: `cd apps/jerver && ./gradlew spotlessCheck -q`
Expected: PASS (no formatting violations)

- [ ] **Step 2: Run dependency analysis**

Run: `cd apps/jerver && ./gradlew buildHealth -q`
Expected: Report generated; review any unused or undeclared dependency advice.

- [ ] **Step 3: Run full test suite**

Run: `cd apps/jerver && ./gradlew test -q`
Expected: PASS (all unit + integration tests)

- [ ] **Step 4: Run integration tests separately**

Run: `cd apps/jerver && ./gradlew integrationTest -q`
Expected: PASS (Testcontainers PostgreSQL)

- [ ] **Step 5: Manual OpenAPI verification (optional)**

Start app: `./gradlew bootRun`, visit `http://localhost:8080/api/swagger-ui.html`, verify all 12 interview endpoints documented with request/response schemas.

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "chore: verify build, tests, OpenAPI docs for interview domain completion"
```

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-11-20-jerver-interview-domain-completion.md`. Please review the plan. Which execution approach would you prefer?**

- **Subagent-driven** - A fresh subagent implements each task and a fresh reviewer checks it before the next one starts, then a whole-branch review at the end. Most thorough; costs a fresh context per task and per review.
- **Native** - I implement every task myself in this session, the way this harness runs work, then one fresh reviewer on the most capable model checks the whole branch. Cheapest and fastest; no independent review until the end. Runs well with a mid-tier session model, since the plan carries the design.

**For this plan I recommend Native, because** the tasks are highly sequential (each builds on the previous), interfaces are well-defined by existing code, and a shipped mistake would only affect this single service module. The 8 tasks are manageable in one session with the plan as context. Does the plan capture what you want, and which approach should we use?

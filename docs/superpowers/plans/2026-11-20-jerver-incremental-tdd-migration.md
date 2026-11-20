# JERver Incremental TDD Migration Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Supersedes:** No prior plan exists for this migration. This is the first comprehensive plan for JERver TDD implementation.

**Linked from:** Will be referenced in `AGENTS.md` and `CLAUDE.md` for future sessions.

**User Instruction:** "결국 어떤 방식으로든 점진적인 git commit이 이루어져야 한다. @\"Java Spring (Spring Boot 4.1.2) MVC 실전 테스트 아키텍처 교재 OrderHub 프로젝트 최적 구현 가이드.md\" 내용을 활용해서 거시적인 관점에서 유즈케이스와 서비스 플로우가 드러나는 코드 베이스까지는 구현하고, 작업 단위별로 커밋하면서 결과적으로 git에 변경사항이 존재하지 않도록 만들고 싶다."

**Goal:** Implement JERver (Java Spring Boot 4.1.2) interview system following TDD bottom-up approach (Domain → Repository → Service → Controller → Integration), committing each test+implementation pair incrementally so git shows no uncommitted changes at the end.

**Architecture:** Spring Boot 4.1.2 MVC with layered architecture: Controller (WebMvcTest) → Service (Unit test with Mockito) → Repository (DataJpaTest) → Domain (JPA entities). Testcontainers PostgreSQL for integration tests. WireMock for external API mocking (Ollama, Groq). Pact for contract testing if MSA boundaries exist.

**Tech Stack:** Java 25, Spring Boot 4.1.2, Spring Data JPA, Hibernate, H2 (slice tests), Testcontainers PostgreSQL 15 (integration), WireMock (outbound HTTP mocking), JUnit 5, Mockito/BDDMockito, AssertJ, MapStruct, Lombok, Gradle (Kotlin DSL)

**Spec:**

- `/home/mia/Github/FDE-interview-game/apps/jerver/TDD_PLAN.md` (detailed test stories)
- `/home/mia/Github/FDE-interview-game/apps/jerver/TEST_STORY_TEMPLATE.md` (story format)
- OrderHub guide principles (test pyramid 70/15/15, slice tests, BaseIntegrationTest pattern)

## Global Constraints

- Spring Boot 4.1.2 (not 3.x) — use `@MockitoBean` not `@MockBean` for Spring-managed mocks
- Java 25 toolchain — use modern language features (records, pattern matching)
- Test pyramid: Unit 70-80%, Integration 15-20%, E2E 5-10%
- Every test must have a story (What, Why, Boundary, Risk) per TEST_STORY_TEMPLATE.md
- Bottom-up TDD: Domain → Repository → Service → Controller → Integration
- One test class per production class
- Use `@DataJpaTest` for repositories, `@WebMvcTest` for controllers, `@SpringBootTest` only for integration
- AssertJ for all assertions
- No `@DirtiesContext` unless absolutely necessary (use BaseIntegrationTest for context caching)
- Incremental commits: each task = test + implementation + commit

## Review Focus

<!--prettier-ignore-->
| Input / Condition                              | Expected Behavior                                  | Owning Task |
| ---------------------------------------------- | -------------------------------------------------- | ----------- |
| Concurrent interview updates (optimistic lock) | `OptimisticLockException` thrown, no lost updates  | Task 1.4    |
| Duplicate answer submission (submissionId)     | 409 Conflict, idempotent retry                     | Task 3.4    |
| Model gateway timeout/unavailable              | 503 with Retry-After header, interview preserved   | Task 3.7    |
| Interview deadline expiry                      | Background job marks INTERRUPTED, no resource leak | Task 5.2    |
| Invalid profile ID on create                   | 404 Not Found with clear message                   | Task 3.1    |

---

### Task 1: Domain Entity Tests (Phase 1 Complete - Already Passing)

**Status:** ✅ **DONE** - All 10 tests in `InterviewEntityTest` pass. Other entity tests exist but not yet run.

**Files:**

- `src/test/java/com/fde/jerver/domain/InterviewEntityTest.java` (passing)
- `src/test/java/com/fde/jerver/domain/InterviewQuestionEntityTest.java`
- `src/test/java/com/fde/jerver/domain/InterviewAnswerEntityTest.java`
- `src/test/java/com/fde/jerver/domain/InterviewReflectionEntityTest.java`
- `src/test/java/com/fde/jerver/domain/InterviewDecisionEntityTest.java`
- `src/test/java/com/fde/jerver/domain/InterviewFeedbackEntityTest.java`
- `src/main/java/com/fde/jerver/domain/*.java` (entities)

**Note:** InterviewEntityTest passes. Run remaining 5 entity test classes to verify.

- [ ] **Step 1.1: Run all domain entity tests**

```bash
./gradlew test --tests "*EntityTest"
```

Expected: All 6 entity test classes pass (36 tests total)

- [ ] **Step 1.2: Commit**

```bash
git add src/test/java/com/fde/jerver/domain/*EntityTest.java
git commit -m "test: complete Phase 1 domain entity tests (6 entities, 36 tests)"
```

---

### Task 2: Repository Tests (Phase 2 - Currently Passing)

**Status:** ✅ **DONE** - All 6 repository test classes pass.

**Files:**

- `src/test/java/com/fde/jerver/repository/*RepositoryTest.java` (6 classes)
- `src/main/java/com/fde/jerver/repository/*.java` (6 repositories)

- [ ] **Step 2.1: Run all repository tests**

```bash
./gradlew test --tests "*RepositoryTest"
```

Expected: All 6 repository test classes pass

- [ ] **Step 2.2: Commit**

```bash
git add src/test/java/com/fde/jerver/repository/*RepositoryTest.java
git commit -m "test: complete Phase 2 repository tests (6 repositories)"
```

---

### Task 3: Service Layer Tests + Implementation (Phase 3)

**Status:** Service tests compile but need implementation. 4 service interfaces exist with partial implementations.

**Interfaces to Implement:**

- `InterviewService` (12 methods) → `InterviewServiceImpl`
- `ProfileService` (2 methods) → `ProfileServiceImpl`
- `ModelService` (2 methods) → `ModelServiceImpl`
- `RuntimeService` (1 method) → `RuntimeServiceImpl`

**Files:**

- `src/test/java/com/fde/jerver/service/*ServiceTest.java` (4 test classes)
- `src/main/java/com/fde/jerver/service/*Service.java` (interfaces)
- `src/main/java/com/fde/jerver/service/*ServiceImpl.java` (implementations)
- `src/main/java/com/fde/jerver/mapper/InterviewMapper.java`
- `src/main/java/com/fde/jerver/assembler/InterviewResponseAssembler.java`

#### Task 3.1: ProfileService (Simplest - Start Here)

**Tests:** `ProfileServiceTest` (2 tests: listProfiles, getProfile)

- [ ] **Step 3.1.1: Write failing test for `listProfiles()`**

```java
// ProfileServiceTest.java
@Test
void shouldReturnProfileSummaries() {
    // Given: Profile catalog returns profiles
    given(profileCatalog.getAllProfiles()).willReturn(List.of(profile1, profile2));

    // When
    List<ProfileSummaryResponse> result = profileService.listProfiles();

    // Then
    assertThat(result).hasSize(2);
    assertThat(result.get(0).getProfileId()).isEqualTo(profile1.getId());
    then(profileCatalog).should().getAllProfiles();
}
```

Run: `./gradlew test --tests "ProfileServiceTest.shouldReturnProfileSummaries"` → FAIL

- [ ] **Step 3.1.2: Implement `ProfileServiceImpl.listProfiles()`**

```java
// ProfileServiceImpl.java
@Service @RequiredArgsConstructor @Transactional(readOnly = true)
public class ProfileServiceImpl implements ProfileService {
    private final ProfileCatalog profileCatalog;
    private final ProfileMapper profileMapper;

    @Override
    public List<ProfileSummaryResponse> listProfiles() {
        return profileCatalog.getAllProfiles().stream()
            .map(profileMapper::toSummaryResponse)
            .toList();
    }
}
```

Run test → PASS

- [ ] **Step 3.1.3: Write failing test for `getProfile()` (not found)**

```java
@Test
void shouldThrowWhenProfileNotFound() {
    given(profileCatalog.getProfile("unknown")).willReturn(Optional.empty());

    assertThatThrownBy(() -> profileService.getProfile("unknown"))
        .isInstanceOf(ProfileNotFoundException.class)
        .hasMessageContaining("unknown");
}
```

- [ ] **Step 3.1.4: Implement `getProfile()` with exception**

Run test → PASS

- [ ] **Step 3.1.5: Commit ProfileService**

```bash
git add src/test/java/com/fde/jerver/service/ProfileServiceTest.java \
         src/main/java/com/fde/jerver/service/ProfileServiceImpl.java \
         src/main/java/com/fde/jerver/mapper/ProfileMapper.java
git commit -m "feat: implement ProfileService (listProfiles, getProfile) with tests"
```

#### Task 3.2: RuntimeService (Simple)

**Tests:** `RuntimeServiceTest` (1 test: getRuntime)

- [ ] **Step 3.2.1-3.2.4: Same TDD cycle for RuntimeService**

- [ ] **Step 3.2.5: Commit**

```bash
git commit -m "feat: implement RuntimeService (getRuntime) with test"
```

#### Task 3.3: ModelService (External Gateway)

**Tests:** `ModelServiceTest` (2 tests: listModels, showModel)

Requires mocking `OllamaGateway` and `GroqGateway`.

- [ ] **Step 3.3.1-3.3.5: TDD cycle for ModelService**

Key: Use `@MockitoBean` for gateways in test, `WebClient` or `RestClient` in impl.

- [ ] **Step 3.3.5: Commit**

```bash
git commit -m "feat: implement ModelService (listModels, showModel) with gateway mocks"
```

#### Task 3.4: InterviewService - Core Domain (Largest)

**Tests:** `InterviewServiceTest` (12 tests per TDD_PLAN.md)

**Implementation Order (per TDD_PLAN.md):**

1. `listInterviews()` - simple delegation
2. `createInterview()` - saves interview, returns snapshot
3. `getInterview()` - loads all relations, assembles snapshot
4. `submitAnswer()` - validates state, saves answer, increments counter, idempotent on submissionId
5. `resumeInterview()` - delegates to ModelGateway
6. `retryInterview()` - delegates to ModelGateway
7. `interruptInterview()` - status change to INTERRUPTED
8. `getResult()` - assembles full result
9. `submitReflections()` - saves reflections, returns result
10. `generateFeedback()` - delegates to ModelGateway
11. `deleteInterview()` - cascade delete
12. `exportInterview()` - delegates to assembler

**Dependencies:** `InterviewRepository`, `InterviewQuestionRepository`, `InterviewAnswerRepository`, `InterviewReflectionRepository`, `InterviewDecisionRepository`, `InterviewFeedbackRepository`, `InterviewMapper`, `InterviewResponseAssembler`, `ModelGateway`

- [ ] **Step 3.4.1: Write failing test for `listInterviews()`**

```java
// InterviewServiceTest.java
@ExtendWith(MockitoExtension.class)
class InterviewServiceTest {
    @Mock InterviewRepository interviewRepository;
    @Mock InterviewMapper interviewMapper;
    @InjectMocks InterviewServiceImpl interviewService;

    @Test
    void shouldReturnPagedInterviewSummaries() {
        given(interviewRepository.findAll()).willReturn(List.of(interview1, interview2));
        given(interviewMapper.toSummaryResponse(interview1)).willReturn(summary1);
        given(interviewMapper.toSummaryResponse(interview2)).willReturn(summary2);

        List<InterviewSummaryResponse> result = interviewService.listInterviews();

        assertThat(result).hasSize(2);
        then(interviewRepository).should().findAll();
    }
}
```

- [ ] **Step 3.4.2: Implement `listInterviews()`**

- [ ] **Step 3.4.3-3.4.24: Repeat TDD cycle for each of 12 methods**

**Critical Implementation Details for Complex Methods:**

`submitAnswer()`:

```java
@Transactional
public InterviewSnapshotResponse submitAnswer(UUID interviewId, AnswerSubmitRequest request) {
    Interview interview = interviewRepository.findByInterviewId(interviewId)
        .orElseThrow(() -> InterviewOperationException.notFound(...));

    // State validation
    if (interview.getStatus() != READY && interview.getStatus() != GENERATING) {
        throw InterviewOperationException.conflict("Cannot submit answer to interview in status: " + interview.getStatus());
    }

    // Idempotency check
    if (answerRepository.existsBySubmissionId(request.getSubmissionId())) {
        throw InterviewOperationException.conflict("Answer already submitted: " + request.getSubmissionId());
    }

    // Save answer
    InterviewAnswer answer = InterviewAnswer.builder()
        .submissionId(request.getSubmissionId())
        .interviewId(interviewId)
        .questionId(request.getQuestionId())
        .text(request.getText())
        .inputMode(InterviewAnswer.InputMode.valueOf(request.getInputMode().toUpperCase()))
        .build();
    answerRepository.save(answer);

    // Increment counter
    interview.setRegularQuestionCount(interview.getRegularQuestionCount() + 1);
    interviewRepository.save(interview);

    return getInterview(interviewId); // Reload with relations
}
```

`interruptInterview()` - Optimistic locking:

```java
@Transactional
public InterviewSnapshotResponse interruptInterview(UUID interviewId) {
    Interview interview = interviewRepository.findByInterviewId(interviewId)
        .orElseThrow(() -> InterviewOperationException.notFound(...));

    interview.setStatus(Interview.InterviewStatus.INTERRUPTED);
    interviewRepository.save(interview); // @Version auto-increments, throws OptimisticLockException if stale

    return getInterview(interviewId);
}
```

- [ ] **Step 3.4.25: Commit InterviewService (may split into multiple commits)**

```bash
# After each method or logical group:
git add src/test/java/com/fde/jerver/service/InterviewServiceTest.java \
         src/main/java/com/fde/jerver/service/InterviewServiceImpl.java \
         src/main/java/com/fde/jerver/mapper/InterviewMapper.java \
         src/main/java/com/fde/jerver/assembler/InterviewResponseAssembler.java
git commit -m "feat: implement InterviewService.listInterviews/createInterview/getInterview with tests"

git commit -m "feat: implement InterviewService.submitAnswer with idempotency and validation"

git commit -m "feat: implement InterviewService.interruptInterview with optimistic locking"

# ... etc for remaining methods
```

---

### Task 4: Controller Tests + Implementation (Phase 4)

**Status:** 27 controller tests fail due to missing mocks for external dependencies (gateways, catalogs).

**Controllers:**

- `InterviewController` (12 endpoints)
- `ProfileController` (2 endpoints)
- `ModelController` (2 endpoints)
- `HealthController` (1 endpoint)
- `RuntimeController` (1 endpoint)

**Files:**

- `src/test/java/com/fde/jerver/controller/*ControllerTest.java` (5 test classes)
- `src/main/java/com/fde/jerver/controller/*.java` (5 controllers)
- `src/main/java/com/fde/jerver/config/ControllerTestConfig.java` (new - shared test config)

#### Task 4.1: Create Shared Test Configuration

- [ ] **Step 4.1.1: Create `ControllerTestConfig`**

```java
// src/test/java/com/fde/jerver/config/ControllerTestConfig.java
@TestConfiguration
public class ControllerTestConfig {
    @Bean @Primary ModelGateway modelGateway() { return Mockito.mock(ModelGateway.class); }
    @Bean @Primary OllamaGateway ollamaGateway() { return Mockito.mock(OllamaGateway.class); }
    @Bean @Primary GroqGateway groqGateway() { return Mockito.mock(GroqGateway.class); }
    @Bean @Primary ProfileCatalog profileCatalog() { return Mockito.mock(ProfileCatalog.class); }
    @Bean @Primary AppProperties appProperties() { return Mockito.mock(AppProperties.class); }
}
```

- [ ] **Step 4.1.2: Apply to each `@WebMvcTest`**

```java
// Example: InterviewControllerTest.java
@WebMvcTest(InterviewController.class)
@Import(ControllerTestConfig.class)
class InterviewControllerTest {
    @Autowired MockMvcTester mvc;
    @MockitoBean InterviewService interviewService;
    // ... tests
}
```

- [ ] **Step 4.1.3: Commit test config**

```bash
git add src/test/java/com/fde/jerver/config/ControllerTestConfig.java
git commit -m "test: add shared ControllerTestConfig for @WebMvcTest mocks"
```

#### Task 4.2: HealthController (Simplest - Start Here)

- [ ] **Step 4.2.1-4.2.4: TDD cycle for `GET /api/health` → 200 + {"status":"ok"}**

- [ ] **Step 4.2.5: Commit**

```bash
git commit -m "feat: implement HealthController with test"
```

#### Task 4.3: ProfileController

- [ ] **Step 4.3.1-4.3.5: TDD cycle for 2 endpoints**

Uses `ProfileService` (already implemented in Task 3.1).

- [ ] **Step 4.3.5: Commit**

```bash
git commit -m "feat: implement ProfileController (GET /api/profiles, GET /api/profiles/{id}) with tests"
```

#### Task 4.4: RuntimeController

- [ ] **Step 4.4.1-4.4.5: TDD cycle for 1 endpoint**

Uses `RuntimeService` (Task 3.2).

- [ ] **Step 4.4.5: Commit**

#### Task 4.5: ModelController

- [ ] **Step 4.5.1-4.5.5: TDD cycle for 2 endpoints**

Uses `ModelService` (Task 3.3) + mocks `OllamaGateway`/`GroqGateway` via ControllerTestConfig.

- [ ] **Step 4.5.5: Commit**

```bash
git commit -m "feat: implement ModelController with gateway mocks"
```

#### Task 4.6: InterviewController (Largest - 12 endpoints)

**Endpoints per TDD_PLAN.md:**

1. `GET /api/interviews` → 200 list
2. `POST /api/interviews` → 202 snapshot
3. `GET /api/interviews/{id}` → 200 snapshot
4. `POST /api/interviews/{id}/answers` → 202 snapshot
5. `POST /api/interviews/{id}/resume` → 202 snapshot
6. `POST /api/interviews/{id}/retry` → 202 snapshot
7. `POST /api/interviews/{id}/interrupt` → 200 snapshot
8. `GET /api/interviews/{id}/result` → 200 result
9. `POST /api/interviews/{id}/reflections` → 200 result
10. `POST /api/interviews/{id}/feedback` → 202 result
11. `POST /api/interviews/{id}/delete` → 200 deleted
12. `GET /api/interviews/{id}/export` → 200 snapshot

- [ ] **Step 4.6.1-4.6.24: TDD cycle for each endpoint (group by logical flows)**

**Test Pattern for Controllers (per OrderHub guide):**

```java
@WebMvcTest(InterviewController.class)
@Import(ControllerTestConfig.class)
class InterviewControllerTest {
    @Autowired MockMvcTester mvc;
    @MockitoBean InterviewService interviewService;

    @Test
    void shouldCreateInterviewAndReturn202() {
        // Given
        InterviewCreateRequest request = new InterviewCreateRequest(...);
        InterviewSnapshotResponse response = snapshotResponse();
        given(interviewService.createInterview(any())).willReturn(response);

        // When/Then
        mvc.post().uri("/api/interviews")
            .contentType(MediaType.APPLICATION_JSON)
            .content(objectMapper.writeValueAsString(request))
            .exchange()
            .expect(status().isAccepted())
            .expect(body().json(objectMapper.writeValueAsString(response)));

        then(interviewService).should().createInterview(any());
    }
}
```

- [ ] **Step 4.6.25: Commit InterviewController (multiple commits)**

```bash
git commit -m "feat: implement InterviewController list/create/get with tests"
git commit -m "feat: implement InterviewController submitAnswer/resume/retry with tests"
git commit -m "feat: implement InterviewController interrupt/result/reflections with tests"
git commit -m "feat: implement InterviewController feedback/delete/export with tests"
```

---

### Task 5: Global Exception Handler + Integration Tests (Phase 5)

**Status:** Not started. Need `GlobalExceptionHandler` and integration tests.

#### Task 5.1: GlobalExceptionHandler

**Files:**

- `src/main/java/com/fde/jerver/exception/GlobalExceptionHandler.java`
- `src/test/java/com/fde/jerver/integration/ExceptionHandlingIntegrationTest.java`

**Exception Mappings (per TDD_PLAN.md):**

- `MethodArgumentNotValidException` → 400 (field errors)
- `EntityNotFoundException` → 404
- `DataIntegrityViolationException` (unique constraint) → 409
- `InterviewOperationException` (conflict) → 409
- `ModelGatewayException` → 503 + Retry-After
- Generic `Exception` → 500

- [ ] **Step 5.1.1: Write integration test for each exception mapping**

```java
@SpringBootTest
@AutoConfigureMockMvc
@Import(ControllerTestConfig.class)
class ExceptionHandlingIntegrationTest {
    @Autowired MockMvcTester mvc;
    @MockitoBean InterviewService interviewService;

    @Test
    void shouldReturn400ForValidationError() {
        given(interviewService.createInterview(any())).willThrow(
            new MethodArgumentNotValidException(...)
        );

        mvc.post().uri("/api/interviews").contentType(JSON).content("{}").exchange()
            .expect(status().isBadRequest())
            .expect(body().jsonPath("$.code").value("VALIDATION_ERROR"));
    }
}
```

- [ ] **Step 5.1.2: Implement `GlobalExceptionHandler`**

```java
@ControllerAdvice
class GlobalExceptionHandler {
    @ExceptionHandler(MethodArgumentNotValidException.class)
    @ResponseStatus(HttpStatus.BAD_REQUEST)
    ApiError handleValidation(MethodArgumentNotValidException ex) { ... }

    @ExceptionHandler(EntityNotFoundException.class)
    @ResponseStatus(HttpStatus.NOT_FOUND)
    ApiError handleNotFound(EntityNotFoundException ex) { ... }

    @ExceptionHandler(DataIntegrityViolationException.class)
    @ResponseStatus(HttpStatus.CONFLICT)
    ApiError handleConflict(DataIntegrityViolationException ex) { ... }

    @ExceptionHandler(ModelGatewayException.class)
    @ResponseStatus(HttpStatus.SERVICE_UNAVAILABLE)
    ApiError handleGateway(ModelGatewayException ex, HttpServletResponse response) {
        response.setHeader("Retry-After", "30");
        return ApiError.gatewayUnavailable(ex.getMessage());
    }
}
```

- [ ] **Step 5.1.3: Commit**

```bash
git commit -m "feat: implement GlobalExceptionHandler with integration tests"
```

#### Task 5.2: BaseIntegrationTest + Testcontainers Setup

**Files:**

- `src/test/java/com/fde/jerver/support/BaseIntegrationTest.java`
- `src/test/resources/application-integration-test.yml`

- [ ] **Step 5.2.1: Create `BaseIntegrationTest` (per OrderHub guide)**

```java
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@ActiveProfiles("integration-test")
@Testcontainers
public abstract class BaseIntegrationTest {
    @Container
    protected static final PostgreSQLContainer<?> postgres =
        new PostgreSQLContainer<>("postgres:15")
            .withDatabaseName("testdb")
            .withUsername("test")
            .withPassword("test");

    @DynamicPropertySource
    static void configureProperties(DynamicPropertyRegistry registry) {
        registry.add("spring.datasource.url", postgres::getJdbcUrl);
        registry.add("spring.datasource.username", postgres::getUsername);
        registry.add("spring.datasource.password", postgres::getPassword);
    }
}
```

- [ ] **Step 5.2.2: Create `application-integration-test.yml`**

```yaml
spring:
  jpa:
    hibernate:
      ddl-auto: create-drop
    show-sql: true
  flyway:
    enabled: false

app:
  ollama:
    base-url: http://localhost:11434 # Will be overridden by WireMock
  groq:
    api-key: test-key
```

- [ ] **Step 5.2.3: Commit**

```bash
git commit -m "test: add BaseIntegrationTest with Testcontainers PostgreSQL"
```

#### Task 5.3: Full Interview Flow Integration Test

**Files:**

- `src/test/java/com/fde/jerver/integration/FullInterviewFlowIntegrationTest.java`
- `src/test/java/com/fde/jerver/integration/ErrorHandlingIntegrationTest.java` (already exists)

- [ ] **Step 5.3.1: Write integration test for complete flow**

```java
class FullInterviewFlowIntegrationTest extends BaseIntegrationTest {
    @Autowired MockMvcTester mvc;
    @Autowired InterviewRepository interviewRepository;
    @RegisterExtension static WireMockExtension wireMock = WireMockExtension.newInstance()
        .options(wireMockConfig().port(0)).build(); // Random port

    @DynamicPropertySource
    static void wireMockProperties(DynamicPropertyRegistry registry) {
        registry.add("app.ollama.base-url", () -> "http://localhost:" + wireMock.getPort());
    }

    @Test
    void shouldCompleteFullInterviewFlow() {
        // 1. Create interview
        InterviewCreateRequest createReq = ...;
        InterviewSnapshotResponse created = mvc.post().uri("/api/interviews")...
            .expect(status().isAccepted()).expect(body().json(...)).returnResult();

        UUID interviewId = created.getInterviewId();

        // 2. Stub Ollama for question generation
        wireMock.stubFor(post("/api/generate").willReturn(...));

        // 3. Resume → get first question
        InterviewSnapshotResponse resumed = mvc.post().uri("/api/interviews/{id}/resume", interviewId)....
            .expect(status().isAccepted()).returnResult();

        // 4. Submit answers (loop through questions)
        for (Question q : resumed.getQuestions()) {
            AnswerSubmitRequest ansReq = ...;
            mvc.post().uri("/api/interviews/{id}/answers", interviewId)...
                .expect(status().isAccepted());
        }

        // 5. Submit reflections
        ReflectionSubmitRequest reflReq = ...;
        mvc.post().uri("/api/interviews/{id}/reflections", interviewId)...
            .expect(status().isOk());

        // 6. Generate feedback (stub Ollama)
        wireMock.stubFor(post("/api/chat").willReturn(...));
        mvc.post().uri("/api/interviews/{id}/feedback", interviewId)....
            .expect(status().isAccepted());

        // 7. Get final result
        InterviewResultResponse result = mvc.get().uri("/api/interviews/{id}/result", interviewId)...
            .expect(status().isOk()).returnResult();

        assertThat(result.getFeedback()).isNotNull();
        assertThat(result.getAnswers()).hasSize(expectedCount);
    }
}
```

- [ ] **Step 5.3.2: Run integration test**

```bash
./gradlew test --tests "FullInterviewFlowIntegrationTest"
```

- [ ] **Step 5.3.3: Commit**

```bash
git commit -m "test: add full interview flow integration test with Testcontainers + WireMock"
```

---

### Task 6: Contract Tests (Optional - If MSA Boundaries Exist)

**Status:** Only if `jerver` communicates with other services via HTTP.

**Files:**

- `src/test/java/com/fde/jerver/contract/*ContractTest.java`
- Pact broker configuration

- [ ] **Step 6.1: Add Pact dependencies to build.gradle.kts**

```kotlin
testImplementation("au.com.dius.pact.consumer:junit5:4.6.0")
testImplementation("au.com.dius.pact.provider:junit5:4.6.0")
```

- [ ] **Step 6.2: Write consumer contract tests for external APIs (Ollama, Groq)**

- [ ] **Step 6.3: Write provider contract tests if jerver exposes APIs to other services**

- [ ] **Step 6.4: Commit**

---

### Task 7: CI/CD Pipeline Configuration

**Files:**

- `.github/workflows/ci.yml` (update for Testcontainers)
- `gradle.properties` (Testcontainers config)

- [ ] **Step 7.1: Configure GitHub Actions for Testcontainers**

```yaml
# .github/workflows/ci.yml additions
services:
  postgres:
    image: postgres:15
    env:
      POSTGRES_DB: testdb
      POSTGRES_USER: test
      POSTGRES_PASSWORD: test
    ports: ["5432:5432"]
    options: >-
      --health-cmd pg_isready
      --health-interval 10s
      --health-timeout 5s
      --health-retries 5
```

- [ ] **Step 7.2: Add Testcontainers properties**

```properties
# gradle.properties
testcontainers.reuse.enable=true
testcontainers.ryuk.disabled=true
```

- [ ] **Step 7.3: Commit**

```bash
git commit -m "ci: configure Testcontainers for CI/CD pipeline"
```

---

### Task 8: Final Verification & Cleanup

- [ ] **Step 8.1: Run full test suite**

```bash
./gradlew clean test
```

Expected: All tests pass (Unit + Slice + Integration)

- [ ] **Step 8.2: Verify no uncommitted changes**

```bash
git status
```

Expected: Clean working tree

- [ ] **Step 8.3: Generate test report**

```bash
./gradlew jacocoTestReport
```

- [ ] **Step 8.4: Final commit if any cleanup needed**

---

## Execution Order Summary

<!--prettier-ignore-->
| Phase          | Tasks             | Estimated Commits |
| -------------- | ----------------- | ----------------- |
| 1. Domain      | Task 1 (verify)   | 1                 |
| 2. Repository  | Task 2 (verify)   | 1                 |
| 3. Service     | Tasks 3.1-3.4     | 8-12              |
| 4. Controller  | Tasks 4.1-4.6     | 10-15             |
| 5. Integration | Tasks 5.1-5.3     | 3-5               |
| 6. Contract    | Task 6 (optional) | 2-3               |
| 7. CI/CD       | Task 7            | 1                 |
| 8. Final       | Task 8            | 1                 |

**Total Estimated Commits:** 27-39 incremental commits

Each commit = one test+implementation pair that can be independently reviewed.

---

## Notes for Implementer

1. **Follow TDD_PLAN.md test story IDs exactly** — each test method name should match the story ID (e.g., `shouldReturnProfileSummaries` maps to Test 3.2.1)

2. **Use OrderHub patterns:**
   - `@MockitoBean` for Spring-managed mocks (Spring Boot 4.1.2)
   - `BDDMockito` (`given`/`willAnswer`/`then`) for readable tests
   - `ArgumentCaptor` for verifying objects passed to void methods
   - `BaseIntegrationTest` for context caching across integration tests

3. **Test Data Builders:** Create `TestDataBuilder` utility classes for complex object graphs (Interview with questions/answers/reflections)

4. **WireMock for External APIs:** All Ollama/Groq calls must be mocked via WireMock in integration tests — never hit real endpoints

5. **Incremental Commits:** Commit after each logical group. Never leave failing tests on main branch.

6. **Run Tests Frequently:** `./gradlew test --tests "*SpecificTest*"` for fast feedback during TDD cycles.

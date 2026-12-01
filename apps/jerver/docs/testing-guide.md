# Testing Guide

## Test Story Template

Every test must have a **story** explaining What, Why, and How units connect at boundaries.

### Story Structure

````markdown
### Test Story: <Test Name>

**Story ID**: <Phase>.<Section>.<Number> (e.g., 1.1.1)

**User Journey**:

> As a <role>, I want <capability>, so that <outcome>.

**What This Test Verifies**:

- <Specific behavior/assertion 1>
- <Specific behavior/assertion 2>

**Why This Matters**:

- <Business/technical reason 1>
- <Business/technical reason 2>

**Boundary Connections**:

- <Layer A> → <Layer B>: <What flows across the boundary>
- <Layer B> → <Layer C>: <What flows across the boundary>

**Test Scenario**:

```java
// Given: <preconditions>
// When: <action>
// Then: <expected outcome>
```
````

**Assertions** (AssertJ fluent style):

```java
assertThat(result).isNotNull();
assertThat(result.getField()).isEqualTo(expected);
```

### Example: Interview Entity UUID Mapping

**Story ID**: 1.1.1

**User Journey**:

> As a **system**, I want **each interview to have a globally unique, immutable identifier**, so that **interviews can be reliably tracked across distributed services without collisions**.

**What This Test Verifies**:

- `@Id` UUID is generated on persist
- UUID is immutable (updatable = false)
- UUID column maps to `interview_id` in database

**Why This Matters**:

- Prevents ID collisions in distributed interview sessions
- Enables correlation across microservices
- Audit trail integrity — immutable IDs mean history cannot be rewritten

**Boundary Connections**:

- Domain → Repository: UUID flows as primary key in `save()` and `findById()`
- Repository → Service: Service receives Interview with populated UUID for business logic
- Service → Controller: UUID exposed in API responses as `interviewId` for client tracking

---

## Story Categories by Layer

<!--prettier-ignore-->
| Layer | Story Focus | Example |
|-------|-------------|---------|
| **Domain** | Data integrity, mapping correctness, invariants | "UUID persists correctly", "Optimistic locking prevents lost updates" |
| **Repository** | Query correctness, pagination, custom JPQL | "findByProfileId returns paginated results sorted by createdAt desc" |
| **Service** | Business rules, orchestration, error handling | "submitAnswer increments question counter", "retryInterview delegates to model gateway" |
| **Controller** | HTTP contract, status codes, serialization | "POST /answers returns 202 with snapshot", "Validation error returns 400 with field errors" |
| **Integration** | End-to-end flows, cross-layer wiring | "Full interview: create → answer → reflect → feedback → result" |

---

## Risk Statement Templates

Every story must answer: **"If this test didn't exist, what could go wrong?"**

<!--prettier-ignore-->
| Risk Category | Example Consequence | Test Prevents |
|---------------|---------------------|---------------|
| **Data Corruption** | Duplicate interviews, lost updates | UUID uniqueness, `@Version` locking |
| **Business Logic Error** | Wrong question count, skipped feedback | Counter increments, state transitions |
| **API Contract Break** | Client gets 500 instead of 404 | Controller error mapping tests |
| **Performance Regression** | N+1 queries, unbounded results | Pagination, query plan tests |
| **Security/Validation** | SQL injection, ID traversal | Input validation, authorization tests |

### Risk Statement Templates

<!--prettier-ignore-->
| Risk Type | Template |
|-----------|----------|
| Data Corruption | "Without this test, **<specific corruption>** could occur, leading to **<consequence>**" |
| Logic Error | "Without this test, **<business rule>** could be violated, causing **<user impact>**" |
| Contract Break | "Without this test, **<API contract>** could change silently, breaking **<client behavior>**" |
| Performance | "Without this test, **<query pattern>** could regress to **<bad complexity>**, causing **<symptom>**" |
| Security | "Without this test, **<vulnerability>** could allow **<attack>**, exposing **<data>**" |

---

## Boundary Connection Patterns

<!--prettier-ignore-->
| Layer Boundary | Data Flow | Test Verifies |
|----------------|-----------|---------------|
| Domain → Repository | Entity with PK, timestamps, version | `save()` returns populated entity |
| Repository → Service | Optional, List, Page, count | Query returns expected shape |
| Service → Controller | DTO/Response objects | Mapper/Assembler produces correct JSON |
| Controller → Client | HTTP status + JSON body | MockMvc asserts status + body |
| Service → External Gateway | Request/Response DTOs | Mock gateway called with correct params |

---

## AssertJ Patterns by Layer

<!--prettier-ignore-->
| Layer | Pattern | Example |
|-------|---------|---------|
| **Domain** | Field-level assertions | `assertThat(entity.getId()).isNotNull()` |
| **Repository** | Collection/query assertions | `assertThat(results).hasSize(3).first().hasField("status", READY)` |
| **Service** | Behavior + mapping assertions | `assertThat(response.getQuestions()).hasSize(5)` |
| **Controller** | HTTP + JSON assertions | `assertThat(mvc.post(...)).hasStatus(202).bodyJson().hasField("interviewId")` |
| **Integration** | End-to-end flow assertions | `assertThat(fullFlowResult).hasNoNullFields()` |

---

## Test Annotations by Layer

<!--prettier-ignore-->
| Layer | Annotation | Database | Mocking |
|-------|------------|----------|---------|
| Domain | `@DataJpaTest` | H2 | None (real JPA) |
| Repository | `@DataJpaTest` | H2 | None (real JPA) |
| Service | `@ExtendWith(MockitoExtension)` | Mocked | `@Mock` for repos, `@InjectMocks` for service |
| Controller | `@WebMvcTest` | Mocked Service | `@MockitoBean` for service, `@Autowired MockMvcTester` |
| Integration | `@SpringBootTest` + `@Testcontainers` | PostgreSQL 15 | `@MockitoBean` for external gateways, WireMock for HTTP |

---

## Naming Conventions

<!--prettier-ignore-->
| Element | Pattern | Example |
|---------|---------|---------|
| Test class | `<ProductionClass>Test` | `InterviewEntityTest`, `InterviewServiceTest` |
| Test method | `should<ExpectedBehavior>When<Condition>` | `shouldGenerateIdAndUuidOnPersist`, `shouldThrowWhenProfileNotFound` |
| Nested class | `<Feature/Method>Tests` | `PkAndBusinessKeyTests`, `SubmitAnswerTests` |
| Story ID | `<Phase>.<Section>.<Number>` | 1.1.1, 2.3.2, 3.1.4, 4.1.2 |

---

## Checklist Before Marking Test Complete

- [ ] Story written in "As a... I want... so that..." format
- [ ] Story ID matches TDD_PLAN.md (e.g., 1.1.1, 2.3.2)
- [ ] What/Why/Boundary/Risk all filled in
- [ ] Test method name follows pattern: `methodName_scenario_expectedOutcome`
- [ ] Uses AssertJ fluent assertions
- [ ] Annotations correct for layer (`@DataJpaTest`, `@WebMvcTest`, `@SpringBootTest`)
- [ ] No private method testing
- [ ] Mockito mocks only for external dependencies (not internal layers)
- [ ] Test runs in < 3 seconds (unit) or < 18 seconds (integration suite)
- [ ] `@Disabled` used only with justification comment

---

## Test Data Builders

Use fixture classes for complex object graphs:

```java
static class InterviewFixtures {
    private final EntityManager em;
    private UUID profileId = UUID.randomUUID();
    // ... other fields with defaults

    InterviewFixtures(EntityManager em) { this.em = em; }

    InterviewFixtures profileId(UUID id) { this.profileId = id; return this; }
    // ... fluent setters

    Interview build() {
        return Interview.builder()
            .profileId(profileId)
            // ... other fields
            .build();
    }

    Interview persist() {
        Interview interview = build();
        em.persist(interview);
        em.flush();
        return interview;
    }
}
```

---

## Running Tests

```bash
# Unit and slice tests
./gradlew test

# Integration tests (Testcontainers PostgreSQL; skipped when Docker is unavailable)
./gradlew integrationTest

# All tests
./gradlew test integrationTest

# Domain entity tests only
./gradlew test --tests "*EntityTest"

# Repository tests only
./gradlew test --tests "*RepositoryTest"

# Service tests only
./gradlew test --tests "*ServiceTest"

# Controller tests only
./gradlew test --tests "*ControllerTest"

# Single test method
./gradlew test --tests "InterviewEntityTest.shouldGenerateIdAndUuidOnPersist"

# Test reports (Gradle HTML reports)
# build/reports/tests/test/index.html
# build/reports/tests/integrationTest/index.html
```

---

## TDD Workflow (Red-Green-Refactor)

1. **RED**: Write failing test with story
2. **GREEN**: Implement minimal code to pass
3. **REFACTOR**: Improve code while keeping test green
4. **COMMIT**: `git add` + commit with conventional message
5. **REPEAT**: Next test

**Rules:**

- No implementation without failing test
- Test only public API — no testing private methods
- One test class per production class
- Every test must have a story per TEST_STORY_TEMPLATE.md
- Story must explain boundary connections — how data flows across layer boundaries

---

## Spring Boot 4.1.2 Documentation References

When the current testing guide cannot resolve an issue, refer to the official Spring Boot documentation below. The project uses **Spring Boot 4.1.2** with **Java 25**.

<!--prettier-ignore-->
| Topic | Link | Description |
| ----- | ---- | ----------- |
| **Spring Boot Reference Guide** | https://docs.spring.io/spring-boot/docs/current/reference/htmlsingle/ | Full Spring Boot reference documentation (latest 4.x) |
| **Gradle Plugin Reference** | https://docs.spring.io/spring-boot/4.1.2/gradle-plugin | Spring Boot Gradle plugin configuration and tasks |
| **OCI Image Packaging** | https://docs.spring.io/spring-boot/4.1.2/gradle-plugin/packaging-oci-image.html | Building OCI/Docker images with Spring Boot Gradle plugin |
| **Spring Boot Project Page** | https://spring.io/projects/spring-boot | Version support matrix, release notes, and downloads |
| **Spring Boot 4.1 Release Notes** | https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.1-Release-Notes | 4.1.x release notes and changelog |

### Version Support Matrix

| Version   | Release Date | OSS Support Until | Enterprise Support Until |
| --------- | ------------ | ----------------- | ------------------------ |
| 4.2.x     | 2026-11      | 2027-12           | 2028-12                  |
| **4.1.x** | **2026-06**  | **2027-07**       | **2028-07**              |
| 4.0.x     | 2025-11      | 2026-12           | 2027-12                  |
| 3.5.x     | 2025-05      | 2026-06           | 2032-06                  |

### Spring Boot 4.x Specifics for This Project

- **Starter naming**: `spring-boot-starter-webmvc` (not `web`), `spring-boot-starter-webmvc-test` for slice tests
- **Mockito**: `@MockitoBean` instead of `@MockBean` (Spring Boot 4.1.2 change)
- **Java toolchain**: Java 25 required (`toolchain.languageVersion = JavaLanguageVersion.of(25)`)
- **Dependency management**: Versions managed via `spring-boot-dependencies` BOM — omit version tags on starters

### When to Consult These Docs

- New `@SpringBootTest` or `@WebMvcTest` configuration issues
- Testcontainers PostgreSQL setup problems
- Actuator endpoint customization
- Gradle build task failures (`bootRun`, `bootJar`, `test`, `integrationTest`)
- Dependency version conflicts or BOM resolution issues

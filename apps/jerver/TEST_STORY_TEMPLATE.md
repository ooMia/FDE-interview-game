# JERver Test Story Template

## Purpose

Every test must have a **story** — a narrative that explains:

1. **What** the test verifies (the behavior)
2. **Why** it matters (the user/business value)
3. **How** units connect at boundaries (the "functionality" concept)

---

## Test Story Structure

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

**Boundary Connections** (How units connect):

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

---

## Example: Interview Entity UUID Mapping

### Test Story: Interview Entity UUID Primary Key Persistence

**Story ID**: 1.1.1

**User Journey**:

> As a **system**, I want **each interview to have a globally unique, immutable identifier**, so that **interviews can be reliably tracked, correlated, and referenced across distributed services without collisions**.

**What This Test Verifies**:

- `@Id` UUID is generated on persist
- UUID is immutable (updatable = false)
- UUID column maps to `interview_id` in database

**Why This Matters**:

- **Prevents ID collisions** in distributed interview sessions
- **Enables correlation** across microservices (profile, model, feedback services)
- **Audit trail integrity** — immutable IDs mean history cannot be rewritten
- **Client-side generation** — UUIDs allow clients to create interviews without round-trip to DB

**Boundary Connections**:

- **Domain → Repository**: UUID flows as primary key in `save()` and `findById()`
- **Repository → Service**: Service receives Interview with populated UUID for business logic
- **Service → Controller**: UUID exposed in API responses as `interviewId` for client tracking

**Test Scenario**:

```java
// Given: A new Interview entity with no ID set
// When: The entity is persisted via repository.save()
// Then: The returned entity has a non-null UUID, and the database row has interview_id populated
```

**Assertions**:

```java
@Test
void interviewEntity_persistsWithGeneratedUuid() {
    // Given
    Interview interview = Interview.builder()
        .profileId(UUID.randomUUID())
        .profileVersion("1.0")
        .status(InterviewStatus.READY)
        // ... other required fields
        .build();

    // When
    Interview saved = interviewRepository.save(interview);

    // Then
    assertThat(saved.getInterviewId()).isNotNull();
    assertThat(saved.getInterviewId()).isInstanceOf(UUID.class);

    // Verify immutability - updating doesn't change ID
    saved.setStatus(InterviewStatus.COMPLETED);
    Interview updated = interviewRepository.save(saved);
    assertThat(updated.getInterviewId()).isEqualTo(saved.getInterviewId());
}
```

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

## Convincing the Reader (Why This Test Exists)

Every story must answer: **"If this test didn't exist, what could go wrong?"**

<!--prettier-ignore-->
| Risk Category | Example Consequence | Test Prevents |
|---------------|---------------------|---------------|
| **Data Corruption** | Duplicate interviews, lost updates | UUID uniqueness, `@Version` locking |
| **Business Logic Error** | Wrong question count, skipped feedback | Counter increments, state transitions |
| **API Contract Break** | Client gets 500 instead of 404 | Controller error mapping tests |
| **Performance Regression** | N+1 queries, unbounded results | Pagination, query plan tests |
| **Security/Validation** | SQL injection, ID traversal | Input validation, authorization tests |

---

## Checklist for Each Test Story

- [ ] **Story ID** matches TDD_PLAN.md numbering
- [ ] **User Journey** written in "As a... I want... so that..." format
- [ ] **What This Test Verifies** lists 1-3 specific assertions
- [ ] **Why This Matters** explains business/technical impact
- [ ] **Boundary Connections** shows data flow across layer boundaries
- [ ] **Test Scenario** shows Given/When/Then in comments
- [ ] **Assertions** use AssertJ fluent API
- [ ] **Risk Statement** explains what breaks without this test

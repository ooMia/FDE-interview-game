# Development Workflow

## TDD Bottom-Up Approach

**Order:** Domain → Repository → Service → Controller → Integration

Each layer is fully tested before moving to the next. No layer depends on untested lower layers.

## Phase Overview

<!--prettier-ignore-->
| Phase | Focus | Test Annotation | Est. Commits |
|-------|-------|-----------------|--------------|
| 1 | Domain Entities | `@DataJpaTest` | 1 |
| 2 | Repositories | `@DataJpaTest` | 1 |
| 3 | Services | `@ExtendWith(MockitoExtension)` | 8-12 |
| 4 | Controllers | `@WebMvcTest` | 10-15 |
| 5 | Integration | `@SpringBootTest` + Testcontainers | 3-5 |
| 6 | Contract (optional) | Pact | 2-3 |
| 7 | CI/CD | GitHub Actions | 1 |
| 8 | Final Verification | Full suite | 1 |

**Total:** 27-39 incremental commits

---

## Commit Conventions

### Message Format

```
<type>: <short summary>

- Detail 1
- Detail 2
```

### Types

<!--prettier-ignore-->
| Type | When |
|------|------|
| `feat:` | New feature (test + implementation) |
| `test:` | Test only (no implementation change) |
| `chore:` | Build config, dependencies, tooling |
| `docs:` | Documentation only |
| `fix:` | Bug fix (test + fix) |
| `refactor:` | Code restructuring without behavior change |

### Examples

```bash
# Phase 1: Domain tests complete
git commit -m "test: complete Phase 1 domain entity tests (6 entities, 36 tests)"

# Phase 3: Service implementation
git commit -m "feat: implement ProfileService (listProfiles, getProfile) with tests"

# Phase 4: Controller
git commit -m "feat: implement InterviewController list/create/get with tests"

# Build config
git commit -m "chore: update build config with Testcontainers and WireMock"
```

---

## TDD Cycle Per Task

```bash
# 1. Write failing test
./gradlew test --tests "SpecificTestClass.specificTestMethod"
# → FAIL (red)

# 2. Implement minimal code
# Edit production code

# 3. Run test again
./gradlew test --tests "SpecificTestClass.specificTestMethod"
# → PASS (green)

# 4. Refactor if needed
./gradlew test --tests "SpecificTestClass.specificTestMethod"
# → Still PASS

# 5. Run related tests to ensure no regression
./gradlew test --tests "*RelatedTest*"

# 6. Format check
./gradlew spotlessCheck

# 7. Commit
git add <test-file> <impl-file>
git commit -m "feat: ... with tests"
```

---

## Test Execution Commands

```bash
# Fast feedback during TDD
./gradlew test --tests "*SpecificTestClass*"

# Phase verification
./gradlew test --tests "*EntityTest"
./gradlew test --tests "*RepositoryTest"
./gradlew test --tests "*ServiceTest"
./gradlew test --tests "*ControllerTest"
./gradlew integrationTest

# Full suite (before push)
./gradlew clean test
```

---

## Code Quality Gates

All must pass before commit:

```bash
# Format (Palantir Google style)
./gradlew spotlessCheck

# Dependency analysis (no unused/declared-but-unused)
./gradlew buildHealth

# Compile (catches MapStruct processor issues)
./gradlew compileJava

# Tests
./gradlew test
```

---

## Common Workflows

### Adding a New Endpoint

1. Create failing integration test (optional, for complex flows)
2. Write controller test (`@WebMvcTest`) — RED
3. Write service test (`@ExtendWith(MockitoExtension)`) — RED
4. Write repository test (`@DataJpaTest`) — RED
5. Write domain test (`@DataJpaTest`) — RED
6. Implement domain entity — GREEN
7. Implement repository — GREEN
8. Implement service — GREEN
9. Implement controller — GREEN
10. Run integration test — GREEN
11. Commit incrementally at each step

### Fixing a Bug

1. Write failing test that reproduces bug — RED
2. Fix implementation — GREEN
3. Add regression test if not covered
4. Run full test suite
5. Commit with `fix:` prefix

### Refactoring

1. Ensure all tests pass (baseline)
2. Make incremental changes
3. Run tests after each change
4. Commit with `refactor:` prefix
5. No behavior change — tests must stay green

---

## Branch Strategy

- **main**: Protected, requires PR + review
- **feature/***: Short-lived feature branches
- **chore/***: Maintenance branches (like current `chore/jerver-migration`)

### PR Requirements

- All CI checks pass
- No `@DirtiesContext` unless absolutely necessary
- No new `TODO`/`FIXME` without tracking issue
- Integration test for new controller endpoints
- OpenAPI docs reflect new endpoints

---

## CI/CD Pipeline

### GitHub Actions (`.github/workflows/ci.yml`)

```yaml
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

### Testcontainers Config (`gradle.properties`)

```properties
testcontainers.reuse.enable=true
testcontainers.ryuk.disabled=true
```

### Local Testcontainers Setup

```bash
# ~/.testcontainers.properties
testcontainers.reuse.enable=true
```

---

## Dependencies

### Adding a Dependency

1. Add to `build.gradle.kts` in correct configuration:
   - `implementation` — production
   - `testImplementation` — test only
   - `annotationProcessor` — annotation processors (MapStruct, Lombok)
2. Run `./gradlew buildHealth` and review the dependency advice report
3. Run `./gradlew spotlessCheck` — must pass
4. Commit with `chore:` prefix

### Version Management

- **Spring Boot**: via `spring-boot-dependencies` BOM (managed by Spring Boot plugin)
- **Gradle plugins**: explicit versions in `plugins {}` block
- **Palantir git-version**: derives version from git tags automatically

---

## Debugging Tips

### Test Failures

```bash
# Verbose test output
./gradlew test --tests "SpecificTest" --info

# Single test with debug
./gradlew test --tests "SpecificTest" -Dtest.single=SpecificTest --debug-jvm
```

### Database Issues (H2)

```bash
# Enable H2 console in application.yaml
spring:
  h2:
    console:
      enabled: true
      path: /h2-console

# Access at http://localhost:8080/h2-console
# JDBC URL: jdbc:h2:mem:interviewdb
```

### SQL Logging

```yaml
logging:
  level:
    org.hibernate.SQL: DEBUG
    org.hibernate.type.descriptor.sql.BasicBinder: TRACE
```

### MapStruct Issues

```bash
# Regenerate mappers
./gradlew compileJava

# Check generated sources
ls build/generated/sources/annotationProcessor/java/main/com/fde/jerver/mapper/
```

---

## Environment Setup

### Prerequisites

- Java 25 (managed by Gradle toolchain)
- Docker (for Testcontainers)
- Gradle wrapper (included)

### IDE Configuration

- **IntelliJ**: Enable "Annotation Processors" for MapStruct/Lombok
- **VS Code**: Install "Extension Pack for Java" + "Spring Boot Extension Pack"
- **Palantir Java Format**: Format with `./gradlew spotlessApply`; verify with `./gradlew spotlessCheck`

---

## Troubleshooting Common Issues

<!--prettier-ignore-->
| Issue | Solution |
|-------|----------|
| `No tests found` | Check test class naming (`*Test.java`) and package structure |
| `MockitoBean not found` | Use `@MockitoBean` (Spring Boot 4.1.2), not `@MockBean` |
| `MapStruct mapper not generated` | Run `./gradlew compileJava`; check `annotationProcessor` order |
| `Testcontainers fails to start` | Ensure Docker running; check `testcontainers.reuse.enable=true` |
| `H2 schema mismatch` | Verify `@Column` names match test-data.sql; check `ddl-auto: create-drop` |
| `OptimisticLockException in test` | Use separate transactions; `@DataJpaTest` uses single transaction |
| `Dependency analysis fails` | Remove unused deps; move test-only to `testImplementation` |

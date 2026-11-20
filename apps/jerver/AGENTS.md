# Jerver — Spring Boot API Server

This is the **FDE 면접 연습 게임** backend: a Spring Boot 4.1.2 (Java 25) REST API serving interview sessions, profile catalog, and model gateway. It is one app in a monorepo — see root `AGENTS.md` for cross-cutting conventions.

## Build, Test, Run

| Action              | Command                                                         |
| ------------------- | --------------------------------------------------------------- |
| Build               | `./gradlew build`                                               |
| Run (dev)           | `./gradlew bootRun`                                             |
| Test (all)          | `./gradlew test`                                                |
| Test (unit only)    | `./gradlew test --tests "*Test" --exclude-task integrationTest` |
| Test (integration)  | `./gradlew integrationTest`                                     |
| Format check        | `./gradlew spotlessCheck`                                       |
| Format apply        | `./gradlew spotlessApply`                                       |
| Dependency analysis | `./gradlew dependencyAnalysis`                                  |

Java version is declared in `build.gradle.kts` (`toolchain.languageVersion = 25`). Do not hardcode versions in commands — the wrapper resolves them.

## Conventions (Not Inferable from Code)

**Language & Framework**

- Java 25, Spring Boot 4.1.x, Spring Data JPA, Spring WebMVC
- Lombok for boilerplate (`@Value`, `@Builder`, `@RequiredArgsConstructor`)
- MapStruct for DTO↔Entity mapping (processors in `annotationProcessor`)
- Palantir Java Format (Google style) via `com.palantir.java-format`
- Gradle Kotlin DSL (`build.gradle.kts`), Palantir git-version for versioning

**Testing**

- JUnit 5 + Testcontainers (PostgreSQL) for integration tests
- Spring Boot test slices: `@WebMvcTest`, `@DataJpaTest`, `@SpringBootTest`
- Unit tests: `*Test.java` in same package structure under `src/test`
- Integration tests: `*IntegrationTest.java` under `integration/` package
- **Two test lanes exist** — before accepting "this can't be tested", check the other lane for precedent (e.g., controller logic tested in `@WebMvcTest` may also have `@SpringBootTest` coverage).

**Architecture**

- Layered: `controller` → `service` → `repository` → `domain` (JPA entities)
- DTOs in `dto/` (request/response), mappers in `mapper/`
- Global exception handling via `@RestControllerAdvice` in `exception/GlobalExceptionHandler.java`
- OpenAPI at `/api/swagger-ui.html` (springdoc-openapi 3.2.0)
- H2 in-memory for tests; PostgreSQL for production (runtimeOnly dependency)

**Code Style (enforced by tooling)**

- Palantir Java Format (Google style) — `./gradlew spotlessApply` to fix
- `./gradlew palantirJavaFormatCheck` fails CI on violations
- Dependency Analysis plugin (`com.autonomousapps.dependency-analysis`) — fails on unused/declared-but-unused deps

**Configuration**

- `application.yaml` in `src/main/resources` (prod defaults) and `src/test/resources` (test overrides)
- Profiles: default (H2), `prod` (PostgreSQL via env vars)
- Ollama/Groq config under `app.ollama` / `app.groq` — feature flags via `configured: false`

## Adding a New Endpoint

1. **Domain** — `src/main/java/com/fde/jerver/domain/<Entity>.java` (JPA `@Entity`, Lombok `@Value`/`@Builder`)
2. **Repository** — `src/main/java/com/fde/jerver/repository/<Entity>Repository.java` (extends `JpaRepository`)
3. **DTO** — `src/main/java/com/fde/jerver/dto/<Action>Request.java` / `<Action>Response.java` (records or Lombok `@Value`)
4. **Mapper** — `src/main/java/com/fde/jerver/mapper/<Entity>Mapper.java` (MapStruct `@Mapper`)
5. **Service** — `src/main/java/com/fde/jerver/service/<Feature>Service.java` (business logic, `@Transactional`)
6. **Controller** — `src/main/java/com/fde/jerver/controller/<Feature>Controller.java` (`@RestController`, `@RequestMapping`)
7. **Exception** (if new error) — `src/main/java/com/fde/jerver/exception/<Custom>Exception.java` + register in `GlobalExceptionHandler`
8. **Tests** — unit in same package under `src/test`, integration in `integration/`
9. **Verify** — `./gradlew test` and `./gradlew spotlessCheck`

## When You Change This, Also Change That

| Change                          | Also Update                                                        |
| ------------------------------- | ------------------------------------------------------------------ |
| `domain/*.java` (entity)        | Corresponding repository, mapper, service, controller, DTOs, tests |
| `dto/*.java` (request/response) | Mapper, controller, OpenAPI examples (if any), integration tests   |
| `mapper/*.java`                 | MapStruct processor regenerates impl — run `./gradlew compileJava` |
| `service/*.java`                | Controller, unit tests (`@MockBean` service), integration tests    |
| `controller/*.java`             | Integration tests (`@SpringBootTest` + `MockMvc`), OpenAPI docs    |
| `exception/*.java`              | `GlobalExceptionHandler`, integration tests for error responses    |
| `build.gradle.kts` (deps)       | `dependencyAnalysis`, `spotlessCheck`, version catalog if added    |

## Common Pitfalls

- **MapStruct + Lombok**: annotationProcessor order matters — `lombok-mapstruct-binding` must be last in `annotationProcessor` block
- **Testcontainers**: reuse requires `testcontainers.reuse.enable=true` in `~/.testcontainers.properties` or env var
- **Palantir git-version**: version derives from git tags; `./gradlew printVersion` to inspect
- **H2 vs PostgreSQL**: DDL `create-drop` in test; production uses Flyway (not yet configured) — schema changes need migration
- **Spring Boot 4**: `spring-boot-starter-webmvc` not `web`; `spring-boot-starter-webmvc-test` for slice tests
- **Java 25**: preview features may need `--enable-preview` in compiler args (not currently enabled)

## Done Means

- `./gradlew test` passes (all unit + integration)
- `./gradlew spotlessCheck` passes (Palantir format)
- `./gradlew palantirJavaFormatCheck` passes
- `./gradlew dependencyAnalysis` passes
- No new `TODO`/`FIXME` without tracking issue
- Integration test added for new controller endpoints
- OpenAPI docs accessible at `/api/swagger-ui.html` reflect new endpoints

## Never Merges Without a Human

**Definition**: A change requires human review if it modifies any of the following paths or meets any condition:

| Path / Condition                            | Reason                                                                                |
| ------------------------------------------- | ------------------------------------------------------------------------------------- |
| `build.gradle.kts`                          | Dependency changes affect supply chain, version resolution, build reproducibility     |
| `src/main/resources/application.yaml`       | Runtime config (datasource, ports, feature flags) — env-specific values must not leak |
| `src/main/java/com/fde/jerver/exception/`   | Error contract changes — consumers (frontend, mobile) may break                       |
| `src/main/java/com/fde/jerver/dto/`         | API contract — request/response shape changes are breaking for clients                |
| `src/main/java/com/fde/jerver/domain/`      | Schema changes — require DB migration strategy (Flyway not yet configured)            |
| New `@RestController` or `@RequestMapping`  | New public API surface — needs design review                                          |
| `./gradlew dependencyAnalysis` new warnings | Unused/declared-but-unused deps indicate architectural drift                          |
| Any `*.yaml` in `src/main/resources/`       | Configuration drift across environments                                               |

Automated merges (dependabot, Renovate) allowed **only** for patch-version bumps of test-scoped dependencies (`testImplementation`, `testRuntimeOnly`) where `./gradlew test` passes.

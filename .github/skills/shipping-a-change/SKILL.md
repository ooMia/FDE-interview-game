---
name: shipping-a-change
description: What to update when you change something in this repo, and what "done" requires. Use before opening a pull request.
---

# Shipping a Change

## Add a New Endpoint (jerver)

1. `apps/jerver/src/main/java/com/fde/jerver/domain/<Entity>.java` — create JPA entity with `@Entity`, Lombok `@Value`/`@Builder`
2. `apps/jerver/src/main/java/com/fde/jerver/repository/<Entity>Repository.java` — extend `JpaRepository`
3. `apps/jerver/src/main/java/com/fde/jerver/dto/<Action>Request.java` / `<Action>Response.java` — request/response DTOs (records or `@Value`)
4. `apps/jerver/src/main/java/com/fde/jerver/mapper/<Entity>Mapper.java` — MapStruct `@Mapper` for entity↔DTO
5. `apps/jerver/src/main/java/com/fde/jerver/service/<Feature>Service.java` — business logic, `@Transactional`
6. `apps/jerver/src/main/java/com/fde/jerver/controller/<Feature>Controller.java` — `@RestController`, `@RequestMapping`, `@Operation` docs
7. `apps/jerver/src/main/java/com/fde/jerver/exception/<Custom>Exception.java` — if new error type, register in `GlobalExceptionHandler`
8. `apps/jerver/src/test/java/com/fde/jerver/controller/<Feature>ControllerTest.java` — `@WebMvcTest` slice test
9. `apps/jerver/src/test/java/com/fde/jerver/integration/<Feature>IntegrationTest.java` — `@SpringBootTest` + Testcontainers
10. `./gradlew test` and `./gradlew spotlessCheck` — verify

## Add a New Domain Entity

1. `apps/jerver/src/main/java/com/fde/jerver/domain/<Entity>.java` — create entity
2. `apps/jerver/src/main/java/com/fde/jerver/repository/<Entity>Repository.java` — repository
3. `apps/jerver/src/main/java/com/fde/jerver/mapper/<Entity>Mapper.java` — mapper
4. `apps/jerver/src/test/java/com/fde/jerver/domain/<Entity>EntityTest.java` — entity validation tests
5. `apps/jerver/src/test/java/com/fde/jerver/repository/<Entity>RepositoryTest.java` — `@DataJpaTest`
6. **Consider**: Flyway migration needed (not yet configured) — flag for human review

## When You Change This, Also Change That

<!--prettier-ignore-->
| Change                          | Also Update                                                        |
| ------------------------------- | ------------------------------------------------------------------ |
| `domain/*.java` (entity)        | Corresponding repository, mapper, service, controller, DTOs, tests |
| `dto/*.java` (request/response) | Mapper, controller, OpenAPI examples (if any), integration tests   |
| `mapper/*.java`                 | MapStruct processor regenerates impl — run `./gradlew compileJava` |
| `service/*.java`                | Controller, unit tests (`@MockBean` service), integration tests    |
| `controller/*.java`             | Integration tests (`@SpringBootTest` + `MockMvc`), OpenAPI docs    |
| `exception/*.java`              | `GlobalExceptionHandler`, integration tests for error responses    |
| `build.gradle.kts` (deps)       | `dependencyAnalysis`, `spotlessCheck`, version catalog if added    |

## Done

- `./gradlew test` passes (all unit + integration)
- `./gradlew spotlessCheck` passes (Palantir format)
- `./gradlew palantirJavaFormatCheck` passes
- `./gradlew dependencyAnalysis` passes
- No new `TODO`/`FIXME` without tracking issue
- Integration test added for new controller endpoints
- OpenAPI docs accessible at `/api/swagger-ui.html` reflect new endpoints

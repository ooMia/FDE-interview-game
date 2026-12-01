# Troubleshooting Guide

## Common Issues & Solutions

### Build & Compilation

#### MapStruct Mapper Not Generated

**Symptom**: `cannot find symbol: class InterviewMapperImpl`

**Solution**:

```bash
./gradlew compileJava
```

Check `build.gradle.kts` annotation processor order:

```kotlin
annotationProcessor("org.mapstruct:mapstruct-processor:1.6.3")
annotationProcessor("org.projectlombok:lombok-mapstruct-binding:0.2.0")  // MUST BE LAST
```

#### Lombok Not Working

**Symptom**: Getter/builder methods not found

**Solution**:

- IntelliJ: Settings → Build → Compiler → Annotation Processors → Enable
- VS Code: Install "Lombok Annotations Support for VS Code"
- Run `./gradlew compileJava` to verify

#### Dependency Analysis Fails

**Symptom**: `unused declared dependency` or `declared but unused`

**Solution**:

```bash
./gradlew buildHealth
```

- Move test-only deps to `testImplementation` / `testRuntimeOnly`
- Remove truly unused dependencies
- Check for transitive duplicates

---

### Testing Issues

#### No Tests Found

**Symptom**: `No tests found for given includes`

**Solution**:

- Test class must end with `Test` (e.g., `InterviewEntityTest.java`)
- Must be in `src/test/java` with matching package structure
- Check `@Test` annotation is from `org.junit.jupiter.api.Test`

#### MockitoBean Not Found (Spring Boot 4.1.2)

**Symptom**: `@MockBean` not resolving

**Solution**: Use `@MockitoBean` instead:

```java
@MockitoBean
private InterviewService interviewService;
```

#### OptimisticLockException in @DataJpaTest

**Symptom**: `ObjectOptimisticLockingFailureException` when updating in test

**Cause**: `@DataJpaTest` uses single transaction; version check happens on flush

**Solution**:

- Test optimistic locking in `@SpringBootTest` with multiple transactions
- Or use `@DirtiesContext` (avoid if possible)

#### Testcontainers Won't Start

**Symptom**: `Could not start container` / `Docker not available`

**Solution**:

```bash
# Verify Docker
docker ps

# Enable reuse
echo "testcontainers.reuse.enable=true" >> ~/.testcontainers.properties
```

Add to `gradle.properties`:

```properties
testcontainers.reuse.enable=true
testcontainers.ryuk.disabled=true
```

#### H2 Schema Mismatch

**Symptom**: `Column not found` / `Table not found` in tests

**Solution**:

- Verify `@Column(name = "...")` matches test-data.sql
- Check `ddl-auto: create-drop` in test application.yaml
- Ensure `@Table(name = "...")` matches SQL

---

### Runtime Issues

#### H2 Console Access

**Enable in application.yaml**:

```yaml
spring:
  h2:
    console:
      enabled: true
      path: /h2-console
```

Access: `http://localhost:8080/h2-console`  
JDBC URL: `jdbc:h2:mem:interviewdb`

#### SQL Query Logging

```yaml
logging:
  level:
    org.hibernate.SQL: DEBUG
    org.hibernate.type.descriptor.sql.BasicBinder: TRACE
```

#### Port Already in Use

```bash
# Find process
lsof -i :8080

# Kill
kill -9 <PID>

# Or change port in application.yaml
server:
  port: 8081
```

#### Model Gateway 503 Errors

**Symptom**: `503 Service Unavailable` from `/api/models` or `/api/interviews/{id}/resume`

**Causes**:

- Ollama not running (`ollama serve`)
- Groq API key not configured
- Network/firewall blocking

**Check**:

```bash
# Ollama
curl http://localhost:11434/api/tags

# Groq
curl -H "Authorization: Bearer $GROQ_API_KEY" https://api.groq.com/openai/v1/models
```

---

## Debugging Tips

### Enable Debug Logging

```yaml
logging:
  level:
    com.fde.jerver: DEBUG
    org.springframework.web: DEBUG
    org.hibernate.SQL: DEBUG
    org.hibernate.type.descriptor.sql.BasicBinder: TRACE
```

### Remote Debugging

```bash
./gradlew bootRun --debug-jvm
# Or add to build.gradle.kts:
# tasks.bootRun {
#     jvmArgs = ["-agentlib:jdwp=transport=dt_socket,server=y,suspend=n,address=*:5005"]
# }
```

Attach debugger to port 5005.

### Inspect Generated MapStruct Code

```bash
ls build/generated/sources/annotationProcessor/java/main/com/fde/jerver/mapper/
cat build/generated/sources/annotationProcessor/java/main/com/fde/jerver/mapper/InterviewMapperImpl.java
```

### View Git Version

```bash
./gradlew printVersion
```

### Clear Gradle Cache

```bash
./gradlew clean
rm -rf ~/.gradle/caches
./gradlew build --refresh-dependencies
```

---

## Known Limitations & TODOs

### Not Yet Implemented

<!--prettier-ignore-->
| Feature                           | Status                                      | Tracking                           |
| --------------------------------- | ------------------------------------------- | ---------------------------------- |
| ProfileService                    | Throws `ProfileCatalogUnavailableException` | Need ProfileCatalog implementation |
| ModelService                      | Throws `ModelGatewayException`              | Need Ollama/Groq gateway clients   |
| InterviewService.resumeInterview  | Returns snapshot without generation         | Model gateway integration          |
| InterviewService.retryInterview   | Returns snapshot without generation         | Model gateway integration          |
| InterviewService.generateFeedback | Returns result without generation           | Model gateway integration          |
| InterviewService.exportInterview  | Returns snapshot (not portable format)      | Export format design               |
| Flyway Migrations                 | Not configured                              | Required for production            |
| BaseIntegrationTest               | Not created                                 | Testcontainers setup needed        |
| ControllerTestConfig              | Not created                                 | Shared mocks for @WebMvcTest       |
| Pact Contract Tests               | Optional                                    | Only if MSA boundaries exist       |

### Test Coverage Gaps

<!--prettier-ignore-->
| Layer       | Implemented               | Total Planned       | Coverage |
| ----------- | ------------------------- | ------------------- | -------- |
| Domain      | 1/6 (InterviewEntityTest) | 6 entities          | ~17%     |
| Repository  | 0/6                       | 6 repositories      | 0%       |
| Service     | 0/4                       | 4 services          | 0%       |
| Controller  | 0/5                       | 5 controllers       | 0%       |
| Integration | 0/2                       | 2 integration tests | 0%       |

---

## Quick Reference: Error Codes

<!--prettier-ignore-->
| Code                  | HTTP | Cause               | Resolution                           |
| --------------------- | ---- | ------------------- | ------------------------------------ |
| `VALIDATION_ERROR`    | 400  | @Valid failed       | Check request body fields            |
| `NOT_FOUND`           | 404  | Resource missing    | Verify UUID exists                   |
| `CONFLICT`            | 409  | Duplicate/state     | Check submissionId, interview status |
| `GATEWAY_UNAVAILABLE` | 503  | Ollama/Groq down    | Check external services              |
| `INTERNAL_ERROR`      | 500  | Unhandled exception | Check logs, add handling             |

---

## Useful Commands

```bash
# Full clean build
./gradlew clean build

# Run specific test
./gradlew test --tests "InterviewEntityTest.shouldGenerateIdAndUuidOnPersist"

# Format code
./gradlew spotlessApply

# Check format
./gradlew spotlessCheck

# Dependency analysis
./gradlew buildHealth

# Generate test reports
./gradlew test integrationTest
# Open build/reports/tests/test/index.html and build/reports/tests/integrationTest/index.html

# Print version
./gradlew printVersion

# Run with profile
./gradlew bootRun --args='--spring.profiles.active=prod'
```

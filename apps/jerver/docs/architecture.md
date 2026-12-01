# Technical Architecture

## Layer Boundaries

```
Controller Layer (WebMvcTest)
    │
    ▼ REST API + OpenAPI
Service Layer (Mockito Unit Tests)
    │
    ▼ @Transactional + Business Logic
Repository Layer (DataJpaTest)
    │
    ▼ Spring Data JPA + Custom Queries
Domain Layer (DataJpaTest)
    │
    ▼ JPA Entities + Database (H2/PostgreSQL)
```

## Layer Responsibilities

<!--prettier-ignore-->
| Layer | Package | Responsibility | Test Slice |
|-------|---------|----------------|------------|
| **Controller** | `controller/` | HTTP routing, validation, serialization, status codes | `@WebMvcTest` |
| **Service** | `service/` | Business rules, orchestration, transaction boundaries | `@ExtendWith(MockitoExtension)` |
| **Repository** | `repository/` | Data access, custom JPQL, pagination, existence checks | `@DataJpaTest` |
| **Domain** | `domain/` | Entity definitions, JPA mappings, invariants, controlled mutations | `@DataJpaTest` |
| **Mapper** | `mapper/` | Entity↔DTO conversion (MapStruct) | Compile-time verification |
| **Assembler** | `assembler/` | Complex response assembly from multiple entities | Unit test |
| **Exception** | `exception/` | Domain exceptions + global handler mapping | Integration test |

## Data Flow Patterns

### Read Flow (Query)

```
Controller → Service → Repository → Domain
     ▲                              │
     └──────── DTO/Response ◀──────┘
```

### Write Flow (Command)

```
Controller → Service → Repository → Domain
     ▲                              │
     └──────── DTO/Response ◀──────┘
```

### External Gateway Flow

```
Service → ModelGateway (Ollama/Groq) → External API
    │                                    │
    ▼                                    ▼
Repository (persist result) ◀────────── Response DTO
```

## Domain Model

### Core Entities (6)

<!--prettier-ignore-->
| Entity | Table | Primary Key | Business Key | Key Relationships |
|--------|-------|-------------|--------------|-------------------|
| `Interview` | `interviews` | `Long id` | `UUID interviewUuid` | 1:N Questions, Answers, Reflections, Decisions, Feedback |
| `InterviewQuestion` | `interview_questions` | `UUID questionId` | — | N:1 Interview, 1:N Answers, Decisions |
| `InterviewAnswer` | `interview_answers` | `UUID answerId` | `UUID submissionId` | N:1 Interview, N:1 Question, 1:1 Reflection |
| `InterviewReflection` | `interview_reflections` | `UUID reflectionId` | — | N:1 Interview, N:1 Answer |
| `InterviewDecision` | `interview_decisions` | `Long decisionId` | — | N:1 Interview |
| `InterviewFeedback` | `interview_feedback` | `UUID feedbackId` | — | 1:1 Interview |

### Key Invariants

<!--prettier-ignore-->
| Invariant | Enforcement |
|-----------|-------------|
| Interview UUID globally unique, immutable | `@Column(unique, updatable=false)` + `@PrePersist` |
| Optimistic locking on Interview | `@Version Long version` |
| Question order unique per interview | `@UniqueConstraint(columnNames={"interview_id","question_order"})` |
| Answer submissionId unique (idempotency) | `@Column(unique=true)` on `submissionId` |
| One feedback per interview | `@UniqueConstraint(columnNames="interview_id")` |
| Status enum stored as STRING | `@Enumerated(EnumType.STRING)` |

### Status State Machine

```
READY ──createInterview──▶ GENERATING ──resume/retry──▶ READY
   │                          │                         │
   └────────interrupt────────▶ INTERRUPTED ◀───────────┘
   │                          │
   └────────complete─────────▶ COMPLETED
```

## API Contract

### Base Path: `/api`

<!--prettier-ignore-->
| Controller | Endpoints |
|------------|-----------|
| **InterviewController** | `GET /interviews`, `POST /interviews`, `GET /interviews/{id}`, `POST /interviews/{id}/answers`, `POST /interviews/{id}/resume`, `POST /interviews/{id}/retry`, `POST /interviews/{id}/interrupt`, `GET /interviews/{id}/result`, `POST /interviews/{id}/reflections`, `POST /interviews/{id}/feedback`, `POST /interviews/{id}/delete`, `GET /interviews/{id}/export` |
| **ProfileController** | `GET /profiles`, `GET /profiles/{id}` |
| **ModelController** | `GET /models`, `POST /models/show` |
| **HealthController** | `GET /health` |
| **RuntimeController** | `GET /runtime` |

### Error Response Format (`ApiError`)

```json
{
  "code": "VALIDATION_ERROR|NOT_FOUND|CONFLICT|GATEWAY_UNAVAILABLE|INTERNAL_ERROR",
  "message": "Human-readable description",
  "details": { "field": "error detail" }
}
```

### HTTP Status Codes

<!--prettier-ignore-->
| Code | When |
|------|------|
| 200 | Successful GET, successful state mutation (interrupt, reflections) |
| 202 | Async operations started (create, answer, resume, retry, feedback) |
| 400 | Validation failure (`MethodArgumentNotValidException`) |
| 404 | Resource not found (`EntityNotFoundException`) |
| 409 | Conflict (duplicate submissionId, unique constraint, invalid state transition) |
| 503 | Model gateway unavailable (`ModelGatewayException`) + `Retry-After` header |
| 500 | Unhandled exceptions |

## Configuration

### Profiles

<!--prettier-ignore-->
| Profile | Datasource | DDL | Use Case |
|---------|------------|-----|----------|
| `default` | H2 (mem) | `create-drop` | Development, unit/slice tests |
| `prod` | PostgreSQL | `validate` (Flyway pending) | Production |
| `integration-test` | Testcontainers PostgreSQL | `create-drop` | Integration tests |

### Key Properties

```yaml
spring:
  application:
    name: jerver
  datasource:
    url: jdbc:h2:mem:interviewdb;DB_CLOSE_DELAY=-1
  jpa:
    database-platform: org.hibernate.dialect.H2Dialect
    hibernate:
      ddl-auto: create-drop
    show-sql: false
    properties:
      hibernate:
        format_sql: true
        use_sql_comments: true

server:
  port: 8080
  servlet:
    context-path: /api

management:
  endpoints:
    web:
      exposure:
        include: health,info,metrics,prometheus

app:
  ollama:
    probe-model: "llama3.1:8b"
  groq:
    model: "llama3-8b-8192"
    configured: false
```

## OpenAPI Documentation

- **Swagger UI**: `http://localhost:8080/api/swagger-ui.html`
- **OpenAPI JSON**: `http://localhost:8080/api/v3/api-docs`

## Migration Status

<!--prettier-ignore-->
| Component | Status | Notes |
|-----------|--------|-------|
| Domain Entities | ✅ Complete | 6 entities, all JPA mappings |
| Repositories | ✅ Complete | 6 repositories, custom queries |
| DTOs | ✅ Complete | 42 DTOs (requests + responses) |
| Mappers/Assemblers | ✅ Complete | MapStruct + manual assembler |
| Exceptions | ✅ Complete | 7 exception types + handler |
| Services | 🟡 Partial | InterviewService core done; Profile/Model TODO |
| Controllers | 🟡 Partial | All 5 controllers exist; external deps not mocked |
| Unit Tests | 🟡 Partial | Domain (1/6 done), Repository (0/6), Service (0/4), Controller (0/5) |
| Integration Tests | ⬜ Not Started | Need BaseIntegrationTest + Testcontainers |
| CI/CD | 🟡 Partial | GitHub Actions exists; needs Testcontainers config |

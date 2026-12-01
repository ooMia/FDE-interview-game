# Data Model

## Entity Relationship Diagram

```
┌─────────────────┐       ┌──────────────────────┐
│   Interview     │ 1:N   │  InterviewQuestion   │
├─────────────────┤◀──────┤──────────────────────┤
│ id (PK)         │       │ questionId (PK)      │
│ interviewUuid   │       │ interviewId (FK)     │
│ profileId       │       │ questionOrder        │
│ profileVersion  │       │ kind (REGULAR/       │
│ status          │       │   CLARIFICATION)     │
│ materialsText   │       │ questionText         │
│ maxRegular      │       │ createdAt            │
│ maxFollowups    │       └──────────┬───────────┘
│ durationSeconds  │              │
│ contextPolicy    │              │ 1:N
│ supervisorStyle  │              ▼
│ currentQuestionId│       ┌──────────────────────┐
│ regularQuestionC │       │   InterviewAnswer    │
│ questionDeadline │       ├──────────────────────┤
│ interviewDeadline│       │ answerId (PK)        │
│ lastError        │       │ interviewId (FK)     │
│ createdAt        │       │ questionId (FK)      │
│ updatedAt        │       │ submissionId (UK)    │
│ version          │       │ text                 │
└─────────────────┘       │ inputMode (TEXT/     │
                          │   VOICE/CODE)        │
                          │ receivedAt           │
                          │ createdAt            │
                          └──────────┬───────────┘
                                     │ 1:1
                                     ▼
                          ┌──────────────────────┐
                          │  InterviewReflection │
                          ├──────────────────────┤
                          │ reflectionId (PK)    │
                          │ interviewId (FK)     │
                          │ answerId (FK)        │
                          │ submissionId         │
                          │ wasKnown             │
                          │ useful               │
                          │ createdAt            │
                          └──────────────────────┘

┌─────────────────┐       ┌──────────────────────┐
│   Interview     │ 1:N   │  InterviewDecision   │
├─────────────────┤◀──────┤──────────────────────┤
│                 │       │ decisionId (PK)      │
└─────────────────┘       │ interviewId (FK)     │
                          │ submissionId         │
                          │ action (CONFIRM/     │
                          │   DEEPEN/TRANSITION) │
                          │ rationale            │
                          │ createdAt            │
                          └──────────────────────┘

┌─────────────────┐       ┌──────────────────────┐
│   Interview     │ 1:1   │  InterviewFeedback   │
├─────────────────┤◀──────┤──────────────────────┤
│                 │       │ feedbackId (PK)      │
└─────────────────┘       │ interviewId (FK, UK) │
                          │ status (PENDING/     │
                          │   GENERATING/         │
                          │   COMPLETED/FAILED)  │
                          │ content              │
                          │ createdAt            │
                          │ updatedAt            │
                          └──────────────────────┘
```

---

## Entity Details

### Interview

**Table**: `interviews`

<!--prettier-ignore-->
| Column                   | Type                     | Constraints             | Description                               |
| ------------------------ | ------------------------ | ----------------------- | ----------------------------------------- |
| `id`                     | BIGINT                   | PK, Auto-increment      | Internal primary key                      |
| `interview_uuid`         | UUID                     | UK, Not Null, Immutable | Business key (external)                   |
| `profile_id`             | UUID                     | Not Null                | Profile reference                         |
| `profile_version`        | VARCHAR                  | Not Null                | Profile version at creation               |
| `status`                 | VARCHAR                  | Not Null                | READY, GENERATING, COMPLETED, INTERRUPTED |
| `materials_text`         | TEXT                     | Nullable                | Interview context/materials               |
| `max_regular`            | INT                      | Not Null                | Max regular questions                     |
| `max_followups`          | INT                      | Not Null                | Max follow-up questions                   |
| `duration_seconds`       | INT                      | Not Null                | Total interview duration                  |
| `context_policy`         | VARCHAR                  | Not Null                | FULL, MINIMAL, NONE                       |
| `supervisor_style`       | VARCHAR                  | Not Null                | STRICT, FRIENDLY, ADAPTIVE                |
| `current_question_id`    | UUID                     | Nullable                | Currently active question                 |
| `regular_question_count` | INT                      | Not Null, Default 0     | Counter for regular questions             |
| `question_deadline`      | TIMESTAMP WITH TIME ZONE | Nullable                | Current question deadline                 |
| `interview_deadline`     | TIMESTAMP WITH TIME ZONE | Nullable                | Interview deadline                        |
| `last_error`             | TEXT                     | Nullable                | Last error message                        |
| `created_at`             | TIMESTAMP WITH TIME ZONE | Not Null, Auto          | Creation timestamp                        |
| `updated_at`             | TIMESTAMP WITH TIME ZONE | Not Null, Auto          | Last update timestamp                     |
| `version`                | BIGINT                   | Not Null, Default 0     | Optimistic lock version                   |

**Indexes:**

- `uk_interview_uuid` (unique) on `interview_uuid`
- Index on `profile_id` + `created_at` for pagination

**Controlled Mutations:**

```java
public void setStatus(InterviewStatus status) { ... }
public void setCurrentQuestionId(UUID id) { ... }
public void incrementRegularQuestionCount() { ... }
public void setQuestionDeadline(OffsetDateTime dt) { ... }
public void setInterviewDeadline(OffsetDateTime dt) { ... }
public void setLastError(String error) { ... }
```

---

### InterviewQuestion

**Table**: `interview_questions`

<!--prettier-ignore-->
| Column           | Type                     | Constraints    | Description                 |
| ---------------- | ------------------------ | -------------- | --------------------------- |
| `question_id`    | UUID                     | PK             | Question identifier         |
| `interview_id`   | BIGINT                   | FK, Not Null   | Parent interview            |
| `question_order` | INT                      | Not Null       | Sequence order (1, 2, 3...) |
| `kind`           | VARCHAR                  | Not Null       | REGULAR, CLARIFICATION      |
| `question_text`  | TEXT                     | Not Null       | Question content            |
| `created_at`     | TIMESTAMP WITH TIME ZONE | Not Null, Auto | Creation timestamp          |

**Constraints:**

- Unique: `(interview_id, question_order)` — one question per position
- FK: `interview_id` → `interviews(id)` (cascade delete)

---

### InterviewAnswer

**Table**: `interview_answers`

<!--prettier-ignore-->
| Column          | Type                     | Constraints    | Description            |
| --------------- | ------------------------ | -------------- | ---------------------- |
| `answer_id`     | UUID                     | PK             | Answer identifier      |
| `interview_id`  | BIGINT                   | FK, Not Null   | Parent interview       |
| `question_id`   | UUID                     | FK, Not Null   | Answered question      |
| `submission_id` | UUID                     | UK, Not Null   | Client idempotency key |
| `input_mode`    | VARCHAR                  | Not Null       | TEXT, VOICE, CODE      |
| `answer_text`   | TEXT                     | Not Null       | Answer content         |
| `received_at`   | TIMESTAMP WITH TIME ZONE | Not Null, Auto | Server receipt time    |
| `created_at`    | TIMESTAMP WITH TIME ZONE | Not Null, Auto | Creation timestamp     |

**Constraints:**

- Unique: `submission_id` — idempotent submission
- FK: `interview_id` → `interviews(id)` (cascade delete)
- FK: `question_id` → `interview_questions(question_id)`

---

### InterviewReflection

**Table**: `interview_reflections`

<!--prettier-ignore-->
| Column          | Type                     | Constraints    | Description                  |
| --------------- | ------------------------ | -------------- | ---------------------------- |
| `reflection_id` | UUID                     | PK             | Reflection identifier        |
| `interview_id`  | BIGINT                   | FK, Not Null   | Parent interview             |
| `answer_id`     | UUID                     | FK, Not Null   | Reflected answer             |
| `submission_id` | UUID                     | Not Null       | Links to answer submissionId |
| `was_known`     | BOOLEAN                  | Not Null       | Known beforehand             |
| `useful`        | BOOLEAN                  | Not Null       | Found useful                 |
| `created_at`    | TIMESTAMP WITH TIME ZONE | Not Null, Auto | Creation timestamp           |

**Constraints:**

- FK: `interview_id` → `interviews(id)` (cascade delete)
- FK: `answer_id` → `interview_answers(answer_id)`

---

### InterviewDecision

**Table**: `interview_decisions`

<!--prettier-ignore-->
| Column          | Type                     | Constraints        | Description                 |
| --------------- | ------------------------ | ------------------ | --------------------------- |
| `decision_id`   | BIGINT                   | PK, Auto-increment | Decision identifier         |
| `interview_id`  | BIGINT                   | FK, Not Null       | Parent interview            |
| `submission_id` | UUID                     | Not Null           | Triggering submission       |
| `action`        | VARCHAR                  | Not Null           | CONFIRM, DEEPEN, TRANSITION |
| `rationale`     | TEXT                     | Nullable           | Decision reasoning          |
| `created_at`    | TIMESTAMP WITH TIME ZONE | Not Null, Auto     | Creation timestamp          |

**Constraints:**

- FK: `interview_id` → `interviews(id)` (cascade delete)

---

### InterviewFeedback

**Table**: `interview_feedback`

<!--prettier-ignore-->
| Column         | Type                     | Constraints      | Description                            |
| -------------- | ------------------------ | ---------------- | -------------------------------------- |
| `feedback_id`  | UUID                     | PK               | Feedback identifier                    |
| `interview_id` | BIGINT                   | FK, UK, Not Null | Parent interview (one-to-one)          |
| `status`       | VARCHAR                  | Not Null         | PENDING, GENERATING, COMPLETED, FAILED |
| `content`      | TEXT                     | Nullable         | Generated feedback content             |
| `created_at`   | TIMESTAMP WITH TIME ZONE | Not Null, Auto   | Creation timestamp                     |
| `updated_at`   | TIMESTAMP WITH TIME ZONE | Not Null, Auto   | Last update timestamp                  |

**Constraints:**

- Unique: `interview_id` — exactly one feedback per interview
- FK: `interview_id` → `interviews(id)` (cascade delete)

---

## Enums

### InterviewStatus

```java
enum InterviewStatus {
    READY,        // Created, waiting to start
    GENERATING,   // Model generating question
    COMPLETED,    // All questions answered, feedback done
    INTERRUPTED   // Paused by user or deadline
}
```

### QuestionKind

```java
enum QuestionKind {
    REGULAR,        // Standard interview question
    CLARIFICATION   // Follow-up for depth
}
```

### InputMode

```java
enum InputMode {
    TEXT,    // Typed answer
    VOICE,   // Voice recorded
    CODE     // Code snippet
}
```

### DecisionAction

```java
enum DecisionAction {
    CONFIRM,      // Answer sufficient, move on
    DEEPEN,       // Need more detail, ask clarification
    TRANSITION    // Move to next topic/section
}
```

### FeedbackStatus

```java
enum FeedbackStatus {
    PENDING,      // Not yet requested
    GENERATING,   // Model generating feedback
    COMPLETED,    // Feedback ready
    FAILED        // Generation failed
}
```

---

## Cascade Delete Behavior

When an `Interview` is deleted, all related entities are automatically deleted:

```
Interview (delete)
    ├── InterviewQuestion (cascade)
    │     └── InterviewAnswer (cascade)
    │           └── InterviewReflection (cascade)
    ├── InterviewDecision (cascade)
    ├── InterviewReflection (cascade, direct)
    └── InterviewFeedback (cascade)
```

---

## Query Patterns

### Common Repository Queries

<!--prettier-ignore-->
| Query       | Method                                                | Use Case                          |
| ----------- | ----------------------------------------------------- | --------------------------------- |
| By UUID     | `findByInterviewUuid(UUID)`                           | Controller lookup by business key |
| By Profile  | `findByProfileIdOrderByCreatedAtDesc(UUID, Pageable)` | Dashboard pagination              |
| Expired     | `findExpiredInterviews(OffsetDateTime)`               | Cleanup job                       |
| Exists      | `existsByInterviewUuid(UUID)`                         | Fast validation                   |
| Count       | `countByProfileId(UUID)`                              | Dashboard stats                   |
| Questions   | `findByInterviewIdOrderByQuestionOrderAsc(Long)`      | Snapshot assembly                 |
| Answers     | `findByInterviewIdOrderByReceivedAtAsc(Long)`         | Result timeline                   |
| Reflections | `findByInterviewId(Long)`                             | Feedback generation               |
| Decisions   | `findByInterviewIdOrderByDecisionIdAsc(Long)`         | Decision trail                    |
| Feedback    | `findByInterviewId(Long)`                             | Polling for completion            |

---

## Test Data Fixtures

Located at `src/test/resources/test-data.sql` — provides:

- 3 interviews (READY, COMPLETED, EXPIRED)
- Questions for each interview
- Answers, reflections, decisions, feedback
- Used by `@DataJpaTest` with `@Sql`

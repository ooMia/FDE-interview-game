# API Reference

> **Base URL**: `http://localhost:8080/api`  
> **OpenAPI/Swagger UI**: `http://localhost:8080/api/swagger-ui.html`  
> **OpenAPI JSON**: `http://localhost:8080/api/v3/api-docs`

---

## Interview Endpoints

### List Interviews

```http
GET /api/interviews
```

**Response**: `200 OK`

```json
[
  {
    "interviewId": "uuid",
    "profileId": "uuid",
    "profileVersion": "1.0.0",
    "status": "READY",
    "createdAt": "2026-01-15T10:30:00Z",
    "updatedAt": "2026-01-15T10:30:00Z"
  }
]
```

---

### Create Interview

```http
POST /api/interviews
Content-Type: application/json
```

**Request** (`InterviewCreateRequest`):

```json
{
  "profileId": "uuid",
  "materialsText": "Interview materials...",
  "maxRegular": 5,
  "maxFollowups": 3,
  "durationSeconds": 1800,
  "contextPolicy": "FULL",
  "supervisorStyle": "STRICT"
}
```

**Response**: `202 Accepted`

```json
{
  "interviewId": "uuid",
  "status": "READY",
  "questions": [],
  "answers": [],
  "reflections": [],
  "decisions": [],
  "feedback": []
}
```

---

### Get Interview Snapshot

```http
GET /api/interviews/{interviewId}
```

**Response**: `200 OK` or `404 Not Found`

```json
{
  "interviewId": "uuid",
  "status": "READY",
  "questions": [
    {
      "questionId": "uuid",
      "questionOrder": 1,
      "kind": "REGULAR",
      "questionText": "Question text..."
    }
  ],
  "answers": [],
  "reflections": [],
  "decisions": [],
  "feedback": null
}
```

---

### Submit Answer

```http
POST /api/interviews/{interviewId}/answers
Content-Type: application/json
```

**Request** (`AnswerSubmitRequest`):

```json
{
  "submissionId": "client-generated-uuid",
  "questionId": "uuid",
  "text": "My answer...",
  "inputMode": "TEXT"
}
```

**Response**: `202 Accepted` (updated snapshot)  
**Errors**: `400 Bad Request`, `404 Not Found`, `409 Conflict` (duplicate submissionId, invalid state)

---

### Resume Interview

```http
POST /api/interviews/{interviewId}/resume
Content-Type: application/json
```

**Request** (`ResumeRequest`):

```json
{
  "requestId": "uuid"
}
```

**Response**: `202 Accepted` (snapshot with next question)  
**Errors**: `404 Not Found`, `409 Conflict`, `503 Service Unavailable` (model gateway down)

---

### Retry Question Generation

```http
POST /api/interviews/{interviewId}/retry
```

**Response**: `202 Accepted` (snapshot with regenerated question)  
**Errors**: `404 Not Found`, `409 Conflict`, `503 Service Unavailable`

---

### Interrupt Interview

```http
POST /api/interviews/{interviewId}/interrupt
```

**Response**: `200 OK` (snapshot with INTERRUPTED status)  
**Errors**: `404 Not Found`, `409 Conflict` (optimistic lock)

---

### Get Interview Result

```http
GET /api/interviews/{interviewId}/result
```

**Response**: `200 OK` or `404 Not Found`

```json
{
  "interviewId": "uuid",
  "status": "COMPLETED",
  "questions": [...],
  "answers": [...],
  "reflections": [...],
  "decisions": [...],
  "feedback": {
    "feedbackId": "uuid",
    "status": "COMPLETED",
    "content": "Feedback content...",
    "createdAt": "2026-01-15T11:00:00Z"
  }
}
```

---

### Submit Reflections

```http
POST /api/interviews/{interviewId}/reflections
Content-Type: application/json
```

**Request** (`ReflectionSubmitRequest`):

```json
{
  "items": [
    {
      "submissionId": "answer-submission-id",
      "text": "Reflection text...",
      "wasKnown": true,
      "useful": true
    }
  ]
}
```

**Response**: `200 OK` (updated result with reflections)  
**Errors**: `400 Bad Request`, `404 Not Found`

---

### Generate Feedback

```http
POST /api/interviews/{interviewId}/feedback
```

**Response**: `202 Accepted` (result with feedback generation started)  
**Errors**: `404 Not Found`, `409 Conflict` (already generating), `503 Service Unavailable`

---

### Delete Interview

```http
POST /api/interviews/{interviewId}/delete
```

**Response**: `200 OK`

```json
{
  "deleted": true
}
```

**Errors**: `404 Not Found`

---

### Export Interview

```http
GET /api/interviews/{interviewId}/export
```

**Response**: `200 OK` (portable interview snapshot)  
**Errors**: `404 Not Found`

---

## Profile Endpoints

### List Profiles

```http
GET /api/profiles
```

**Response**: `200 OK`

```json
[
  {
    "profileId": "uuid",
    "role": "Backend Engineer",
    "level": "Senior",
    "questionCount": 10
  }
]
```

---

### Get Profile Detail

```http
GET /api/profiles/{profileId}
```

**Response**: `200 OK` or `404 Not Found`

```json
{
  "profileId": "uuid",
  "role": "Backend Engineer",
  "level": "Senior",
  "version": "1.0.0",
  "description": "Profile description...",
  "questions": [...]
}
```

---

## Model Endpoints

### List Models (Ollama)

```http
GET /api/models
```

**Response**: `200 OK` or `503 Service Unavailable`

```json
{
  "models": [
    {
      "name": "llama3.1:8b",
      "size": "4.7GB",
      "modifiedAt": "2026-01-15T10:00:00Z"
    }
  ]
}
```

---

### Show Model Detail

```http
POST /api/models/show
Content-Type: application/json
```

**Request** (`ModelShowRequest`):

```json
{
  "name": "llama3.1:8b"
}
```

**Response**: `200 OK` or `404 Not Found`, `503 Service Unavailable`

```json
{
  "name": "llama3.1:8b",
  "parameters": { "temperature": 0.7 },
  "capabilities": ["chat", "completion"]
}
```

---

## Health & Runtime Endpoints

### Health Check

```http
GET /api/health
```

**Response**: `200 OK`

```json
{
  "status": "ok"
}
```

---

### Runtime Configuration

```http
GET /api/runtime
```

**Response**: `200 OK`

```json
{
  "primaryModel": "llama3.1:8b",
  "fallbackModel": "llama3-8b-8192",
  "fallbackConfigured": false
}
```

---

## Error Responses

All errors follow `ApiError` format:

```json
{
  "code": "VALIDATION_ERROR|NOT_FOUND|CONFLICT|GATEWAY_UNAVAILABLE|INTERNAL_ERROR",
  "message": "Human-readable description",
  "details": {
    "fieldName": "Error detail for field"
  }
}
```

### HTTP Status Codes

<!--prettier-ignore-->
| Code | Error Code | When |
|------|------------|------|
| 400 | `VALIDATION_ERROR` | `@Valid` failure, invalid request body |
| 404 | `NOT_FOUND` | Resource not found (interview, profile, model) |
| 409 | `CONFLICT` | Duplicate submissionId, unique constraint, invalid state transition |
| 503 | `GATEWAY_UNAVAILABLE` | Ollama/Groq gateway down + `Retry-After: 30` header |
| 500 | `INTERNAL_ERROR` | Unhandled exception |

---

## Request/Response DTOs

### InterviewCreateRequest

<!--prettier-ignore-->
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| profileId | UUID | Yes | Profile to use for interview |
| materialsText | String | No | Interview materials/context |
| maxRegular | Integer | Yes | Max regular questions (default: 5) |
| maxFollowups | Integer | Yes | Max follow-up questions (default: 3) |
| durationSeconds | Integer | Yes | Interview duration in seconds (default: 1800) |
| contextPolicy | String | Yes | FULL \| MINIMAL \| NONE |
| supervisorStyle | String | Yes | STRICT \| FRIENDLY \| ADAPTIVE |

### AnswerSubmitRequest

<!--prettier-ignore-->
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| submissionId | UUID | Yes | Client-generated unique ID for idempotency |
| questionId | UUID | Yes | Question being answered |
| text | String | Yes | Answer text |
| inputMode | String | Yes | TEXT \| VOICE \| CODE |

### ReflectionSubmitRequest

<!--prettier-ignore-->
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| items | List<ReflectionItemRequest> | Yes | Reflections per answer |

### ReflectionItemRequest

<!--prettier-ignore-->
| Field | Type | Required | Description |
|-------|------|----------|-------------|
| submissionId | UUID | Yes | References Answer.submissionId |
| text | String | Yes | Reflection text |
| wasKnown | Boolean | Yes | Whether answer was known beforehand |
| useful | Boolean | Yes | Whether answer was useful |

---

## Data Models (Snapshot)

### InterviewSnapshotResponse

<!--prettier-ignore-->
| Field | Type | Description |
|-------|------|-------------|
| interviewId | UUID | Business key |
| status | String | READY \| GENERATING \| COMPLETED \| INTERRUPTED |
| questions | List<QuestionResponse> | Ordered questions |
| answers | List<SubmittedAnswerResponse> | Submitted answers |
| reflections | List<ReflectionItemResponse> | Self-assessments |
| decisions | List<DecisionTraceResponse> | Supervisor decisions |
| feedback | ApiErrorResponse | Feedback status if generated |

### InterviewResultResponse

Extends `InterviewSnapshotResponse` with:

<!--prettier-ignore-->
| Field | Type | Description |
|-------|------|-------------|
| feedback | FinalFeedbackContentResponse | Complete feedback content |
| assessment | CompetencyAssessmentResponse | Competency scores |

---

## Rate Limiting & Timeouts

- **Model Gateway Timeout**: 30 seconds (configurable)
- **Retry-After**: 30 seconds on 503
- **Interview Deadline**: Configurable per interview (`durationSeconds`)
- **Question Deadline**: Per-question timeout during generation

---

## Versioning

- API version in URL: `/api/v1/` (planned)
- Current: `/api/` (implicit v1)
- Breaking changes require new version path

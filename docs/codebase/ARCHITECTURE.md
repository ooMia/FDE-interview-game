# Architecture

## Core Sections (Required)

### 1) Architectural Shape

This is a local full-stack application with a React browser client and a Python FastAPI backend. Source responsibilities are feature-oriented on the client and module-oriented on the server. No independently deployed microservices or message brokers are present in the repository.

Evidence:

- [apps/interview/src/App.tsx](../../apps/interview/src/App.tsx)
- [apps/server/src/server/main.py](../../apps/server/src/server/main.py)
- [docs/architecture.md](../../docs/architecture.md)

### 2) Primary Request Flow

1. `main.tsx` mounts `App.tsx`.
2. `App.tsx` routes to `InterviewApp` or the synthetic layout preview.
3. Feature API modules call `src/api/client.ts`.
4. FastAPI routers under `apps/server/src/server/api/` validate Pydantic request/response contracts.
5. Interview operations go through `InterviewSessions`; model operations go through the Ollama gateway or profile catalog.
6. `InterviewStore` persists completed and in-progress interview records in SQLite.
7. The server mounts built React assets when `interview/dist/index.html` exists.

Evidence:

- [apps/interview/src/main.tsx](../../apps/interview/src/main.tsx)
- [apps/interview/src/api/client.ts](../../apps/interview/src/api/client.ts)
- [apps/server/src/server/api/interviews.py](../../apps/server/src/server/api/interviews.py)
- [apps/server/src/server/interview_sessions.py](../../apps/server/src/server/interview_sessions.py)
- [apps/server/src/server/interview_storage.py](../../apps/server/src/server/interview_storage.py)
- [apps/server/src/server/main.py](../../apps/server/src/server/main.py)

### 3) Module Boundaries

<!--prettier-ignore-->
| Boundary | Responsibility | Evidence |
|----------|----------------|----------|
| React feature modules | UI state and API orchestration for preparation, interview, review, archive, experiment, and logs | [apps/interview/src/features](../../apps/interview/src/features) |
| Shared API client | Fetch, error, and JSON response handling | [apps/interview/src/api/client.ts](../../apps/interview/src/api/client.ts) |
| FastAPI routers | HTTP contract and route composition | [apps/server/src/server/api](../../apps/server/src/server/api) |
| Interview sessions | Interview state, retries, resume, feedback tasks, and persistence coordination | [apps/server/src/server/interview_sessions.py](../../apps/server/src/server/interview_sessions.py) |
| Interview storage | SQLite JSON records and transactional load/save/delete | [apps/server/src/server/interview_storage.py](../../apps/server/src/server/interview_storage.py) |
| Model gateway | Ollama address resolution, request execution, and normalized failures | [apps/server/src/server/ollama_gateway.py](../../apps/server/src/server/ollama_gateway.py), [apps/server/src/server/ollama_host.py](../../apps/server/src/server/ollama_host.py) |
| Profile package | Strict in-memory Pydantic job-profile contract | [packages/fde-profile/src/fde_profile/models.py](../../packages/fde-profile/src/fde_profile/models.py) |
| JD content workspace | Source evidence and catalog/profile files | [content/jd-research/README.md](../../content/jd-research/README.md) |

### 4) State and Persistence

- Browser state includes drafts and explicit browser persistence choices; server state also persists interview records.
- SQLite stores one JSON record per interview and is restored on server startup.
- Existing in-progress server records are reopened as interrupted; model work is not automatically resumed.
- Final feedback runs as a separate asynchronous task and does not change interview completion status.

Evidence:

- [apps/server/src/server/interview_storage.py](../../apps/server/src/server/interview_storage.py)
- [apps/server/src/server/interview_sessions.py](../../apps/server/src/server/interview_sessions.py)
- [apps/interview/src/features/interview/runtimeDraft.ts](../../apps/interview/src/features/interview/runtimeDraft.ts)
- [apps/interview/AGENTS.md](../../apps/interview/AGENTS.md)

### 5) Initialization and Recovery

FastAPI startup settings are validated at construction. The server creates interview storage when settings initialize it; startup restores stored records and marks unfinished work interrupted. HTTP exception handlers map domain, storage, Ollama, and profile catalog failures to API responses.

Evidence:

- [apps/server/src/server/main.py](../../apps/server/src/server/main.py)
- [apps/server/src/server/settings.py](../../apps/server/src/server/settings.py)
- [apps/server/src/server/interview_sessions.py](../../apps/server/src/server/interview_sessions.py)

### 6) Evidence

- [docs/architecture.md](../../docs/architecture.md)
- [apps/server/src/server/main.py](../../apps/server/src/server/main.py)
- [apps/server/src/server/api/contracts.py](../../apps/server/src/server/api/contracts.py)
- [apps/server/src/server/interview_storage.py](../../apps/server/src/server/interview_storage.py)
- [apps/interview/src/features](../../apps/interview/src/features)

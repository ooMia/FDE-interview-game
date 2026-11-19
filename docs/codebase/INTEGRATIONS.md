# Integrations

## Core Sections (Required)

### 1) External APIs and Protocols

<!--prettier-ignore-->
| Integration | Access | Evidence |
|-------------|--------|----------|
| Ollama native HTTP API | Model tags, model details, chat generation, and probes; addressed through settings/mDNS resolution | [apps/server/src/server/ollama_gateway.py](../../apps/server/src/server/ollama_gateway.py), [apps/server/src/server/ollama_host.py](../../apps/server/src/server/ollama_host.py), [apps/server/src/server/ollama_types.py](../../apps/server/src/server/ollama_types.py) |
| OpenAI-compatible provider | [TODO] The README mentions provider fallback/runtime support, but the active repository implementation for this integration is not described in a directly verifiable manifest/dependency entry. Confirm exact active provider code and configuration. | [apps/server/README.md](../../apps/server/README.md), [apps/server/src/server](../../apps/server/src/server) |
| Local filesystem JD content | Runtime profile catalog and JSON files loaded by the server | [apps/server/src/server/profile_catalog.py](../../apps/server/src/server/profile_catalog.py), [content/jd-research/catalog/initial-mvp.json](../../content/jd-research/catalog/initial-mvp.json) |

### 2) Authentication and Secrets

- Ollama is local/LAN HTTP or HTTPS based on server settings; credentials are not declared in the server `.env.example`.
- Root `.env.example` contains MCP/Tunnel and Git credentials, but server settings explicitly avoid loading root credentials.
- Server secrets and environment values belong in `apps/server/.env` or process environment, and `.env` is excluded from Git.

Evidence:

- [apps/server/.env.example](../../apps/server/.env.example)
- [apps/server/src/server/settings.py](../../apps/server/src/server/settings.py)
- [.env.example](../../.env.example)
- [.gitignore](../../.gitignore)

### 3) Databases and Storage

- Primary persistent interview storage is SQLite through Python `sqlite3`; records are JSON text in one `interviews` table.
- Browser storage contains drafts, prior app draft keys, and explicit restore choices; exact key inventory is owned by the frontend implementation.
- There is no ORM or external database client dependency detected.

Evidence:

- [apps/server/src/server/interview_storage.py](../../apps/server/src/server/interview_storage.py)
- [apps/server/var/interviews.sqlite3](../../apps/server/var/interviews.sqlite3)
- [apps/interview/src/features/interview/runtimeDraft.ts](../../apps/interview/src/features/interview/runtimeDraft.ts)
- [apps/server/pyproject.toml](../../apps/server/pyproject.toml)

### 4) Service Boundaries

- Development Vite proxies `/api` to `127.0.0.1:8000`.
- Production-style local execution mounts built web assets in FastAPI on the same origin.
- No CORS allowlist is configured; the intended same-origin boundary is documented in the architecture.

Evidence:

- [apps/interview/vite.config.ts](../../apps/interview/vite.config.ts)
- [apps/server/src/server/main.py](../../apps/server/src/server/main.py)
- [docs/architecture.md](../../docs/architecture.md)

### 5) Monitoring and Observability

- No APM, metrics exporter, tracing SDK, or centralized logging pipeline is declared.
- Model requests and responses are persisted as local call records for experiment and interview export.
- HTTP and model failures are returned through structured API error types.

Evidence:

- [apps/server/src/server/api/errors.py](../../apps/server/src/server/api/errors.py)
- [apps/server/src/server/interview_storage.py](../../apps/server/src/server/interview_storage.py)
- [apps/server/pyproject.toml](../../apps/server/pyproject.toml)

### 6) Queues and Event Buses

No Kafka, RabbitMQ, SQS, Redis, or equivalent queue dependency is configured. Final feedback uses an in-process `asyncio.Task` dictionary rather than a durable worker queue.

Evidence:

- [apps/server/src/server/interview_sessions.py](../../apps/server/src/server/interview_sessions.py)
- [apps/server/pyproject.toml](../../apps/server/pyproject.toml)

### 7) Evidence

- [apps/server/.env.example](../../apps/server/.env.example)
- [apps/server/src/server/ollama_gateway.py](../../apps/server/src/server/ollama_gateway.py)
- [apps/server/src/server/profile_catalog.py](../../apps/server/src/server/profile_catalog.py)
- [apps/server/src/server/interview_storage.py](../../apps/server/src/server/interview_storage.py)

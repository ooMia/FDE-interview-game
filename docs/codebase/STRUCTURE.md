# Directory Structure

## Core Sections (Required)

### 1) Source Layout

<!--prettier-ignore-->
| Path | Purpose | Evidence |
|------|---------|----------|
| `apps/interview/` | React/TypeScript local interview UI, Vite build/dev configuration, browser storage logic, and Node-based test scripts | [apps/interview/AGENTS.md](../../apps/interview/AGENTS.md), [apps/interview/src/App.tsx](../../apps/interview/src/App.tsx), [apps/interview/package.json](../../apps/interview/package.json) |
| `apps/server/` | FastAPI application, interview session/storage, model gateways, evaluation, and server tests | [apps/server/AGENTS.md](../../apps/server/AGENTS.md), [apps/server/src/server/main.py](../../apps/server/src/server/main.py), [apps/server/tests](../../apps/server/tests) |
| `packages/fde-profile/` | Reusable Pydantic package defining and validating JD/job-profile contracts | [packages/fde-profile/README.md](../../packages/fde-profile/README.md), [packages/fde-profile/src/fde_profile/models.py](../../packages/fde-profile/src/fde_profile/models.py) |
| `content/jd-research/` | JD evidence, profile JSON, catalog JSON, generated Markdown, and profile validation tooling | [content/jd-research/README.md](../../content/jd-research/README.md), [content/jd-research/docs/profile-format.md](../../content/jd-research/docs/profile-format.md) |
| `docs/` | Architecture, product intent, decisions, evaluation contracts, plans, and task records | [docs/architecture.md](../../docs/architecture.md), [docs/product-plan.md](../../docs/product-plan.md), [docs/decisions](../../docs/decisions) |

### 2) Key Entry Points

<!--prettier-ignore-->
| Entry point | Responsibility | Evidence |
|-------------|----------------|----------|
| `apps/interview/src/main.tsx` | Mounts the React application | [apps/interview/src/main.tsx](../../apps/interview/src/main.tsx) |
| `apps/interview/src/App.tsx` | Selects normal interview UI or `?lab=layout` synthetic preview | [apps/interview/src/App.tsx](../../apps/interview/src/App.tsx) |
| `apps/server/src/server/main.py` | Creates FastAPI app, mounts API routers, static web assets, and shutdown handling | [apps/server/src/server/main.py](../../apps/server/src/server/main.py) |
| `apps/server/src/server/api/` | HTTP request/response routers and Pydantic API contracts | [apps/server/src/server/api](../../apps/server/src/server/api), [apps/server/src/server/api/contracts.py](../../apps/server/src/server/api/contracts.py) |
| `apps/server/src/server/interview_sessions.py` | In-memory interview orchestration with SQLite persistence | [apps/server/src/server/interview_sessions.py](../../apps/server/src/server/interview_sessions.py) |

### 3) Monorepo and Workspace Boundaries

The repository contains independent app/package areas, but the root package is tool configuration rather than a JS source workspace. The server declares `fde-profile` as a workspace/source dependency. The JD-research package is an independent uv content environment.

Evidence:

- [package.json](../../package.json)
- [apps/interview/pnpm-workspace.yaml](../../apps/interview/pnpm-workspace.yaml)
- [apps/server/pyproject.toml](../../apps/server/pyproject.toml)
- [packages/fde-profile/pyproject.toml](../../packages/fde-profile/pyproject.toml)
- [content/jd-research/pyproject.toml](../../content/jd-research/pyproject.toml)

### 4) Naming and Directory Conventions

- Frontend feature code is grouped by feature under `apps/interview/src/features/`.
- Server implementation is grouped by responsibility under `apps/server/src/server/`, with HTTP types in `api/`, evaluation in `evaluation/`, and tests in `apps/server/tests/`.
- Python modules and test files use snake_case. React/TypeScript source files include PascalCase for components and camelCase for utilities.
- Content profile IDs and JSON filenames are kebab-case and must match profile `profile_id` values.

### 5) Evidence

- [docs/architecture.md](../../docs/architecture.md)
- [AGENTS.md](../../AGENTS.md)
- [apps/interview/src](../../apps/interview/src)
- [apps/server/src/server](../../apps/server/src/server)
- [content/jd-research](../../content/jd-research)

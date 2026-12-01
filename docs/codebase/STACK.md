# Technology Stack

## Core Sections (Required)

### 1) Runtime Summary

<!--prettier-ignore-->
| Area | Value | Evidence |
|------|-------|----------|
| Primary language | TypeScript/React for the client and Python 3.12+ for the server/content tooling | [apps/interview/package.json](../../apps/interview/package.json), [apps/server/pyproject.toml](../../apps/server/pyproject.toml), [apps/server/.python-version](../../apps/server/.python-version) |
| Runtime | Browser; FastAPI served by Python 3.12+ and Uvicorn | [apps/interview/src/main.tsx](../../apps/interview/src/main.tsx), [apps/server/src/server/main.py](../../apps/server/src/server/main.py), [apps/server/pyproject.toml](../../apps/server/pyproject.toml) |
| Package manager | pnpm 12.21.0 for the interview app/root JS tools; uv for Python projects | [apps/interview/package.json](../../apps/interview/package.json), [package.json](../../package.json), [apps/server/pyproject.toml](../../apps/server/pyproject.toml), [apps/server/README.md](../../apps/server/README.md) |
| Module/build system | ES modules + Vite/Vite+; uv build and uv workspaces/source dependencies | [apps/interview/package.json](../../apps/interview/package.json), [apps/interview/vite.config.ts](../../apps/interview/vite.config.ts), [apps/server/pyproject.toml](../../apps/server/pyproject.toml) |

### 2) Production Frameworks and Dependencies

<!--prettier-ignore-->
| Dependency | Version | Role in system | Evidence |
|------------|---------|----------------|----------|
| React / React DOM | ^19.3.1 | Browser UI and component rendering | [apps/interview/package.json](../../apps/interview/package.json) |
| FastAPI | >=0.162.2 | HTTP API and static web mounting | [apps/server/pyproject.toml](../../apps/server/pyproject.toml), [apps/server/src/server/main.py](../../apps/server/src/server/main.py) |
| Pydantic / Pydantic settings | FastAPI dependency / transitive | Strict API contracts and deployment settings | [apps/server/src/server/ollama_types.py](../../apps/server/src/server/ollama_types.py), [apps/server/src/server/settings.py](../../apps/server/src/server/settings.py) |
| Ollama Python SDK | >=0.6.3 | Native Ollama model and chat API integration | [apps/server/pyproject.toml](../../apps/server/pyproject.toml), [apps/server/src/server/ollama_gateway.py](../../apps/server/src/server/ollama_gateway.py) |
| zeroconf | >=0.154.0 | mDNS discovery of a Windows-hosted Ollama service | [apps/server/pyproject.toml](../../apps/server/pyproject.toml), [apps/server/src/server/ollama_host.py](../../apps/server/src/server/ollama_host.py) |
| jsonschema | >=4.26.0 | JSON Schema validation for experiment requests and JD catalog data | [apps/server/pyproject.toml](../../apps/server/pyproject.toml), [apps/server/src/server/profile_catalog.py](../../apps/server/src/server/profile_catalog.py) |
| fde-profile | Local workspace/source dependency | Shared JD profile and persona data contract | [apps/server/pyproject.toml](../../apps/server/pyproject.toml), [packages/fde-profile/pyproject.toml](../../packages/fde-profile/pyproject.toml) |

### 3) Development Toolchain

<!--prettier-ignore-->
| Tool | Purpose | Evidence |
|------|---------|----------|
| Vite+ | Unified lint, test, and build entry point for the React app | [AGENTS.md](../../AGENTS.md), [apps/interview/package.json](../../apps/interview/package.json) |
| TypeScript 7.0.2 | Typed frontend compiler | [apps/interview/package.json](../../apps/interview/package.json), [apps/interview/tsconfig.app.json](../../apps/interview/tsconfig.app.json) |
| Vitest/Vite+ test runner | Frontend unit/component tests | [apps/interview/vite.config.ts](../../apps/interview/vite.config.ts), [apps/interview/src](../../apps/interview/src) |
| pytest | Server and content test runner | [apps/server/pyproject.toml](../../apps/server/pyproject.toml), [apps/server/tests](../../apps/server/tests) |
| Ruff | Server linting and import/order checks | [apps/server/pyproject.toml](../../apps/server/pyproject.toml), [apps/server/AGENTS.md](../../apps/server/AGENTS.md) |
| Pyright | Server and test function/type validation | [apps/server/pyproject.toml](../../apps/server/pyproject.toml), [apps/server/README.md](../../apps/server/README.md) |

### 4) Key Commands

```bash
(cd apps/server && uv sync --locked)
(cd apps/interview && vp install --frozen-lockfile)
npm --prefix apps/interview run dev
(cd apps/interview && vp check && vp test && vp run build)
(cd apps/server && uv run --locked pytest -m unit)
(cd apps/server && uv run --locked pytest -m integration)
```

### 5) Environment and Config

- Config sources: [apps/server/.env.example](../../apps/server/.env.example), [apps/server/src/server/settings.py](../../apps/server/src/server/settings.py), [apps/interview/vite.config.ts](../../apps/interview/vite.config.ts)
- Required server vars include `FDE_API_TITLE`, Ollama host/network/scheme/port/timeout values, probe model, and keep-alive settings; profile content directory and catalog scope are optional; see [apps/server/.env.example](../../apps/server/.env.example).
- Deployment/runtime: no container or CI configuration is present in the repository. The product plan proposes containers, but it is not implemented as repository configuration. No deployment environment matrix is verifiable.

### 6) Evidence

- [apps/interview/package.json](../../apps/interview/package.json)
- [apps/server/pyproject.toml](../../apps/server/pyproject.toml)
- [apps/server/src/server/settings.py](../../apps/server/src/server/settings.py)
- [apps/interview/vite.config.ts](../../apps/interview/vite.config.ts)
- [README.md](../../README.md)

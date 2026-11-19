# Coding Conventions

## Core Sections (Required)

### 1) Naming and File Organization

- Python source and tests use snake_case module/file names and snake_case symbols.
- React components use PascalCase; TypeScript utility modules use camelCase and a source feature folder.
- API models and Pydantic classes use PascalCase, while JSON fields use snake_case or explicit contract aliases.
- Frontend tests use `*.test.ts` or `*.test.tsx`; Node test files use `*.test.mjs`.
- Server tests use `test_*.py` and pytest fixtures.

Evidence:

- [apps/server/src/server/api/contracts.py](../../apps/server/src/server/api/contracts.py)
- [apps/server/tests/test_api_routes.py](../../apps/server/tests/test_api_routes.py)
- [apps/interview/src/features/interview/InterviewApp.tsx](../../apps/interview/src/features/interview/InterviewApp.tsx)
- [apps/interview/vite.config.ts](../../apps/interview/vite.config.ts)

### 2) Formatting and Static Checks

- TypeScript strictness is compiler-configured: `noUnusedLocals`, `noUnusedParameters`, `erasableSyntaxOnly`, and `noFallthroughCasesInSwitch` are enabled.
- TypeScript uses bundler module resolution, ES2023 target, React JSX, and no emitted JS.
- Python Ruff selection includes E, W, F, I, C90, UP, B, and FURB.
- Server function parameters and returns are typed; Pyright rejects missing parameter/unknown parameter types.

Evidence:

- [apps/interview/tsconfig.app.json](../../apps/interview/tsconfig.app.json)
- [apps/server/pyproject.toml](../../apps/server/pyproject.toml)
- [apps/server/README.md](../../apps/server/README.md)

### 3) Imports and Module Boundaries

- Frontend feature modules import the shared API client rather than defining independent fetch behavior.
- FastAPI routers are included on the app with the `/api` prefix in `main.py`.
- Server modules use relative imports within the package and direct Pydantic/contracts imports at boundaries.
- Shared Python profile types come from `fde_profile`, not duplicated in the app or content tool.

Evidence:

- [apps/interview/src/api/client.ts](../../apps/interview/src/api/client.ts)
- [apps/server/src/server/main.py](../../apps/server/src/server/main.py)
- [apps/server/src/server/api/interviews.py](../../apps/server/src/server/api/interviews.py)
- [packages/fde-profile/README.md](../../packages/fde-profile/README.md)

### 4) Error Handling

- FastAPI registers typed exception handlers for interview operations, SQLite storage, Ollama calls, and profile catalog failures.
- Ollama-facing code normalizes transport/status/schema failures into structured API errors.
- Browser API errors are handled centrally in `ApiRequestError`.
- Explicit invalid model/configuration inputs are rejected; code is intended not to silently substitute providers or hosts.

Evidence:

- [apps/server/src/server/main.py](../../apps/server/src/server/main.py)
- [apps/server/src/server/api/errors.py](../../apps/server/src/server/api/errors.py)
- [apps/interview/src/api/client.ts](../../apps/interview/src/api/client.ts)
- [apps/server/src/server/settings.py](../../apps/server/src/server/settings.py)

### 5) Tests and Synthetic Data

- Tests use synthetic profiles and example environment values rather than real user resumes or credentials.
- Server tests set environment values through fixtures and prevent developer `.env` fallback.
- Test coverage is grouped into pytest `unit` and `integration` markers.

Evidence:

- [apps/server/tests/conftest.py](../../apps/server/tests/conftest.py)
- [apps/server/AGENTS.md](../../apps/server/AGENTS.md)
- [apps/interview/AGENTS.md](../../apps/interview/AGENTS.md)

### 6) Evidence

- [apps/interview/tsconfig.app.json](../../apps/interview/tsconfig.app.json)
- [apps/server/pyproject.toml](../../apps/server/pyproject.toml)
- [apps/server/src/server/main.py](../../apps/server/src/server/main.py)
- [apps/interview/src/api/client.ts](../../apps/interview/src/api/client.ts)

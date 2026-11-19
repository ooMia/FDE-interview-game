# Testing

## Core Sections (Required)

### 1) Test Runners

<!--prettier-ignore-->
| Area | Runner | Evidence |
|------|--------|----------|
| Frontend source tests | Vite+ / Vitest includes `src/**/*.test.{ts,tsx}` | [apps/interview/vite.config.ts](../../apps/interview/vite.config.ts), [apps/interview/package.json](../../apps/interview/package.json) |
| Frontend practice logic | Node built-in test runner via `node --test tests/practice/*.test.mjs` | [apps/interview/package.json](../../apps/interview/package.json), [apps/interview/tests/practice](../../apps/interview/tests/practice) |
| Full development runner | Node script `scripts/dev.mjs --test` | [apps/interview/package.json](../../apps/interview/package.json), [apps/interview/scripts/dev.mjs](../../apps/interview/scripts/dev.mjs) |
| Server | pytest, classified into `unit` and `integration` markers | [apps/server/pyproject.toml](../../apps/server/pyproject.toml), [apps/server/README.md](../../apps/server/README.md), [apps/server/tests](../../apps/server/tests) |
| JD profile/content package | pytest plus `profile_docs.py check/render/schema` | [content/jd-research/README.md](../../content/jd-research/README.md), [content/jd-research/tests](../../content/jd-research/tests) |

### 2) Test Organization

- Frontend component tests and source tests live next to or under `apps/interview/src/`.
- Frontend pure practice tests live in `apps/interview/tests/practice/`; runner and migration tests live in `apps/interview/tests/runner/`.
- Server tests are centralized in `apps/server/tests/` and use module-level pytest markers.
- Profile package tests live in `packages/fde-profile/tests/`.
- JD content tests live in `content/jd-research/tests/`.

Evidence:

- [apps/interview/src](../../apps/interview/src)
- [apps/interview/tests](../../apps/interview/tests)
- [apps/server/tests](../../apps/server/tests)
- [packages/fde-profile/tests](../../packages/fde-profile/tests)
- [content/jd-research/tests](../../content/jd-research/tests)

### 3) Assertions and Fixtures

- Python tests use pytest fixtures and pytest assertions.
- Server fixtures replace network hostname resolution and install example settings, preventing developer `.env` fallback.
- Frontend tests use Testing Library and jsdom through Vite+ configuration.
- Synthetic profile/catalog data is generated for server and content tests.

Evidence:

- [apps/server/tests/conftest.py](../../apps/server/tests/conftest.py)
- [apps/server/tests/test_api_routes.py](../../apps/server/tests/test_api_routes.py)
- [apps/interview/vite.config.ts](../../apps/interview/vite.config.ts)

### 4) Mocking and External Dependencies

- Unit tests replace external mDNS/HTTP I/O.
- Integration tests use mock HTTP transports while exercising settings, FastAPI, SDK serialization, and response parsing.
- Server tests do not require a real Windows/Ollama host.
- Browser and SQLite behavior use synthetic fixtures and temporary paths.

Evidence:

- [apps/server/tests/conftest.py](../../apps/server/tests/conftest.py)
- [apps/server/README.md](../../apps/server/README.md)
- [apps/interview/tests/runner](../../apps/interview/tests/runner)

### 5) Commands

```bash
cd apps/interview
vp check
vp test
vp run build
npm run test:practice
npm run test:runner

cd apps/server
uv run --locked pytest -m unit
uv run --locked pytest -m integration
uv run --locked pytest
```

### 6) Coverage and CI

- No coverage threshold or coverage report configuration was found.
- No CI workflow directory or CI/CD pipeline configuration was detected.
- Real Windows/Ollama probing is a separate manual diagnostic command, not a pytest requirement.

Evidence:

- [apps/server/README.md](../../apps/server/README.md)
- [apps/interview/package.json](../../apps/interview/package.json)

### 7) Evidence

- [apps/interview/vite.config.ts](../../apps/interview/vite.config.ts)
- [apps/interview/package.json](../../apps/interview/package.json)
- [apps/server/pyproject.toml](../../apps/server/pyproject.toml)
- [apps/server/tests/conftest.py](../../apps/server/tests/conftest.py)
- [README.md](../../README.md)

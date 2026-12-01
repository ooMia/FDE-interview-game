# Jerver

> **FDE 면접 연습 게임** 백엔드: Spring Boot 4.1.2 (Java 25) REST API serving interview sessions, profile catalog, and model gateway.

## Documentation

<!--prettier-ignore-->
| Document                                                     | Description                                                                  |
| ------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| [AGENTS.md](AGENTS.md)                                       | Project conventions, build/test commands, architecture, code style           |
| [docs/README.md](docs/README.md)                             | **Start here** — Quick start, architecture overview, testing strategy        |
| [docs/architecture.md](docs/architecture.md)                 | Technical architecture, layer boundaries, data flow, API contract            |
| [docs/testing-guide.md](docs/testing-guide.md)               | Test story template, AssertJ patterns, risk statements, boundary connections |
| [docs/development-workflow.md](docs/development-workflow.md) | TDD workflow, commit conventions, CI/CD, debugging tips                      |
| [docs/api-reference.md](docs/api-reference.md)               | REST endpoints, request/response DTOs, error codes                           |
| [docs/data-model.md](docs/data-model.md)                     | Entity relationships, schemas, enums, cascade behavior                       |
| [docs/troubleshooting.md](docs/troubleshooting.md)           | Common issues, solutions, known limitations                                  |

## Quick Start

```bash
# Build
./gradlew build

# Run (dev)
./gradlew bootRun

# Test (all)
./gradlew test integrationTest

# Format check
./gradlew spotlessCheck
```

## Project Structure

```sh
.
├── gradle
│   └── wrapper
├── graft
│   └── src
│       └── main/java/com/fde/jerver
│           ├── config
│           ├── controller
│           ├── domain
│           ├── dto
│           │   └── interview
│           │       └── snapshot
│           ├── exception
│           ├── mapper
│           ├── repository
│           └── service
├── docs                          # Consolidated documentation
│   ├── README.md
│   ├── architecture.md
│   ├── testing-guide.md
│   ├── development-workflow.md
│   ├── api-reference.md
│   ├── data-model.md
│   └── troubleshooting.md
└── src
    ├── main/java/com/fde/jerver
    │   ├── assembler
    │   ├── config
    │   ├── controller
    │   ├── domain
    │   ├── dto
    │   │   └── interview
    │   │       └── snapshot
    │   ├── exception
    │   ├── mapper
    │   ├── repository
    │   └── service
    └── test
        ├── java/com/fde/jerver
        │   ├── domain
        │   ├── repository
        │   ├── service
        │   ├── controller
        │   └── integration
        └── resources
```

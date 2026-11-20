# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- AI-ready configuration: AGENTS.md (root and jerver), CI workflow, issue templates, PR template
- GitHub Actions CI for jerver (Spring Boot) and root (Vite+/Python)
- Per-tool pointer files: CLAUDE.md, .cursorrules, .github/copilot-instructions.md

### Changed

- N/A

### Deprecated

- N/A

### Removed

- N/A

### Fixed

- N/A

### Security

- N/A

---

## [0.1.0] - 2026-11-19

### Added

- Initial Spring Boot 4.1.2 project setup (jerver)
- Domain entities: Interview, InterviewQuestion, InterviewAnswer, InterviewReflection, InterviewDecision, InterviewFeedback
- Repositories for all entities
- REST controllers: Interview, Health, Model, Profile, Runtime
- Services: InterviewService, ProfileService, ModelService, RuntimeService
- Global exception handling with custom exceptions
- OpenAPI/Swagger documentation (springdoc-openapi 3.2.0)
- Testcontainers integration for PostgreSQL
- Palantir Java Format + Spotless for code formatting
- Dependency Analysis plugin
- Palantir git-version for automatic versioning
- MapStruct + Lombok for DTO mapping
- H2 in-memory database for tests

---

## Template for Future Releases

## [X.Y.Z] - YYYY-MM-DD

### Added

- New features

### Changed

- Changes in existing functionality

### Deprecated

- Soon-to-be removed features

### Removed

- Removed features

### Fixed

- Bug fixes

### Security

- Security improvements

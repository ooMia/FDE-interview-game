# Story: Move integration test infrastructure to integrationTest source set

**ID:** jerver-migration-3
**Epic:** jerver-migration
**Sprint:** unassigned
**Status:** done
**Points:** 3

## Context

As a developer, I want integration tests separated into a dedicated Gradle source set (`integrationTest`) so that they run independently from unit tests with Testcontainers PostgreSQL, while unit tests use H2.

## Acceptance Criteria

- [ ] New `integrationTest` source set configured in build.gradle.kts
- [ ] Integration tests located under `src/integrationTest/java`
- [ ] Testcontainers PostgreSQL configuration for integration tests
- [ ] Unit tests continue using H2 in `src/test/java`
- [ ] Gradle tasks: `test` (unit), `integrationTest` (integration) run independently

## Technical Notes

- Commit 9ce3e0b implements this: "refactor: move integration test infrastructure to integrationTest source set"
- Requires Testcontainers dependency and PostgreSQL module
- Application.yaml profile `integration-test` for Testcontainers configuration

## Definition of Done

- [ ] Tests written first cover the acceptance criteria
- [ ] Code review and verification loop passed
- [ ] Code merged to main

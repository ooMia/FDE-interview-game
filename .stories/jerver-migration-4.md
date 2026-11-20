# Story: Fix controller slice tests with H2 embedded database

**ID:** jerver-migration-4
**Epic:** jerver-migration
**Sprint:** unassigned
**Status:** done
**Points:** 2

## Context

As a developer, I want controller slice tests to use H2 embedded database so that they run fast and in isolation without external database dependencies.

## Acceptance Criteria

- [ ] @DataJpaTest and @WebMvcTest use H2 embedded database
- [ ] H2 runtime dependency added (com.h2database:h2)
- [ ] Test application.yaml configures H2 with compatible DDL
- [ ] Tests pass with H2 for unit test profile
- [ ] PostgreSQL-specific features not used in slice tests (per H2 compatibility docs)

## Technical Notes

- Commit eb03020 implements this: "fix: controller slice tests with H2 embedded database"
- Refer to docs/postgresql-compatibility.md for H2 limitations
- H2 mode: PostgreSQL compatibility mode recommended

## Definition of Done

- [ ] Tests written first cover the acceptance criteria
- [ ] Code review and verification loop passed
- [ ] Code merged to main

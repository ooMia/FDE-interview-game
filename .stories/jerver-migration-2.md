# Story: Fix controller slice tests with test-specific SpringBootApplication

**ID:** jerver-migration-2
**Epic:** jerver-migration
**Sprint:** unassigned
**Status:** done
**Points:** 2

## Context

As a developer, I want controller slice tests (@WebMvcTest) to work correctly with a test-specific SpringBootApplication so that controller tests run in isolation without loading the full application context.

## Acceptance Criteria

- [ ] Test-specific @SpringBootApplication configuration created for slice tests
- [ ] @WebMvcTest controllers load only web layer beans (controllers, filters, advice)
- [ ] Tests pass without loading full service/repository layers
- [ ] MockMvc is properly configured for controller testing

## Technical Notes

- Commit 544b2bf implements this: "feat: fix controller slice tests with test-specific SpringBootApplication"
- Spring Boot 4 requires spring-boot-starter-webmvc-test for slice tests
- Test configuration should exclude JPA/DataSource auto-configuration

## Definition of Done

- [ ] Tests written first cover the acceptance criteria
- [ ] Code review and verification loop passed
- [ ] Code merged to main

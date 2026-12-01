# Story: Complete interview domain entities with repositories, mappers, services, controllers

**ID:** jerver-migration-6
**Epic:** jerver-migration
**Sprint:** unassigned
**Status:** in-progress
**Points:** 8

## Context

As a developer, I want to complete the interview domain model with all repositories, MapStruct mappers, services, and REST controllers so that the full interview lifecycle (create, read, update, delete, list) is exposed via API.

## Acceptance Criteria

- [x] Repository interfaces for all 6 entities extending JpaRepository
- [x] MapStruct mappers for DTO↔Entity conversion for all entities
- [ ] Service layer with @Transactional business logic for interview lifecycle (question-limit boundary needs regression coverage)
- [x] REST controllers with @RequestMapping for all entities
- [x] Request/Response DTOs (records or @Value) for all endpoints
- [x] Global exception handling for entity-not-found, validation errors
- [x] OpenAPI documentation reflects all endpoints
- [ ] Integration tests for all controller endpoints using Testcontainers PostgreSQL (current coverage: persisted list, validation error, missing interview)
- [x] Unit tests for service layer with @MockBean repositories

## Technical Notes

- Domain entities: Interview, InterviewQuestion, InterviewAnswer, InterviewFeedback, InterviewDecision, InterviewReflection
- Follow layered architecture: controller → service → repository → domain
- MapStruct + Lombok annotation processor order matters (lombok-mapstruct-binding last)
- Spring Boot 4: spring-boot-starter-webmvc, spring-boot-starter-webmvc-test
- PostgreSQL for integration tests, H2 for unit tests

## Definition of Done

- [ ] Tests written first cover the acceptance criteria
- [ ] Code review and verification loop passed
- [ ] Code merged to main

## Verification status (2026-11-30)

The build succeeds, but the complete lifecycle and gateway error/timeout contracts remain unverified. See [commit review and follow-up evidence](../docs/tasks/2026-11-30-jerver-commit-segmentation.md). The remaining acceptance checkboxes have not been independently re-certified by the commit segmentation.

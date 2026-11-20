# Story: Complete interview domain entities with repositories, mappers, services, controllers

**ID:** jerver-migration-6
**Epic:** jerver-migration
**Sprint:** unassigned
**Status:** todo
**Points:** 8

## Context

As a developer, I want to complete the interview domain model with all repositories, MapStruct mappers, services, and REST controllers so that the full interview lifecycle (create, read, update, delete, list) is exposed via API.

## Acceptance Criteria

- [ ] Repository interfaces for all 6 entities extending JpaRepository
- [ ] MapStruct mappers for DTO↔Entity conversion for all entities
- [ ] Service layer with @Transactional business logic for interview lifecycle
- [ ] REST controllers with @RequestMapping for all entities
- [ ] Request/Response DTOs (records or @Value) for all endpoints
- [ ] Global exception handling for entity-not-found, validation errors
- [ ] OpenAPI documentation reflects all endpoints
- [ ] Integration tests for all controller endpoints using Testcontainers PostgreSQL
- [ ] Unit tests for service layer with @MockBean repositories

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

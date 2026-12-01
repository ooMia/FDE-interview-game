# Story: Add JPA auditing to all interview entities

**ID:** jerver-migration-1
**Epic:** jerver-migration
**Sprint:** unassigned
**Status:** done
**Points:** 3

## Context

As a developer, I want JPA auditing enabled on all interview domain entities so that created/modified timestamps and users are automatically tracked without manual intervention.

## Acceptance Criteria

- [ ] All interview entities (Interview, Question, Answer, Feedback, Decision, Reflection) have `@EntityListeners(AuditingEntityListener.class)`
- [ ] All entities extend a base class or use `@CreatedDate`, `@LastModifiedDate`, `@CreatedBy`, `@LastModifiedBy` annotations
- [ ] JPA auditing is enabled via `@EnableJpaAuditing` in configuration
- [ ] Audit fields are properly persisted to database
- [ ] Tests verify audit fields are populated on save/update

## Technical Notes

- Commit 41e42c8 implements this: "feat: add JPA auditing to interview entities"
- Base entity class likely created with audit fields
- Requires spring-data-jpa dependency (already in build.gradle.kts)
- AuditorAware bean needed for @CreatedBy/@LastModifiedBy

## Definition of Done

- [ ] Tests written first cover the acceptance criteria
- [ ] Code review and verification loop passed
- [ ] Code merged to main

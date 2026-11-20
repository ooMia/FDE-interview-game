# Story: Fix bootRun startup with H2 runtime dependency and Jackson config

**ID:** jerver-migration-5
**Epic:** jerver-migration
**Sprint:** unassigned
**Status:** done
**Points:** 2

## Context

As a developer, I want the application to start successfully with `./gradlew bootRun` so that the Spring Boot application runs with proper H2 runtime dependency and Jackson configuration.

## Acceptance Criteria

- [ ] H2 database runtime dependency included in build.gradle.kts (runtimeOnly)
- [ ] Jackson configuration properly set for JSON serialization/deserialization
- [ ] Application starts without errors on `./gradlew bootRun`
- [ ] Default profile uses H2 for development

## Technical Notes

- Commit d807da3 implements this: "fix: bootRun startup - H2 runtime dependency + Jackson config"
- H2 needed as runtimeOnly for default profile
- Jackson modules for Java 8 date/time, parameter names

## Definition of Done

- [ ] Tests written first cover the acceptance criteria
- [ ] Code review and verification loop passed
- [ ] Code merged to main

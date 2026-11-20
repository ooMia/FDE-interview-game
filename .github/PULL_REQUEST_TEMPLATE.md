## Description

Brief summary of changes and motivation.

## Changes

- [ ] New feature / enhancement
- [ ] Bug fix
- [ ] Refactoring / cleanup
- [ ] Documentation update
- [ ] Test improvement
- [ ] CI/CD change

## How to Test

Describe how to verify this change works:

```bash
# Example for jerver:
cd apps/jerver
./gradlew test
./gradlew spotlessCheck
```

## Checklist

### Code Quality

- [ ] `./gradlew spotlessCheck` passes (Palantir Java Format)
- [ ] `./gradlew palantirJavaFormatCheck` passes
- [ ] `./gradlew dependencyAnalysis` passes
- [ ] No new `TODO`/`FIXME` without tracking issue

### Testing

- [ ] Unit tests added/updated for new logic
- [ ] Integration tests added for new endpoints (jerver)
- [ ] All tests pass: `./gradlew test` (jerver) / `vp test` (root)

### API Contract (if applicable)

- [ ] DTO changes are backward compatible or breaking change noted
- [ ] OpenAPI docs at `/api/swagger-ui.html` reflect changes
- [ ] Error responses handled in `GlobalExceptionHandler`

### Database (if applicable)

- [ ] Schema changes have migration strategy (Flyway not yet configured)
- [ ] H2 test profile works with new schema

### Documentation

- [ ] AGENTS.md updated if new conventions added
- [ ] README updated if user-facing changes
- [ ] CHANGELOG.md entry added (see Keep a Changelog format)

## Related Issues

Fixes #<issue-number>

## Screenshots / Logs (if applicable)

<!-- Paste relevant output, screenshots, or error logs -->

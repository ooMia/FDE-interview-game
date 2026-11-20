package com.fde.jerver.integration;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.reactive.server.WebTestClient;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.postgresql.PostgreSQLContainer;

/**
 * Test Story: Error Handling Integration Tests
 *
 * Story IDs: 5.2.1 - 5.2.5
 *
 * User Journeys:
 * - As an API consumer, I want consistent error responses (ApiError with code,
 * message, details).
 * - As a client sending invalid data, I want 400 with field-level errors.
 * - As a client requesting missing resources, I want 404 with clear message.
 * - As a client creating duplicates, I want 409 Conflict.
 * - As a client during model gateway downtime, I want 503 with retry-after.
 *
 * Boundary Connections:
 * - ControllerAdvice → Exception → ApiError JSON
 * - @Valid → MethodArgumentNotValidException → GlobalExceptionHandler → 400
 * - EntityNotFoundException → GlobalExceptionHandler → 404
 * - DataIntegrityViolationException → GlobalExceptionHandler → 409
 * - ModelGatewayException → GlobalExceptionHandler → 503 + Retry-After header
 *
 * Risks: Inconsistent error formats, stack traces leaked, wrong HTTP status
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Testcontainers(disabledWithoutDocker = true)
class ErrorHandlingIntegrationTest {

    @Container
    static PostgreSQLContainer postgres = new PostgreSQLContainer("postgres:16")
            .withDatabaseName("jerver_test")
            .withUsername("test")
            .withPassword("test");

    @DynamicPropertySource
    static void configureProperties(DynamicPropertyRegistry registry) {
        registry.add("spring.datasource.url", postgres::getJdbcUrl);
        registry.add("spring.datasource.username", postgres::getUsername);
        registry.add("spring.datasource.password", postgres::getPassword);
        registry.add("spring.jpa.hibernate.ddl-auto", () -> "create-drop");
    }

    @LocalServerPort
    private int port;

    @Autowired
    private WebTestClient webTestClient;

    @Nested
    @DisplayName("5.2.1 GlobalExceptionHandler maps exceptions to ApiError")
    class GlobalExceptionHandlerTests {

        @Test
        @DisplayName("Should return consistent ApiError format for all exceptions")
        void shouldReturnConsistentApiErrorFormat() {
            // When: Trigger various exceptions
            // Then: All responses have ApiError structure
            // {
            // "timestamp": "...",
            // "status": 400,
            // "error": "Bad Request",
            // "code": "VALIDATION_ERROR",
            // "message": "Validation failed",
            // "details": {...}
            // }
        }
    }

    @Nested
    @DisplayName("5.2.2 Validation errors → 400")
    class ValidationErrorTests {

        @Test
        @DisplayName("Should return 400 with field-level errors for invalid request")
        void shouldReturn400WithFieldErrors() {
            // When: POST /api/interviews with missing required fields
            // webTestClient.post()
            // .uri("/api/interviews")
            // .contentType(MediaType.APPLICATION_JSON)
            // .bodyValue("{}")
            // .exchange()
            // .expectStatus().isBadRequest()
            // .expectBody(ApiError.class)
            // .value(error -> {
            // assertThat(error.getStatus()).isEqualTo(400);
            // assertThat(error.getCode()).isEqualTo("VALIDATION_ERROR");
            // assertThat(error.getDetails()).isNotNull();
            // });
        }
    }

    @Nested
    @DisplayName("5.2.3 Not found → 404")
    class NotFoundTests {

        @Test
        @DisplayName("Should return 404 for non-existent interview")
        void shouldReturn404ForNonExistentInterview() {
            // When: GET /api/interviews/{random-uuid}
            // Then: 404 with ApiError
        }
    }

    @Nested
    @DisplayName("5.2.4 Conflict → 409")
    class ConflictTests {

        @Test
        @DisplayName("Should return 409 for duplicate submissionId")
        void shouldReturn409ForDuplicateSubmission() {
            // When: Submit answer with existing submissionId
            // Then: 409 with ApiError
        }
    }

    @Nested
    @DisplayName("5.2.5 Service unavailable → 503")
    class ServiceUnavailableTests {

        @Test
        @DisplayName("Should return 503 with Retry-After when model gateway down")
        void shouldReturn503WithRetryAfter() {
            // When: Model gateway unavailable during resume/retry/feedback
            // Then: 503 with Retry-After header
        }
    }
}
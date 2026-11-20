package com.fde.jerver.integration;

import org.junit.jupiter.api.DisplayName;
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
 * Test Story: Full Interview Flow Integration Test
 *
 * Story ID: 5.1.1
 *
 * User Journey: As a candidate, I want to complete a full interview session
 * end-to-end,
 * so that all layers (domain → repository → service → controller → database)
 * work
 * together correctly.
 *
 * Boundary Connections:
 * - Controller → Service → Repository → Database (Testcontainers PostgreSQL) →
 * back up
 * - Real HTTP requests through WebTestClient
 * - Real database transactions and cascades
 * - Real async gateway calls (mocked or test instance)
 *
 * Risks: Cross-layer wiring broken, transaction boundaries wrong, cascade
 * deletes fail,
 * async gateways not integrated
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Testcontainers(disabledWithoutDocker = true)
class FullInterviewFlowIntegrationTest {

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

    @Test
    @DisplayName("5.1.1 Create → Submit Answers → Reflect → Feedback → Result")
    void shouldCompleteFullInterviewFlow() {
        // Step 1: Create Interview
        // InterviewCreateRequest request = new InterviewCreateRequest(profileId, ...);
        // InterviewSnapshotResponse createResponse = webTestClient.post()
        // .uri("/api/interviews")
        // .contentType(MediaType.APPLICATION_JSON)
        // .bodyValue(request)
        // .exchange()
        // .expectStatus().isAccepted()
        // .expectBody(InterviewSnapshotResponse.class)
        // .returnResult()
        // .getResponseBody();
        //
        // UUID interviewId = createResponse.getInterviewId();
        // assertThat(createResponse.getStatus()).isEqualTo("READY");

        // Step 2: Submit Answers (loop through questions)
        // while (snapshot.getStatus() == "READY" || snapshot.getStatus() ==
        // "GENERATING") {
        // AnswerSubmitRequest answerRequest = new AnswerSubmitRequest(...);
        // InterviewSnapshotResponse answerResponse = webTestClient.post()
        // .uri("/api/interviews/{id}/answers", interviewId)
        // .contentType(MediaType.APPLICATION_JSON)
        // .bodyValue(answerRequest)
        // .exchange()
        // .expectStatus().isAccepted()
        // .expectBody(InterviewSnapshotResponse.class)
        // .returnResult()
        // .getResponseBody();
        // }

        // Step 3: Submit Reflections
        // ReflectionSubmitRequest reflectionRequest = new ReflectionSubmitRequest(...);
        // webTestClient.post()
        // .uri("/api/interviews/{id}/reflections", interviewId)
        // .contentType(MediaType.APPLICATION_JSON)
        // .bodyValue(reflectionRequest)
        // .exchange()
        // .expectStatus().isOk();

        // Step 4: Generate Feedback
        // webTestClient.post()
        // .uri("/api/interviews/{id}/feedback", interviewId)
        // .exchange()
        // .expectStatus().isAccepted();

        // Step 5: Get Result
        // InterviewResultResponse result = webTestClient.get()
        // .uri("/api/interviews/{id}/result", interviewId)
        // .exchange()
        // .expectStatus().isOk()
        // .expectBody(InterviewResultResponse.class)
        // .returnResult()
        // .getResponseBody();
        //
        // assertThat(result).isNotNull();
        // assertThat(result.getAnswers()).isNotEmpty();
        // assertThat(result.getReflections()).isNotEmpty();
        // assertThat(result.getFeedback()).isNotNull();
    }
}
package com.fde.jerver.integration;

import com.fde.jerver.support.BaseIntegrationTest;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.client.RestTestClient;

class ErrorHandlingIntegrationTest extends BaseIntegrationTest {

    @Autowired
    private RestTestClient restTestClient;

    @Test
    @DisplayName("Returns a structured ApiError for invalid interview creation")
    void shouldReturnApiErrorForInvalidRequest() {
        restTestClient
                .post()
                .uri("/api/interviews")
                .contentType(MediaType.APPLICATION_JSON)
                .body("{}")
                .exchange()
                .expectStatus()
                .isBadRequest()
                .expectBody()
                .jsonPath("$.code")
                .isEqualTo("validation_error")
                .jsonPath("$.message")
                .isNotEmpty()
                .jsonPath("$.requestId")
                .isNotEmpty()
                .jsonPath("$.timestamp")
                .isNotEmpty();
    }

    @Test
    @DisplayName("Returns a structured ApiError for a missing interview")
    void shouldReturnApiErrorForMissingInterview() {
        var interviewId = java.util.UUID.randomUUID();

        restTestClient
                .get()
                .uri("/api/interviews/{interviewId}", interviewId)
                .exchange()
                .expectStatus()
                .isNotFound()
                .expectBody()
                .jsonPath("$.code")
                .isEqualTo("not_found")
                .jsonPath("$.message")
                .isEqualTo("Interview not found: " + interviewId)
                .jsonPath("$.requestId")
                .isNotEmpty()
                .jsonPath("$.timestamp")
                .isNotEmpty();
    }
}

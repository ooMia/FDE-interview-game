package com.fde.jerver.controller;

import com.fde.jerver.test.ControllerTestApplication;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

/**
 * Test Story: HealthController HTTP Endpoint
 *
 * Story ID: 4.4.1
 *
 * User Journey: As a load balancer, I want 200 with status ok, so that the
 * service is
 * marked healthy.
 *
 * Boundary Connections:
 * - Controller → MockMvc: Direct test, no service mock needed
 *
 * Risks: Health endpoint missing, wrong format, 500 on config error
 */
@WebMvcTest(HealthController.class)
@Import(ControllerTestApplication.class)
class HealthControllerTest {

    @Autowired
    private MockMvcTester mvc;

    @Test
    @DisplayName("4.4.1 GET /api/health → 200 + {\"status\":\"ok\"}")
    void shouldReturn200WithStatusOk() {
        mvc.get()
                .uri("/api/health")
                .exchange()
                .assertThat()
                .hasStatusOk()
                .bodyJson()
                .extractingPath("$.status")
                .isEqualTo("ok");
    }
}

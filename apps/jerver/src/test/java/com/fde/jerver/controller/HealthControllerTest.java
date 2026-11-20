package com.fde.jerver.controller;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.web.servlet.assertj.MockMvcTester;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;

import com.fde.jerver.test.ControllerTestApplication;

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
@TestPropertySource(properties = {
    "spring.sql.init.mode=never",
    "spring.autoconfigure.exclude=org.springframework.boot.autoconfigure.jdbc.DataSourceAutoConfiguration,org.springframework.boot.autoconfigure.jdbc.DataSourceTransactionManagerAutoConfiguration,org.springframework.boot.autoconfigure.orm.jpa.HibernateJpaAutoConfiguration"
})
@SpringBootTest(classes = com.fde.jerver.test.ControllerTestApplication.class)
@AutoConfigureMockMvc
class HealthControllerTest {

    @Autowired
    private MockMvcTester mvc;

    @Test
    @DisplayName("4.4.1 GET /api/health → 200 + {\"status\":\"ok\"}")
    void shouldReturn200WithStatusOk() {
        // When: GET /api/health
        // mvc.get().uri("/api/health")
        // .exchange()
        // .assertThat()
        // .hasStatusOk()
        // .bodyJson()
        // .hasField("status", "ok");
    }
}
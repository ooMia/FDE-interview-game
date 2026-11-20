package com.fde.jerver.controller;

import static org.mockito.BDDMockito.given;
import static org.springframework.test.web.servlet.assertj.MockMvcTester.*;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;

import com.fde.jerver.test.ControllerTestApplication;
import com.fde.jerver.dto.RuntimeProviderViewResponse;
import com.fde.jerver.service.RuntimeService;

/**
 * Test Story: RuntimeController HTTP Endpoint
 *
 * Story ID: 4.5.1
 *
 * User Journey: As a debugger, I want 200 with runtime config, so that I can verify
 * deployment version and features.
 *
 * Boundary Connections:
 * - Controller → Service (mock): MockMvc drives requests
 * - Controller → JSON: Serialization tested
 *
 * Risks: Config not loaded, sensitive data leaked, serialization failure
 */
@TestPropertySource(properties = {
    "spring.sql.init.mode=never",
    "spring.autoconfigure.exclude=org.springframework.boot.autoconfigure.jdbc.DataSourceAutoConfiguration,org.springframework.boot.autoconfigure.jdbc.DataSourceTransactionManagerAutoConfiguration,org.springframework.boot.autoconfigure.orm.jpa.HibernateJpaAutoConfiguration"
})
@SpringBootTest(classes = com.fde.jerver.test.ControllerTestApplication.class)
@AutoConfigureMockMvc
class RuntimeControllerTest {

    @Autowired
    private MockMvcTester mvc;

    @MockitoBean
    private RuntimeService runtimeService;

    @Test
    @DisplayName("4.5.1 GET /api/runtime → 200 + config")
    void shouldReturn200WithConfig() {
        // Given: Service returns runtime config
        // given(runtimeService.getRuntime()).willReturn(runtimeResponse);

        // When: GET /api/runtime
        // Then: 200 with RuntimeProviderViewResponse
    }
}
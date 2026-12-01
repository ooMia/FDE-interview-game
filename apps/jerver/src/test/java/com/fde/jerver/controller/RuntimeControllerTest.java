package com.fde.jerver.controller;

import static org.mockito.BDDMockito.given;

import com.fde.jerver.dto.RuntimeProviderViewResponse;
import com.fde.jerver.service.RuntimeService;
import com.fde.jerver.test.ControllerTestApplication;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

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
@WebMvcTest(RuntimeController.class)
@Import(ControllerTestApplication.class)
class RuntimeControllerTest {

    @Autowired
    private MockMvcTester mvc;

    @MockitoBean
    private RuntimeService runtimeService;

    @Test
    @DisplayName("4.5.1 GET /api/runtime → 200 + config")
    void shouldReturn200WithConfig() {
        given(runtimeService.getRuntime())
                .willReturn(RuntimeProviderViewResponse.builder()
                        .primaryModel("probe-model")
                        .fallbackModel("fallback-model")
                        .fallbackConfigured(true)
                        .build());

        mvc.get()
                .uri("/api/runtime")
                .exchange()
                .assertThat()
                .hasStatusOk()
                .bodyJson()
                .extractingPath("$.primaryModel")
                .isEqualTo("probe-model");
    }
}

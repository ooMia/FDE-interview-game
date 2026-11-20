package com.fde.jerver.controller;

import static org.mockito.BDDMockito.given;
import static org.springframework.test.web.servlet.assertj.MockMvcTester.*;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;

import com.fde.jerver.test.ControllerTestApplication;
import com.fde.jerver.dto.ModelDetailResponse;
import com.fde.jerver.dto.ModelListResponse;
import com.fde.jerver.dto.ModelShowRequest;
import com.fde.jerver.service.ModelService;

/**
 * Test Story: ModelController HTTP Endpoints
 *
 * Story IDs: 4.3.1 - 4.3.2
 *
 * User Journeys:
 * - As a model selector, I want 200 with available Ollama models.
 * - As a model inspector, I want 200 with model detail or 404.
 *
 * Boundary Connections:
 * - Controller → Service (mock): MockMvc drives requests
 * - Controller → JSON: Serialization tested
 *
 * Risks: Gateway down not handled, 500 instead of 503, request body validation missing
 */
@TestPropertySource(properties = {
    "spring.sql.init.mode=never",
    "spring.autoconfigure.exclude=org.springframework.boot.autoconfigure.jdbc.DataSourceAutoConfiguration,org.springframework.boot.autoconfigure.jdbc.DataSourceTransactionManagerAutoConfiguration,org.springframework.boot.autoconfigure.orm.jpa.HibernateJpaAutoConfiguration"
})
@SpringBootTest(classes = com.fde.jerver.test.ControllerTestApplication.class)
@AutoConfigureMockMvc
class ModelControllerTest {

    @Autowired
    private MockMvcTester mvc;

    @MockitoBean
    private ModelService modelService;

    @Nested
    @DisplayName("4.3.1 GET /api/models → 200 + list")
    class GetModelsTests {

        @Test
        @DisplayName("Should return 200 with available models")
        void shouldReturn200WithModels() {
            // Given: Service returns model list
            // given(modelService.listModels()).willReturn(modelListResponse);

            // When: GET /api/models
            // Then: 200 with ModelListResponse
        }
    }

    @Nested
    @DisplayName("4.3.2 POST /api/models/show → 200 + detail")
    class ShowModelTests {

        @Test
        @DisplayName("Should return 200 with model detail")
        void shouldReturn200WithDetail() {
            // Given: Service returns detail
            // given(modelService.showModel(any())).willReturn(detail);

            // When: POST /api/models/show with request body
            // Then: 200 with ModelDetailResponse
        }

        @Test
        @DisplayName("Should return 404 when model not found")
        void shouldReturn404WhenNotFound() {
            // Given: Service throws NotFoundException
            // When: POST /api/models/show
            // Then: 404
        }

        @Test
        @DisplayName("Should return 503 when gateway unavailable")
        void shouldReturn503WhenGatewayUnavailable() {
            // Given: Gateway throws exception
            // When: POST /api/models/show
            // Then: 503
        }
    }
}
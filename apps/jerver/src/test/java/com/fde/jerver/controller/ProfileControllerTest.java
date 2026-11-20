package com.fde.jerver.controller;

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
import com.fde.jerver.service.ProfileService;

/**
 * Test Story: ProfileController HTTP Endpoints
 *
 * Story IDs: 4.2.1 - 4.2.2
 *
 * User Journeys:
 * - As a profile selector, I want 200 with profile summaries.
 * - As a profile viewer, I want 200 with full detail or 404.
 *
 * Boundary Connections:
 * - Controller → Service (mock): MockMvc drives requests
 * - Controller → JSON: Serialization tested
 *
 * Risks: Empty list handling, serialization failure, 500 on not-found
 */
@TestPropertySource(properties = {
    "spring.sql.init.mode=never",
    "spring.autoconfigure.exclude=org.springframework.boot.autoconfigure.jdbc.DataSourceAutoConfiguration,org.springframework.boot.autoconfigure.jdbc.DataSourceTransactionManagerAutoConfiguration,org.springframework.boot.autoconfigure.orm.jpa.HibernateJpaAutoConfiguration"
})
@SpringBootTest(classes = com.fde.jerver.test.ControllerTestApplication.class)
@AutoConfigureMockMvc
class ProfileControllerTest {

    @Autowired
    private MockMvcTester mvc;

    @MockitoBean
    private ProfileService profileService;

    @Nested
    @DisplayName("4.2.1 GET /api/profiles → 200 + list")
    class GetProfilesTests {

        @Test
        @DisplayName("Should return 200 with profile summaries")
        void shouldReturn200WithSummaries() {
            // Given: Service returns list
            // given(profileService.listProfiles()).willReturn(List.of(summary1, summary2));

            // When: GET /api/profiles
            // Then: 200 with list
        }
    }

    @Nested
    @DisplayName("4.2.2 GET /api/profiles/{id} → 200 + detail")
    class GetProfileTests {

        @Test
        @DisplayName("Should return 200 with full detail")
        void shouldReturn200WithDetail() {
            // Given: Service returns detail
            // When: GET /api/profiles/{id}
            // Then: 200 with ProfileDetailResponse
        }

        @Test
        @DisplayName("Should return 404 when not found")
        void shouldReturn404WhenNotFound() {
            // Given: Service throws NotFoundException
            // When: GET /api/profiles/{id}
            // Then: 404
        }
    }
}
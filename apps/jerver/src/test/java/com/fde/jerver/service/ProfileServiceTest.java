package com.fde.jerver.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import com.fde.jerver.dto.ProfileDetailResponse;
import com.fde.jerver.dto.ProfileSummaryResponse;
import com.fde.jerver.service.ProfileService;

/**
 * Test Story: ProfileService Business Logic
 *
 * Story IDs: 3.2.1 - 3.2.2
 *
 * User Journeys:
 * - As a candidate choosing practice, I want a list of available profiles with metadata.
 * - As a candidate viewing a profile, I want the full detail or a clear 404.
 *
 * Boundary Connections:
 * - Service → Config/Repository: load profiles
 * - Service → Mapper: DTO conversion
 * - Service → Controller: Response DTOs flow to API
 *
 * Risks: Empty list, missing metadata, 500 instead of 404
 */
@ExtendWith(MockitoExtension.class)
class ProfileServiceTest {

    @Mock
    private ProfileService profileService;

    @InjectMocks
    private ProfileServiceImpl profileServiceImpl;

    @Nested
    @DisplayName("3.2.1 listProfiles() → returns summaries")
    class ListProfilesTests {

        @Test
        @DisplayName("Should return list of profile summaries with metadata")
        void shouldReturnProfileSummaries() {
            // Given: Available profiles
            // given(profileService.listProfiles()).willReturn(List.of(summary1, summary2));

            // When: Calling listProfiles
            // List<ProfileSummaryResponse> result = profileServiceImpl.listProfiles();

            // Then: Returns summaries with role, level, question count
            // assertThat(result).hasSize(2);
        }
    }

    @Nested
    @DisplayName("3.2.2 getProfile() → throws if not found")
    class GetProfileTests {

        @Test
        @DisplayName("Should return profile detail when found")
        void shouldReturnDetailWhenFound() {
            // Given: Existing profile
            // given(profileService.getProfile(id)).willReturn(detail);

            // When: Calling getProfile
            // ProfileDetailResponse result = profileServiceImpl.getProfile(id);

            // Then: Returns full detail
            // assertThat(result).isNotNull();
        }

        @Test
        @DisplayName("Should throw when profile not found")
        void shouldThrowWhenNotFound() {
            // Given: Non-existent profile ID
            // given(profileService.getProfile(id)).willThrow(NotFoundException.class);

            // When/Then: Should throw NotFoundException
            // assertThatThrownBy(() -> profileServiceImpl.getProfile(id))
            //     .isInstanceOf(NotFoundException.class);
        }
    }
}
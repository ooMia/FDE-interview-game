package com.fde.jerver.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.fde.jerver.exception.ProfileCatalogUnavailableException;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

class ProfileServiceTest {

    private final ProfileServiceImpl profileService = new ProfileServiceImpl();

    @Test
    @DisplayName("Returns an empty list while the profile catalog is not implemented")
    void shouldReturnEmptyListUntilCatalogIsImplemented() {
        assertThat(profileService.listProfiles()).isEmpty();
    }

    @Test
    @DisplayName("Reports the unavailable profile catalog when loading a profile")
    void shouldReportCatalogUnavailable() {
        assertThatThrownBy(() -> profileService.getProfile(UUID.randomUUID()))
                .isInstanceOf(ProfileCatalogUnavailableException.class)
                .hasMessage("Profile catalog not yet implemented");
    }
}

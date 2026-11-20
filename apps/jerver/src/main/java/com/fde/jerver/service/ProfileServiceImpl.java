package com.fde.jerver.service;

import java.util.List;
import java.util.UUID;

import org.springframework.stereotype.Service;

import com.fde.jerver.dto.ProfileDetailResponse;
import com.fde.jerver.dto.ProfileSummaryResponse;
import com.fde.jerver.exception.ProfileCatalogUnavailableException;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;

@Slf4j
@Service
@RequiredArgsConstructor
public class ProfileServiceImpl implements ProfileService {

    // TODO: Inject profile catalog loader
    // private final ProfileCatalog profileCatalog;

    @Override
    public List<ProfileSummaryResponse> listProfiles() {
        // TODO: Load from profile catalog
        log.debug("Listing profiles");
        return List.of(); // Placeholder
    }

    @Override
    public ProfileDetailResponse getProfile(UUID profileId) {
        // TODO: Load from profile catalog
        log.debug("Getting profile: {}", profileId);
        throw new ProfileCatalogUnavailableException("Profile catalog not yet implemented");
    }
}
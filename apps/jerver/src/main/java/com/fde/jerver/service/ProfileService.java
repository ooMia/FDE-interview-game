package com.fde.jerver.service;

import java.util.List;
import java.util.UUID;

import com.fde.jerver.dto.ProfileDetailResponse;
import com.fde.jerver.dto.ProfileSummaryResponse;

public interface ProfileService {

    List<ProfileSummaryResponse> listProfiles();

    ProfileDetailResponse getProfile(UUID profileId);
}
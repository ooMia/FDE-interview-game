package com.fde.jerver.service;

import com.fde.jerver.dto.ProfileDetailResponse;
import com.fde.jerver.dto.ProfileSummaryResponse;
import java.util.List;
import java.util.UUID;

public interface ProfileService {

    List<ProfileSummaryResponse> listProfiles();

    ProfileDetailResponse getProfile(UUID profileId);
}

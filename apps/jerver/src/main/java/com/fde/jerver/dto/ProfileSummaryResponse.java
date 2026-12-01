package com.fde.jerver.dto;

import java.util.UUID;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ProfileSummaryResponse {

    private UUID profileId;
    private String profileVersion;
    private String company;
    private String title;
    private String personaRole;
}

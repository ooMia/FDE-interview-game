package com.fde.jerver.dto;

import java.time.OffsetDateTime;
import java.util.UUID;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class InterviewSummaryResponse {

    private UUID interviewId;
    private UUID profileId;
    private String profileVersion;
    private String company;
    private String title;
    private String status; // READY, GENERATING, COMPLETED, INTERRUPTED
    private OffsetDateTime createdAt;
}

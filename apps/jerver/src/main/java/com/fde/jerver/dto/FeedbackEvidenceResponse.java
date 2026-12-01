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
public class FeedbackEvidenceResponse {

    private UUID submissionId;
    private UUID questionId;
    private String quote;
}

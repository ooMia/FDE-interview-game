package com.fde.jerver.dto.interview.snapshot;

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
public class SubmittedAnswerResponse {

    private UUID submissionId;
    private UUID questionId;
    private String text;
    private String inputMode;
    private OffsetDateTime receivedAt;
}
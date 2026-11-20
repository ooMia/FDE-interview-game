package com.fde.jerver.dto;

import java.util.List;
import java.util.UUID;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class AnswerReviewResponse {

    private UUID submissionId;
    private UUID questionId;
    private String opinion;
    private List<FeedbackCriterionResponse> criteria;
    private List<FeedbackEvidenceResponse> evidence;
}
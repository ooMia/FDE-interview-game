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
public class PracticeFeedbackResponse {

    private UUID questionId;
    private UUID submissionId;
    private String observedQuote;
    private String reflection;
    private String observation;
    private String unknowns;
    private String nextAction;
}
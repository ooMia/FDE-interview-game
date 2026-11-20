package com.fde.jerver.dto.interview.snapshot;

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
public class DecisionTraceResponse {

    private UUID questionId;
    private UUID submissionId;
    private String action;
    private String observedQuote;
    private String observation;
    private String unknowns;
    private String reason;
    private List<String> bases;
    private UUID requestId;
}
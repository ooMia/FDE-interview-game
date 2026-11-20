package com.fde.jerver.dto.interview.snapshot;

import java.util.UUID;

import com.fde.jerver.dto.GenerationMetricsResponse;
import com.fde.jerver.dto.ProviderExecutionResponse;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class GenerationTraceResponse {

    private UUID requestId;
    private String outcome;
    private ProviderExecutionResponse execution;
    private GenerationMetricsResponse metrics;
    private Integer inputCharacters;
    private String contextPolicy;
}
package com.fde.jerver.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class GenerationMetricsResponse {

    private Long totalDuration;
    private Long loadDuration;
    private Long promptEvalCount;
    private Long promptEvalDuration;
    private Long evalCount;
    private Long evalDuration;
}

package com.fde.jerver.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ProviderExecutionResponse {

    private String provider;
    private String model;
    private Long latencyMs;
    private Long promptTokens;
    private Long completionTokens;
}

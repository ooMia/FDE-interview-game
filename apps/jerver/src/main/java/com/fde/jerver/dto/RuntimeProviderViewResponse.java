package com.fde.jerver.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class RuntimeProviderViewResponse {

    @Builder.Default
    private String primaryProvider = "ollama";

    private String primaryModel;

    @Builder.Default
    private String fallbackProvider = "groq";

    private String fallbackModel;
    private Boolean fallbackConfigured;

    @Builder.Default
    private String policy = "ollama-first-groq-fallback";

    @Builder.Default
    private Integer maxDurationSeconds = 900;
}

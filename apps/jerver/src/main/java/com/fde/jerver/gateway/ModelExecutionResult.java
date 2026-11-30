package com.fde.jerver.gateway;

import com.fde.jerver.dto.GenerationMetricsResponse;
import java.util.Map;
import java.util.UUID;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ModelExecutionResult {

    private UUID requestId;
    private Map<String, Object> value; // validated JSON output
    private String content; // raw assistant content
    private String thinking; // thinking content if exposeThinking=true
    private Map<String, Object> rawResponse; // deep copy of Ollama response
    private GenerationMetricsResponse metrics;
}

package com.fde.jerver.gateway;

import com.fde.jerver.dto.ModelConfigRequest;
import java.util.List;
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
public class ModelExecutionRequest {

    private UUID requestId;
    private String model;
    private List<ChatMessage> messages;
    private ModelConfigRequest options;
    private Map<String, Object> format; // JSON Schema for structured output
    private Boolean think;
    private Boolean exposeThinking;
    private String keepAlive;
}

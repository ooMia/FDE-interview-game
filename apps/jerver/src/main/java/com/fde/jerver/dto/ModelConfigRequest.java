package com.fde.jerver.dto;

import jakarta.validation.constraints.NotBlank;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ModelConfigRequest {

    @NotBlank(message = "Model name is required")
    private String model;

    private Double temperature;

    private Integer maxTokens;

    private Double topP;

    private Integer seed;
}

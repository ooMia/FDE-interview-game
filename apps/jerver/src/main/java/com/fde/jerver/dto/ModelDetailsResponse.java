package com.fde.jerver.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ModelDetailsResponse {

    private String format;
    private String family;
    private String parameterSize;
    private String quantizationLevel;
}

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
public class ReflectionItemResponse {

    private String text;
    private UUID submissionId;
    private Boolean wasKnown;
    private Boolean useful;
}

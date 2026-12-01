package com.fde.jerver.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class FeedbackCriterionResponse {

    private String criterion;
    private String rating;
    private String rationale;
}

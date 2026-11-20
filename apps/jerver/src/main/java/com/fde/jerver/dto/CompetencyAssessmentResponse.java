package com.fde.jerver.dto;

import java.util.List;
import java.util.UUID;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class CompetencyAssessmentResponse {

    private UUID competencyId;
    private Integer level;
    private List<AssessmentEvidenceResponse> evidence;
}
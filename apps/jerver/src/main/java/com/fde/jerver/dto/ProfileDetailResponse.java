package com.fde.jerver.dto;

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
public class ProfileDetailResponse {

    private UUID profileId;
    private String profileVersion;
    private JobResponse job;
    private PersonaResponse persona;
    private List<CompetencyResponse> competencies;
    private List<ScoringAnchorResponse> scoringAnchors;
    private Map<String, Object> metadata;

    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class JobResponse {
        private String company;
        private String title;
        private String level;
        private String description;
        private List<String> requiredSkills;
        private List<String> preferredSkills;
    }

    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class PersonaResponse {
        private UUID personaId;
        private String role;
        private Boolean fictional;
        private String objective;
        private List<String> tone;
        private List<String> questioningStyle;
        private List<String> competencyPriority;
        private String clarificationStyle;
    }

    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class CompetencyResponse {
        private UUID competencyId;
        private String name;
        private String description;
        private Integer weight;
    }

    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class ScoringAnchorResponse {
        private UUID anchorId;
        private UUID competencyId;
        private Integer level; // 0-4
        private String description;
        private List<String> positiveSignals;
        private List<String> negativeSignals;
    }
}

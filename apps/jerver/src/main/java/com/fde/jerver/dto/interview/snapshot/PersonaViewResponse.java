package com.fde.jerver.dto.interview.snapshot;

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
public class PersonaViewResponse {

    private UUID personaId;
    private String role;
    private Boolean fictional;
    private String objective;
    private List<String> tone;
    private List<String> questioningStyle;
    private List<String> competencyPriority;
    private String clarificationStyle;
}
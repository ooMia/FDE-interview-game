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
public class QuestionResponse {

    private UUID questionId;
    private UUID bundleId;
    private String kind;
    private String text;
    private String intent;
    private List<String> bases;
}
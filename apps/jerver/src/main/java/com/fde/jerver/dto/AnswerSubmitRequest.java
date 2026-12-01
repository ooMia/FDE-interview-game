package com.fde.jerver.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import java.util.UUID;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class AnswerSubmitRequest {

    @NotNull(message = "Submission ID is required")
    private UUID submissionId;

    @NotNull(message = "Question ID is required")
    private UUID questionId;

    @NotBlank(message = "Answer text is required")
    private String text;

    @NotBlank(message = "Input mode is required")
    private String inputMode; // "manual" or "external_transcription"
}

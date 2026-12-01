package com.fde.jerver.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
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
public class ReflectionSubmitRequest {

    @NotNull(message = "Items list is required")
    @Size(max = 20, message = "Maximum 20 reflection items allowed")
    @Valid
    @Builder.Default
    private List<ReflectionItemRequest> items = List.of();

    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class ReflectionItemRequest {

        @NotBlank(message = "Reflection text is required")
        private String text;

        @NotNull(message = "Submission ID is required")
        private UUID submissionId;

        @NotNull(message = "Was known flag is required")
        private Boolean wasKnown;

        @NotNull(message = "Useful flag is required")
        private Boolean useful;
    }
}

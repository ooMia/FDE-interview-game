package com.fde.jerver.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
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
public class InterviewCreateRequest {

    @NotNull(message = "Profile ID is required")
    private UUID profileId;

    @Size(max = 10000, message = "Materials text too long")
    @Builder.Default
    private String materialsText = "";

    @NotNull(message = "Model config is required")
    private ModelConfigRequest config;

    @NotBlank(message = "Context policy is required")
    @Pattern(regexp = "^(full|source_refs_v1)$", message = "Invalid context policy")
    @Builder.Default
    private String contextPolicy = "full";

    @NotBlank(message = "Supervisor style is required")
    @Pattern(regexp = "^(balanced|coach|challenger)$", message = "Invalid supervisor style")
    @Builder.Default
    private String supervisorStyle = "balanced";

    private UUID creationId;

    @Min(value = 1, message = "Max regular questions must be at least 1")
    @Max(value = 3, message = "Max regular questions cannot exceed 3")
    @Builder.Default
    private Integer maxRegular = 3;

    @Min(value = 0, message = "Max followups cannot be negative")
    @Max(value = 2, message = "Max followups cannot exceed 2")
    @Builder.Default
    private Integer maxFollowups = 2;

    @Min(value = 60, message = "Duration must be at least 60 seconds")
    @Max(value = 900, message = "Duration cannot exceed 900 seconds")
    @Builder.Default
    private Integer durationSeconds = 900;

    @Size(max = 3, message = "Maximum 3 pre-reflections allowed")
    @Builder.Default
    private List<UUID> preReflections = List.of();
}

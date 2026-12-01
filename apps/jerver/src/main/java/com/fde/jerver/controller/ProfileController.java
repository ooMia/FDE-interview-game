package com.fde.jerver.controller;

import com.fde.jerver.dto.ProfileDetailResponse;
import com.fde.jerver.dto.ProfileSummaryResponse;
import com.fde.jerver.exception.ApiError;
import com.fde.jerver.service.ProfileService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.Schema;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import io.swagger.v3.oas.annotations.responses.ApiResponses;
import io.swagger.v3.oas.annotations.tags.Tag;
import java.util.List;
import java.util.UUID;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@Slf4j
@RestController
@RequestMapping("/api/profiles")
@RequiredArgsConstructor
@Tag(name = "Profiles", description = "Job profile management")
public class ProfileController {

    private final ProfileService profileService;

    @Operation(summary = "List all profiles")
    @ApiResponses({
        @ApiResponse(responseCode = "200", description = "List of profiles"),
        @ApiResponse(
                responseCode = "503",
                description = "Profile catalog unavailable",
                content = @Content(schema = @Schema(implementation = ApiError.class)))
    })
    @GetMapping
    public ResponseEntity<List<ProfileSummaryResponse>> listProfiles() {
        log.debug("Listing profiles");
        return ResponseEntity.ok(profileService.listProfiles());
    }

    @Operation(summary = "Get profile by ID")
    @ApiResponses({
        @ApiResponse(responseCode = "200", description = "Profile detail"),
        @ApiResponse(
                responseCode = "404",
                description = "Profile not found",
                content = @Content(schema = @Schema(implementation = ApiError.class))),
        @ApiResponse(
                responseCode = "503",
                description = "Profile catalog unavailable",
                content = @Content(schema = @Schema(implementation = ApiError.class)))
    })
    @GetMapping("/{profileId}")
    public ResponseEntity<ProfileDetailResponse> getProfile(@PathVariable UUID profileId) {
        log.debug("Getting profile: {}", profileId);
        return ResponseEntity.ok(profileService.getProfile(profileId));
    }
}

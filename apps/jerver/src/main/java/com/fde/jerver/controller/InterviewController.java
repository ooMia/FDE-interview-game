package com.fde.jerver.controller;

import com.fde.jerver.dto.AnswerSubmitRequest;
import com.fde.jerver.dto.InterviewCreateRequest;
import com.fde.jerver.dto.InterviewResultResponse;
import com.fde.jerver.dto.InterviewSummaryResponse;
import com.fde.jerver.dto.ReflectionSubmitRequest;
import com.fde.jerver.dto.ResumeRequest;
import com.fde.jerver.dto.interview.snapshot.InterviewSnapshotResponse;
import com.fde.jerver.exception.ApiError;
import com.fde.jerver.service.InterviewService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.Schema;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import io.swagger.v3.oas.annotations.responses.ApiResponses;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@Slf4j
@RestController
@RequestMapping("/api/interviews")
@RequiredArgsConstructor
@Tag(name = "Interviews", description = "Interview session management")
public class InterviewController {

    private final InterviewService interviewService;

    @Operation(summary = "List all interviews")
    @ApiResponses({
        @ApiResponse(responseCode = "200", description = "List of interviews"),
        @ApiResponse(
                responseCode = "500",
                description = "Internal server error",
                content = @Content(schema = @Schema(implementation = ApiError.class)))
    })
    @GetMapping
    public ResponseEntity<List<InterviewSummaryResponse>> listInterviews() {
        log.debug("Listing interviews");
        return ResponseEntity.ok(interviewService.listInterviews());
    }

    @Operation(summary = "Create a new interview")
    @ApiResponses({
        @ApiResponse(responseCode = "202", description = "Interview created"),
        @ApiResponse(
                responseCode = "400",
                description = "Invalid request",
                content = @Content(schema = @Schema(implementation = ApiError.class))),
        @ApiResponse(
                responseCode = "404",
                description = "Profile not found",
                content = @Content(schema = @Schema(implementation = ApiError.class))),
        @ApiResponse(
                responseCode = "409",
                description = "Conflict",
                content = @Content(schema = @Schema(implementation = ApiError.class)))
    })
    @PostMapping
    public ResponseEntity<InterviewSnapshotResponse> createInterview(
            @Valid @RequestBody InterviewCreateRequest request) {
        log.debug("Creating interview for profile: {}", request.getProfileId());
        InterviewSnapshotResponse response = interviewService.createInterview(request);
        return ResponseEntity.status(HttpStatus.ACCEPTED).body(response);
    }

    @Operation(summary = "Get interview by ID")
    @ApiResponses({
        @ApiResponse(responseCode = "200", description = "Interview snapshot"),
        @ApiResponse(
                responseCode = "404",
                description = "Interview not found",
                content = @Content(schema = @Schema(implementation = ApiError.class)))
    })
    @GetMapping("/{interviewId}")
    public ResponseEntity<InterviewSnapshotResponse> getInterview(@PathVariable UUID interviewId) {
        log.debug("Getting interview: {}", interviewId);
        return ResponseEntity.ok(interviewService.getInterview(interviewId));
    }

    @Operation(summary = "Submit an answer")
    @ApiResponses({
        @ApiResponse(responseCode = "202", description = "Answer submitted"),
        @ApiResponse(
                responseCode = "400",
                description = "Invalid request",
                content = @Content(schema = @Schema(implementation = ApiError.class))),
        @ApiResponse(
                responseCode = "404",
                description = "Interview not found",
                content = @Content(schema = @Schema(implementation = ApiError.class))),
        @ApiResponse(
                responseCode = "409",
                description = "Conflict - answer already submitted or invalid state",
                content = @Content(schema = @Schema(implementation = ApiError.class)))
    })
    @PostMapping("/{interviewId}/answers")
    public ResponseEntity<InterviewSnapshotResponse> submitAnswer(
            @PathVariable UUID interviewId, @Valid @RequestBody AnswerSubmitRequest request) {
        log.debug("Submitting answer for interview: {}", interviewId);
        InterviewSnapshotResponse response = interviewService.submitAnswer(interviewId, request);
        return ResponseEntity.status(HttpStatus.ACCEPTED).body(response);
    }

    @Operation(summary = "Resume an interrupted interview")
    @ApiResponses({
        @ApiResponse(responseCode = "202", description = "Interview resumed"),
        @ApiResponse(responseCode = "400", description = "Invalid request"),
        @ApiResponse(responseCode = "404", description = "Interview not found"),
        @ApiResponse(responseCode = "409", description = "Conflict")
    })
    @PostMapping("/{interviewId}/resume")
    public ResponseEntity<InterviewSnapshotResponse> resume(
            @PathVariable UUID interviewId, @Valid @RequestBody ResumeRequest request) {
        log.debug("Resuming interview: {}", interviewId);
        InterviewSnapshotResponse response = interviewService.resumeInterview(interviewId, request);
        return ResponseEntity.status(HttpStatus.ACCEPTED).body(response);
    }

    @Operation(summary = "Retry a failed question")
    @ApiResponses({
        @ApiResponse(responseCode = "202", description = "Retry initiated"),
        @ApiResponse(responseCode = "404", description = "Interview not found"),
        @ApiResponse(responseCode = "409", description = "Conflict")
    })
    @PostMapping("/{interviewId}/retry")
    public ResponseEntity<InterviewSnapshotResponse> retry(@PathVariable UUID interviewId) {
        log.debug("Retrying interview: {}", interviewId);
        InterviewSnapshotResponse response = interviewService.retryInterview(interviewId);
        return ResponseEntity.status(HttpStatus.ACCEPTED).body(response);
    }

    @Operation(summary = "Interrupt an interview")
    @ApiResponses({
        @ApiResponse(responseCode = "200", description = "Interview interrupted"),
        @ApiResponse(responseCode = "404", description = "Interview not found")
    })
    @PostMapping("/{interviewId}/interrupt")
    public ResponseEntity<InterviewSnapshotResponse> interrupt(@PathVariable UUID interviewId) {
        log.debug("Interrupting interview: {}", interviewId);
        InterviewSnapshotResponse response = interviewService.interruptInterview(interviewId);
        return ResponseEntity.ok(response);
    }

    @Operation(summary = "Get interview result")
    @ApiResponses({
        @ApiResponse(responseCode = "200", description = "Interview result"),
        @ApiResponse(responseCode = "404", description = "Interview not found")
    })
    @GetMapping("/{interviewId}/result")
    public ResponseEntity<InterviewResultResponse> getResult(@PathVariable UUID interviewId) {
        log.debug("Getting result for interview: {}", interviewId);
        return ResponseEntity.ok(interviewService.getResult(interviewId));
    }

    @Operation(summary = "Submit reflections")
    @ApiResponses({
        @ApiResponse(responseCode = "200", description = "Reflections submitted"),
        @ApiResponse(responseCode = "400", description = "Invalid request"),
        @ApiResponse(responseCode = "404", description = "Interview not found")
    })
    @PostMapping("/{interviewId}/reflections")
    public ResponseEntity<InterviewResultResponse> submitReflections(
            @PathVariable UUID interviewId, @Valid @RequestBody ReflectionSubmitRequest request) {
        log.debug("Submitting reflections for interview: {}", interviewId);
        return ResponseEntity.ok(interviewService.submitReflections(interviewId, request));
    }

    @Operation(summary = "Generate final feedback")
    @ApiResponses({
        @ApiResponse(responseCode = "202", description = "Feedback generation started"),
        @ApiResponse(responseCode = "404", description = "Interview not found")
    })
    @PostMapping("/{interviewId}/feedback")
    public ResponseEntity<InterviewResultResponse> generateFeedback(@PathVariable UUID interviewId) {
        log.debug("Generating feedback for interview: {}", interviewId);
        InterviewResultResponse response = interviewService.generateFeedback(interviewId);
        return ResponseEntity.status(HttpStatus.ACCEPTED).body(response);
    }

    @Operation(summary = "Delete an interview")
    @ApiResponses({
        @ApiResponse(responseCode = "200", description = "Interview deleted"),
        @ApiResponse(responseCode = "404", description = "Interview not found")
    })
    @PostMapping("/{interviewId}/delete")
    public ResponseEntity<DeleteResponse> delete(@PathVariable UUID interviewId) {
        log.debug("Deleting interview: {}", interviewId);
        interviewService.deleteInterview(interviewId);
        return ResponseEntity.ok(new DeleteResponse(true));
    }

    @Operation(summary = "Export interview data")
    @ApiResponses({
        @ApiResponse(responseCode = "200", description = "Interview exported"),
        @ApiResponse(responseCode = "404", description = "Interview not found")
    })
    @GetMapping("/{interviewId}/export")
    public ResponseEntity<InterviewSnapshotResponse> export(@PathVariable UUID interviewId) {
        log.debug("Exporting interview: {}", interviewId);
        return ResponseEntity.ok(interviewService.exportInterview(interviewId));
    }

    public record DeleteResponse(boolean deleted) {}
}

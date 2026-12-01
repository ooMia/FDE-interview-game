package com.fde.jerver.controller;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.BDDMockito.willThrow;

import com.fde.jerver.dto.AnswerSubmitRequest;
import com.fde.jerver.dto.InterviewCreateRequest;
import com.fde.jerver.dto.InterviewResultResponse;
import com.fde.jerver.dto.InterviewSummaryResponse;
import com.fde.jerver.dto.ModelConfigRequest;
import com.fde.jerver.dto.ReflectionSubmitRequest;
import com.fde.jerver.dto.ResumeRequest;
import com.fde.jerver.dto.interview.snapshot.InterviewSnapshotResponse;
import com.fde.jerver.dto.interview.snapshot.PersonaViewResponse;
import com.fde.jerver.dto.interview.snapshot.SessionConfigViewResponse;
import com.fde.jerver.exception.InterviewOperationException;
import com.fde.jerver.service.InterviewService;
import java.time.OffsetDateTime;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

/**
 * Test Story: InterviewController HTTP Endpoints
 *
 * Story IDs: 4.1.1 - 4.1.12
 *
 * User Journeys:
 * - As a dashboard, I want paginated interview list with 200 OK.
 * - As a candidate starting practice, I want 202 Accepted with initial
 * snapshot.
 * - As a client resuming, I want 200 with full snapshot or 404.
 * - As a candidate answering, I want 202 with updated snapshot.
 * - As a candidate resuming/retrying/interrupting, I want correct status codes.
 * - As a candidate reviewing, I want 200 with complete result.
 * - As a candidate reflecting/requesting feedback/deleting/exporting, I want
 * correct responses.
 *
 * Boundary Connections:
 * - Controller → Service (mock): MockMvc drives requests
 * - Controller → JSON: Serialization/deserialization tested
 * - Controller → GlobalExceptionHandler: Error mapping verified
 *
 * Risks: Wrong status codes, missing fields, validation not triggered,
 * serialization failures
 */
@TestPropertySource(
        properties = {
            "spring.sql.init.mode=never",
            "spring.autoconfigure.exclude=org.springframework.boot.autoconfigure.jdbc.DataSourceAutoConfiguration,org.springframework.boot.autoconfigure.jdbc.DataSourceTransactionManagerAutoConfiguration,org.springframework.boot.autoconfigure.orm.jpa.HibernateJpaAutoConfiguration"
        })
@WebMvcTest(InterviewController.class)
@Import(com.fde.jerver.test.ControllerTestApplication.class)
class InterviewControllerTest {

    @Autowired
    private MockMvcTester mvc;

    @MockitoBean
    private InterviewService interviewService;

    // ===== Test Data Builders =====

    private InterviewCreateRequest buildCreateRequest(UUID profileId) {
        return InterviewCreateRequest.builder()
                .profileId(profileId)
                .materialsText("Test materials")
                .config(ModelConfigRequest.builder().model("test-model").build())
                .contextPolicy("full")
                .supervisorStyle("balanced")
                .maxRegular(3)
                .maxFollowups(2)
                .durationSeconds(900)
                .build();
    }

    private AnswerSubmitRequest buildAnswerRequest(UUID submissionId, UUID questionId) {
        return AnswerSubmitRequest.builder()
                .submissionId(submissionId)
                .questionId(questionId)
                .text("Test answer")
                .inputMode("manual")
                .build();
    }

    private ResumeRequest buildResumeRequest(UUID requestId) {
        return ResumeRequest.builder().requestId(requestId).build();
    }

    private ReflectionSubmitRequest buildReflectionRequest(UUID submissionId) {
        return ReflectionSubmitRequest.builder()
                .items(List.of(ReflectionSubmitRequest.ReflectionItemRequest.builder()
                        .text("Test reflection")
                        .submissionId(submissionId)
                        .wasKnown(true)
                        .useful(true)
                        .build()))
                .build();
    }

    private InterviewSummaryResponse buildSummaryResponse(UUID interviewId, UUID profileId, String status) {
        return InterviewSummaryResponse.builder()
                .interviewId(interviewId)
                .profileId(profileId)
                .status(status)
                .build();
    }

    private InterviewSnapshotResponse buildSnapshotResponse(UUID interviewId, UUID profileId, String status) {
        return InterviewSnapshotResponse.builder()
                .interviewId(interviewId)
                .profileId(profileId)
                .profileVersion("1.0.0")
                .status(status)
                .persona(PersonaViewResponse.builder().build())
                .sessionConfig(SessionConfigViewResponse.builder().build())
                .regularQuestionCount(0)
                .submittedAnswers(List.of())
                .serverTime(OffsetDateTime.now())
                .questions(List.of())
                .build();
    }

    private InterviewResultResponse buildResultResponse(UUID interviewId) {
        return InterviewResultResponse.builder()
                .interviewId(interviewId)
                .outcome("COMPLETED")
                .questions(List.of())
                .submittedAnswers(List.of())
                .reflections(List.of())
                .reflectionSubmitted(false)
                .build();
    }

    // ===== 4.1.1 GET /api/interviews → 200 + list =====

    @Nested
    @DisplayName("4.1.1 GET /api/interviews → 200 + list")
    class GetInterviewsTests {

        @Test
        @DisplayName("Should return 200 with paginated interview list")
        void shouldReturn200WithList() {
            // Given
            UUID profileId = UUID.randomUUID();
            UUID interviewId1 = UUID.randomUUID();
            UUID interviewId2 = UUID.randomUUID();
            List<InterviewSummaryResponse> summaries = List.of(
                    buildSummaryResponse(interviewId1, profileId, "READY"),
                    buildSummaryResponse(interviewId2, profileId, "COMPLETED"));

            given(interviewService.listInterviews()).willReturn(summaries);

            // When & Then
            mvc.get()
                    .uri("/api/interviews")
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatusOk()
                    .bodyJson()
                    .hasPath("[0].interviewId")
                    .hasPath("[1].interviewId");
        }

        @Test
        @DisplayName("Should return empty list when no interviews exist")
        void shouldReturnEmptyList() {
            // Given
            given(interviewService.listInterviews()).willReturn(List.of());

            // When & Then
            mvc.get()
                    .uri("/api/interviews")
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatusOk()
                    .bodyJson()
                    .isEqualTo("[]");
        }
    }

    // ===== 4.1.2 POST /api/interviews → 202 + snapshot =====

    @Nested
    @DisplayName("4.1.2 POST /api/interviews → 202 + snapshot")
    class CreateInterviewTests {

        @Test
        @DisplayName("Should return 202 Accepted with initial snapshot")
        void shouldReturn202WithSnapshot() {
            // Given
            UUID profileId = UUID.randomUUID();
            UUID interviewId = UUID.randomUUID();
            InterviewSnapshotResponse response = buildSnapshotResponse(interviewId, profileId, "READY");

            given(interviewService.createInterview(any(InterviewCreateRequest.class)))
                    .willReturn(response);

            // When & Then
            mvc.post()
                    .uri("/api/interviews")
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("""
                            {
                                "profileId": "%s",
                                "materialsText": "Test materials",
                                "config": {"model": "test-model"},
                                "contextPolicy": "full",
                                "supervisorStyle": "balanced",
                                "maxRegular": 3,
                                "maxFollowups": 2,
                                "durationSeconds": 900
                            }
                            """.formatted(profileId))
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.ACCEPTED)
                    .bodyJson()
                    .hasPath("$.interviewId")
                    .hasPath("$.status");
        }

        @Test
        @DisplayName("Should return 400 for invalid request")
        void shouldReturn400ForInvalidRequest() {
            // Given: Invalid request body (missing required fields)
            // When & Then
            mvc.post()
                    .uri("/api/interviews")
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("{}")
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.BAD_REQUEST)
                    .bodyJson()
                    .extractingPath("$.code")
                    .isEqualTo("validation_error");
        }
    }

    // ===== 4.1.3 GET /api/interviews/{id} → 200 + snapshot =====

    @Nested
    @DisplayName("4.1.3 GET /api/interviews/{id} → 200 + snapshot")
    class GetInterviewTests {

        @Test
        @DisplayName("Should return 200 with full snapshot")
        void shouldReturn200WithSnapshot() {
            // Given
            UUID interviewId = UUID.randomUUID();
            UUID profileId = UUID.randomUUID();
            InterviewSnapshotResponse response = buildSnapshotResponse(interviewId, profileId, "READY");

            given(interviewService.getInterview(interviewId)).willReturn(response);

            // When & Then
            mvc.get()
                    .uri("/api/interviews/{id}", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatusOk()
                    .bodyJson()
                    .hasPath("$.interviewId")
                    .hasPath("$.status");
        }

        @Test
        @DisplayName("Should return 404 when not found")
        void shouldReturn404WhenNotFound() {
            // Given
            UUID interviewId = UUID.randomUUID();
            UUID requestId = UUID.randomUUID();
            given(interviewService.getInterview(interviewId))
                    .willThrow(InterviewOperationException.notFound("Interview not found: " + interviewId));

            // When & Then
            mvc.get()
                    .uri("/api/interviews/{id}", interviewId)
                    .header("X-Request-ID", requestId.toString())
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.NOT_FOUND)
                    .bodyJson()
                    .extractingPath("$.requestId")
                    .isEqualTo(requestId.toString());
        }
    }

    // ===== 4.1.4 POST /api/interviews/{id}/answers → 202 + snapshot =====

    @Nested
    @DisplayName("4.1.4 POST /api/interviews/{id}/answers → 202 + snapshot")
    class SubmitAnswerTests {

        @Test
        @DisplayName("Should return 202 with updated snapshot")
        void shouldReturn202WithSnapshot() {
            // Given
            UUID interviewId = UUID.randomUUID();
            UUID questionId = UUID.randomUUID();
            UUID submissionId = UUID.randomUUID();
            UUID profileId = UUID.randomUUID();

            AnswerSubmitRequest request = buildAnswerRequest(submissionId, questionId);
            InterviewSnapshotResponse response = buildSnapshotResponse(interviewId, profileId, "GENERATING");

            given(interviewService.submitAnswer(interviewId, request)).willReturn(response);

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/answers", interviewId)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("""
                            {
                                "submissionId": "%s",
                                "questionId": "%s",
                                "text": "Test answer",
                                "inputMode": "manual"
                            }
                            """.formatted(submissionId, questionId))
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.ACCEPTED)
                    .bodyJson()
                    .hasPath("$.interviewId")
                    .hasPath("$.status");
        }

        @Test
        @DisplayName("Should return 400 for validation errors")
        void shouldReturn400ForValidation() {
            // Given: Invalid answer request (empty text)
            UUID interviewId = UUID.randomUUID();

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/answers", interviewId)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("""
                            {
                                "submissionId": "%s",
                                "questionId": "%s",
                                "text": "",
                                "inputMode": "manual"
                            }
                            """.formatted(UUID.randomUUID(), UUID.randomUUID()))
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.BAD_REQUEST);
        }

        @Test
        @DisplayName("Should return 404 for non-existent interview")
        void shouldReturn404ForNonExistent() {
            // Given
            UUID interviewId = UUID.randomUUID();
            UUID questionId = UUID.randomUUID();
            UUID submissionId = UUID.randomUUID();

            given(interviewService.submitAnswer(interviewId, buildAnswerRequest(submissionId, questionId)))
                    .willThrow(InterviewOperationException.notFound("Interview not found: " + interviewId));

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/answers", interviewId)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("""
                            {
                                "submissionId": "%s",
                                "questionId": "%s",
                                "text": "Test answer",
                                "inputMode": "manual"
                            }
                            """.formatted(submissionId, questionId))
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.NOT_FOUND)
                    .bodyJson()
                    .extractingPath("$.code")
                    .isEqualTo("not_found");
        }

        @Test
        @DisplayName("Should return 409 for duplicate submission")
        void shouldReturn409ForDuplicate() {
            // Given
            UUID interviewId = UUID.randomUUID();
            UUID questionId = UUID.randomUUID();
            UUID submissionId = UUID.randomUUID();

            given(interviewService.submitAnswer(interviewId, buildAnswerRequest(submissionId, questionId)))
                    .willThrow(InterviewOperationException.conflict("Answer already submitted: " + submissionId));

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/answers", interviewId)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("""
                            {
                                "submissionId": "%s",
                                "questionId": "%s",
                                "text": "Test answer",
                                "inputMode": "manual"
                            }
                            """.formatted(submissionId, questionId))
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.CONFLICT)
                    .bodyJson()
                    .extractingPath("$.code")
                    .isEqualTo("conflict");
        }
    }

    // ===== 4.1.5 POST /api/interviews/{id}/resume → 202 + snapshot =====

    @Nested
    @DisplayName("4.1.5 POST /api/interviews/{id}/resume → 202 + snapshot")
    class ResumeInterviewTests {

        @Test
        @DisplayName("Should return 202 with next question")
        void shouldReturn202WithNextQuestion() {
            // Given
            UUID interviewId = UUID.randomUUID();
            UUID requestId = UUID.randomUUID();
            UUID profileId = UUID.randomUUID();

            ResumeRequest request = buildResumeRequest(requestId);
            InterviewSnapshotResponse response = buildSnapshotResponse(interviewId, profileId, "GENERATING");

            given(interviewService.resumeInterview(interviewId, request)).willReturn(response);

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/resume", interviewId)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("""
                            {
                                "requestId": "%s"
                            }
                            """.formatted(requestId))
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.ACCEPTED)
                    .bodyJson()
                    .hasPath("$.interviewId")
                    .hasPath("$.status");
        }

        @Test
        @DisplayName("Should return 409 when interview not in INTERRUPTED state")
        void shouldReturn409WhenNotInterrupted() {
            // Given
            UUID interviewId = UUID.randomUUID();
            UUID requestId = UUID.randomUUID();

            given(interviewService.resumeInterview(interviewId, buildResumeRequest(requestId)))
                    .willThrow(InterviewOperationException.conflict(
                            "Can only resume INTERRUPTED interview, current: READY"));

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/resume", interviewId)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("""
                            {
                                "requestId": "%s"
                            }
                            """.formatted(requestId))
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.CONFLICT);
        }
    }

    // ===== 4.1.6 POST /api/interviews/{id}/retry → 202 + snapshot =====

    @Nested
    @DisplayName("4.1.6 POST /api/interviews/{id}/retry → 202 + snapshot")
    class RetryInterviewTests {

        @Test
        @DisplayName("Should return 202 with regenerated question")
        void shouldReturn202WithRegeneratedQuestion() {
            // Given
            UUID interviewId = UUID.randomUUID();
            UUID profileId = UUID.randomUUID();
            InterviewSnapshotResponse response = buildSnapshotResponse(interviewId, profileId, "GENERATING");

            given(interviewService.retryInterview(interviewId)).willReturn(response);

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/retry", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.ACCEPTED)
                    .bodyJson()
                    .hasPath("$.interviewId")
                    .hasPath("$.status");
        }

        @Test
        @DisplayName("Should return 409 when interview not in GENERATING state")
        void shouldReturn409WhenNotGenerating() {
            // Given
            UUID interviewId = UUID.randomUUID();
            given(interviewService.retryInterview(interviewId))
                    .willThrow(InterviewOperationException.conflict(
                            "Can only retry GENERATING interview, current: READY"));

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/retry", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.CONFLICT);
        }
    }

    // ===== 4.1.7 POST /api/interviews/{id}/interrupt → 200 + snapshot =====

    @Nested
    @DisplayName("4.1.7 POST /api/interviews/{id}/interrupt → 200 + snapshot")
    class InterruptInterviewTests {

        @Test
        @DisplayName("Should return 200 with interrupted snapshot")
        void shouldReturn200WithInterruptedSnapshot() {
            // Given
            UUID interviewId = UUID.randomUUID();
            UUID profileId = UUID.randomUUID();
            InterviewSnapshotResponse response = buildSnapshotResponse(interviewId, profileId, "INTERRUPTED");

            given(interviewService.interruptInterview(interviewId)).willReturn(response);

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/interrupt", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatusOk()
                    .bodyJson()
                    .hasPath("$.interviewId")
                    .hasPath("$.status");
        }

        @Test
        @DisplayName("Should return 404 when interview not found")
        void shouldReturn404WhenNotFound() {
            // Given
            UUID interviewId = UUID.randomUUID();
            given(interviewService.interruptInterview(interviewId))
                    .willThrow(InterviewOperationException.notFound("Interview not found: " + interviewId));

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/interrupt", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.NOT_FOUND);
        }
    }

    // ===== 4.1.8 GET /api/interviews/{id}/result → 200 + result =====

    @Nested
    @DisplayName("4.1.8 GET /api/interviews/{id}/result → 200 + result")
    class GetResultTests {

        @Test
        @DisplayName("Should return 200 with complete result")
        void shouldReturn200WithCompleteResult() {
            // Given
            UUID interviewId = UUID.randomUUID();
            InterviewResultResponse response = buildResultResponse(interviewId);

            given(interviewService.getResult(interviewId)).willReturn(response);

            // When & Then
            mvc.get()
                    .uri("/api/interviews/{id}/result", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatusOk()
                    .bodyJson()
                    .hasPath("$.interviewId")
                    .hasPath("$.outcome");
        }

        @Test
        @DisplayName("Should return 404 when interview not found")
        void shouldReturn404WhenNotFound() {
            // Given
            UUID interviewId = UUID.randomUUID();
            given(interviewService.getResult(interviewId))
                    .willThrow(InterviewOperationException.notFound("Interview not found: " + interviewId));

            // When & Then
            mvc.get()
                    .uri("/api/interviews/{id}/result", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.NOT_FOUND);
        }
    }

    // ===== 4.1.9 POST /api/interviews/{id}/reflections → 200 + result =====

    @Nested
    @DisplayName("4.1.9 POST /api/interviews/{id}/reflections → 200 + result")
    class SubmitReflectionsTests {

        @Test
        @DisplayName("Should return 200 with updated result including reflections")
        void shouldReturn200WithReflections() {
            // Given
            UUID interviewId = UUID.randomUUID();
            UUID submissionId = UUID.randomUUID();
            InterviewResultResponse response = buildResultResponse(interviewId);

            given(interviewService.submitReflections(interviewId, buildReflectionRequest(submissionId)))
                    .willReturn(response);

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/reflections", interviewId)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("""
                            {
                                "items": [
                                    {
                                        "submissionId": "%s",
                                        "text": "Test reflection",
                                        "wasKnown": true,
                                        "useful": true
                                    }
                                ]
                            }
                            """.formatted(submissionId))
                    .exchange()
                    .assertThat()
                    .hasStatusOk()
                    .bodyJson()
                    .hasPath("$.interviewId")
                    .hasPath("$.outcome");
        }

        @Test
        @DisplayName("Should return 400 for invalid request")
        void shouldReturn400ForInvalidRequest() {
            // Given
            UUID interviewId = UUID.randomUUID();

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/reflections", interviewId)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content("""
                            {
                                "items": [
                                    {
                                        "submissionId": "%s",
                                        "text": "",
                                        "wasKnown": true,
                                        "useful": true
                                    }
                                ]
                            }
                            """.formatted(UUID.randomUUID()))
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.BAD_REQUEST);
        }
    }

    // ===== 4.1.10 POST /api/interviews/{id}/feedback → 202 + result =====

    @Nested
    @DisplayName("4.1.10 POST /api/interviews/{id}/feedback → 202 + result")
    class GenerateFeedbackTests {

        @Test
        @DisplayName("Should return 202 with feedback generation started")
        void shouldReturn202WithFeedbackStarted() {
            // Given
            UUID interviewId = UUID.randomUUID();
            InterviewResultResponse response = buildResultResponse(interviewId);

            given(interviewService.generateFeedback(interviewId)).willReturn(response);

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/feedback", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.ACCEPTED)
                    .bodyJson()
                    .hasPath("$.interviewId")
                    .hasPath("$.outcome");
        }

        @Test
        @DisplayName("Should return 409 when interview not in COMPLETED state")
        void shouldReturn409WhenNotCompleted() {
            // Given
            UUID interviewId = UUID.randomUUID();
            given(interviewService.generateFeedback(interviewId))
                    .willThrow(InterviewOperationException.conflict(
                            "Can only generate feedback for COMPLETED interview, current: READY"));

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/feedback", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.CONFLICT);
        }
    }

    // ===== 4.1.11 POST /api/interviews/{id}/delete → 200 + deleted =====

    @Nested
    @DisplayName("4.1.11 POST /api/interviews/{id}/delete → 200 + deleted")
    class DeleteInterviewTests {

        @Test
        @DisplayName("Should return 200 with deletion confirmation")
        void shouldReturn200WithConfirmation() {
            // Given
            UUID interviewId = UUID.randomUUID();
            // No exception thrown for successful deletion

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/delete", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatusOk()
                    .bodyJson()
                    .hasPath("$.deleted");
        }

        @Test
        @DisplayName("Should return 404 when interview not found")
        void shouldReturn404WhenNotFound() {
            // Given
            UUID interviewId = UUID.randomUUID();
            willThrow(InterviewOperationException.notFound("Interview not found: " + interviewId))
                    .given(interviewService)
                    .deleteInterview(interviewId);

            // When & Then
            mvc.post()
                    .uri("/api/interviews/{id}/delete", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.NOT_FOUND);
        }
    }

    // ===== 4.1.12 GET /api/interviews/{id}/export → 200 + snapshot =====

    @Nested
    @DisplayName("4.1.12 GET /api/interviews/{id}/export → 200 + snapshot")
    class ExportInterviewTests {

        @Test
        @DisplayName("Should return 200 with portable interview data")
        void shouldReturn200WithExportData() {
            // Given
            UUID interviewId = UUID.randomUUID();
            UUID profileId = UUID.randomUUID();
            InterviewSnapshotResponse response = buildSnapshotResponse(interviewId, profileId, "COMPLETED");

            given(interviewService.exportInterview(interviewId)).willReturn(response);

            // When & Then
            mvc.get()
                    .uri("/api/interviews/{id}/export", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatusOk()
                    .bodyJson()
                    .hasPath("$.interviewId")
                    .hasPath("$.status");
        }

        @Test
        @DisplayName("Should return 404 when interview not found")
        void shouldReturn404WhenNotFound() {
            // Given
            UUID interviewId = UUID.randomUUID();
            given(interviewService.exportInterview(interviewId))
                    .willThrow(InterviewOperationException.notFound("Interview not found: " + interviewId));

            // When & Then
            mvc.get()
                    .uri("/api/interviews/{id}/export", interviewId)
                    .accept(MediaType.APPLICATION_JSON)
                    .exchange()
                    .assertThat()
                    .hasStatus(HttpStatus.NOT_FOUND);
        }
    }
}

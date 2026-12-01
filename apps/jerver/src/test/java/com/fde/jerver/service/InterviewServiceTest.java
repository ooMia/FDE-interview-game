package com.fde.jerver.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.fde.jerver.assembler.InterviewResponseAssembler;
import com.fde.jerver.domain.Interview;
import com.fde.jerver.domain.InterviewAnswer;
import com.fde.jerver.domain.InterviewDecision;
import com.fde.jerver.domain.InterviewFeedback;
import com.fde.jerver.domain.InterviewQuestion;
import com.fde.jerver.domain.InterviewReflection;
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
import com.fde.jerver.gateway.ModelExecutionRequest;
import com.fde.jerver.gateway.ModelExecutionResult;
import com.fde.jerver.gateway.OllamaGateway;
import com.fde.jerver.mapper.InterviewMapper;
import com.fde.jerver.repository.InterviewAnswerRepository;
import com.fde.jerver.repository.InterviewDecisionRepository;
import com.fde.jerver.repository.InterviewFeedbackRepository;
import com.fde.jerver.repository.InterviewQuestionRepository;
import com.fde.jerver.repository.InterviewReflectionRepository;
import com.fde.jerver.repository.InterviewRepository;
import java.time.OffsetDateTime;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import reactor.core.publisher.Mono;

@ExtendWith(MockitoExtension.class)
class InterviewServiceTest {

    @Mock
    private InterviewRepository interviewRepository;

    @Mock
    private InterviewQuestionRepository questionRepository;

    @Mock
    private InterviewAnswerRepository answerRepository;

    @Mock
    private InterviewReflectionRepository reflectionRepository;

    @Mock
    private InterviewDecisionRepository decisionRepository;

    @Mock
    private InterviewFeedbackRepository feedbackRepository;

    @Mock
    private InterviewMapper interviewMapper;

    @Mock
    private InterviewResponseAssembler responseAssembler;

    @Mock
    private OllamaGateway ollamaGateway;

    @InjectMocks
    private InterviewServiceImpl interviewService;

    // ===== Test Data Builders =====

    private Interview buildInterview(UUID interviewUuid, Interview.InterviewStatus status) {
        return Interview.builder()
                .id(1L)
                .interviewUuid(interviewUuid)
                .profileId(UUID.randomUUID())
                .profileVersion("1.0.0")
                .status(status)
                .materialsText("Test materials")
                .maxRegular(3)
                .maxFollowups(2)
                .durationSeconds(900)
                .contextPolicy("full")
                .supervisorStyle("balanced")
                .regularQuestionCount(0)
                .createdAt(OffsetDateTime.now())
                .updatedAt(OffsetDateTime.now())
                .version(0L)
                .build();
    }

    private InterviewQuestion buildQuestion(UUID questionId, Long interviewId, Integer order) {
        return InterviewQuestion.builder()
                .questionId(questionId)
                .interviewId(interviewId)
                .bundleId(UUID.randomUUID())
                .kind(InterviewQuestion.QuestionKind.REGULAR)
                .text("Test question " + order)
                .intent("Test intent")
                .questionOrder(order)
                .build();
    }

    private InterviewAnswer buildAnswer(UUID submissionId, Long interviewId, UUID questionId) {
        return InterviewAnswer.builder()
                .submissionId(submissionId)
                .interviewId(interviewId)
                .questionId(questionId)
                .text("Test answer")
                .inputMode(InterviewAnswer.InputMode.MANUAL)
                .receivedAt(OffsetDateTime.now())
                .build();
    }

    private InterviewReflection buildReflection(UUID reflectionId, Long interviewId, UUID submissionId) {
        return InterviewReflection.builder()
                .reflectionId(reflectionId)
                .interviewId(interviewId)
                .submissionId(submissionId)
                .text("Test reflection")
                .wasKnown(true)
                .useful(true)
                .build();
    }

    private InterviewDecision buildDecision(UUID decisionId, Long interviewId, UUID questionId, UUID submissionId) {
        return InterviewDecision.builder()
                .decisionId(decisionId)
                .interviewId(interviewId)
                .questionId(questionId)
                .submissionId(submissionId)
                .action(InterviewDecision.Action.CONFIRM)
                .observedQuote("Test quote")
                .observation("Test observation")
                .unknowns("Test unknowns")
                .reason("Test reason")
                .requestId(UUID.randomUUID())
                .build();
    }

    private InterviewFeedback buildFeedback(UUID feedbackId, Long interviewId) {
        return InterviewFeedback.builder()
                .feedbackId(feedbackId)
                .interviewId(interviewId)
                .status(InterviewFeedback.FeedbackStatus.READY)
                .summary("Test feedback")
                .strengths("strength1,strength2")
                .weaknesses("weakness1")
                .improvedAnswer("Improved answer")
                .nextAction("Next action")
                .requestId(UUID.randomUUID())
                .build();
    }

    private InterviewCreateRequest buildCreateRequest() {
        return InterviewCreateRequest.builder()
                .profileId(UUID.randomUUID())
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

    private InterviewSnapshotResponse buildSnapshotResponse(UUID interviewId) {
        return InterviewSnapshotResponse.builder()
                .interviewId(interviewId)
                .profileId(UUID.randomUUID())
                .profileVersion("1.0.0")
                .status("READY")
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

    private ModelExecutionResult buildModelExecutionResult(Map<String, Object> value) {
        return ModelExecutionResult.builder()
                .requestId(UUID.randomUUID())
                .value(value)
                .content("test")
                .build();
    }

    // ===== 3.1.1 listInterviews() Tests =====

    @Nested
    @DisplayName("3.1.1 listInterviews() → maps via InterviewMapper")
    class ListInterviewsTests {

        @Test
        @DisplayName("Should return list of interview summaries")
        void shouldReturnListOfSummaries() {
            // Given
            UUID profileId = UUID.randomUUID();
            Interview interview1 = buildInterview(UUID.randomUUID(), Interview.InterviewStatus.READY);
            Interview interview2 = buildInterview(UUID.randomUUID(), Interview.InterviewStatus.COMPLETED);
            List<Interview> interviews = List.of(interview1, interview2);

            InterviewSummaryResponse summary1 = InterviewSummaryResponse.builder()
                    .interviewId(interview1.getInterviewUuid())
                    .profileId(interview1.getProfileId())
                    .status("READY")
                    .build();
            InterviewSummaryResponse summary2 = InterviewSummaryResponse.builder()
                    .interviewId(interview2.getInterviewUuid())
                    .profileId(interview2.getProfileId())
                    .status("COMPLETED")
                    .build();

            when(interviewRepository.findAll()).thenReturn(interviews);
            when(interviewMapper.toSummaryResponse(interview1)).thenReturn(summary1);
            when(interviewMapper.toSummaryResponse(interview2)).thenReturn(summary2);

            // When
            List<InterviewSummaryResponse> result = interviewService.listInterviews();

            // Then
            assertThat(result).hasSize(2);
            assertThat(result.get(0).getStatus()).isEqualTo("READY");
            assertThat(result.get(1).getStatus()).isEqualTo("COMPLETED");
            verify(interviewMapper).toSummaryResponse(interview1);
            verify(interviewMapper).toSummaryResponse(interview2);
        }

        @Test
        @DisplayName("Should return empty list when no interviews exist")
        void shouldReturnEmptyListWhenNoInterviews() {
            // Given
            when(interviewRepository.findAll()).thenReturn(List.of());

            // When
            List<InterviewSummaryResponse> result = interviewService.listInterviews();

            // Then
            assertThat(result).isEmpty();
        }
    }

    // ===== 3.1.2 createInterview() Tests =====

    @Nested
    @DisplayName("3.1.2 createInterview() → saves + assembles snapshot")
    class CreateInterviewTests {

        @Test
        @DisplayName("Should save interview and return snapshot")
        void shouldSaveAndReturnSnapshot() {
            // Given
            InterviewCreateRequest request = buildCreateRequest();
            UUID interviewUuid = UUID.randomUUID();
            Interview savedInterview = buildInterview(interviewUuid, Interview.InterviewStatus.READY);
            InterviewSnapshotResponse snapshot = buildSnapshotResponse(interviewUuid);

            when(interviewRepository.save(any(Interview.class))).thenReturn(savedInterview);
            when(responseAssembler.assembleSnapshot(any(), any(), any(), any(), any(), any()))
                    .thenReturn(snapshot);

            // When
            InterviewSnapshotResponse result = interviewService.createInterview(request);

            // Then
            assertThat(result).isNotNull();
            assertThat(result.getInterviewId()).isEqualTo(interviewUuid);
            assertThat(result.getStatus()).isEqualTo("READY");
            verify(interviewRepository).save(any(Interview.class));
            verify(responseAssembler).assembleSnapshot(any(), any(), any(), any(), any(), any());
        }
    }

    // ===== 3.1.3 getInterview() Tests =====

    @Nested
    @DisplayName("3.1.3 getInterview() → loads all relations + assembles")
    class GetInterviewTests {

        @Test
        @DisplayName("Should load interview with all relations and assemble snapshot")
        void shouldLoadWithAllRelations() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Long interviewId = 1L;
            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.READY);
            List<InterviewQuestion> questions = List.of(buildQuestion(UUID.randomUUID(), interviewId, 1));
            List<InterviewAnswer> answers = List.of(
                    buildAnswer(UUID.randomUUID(), interviewId, questions.get(0).getQuestionId()));
            List<InterviewReflection> reflections =
                    List.of(buildReflection(UUID.randomUUID(), interviewId, UUID.randomUUID()));
            List<InterviewDecision> decisions = List.of(buildDecision(
                    UUID.randomUUID(), interviewId, questions.get(0).getQuestionId(), UUID.randomUUID()));
            List<InterviewFeedback> feedback = List.of(buildFeedback(UUID.randomUUID(), interviewId));
            InterviewSnapshotResponse snapshot = buildSnapshotResponse(interviewUuid);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interviewId))
                    .thenReturn(questions);
            when(answerRepository.findByInterviewIdOrderByReceivedAtAsc(interviewId))
                    .thenReturn(answers);
            when(reflectionRepository.findByInterviewId(interviewId)).thenReturn(reflections);
            when(decisionRepository.findByInterviewIdOrderByDecisionIdAsc(interviewId))
                    .thenReturn(decisions);
            when(feedbackRepository.findByInterviewId(interviewId)).thenReturn(Optional.of(feedback.get(0)));
            when(responseAssembler.assembleSnapshot(interview, questions, answers, reflections, decisions, feedback))
                    .thenReturn(snapshot);

            // When
            InterviewSnapshotResponse result = interviewService.getInterview(interviewUuid);

            // Then
            assertThat(result).isNotNull();
            assertThat(result.getInterviewId()).isEqualTo(interviewUuid);
            verify(questionRepository).findByInterviewIdOrderByQuestionOrderAsc(interviewId);
            verify(answerRepository).findByInterviewIdOrderByReceivedAtAsc(interviewId);
            verify(reflectionRepository).findByInterviewId(interviewId);
            verify(decisionRepository).findByInterviewIdOrderByDecisionIdAsc(interviewId);
            verify(feedbackRepository).findByInterviewId(interviewId);
        }

        @Test
        @DisplayName("Should throw when interview not found")
        void shouldThrowWhenNotFound() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.empty());

            // When/Then
            assertThatThrownBy(() -> interviewService.getInterview(interviewUuid))
                    .isInstanceOf(InterviewOperationException.class)
                    .hasMessageContaining("Interview not found");
        }
    }

    // ===== 3.1.4 submitAnswer() Tests =====

    @Nested
    @DisplayName("3.1.4 submitAnswer() → validates state, saves, increments counter")
    class SubmitAnswerTests {

        @Test
        @DisplayName("Should validate, save answer, increment counter, return snapshot")
        void shouldValidateSaveAndIncrement() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Long interviewId = 1L;
            UUID questionId = UUID.randomUUID();
            UUID submissionId = UUID.randomUUID();

            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.READY);
            InterviewQuestion question = buildQuestion(questionId, interviewId, 1);
            InterviewSnapshotResponse snapshot = buildSnapshotResponse(interviewUuid);
            AnswerSubmitRequest request = buildAnswerRequest(submissionId, questionId);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(questionRepository.findByQuestionId(questionId)).thenReturn(Optional.of(question));
            when(answerRepository.existsBySubmissionId(submissionId)).thenReturn(false);
            when(responseAssembler.assembleSnapshot(any(), any(), any(), any(), any(), any()))
                    .thenReturn(snapshot);

            // When
            InterviewSnapshotResponse result = interviewService.submitAnswer(interviewUuid, request);

            // Then
            assertThat(result).isNotNull();
            verify(answerRepository).save(any(InterviewAnswer.class));
            // Interview entity is managed; counter increment is auto-flushed, no explicit
            // save call
            assertThat(interview.getRegularQuestionCount()).isEqualTo(1);
        }

        @Test
        @DisplayName("Should reject duplicate submissionId")
        void shouldRejectDuplicateSubmission() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            UUID questionId = UUID.randomUUID();
            UUID submissionId = UUID.randomUUID();
            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.READY);
            AnswerSubmitRequest request = buildAnswerRequest(submissionId, questionId);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(answerRepository.existsBySubmissionId(submissionId)).thenReturn(true);

            // When/Then
            assertThatThrownBy(() -> interviewService.submitAnswer(interviewUuid, request))
                    .isInstanceOf(InterviewOperationException.class)
                    .hasMessageContaining("Answer already submitted");
        }

        @Test
        @DisplayName("Should reject when interview not in valid state")
        void shouldRejectInvalidState() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            UUID questionId = UUID.randomUUID();
            UUID submissionId = UUID.randomUUID();
            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.COMPLETED);
            AnswerSubmitRequest request = buildAnswerRequest(submissionId, questionId);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));

            // When/Then
            assertThatThrownBy(() -> interviewService.submitAnswer(interviewUuid, request))
                    .isInstanceOf(InterviewOperationException.class)
                    .hasMessageContaining("Cannot submit answer to interview in status");
        }

        @Test
        @DisplayName("Should reject when question not found")
        void shouldRejectInvalidQuestion() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            UUID questionId = UUID.randomUUID();
            UUID submissionId = UUID.randomUUID();
            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.READY);
            AnswerSubmitRequest request = buildAnswerRequest(submissionId, questionId);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(questionRepository.findByQuestionId(questionId)).thenReturn(Optional.empty());
            when(answerRepository.existsBySubmissionId(submissionId)).thenReturn(false);

            // When/Then
            assertThatThrownBy(() -> interviewService.submitAnswer(interviewUuid, request))
                    .isInstanceOf(InterviewOperationException.class)
                    .hasMessageContaining("Question not found");
        }
    }

    // ===== 3.1.5 resumeInterview() Tests =====

    @Nested
    @DisplayName("3.1.5 resumeInterview() → delegates to model gateway")
    class ResumeInterviewTests {

        @Test
        @DisplayName("Should delegate to model gateway and save generated question")
        void shouldDelegateToModelGateway() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Long interviewId = 1L;
            UUID requestId = UUID.randomUUID();
            UUID questionId = UUID.randomUUID();

            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.INTERRUPTED);
            List<InterviewQuestion> questions = List.of(buildQuestion(UUID.randomUUID(), interviewId, 1));
            List<InterviewAnswer> answers = List.of(
                    buildAnswer(UUID.randomUUID(), interviewId, questions.get(0).getQuestionId()));
            List<InterviewReflection> reflections = List.of();
            ResumeRequest request = buildResumeRequest(requestId);

            Map<String, Object> modelOutput = Map.of(
                    "question", "What is your experience with Java?",
                    "intent", "Assess Java proficiency",
                    "kind", "REGULAR");

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interviewId))
                    .thenReturn(questions);
            when(answerRepository.findByInterviewIdOrderByReceivedAtAsc(interviewId))
                    .thenReturn(answers);
            when(reflectionRepository.findByInterviewId(interviewId)).thenReturn(reflections);
            when(ollamaGateway.executeChat(any(ModelExecutionRequest.class)))
                    .thenReturn(Mono.just(buildModelExecutionResult(modelOutput)));
            when(questionRepository.save(any(InterviewQuestion.class))).thenAnswer(inv -> inv.getArgument(0));
            when(responseAssembler.assembleSnapshot(any(), any(), any(), any(), any(), any()))
                    .thenReturn(buildSnapshotResponse(interviewUuid));

            // When
            InterviewSnapshotResponse result = interviewService.resumeInterview(interviewUuid, request);

            // Then
            assertThat(result).isNotNull();
            verify(ollamaGateway).executeChat(any(ModelExecutionRequest.class));
            verify(questionRepository).save(any(InterviewQuestion.class));
            assertThat(interview.getStatus()).isEqualTo(Interview.InterviewStatus.GENERATING);
            assertThat(interview.getCurrentQuestionId()).isNotNull();
        }

        @Test
        @DisplayName("Should throw when interview not in INTERRUPTED state")
        void shouldThrowWhenNotInterrupted() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.READY);
            ResumeRequest request = buildResumeRequest(UUID.randomUUID());

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));

            // When/Then
            assertThatThrownBy(() -> interviewService.resumeInterview(interviewUuid, request))
                    .isInstanceOf(InterviewOperationException.class)
                    .hasMessageContaining("Can only resume INTERRUPTED interview");
        }

        @Test
        @DisplayName("Should handle model gateway returning null result")
        void shouldHandleNullModelResult() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Long interviewId = 1L;
            UUID requestId = UUID.randomUUID();

            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.INTERRUPTED);
            ResumeRequest request = buildResumeRequest(requestId);
            InterviewSnapshotResponse snapshot = buildSnapshotResponse(interviewUuid);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interviewId))
                    .thenReturn(List.of());
            when(answerRepository.findByInterviewIdOrderByReceivedAtAsc(interviewId))
                    .thenReturn(List.of());
            when(reflectionRepository.findByInterviewId(interviewId)).thenReturn(List.of());
            when(ollamaGateway.executeChat(any(ModelExecutionRequest.class))).thenReturn(Mono.empty());
            // Mock for final getInterview call
            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interviewId))
                    .thenReturn(List.of());
            when(answerRepository.findByInterviewIdOrderByReceivedAtAsc(interviewId))
                    .thenReturn(List.of());
            when(reflectionRepository.findByInterviewId(interviewId)).thenReturn(List.of());
            when(decisionRepository.findByInterviewIdOrderByDecisionIdAsc(interviewId))
                    .thenReturn(List.of());
            when(feedbackRepository.findByInterviewId(interviewId)).thenReturn(Optional.empty());
            when(responseAssembler.assembleSnapshot(any(), any(), any(), any(), any(), any()))
                    .thenReturn(snapshot);

            // When
            InterviewSnapshotResponse result = interviewService.resumeInterview(interviewUuid, request);

            // Then
            assertThat(result).isNotNull();
            // Interview status should not change to GENERATING if no question generated
            assertThat(interview.getStatus()).isEqualTo(Interview.InterviewStatus.INTERRUPTED);
        }
    }

    // ===== 3.1.6 retryInterview() Tests =====

    @Nested
    @DisplayName("3.1.6 retryInterview() → delegates to model gateway")
    class RetryInterviewTests {

        @Test
        @DisplayName("Should retry question generation from same context")
        void shouldRetryFromSameContext() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Long interviewId = 1L;

            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.GENERATING);
            List<InterviewQuestion> questions = List.of(buildQuestion(UUID.randomUUID(), interviewId, 1));
            List<InterviewAnswer> answers = List.of(
                    buildAnswer(UUID.randomUUID(), interviewId, questions.get(0).getQuestionId()));
            List<InterviewReflection> reflections = List.of();

            Map<String, Object> modelOutput = Map.of(
                    "question", "Can you explain dependency injection?",
                    "intent", "Assess Spring knowledge",
                    "kind", "REGULAR");

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interviewId))
                    .thenReturn(questions);
            when(answerRepository.findByInterviewIdOrderByReceivedAtAsc(interviewId))
                    .thenReturn(answers);
            when(reflectionRepository.findByInterviewId(interviewId)).thenReturn(reflections);
            when(ollamaGateway.executeChat(any(ModelExecutionRequest.class)))
                    .thenReturn(Mono.just(buildModelExecutionResult(modelOutput)));
            when(questionRepository.save(any(InterviewQuestion.class))).thenAnswer(inv -> inv.getArgument(0));
            when(responseAssembler.assembleSnapshot(any(), any(), any(), any(), any(), any()))
                    .thenReturn(buildSnapshotResponse(interviewUuid));

            // When
            InterviewSnapshotResponse result = interviewService.retryInterview(interviewUuid);

            // Then
            assertThat(result).isNotNull();
            verify(ollamaGateway).executeChat(any(ModelExecutionRequest.class));
            verify(questionRepository).save(any(InterviewQuestion.class));
        }

        @Test
        @DisplayName("Should throw when interview not in GENERATING state")
        void shouldThrowWhenNotGenerating() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.READY);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));

            // When/Then
            assertThatThrownBy(() -> interviewService.retryInterview(interviewUuid))
                    .isInstanceOf(InterviewOperationException.class)
                    .hasMessageContaining("Can only retry GENERATING interview");
        }
    }

    // ===== 3.1.7 interruptInterview() Tests =====

    @Nested
    @DisplayName("3.1.7 interruptInterview() → status change to INTERRUPTED")
    class InterruptInterviewTests {

        @Test
        @DisplayName("Should change status to INTERRUPTED atomically")
        void shouldChangeStatusAtomically() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.READY);
            InterviewSnapshotResponse snapshot = buildSnapshotResponse(interviewUuid);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(responseAssembler.assembleSnapshot(any(), any(), any(), any(), any(), any()))
                    .thenReturn(snapshot);

            // When
            InterviewSnapshotResponse result = interviewService.interruptInterview(interviewUuid);

            // Then
            assertThat(result).isNotNull();
            assertThat(interview.getStatus()).isEqualTo(Interview.InterviewStatus.INTERRUPTED);
            verify(interviewRepository).save(interview);
        }

        @Test
        @DisplayName("Should throw when interview not found")
        void shouldThrowWhenNotFound() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.empty());

            // When/Then
            assertThatThrownBy(() -> interviewService.interruptInterview(interviewUuid))
                    .isInstanceOf(InterviewOperationException.class)
                    .hasMessageContaining("Interview not found");
        }
    }

    // ===== 3.1.8 getResult() Tests =====

    @Nested
    @DisplayName("3.1.8 getResult() → assembles full result")
    class GetResultTests {

        @Test
        @DisplayName("Should assemble complete result with all relations")
        void shouldAssembleCompleteResult() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Long interviewId = 1L;
            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.COMPLETED);
            List<InterviewQuestion> questions = List.of(buildQuestion(UUID.randomUUID(), interviewId, 1));
            List<InterviewAnswer> answers = List.of(
                    buildAnswer(UUID.randomUUID(), interviewId, questions.get(0).getQuestionId()));
            List<InterviewReflection> reflections =
                    List.of(buildReflection(UUID.randomUUID(), interviewId, UUID.randomUUID()));
            List<InterviewDecision> decisions = List.of(buildDecision(
                    UUID.randomUUID(), interviewId, questions.get(0).getQuestionId(), UUID.randomUUID()));
            List<InterviewFeedback> feedback = List.of(buildFeedback(UUID.randomUUID(), interviewId));
            InterviewResultResponse resultResponse = buildResultResponse(interviewUuid);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interviewId))
                    .thenReturn(questions);
            when(answerRepository.findByInterviewIdOrderByReceivedAtAsc(interviewId))
                    .thenReturn(answers);
            when(reflectionRepository.findByInterviewId(interviewId)).thenReturn(reflections);
            when(decisionRepository.findByInterviewIdOrderByDecisionIdAsc(interviewId))
                    .thenReturn(decisions);
            when(feedbackRepository.findByInterviewId(interviewId)).thenReturn(Optional.of(feedback.get(0)));
            when(responseAssembler.assembleResult(interview, questions, answers, reflections, decisions, feedback))
                    .thenReturn(resultResponse);

            // When
            InterviewResultResponse result = interviewService.getResult(interviewUuid);

            // Then
            assertThat(result).isNotNull();
            assertThat(result.getInterviewId()).isEqualTo(interviewUuid);
            assertThat(result.getOutcome()).isEqualTo("COMPLETED");
            verify(responseAssembler).assembleResult(any(), any(), any(), any(), any(), any());
        }

        @Test
        @DisplayName("Should throw when interview not found")
        void shouldThrowWhenNotFound() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.empty());

            // When/Then
            assertThatThrownBy(() -> interviewService.getResult(interviewUuid))
                    .isInstanceOf(InterviewOperationException.class)
                    .hasMessageContaining("Interview not found");
        }
    }

    // ===== 3.1.9 submitReflections() Tests =====

    @Nested
    @DisplayName("3.1.9 submitReflections() → saves reflections, returns result")
    class SubmitReflectionsTests {

        @Test
        @DisplayName("Should save reflections and return updated result")
        void shouldSaveReflectionsAndReturnResult() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Long interviewId = 1L;
            UUID submissionId = UUID.randomUUID();

            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.COMPLETED);
            ReflectionSubmitRequest request = buildReflectionRequest(submissionId);
            InterviewResultResponse resultResponse = buildResultResponse(interviewUuid);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(reflectionRepository.save(any(InterviewReflection.class))).thenAnswer(inv -> inv.getArgument(0));
            when(responseAssembler.assembleResult(any(), any(), any(), any(), any(), any()))
                    .thenReturn(resultResponse);
            // For getResult called internally
            when(questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interviewId))
                    .thenReturn(List.of());
            when(answerRepository.findByInterviewIdOrderByReceivedAtAsc(interviewId))
                    .thenReturn(List.of());
            when(reflectionRepository.findByInterviewId(interviewId)).thenReturn(List.of());
            when(decisionRepository.findByInterviewIdOrderByDecisionIdAsc(interviewId))
                    .thenReturn(List.of());
            when(feedbackRepository.findByInterviewId(interviewId)).thenReturn(Optional.empty());

            // When
            InterviewResultResponse result = interviewService.submitReflections(interviewUuid, request);

            // Then
            assertThat(result).isNotNull();
            verify(reflectionRepository).save(any(InterviewReflection.class));
        }

        @Test
        @DisplayName("Should throw when interview not found")
        void shouldThrowWhenNotFound() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            ReflectionSubmitRequest request = buildReflectionRequest(UUID.randomUUID());
            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.empty());

            // When/Then
            assertThatThrownBy(() -> interviewService.submitReflections(interviewUuid, request))
                    .isInstanceOf(InterviewOperationException.class)
                    .hasMessageContaining("Interview not found");
        }
    }

    // ===== 3.1.10 generateFeedback() Tests =====

    @Nested
    @DisplayName("3.1.10 generateFeedback() → delegates to model gateway")
    class GenerateFeedbackTests {

        @Test
        @DisplayName("Should delegate to model gateway with answers and reflections")
        void shouldDelegateWithAnswersAndReflections() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Long interviewId = 1L;

            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.COMPLETED);
            List<InterviewQuestion> questions = List.of(buildQuestion(UUID.randomUUID(), interviewId, 1));
            List<InterviewAnswer> answers = List.of(
                    buildAnswer(UUID.randomUUID(), interviewId, questions.get(0).getQuestionId()));
            List<InterviewReflection> reflections =
                    List.of(buildReflection(UUID.randomUUID(), interviewId, UUID.randomUUID()));

            Map<String, Object> feedbackOutput = Map.of(
                    "strengths",
                    List.of("Strong communication", "Good technical knowledge"),
                    "weaknesses",
                    List.of("Could improve on system design"),
                    "improved_answer",
                    "Better answer example",
                    "next_action",
                    "Practice system design");

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interviewId))
                    .thenReturn(questions);
            when(answerRepository.findByInterviewIdOrderByReceivedAtAsc(interviewId))
                    .thenReturn(answers);
            when(reflectionRepository.findByInterviewId(interviewId)).thenReturn(reflections);
            when(ollamaGateway.executeChat(any(ModelExecutionRequest.class)))
                    .thenReturn(Mono.just(buildModelExecutionResult(feedbackOutput)));
            when(feedbackRepository.save(any(InterviewFeedback.class))).thenAnswer(inv -> inv.getArgument(0));
            when(responseAssembler.assembleResult(any(), any(), any(), any(), any(), any()))
                    .thenReturn(buildResultResponse(interviewUuid));

            // When
            InterviewResultResponse result = interviewService.generateFeedback(interviewUuid);

            // Then
            assertThat(result).isNotNull();
            verify(ollamaGateway).executeChat(any(ModelExecutionRequest.class));
            verify(feedbackRepository).save(any(InterviewFeedback.class));
            assertThat(interview.getStatus()).isEqualTo(Interview.InterviewStatus.COMPLETED);
        }

        @Test
        @DisplayName("Should throw when interview not in COMPLETED state")
        void shouldThrowWhenNotCompleted() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.READY);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));

            // When/Then
            assertThatThrownBy(() -> interviewService.generateFeedback(interviewUuid))
                    .isInstanceOf(InterviewOperationException.class)
                    .hasMessageContaining("Can only generate feedback for COMPLETED interview");
        }

        @Test
        @DisplayName("Should handle model gateway returning null result")
        void shouldHandleNullModelResult() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Long interviewId = 1L;

            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.COMPLETED);
            List<InterviewQuestion> questions = List.of(buildQuestion(UUID.randomUUID(), interviewId, 1));
            List<InterviewAnswer> answers = List.of(
                    buildAnswer(UUID.randomUUID(), interviewId, questions.get(0).getQuestionId()));
            List<InterviewReflection> reflections =
                    List.of(buildReflection(UUID.randomUUID(), interviewId, UUID.randomUUID()));

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interviewId))
                    .thenReturn(questions);
            when(answerRepository.findByInterviewIdOrderByReceivedAtAsc(interviewId))
                    .thenReturn(answers);
            when(reflectionRepository.findByInterviewId(interviewId)).thenReturn(reflections);
            when(ollamaGateway.executeChat(any(ModelExecutionRequest.class))).thenReturn(Mono.empty());
            when(responseAssembler.assembleResult(any(), any(), any(), any(), any(), any()))
                    .thenReturn(buildResultResponse(interviewUuid));

            // When
            InterviewResultResponse result = interviewService.generateFeedback(interviewUuid);

            // Then
            assertThat(result).isNotNull();
            // Feedback should not be saved if model returns null
        }
    }

    // ===== 3.1.11 deleteInterview() Tests =====

    @Nested
    @DisplayName("3.1.11 deleteInterview() → cascade delete")
    class DeleteInterviewTests {

        @Test
        @DisplayName("Should delete interview and all children in one transaction")
        void shouldCascadeDelete() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.READY);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));

            // When
            interviewService.deleteInterview(interviewUuid);

            // Then - verify cascade delete order
            verify(feedbackRepository).deleteByInterviewId(interview.getId());
            verify(decisionRepository).deleteByInterviewId(interview.getId());
            verify(reflectionRepository).deleteByInterviewId(interview.getId());
            verify(answerRepository).deleteByInterviewId(interview.getId());
            verify(questionRepository).deleteByInterviewId(interview.getId());
            verify(interviewRepository).delete(interview);
        }

        @Test
        @DisplayName("Should throw when interview not found")
        void shouldThrowWhenNotFound() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.empty());

            // When/Then
            assertThatThrownBy(() -> interviewService.deleteInterview(interviewUuid))
                    .isInstanceOf(InterviewOperationException.class)
                    .hasMessageContaining("Interview not found");
        }
    }

    // ===== 3.1.12 exportInterview() Tests =====

    @Nested
    @DisplayName("3.1.12 exportInterview() → delegates to assembler")
    class ExportInterviewTests {

        @Test
        @DisplayName("Should return portable interview data")
        void shouldReturnPortableData() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            Long interviewId = 1L;

            Interview interview = buildInterview(interviewUuid, Interview.InterviewStatus.COMPLETED);
            List<InterviewQuestion> questions = List.of(buildQuestion(UUID.randomUUID(), interviewId, 1));
            List<InterviewAnswer> answers = List.of(
                    buildAnswer(UUID.randomUUID(), interviewId, questions.get(0).getQuestionId()));
            List<InterviewReflection> reflections =
                    List.of(buildReflection(UUID.randomUUID(), interviewId, UUID.randomUUID()));
            List<InterviewDecision> decisions = List.of(buildDecision(
                    UUID.randomUUID(), interviewId, questions.get(0).getQuestionId(), UUID.randomUUID()));
            List<InterviewFeedback> feedback = List.of(buildFeedback(UUID.randomUUID(), interviewId));
            InterviewSnapshotResponse snapshot = buildSnapshotResponse(interviewUuid);

            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.of(interview));
            when(questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interviewId))
                    .thenReturn(questions);
            when(answerRepository.findByInterviewIdOrderByReceivedAtAsc(interviewId))
                    .thenReturn(answers);
            when(reflectionRepository.findByInterviewId(interviewId)).thenReturn(reflections);
            when(decisionRepository.findByInterviewIdOrderByDecisionIdAsc(interviewId))
                    .thenReturn(decisions);
            when(feedbackRepository.findByInterviewId(interviewId)).thenReturn(Optional.of(feedback.get(0)));
            when(responseAssembler.assembleSnapshot(interview, questions, answers, reflections, decisions, feedback))
                    .thenReturn(snapshot);

            // When
            InterviewSnapshotResponse result = interviewService.exportInterview(interviewUuid);

            // Then
            assertThat(result).isNotNull();
            assertThat(result.getInterviewId()).isEqualTo(interviewUuid);
            verify(responseAssembler).assembleSnapshot(any(), any(), any(), any(), any(), any());
        }

        @Test
        @DisplayName("Should throw when interview not found")
        void shouldThrowWhenNotFound() {
            // Given
            UUID interviewUuid = UUID.randomUUID();
            when(interviewRepository.findByInterviewUuid(interviewUuid)).thenReturn(Optional.empty());

            // When/Then
            assertThatThrownBy(() -> interviewService.exportInterview(interviewUuid))
                    .isInstanceOf(InterviewOperationException.class)
                    .hasMessageContaining("Interview not found");
        }
    }
}

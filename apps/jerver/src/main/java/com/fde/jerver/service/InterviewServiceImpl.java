package com.fde.jerver.service;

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
import com.fde.jerver.dto.ReflectionSubmitRequest;
import com.fde.jerver.dto.ResumeRequest;
import com.fde.jerver.dto.interview.snapshot.InterviewSnapshotResponse;
import com.fde.jerver.exception.InterviewOperationException;
import com.fde.jerver.gateway.ChatMessage;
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
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Slf4j
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class InterviewServiceImpl implements InterviewService {

    private final InterviewRepository interviewRepository;
    private final InterviewQuestionRepository questionRepository;
    private final InterviewAnswerRepository answerRepository;
    private final InterviewReflectionRepository reflectionRepository;
    private final InterviewDecisionRepository decisionRepository;
    private final InterviewFeedbackRepository feedbackRepository;
    private final InterviewMapper interviewMapper;
    private final InterviewResponseAssembler responseAssembler;
    private final OllamaGateway ollamaGateway;

    @Override
    public List<InterviewSummaryResponse> listInterviews() {
        return interviewRepository.findAll().stream()
                .map(interviewMapper::toSummaryResponse)
                .collect(Collectors.toList());
    }

    @Override
    @Transactional
    public InterviewSnapshotResponse createInterview(InterviewCreateRequest request) {
        Interview interview = Interview.builder()
                .profileId(request.getProfileId())
                .profileVersion("1.0.0") // TODO: fetch from profile catalog
                .status(Interview.InterviewStatus.READY)
                .materialsText(request.getMaterialsText())
                .maxRegular(request.getMaxRegular())
                .maxFollowups(request.getMaxFollowups())
                .durationSeconds(request.getDurationSeconds())
                .contextPolicy(request.getContextPolicy())
                .supervisorStyle(request.getSupervisorStyle())
                .regularQuestionCount(0)
                .build();

        interview = interviewRepository.save(interview);
        log.info("Created interview: {}", interview.getInterviewUuid());
        return responseAssembler.assembleSnapshot(interview, List.of(), List.of(), List.of(), List.of(), List.of());
    }

    @Override
    public InterviewSnapshotResponse getInterview(UUID interviewUuid) {
        Interview interview = interviewRepository
                .findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        List<InterviewQuestion> questions =
                questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interview.getId());
        List<InterviewAnswer> answers = answerRepository.findByInterviewIdOrderByReceivedAtAsc(interview.getId());
        List<InterviewReflection> reflections = reflectionRepository.findByInterviewId(interview.getId());
        List<InterviewDecision> decisions = decisionRepository.findByInterviewIdOrderByDecisionIdAsc(interview.getId());
        List<InterviewFeedback> feedback =
                feedbackRepository.findByInterviewId(interview.getId()).stream().toList();

        return responseAssembler.assembleSnapshot(interview, questions, answers, reflections, decisions, feedback);
    }

    @Override
    @Transactional
    public InterviewSnapshotResponse submitAnswer(UUID interviewUuid, AnswerSubmitRequest request) {
        Interview interview = interviewRepository
                .findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        if (interview.getStatus() != Interview.InterviewStatus.READY
                && interview.getStatus() != Interview.InterviewStatus.GENERATING) {
            throw InterviewOperationException.conflict(
                    "Cannot submit answer to interview in status: " + interview.getStatus());
        }

        if (answerRepository.existsBySubmissionId(request.getSubmissionId())) {
            throw InterviewOperationException.conflict("Answer already submitted: " + request.getSubmissionId());
        }

        // Validate question exists and belongs to this interview
        InterviewQuestion question = questionRepository
                .findByQuestionId(request.getQuestionId())
                .orElseThrow(
                        () -> InterviewOperationException.notFound("Question not found: " + request.getQuestionId()));
        if (!question.getInterviewId().equals(interview.getId())) {
            throw InterviewOperationException.conflict("Question does not belong to this interview");
        }

        // Enforce question count limits based on question kind
        long regularCount =
                questionRepository.countByInterviewIdAndKind(interview.getId(), InterviewQuestion.QuestionKind.REGULAR);
        long followupCount = questionRepository.countByInterviewIdAndKind(
                interview.getId(), InterviewQuestion.QuestionKind.CLARIFICATION);

        if (question.getKind() == InterviewQuestion.QuestionKind.REGULAR) {
            if (regularCount >= interview.getMaxRegular()) {
                throw InterviewOperationException.conflict(
                        "Maximum regular questions (" + interview.getMaxRegular() + ") exceeded");
            }
        } else if (question.getKind() == InterviewQuestion.QuestionKind.CLARIFICATION) {
            if (followupCount >= interview.getMaxFollowups()) {
                throw InterviewOperationException.conflict(
                        "Maximum follow-up questions (" + interview.getMaxFollowups() + ") exceeded");
            }
        }

        InterviewAnswer answer = InterviewAnswer.builder()
                .submissionId(request.getSubmissionId())
                .interviewId(interview.getId())
                .questionId(request.getQuestionId())
                .text(request.getText())
                .inputMode(
                        InterviewAnswer.InputMode.valueOf(request.getInputMode().toUpperCase()))
                .build();

        answerRepository.save(answer);
        interview.incrementRegularQuestionCount();

        return getInterview(interviewUuid);
    }

    @Override
    @Transactional
    public InterviewSnapshotResponse resumeInterview(UUID interviewUuid, ResumeRequest request) {
        Interview interview = interviewRepository
                .findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        if (interview.getStatus() != Interview.InterviewStatus.INTERRUPTED) {
            throw InterviewOperationException.conflict(
                    "Can only resume INTERRUPTED interview, current: " + interview.getStatus());
        }

        // Load interview context for model
        List<InterviewQuestion> questions =
                questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interview.getId());
        List<InterviewAnswer> answers = answerRepository.findByInterviewIdOrderByReceivedAtAsc(interview.getId());
        List<InterviewReflection> reflections = reflectionRepository.findByInterviewId(interview.getId());

        // Build model execution request
        ModelExecutionRequest modelRequest =
                buildModelRequest(interview, request.getRequestId(), questions, answers, reflections);

        // Call model gateway
        ModelExecutionResult result = ollamaGateway.executeChat(modelRequest).block();

        // Save generated question
        if (result != null && result.getValue() != null) {
            saveGeneratedQuestion(interview, result.getValue());
            interview.setStatus(Interview.InterviewStatus.GENERATING);
            interviewRepository.save(interview);
        }

        return getInterview(interviewUuid);
    }

    @Override
    @Transactional
    public InterviewSnapshotResponse retryInterview(UUID interviewUuid) {
        Interview interview = interviewRepository
                .findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        if (interview.getStatus() != Interview.InterviewStatus.GENERATING) {
            throw InterviewOperationException.conflict(
                    "Can only retry GENERATING interview, current: " + interview.getStatus());
        }

        // Load interview context for model
        List<InterviewQuestion> questions =
                questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interview.getId());
        List<InterviewAnswer> answers = answerRepository.findByInterviewIdOrderByReceivedAtAsc(interview.getId());
        List<InterviewReflection> reflections = reflectionRepository.findByInterviewId(interview.getId());

        // Build model execution request (reuse last question context)
        UUID requestId = UUID.randomUUID();
        ModelExecutionRequest modelRequest = buildModelRequest(interview, requestId, questions, answers, reflections);

        // Call model gateway
        ModelExecutionResult result = ollamaGateway.executeChat(modelRequest).block();

        // Save generated question
        if (result != null && result.getValue() != null) {
            saveGeneratedQuestion(interview, result.getValue());
            interviewRepository.save(interview);
        }

        return getInterview(interviewUuid);
    }

    @Override
    @Transactional
    public InterviewSnapshotResponse interruptInterview(UUID interviewUuid) {
        Interview interview = interviewRepository
                .findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        interview.setStatus(Interview.InterviewStatus.INTERRUPTED);
        interviewRepository.save(interview);
        log.info("Interrupted interview: {}", interviewUuid);
        return getInterview(interviewUuid);
    }

    @Override
    public InterviewResultResponse getResult(UUID interviewUuid) {
        Interview interview = interviewRepository
                .findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        List<InterviewQuestion> questions =
                questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interview.getId());
        List<InterviewAnswer> answers = answerRepository.findByInterviewIdOrderByReceivedAtAsc(interview.getId());
        List<InterviewReflection> reflections = reflectionRepository.findByInterviewId(interview.getId());
        List<InterviewDecision> decisions = decisionRepository.findByInterviewIdOrderByDecisionIdAsc(interview.getId());
        List<InterviewFeedback> feedback =
                feedbackRepository.findByInterviewId(interview.getId()).stream().toList();

        return responseAssembler.assembleResult(interview, questions, answers, reflections, decisions, feedback);
    }

    @Override
    @Transactional
    public InterviewResultResponse submitReflections(UUID interviewUuid, ReflectionSubmitRequest request) {
        Interview interview = interviewRepository
                .findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        for (ReflectionSubmitRequest.ReflectionItemRequest item : request.getItems()) {
            InterviewReflection reflection = InterviewReflection.builder()
                    .reflectionId(UUID.randomUUID())
                    .interviewId(interview.getId())
                    .submissionId(item.getSubmissionId())
                    .text(item.getText())
                    .wasKnown(item.getWasKnown())
                    .useful(item.getUseful())
                    .build();
            reflectionRepository.save(reflection);
        }

        return getResult(interviewUuid);
    }

    @Override
    @Transactional
    public InterviewResultResponse generateFeedback(UUID interviewUuid) {
        Interview interview = interviewRepository
                .findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        if (interview.getStatus() != Interview.InterviewStatus.COMPLETED) {
            throw InterviewOperationException.conflict(
                    "Can only generate feedback for COMPLETED interview, current: " + interview.getStatus());
        }

        // Load all interview data
        List<InterviewQuestion> questions =
                questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interview.getId());
        List<InterviewAnswer> answers = answerRepository.findByInterviewIdOrderByReceivedAtAsc(interview.getId());
        List<InterviewReflection> reflections = reflectionRepository.findByInterviewId(interview.getId());

        // Build model execution request for feedback
        UUID requestId = UUID.randomUUID();
        ModelExecutionRequest modelRequest =
                buildFeedbackRequest(interview, requestId, questions, answers, reflections);

        // Call model gateway
        ModelExecutionResult result = ollamaGateway.executeChat(modelRequest).block();

        // Save feedback
        if (result != null && result.getValue() != null) {
            saveFeedback(interview, result.getValue());
        }

        return getResult(interviewUuid);
    }

    @Override
    @Transactional
    public void deleteInterview(UUID interviewUuid) {
        Interview interview = interviewRepository
                .findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        // Cascade delete all child entities
        feedbackRepository.deleteByInterviewId(interview.getId());
        decisionRepository.deleteByInterviewId(interview.getId());
        reflectionRepository.deleteByInterviewId(interview.getId());
        answerRepository.deleteByInterviewId(interview.getId());
        questionRepository.deleteByInterviewId(interview.getId());
        interviewRepository.delete(interview);

        log.info("Deleted interview and all children: {}", interviewUuid);
    }

    @Override
    public InterviewSnapshotResponse exportInterview(UUID interviewUuid) {
        Interview interview = interviewRepository
                .findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        List<InterviewQuestion> questions =
                questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interview.getId());
        List<InterviewAnswer> answers = answerRepository.findByInterviewIdOrderByReceivedAtAsc(interview.getId());
        List<InterviewReflection> reflections = reflectionRepository.findByInterviewId(interview.getId());
        List<InterviewDecision> decisions = decisionRepository.findByInterviewIdOrderByDecisionIdAsc(interview.getId());
        List<InterviewFeedback> feedback =
                feedbackRepository.findByInterviewId(interview.getId()).stream().toList();

        // Return full snapshot as export format
        return responseAssembler.assembleSnapshot(interview, questions, answers, reflections, decisions, feedback);
    }

    // ===== Helper methods for model gateway integration =====

    private ModelExecutionRequest buildModelRequest(
            Interview interview,
            UUID requestId,
            List<InterviewQuestion> questions,
            List<InterviewAnswer> answers,
            List<InterviewReflection> reflections) {

        // Build messages from interview context
        List<ChatMessage> messages = new java.util.ArrayList<>();

        // System message with interview context
        String systemPrompt = buildSystemPrompt(interview);
        messages.add(new ChatMessage("system", systemPrompt, null));

        // Add previous Q&A pairs
        for (int i = 0; i < questions.size(); i++) {
            InterviewQuestion q = questions.get(i);
            messages.add(new ChatMessage("assistant", q.getText(), null));

            // Find corresponding answer
            InterviewAnswer answer = answers.stream()
                    .filter(a -> a.getQuestionId().equals(q.getQuestionId()))
                    .findFirst()
                    .orElse(null);
            if (answer != null) {
                messages.add(new ChatMessage("user", answer.getText(), null));
            }
        }

        // Add reflections context if any
        if (!reflections.isEmpty()) {
            StringBuilder reflectionContext = new StringBuilder("Candidate reflections:\n");
            for (InterviewReflection r : reflections) {
                reflectionContext
                        .append("- ")
                        .append(r.getText())
                        .append(" (known: ")
                        .append(r.getWasKnown())
                        .append(", useful: ")
                        .append(r.getUseful())
                        .append(")\n");
            }
            messages.add(new ChatMessage("user", reflectionContext.toString(), null));
        }

        // JSON Schema for structured question output
        Map<String, Object> format = Map.of(
                "type",
                "object",
                "properties",
                Map.of(
                        "question", Map.of("type", "string"),
                        "intent", Map.of("type", "string"),
                        "kind", Map.of("type", "string", "enum", List.of("REGULAR", "CLARIFICATION"))),
                "required",
                List.of("question", "intent", "kind"),
                "additionalProperties",
                false);

        return ModelExecutionRequest.builder()
                .requestId(requestId)
                .model(interview.getProfileId().toString()) // TODO: map to actual model name
                .messages(messages)
                .options(interview.getMaterialsText() != null ? null : null) // Will be set from interview config
                .format(format)
                .think(true)
                .exposeThinking(false)
                .keepAlive("5m")
                .build();
    }

    private ModelExecutionRequest buildFeedbackRequest(
            Interview interview,
            UUID requestId,
            List<InterviewQuestion> questions,
            List<InterviewAnswer> answers,
            List<InterviewReflection> reflections) {

        List<ChatMessage> messages = new java.util.ArrayList<>();

        String systemPrompt = "You are an expert interview evaluator. Generate comprehensive feedback "
                + "based on the interview questions, answers, and candidate reflections. "
                + "Output structured JSON with strengths, weaknesses, improved_answer, next_action.";
        messages.add(new ChatMessage("system", systemPrompt, null));

        // Build interview transcript
        StringBuilder transcript = new StringBuilder("Interview Transcript:\n");
        for (int i = 0; i < questions.size(); i++) {
            InterviewQuestion q = questions.get(i);
            transcript
                    .append("Q")
                    .append(i + 1)
                    .append(" (")
                    .append(q.getKind())
                    .append("): ")
                    .append(q.getText())
                    .append("\n");

            InterviewAnswer answer = answers.stream()
                    .filter(a -> a.getQuestionId().equals(q.getQuestionId()))
                    .findFirst()
                    .orElse(null);
            if (answer != null) {
                transcript
                        .append("A")
                        .append(i + 1)
                        .append(": ")
                        .append(answer.getText())
                        .append("\n");
            }
        }

        if (!reflections.isEmpty()) {
            transcript.append("\nCandidate Reflections:\n");
            for (InterviewReflection r : reflections) {
                transcript.append("- ").append(r.getText()).append("\n");
            }
        }

        messages.add(new ChatMessage("user", transcript.toString(), null));

        Map<String, Object> format = Map.of(
                "type",
                "object",
                "properties",
                Map.of(
                        "strengths", Map.of("type", "array", "items", Map.of("type", "string")),
                        "weaknesses", Map.of("type", "array", "items", Map.of("type", "string")),
                        "improved_answer", Map.of("type", "string"),
                        "next_action", Map.of("type", "string")),
                "required",
                List.of("strengths", "weaknesses", "improved_answer", "next_action"),
                "additionalProperties",
                false);

        return ModelExecutionRequest.builder()
                .requestId(requestId)
                .model(interview.getProfileId().toString())
                .messages(messages)
                .format(format)
                .think(true)
                .exposeThinking(false)
                .keepAlive("5m")
                .build();
    }

    private String buildSystemPrompt(Interview interview) {
        return "You are an AI interviewer conducting a structured interview. "
                + "Profile: " + interview.getProfileId() + "\n"
                + "Context: " + interview.getMaterialsText() + "\n"
                + "Max regular questions: " + interview.getMaxRegular() + "\n"
                + "Max follow-ups: " + interview.getMaxFollowups() + "\n"
                + "Duration: " + interview.getDurationSeconds() + " seconds\n"
                + "Generate the next interview question as structured JSON.";
    }

    private void saveGeneratedQuestion(Interview interview, Map<String, Object> value) {
        String questionText = (String) value.get("question");
        String intent = (String) value.get("intent");
        String kindStr = (String) value.get("kind");

        InterviewQuestion.QuestionKind kind = "CLARIFICATION".equals(kindStr)
                ? InterviewQuestion.QuestionKind.CLARIFICATION
                : InterviewQuestion.QuestionKind.REGULAR;

        InterviewQuestion question = InterviewQuestion.builder()
                .questionId(UUID.randomUUID())
                .interviewId(interview.getId())
                .bundleId(UUID.randomUUID())
                .kind(kind)
                .text(questionText)
                .intent(intent)
                .questionOrder(interview.getRegularQuestionCount() + 1)
                .build();

        questionRepository.save(question);
        interview.setCurrentQuestionId(question.getQuestionId());
    }

    private void saveFeedback(Interview interview, Map<String, Object> value) {
        @SuppressWarnings("unchecked")
        List<String> strengths = (List<String>) value.get("strengths");
        @SuppressWarnings("unchecked")
        List<String> weaknesses = (List<String>) value.get("weaknesses");
        String improvedAnswer = (String) value.get("improved_answer");
        String nextAction = (String) value.get("next_action");

        InterviewFeedback feedback = InterviewFeedback.builder()
                .feedbackId(UUID.randomUUID())
                .interviewId(interview.getId())
                .status(InterviewFeedback.FeedbackStatus.READY)
                .summary("AI-generated feedback")
                .strengths(strengths != null ? String.join(",", strengths) : "")
                .weaknesses(weaknesses != null ? String.join(",", weaknesses) : "")
                .improvedAnswer(improvedAnswer)
                .nextAction(nextAction)
                .requestId(UUID.randomUUID())
                .build();

        feedbackRepository.save(feedback);
        interview.setStatus(Interview.InterviewStatus.COMPLETED);
        interviewRepository.save(interview);
    }
}

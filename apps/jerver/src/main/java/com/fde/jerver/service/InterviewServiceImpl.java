package com.fde.jerver.service;

import java.util.List;
import java.util.UUID;
import java.util.stream.Collectors;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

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
import com.fde.jerver.mapper.InterviewMapper;
import com.fde.jerver.repository.InterviewAnswerRepository;
import com.fde.jerver.repository.InterviewDecisionRepository;
import com.fde.jerver.repository.InterviewFeedbackRepository;
import com.fde.jerver.repository.InterviewQuestionRepository;
import com.fde.jerver.repository.InterviewReflectionRepository;
import com.fde.jerver.repository.InterviewRepository;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;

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
        Interview interview = interviewRepository.findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        List<InterviewQuestion> questions = questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interview.getId());
        List<InterviewAnswer> answers = answerRepository.findByInterviewIdOrderByReceivedAtAsc(interview.getId());
        List<InterviewReflection> reflections = reflectionRepository.findByInterviewId(interview.getId());
        List<InterviewDecision> decisions = decisionRepository.findByInterviewIdOrderByDecisionIdAsc(interview.getId());
        List<InterviewFeedback> feedback = feedbackRepository.findByInterviewId(interview.getId()).stream().toList();

        return responseAssembler.assembleSnapshot(interview, questions, answers, reflections, decisions, feedback);
    }

    @Override
    @Transactional
    public InterviewSnapshotResponse submitAnswer(UUID interviewUuid, AnswerSubmitRequest request) {
        Interview interview = interviewRepository.findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        if (interview.getStatus() != Interview.InterviewStatus.READY
                && interview.getStatus() != Interview.InterviewStatus.GENERATING) {
            throw InterviewOperationException
                    .conflict("Cannot submit answer to interview in status: " + interview.getStatus());
        }

        if (answerRepository.existsBySubmissionId(request.getSubmissionId())) {
            throw InterviewOperationException.conflict("Answer already submitted: " + request.getSubmissionId());
        }

        InterviewAnswer answer = InterviewAnswer.builder()
                .submissionId(request.getSubmissionId())
                .interviewId(interview.getId())
                .questionId(request.getQuestionId())
                .text(request.getText())
                .inputMode(InterviewAnswer.InputMode.valueOf(request.getInputMode().toUpperCase()))
                .build();

        answerRepository.save(answer);
        interview.incrementRegularQuestionCount();

        return getInterview(interviewUuid);
    }

    @Override
    @Transactional
    public InterviewSnapshotResponse resumeInterview(UUID interviewUuid, ResumeRequest request) {
        Interview interview = interviewRepository.findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        // TODO: Implement resume logic with model gateway
        log.info("Resuming interview: {} with request: {}", interviewUuid, request.getRequestId());
        return getInterview(interviewUuid);
    }

    @Override
    @Transactional
    public InterviewSnapshotResponse retryInterview(UUID interviewUuid) {
        Interview interview = interviewRepository.findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        // TODO: Implement retry logic
        log.info("Retrying interview: {}", interviewUuid);
        return getInterview(interviewUuid);
    }

    @Override
    @Transactional
    public InterviewSnapshotResponse interruptInterview(UUID interviewUuid) {
        Interview interview = interviewRepository.findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        interview.setStatus(Interview.InterviewStatus.INTERRUPTED);
        interviewRepository.save(interview);
        log.info("Interrupted interview: {}", interviewUuid);
        return getInterview(interviewUuid);
    }

    @Override
    public InterviewResultResponse getResult(UUID interviewUuid) {
        Interview interview = interviewRepository.findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        List<InterviewQuestion> questions = questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interview.getId());
        List<InterviewAnswer> answers = answerRepository.findByInterviewIdOrderByReceivedAtAsc(interview.getId());
        List<InterviewReflection> reflections = reflectionRepository.findByInterviewId(interview.getId());
        List<InterviewDecision> decisions = decisionRepository.findByInterviewIdOrderByDecisionIdAsc(interview.getId());
        List<InterviewFeedback> feedback = feedbackRepository.findByInterviewId(interview.getId()).stream().toList();

        return responseAssembler.assembleResult(interview, questions, answers, reflections, decisions, feedback);
    }

    @Override
    @Transactional
    public InterviewResultResponse submitReflections(UUID interviewUuid, ReflectionSubmitRequest request) {
        Interview interview = interviewRepository.findByInterviewUuid(interviewUuid)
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
        Interview interview = interviewRepository.findByInterviewUuid(interviewUuid)
                .orElseThrow(() -> InterviewOperationException.notFound("Interview not found: " + interviewUuid));

        // TODO: Implement feedback generation with model gateway
        log.info("Generating feedback for interview: {}", interviewUuid);
        return getResult(interviewUuid);
    }

    @Override
    @Transactional
    public void deleteInterview(UUID interviewUuid) {
        if (!interviewRepository.existsByInterviewUuid(interviewUuid)) {
            throw InterviewOperationException.notFound("Interview not found: " + interviewUuid);
        }
        interviewRepository.deleteByInterviewUuid(interviewUuid);
        log.info("Deleted interview: {}", interviewUuid);
    }

    @Override
    public InterviewSnapshotResponse exportInterview(UUID interviewUuid) {
        // TODO: Implement export logic
        return getInterview(interviewUuid);
    }
}
package com.fde.jerver.assembler;

import java.util.List;
import java.util.UUID;

import org.springframework.stereotype.Component;

import com.fde.jerver.domain.Interview;
import com.fde.jerver.domain.InterviewAnswer;
import com.fde.jerver.domain.InterviewDecision;
import com.fde.jerver.domain.InterviewFeedback;
import com.fde.jerver.domain.InterviewQuestion;
import com.fde.jerver.domain.InterviewReflection;
import com.fde.jerver.dto.CompetencyAssessmentResponse;
import com.fde.jerver.dto.FeedbackResponse;
import com.fde.jerver.dto.FinalFeedbackStateResponse;
import com.fde.jerver.dto.InterviewResultResponse;
import com.fde.jerver.dto.PracticeFeedbackResponse;
import com.fde.jerver.dto.interview.snapshot.InterviewSnapshotResponse;
import com.fde.jerver.dto.interview.snapshot.PersonaViewResponse;
import com.fde.jerver.dto.interview.snapshot.QuestionResponse;
import com.fde.jerver.dto.interview.snapshot.SessionConfigViewResponse;
import com.fde.jerver.mapper.InterviewMapper;

import lombok.RequiredArgsConstructor;

@Component
@RequiredArgsConstructor
public class InterviewResponseAssembler {

    private final InterviewMapper mapper;

    // ===== Snapshot assembly =====
    public InterviewSnapshotResponse assembleSnapshot(
            Interview interview,
            List<InterviewQuestion> questions,
            List<InterviewAnswer> answers,
            List<InterviewReflection> reflections,
            List<InterviewDecision> decisions,
            List<InterviewFeedback> feedback) {

        return InterviewSnapshotResponse.builder()
                .interviewId(interview.getInterviewUuid())
                .profileId(interview.getProfileId())
                .profileVersion(interview.getProfileVersion())
                .status(interview.getStatus().name())
                .persona(buildPersonaView())
                .sessionConfig(buildSessionConfigView(interview))
                .currentQuestion(findCurrentQuestion(questions))
                .regularQuestionCount(interview.getRegularQuestionCount())
                .submittedAnswers(mapper.toSubmittedAnswerResponses(answers))
                .serverTime(java.time.OffsetDateTime.now())
                .questionDeadline(interview.getQuestionDeadline())
                .interviewDeadline(interview.getInterviewDeadline())
                .questions(mapper.toQuestionResponses(questions))
                .lastError(InterviewMapper.toApiErrorResponse(interview))
                .decisions(mapper.toDecisionTraceResponses(decisions))
                .generationTrace(List.of())
                .build();
    }

    // ===== Result assembly =====
    public InterviewResultResponse assembleResult(
            Interview interview,
            List<InterviewQuestion> questions,
            List<InterviewAnswer> answers,
            List<InterviewReflection> reflections,
            List<InterviewDecision> decisions,
            List<InterviewFeedback> feedback) {

        return InterviewResultResponse.builder()
                .interviewId(interview.getInterviewUuid())
                .outcome(interview.getStatus().name())
                .score(null)
                .assessments(buildAssessments())
                .feedback(buildFeedback(feedback))
                .questions(mapper.toQuestionResponses(questions))
                .submittedAnswers(mapper.toSubmittedAnswerResponses(answers))
                .decisions(mapper.toDecisionTraceResponses(decisions))
                .preReflections(List.of())
                .reflections(mapper.toReflectionItemResponses(reflections))
                .reflectionSubmitted(!reflections.isEmpty())
                .practiceFeedback(buildPracticeFeedback())
                .finalFeedback(buildFinalFeedback(feedback))
                .build();
    }

    // ===== Private helper methods — domain logic belongs here =====
    private PersonaViewResponse buildPersonaView() {
        return PersonaViewResponse.builder()
                .personaId(UUID.randomUUID())
                .role("interviewer")
                .fictional(true)
                .objective("Conduct a structured interview")
                .tone(List.of("professional", "encouraging"))
                .questioningStyle(List.of("behavioral", "situational"))
                .competencyPriority(List.of("problem_solving", "communication"))
                .clarificationStyle("Ask for specific examples")
                .build();
    }

    private SessionConfigViewResponse buildSessionConfigView(Interview interview) {
        return SessionConfigViewResponse.builder()
                .maxRegular(interview.getMaxRegular())
                .maxFollowups(interview.getMaxFollowups())
                .durationSeconds(interview.getDurationSeconds())
                .contextPolicy(interview.getContextPolicy())
                .supervisorStyle(interview.getSupervisorStyle())
                .build();
    }

    private QuestionResponse findCurrentQuestion(List<InterviewQuestion> questions) {
        return questions.stream()
                .filter(q -> q.getKind() == InterviewQuestion.QuestionKind.REGULAR)
                .findFirst()
                .map(mapper::mapQuestionForAssembler)
                .orElse(null);
    }

    private List<CompetencyAssessmentResponse> buildAssessments() {
        return List.of();
    }

    private FeedbackResponse buildFeedback(List<InterviewFeedback> feedback) {
        if (feedback.isEmpty()) {
            return null;
        }
        return FeedbackResponse.builder()
                .strengths(List.of())
                .weaknesses(List.of())
                .improvedAnswer("")
                .nextAction("")
                .build();
    }

    private List<PracticeFeedbackResponse> buildPracticeFeedback() {
        return List.of();
    }

    private FinalFeedbackStateResponse buildFinalFeedback(List<InterviewFeedback> feedback) {
        return FinalFeedbackStateResponse.builder()
                .status("NOT_REQUESTED")
                .build();
    }
}
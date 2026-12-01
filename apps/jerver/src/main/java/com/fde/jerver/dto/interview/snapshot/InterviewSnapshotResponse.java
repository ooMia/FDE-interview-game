package com.fde.jerver.dto.interview.snapshot;

import java.time.OffsetDateTime;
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
public class InterviewSnapshotResponse {

    private UUID interviewId;
    private UUID profileId;
    private String profileVersion;
    private String status;
    private PersonaViewResponse persona;
    private SessionConfigViewResponse sessionConfig;
    private QuestionResponse currentQuestion;
    private Integer regularQuestionCount;
    private List<SubmittedAnswerResponse> submittedAnswers;
    private OffsetDateTime serverTime;
    private OffsetDateTime questionDeadline;
    private OffsetDateTime interviewDeadline;
    private List<QuestionResponse> questions;
    private ApiErrorResponse lastError;
    private List<DecisionTraceResponse> decisions;
    private List<GenerationTraceResponse> generationTrace;
}

package com.fde.jerver.dto;

import java.util.List;
import java.util.UUID;

import com.fde.jerver.dto.interview.snapshot.DecisionTraceResponse;
import com.fde.jerver.dto.interview.snapshot.QuestionResponse;
import com.fde.jerver.dto.interview.snapshot.SubmittedAnswerResponse;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class InterviewResultResponse {

    private UUID interviewId;
    private String outcome;
    private Double score;
    private List<CompetencyAssessmentResponse> assessments;
    private FeedbackResponse feedback;
    private List<QuestionResponse> questions;
    private List<SubmittedAnswerResponse> submittedAnswers;
    private List<DecisionTraceResponse> decisions;
    private List<String> preReflections;
    private List<ReflectionItemResponse> reflections;
    private Boolean reflectionSubmitted;
    private List<PracticeFeedbackResponse> practiceFeedback;
    private FinalFeedbackStateResponse finalFeedback;
}
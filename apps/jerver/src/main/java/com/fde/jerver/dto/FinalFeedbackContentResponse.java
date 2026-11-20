package com.fde.jerver.dto;

import java.util.List;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class FinalFeedbackContentResponse {

    private String summary;
    private List<AnswerReviewResponse> reviews;
    private List<FeedbackPointResponse> strengths;
    private List<FeedbackPointResponse> improvements;
    private List<FeedbackPointResponse> nextSteps;
    private List<String> limitations;
}
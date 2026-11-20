package com.fde.jerver.service;

import java.util.List;
import java.util.UUID;

import com.fde.jerver.dto.AnswerSubmitRequest;
import com.fde.jerver.dto.InterviewCreateRequest;
import com.fde.jerver.dto.InterviewResultResponse;
import com.fde.jerver.dto.InterviewSummaryResponse;
import com.fde.jerver.dto.ReflectionSubmitRequest;
import com.fde.jerver.dto.ResumeRequest;
import com.fde.jerver.dto.interview.snapshot.InterviewSnapshotResponse;

public interface InterviewService {

    List<InterviewSummaryResponse> listInterviews();

    InterviewSnapshotResponse createInterview(InterviewCreateRequest request);

    InterviewSnapshotResponse getInterview(UUID interviewId);

    InterviewSnapshotResponse submitAnswer(UUID interviewId, AnswerSubmitRequest request);

    InterviewSnapshotResponse resumeInterview(UUID interviewId, ResumeRequest request);

    InterviewSnapshotResponse retryInterview(UUID interviewId);

    InterviewSnapshotResponse interruptInterview(UUID interviewId);

    InterviewResultResponse getResult(UUID interviewId);

    InterviewResultResponse submitReflections(UUID interviewId, ReflectionSubmitRequest request);

    InterviewResultResponse generateFeedback(UUID interviewId);

    void deleteInterview(UUID interviewId);

    InterviewSnapshotResponse exportInterview(UUID interviewId);
}
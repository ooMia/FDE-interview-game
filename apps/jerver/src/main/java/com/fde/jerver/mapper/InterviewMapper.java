package com.fde.jerver.mapper;

import java.util.List;

import org.mapstruct.Mapper;
import org.mapstruct.Mapping;
import org.mapstruct.Named;

import com.fde.jerver.domain.Interview;
import com.fde.jerver.domain.InterviewAnswer;
import com.fde.jerver.domain.InterviewDecision;
import com.fde.jerver.domain.InterviewQuestion;
import com.fde.jerver.domain.InterviewReflection;
import com.fde.jerver.dto.InterviewSummaryResponse;
import com.fde.jerver.dto.ReflectionItemResponse;
import com.fde.jerver.dto.interview.snapshot.ApiErrorResponse;
import com.fde.jerver.dto.interview.snapshot.DecisionTraceResponse;
import com.fde.jerver.dto.interview.snapshot.QuestionResponse;
import com.fde.jerver.dto.interview.snapshot.SubmittedAnswerResponse;

@Mapper(componentModel = "spring")
public interface InterviewMapper {

    // ===== Simple 1:1 mappings — MapStruct generates these automatically =====
    @Mapping(target = "company", ignore = true)
    @Mapping(target = "title", ignore = true)
    @Mapping(target = "interviewId", source = "interviewUuid")
    InterviewSummaryResponse toSummaryResponse(Interview interview);

    @Mapping(target = "bases", expression = "java(java.util.List.of())")
    QuestionResponse toQuestionResponse(InterviewQuestion question);

    List<QuestionResponse> toQuestionResponses(List<InterviewQuestion> questions);

    SubmittedAnswerResponse toSubmittedAnswerResponse(InterviewAnswer answer);

    List<SubmittedAnswerResponse> toSubmittedAnswerResponses(List<InterviewAnswer> answers);

    @Mapping(target = "bases", expression = "java(java.util.List.of())")
    DecisionTraceResponse toDecisionTraceResponse(InterviewDecision decision);

    List<DecisionTraceResponse> toDecisionTraceResponses(List<InterviewDecision> decisions);

    ReflectionItemResponse toReflectionItemResponse(InterviewReflection reflection);

    List<ReflectionItemResponse> toReflectionItemResponses(List<InterviewReflection> reflections);

    // ===== Helper for Assembler — explicitly named to avoid ambiguity =====
    @Named("mapQuestionForAssembler")
    @Mapping(target = "bases", expression = "java(java.util.List.of())")
    QuestionResponse mapQuestionForAssembler(InterviewQuestion question);

    @Named("toApiErrorResponse")
    static ApiErrorResponse toApiErrorResponse(Interview interview) {
        if (interview.getLastError() == null) {
            return null;
        }
        return ApiErrorResponse.builder()
                .code("interview_error")
                .message(interview.getLastError())
                .build();
    }
}
package com.fde.jerver.dto;

import java.util.UUID;

import com.fde.jerver.dto.interview.snapshot.ApiErrorResponse;

public class FinalFeedbackStateResponse {

    private String status;
    private FinalFeedbackContentResponse content;
    private ApiErrorResponse error;
    private UUID requestId;

    public FinalFeedbackStateResponse() {
    }

    public FinalFeedbackStateResponse(String status, FinalFeedbackContentResponse content, ApiErrorResponse error,
            UUID requestId) {
        this.status = status;
        this.content = content;
        this.error = error;
        this.requestId = requestId;
    }

    public String getStatus() {
        return status;
    }

    public void setStatus(String status) {
        this.status = status;
    }

    public FinalFeedbackContentResponse getContent() {
        return content;
    }

    public void setContent(FinalFeedbackContentResponse content) {
        this.content = content;
    }

    public ApiErrorResponse getError() {
        return error;
    }

    public void setError(ApiErrorResponse error) {
        this.error = error;
    }

    public UUID getRequestId() {
        return requestId;
    }

    public void setRequestId(UUID requestId) {
        this.requestId = requestId;
    }

    public static Builder builder() {
        return new Builder();
    }

    public static class Builder {
        private String status;
        private FinalFeedbackContentResponse content;
        private ApiErrorResponse error;
        private UUID requestId;

        public Builder status(String status) {
            this.status = status;
            return this;
        }

        public Builder content(FinalFeedbackContentResponse content) {
            this.content = content;
            return this;
        }

        public Builder error(ApiErrorResponse error) {
            this.error = error;
            return this;
        }

        public Builder requestId(UUID requestId) {
            this.requestId = requestId;
            return this;
        }

        public FinalFeedbackStateResponse build() {
            return new FinalFeedbackStateResponse(status, content, error, requestId);
        }
    }
}
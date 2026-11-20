package com.fde.jerver.exception;

import java.time.OffsetDateTime;
import java.util.UUID;

import com.fasterxml.jackson.annotation.JsonInclude;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@JsonInclude(JsonInclude.Include.NON_NULL)
public class ApiError {

    private String code;
    private String message;
    private UUID requestId;
    private boolean retryable;
    private OffsetDateTime timestamp;

    public static ApiError of(String code, String message) {
        return ApiError.builder()
                .code(code)
                .message(message)
                .timestamp(OffsetDateTime.now())
                .build();
    }

    public static ApiError of(String code, String message, UUID requestId) {
        return ApiError.builder()
                .code(code)
                .message(message)
                .requestId(requestId)
                .timestamp(OffsetDateTime.now())
                .build();
    }

    public static ApiError of(String code, String message, UUID requestId, boolean retryable) {
        return ApiError.builder()
                .code(code)
                .message(message)
                .requestId(requestId)
                .retryable(retryable)
                .timestamp(OffsetDateTime.now())
                .build();
    }
}
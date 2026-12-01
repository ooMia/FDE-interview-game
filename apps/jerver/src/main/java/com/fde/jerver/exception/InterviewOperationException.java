package com.fde.jerver.exception;

import lombok.Getter;

@Getter
public class InterviewOperationException extends RuntimeException {

    private final String code;
    private final int statusCode;
    private final boolean missing;

    public InterviewOperationException(String code, String message, int statusCode, boolean missing) {
        super(message);
        this.code = code;
        this.statusCode = statusCode;
        this.missing = missing;
    }

    public static InterviewOperationException notFound(String message) {
        return new InterviewOperationException("not_found", message, 404, true);
    }

    public static InterviewOperationException conflict(String message) {
        return new InterviewOperationException("conflict", message, 409, false);
    }

    public static InterviewOperationException notImplemented(String message) {
        return new InterviewOperationException("not_implemented", message, 501, false);
    }
}

package com.fde.jerver.exception;

import lombok.Getter;

@Getter
public class ModelGatewayException extends RuntimeException {

    private final int statusCode;
    private final boolean retryable;

    public ModelGatewayException(String message, int statusCode, boolean retryable) {
        super(message);
        this.statusCode = statusCode;
        this.retryable = retryable;
    }

    public ModelGatewayException(String message, Throwable cause, int statusCode, boolean retryable) {
        super(message, cause);
        this.statusCode = statusCode;
        this.retryable = retryable;
    }

    public static ModelGatewayException badGateway(String message) {
        return new ModelGatewayException(message, 502, true);
    }

    public static ModelGatewayException unavailable(String message) {
        return new ModelGatewayException(message, 503, true);
    }

    public static ModelGatewayException timeout(String message) {
        return new ModelGatewayException(message, 504, true);
    }
}

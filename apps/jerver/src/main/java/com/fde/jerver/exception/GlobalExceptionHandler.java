package com.fde.jerver.exception;

import java.util.UUID;
import java.util.stream.Collectors;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.context.request.WebRequest;

@Slf4j
@RestControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(InterviewOperationException.class)
    public ResponseEntity<ApiError> handleInterviewOperation(InterviewOperationException ex, WebRequest request) {
        UUID requestId = extractRequestId(request);
        log.warn(
                "Interview operation error: code={}, message={}, requestId={}",
                ex.getCode(),
                ex.getMessage(),
                requestId);
        return ResponseEntity.status(ex.getStatusCode()).body(ApiError.of(ex.getCode(), ex.getMessage(), requestId));
    }

    @ExceptionHandler(StorageUnavailableException.class)
    public ResponseEntity<ApiError> handleStorageUnavailable(StorageUnavailableException ex, WebRequest request) {
        UUID requestId = extractRequestId(request);
        log.error("Storage unavailable: {}", ex.getMessage(), ex);
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE)
                .body(ApiError.of("storage_unavailable", ex.getMessage(), requestId, true));
    }

    @ExceptionHandler(ProfileCatalogUnavailableException.class)
    public ResponseEntity<ApiError> handleProfileCatalogUnavailable(
            ProfileCatalogUnavailableException ex, WebRequest request) {
        UUID requestId = extractRequestId(request);
        log.error("Profile catalog unavailable: {}", ex.getMessage(), ex);
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE)
                .body(ApiError.of("profile_unavailable", "Profile catalog is unavailable.", requestId, true));
    }

    @ExceptionHandler(ModelGatewayException.class)
    public ResponseEntity<ApiError> handleModelGateway(ModelGatewayException ex, WebRequest request) {
        UUID requestId = extractRequestId(request);
        log.error(
                "Model gateway error: status={}, message={}, requestId={}",
                ex.getStatusCode(),
                ex.getMessage(),
                requestId);
        return ResponseEntity.status(ex.getStatusCode())
                .body(ApiError.of("model_gateway_error", ex.getMessage(), requestId, ex.isRetryable()));
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ApiError> handleValidation(MethodArgumentNotValidException ex, WebRequest request) {
        UUID requestId = extractRequestId(request);
        String message = ex.getBindingResult().getFieldErrors().stream()
                .map(fieldError -> fieldError.getDefaultMessage())
                .collect(Collectors.joining("; "));
        log.warn("Validation error: {}, requestId={}", message, requestId);
        return ResponseEntity.badRequest().body(ApiError.of("validation_error", message, requestId));
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ApiError> handleGeneric(Exception ex, WebRequest request) {
        UUID requestId = extractRequestId(request);
        log.error("Unexpected error: requestId={}", requestId, ex);
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(ApiError.of("internal_error", "An unexpected error occurred", requestId, false));
    }

    private UUID extractRequestId(WebRequest request) {
        String header = request.getHeader("X-Request-ID");
        if (header != null) {
            try {
                return UUID.fromString(header);
            } catch (IllegalArgumentException ignored) {
            }
        }
        return UUID.randomUUID();
    }
}

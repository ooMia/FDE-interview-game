package com.fde.jerver.exception;

public class ProfileCatalogUnavailableException extends RuntimeException {

    public ProfileCatalogUnavailableException(String message) {
        super(message);
    }

    public ProfileCatalogUnavailableException(String message, Throwable cause) {
        super(message, cause);
    }
}

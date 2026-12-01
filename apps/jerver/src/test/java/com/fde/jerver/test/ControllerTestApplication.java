package com.fde.jerver.test;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Test-specific SpringBootApplication for controller slice tests.
 * Excludes JPA and DataSource auto-configuration via properties.
 * In a separate package to avoid being picked up by main application scan.
 */
@SpringBootApplication
public class ControllerTestApplication {

    public static void main(String[] args) {
        SpringApplication.run(ControllerTestApplication.class, args);
    }
}

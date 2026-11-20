package com.fde.jerver.config;

import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Profile;
import org.testcontainers.postgresql.PostgreSQLContainer;

/**
 * Testcontainers PostgreSQL configuration for integration tests.
 * Uses @ServiceConnection to auto-configure Spring DataSource from container.
 * Follows Spring Boot official Testcontainers patterns.
 * Only loaded when "integration-test" profile is active.
 */
@Profile("integration-test")
@TestConfiguration
class TestConfig {

    @Bean
    @ServiceConnection
    PostgreSQLContainer postgreSQLContainer() {
        return new PostgreSQLContainer("postgres:19-alpine")
                .withDatabaseName("jerver_test")
                .withUsername("test")
                .withPassword("test");
    }
}
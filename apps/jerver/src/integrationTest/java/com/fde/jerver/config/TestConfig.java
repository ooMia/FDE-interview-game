package com.fde.jerver.config;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.testcontainers.postgresql.PostgreSQLContainer;

/**
 * Test configuration for Testcontainers PostgreSQL.
 * Used by @SpringBootTest integration tests.
 * Gated by "spring.profiles.active=integration-test" to avoid loading in @WebMvcTest slice tests.
 */
@ConditionalOnProperty(name = "spring.profiles.active", havingValue = "integration-test")
@Configuration
class TestConfig {

    @Bean
    @ServiceConnection
    PostgreSQLContainer postgreSQLContainer() {
        return new PostgreSQLContainer("postgres:16")
                .withDatabaseName("jerver_test")
                .withUsername("test")
                .withPassword("test");
    }
}
package com.fde.jerver.config;

import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.testcontainers.postgresql.PostgreSQLContainer;

/**
 * Test configuration for Testcontainers PostgreSQL.
 * Used by @SpringBootTest integration tests.
 */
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
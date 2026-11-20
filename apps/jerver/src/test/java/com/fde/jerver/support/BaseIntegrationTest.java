package com.fde.jerver.support;

import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import org.testcontainers.postgresql.PostgreSQLContainer;

/**
 * Base integration test class using Spring Boot official Testcontainers
 * patterns.
 * Uses @Testcontainers, @Container + @ServiceConnection for auto-configuration.
 * No manual DynamicPropertySource needed - @ServiceConnection handles it.
 */
@Testcontainers
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
public abstract class BaseIntegrationTest {

    @Container
    @ServiceConnection
    protected static final PostgreSQLContainer POSTGRES = new PostgreSQLContainer("postgres:19-alpine")
            .withDatabaseName("testdb")
            .withUsername("test")
            .withPassword("test");
    static {
        POSTGRES.withReuse(true);
    }
}
package com.fde.jerver.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.util.ReflectionTestUtils.setField;

import com.fde.jerver.dto.RuntimeProviderViewResponse;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

class RuntimeServiceTest {

    private final RuntimeServiceImpl runtimeService = new RuntimeServiceImpl();

    @Test
    @DisplayName("Returns configured primary and fallback model settings")
    void shouldReturnRuntimeConfig() {
        setField(runtimeService, "ollamaProbeModel", "probe-model");
        setField(runtimeService, "groqModel", "fallback-model");
        setField(runtimeService, "groqConfigured", true);

        RuntimeProviderViewResponse result = runtimeService.getRuntime();

        assertThat(result.getPrimaryProvider()).isEqualTo("ollama");
        assertThat(result.getPrimaryModel()).isEqualTo("probe-model");
        assertThat(result.getFallbackProvider()).isEqualTo("groq");
        assertThat(result.getFallbackModel()).isEqualTo("fallback-model");
        assertThat(result.getFallbackConfigured()).isTrue();
        assertThat(result.getPolicy()).isEqualTo("ollama-first-groq-fallback");
        assertThat(result.getMaxDurationSeconds()).isEqualTo(900);
    }
}

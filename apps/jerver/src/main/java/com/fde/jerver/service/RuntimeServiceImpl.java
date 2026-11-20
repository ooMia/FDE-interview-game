package com.fde.jerver.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import com.fde.jerver.dto.RuntimeProviderViewResponse;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;

@Slf4j
@Service
@RequiredArgsConstructor
public class RuntimeServiceImpl implements RuntimeService {

    @Value("${app.ollama.probe-model:llama3.1:8b}")
    private String ollamaProbeModel;

    @Value("${app.groq.model:llama3-8b-8192}")
    private String groqModel;

    @Value("${app.groq.configured:false}")
    private boolean groqConfigured;

    @Override
    public RuntimeProviderViewResponse getRuntime() {
        return RuntimeProviderViewResponse.builder()
                .primaryModel(ollamaProbeModel)
                .fallbackModel(groqModel)
                .fallbackConfigured(groqConfigured)
                .build();
    }
}
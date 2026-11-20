package com.fde.jerver.service;

import org.springframework.stereotype.Service;

import com.fde.jerver.dto.ModelDetailResponse;
import com.fde.jerver.dto.ModelListResponse;
import com.fde.jerver.dto.ModelShowRequest;
import com.fde.jerver.exception.ModelGatewayException;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;

@Slf4j
@Service
@RequiredArgsConstructor
public class ModelServiceImpl implements ModelService {

    // TODO: Inject Ollama gateway client
    // private final OllamaGateway ollamaGateway;

    @Override
    public ModelListResponse listModels() {
        log.debug("Listing models from Ollama");
        // TODO: Call Ollama gateway
        throw ModelGatewayException.unavailable("Model gateway not yet implemented");
    }

    @Override
    public ModelDetailResponse showModel(ModelShowRequest request) {
        log.debug("Showing model: {}", request.getName());
        // TODO: Call Ollama gateway
        throw ModelGatewayException.unavailable("Model gateway not yet implemented");
    }
}
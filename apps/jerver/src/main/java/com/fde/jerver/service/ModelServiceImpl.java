package com.fde.jerver.service;

import com.fde.jerver.dto.ModelDetailResponse;
import com.fde.jerver.dto.ModelListResponse;
import com.fde.jerver.dto.ModelShowRequest;
import com.fde.jerver.gateway.OllamaGateway;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

@Slf4j
@Service
@RequiredArgsConstructor
public class ModelServiceImpl implements ModelService {

    private final OllamaGateway ollamaGateway;

    @Override
    public ModelListResponse listModels() {
        log.debug("Listing models from Ollama");
        return ollamaGateway.listModels().block();
    }

    @Override
    public ModelDetailResponse showModel(ModelShowRequest request) {
        log.debug("Showing model: {}", request.getName());
        return ollamaGateway.showModel(request).block();
    }
}

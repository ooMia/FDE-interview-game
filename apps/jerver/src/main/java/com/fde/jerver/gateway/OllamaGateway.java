package com.fde.jerver.gateway;

import com.fde.jerver.dto.ModelDetailResponse;
import com.fde.jerver.dto.ModelListResponse;
import com.fde.jerver.dto.ModelShowRequest;
import reactor.core.publisher.Mono;

public interface OllamaGateway {

    Mono<ModelListResponse> listModels();

    Mono<ModelDetailResponse> showModel(ModelShowRequest request);

    Mono<ModelExecutionResult> executeChat(ModelExecutionRequest request);
}

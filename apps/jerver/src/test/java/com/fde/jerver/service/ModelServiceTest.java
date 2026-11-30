package com.fde.jerver.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.fde.jerver.dto.ModelDetailResponse;
import com.fde.jerver.dto.ModelListResponse;
import com.fde.jerver.dto.ModelShowRequest;
import com.fde.jerver.exception.ModelGatewayException;
import com.fde.jerver.gateway.OllamaGateway;
import java.util.List;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import reactor.core.publisher.Mono;

@ExtendWith(MockitoExtension.class)
class ModelServiceTest {

    @Mock
    private OllamaGateway ollamaGateway;

    @InjectMocks
    private ModelServiceImpl modelService;

    @Test
    @DisplayName("Returns models from the gateway")
    void shouldReturnModelList() {
        ModelListResponse expected = ModelListResponse.builder()
                .models(List.of(ModelDetailResponse.builder().name("model-a").build()))
                .build();
        when(ollamaGateway.listModels()).thenReturn(Mono.just(expected));

        assertThat(modelService.listModels()).isSameAs(expected);
    }

    @Test
    @DisplayName("Propagates model-list gateway failures")
    void shouldPropagateGatewayUnavailable() {
        ModelGatewayException failure = ModelGatewayException.unavailable("Gateway unavailable");
        when(ollamaGateway.listModels()).thenReturn(Mono.error(failure));

        assertThatThrownBy(modelService::listModels).isSameAs(failure);
    }

    @Test
    @DisplayName("Returns model details from the gateway")
    void shouldReturnDetailWhenFound() {
        ModelShowRequest request = ModelShowRequest.builder().name("model-a").build();
        ModelDetailResponse expected =
                ModelDetailResponse.builder().name("model-a").build();
        when(ollamaGateway.showModel(request)).thenReturn(Mono.just(expected));

        assertThat(modelService.showModel(request)).isSameAs(expected);
        verify(ollamaGateway).showModel(request);
    }

    @Test
    @DisplayName("Propagates model lookup failures")
    void shouldPropagateModelNotFound() {
        ModelShowRequest request =
                ModelShowRequest.builder().name("missing-model").build();
        ModelGatewayException failure = new ModelGatewayException("Model not found", 404, false);
        when(ollamaGateway.showModel(request)).thenReturn(Mono.error(failure));

        assertThatThrownBy(() -> modelService.showModel(request)).isSameAs(failure);
    }
}

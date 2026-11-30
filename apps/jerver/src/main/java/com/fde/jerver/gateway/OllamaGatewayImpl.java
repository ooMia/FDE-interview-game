package com.fde.jerver.gateway;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.fde.jerver.dto.GenerationMetricsResponse;
import com.fde.jerver.dto.ModelDetailResponse;
import com.fde.jerver.dto.ModelListResponse;
import com.fde.jerver.dto.ModelShowRequest;
import com.fde.jerver.exception.ModelGatewayException;
import java.time.Duration;
import java.util.Map;
import java.util.UUID;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.ClientResponse;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Mono;
import reactor.util.retry.Retry;

@Slf4j
@Component
@RequiredArgsConstructor
public class OllamaGatewayImpl implements OllamaGateway {

    private final WebClient webClient;
    private final ObjectMapper objectMapper;

    @Value("${app.ollama.probe-model:llama3.2}")
    private String defaultModel;

    @Value("${app.ollama.generation-timeout-seconds:120}")
    private int generationTimeoutSeconds;

    @Value("${app.ollama.http-timeout-seconds:10}")
    private int httpTimeoutSeconds;

    @Override
    public Mono<ModelListResponse> listModels() {
        log.debug("Listing models from Ollama");
        return webClient
                .get()
                .uri("/api/tags")
                .retrieve()
                .onStatus(
                        status -> status.is4xxClientError() || status.is5xxServerError(),
                        response -> handleError(response, "listModels"))
                .bodyToMono(ModelListResponse.class)
                .timeout(Duration.ofSeconds(httpTimeoutSeconds))
                .retryWhen(Retry.backoff(3, Duration.ofSeconds(1))
                        .filter(throwable -> throwable instanceof ModelGatewayException
                                && ((ModelGatewayException) throwable).isRetryable()));
    }

    @Override
    public Mono<ModelDetailResponse> showModel(ModelShowRequest request) {
        log.debug("Showing model: {}", request.getName());
        Map<String, Object> body = Map.of("name", request.getName());
        return webClient
                .post()
                .uri("/api/show")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(body)
                .retrieve()
                .onStatus(
                        status -> status.is4xxClientError() || status.is5xxServerError(),
                        response -> handleError(response, "showModel"))
                .bodyToMono(ModelDetailResponse.class)
                .timeout(Duration.ofSeconds(httpTimeoutSeconds))
                .retryWhen(Retry.backoff(3, Duration.ofSeconds(1))
                        .filter(throwable -> throwable instanceof ModelGatewayException
                                && ((ModelGatewayException) throwable).isRetryable()));
    }

    @Override
    public Mono<ModelExecutionResult> executeChat(ModelExecutionRequest request) {
        log.debug("Executing chat for model: {}", request.getModel());

        // Build Ollama chat request
        Map<String, Object> ollamaRequest = buildOllamaRequest(request);

        Duration timeout = Duration.ofSeconds(generationTimeoutSeconds);

        return webClient
                .post()
                .uri("/api/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(ollamaRequest)
                .retrieve()
                .onStatus(
                        status -> status.is4xxClientError() || status.is5xxServerError(),
                        response -> handleError(response, "executeChat"))
                .bodyToMono(String.class)
                .timeout(timeout)
                .flatMap(this::parseOllamaResponse)
                .retryWhen(Retry.backoff(3, Duration.ofSeconds(1))
                        .filter(throwable -> throwable instanceof ModelGatewayException
                                && ((ModelGatewayException) throwable).isRetryable()));
    }

    private Map<String, Object> buildOllamaRequest(ModelExecutionRequest request) {
        ObjectNode requestNode = objectMapper.createObjectNode();
        requestNode.put("model", request.getModel());
        requestNode.put("stream", false);

        // Messages
        if (request.getMessages() != null && !request.getMessages().isEmpty()) {
            var messagesArray = objectMapper.createArrayNode();
            for (ChatMessage msg : request.getMessages()) {
                ObjectNode msgNode = objectMapper.createObjectNode();
                msgNode.put("role", msg.getRole());
                msgNode.put("content", msg.getContent());
                if (msg.getThinking() != null) {
                    msgNode.put("thinking", msg.getThinking());
                }
                messagesArray.add(msgNode);
            }
            requestNode.set("messages", messagesArray);
        }

        // Options
        if (request.getOptions() != null) {
            ObjectNode optionsNode = objectMapper.createObjectNode();
            if (request.getOptions().getTemperature() != null) {
                optionsNode.put("temperature", request.getOptions().getTemperature());
            }
            if (request.getOptions().getMaxTokens() != null) {
                optionsNode.put("num_predict", request.getOptions().getMaxTokens());
            }
            if (request.getOptions().getTopP() != null) {
                optionsNode.put("top_p", request.getOptions().getTopP());
            }
            if (request.getOptions().getSeed() != null) {
                optionsNode.put("seed", request.getOptions().getSeed());
            }
            if (optionsNode.size() > 0) {
                requestNode.set("options", optionsNode);
            }
        }

        // Format (JSON Schema)
        if (request.getFormat() != null) {
            requestNode.set("format", objectMapper.valueToTree(request.getFormat()));
        }

        // Think
        if (request.getThink() != null) {
            if (request.getThink()) {
                requestNode.put("think", true);
            } else {
                requestNode.put("think", false);
            }
        }

        // Expose thinking
        if (request.getExposeThinking() != null) {
            requestNode.put("expose_thinking", request.getExposeThinking());
        }

        // Keep alive
        if (request.getKeepAlive() != null) {
            requestNode.put("keep_alive", request.getKeepAlive());
        }

        return objectMapper.convertValue(requestNode, new TypeReference<Map<String, Object>>() {});
    }

    private Mono<ModelExecutionResult> parseOllamaResponse(String responseBody) {
        try {
            JsonNode root = objectMapper.readTree(responseBody);

            // Check for done and done_reason
            boolean done = root.path("done").asBoolean(false);
            String doneReason = root.path("done_reason").asText();

            if (!done || !"stop".equals(doneReason)) {
                return Mono.error(new ModelGatewayException("Model generation incomplete: " + doneReason, 502, false));
            }

            // Extract message
            JsonNode messageNode = root.path("message");
            String content = messageNode.path("content").asText("");
            String thinking = messageNode.path("thinking").asText(null);

            // Parse structured output if format was provided
            Map<String, Object> value = null;
            if (content != null && !content.isEmpty()) {
                try {
                    JsonNode contentNode = objectMapper.readTree(content);
                    if (contentNode.isObject()) {
                        value = objectMapper.convertValue(contentNode, new TypeReference<Map<String, Object>>() {});
                    }
                } catch (Exception e) {
                    // Content is not JSON, leave value as null
                    log.debug("Response content is not valid JSON: {}", e.getMessage());
                }
            }

            // Extract metrics
            GenerationMetricsResponse metrics = GenerationMetricsResponse.builder()
                    .totalDuration(root.path("total_duration").asLong(0))
                    .loadDuration(root.path("load_duration").asLong(0))
                    .promptEvalCount((long) root.path("prompt_eval_count").asInt(0))
                    .promptEvalDuration(root.path("prompt_eval_duration").asLong(0))
                    .evalCount((long) root.path("eval_count").asInt(0))
                    .evalDuration(root.path("eval_duration").asLong(0))
                    .build();

            // Raw response deep copy
            Map<String, Object> rawResponse =
                    objectMapper.convertValue(root, new TypeReference<Map<String, Object>>() {});

            // Remove thinking from raw response if exposeThinking was false
            // (handled by caller based on request.exposeThinking)

            ModelExecutionResult result = ModelExecutionResult.builder()
                    .requestId(UUID.randomUUID()) // Will be overridden by caller
                    .value(value)
                    .content(content)
                    .thinking(thinking)
                    .rawResponse(rawResponse)
                    .metrics(metrics)
                    .build();

            return Mono.just(result);

        } catch (Exception e) {
            log.error("Failed to parse Ollama response", e);
            return Mono.error(new ModelGatewayException("Invalid Ollama response: " + e.getMessage(), 502, false));
        }
    }

    private Mono<? extends Throwable> handleError(ClientResponse response, String operation) {
        return response.bodyToMono(String.class).flatMap(body -> {
            int statusCode = response.statusCode().value();
            log.error("Ollama {} failed with status {}: {}", operation, statusCode, body);

            if (statusCode == 404) {
                return Mono.error(new ModelGatewayException("Model not found", 404, false));
            }
            if (statusCode == 429 || statusCode == 503) {
                return Mono.error(new ModelGatewayException("Ollama overloaded", 503, true));
            }
            if (statusCode >= 500) {
                return Mono.error(new ModelGatewayException("Ollama server error", 502, true));
            }
            return Mono.error(new ModelGatewayException("Ollama request failed: " + body, 502, false));
        });
    }
}

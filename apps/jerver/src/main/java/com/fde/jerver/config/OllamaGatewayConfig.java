package com.fde.jerver.config;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fde.jerver.gateway.OllamaGateway;
import com.fde.jerver.gateway.OllamaGatewayImpl;
import java.time.Duration;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.reactive.ReactorClientHttpConnector;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.netty.http.client.HttpClient;

@Configuration
@RequiredArgsConstructor
public class OllamaGatewayConfig {

    @Value("${app.ollama.base-url:http://localhost:11434}")
    private String ollamaBaseUrl;

    @Value("${app.ollama.http-timeout-seconds:10}")
    private int httpTimeoutSeconds;

    private final ObjectMapper objectMapper;

    @Bean
    public WebClient ollamaWebClient() {
        HttpClient httpClient = HttpClient.create()
                .responseTimeout(Duration.ofSeconds(httpTimeoutSeconds))
                .option(io.netty.channel.ChannelOption.CONNECT_TIMEOUT_MILLIS, httpTimeoutSeconds * 1000);

        return WebClient.builder()
                .baseUrl(ollamaBaseUrl)
                .defaultHeader("Content-Type", "application/json")
                .clientConnector(new ReactorClientHttpConnector(httpClient))
                .build();
    }

    @Bean
    public OllamaGateway ollamaGateway(WebClient ollamaWebClient) {
        return new OllamaGatewayImpl(ollamaWebClient, objectMapper);
    }
}

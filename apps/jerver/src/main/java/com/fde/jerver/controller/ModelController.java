package com.fde.jerver.controller;

import com.fde.jerver.dto.ModelDetailResponse;
import com.fde.jerver.dto.ModelListResponse;
import com.fde.jerver.dto.ModelShowRequest;
import com.fde.jerver.exception.ApiError;
import com.fde.jerver.service.ModelService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.media.Content;
import io.swagger.v3.oas.annotations.media.Schema;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import io.swagger.v3.oas.annotations.responses.ApiResponses;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/models")
@Tag(name = "Models", description = "Model management via Ollama")
public class ModelController {

    private static final Logger log = LoggerFactory.getLogger(ModelController.class);
    private final ModelService modelService;

    public ModelController(ModelService modelService) {
        this.modelService = modelService;
    }

    @Operation(summary = "List available models")
    @ApiResponses({
        @ApiResponse(responseCode = "200", description = "List of models"),
        @ApiResponse(
                responseCode = "502",
                description = "Bad gateway",
                content = @Content(schema = @Schema(implementation = ApiError.class))),
        @ApiResponse(
                responseCode = "503",
                description = "Service unavailable",
                content = @Content(schema = @Schema(implementation = ApiError.class))),
        @ApiResponse(
                responseCode = "504",
                description = "Gateway timeout",
                content = @Content(schema = @Schema(implementation = ApiError.class)))
    })
    @GetMapping
    public ResponseEntity<ModelListResponse> listModels() {
        log.debug("Listing models");
        return ResponseEntity.ok(modelService.listModels());
    }

    @Operation(summary = "Show model details")
    @ApiResponses({
        @ApiResponse(responseCode = "200", description = "Model details"),
        @ApiResponse(
                responseCode = "404",
                description = "Model not found",
                content = @Content(schema = @Schema(implementation = ApiError.class))),
        @ApiResponse(responseCode = "502", description = "Bad gateway"),
        @ApiResponse(responseCode = "503", description = "Service unavailable"),
        @ApiResponse(responseCode = "504", description = "Gateway timeout")
    })
    @PostMapping("/show")
    public ResponseEntity<ModelDetailResponse> showModel(@Valid @RequestBody ModelShowRequest request) {
        log.debug("Showing model: {}", request.getName());
        return ResponseEntity.ok(modelService.showModel(request));
    }
}

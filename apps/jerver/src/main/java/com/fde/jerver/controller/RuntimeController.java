package com.fde.jerver.controller;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.fde.jerver.dto.RuntimeProviderViewResponse;
import com.fde.jerver.service.RuntimeService;

@RestController
@RequestMapping("/api")
public class RuntimeController {

    private static final Logger log = LoggerFactory.getLogger(RuntimeController.class);
    private final RuntimeService runtimeService;

    public RuntimeController(RuntimeService runtimeService) {
        this.runtimeService = runtimeService;
    }

    @GetMapping("/runtime")
    public ResponseEntity<RuntimeProviderViewResponse> runtime() {
        log.debug("Getting runtime configuration");
        return ResponseEntity.ok(runtimeService.getRuntime());
    }
}
package com.fde.jerver.dto;

import jakarta.validation.constraints.NotBlank;

public class ModelShowRequest {

    @NotBlank(message = "Model name is required")
    private String name;

    public ModelShowRequest() {
    }

    public ModelShowRequest(String name) {
        this.name = name;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public static Builder builder() {
        return new Builder();
    }

    public static class Builder {
        private String name;

        public Builder name(String name) {
            this.name = name;
            return this;
        }

        public ModelShowRequest build() {
            return new ModelShowRequest(name);
        }
    }
}
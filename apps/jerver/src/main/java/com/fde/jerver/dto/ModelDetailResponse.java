package com.fde.jerver.dto;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class ModelDetailResponse {

    private String name;
    private String modifiedAt;
    private Long size;
    private String digest;
    private ModelDetailsResponse details;
}

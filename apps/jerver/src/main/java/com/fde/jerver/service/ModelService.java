package com.fde.jerver.service;

import com.fde.jerver.dto.ModelDetailResponse;
import com.fde.jerver.dto.ModelListResponse;
import com.fde.jerver.dto.ModelShowRequest;

public interface ModelService {

    ModelListResponse listModels();

    ModelDetailResponse showModel(ModelShowRequest request);
}

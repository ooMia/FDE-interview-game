package com.fde.jerver.dto.interview.snapshot;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class SessionConfigViewResponse {

    private Integer maxRegular;
    private Integer maxFollowups;
    private Integer durationSeconds;
    private String contextPolicy;
    private String supervisorStyle;
}

package com.fde.jerver.integration;

import static org.assertj.core.api.Assertions.assertThat;

import com.fde.jerver.domain.Interview;
import com.fde.jerver.dto.InterviewSummaryResponse;
import com.fde.jerver.repository.InterviewRepository;
import com.fde.jerver.support.BaseIntegrationTest;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.test.web.servlet.client.RestTestClient;

class InterviewPersistenceIntegrationTest extends BaseIntegrationTest {

    @Autowired
    private RestTestClient restTestClient;

    @Autowired
    private InterviewRepository interviewRepository;

    @Test
    @DisplayName("Lists persisted interviews through the HTTP, service, and repository layers")
    void shouldListPersistedInterview() {
        UUID profileId = UUID.randomUUID();
        Interview interview = interviewRepository.saveAndFlush(Interview.builder()
                .profileId(profileId)
                .profileVersion("1.0.0")
                .status(Interview.InterviewStatus.READY)
                .materialsText("Synthetic interview materials")
                .maxRegular(3)
                .maxFollowups(2)
                .durationSeconds(900)
                .contextPolicy("full")
                .supervisorStyle("balanced")
                .regularQuestionCount(0)
                .build());

        restTestClient
                .get()
                .uri("/api/interviews")
                .exchange()
                .expectStatus()
                .isOk()
                .expectBody(InterviewSummaryResponse[].class)
                .value(summaries -> assertThat(summaries).anySatisfy(summary -> {
                    assertThat(summary.getInterviewId()).isEqualTo(interview.getInterviewUuid());
                    assertThat(summary.getProfileId()).isEqualTo(profileId);
                    assertThat(summary.getStatus()).isEqualTo("READY");
                }));
    }
}

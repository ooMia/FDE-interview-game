package com.fde.jerver.repository;

import static org.assertj.core.api.Assertions.assertThat;

import com.fde.jerver.domain.Interview;
import java.time.OffsetDateTime;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;

@DataJpaTest
class InterviewRepositoryTest {

    @Autowired
    private InterviewRepository interviewRepository;

    @Test
    @DisplayName("Finds an interview by its public UUID")
    void shouldFindByInterviewUuid() {
        Interview interview =
                saveInterview(UUID.randomUUID(), Interview.InterviewStatus.READY, null, OffsetDateTime.now());

        assertThat(interviewRepository.findByInterviewUuid(interview.getInterviewUuid()))
                .contains(interview);
    }

    @Test
    @DisplayName("Returns no interview for an unknown public UUID")
    void shouldReturnEmptyWhenInterviewUuidIsMissing() {
        assertThat(interviewRepository.findByInterviewUuid(UUID.randomUUID())).isEmpty();
    }

    @Test
    @DisplayName("Filters by profile and orders interviews by creation time descending")
    void shouldFilterAndOrderByProfileAndCreatedAt() {
        UUID profileId = UUID.randomUUID();
        saveInterview(
                profileId,
                Interview.InterviewStatus.READY,
                null,
                OffsetDateTime.now().minusDays(2));
        saveInterview(
                profileId,
                Interview.InterviewStatus.COMPLETED,
                null,
                OffsetDateTime.now().minusDays(1));
        saveInterview(UUID.randomUUID(), Interview.InterviewStatus.READY, null, OffsetDateTime.now());

        List<Interview> results = interviewRepository.findByProfileIdOrderByCreatedAtDesc(profileId);

        assertThat(results)
                .hasSize(2)
                .isSortedAccordingTo(
                        Comparator.comparing(Interview::getCreatedAt).reversed());
        assertThat(results).allMatch(interview -> interview.getProfileId().equals(profileId));
    }

    @Test
    @DisplayName("Returns only interviews whose deadline passed and status is requested")
    void shouldFindExpiredInterviewsForRequestedStatuses() {
        OffsetDateTime now = OffsetDateTime.now();
        Interview expiredReady = saveInterview(
                UUID.randomUUID(), Interview.InterviewStatus.READY, now.minusMinutes(1), now.minusDays(1));
        saveInterview(UUID.randomUUID(), Interview.InterviewStatus.READY, now.plusMinutes(1), now);
        saveInterview(UUID.randomUUID(), Interview.InterviewStatus.COMPLETED, now.minusMinutes(1), now);

        assertThat(interviewRepository.findExpiredInterviews(List.of(Interview.InterviewStatus.READY), now))
                .extracting(interview -> interview.getInterviewUuid())
                .containsExactly(expiredReady.getInterviewUuid());
    }

    @Test
    @DisplayName("Checks existence and counts interviews by profile")
    void shouldCheckExistenceAndCountByProfile() {
        UUID profileId = UUID.randomUUID();
        Interview interview = saveInterview(profileId, Interview.InterviewStatus.READY, null, OffsetDateTime.now());
        saveInterview(profileId, Interview.InterviewStatus.COMPLETED, null, OffsetDateTime.now());

        assertThat(interviewRepository.existsByInterviewUuid(interview.getInterviewUuid()))
                .isTrue();
        assertThat(interviewRepository.existsByInterviewUuid(UUID.randomUUID())).isFalse();
        assertThat(interviewRepository.countByProfileId(profileId)).isEqualTo(2);
        assertThat(interviewRepository.countByProfileId(UUID.randomUUID())).isZero();
    }

    @Test
    @DisplayName("Deletes an interview by its public UUID")
    void shouldDeleteByInterviewUuid() {
        Interview interview =
                saveInterview(UUID.randomUUID(), Interview.InterviewStatus.READY, null, OffsetDateTime.now());

        interviewRepository.deleteByInterviewUuid(interview.getInterviewUuid());

        assertThat(interviewRepository.existsByInterviewUuid(interview.getInterviewUuid()))
                .isFalse();
    }

    private Interview saveInterview(
            UUID profileId,
            Interview.InterviewStatus status,
            OffsetDateTime interviewDeadline,
            OffsetDateTime createdAt) {
        return interviewRepository.saveAndFlush(Interview.builder()
                .profileId(profileId)
                .profileVersion("1.0.0")
                .status(status)
                .materialsText("Synthetic test materials")
                .maxRegular(3)
                .maxFollowups(2)
                .durationSeconds(900)
                .contextPolicy("full")
                .supervisorStyle("balanced")
                .regularQuestionCount(0)
                .interviewDeadline(interviewDeadline)
                .createdAt(createdAt)
                .updatedAt(createdAt)
                .build());
    }
}

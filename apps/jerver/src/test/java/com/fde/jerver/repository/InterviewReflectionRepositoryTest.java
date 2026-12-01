package com.fde.jerver.repository;

import static org.assertj.core.api.Assertions.assertThat;

import com.fde.jerver.domain.InterviewReflection;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;

@DataJpaTest
class InterviewReflectionRepositoryTest {

    @Autowired
    private InterviewReflectionRepository reflectionRepository;

    @Test
    @DisplayName("Returns all reflections for an interview")
    void shouldReturnAllReflectionsForInterview() {
        InterviewReflection first = saveReflection(41L, UUID.randomUUID());
        InterviewReflection second = saveReflection(41L, UUID.randomUUID());
        saveReflection(42L, UUID.randomUUID());

        assertThat(reflectionRepository.findByInterviewId(41L))
                .extracting(InterviewReflection::getReflectionId)
                .containsExactlyInAnyOrder(first.getReflectionId(), second.getReflectionId());
    }

    @Test
    @DisplayName("Finds a reflection by submission UUID")
    void shouldFindBySubmissionId() {
        UUID submissionId = UUID.randomUUID();
        InterviewReflection reflection = saveReflection(41L, submissionId);

        assertThat(reflectionRepository.findBySubmissionId(submissionId)).contains(reflection);
    }

    @Test
    @DisplayName("Returns no reflection for an unknown submission UUID")
    void shouldReturnEmptyWhenSubmissionIdIsMissing() {
        assertThat(reflectionRepository.findBySubmissionId(UUID.randomUUID())).isEmpty();
    }

    private InterviewReflection saveReflection(Long interviewId, UUID submissionId) {
        return reflectionRepository.saveAndFlush(InterviewReflection.builder()
                .reflectionId(UUID.randomUUID())
                .interviewId(interviewId)
                .submissionId(submissionId)
                .text("Synthetic reflection")
                .wasKnown(true)
                .useful(true)
                .build());
    }
}

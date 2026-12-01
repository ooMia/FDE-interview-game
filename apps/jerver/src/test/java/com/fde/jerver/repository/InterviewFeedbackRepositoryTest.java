package com.fde.jerver.repository;

import static org.assertj.core.api.Assertions.assertThat;

import com.fde.jerver.domain.InterviewFeedback;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;

@DataJpaTest
class InterviewFeedbackRepositoryTest {

    @Autowired
    private InterviewFeedbackRepository feedbackRepository;

    @Test
    @DisplayName("Finds feedback for an interview")
    void shouldFindFeedbackByInterviewId() {
        InterviewFeedback feedback = saveFeedback(41L);

        assertThat(feedbackRepository.findByInterviewId(41L)).contains(feedback);
    }

    @Test
    @DisplayName("Returns no feedback when an interview has none")
    void shouldReturnEmptyWhenInterviewHasNoFeedback() {
        assertThat(feedbackRepository.findByInterviewId(42L)).isEmpty();
    }

    private InterviewFeedback saveFeedback(Long interviewId) {
        return feedbackRepository.saveAndFlush(InterviewFeedback.builder()
                .feedbackId(UUID.randomUUID())
                .interviewId(interviewId)
                .status(InterviewFeedback.FeedbackStatus.READY)
                .summary("Synthetic feedback")
                .requestId(UUID.randomUUID())
                .build());
    }
}

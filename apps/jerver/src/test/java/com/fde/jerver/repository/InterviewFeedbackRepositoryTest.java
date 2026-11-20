package com.fde.jerver.repository;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Optional;
import java.util.UUID;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;

import com.fde.jerver.domain.InterviewFeedback;

/**
 * Test Story: InterviewFeedbackRepository Query Methods
 *
 * Story ID: 2.6.1
 *
 * User Journey: As a feedback poller, I want to fetch feedback by interviewId,
 * so that
 * clients can check generation status and retrieve completed feedback.
 *
 * Boundary Connections:
 * - Repository → Service → Controller: Optional<Feedback> flows to GET
 * /feedback endpoint
 *
 * Risks: Feedback unretrievable, polling hangs, 404 on completed feedback
 */
@DataJpaTest
class InterviewFeedbackRepositoryTest {

    @Autowired
    private InterviewFeedbackRepository feedbackRepository;

    @Nested
    @DisplayName("2.6.1 findByInterviewId()")
    class FindByInterviewIdTests {

        @Test
        @DisplayName("Should return Optional with feedback when found")
        void shouldReturnOptionalWhenFound() {
            // Given: Persisted feedback for interview
            // When: Finding by interviewId
            // Optional<InterviewFeedback> feedback =
            // feedbackRepository.findByInterviewId(interviewId);

            // Then: Optional is present with correct feedback
            // assertThat(feedback).isPresent();
            // assertThat(feedback.get().getInterviewId()).isEqualTo(interviewId);
        }

        @Test
        @DisplayName("Should return empty Optional when not found")
        void shouldReturnEmptyWhenNotFound() {
            // Given: Interview with no feedback
            // When: Finding by interviewId
            // Then: Optional is empty
        }
    }
}
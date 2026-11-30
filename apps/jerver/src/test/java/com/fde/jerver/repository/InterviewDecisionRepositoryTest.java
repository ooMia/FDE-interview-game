package com.fde.jerver.repository;

import static org.assertj.core.api.Assertions.assertThat;

import com.fde.jerver.domain.InterviewDecision;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;

@DataJpaTest
class InterviewDecisionRepositoryTest {

    @Autowired
    private InterviewDecisionRepository decisionRepository;

    @Test
    @DisplayName("Returns decisions ordered by decision UUID")
    void shouldReturnDecisionsInCreationOrder() {
        UUID firstId = new UUID(0, 1);
        UUID secondId = new UUID(0, 2);
        saveDecision(41L, secondId, UUID.randomUUID());
        saveDecision(41L, firstId, UUID.randomUUID());

        assertThat(decisionRepository.findByInterviewIdOrderByDecisionIdAsc(41L))
                .extracting(InterviewDecision::getDecisionId)
                .containsExactly(firstId, secondId);
    }

    @Test
    @DisplayName("Finds a decision by submission UUID")
    void shouldFindBySubmissionId() {
        UUID submissionId = UUID.randomUUID();
        InterviewDecision decision = saveDecision(41L, UUID.randomUUID(), submissionId);

        assertThat(decisionRepository.findBySubmissionId(submissionId)).contains(decision);
    }

    @Test
    @DisplayName("Returns no decision for an unknown submission UUID")
    void shouldReturnEmptyWhenSubmissionIdIsMissing() {
        assertThat(decisionRepository.findBySubmissionId(UUID.randomUUID())).isEmpty();
    }

    private InterviewDecision saveDecision(Long interviewId, UUID decisionId, UUID submissionId) {
        return decisionRepository.saveAndFlush(InterviewDecision.builder()
                .decisionId(decisionId)
                .interviewId(interviewId)
                .questionId(UUID.randomUUID())
                .submissionId(submissionId)
                .action(InterviewDecision.Action.CONFIRM)
                .observedQuote("Synthetic quote")
                .observation("Synthetic observation")
                .requestId(UUID.randomUUID())
                .build());
    }
}

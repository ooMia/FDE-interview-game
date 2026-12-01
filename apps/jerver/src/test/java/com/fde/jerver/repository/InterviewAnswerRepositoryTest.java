package com.fde.jerver.repository;

import static org.assertj.core.api.Assertions.assertThat;

import com.fde.jerver.domain.InterviewAnswer;
import java.time.OffsetDateTime;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;

@DataJpaTest
class InterviewAnswerRepositoryTest {

    @Autowired
    private InterviewAnswerRepository answerRepository;

    @Test
    @DisplayName("Returns answers in received-time order")
    void shouldReturnAnswersInChronologicalOrder() {
        long interviewId = 41L;
        saveAnswer(interviewId, OffsetDateTime.now().plusSeconds(30));
        saveAnswer(interviewId, OffsetDateTime.now().minusSeconds(30));

        List<InterviewAnswer> answers = answerRepository.findByInterviewIdOrderByReceivedAtAsc(interviewId);

        assertThat(answers).hasSize(2).isSortedAccordingTo(Comparator.comparing(answer -> answer.getReceivedAt()));
    }

    @Test
    @DisplayName("Finds an answer by submission UUID")
    void shouldFindBySubmissionId() {
        InterviewAnswer answer = saveAnswer(41L, OffsetDateTime.now());

        assertThat(answerRepository.findBySubmissionId(answer.getSubmissionId()))
                .contains(answer);
    }

    @Test
    @DisplayName("Returns no answer for an unknown submission UUID")
    void shouldReturnEmptyWhenSubmissionIdIsMissing() {
        assertThat(answerRepository.findBySubmissionId(UUID.randomUUID())).isEmpty();
    }

    @Test
    @DisplayName("Checks whether a submission UUID already exists")
    void shouldCheckSubmissionIdExistence() {
        InterviewAnswer answer = saveAnswer(41L, OffsetDateTime.now());

        assertThat(answerRepository.existsBySubmissionId(answer.getSubmissionId()))
                .isTrue();
        assertThat(answerRepository.existsBySubmissionId(UUID.randomUUID())).isFalse();
    }

    private InterviewAnswer saveAnswer(Long interviewId, OffsetDateTime receivedAt) {
        return answerRepository.saveAndFlush(InterviewAnswer.builder()
                .submissionId(UUID.randomUUID())
                .interviewId(interviewId)
                .questionId(UUID.randomUUID())
                .text("Synthetic answer")
                .inputMode(InterviewAnswer.InputMode.MANUAL)
                .receivedAt(receivedAt)
                .build());
    }
}

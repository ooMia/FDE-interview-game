package com.fde.jerver.repository;

import static org.assertj.core.api.Assertions.assertThat;

import com.fde.jerver.domain.InterviewQuestion;
import java.util.UUID;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;

@DataJpaTest
class InterviewQuestionRepositoryTest {

    @Autowired
    private InterviewQuestionRepository questionRepository;

    @Test
    @DisplayName("Returns questions in question order")
    void shouldReturnQuestionsInOrder() {
        long interviewId = 41L;
        saveQuestion(interviewId, 3, InterviewQuestion.QuestionKind.REGULAR);
        saveQuestion(interviewId, 1, InterviewQuestion.QuestionKind.REGULAR);
        saveQuestion(interviewId, 2, InterviewQuestion.QuestionKind.CLARIFICATION);

        assertThat(questionRepository.findByInterviewIdOrderByQuestionOrderAsc(interviewId))
                .extracting(InterviewQuestion::getQuestionOrder)
                .containsExactly(1, 2, 3);
    }

    @Test
    @DisplayName("Finds a question by its UUID")
    void shouldFindByQuestionId() {
        InterviewQuestion question = saveQuestion(41L, 1, InterviewQuestion.QuestionKind.REGULAR);

        assertThat(questionRepository.findByQuestionId(question.getQuestionId()))
                .contains(question);
    }

    @Test
    @DisplayName("Returns no question for an unknown UUID")
    void shouldReturnEmptyWhenQuestionIdIsMissing() {
        assertThat(questionRepository.findByQuestionId(UUID.randomUUID())).isEmpty();
    }

    @Test
    @DisplayName("Counts each question kind for an interview")
    void shouldCountQuestionsByKind() {
        long interviewId = 41L;
        saveQuestion(interviewId, 1, InterviewQuestion.QuestionKind.REGULAR);
        saveQuestion(interviewId, 2, InterviewQuestion.QuestionKind.REGULAR);
        saveQuestion(interviewId, 3, InterviewQuestion.QuestionKind.REGULAR);
        saveQuestion(interviewId, 4, InterviewQuestion.QuestionKind.CLARIFICATION);

        assertThat(questionRepository.countByInterviewIdAndKind(interviewId, InterviewQuestion.QuestionKind.REGULAR))
                .isEqualTo(3);
        assertThat(questionRepository.countByInterviewIdAndKind(
                        interviewId, InterviewQuestion.QuestionKind.CLARIFICATION))
                .isEqualTo(1);
        assertThat(questionRepository.countByInterviewIdAndKind(42L, InterviewQuestion.QuestionKind.REGULAR))
                .isZero();
    }

    private InterviewQuestion saveQuestion(Long interviewId, Integer order, InterviewQuestion.QuestionKind kind) {
        return questionRepository.saveAndFlush(InterviewQuestion.builder()
                .questionId(UUID.randomUUID())
                .interviewId(interviewId)
                .bundleId(UUID.randomUUID())
                .kind(kind)
                .text("Synthetic question " + order)
                .intent("Synthetic intent")
                .questionOrder(order)
                .build());
    }
}

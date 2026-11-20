package com.fde.jerver.repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import com.fde.jerver.domain.InterviewQuestion;

@Repository
public interface InterviewQuestionRepository extends JpaRepository<InterviewQuestion, UUID> {

    List<InterviewQuestion> findByInterviewIdOrderByQuestionOrderAsc(Long interviewId);

    Optional<InterviewQuestion> findByQuestionId(UUID questionId);

    long countByInterviewIdAndKind(Long interviewId, InterviewQuestion.QuestionKind kind);
}
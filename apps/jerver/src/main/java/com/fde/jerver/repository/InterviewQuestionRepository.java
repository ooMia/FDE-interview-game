package com.fde.jerver.repository;

import com.fde.jerver.domain.InterviewQuestion;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

@Repository
public interface InterviewQuestionRepository extends JpaRepository<InterviewQuestion, UUID> {

    List<InterviewQuestion> findByInterviewIdOrderByQuestionOrderAsc(Long interviewId);

    Optional<InterviewQuestion> findByQuestionId(UUID questionId);

    long countByInterviewIdAndKind(Long interviewId, InterviewQuestion.QuestionKind kind);

    @Modifying
    @Transactional
    @Query("DELETE FROM InterviewQuestion q WHERE q.interviewId = ?1")
    void deleteByInterviewId(Long interviewId);
}

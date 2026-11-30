package com.fde.jerver.repository;

import com.fde.jerver.domain.InterviewFeedback;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

@Repository
public interface InterviewFeedbackRepository extends JpaRepository<InterviewFeedback, UUID> {

    Optional<InterviewFeedback> findByInterviewId(Long interviewId);

    @Modifying
    @Transactional
    @Query("DELETE FROM InterviewFeedback f WHERE f.interviewId = ?1")
    void deleteByInterviewId(Long interviewId);
}

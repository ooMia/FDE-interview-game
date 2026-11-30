package com.fde.jerver.repository;

import com.fde.jerver.domain.InterviewDecision;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

@Repository
public interface InterviewDecisionRepository extends JpaRepository<InterviewDecision, UUID> {

    List<InterviewDecision> findByInterviewIdOrderByDecisionIdAsc(Long interviewId);

    Optional<InterviewDecision> findBySubmissionId(UUID submissionId);

    @Modifying
    @Transactional
    @Query("DELETE FROM InterviewDecision d WHERE d.interviewId = ?1")
    void deleteByInterviewId(Long interviewId);
}

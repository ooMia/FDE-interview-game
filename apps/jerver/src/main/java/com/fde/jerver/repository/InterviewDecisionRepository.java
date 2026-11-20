package com.fde.jerver.repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import com.fde.jerver.domain.InterviewDecision;

@Repository
public interface InterviewDecisionRepository extends JpaRepository<InterviewDecision, UUID> {

    List<InterviewDecision> findByInterviewIdOrderByDecisionIdAsc(Long interviewId);

    Optional<InterviewDecision> findBySubmissionId(UUID submissionId);
}
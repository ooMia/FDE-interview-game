package com.fde.jerver.repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import com.fde.jerver.domain.InterviewAnswer;

@Repository
public interface InterviewAnswerRepository extends JpaRepository<InterviewAnswer, UUID> {

    List<InterviewAnswer> findByInterviewIdOrderByReceivedAtAsc(Long interviewId);

    Optional<InterviewAnswer> findBySubmissionId(UUID submissionId);

    boolean existsBySubmissionId(UUID submissionId);
}
package com.fde.jerver.repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import com.fde.jerver.domain.InterviewReflection;

@Repository
public interface InterviewReflectionRepository extends JpaRepository<InterviewReflection, UUID> {

    List<InterviewReflection> findByInterviewId(Long interviewId);

    Optional<InterviewReflection> findBySubmissionId(UUID submissionId);
}
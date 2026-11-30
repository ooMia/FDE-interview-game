package com.fde.jerver.repository;

import com.fde.jerver.domain.InterviewReflection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

@Repository
public interface InterviewReflectionRepository extends JpaRepository<InterviewReflection, UUID> {

    List<InterviewReflection> findByInterviewId(Long interviewId);

    Optional<InterviewReflection> findBySubmissionId(UUID submissionId);

    @Modifying
    @Transactional
    @Query("DELETE FROM InterviewReflection r WHERE r.interviewId = ?1")
    void deleteByInterviewId(Long interviewId);
}

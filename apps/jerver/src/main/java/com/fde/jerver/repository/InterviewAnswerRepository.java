package com.fde.jerver.repository;

import com.fde.jerver.domain.InterviewAnswer;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

@Repository
public interface InterviewAnswerRepository extends JpaRepository<InterviewAnswer, UUID> {

    List<InterviewAnswer> findByInterviewIdOrderByReceivedAtAsc(Long interviewId);

    Optional<InterviewAnswer> findBySubmissionId(UUID submissionId);

    boolean existsBySubmissionId(UUID submissionId);

    @Modifying
    @Transactional
    @Query("DELETE FROM InterviewAnswer a WHERE a.interviewId = ?1")
    void deleteByInterviewId(Long interviewId);
}

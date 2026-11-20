package com.fde.jerver.repository;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import com.fde.jerver.domain.Interview;

@Repository
public interface InterviewRepository extends JpaRepository<Interview, Long> {

    Optional<Interview> findByInterviewUuid(UUID interviewUuid);

    List<Interview> findByProfileIdOrderByCreatedAtDesc(UUID profileId);

    @Query("SELECT i FROM Interview i WHERE i.status IN (:statuses) AND i.interviewDeadline < :now")
    List<Interview> findExpiredInterviews(@Param("statuses") List<Interview.InterviewStatus> statuses,
            @Param("now") OffsetDateTime now);

    boolean existsByInterviewUuid(UUID interviewUuid);

    long countByProfileId(UUID profileId);

    @Modifying
    @Query("DELETE FROM Interview i WHERE i.interviewUuid = :interviewUuid")
    void deleteByInterviewUuid(UUID interviewUuid);
}
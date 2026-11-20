package com.fde.jerver.domain;

import java.util.UUID;

import org.springframework.data.jpa.domain.support.AuditingEntityListener;

import jakarta.persistence.Access;
import jakarta.persistence.AccessType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EntityListeners;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;

@Entity
@EntityListeners(AuditingEntityListener.class)
@Table(name = "interview_reflections")
@Getter
@NoArgsConstructor(access = lombok.AccessLevel.PROTECTED)
@AllArgsConstructor(access = lombok.AccessLevel.PRIVATE)
@Builder
@Access(AccessType.FIELD)
public class InterviewReflection {

    @Id
    @Column(name = "reflection_id", nullable = false, updatable = false)
    private UUID reflectionId;

    @Column(name = "interview_id", nullable = false)
    private Long interviewId;

    @Column(name = "submission_id", nullable = false)
    private UUID submissionId;

    @Column(name = "text", nullable = false, columnDefinition = "TEXT")
    private String text;

    @Column(name = "was_known", nullable = false)
    private Boolean wasKnown;

    @Column(name = "useful", nullable = false)
    private Boolean useful;
}
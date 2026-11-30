package com.fde.jerver.domain;

import jakarta.persistence.Access;
import jakarta.persistence.AccessType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EntityListeners;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.util.UUID;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import org.springframework.data.jpa.domain.support.AuditingEntityListener;

@Entity
@EntityListeners(AuditingEntityListener.class)
@Table(name = "interview_decisions")
@Getter
@NoArgsConstructor(access = lombok.AccessLevel.PROTECTED)
@AllArgsConstructor(access = lombok.AccessLevel.PRIVATE)
@Builder
@Access(AccessType.FIELD)
public class InterviewDecision {

    @Id
    @Column(name = "decision_id", nullable = false, updatable = false)
    private UUID decisionId;

    @Column(name = "interview_id", nullable = false)
    private Long interviewId;

    @Column(name = "question_id", nullable = false)
    private UUID questionId;

    @Column(name = "submission_id", nullable = false)
    private UUID submissionId;

    @Enumerated(EnumType.STRING)
    @Column(name = "action", nullable = false)
    private Action action;

    @Column(name = "observed_quote", nullable = false, columnDefinition = "TEXT")
    private String observedQuote;

    @Column(name = "observation", columnDefinition = "TEXT")
    private String observation;

    @Column(name = "unknowns", columnDefinition = "TEXT")
    private String unknowns;

    @Column(name = "reason", columnDefinition = "TEXT")
    private String reason;

    @Column(name = "request_id", nullable = false)
    private UUID requestId;

    public enum Action {
        CONFIRM,
        DEEPEN,
        TRANSITION
    }
}

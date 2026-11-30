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
import jakarta.persistence.UniqueConstraint;
import java.util.UUID;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import org.springframework.data.jpa.domain.support.AuditingEntityListener;

@Entity
@EntityListeners(AuditingEntityListener.class)
@Table(
        name = "interview_questions",
        uniqueConstraints =
                @UniqueConstraint(
                        name = "uk_interview_question_order",
                        columnNames = {"interview_id", "question_order"}))
@Getter
@NoArgsConstructor(access = lombok.AccessLevel.PROTECTED)
@AllArgsConstructor(access = lombok.AccessLevel.PRIVATE)
@Builder
@Access(AccessType.FIELD)
public class InterviewQuestion {

    @Id
    @Column(name = "question_id", nullable = false, updatable = false)
    private UUID questionId;

    @Column(name = "interview_id", nullable = false)
    private Long interviewId;

    @Column(name = "bundle_id", nullable = false)
    private UUID bundleId;

    @Enumerated(EnumType.STRING)
    @Column(name = "kind", nullable = false)
    private QuestionKind kind;

    @Column(name = "text", nullable = false, columnDefinition = "TEXT")
    private String text;

    @Column(name = "intent", columnDefinition = "TEXT")
    private String intent;

    @Column(name = "question_order", nullable = false)
    private Integer questionOrder;

    public enum QuestionKind {
        REGULAR,
        CLARIFICATION
    }
}

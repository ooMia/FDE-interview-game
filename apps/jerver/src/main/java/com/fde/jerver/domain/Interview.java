package com.fde.jerver.domain;

import jakarta.persistence.Access;
import jakarta.persistence.AccessType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EntityListeners;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.Table;
import jakarta.persistence.UniqueConstraint;
import jakarta.persistence.Version;
import java.time.OffsetDateTime;
import java.util.UUID;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import org.springframework.data.annotation.CreatedDate;
import org.springframework.data.annotation.LastModifiedDate;
import org.springframework.data.jpa.domain.support.AuditingEntityListener;

@Entity
@EntityListeners(AuditingEntityListener.class)
@Table(
        name = "interviews",
        uniqueConstraints = @UniqueConstraint(name = "uk_interview_uuid", columnNames = "interview_uuid"))
@Getter
@NoArgsConstructor(access = lombok.AccessLevel.PROTECTED)
@AllArgsConstructor(access = lombok.AccessLevel.PRIVATE)
@Builder
@Access(AccessType.FIELD)
public class Interview {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "id", nullable = false, updatable = false)
    private Long id;

    @Column(name = "interview_uuid", nullable = false, updatable = false)
    private UUID interviewUuid;

    @Column(name = "profile_id", nullable = false, updatable = false)
    private UUID profileId;

    @Column(name = "profile_version", nullable = false)
    private String profileVersion;

    @Enumerated(EnumType.STRING)
    @Column(name = "status", nullable = false)
    private InterviewStatus status;

    @Column(name = "materials_text", columnDefinition = "TEXT")
    private String materialsText;

    @Column(name = "max_regular", nullable = false)
    private Integer maxRegular;

    @Column(name = "max_followups", nullable = false)
    private Integer maxFollowups;

    @Column(name = "duration_seconds", nullable = false)
    private Integer durationSeconds;

    @Column(name = "context_policy", nullable = false)
    private String contextPolicy;

    @Column(name = "supervisor_style", nullable = false)
    private String supervisorStyle;

    @Column(name = "current_question_id")
    private UUID currentQuestionId;

    @Column(name = "regular_question_count", nullable = false)
    private Integer regularQuestionCount;

    @Column(name = "question_deadline")
    private OffsetDateTime questionDeadline;

    @Column(name = "interview_deadline")
    private OffsetDateTime interviewDeadline;

    @Column(name = "last_error", columnDefinition = "TEXT")
    private String lastError;

    @CreatedDate
    @Column(name = "created_at", nullable = false, updatable = false)
    private OffsetDateTime createdAt;

    @LastModifiedDate
    @Column(name = "updated_at", nullable = false)
    private OffsetDateTime updatedAt;

    @Version
    @Column(name = "version", nullable = false)
    private Long version;

    public enum InterviewStatus {
        READY,
        GENERATING,
        COMPLETED,
        INTERRUPTED
    }

    // Controlled mutation methods - public for service layer (different package)
    public void setStatus(InterviewStatus status) {
        this.status = status;
    }

    public void setCurrentQuestionId(UUID currentQuestionId) {
        this.currentQuestionId = currentQuestionId;
    }

    public void incrementRegularQuestionCount() {
        this.regularQuestionCount++;
    }

    public void setQuestionDeadline(OffsetDateTime questionDeadline) {
        this.questionDeadline = questionDeadline;
    }

    public void setInterviewDeadline(OffsetDateTime interviewDeadline) {
        this.interviewDeadline = interviewDeadline;
    }

    public void setLastError(String lastError) {
        this.lastError = lastError;
    }

    @PrePersist
    protected void generateUuid() {
        if (this.interviewUuid == null) {
            this.interviewUuid = UUID.randomUUID();
        }
    }
}

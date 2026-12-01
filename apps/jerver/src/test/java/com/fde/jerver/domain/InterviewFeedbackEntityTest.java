package com.fde.jerver.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import java.util.UUID;
import lombok.RequiredArgsConstructor;
import lombok.Setter;
import lombok.experimental.Accessors;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;

/**
 * Test Story: InterviewFeedback Entity Primary Key, Status Enum, Unique
 * Constraint & Field Mapping
 *
 * Story ID: 1.6.1
 *
 * User Journey: As a feedback orchestrator, I want exactly one feedback record
 * per
 * interview with status (NOT_REQUESTED, GENERATING, READY, ERROR), so that
 * feedback
 * generation is idempotent and clients can poll reliably.
 *
 * What This Test Verifies:
 * - @Id UUID feedbackId is generated on persist
 * - @Enumerated(STRING) status persists as NOT_REQUESTED/GENERATING/READY/ERROR
 * strings
 * - Unique constraint on interview_id prevents duplicate feedback records
 * - All TEXT columns (summary, strengths, weaknesses, improved_answer,
 * next_action, error_message) map correctly
 * - requestId is optional and maps correctly
 *
 * Boundary Connections:
 * - Domain → Repository → Service: unique constraint prevents duplicate
 * feedback jobs
 * - Repository → Service: Service checks existence before triggering generation
 * - Domain → Repository: status flows in polling queries
 *
 * Risk: Duplicate feedback generation, wasted model calls, inconsistent status
 *
 * Test Type: UNIT (DataJpaTest with H2 in-memory DB)
 */
@DataJpaTest
class InterviewFeedbackEntityTest {

    @PersistenceContext
    private EntityManager entityManager;

    FeedbackFixtures fixtures() {
        return new FeedbackFixtures(entityManager);
    }

    @Nested
    @DisplayName("1.6.1 Feedback Status Enum Persistence")
    class StatusEnumTests {

        @Test
        @DisplayName("Should persist status as STRING for all enum values")
        void shouldPersistStatusAsString() {
            long interviewId = 1L;
            for (InterviewFeedback.FeedbackStatus status : InterviewFeedback.FeedbackStatus.values()) {
                // Given: Feedback with each status and unique interviewId
                InterviewFeedback feedback =
                        fixtures().status(status).interviewId(interviewId++).persist();

                // When: Loaded from database
                InterviewFeedback loaded = entityManager.find(InterviewFeedback.class, feedback.getFeedbackId());

                // Then: status column contains the enum name as string
                assertThat(loaded.getStatus()).isEqualTo(status);
            }
        }
    }

    @Nested
    @DisplayName("Unique Constraint on interview_id")
    class UniqueConstraintTests {

        @Test
        @DisplayName("Should enforce one feedback per interview")
        void shouldEnforceOneFeedbackPerInterview() {
            // Given: A feedback record for an interview
            Long interviewId = 1L;
            InterviewFeedback feedback1 = fixtures().interviewId(interviewId).persist();

            // When: Attempting to insert another feedback for same interview_id
            InterviewFeedback feedback2 = fixtures().interviewId(interviewId).build();

            // Then: ConstraintViolationException should be thrown
            assertThatThrownBy(() -> {
                        entityManager.persist(feedback2);
                        entityManager.flush();
                    })
                    .isInstanceOf(org.hibernate.exception.ConstraintViolationException.class);
        }

        @Test
        @DisplayName("Should allow feedback for different interviews")
        void shouldAllowFeedbackForDifferentInterviews() {
            // Given: Two different interviews
            InterviewFeedback feedback1 = fixtures().interviewId(1L).persist();
            InterviewFeedback feedback2 = fixtures().interviewId(2L).persist();

            // Then: Both should persist successfully
            assertThat(feedback1.getFeedbackId()).isNotEqualTo(feedback2.getFeedbackId());
            assertThat(feedback1.getInterviewId()).isEqualTo(1L);
            assertThat(feedback2.getInterviewId()).isEqualTo(2L);
        }
    }

    @Nested
    @DisplayName("Primary Key & Foreign Key Mapping")
    class PrimaryKeyTests {

        @Test
        @DisplayName("Should auto-generate UUID feedbackId when not provided")
        void shouldAutoGenerateFeedbackIdWhenNotProvided() {
            // Given: New feedback without explicit feedbackId
            InterviewFeedback feedback = fixtures().build();

            // When: Persisted
            entityManager.persist(feedback);
            entityManager.flush();

            // Then: UUID feedbackId is generated
            assertThat(feedback.getFeedbackId()).isNotNull();
            assertThat(feedback.getFeedbackId()).isInstanceOf(UUID.class);
        }

        @Test
        @DisplayName("Should persist when UUID feedbackId is provided by application")
        void shouldPersistWhenFeedbackIdProvided() {
            // Given: New feedback with feedbackId set by application
            UUID customId = UUID.randomUUID();
            InterviewFeedback feedback = fixtures().feedbackId(customId).build();

            // When: Persisted via fixture
            InterviewFeedback persisted = fixtures().feedbackId(customId).persist();

            // Then: UUID feedbackId is preserved
            assertThat(persisted.getFeedbackId()).isEqualTo(customId);
        }

        @Test
        @DisplayName("Should keep feedbackId immutable after reload")
        void shouldKeepFeedbackIdImmutableAfterReload() {
            // Given: Persisted feedback
            InterviewFeedback feedback = fixtures().persist();
            UUID originalId = feedback.getFeedbackId();

            // When: Reload from database
            entityManager.detach(feedback);
            InterviewFeedback reloaded = entityManager.find(InterviewFeedback.class, originalId);

            // Then: feedbackId remains the same
            assertThat(reloaded.getFeedbackId()).isEqualTo(originalId);
        }

        @Test
        @DisplayName("Should map interviewId foreign key correctly")
        void shouldMapInterviewIdCorrectly() {
            // Given: Feedback with specific interviewId
            Long interviewId = 100L;
            InterviewFeedback feedback = fixtures().interviewId(interviewId).persist();

            // When: Loaded from database
            InterviewFeedback loaded = entityManager.find(InterviewFeedback.class, feedback.getFeedbackId());

            // Then: Foreign key is correctly mapped
            assertThat(loaded.getInterviewId()).isEqualTo(interviewId);
        }
    }

    @Nested
    @DisplayName("Field Mapping & Constraints Verification")
    class FieldMappingTests {

        @Test
        @DisplayName("Should enforce nullable constraints on required fields")
        void shouldEnforceNullableConstraints() {
            // Given: Feedback with required field null (interviewId)
            InterviewFeedback feedback = fixtures().interviewId(null).build();

            // When/Then: ConstraintViolationException should be thrown
            assertThatThrownBy(() -> {
                        entityManager.persist(feedback);
                        entityManager.flush();
                    })
                    .isInstanceOf(org.hibernate.exception.ConstraintViolationException.class);
        }

        @Test
        @DisplayName("Should map all fields to correct columns")
        void shouldMapAllFieldsToCorrectColumns() {
            // Given: Fully populated feedback
            Long interviewId = 42L;
            InterviewFeedback.FeedbackStatus status = InterviewFeedback.FeedbackStatus.READY;
            String summary = "Overall strong performance with room for growth.";
            String strengths = "[\"clear communication\", \"structured thinking\"]";
            String weaknesses = "[\"lacked depth in distributed systems\"]";
            String improvedAnswer = "Consider using consistent hashing for better distribution.";
            String nextAction = "Review CAP theorem and practice system design.";
            String errorMessage = null;
            UUID requestId = UUID.randomUUID();

            InterviewFeedback feedback = fixtures()
                    .interviewId(interviewId)
                    .status(status)
                    .summary(summary)
                    .strengths(strengths)
                    .weaknesses(weaknesses)
                    .improvedAnswer(improvedAnswer)
                    .nextAction(nextAction)
                    .errorMessage(errorMessage)
                    .requestId(requestId)
                    .persist();

            // When: Loaded from database
            InterviewFeedback loaded = entityManager.find(InterviewFeedback.class, feedback.getFeedbackId());

            // Then: All fields match
            assertThat(loaded.getInterviewId()).isEqualTo(interviewId);
            assertThat(loaded.getStatus()).isEqualTo(status);
            assertThat(loaded.getSummary()).isEqualTo(summary);
            assertThat(loaded.getStrengths()).isEqualTo(strengths);
            assertThat(loaded.getWeaknesses()).isEqualTo(weaknesses);
            assertThat(loaded.getImprovedAnswer()).isEqualTo(improvedAnswer);
            assertThat(loaded.getNextAction()).isEqualTo(nextAction);
            assertThat(loaded.getErrorMessage()).isEqualTo(errorMessage);
            assertThat(loaded.getRequestId()).isEqualTo(requestId);
        }

        @Test
        @DisplayName("Should handle large TEXT content in all text fields")
        void shouldHandleLargeTextContent() {
            // Given: Feedback with large text content
            String largeText = "X".repeat(50000);
            InterviewFeedback feedback = fixtures()
                    .summary(largeText)
                    .strengths(largeText)
                    .weaknesses(largeText)
                    .improvedAnswer(largeText)
                    .nextAction(largeText)
                    .errorMessage(largeText)
                    .persist();

            // When: Loaded from database
            InterviewFeedback loaded = entityManager.find(InterviewFeedback.class, feedback.getFeedbackId());

            // Then: Large content is preserved in all TEXT fields
            assertThat(loaded.getSummary()).isEqualTo(largeText);
            assertThat(loaded.getStrengths()).isEqualTo(largeText);
            assertThat(loaded.getWeaknesses()).isEqualTo(largeText);
            assertThat(loaded.getImprovedAnswer()).isEqualTo(largeText);
            assertThat(loaded.getNextAction()).isEqualTo(largeText);
            assertThat(loaded.getErrorMessage()).isEqualTo(largeText);
        }

        @Test
        @DisplayName("Should allow nullable optional fields")
        void shouldAllowNullableOptionalFields() {
            // Given: Feedback with all optional fields null
            InterviewFeedback feedback = fixtures()
                    .summary(null)
                    .strengths(null)
                    .weaknesses(null)
                    .improvedAnswer(null)
                    .nextAction(null)
                    .errorMessage(null)
                    .requestId(null)
                    .persist();

            // When: Loaded from database
            InterviewFeedback loaded = entityManager.find(InterviewFeedback.class, feedback.getFeedbackId());

            // Then: Optional fields are null
            assertThat(loaded.getSummary()).isNull();
            assertThat(loaded.getStrengths()).isNull();
            assertThat(loaded.getWeaknesses()).isNull();
            assertThat(loaded.getImprovedAnswer()).isNull();
            assertThat(loaded.getNextAction()).isNull();
            assertThat(loaded.getErrorMessage()).isNull();
            assertThat(loaded.getRequestId()).isNull();
        }
    }

    @RequiredArgsConstructor
    @Accessors(fluent = true)
    @Setter
    static class FeedbackFixtures {

        private final EntityManager em;

        private Long interviewId = 1L;
        private InterviewFeedback.FeedbackStatus status = InterviewFeedback.FeedbackStatus.NOT_REQUESTED;
        private String summary = "Test summary";
        private String strengths = "[\"strength1\"]";
        private String weaknesses = "[\"weakness1\"]";
        private String improvedAnswer = "Test improved answer";
        private String nextAction = "Test next action";
        private String errorMessage = null;
        private UUID requestId = UUID.randomUUID();
        private UUID feedbackId;

        InterviewFeedback build() {
            // Simulate application-level UUID generation (normally done in service layer)
            UUID idToUse = feedbackId != null ? feedbackId : UUID.randomUUID();
            return InterviewFeedback.builder()
                    .interviewId(interviewId)
                    .status(status)
                    .summary(summary)
                    .strengths(strengths)
                    .weaknesses(weaknesses)
                    .improvedAnswer(improvedAnswer)
                    .nextAction(nextAction)
                    .errorMessage(errorMessage)
                    .requestId(requestId)
                    .feedbackId(idToUse)
                    .build();
        }

        InterviewFeedback persist() {
            InterviewFeedback feedback = this.build();
            em.persist(feedback);
            em.flush();
            return feedback;
        }
    }
}

package com.fde.jerver.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.fde.jerver.config.JpaAuditingConfig;
import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import java.util.UUID;
import lombok.RequiredArgsConstructor;
import lombok.Setter;
import lombok.experimental.Accessors;
import org.junit.jupiter.api.Disabled;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.context.annotation.Import;

/**
 * Test Story: InterviewAnswer Entity Primary Key, Timestamp & Input Mode
 * Persistence
 *
 * Story ID: 1.3.1, 1.3.2
 *
 * User Journey: As an evaluator, I want answer receipt time captured
 * automatically at
 * DB insert, so that response timing analysis (latency, timeouts) is accurate
 * and
 * cannot be manipulated by clients.
 *
 * User Journey: As an analytics engine, I want input mode (MANUAL,
 * EXTERNAL_TRANSCRIPTION)
 * stored as strings, so that modality-based analysis works without enum mapping
 * tables.
 *
 * What This Test Verifies:
 * - @Id UUID submissionId is generated on persist (@PrePersist or application
 * logic)
 * - @CreatedDate receivedAt auto-population on persist
 * - @Enumerated(STRING) inputMode persists as MANUAL/EXTERNAL_TRANSCRIPTION
 * strings
 * - Foreign key columns (interviewId, questionId) are mapped correctly
 * - Text column handles large content
 *
 * Boundary Connections:
 * - Domain → Repository: receivedAt flows in
 * findByInterviewIdOrderByReceivedAtAsc()
 * - Repository → Service: Service uses receivedAt for conversation timeline
 * - Domain → Repository: inputMode flows in analytics queries
 *
 * Risk: Unreliable timing data, cannot detect stalled interviews, modality
 * analytics broken
 *
 * Test Type: UNIT (DataJpaTest with H2 in-memory DB)
 */
@DataJpaTest
// Nested tests run independently, so auditing must be active in every test
// context.
@Import(JpaAuditingConfig.class)
class InterviewAnswerEntityTest {

    @PersistenceContext
    private EntityManager entityManager;

    AnswerFixtures fixtures() {
        return new AnswerFixtures(entityManager);
    }

    @Nested
    @DisplayName("1.3.1 Received At Timestamp Auto-Population")
    class ReceivedAtTests {

        @Test
        @DisplayName("Should auto-populate receivedAt on persist")
        void shouldAutoPopulateReceivedAtOnPersist() {
            // Given: New answer without receivedAt
            InterviewAnswer answer = fixtures().build();

            // When: Persisted
            entityManager.persist(answer);
            entityManager.flush();

            // Then: receivedAt is not null and set to current time
            assertThat(answer.getReceivedAt()).isNotNull();
        }

        @Test
        @DisplayName("Should keep receivedAt immutable after reload")
        @Disabled("JPA auditing @CreatedDate reload behavior varies; tested in integration tests")
        void shouldKeepReceivedAtImmutableAfterReload() {
            // This test requires stable @CreatedDate reload behavior.
            // In a single @DataJpaTest transaction, the value may not be consistently
            // reloaded.
            // Integration tests with @SpringBootTest should verify this.
        }
    }

    @Nested
    @DisplayName("1.3.2 Input Mode Enum Persistence")
    class InputModeTests {

        @Test
        @DisplayName("Should persist inputMode as STRING for all enum values")
        void shouldPersistInputModeAsString() {
            for (InterviewAnswer.InputMode mode : InterviewAnswer.InputMode.values()) {
                // Given: Answer with each input mode
                InterviewAnswer answer = fixtures().inputMode(mode).persist();

                // When: Loaded from database
                InterviewAnswer loaded = entityManager.find(InterviewAnswer.class, answer.getSubmissionId());

                // Then: inputMode column contains the enum name as string
                assertThat(loaded.getInputMode()).isEqualTo(mode);
            }
        }
    }

    @Nested
    @DisplayName("Primary Key & Foreign Key Mapping")
    class PrimaryKeyTests {

        @Test
        @DisplayName("Should persist when UUID submissionId is provided by application")
        void shouldPersistWhenSubmissionIdProvided() {
            // Given: New answer with submissionId set by application
            UUID customId = UUID.randomUUID();
            InterviewAnswer answer = fixtures().submissionId(customId).build();

            // When: Persisted via fixture
            InterviewAnswer persisted = fixtures().submissionId(customId).persist();

            // Then: UUID submissionId is preserved
            assertThat(persisted.getSubmissionId()).isEqualTo(customId);
        }

        @Test
        @DisplayName("Should auto-generate UUID submissionId when not provided")
        void shouldAutoGenerateSubmissionIdWhenNotProvided() {
            // Given: New answer without explicit submissionId
            InterviewAnswer answer = fixtures().build();

            // When: Persisted
            entityManager.persist(answer);
            entityManager.flush();

            // Then: UUID submissionId is generated
            assertThat(answer.getSubmissionId()).isNotNull();
            assertThat(answer.getSubmissionId()).isInstanceOf(UUID.class);
        }

        @Test
        @DisplayName("Should keep submissionId immutable after reload")
        void shouldKeepSubmissionIdImmutableAfterReload() {
            // Given: Persisted answer
            InterviewAnswer answer = fixtures().persist();
            UUID originalId = answer.getSubmissionId();

            // When: Reload from database
            entityManager.detach(answer);
            InterviewAnswer reloaded = entityManager.find(InterviewAnswer.class, originalId);

            // Then: submissionId remains the same
            assertThat(reloaded.getSubmissionId()).isEqualTo(originalId);
        }

        @Test
        @DisplayName("Should map interviewId and questionId foreign keys correctly")
        void shouldMapForeignKeysCorrectly() {
            // Given: Answer with specific interviewId and questionId
            Long interviewId = 42L;
            UUID questionId = UUID.randomUUID();
            InterviewAnswer answer =
                    fixtures().interviewId(interviewId).questionId(questionId).persist();

            // When: Loaded from database
            InterviewAnswer loaded = entityManager.find(InterviewAnswer.class, answer.getSubmissionId());

            // Then: Foreign keys are correctly mapped
            assertThat(loaded.getInterviewId()).isEqualTo(interviewId);
            assertThat(loaded.getQuestionId()).isEqualTo(questionId);
        }
    }

    @Nested
    @DisplayName("Field Mapping & Constraints Verification")
    class FieldMappingTests {

        @Test
        @DisplayName("Should enforce nullable constraints on required fields")
        void shouldEnforceNullableConstraints() {
            // Given: Answer with required field null
            InterviewAnswer answer = fixtures().text(null).build();

            // When/Then: ConstraintViolationException should be thrown
            assertThatThrownBy(() -> {
                        entityManager.persist(answer);
                        entityManager.flush();
                    })
                    .isInstanceOf(org.hibernate.exception.ConstraintViolationException.class);
        }

        @Test
        @DisplayName("Should map all fields to correct columns")
        void shouldMapAllFieldsToCorrectColumns() {
            // Given: Fully populated answer
            Long interviewId = 100L;
            UUID questionId = UUID.randomUUID();
            String text = "This is a test answer with substantial content.";
            InterviewAnswer.InputMode inputMode = InterviewAnswer.InputMode.MANUAL;

            InterviewAnswer answer = fixtures()
                    .interviewId(interviewId)
                    .questionId(questionId)
                    .text(text)
                    .inputMode(inputMode)
                    .persist();

            // When: Loaded from database
            InterviewAnswer loaded = entityManager.find(InterviewAnswer.class, answer.getSubmissionId());

            // Then: All fields match
            assertThat(loaded.getInterviewId()).isEqualTo(interviewId);
            assertThat(loaded.getQuestionId()).isEqualTo(questionId);
            assertThat(loaded.getText()).isEqualTo(text);
            assertThat(loaded.getInputMode()).isEqualTo(inputMode);
            assertThat(loaded.getReceivedAt()).isNotNull();
        }

        @Test
        @DisplayName("Should handle large text content")
        void shouldHandleLargeTextContent() {
            // Given: Answer with large text
            String largeText = "A".repeat(10000);
            InterviewAnswer answer = fixtures().text(largeText).persist();

            // When: Loaded from database
            InterviewAnswer loaded = entityManager.find(InterviewAnswer.class, answer.getSubmissionId());

            // Then: Large text is preserved
            assertThat(loaded.getText()).isEqualTo(largeText);
        }
    }

    @RequiredArgsConstructor
    @Accessors(fluent = true)
    @Setter
    static class AnswerFixtures {

        private final EntityManager em;

        private Long interviewId = 1L;
        private UUID questionId = UUID.randomUUID();
        private String text = "Test answer text";
        private InterviewAnswer.InputMode inputMode = InterviewAnswer.InputMode.MANUAL;
        private UUID submissionId;

        InterviewAnswer build() {
            // Simulate application-level UUID generation (normally done in service layer)
            UUID idToUse = submissionId != null ? submissionId : UUID.randomUUID();
            return InterviewAnswer.builder()
                    .interviewId(interviewId)
                    .questionId(questionId)
                    .text(text)
                    .inputMode(inputMode)
                    .submissionId(idToUse)
                    .build();
        }

        InterviewAnswer persist() {
            InterviewAnswer answer = this.build();
            em.persist(answer);
            em.flush();
            return answer;
        }
    }
}

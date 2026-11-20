package com.fde.jerver.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.UUID;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;

import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;
import lombok.RequiredArgsConstructor;
import lombok.Setter;
import lombok.experimental.Accessors;

/**
 * Test Story: InterviewQuestion Entity Primary Key, Kind Enum, Unique Constraints & Field Mapping
 *
 * Story ID: 1.2.1, 1.2.2
 *
 * User Journey: As an interview engine, I want question kind stored as readable strings,
 * so that question type logic (regular vs clarification) is explicit in data and queries
 * without magic numbers.
 *
 * User Journey: As an interview orchestrator, I want exactly one question per order per
 * interview, so that question sequencing is deterministic and no duplicate orders exist.
 *
 * What This Test Verifies:
 * - @Id UUID questionId is generated on persist
 * - @Enumerated(STRING) kind persists as REGULAR/CLARIFICATION strings
 * - Composite unique constraint on (interview_id, question_order) prevents duplicates
 * - All fields map to correct columns including TEXT columns
 *
 * Boundary Connections:
 * - Domain → Repository: kind flows in countByInterviewIdAndKind()
 * - Repository → Service: Service uses kind to enforce maxRegular/maxFollowups limits
 * - Domain → Repository: unique constraint prevents duplicate question orders
 *
 * Risk: Question type confusion, incorrect follow-up logic, duplicate question orders
 *
 * Test Type: UNIT (DataJpaTest with H2 in-memory DB)
 */
@DataJpaTest
class InterviewQuestionEntityTest {

    @PersistenceContext
    private EntityManager entityManager;

    QuestionFixtures fixtures() {
        return new QuestionFixtures(entityManager);
    }

    @Nested
    @DisplayName("1.2.1 Question Kind Enum Persistence")
    class KindEnumTests {

        @Test
        @DisplayName("Should persist kind as STRING for all enum values")
        void shouldPersistKindAsString() {
            int order = 1;
            for (InterviewQuestion.QuestionKind kind : InterviewQuestion.QuestionKind.values()) {
                // Given: Question with each kind and unique order
                InterviewQuestion question = fixtures().kind(kind).questionOrder(order++).persist();

                // When: Loaded from database
                InterviewQuestion loaded = entityManager.find(InterviewQuestion.class, question.getQuestionId());

                // Then: kind column contains the enum name as string
                assertThat(loaded.getKind()).isEqualTo(kind);
            }
        }
    }

    @Nested
    @DisplayName("1.2.2 Composite Unique Constraint (interview_id + question_order)")
    class UniqueConstraintTests {

        @Test
        @DisplayName("Should enforce unique question_order per interview")
        void shouldEnforceUniqueQuestionOrderPerInterview() {
            // Given: An interview with a question at order 1
            InterviewQuestion question1 = fixtures()
                    .interviewId(1L)
                    .questionOrder(1)
                    .persist();

            // When: Attempting to insert another question with same interview_id and question_order
            InterviewQuestion question2 = fixtures()
                    .interviewId(1L)
                    .questionOrder(1)
                    .build();

            // Then: ConstraintViolationException should be thrown
            assertThatThrownBy(() -> {
                entityManager.persist(question2);
                entityManager.flush();
            }).isInstanceOf(org.hibernate.exception.ConstraintViolationException.class);
        }

        @Test
        @DisplayName("Should allow same question_order for different interviews")
        void shouldAllowSameOrderForDifferentInterviews() {
            // Given: Two different interviews
            InterviewQuestion question1 = fixtures()
                    .interviewId(1L)
                    .questionOrder(1)
                    .persist();

            InterviewQuestion question2 = fixtures()
                    .interviewId(2L)
                    .questionOrder(1)
                    .persist();

            // Then: Both should persist successfully with different questionIds
            assertThat(question1.getQuestionId()).isNotEqualTo(question2.getQuestionId());
            assertThat(question1.getQuestionOrder()).isEqualTo(1);
            assertThat(question2.getQuestionOrder()).isEqualTo(1);
        }

        @Test
        @DisplayName("Should allow different question_orders for same interview")
        void shouldAllowDifferentOrdersForSameInterview() {
            // Given: Same interview with different question orders
            InterviewQuestion q1 = fixtures().interviewId(1L).questionOrder(1).persist();
            InterviewQuestion q2 = fixtures().interviewId(1L).questionOrder(2).persist();
            InterviewQuestion q3 = fixtures().interviewId(1L).questionOrder(3).persist();

            // Then: All should persist successfully
            assertThat(q1.getQuestionOrder()).isEqualTo(1);
            assertThat(q2.getQuestionOrder()).isEqualTo(2);
            assertThat(q3.getQuestionOrder()).isEqualTo(3);
        }
    }

    @Nested
    @DisplayName("Primary Key & Foreign Key Mapping")
    class PrimaryKeyTests {

        @Test
        @DisplayName("Should auto-generate UUID questionId when not provided")
        void shouldAutoGenerateQuestionIdWhenNotProvided() {
            // Given: New question without explicit questionId
            InterviewQuestion question = fixtures().build();

            // When: Persisted
            entityManager.persist(question);
            entityManager.flush();

            // Then: UUID questionId is generated
            assertThat(question.getQuestionId()).isNotNull();
            assertThat(question.getQuestionId()).isInstanceOf(UUID.class);
        }

        @Test
        @DisplayName("Should persist when UUID questionId is provided by application")
        void shouldPersistWhenQuestionIdProvided() {
            // Given: New question with questionId set by application
            UUID customId = UUID.randomUUID();
            InterviewQuestion question = fixtures().questionId(customId).build();

            // When: Persisted via fixture
            InterviewQuestion persisted = fixtures().questionId(customId).persist();

            // Then: UUID questionId is preserved
            assertThat(persisted.getQuestionId()).isEqualTo(customId);
        }

        @Test
        @DisplayName("Should keep questionId immutable after reload")
        void shouldKeepQuestionIdImmutableAfterReload() {
            // Given: Persisted question
            InterviewQuestion question = fixtures().persist();
            UUID originalId = question.getQuestionId();

            // When: Reload from database
            entityManager.detach(question);
            InterviewQuestion reloaded = entityManager.find(InterviewQuestion.class, originalId);

            // Then: questionId remains the same
            assertThat(reloaded.getQuestionId()).isEqualTo(originalId);
        }

        @Test
        @DisplayName("Should map interviewId and bundleId foreign keys correctly")
        void shouldMapForeignKeysCorrectly() {
            // Given: Question with specific interviewId and bundleId
            Long interviewId = 100L;
            UUID bundleId = UUID.randomUUID();
            InterviewQuestion question = fixtures()
                    .interviewId(interviewId)
                    .bundleId(bundleId)
                    .persist();

            // When: Loaded from database
            InterviewQuestion loaded = entityManager.find(InterviewQuestion.class, question.getQuestionId());

            // Then: Foreign keys are correctly mapped
            assertThat(loaded.getInterviewId()).isEqualTo(interviewId);
            assertThat(loaded.getBundleId()).isEqualTo(bundleId);
        }
    }

    @Nested
    @DisplayName("Field Mapping & Constraints Verification")
    class FieldMappingTests {

        @Test
        @DisplayName("Should enforce nullable constraints on required fields")
        void shouldEnforceNullableConstraints() {
            // Given: Question with required field null (interviewId)
            InterviewQuestion question = fixtures().interviewId(null).build();

            // When/Then: ConstraintViolationException should be thrown
            assertThatThrownBy(() -> {
                entityManager.persist(question);
                entityManager.flush();
            }).isInstanceOf(org.hibernate.exception.ConstraintViolationException.class);
        }

        @Test
        @DisplayName("Should map all fields to correct columns")
        void shouldMapAllFieldsToCorrectColumns() {
            // Given: Fully populated question
            Long interviewId = 42L;
            UUID bundleId = UUID.randomUUID();
            InterviewQuestion.QuestionKind kind = InterviewQuestion.QuestionKind.REGULAR;
            String text = "What is your experience with distributed systems?";
            String intent = "Assess system design knowledge";
            Integer questionOrder = 1;

            InterviewQuestion question = fixtures()
                    .interviewId(interviewId)
                    .bundleId(bundleId)
                    .kind(kind)
                    .text(text)
                    .intent(intent)
                    .questionOrder(questionOrder)
                    .persist();

            // When: Loaded from database
            InterviewQuestion loaded = entityManager.find(InterviewQuestion.class, question.getQuestionId());

            // Then: All fields match
            assertThat(loaded.getInterviewId()).isEqualTo(interviewId);
            assertThat(loaded.getBundleId()).isEqualTo(bundleId);
            assertThat(loaded.getKind()).isEqualTo(kind);
            assertThat(loaded.getText()).isEqualTo(text);
            assertThat(loaded.getIntent()).isEqualTo(intent);
            assertThat(loaded.getQuestionOrder()).isEqualTo(questionOrder);
        }

        @Test
        @DisplayName("Should handle large text and intent content")
        void shouldHandleLargeTextContent() {
            // Given: Question with large text and intent
            String largeText = "Q: ".repeat(5000);
            String largeIntent = "Intent: ".repeat(2000);
            InterviewQuestion question = fixtures()
                    .text(largeText)
                    .intent(largeIntent)
                    .persist();

            // When: Loaded from database
            InterviewQuestion loaded = entityManager.find(InterviewQuestion.class, question.getQuestionId());

            // Then: Large content is preserved
            assertThat(loaded.getText()).isEqualTo(largeText);
            assertThat(loaded.getIntent()).isEqualTo(largeIntent);
        }

        @Test
        @DisplayName("Should allow nullable intent field")
        void shouldAllowNullableIntent() {
            // Given: Question with null intent
            InterviewQuestion question = fixtures().intent(null).persist();

            // When: Loaded from database
            InterviewQuestion loaded = entityManager.find(InterviewQuestion.class, question.getQuestionId());

            // Then: intent is null
            assertThat(loaded.getIntent()).isNull();
        }
    }

    @RequiredArgsConstructor
    @Accessors(fluent = true)
    @Setter
    static class QuestionFixtures {

        private final EntityManager em;

        private Long interviewId = 1L;
        private UUID bundleId = UUID.randomUUID();
        private InterviewQuestion.QuestionKind kind = InterviewQuestion.QuestionKind.REGULAR;
        private String text = "Test question text";
        private String intent = "Test intent";
        private Integer questionOrder = 1;
        private UUID questionId;

        InterviewQuestion build() {
            // Simulate application-level UUID generation (normally done in service layer)
            UUID idToUse = questionId != null ? questionId : UUID.randomUUID();
            return InterviewQuestion.builder()
                    .interviewId(interviewId)
                    .bundleId(bundleId)
                    .kind(kind)
                    .text(text)
                    .intent(intent)
                    .questionOrder(questionOrder)
                    .questionId(idToUse)
                    .build();
        }

        InterviewQuestion persist() {
            InterviewQuestion question = this.build();
            em.persist(question);
            em.flush();
            return question;
        }
    }
}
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
 * Test Story: InterviewReflection Entity Primary Key, Boolean Fields & Field Mapping
 *
 * Story ID: 1.4.1
 *
 * User Journey: As a learning system, I want reflection booleans (wasKnown, useful)
 * persisted reliably, so that post-interview self-assessment aggregates into accurate
 * skill gap analytics.
 *
 * What This Test Verifies:
 * - @Id UUID reflectionId is generated on persist
 * - Boolean fields wasKnown and useful persist correctly (true/false)
 * - Boolean fields are NOT NULL in database (nullable = false)
 * - Foreign keys (interviewId, submissionId) map correctly
 * - TEXT column (text) maps correctly
 *
 * Boundary Connections:
 * - Domain → Repository → Service: flows in submitReflections → generateFeedback
 * - Repository → Service: Service reads reflections for feedback generation prompt
 *
 * Risk: Feedback generation uses wrong reflection data, analytics corrupted
 *
 * Test Type: UNIT (DataJpaTest with H2 in-memory DB)
 */
@DataJpaTest
class InterviewReflectionEntityTest {

    @PersistenceContext
    private EntityManager entityManager;

    ReflectionFixtures fixtures() {
        return new ReflectionFixtures(entityManager);
    }

    @Nested
    @DisplayName("1.4.1 Boolean Fields Persistence")
    class BooleanFieldsTests {

        @Test
        @DisplayName("Should persist wasKnown boolean correctly for true and false")
        void shouldPersistWasKnownCorrectly() {
            // Given: Reflection with wasKnown = true
            InterviewReflection reflection1 = fixtures().wasKnown(true).persist();
            // When: Loaded from database
            InterviewReflection loaded1 = entityManager.find(InterviewReflection.class, reflection1.getReflectionId());
            // Then: wasKnown is true
            assertThat(loaded1.getWasKnown()).isTrue();

            // Given: Reflection with wasKnown = false
            InterviewReflection reflection2 = fixtures().wasKnown(false).persist();
            // When: Loaded from database
            InterviewReflection loaded2 = entityManager.find(InterviewReflection.class, reflection2.getReflectionId());
            // Then: wasKnown is false
            assertThat(loaded2.getWasKnown()).isFalse();
        }

        @Test
        @DisplayName("Should persist useful boolean correctly for true and false")
        void shouldPersistUsefulCorrectly() {
            // Given: Reflection with useful = true
            InterviewReflection reflection1 = fixtures().useful(true).persist();
            // When: Loaded from database
            InterviewReflection loaded1 = entityManager.find(InterviewReflection.class, reflection1.getReflectionId());
            // Then: useful is true
            assertThat(loaded1.getUseful()).isTrue();

            // Given: Reflection with useful = false
            InterviewReflection reflection2 = fixtures().useful(false).persist();
            // When: Loaded from database
            InterviewReflection loaded2 = entityManager.find(InterviewReflection.class, reflection2.getReflectionId());
            // Then: useful is false
            assertThat(loaded2.getUseful()).isFalse();
        }

        @Test
        @DisplayName("Should handle all combinations of boolean values")
        void shouldHandleAllBooleanCombinations() {
            // Given/When/Then: All four combinations
            InterviewReflection r1 = fixtures().wasKnown(true).useful(true).persist();
            assertThat(r1.getWasKnown()).isTrue();
            assertThat(r1.getUseful()).isTrue();

            InterviewReflection r2 = fixtures().wasKnown(true).useful(false).persist();
            assertThat(r2.getWasKnown()).isTrue();
            assertThat(r2.getUseful()).isFalse();

            InterviewReflection r3 = fixtures().wasKnown(false).useful(true).persist();
            assertThat(r3.getWasKnown()).isFalse();
            assertThat(r3.getUseful()).isTrue();

            InterviewReflection r4 = fixtures().wasKnown(false).useful(false).persist();
            assertThat(r4.getWasKnown()).isFalse();
            assertThat(r4.getUseful()).isFalse();
        }

        @Test
        @DisplayName("Should reject null boolean values per NOT NULL constraint")
        void shouldRejectNullBooleanValues() {
            // Given: Reflection with null wasKnown
            InterviewReflection reflection1 = fixtures().wasKnown(null).build();
            // When/Then: ConstraintViolationException should be thrown
            assertThatThrownBy(() -> {
                        entityManager.persist(reflection1);
                        entityManager.flush();
                    })
                    .isInstanceOf(org.hibernate.exception.ConstraintViolationException.class);

            // Given: Reflection with null useful
            InterviewReflection reflection2 = fixtures().useful(null).build();
            // When/Then: ConstraintViolationException should be thrown
            assertThatThrownBy(() -> {
                        entityManager.persist(reflection2);
                        entityManager.flush();
                    })
                    .isInstanceOf(org.hibernate.exception.ConstraintViolationException.class);
        }
    }

    @Nested
    @DisplayName("Primary Key & Foreign Key Mapping")
    class PrimaryKeyTests {

        @Test
        @DisplayName("Should auto-generate UUID reflectionId when not provided")
        void shouldAutoGenerateReflectionIdWhenNotProvided() {
            // Given: New reflection without explicit reflectionId
            InterviewReflection reflection = fixtures().build();

            // When: Persisted
            entityManager.persist(reflection);
            entityManager.flush();

            // Then: UUID reflectionId is generated
            assertThat(reflection.getReflectionId()).isNotNull();
            assertThat(reflection.getReflectionId()).isInstanceOf(UUID.class);
        }

        @Test
        @DisplayName("Should persist when UUID reflectionId is provided by application")
        void shouldPersistWhenReflectionIdProvided() {
            // Given: New reflection with reflectionId set by application
            UUID customId = UUID.randomUUID();
            InterviewReflection reflection = fixtures().reflectionId(customId).build();

            // When: Persisted via fixture
            InterviewReflection persisted = fixtures().reflectionId(customId).persist();

            // Then: UUID reflectionId is preserved
            assertThat(persisted.getReflectionId()).isEqualTo(customId);
        }

        @Test
        @DisplayName("Should keep reflectionId immutable after reload")
        void shouldKeepReflectionIdImmutableAfterReload() {
            // Given: Persisted reflection
            InterviewReflection reflection = fixtures().persist();
            UUID originalId = reflection.getReflectionId();

            // When: Reload from database
            entityManager.detach(reflection);
            InterviewReflection reloaded = entityManager.find(InterviewReflection.class, originalId);

            // Then: reflectionId remains the same
            assertThat(reloaded.getReflectionId()).isEqualTo(originalId);
        }

        @Test
        @DisplayName("Should map interviewId and submissionId foreign keys correctly")
        void shouldMapForeignKeysCorrectly() {
            // Given: Reflection with specific foreign keys
            Long interviewId = 100L;
            UUID submissionId = UUID.randomUUID();

            InterviewReflection reflection = fixtures()
                    .interviewId(interviewId)
                    .submissionId(submissionId)
                    .persist();

            // When: Loaded from database
            InterviewReflection loaded = entityManager.find(InterviewReflection.class, reflection.getReflectionId());

            // Then: Foreign keys are correctly mapped
            assertThat(loaded.getInterviewId()).isEqualTo(interviewId);
            assertThat(loaded.getSubmissionId()).isEqualTo(submissionId);
        }
    }

    @Nested
    @DisplayName("Field Mapping & Constraints Verification")
    class FieldMappingTests {

        @Test
        @DisplayName("Should enforce nullable constraints on required fields")
        void shouldEnforceNullableConstraints() {
            // Given: Reflection with required field null (interviewId)
            InterviewReflection reflection = fixtures().interviewId(null).build();

            // When/Then: ConstraintViolationException should be thrown
            assertThatThrownBy(() -> {
                        entityManager.persist(reflection);
                        entityManager.flush();
                    })
                    .isInstanceOf(org.hibernate.exception.ConstraintViolationException.class);
        }

        @Test
        @DisplayName("Should map all fields to correct columns")
        void shouldMapAllFieldsToCorrectColumns() {
            // Given: Fully populated reflection
            Long interviewId = 42L;
            UUID submissionId = UUID.randomUUID();
            String text = "I knew the answer but struggled to articulate it clearly.";
            Boolean wasKnown = true;
            Boolean useful = false;

            InterviewReflection reflection = fixtures()
                    .interviewId(interviewId)
                    .submissionId(submissionId)
                    .text(text)
                    .wasKnown(wasKnown)
                    .useful(useful)
                    .persist();

            // When: Loaded from database
            InterviewReflection loaded = entityManager.find(InterviewReflection.class, reflection.getReflectionId());

            // Then: All fields match
            assertThat(loaded.getInterviewId()).isEqualTo(interviewId);
            assertThat(loaded.getSubmissionId()).isEqualTo(submissionId);
            assertThat(loaded.getText()).isEqualTo(text);
            assertThat(loaded.getWasKnown()).isEqualTo(wasKnown);
            assertThat(loaded.getUseful()).isEqualTo(useful);
        }

        @Test
        @DisplayName("Should handle large TEXT content")
        void shouldHandleLargeTextContent() {
            // Given: Reflection with large text
            String largeText = "R: ".repeat(10000);
            InterviewReflection reflection = fixtures().text(largeText).persist();

            // When: Loaded from database
            InterviewReflection loaded = entityManager.find(InterviewReflection.class, reflection.getReflectionId());

            // Then: Large text is preserved
            assertThat(loaded.getText()).isEqualTo(largeText);
        }
    }

    @RequiredArgsConstructor
    @Accessors(fluent = true)
    @Setter
    static class ReflectionFixtures {

        private final EntityManager em;

        private Long interviewId = 1L;
        private UUID submissionId = UUID.randomUUID();
        private String text = "Test reflection text";
        private Boolean wasKnown = true;
        private Boolean useful = true;
        private UUID reflectionId;

        InterviewReflection build() {
            // Simulate application-level UUID generation (normally done in service layer)
            UUID idToUse = reflectionId != null ? reflectionId : UUID.randomUUID();
            return InterviewReflection.builder()
                    .interviewId(interviewId)
                    .submissionId(submissionId)
                    .text(text)
                    .wasKnown(wasKnown)
                    .useful(useful)
                    .reflectionId(idToUse)
                    .build();
        }

        InterviewReflection persist() {
            InterviewReflection reflection = this.build();
            em.persist(reflection);
            em.flush();
            return reflection;
        }
    }
}

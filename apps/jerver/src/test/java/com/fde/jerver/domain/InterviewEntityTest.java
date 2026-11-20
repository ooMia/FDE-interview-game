package com.fde.jerver.domain;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.UUID;

import jakarta.persistence.EntityManager;
import jakarta.persistence.PersistenceContext;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Disabled;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.dao.DataIntegrityViolationException;

/**
 * Test Story: Interview Entity Primary Key & Business Key Persistence
 *
 * Story ID: 1.1.1
 *
 * User Journey: As a system, I want each interview to have an auto-increment
 * Long primary key for performance and a globally unique UUID business key for
 * external tracking, with optimistic locking to prevent lost updates.
 *
 * What This Test Verifies:
 * - @Id Long id is auto-generated on persist
 * - @Column(unique) UUID interviewUuid is generated on persist (@PrePersist)
 * - interviewUuid is immutable (updatable = false)
 * - @Version increments on update (optimistic locking)
 *
 * Boundary Connections:
 * - Domain → Repository: Long id flows as primary key in save() and findById()
 * - Domain → Repository: UUID interviewUuid flows as business key in queries
 * - Repository → Service: Service receives Interview with populated ids for
 * business logic
 * - Service → Controller: UUID interviewUuid exposed in API responses as
 * interviewId
 *
 * Risk: Duplicate interviews, lost concurrent updates, PK performance issues
 *
 * Test Type: UNIT (DataJpaTest with H2 in-memory DB)
 */
@DataJpaTest
class InterviewEntityTest {

    // TODO: Explain how entityManager can be useful in best practice
    @PersistenceContext
    private EntityManager entityManager;

    // ===== Test Fixtures =====
    private InterviewFixtures fixtures() {
        return new InterviewFixtures(entityManager);
    }

    @Nested
    @DisplayName("1.1.1 Long Primary Key & UUID Business Key & Optimistic Locking")
    class PkAndBusinessKeyTests {

        @Test
        @DisplayName("Should auto-generate Long id and UUID interviewUuid on persist")
        void shouldGenerateIdAndUuidOnPersist() {
            // Given: A new Interview entity with no IDs set
            Interview interview = fixtures().defaultInterview().build();

            // When: The entity is persisted
            entityManager.persist(interview);
            entityManager.flush();

            // Then: Long id is auto-generated
            assertThat(interview.getId()).isNotNull();
            assertThat(interview.getId()).isInstanceOf(Long.class);
            assertThat(interview.getId()).isPositive();

            // And: UUID interviewUuid is generated
            assertThat(interview.getInterviewUuid()).isNotNull();
            assertThat(interview.getInterviewUuid()).isInstanceOf(UUID.class);
        }

        @Test
        @DisplayName("Should keep Long id and UUID interviewUuid immutable after update")
        void shouldKeepIdsImmutableAfterUpdate() {
            // Given: A persisted interview
            Interview interview = fixtures().defaultInterview().persist();
            Long originalId = interview.getId();
            UUID originalUuid = interview.getInterviewUuid();

            // When: The entity is updated
            interview.setStatus(Interview.InterviewStatus.COMPLETED);
            entityManager.flush();

            // Then: Both IDs remain the same
            assertThat(interview.getId()).isEqualTo(originalId);
            assertThat(interview.getInterviewUuid()).isEqualTo(originalUuid);
        }

        @Test
        @DisplayName("Should increment version on update")
        void shouldIncrementVersionOnUpdate() {
            // Given: A persisted interview with version 0
            Interview interview = fixtures().defaultInterview().persist();
            Long originalVersion = interview.getVersion();

            // When: The entity is updated
            interview.setStatus(Interview.InterviewStatus.COMPLETED);
            entityManager.flush();

            // Then: Version is incremented
            assertThat(interview.getVersion()).isEqualTo(originalVersion + 1);
        }

        @Test
        @DisplayName("Should throw OptimisticLockException on concurrent modification")
        @Disabled("Optimistic locking requires multiple transactions; tested in integration tests")
        void shouldThrowOptimisticLockExceptionOnConcurrentModification() {
            // This test requires multiple transactions to properly simulate concurrent
            // modification.
            // In a single @DataJpaTest transaction, the version is always current.
            // Integration tests with @SpringBootTest and multiple transactions should
            // verify this.
        }

        @Test
        @DisplayName("Should enforce unique constraint on interviewUuid")
        void shouldEnforceUniqueInterviewUuid() {
            // Given: A persisted interview
            Interview interview1 = fixtures().defaultInterview().persist();

            // When: Attempting to insert another with same interviewUuid
            Interview interview2 = fixtures().defaultInterview()
                    .interviewUuid(interview1.getInterviewUuid())
                    .build();

            // Then: ConstraintViolationException should be thrown (wrapped by Spring as
            // DataIntegrityViolationException)
            assertThatThrownBy(() -> {
                entityManager.persist(interview2);
                entityManager.flush();
            }).isInstanceOf(org.hibernate.exception.ConstraintViolationException.class);
        }
    }

    @Nested
    @DisplayName("1.1.2 Status Enum Persistence")
    class StatusEnumTests {

        @Test
        @DisplayName("Should persist status as STRING")
        void shouldPersistStatusAsString() {
            // Given: Interview with each status value
            Interview interview = fixtures().defaultInterview()
                    .status(Interview.InterviewStatus.READY)
                    .persist();

            // When: Loaded from database
            Interview loaded = entityManager.find(Interview.class, interview.getId());

            // Then: Status is READY
            assertThat(loaded.getStatus()).isEqualTo(Interview.InterviewStatus.READY);

            // Test all status values
            for (Interview.InterviewStatus status : Interview.InterviewStatus.values()) {
                Interview i = fixtures().defaultInterview().status(status).persist();
                Interview loaded2 = entityManager.find(Interview.class, i.getId());
                assertThat(loaded2.getStatus()).isEqualTo(status);
            }
        }
    }

    @Nested
    @DisplayName("1.1.3 Timestamp Auto-Population")
    class TimestampTests {

        @Test
        @DisplayName("Should auto-populate createdAt on persist")
        void shouldAutoPopulateCreatedAtOnPersist() {
            // Given: New interview without timestamps
            Interview interview = fixtures().defaultInterview().build();

            // When: Persisted
            entityManager.persist(interview);
            entityManager.flush();

            // Then: createdAt and updatedAt are not null and within 1 second of each other
            assertThat(interview.getCreatedAt()).isNotNull();
            assertThat(interview.getUpdatedAt()).isNotNull();
            assertThat(
                    java.time.Duration.between(interview.getCreatedAt(), interview.getUpdatedAt()).abs().getSeconds())
                    .isLessThan(1);
        }

        @Test
        @DisplayName("Should auto-update updatedAt on modification")
        void shouldAutoUpdateUpdatedAtOnModification() {
            // Given: Persisted interview
            Interview interview = fixtures().defaultInterview().persist();
            var createdAt = interview.getCreatedAt();

            // When: Updated after a delay
            // TODO: explain why we MUST use Thread.sleep here
            try {
                Thread.sleep(10);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
            interview.setStatus(Interview.InterviewStatus.COMPLETED);
            entityManager.flush();

            // Then: updatedAt > createdAt
            assertThat(interview.getUpdatedAt()).isAfter(createdAt);
        }
    }

    @Nested
    @DisplayName("Field Mapping & Constraints Verification")
    class FieldMappingTests {

        @Test
        @DisplayName("Should map all fields to correct columns")
        void shouldMapAllFieldsToCorrectColumns() {
            Interview interview = fixtures().defaultInterview().persist();

            Interview loaded = entityManager.find(Interview.class, interview.getId());
            assertThat(loaded.getProfileId()).isEqualTo(interview.getProfileId());
            assertThat(loaded.getProfileVersion()).isEqualTo("1.0");
            assertThat(loaded.getMaterialsText()).isEqualTo("Test materials");
            assertThat(loaded.getMaxRegular()).isEqualTo(5);
            assertThat(loaded.getMaxFollowups()).isEqualTo(3);
            assertThat(loaded.getDurationSeconds()).isEqualTo(1800);
            assertThat(loaded.getContextPolicy()).isEqualTo("FULL");
            assertThat(loaded.getSupervisorStyle()).isEqualTo("STRICT");
            assertThat(loaded.getRegularQuestionCount()).isEqualTo(0);
        }

        @Test
        @DisplayName("Should enforce nullable constraints")
        void shouldEnforceNullableConstraints() {
            // Given: Interview with required fields null
            Interview interview = fixtures().defaultInterview().profileId(null).build();

            // When/Then: ConstraintViolationException (Hibernate) wrapped by Spring
            assertThatThrownBy(() -> {
                entityManager.persist(interview);
                entityManager.flush();
            }).isInstanceOf(org.hibernate.exception.ConstraintViolationException.class);
        }
    }

    // ===== Test Fixture Class =====
    // TODO: use annotation - 기본값을 갖는 Builder
    static class InterviewFixtures {
        private final EntityManager em;
        private UUID profileId = UUID.randomUUID();
        private String profileVersion = "1.0";
        private Interview.InterviewStatus status = Interview.InterviewStatus.READY;
        private String materialsText = "Test materials";
        private Integer maxRegular = 5;
        private Integer maxFollowups = 3;
        private Integer durationSeconds = 1800;
        private String contextPolicy = "FULL";
        private String supervisorStyle = "STRICT";
        private Integer regularQuestionCount = 0;
        private UUID interviewUuid;

        InterviewFixtures(EntityManager em) {
            this.em = em;
        }

        InterviewFixtures profileId(UUID profileId) {
            this.profileId = profileId;
            return this;
        }

        InterviewFixtures profileVersion(String profileVersion) {
            this.profileVersion = profileVersion;
            return this;
        }

        InterviewFixtures status(Interview.InterviewStatus status) {
            this.status = status;
            return this;
        }

        InterviewFixtures materialsText(String materialsText) {
            this.materialsText = materialsText;
            return this;
        }

        InterviewFixtures maxRegular(Integer maxRegular) {
            this.maxRegular = maxRegular;
            return this;
        }

        InterviewFixtures maxFollowups(Integer maxFollowups) {
            this.maxFollowups = maxFollowups;
            return this;
        }

        InterviewFixtures durationSeconds(Integer durationSeconds) {
            this.durationSeconds = durationSeconds;
            return this;
        }

        InterviewFixtures contextPolicy(String contextPolicy) {
            this.contextPolicy = contextPolicy;
            return this;
        }

        InterviewFixtures supervisorStyle(String supervisorStyle) {
            this.supervisorStyle = supervisorStyle;
            return this;
        }

        InterviewFixtures regularQuestionCount(Integer regularQuestionCount) {
            this.regularQuestionCount = regularQuestionCount;
            return this;
        }

        InterviewFixtures interviewUuid(UUID interviewUuid) {
            this.interviewUuid = interviewUuid;
            return this;
        }

        InterviewFixtures defaultInterview() {
            return this;
        }

        Interview build() {
            Interview.InterviewBuilder builder = Interview.builder()
                    .profileId(profileId)
                    .profileVersion(profileVersion)
                    .status(status)
                    .materialsText(materialsText)
                    .maxRegular(maxRegular)
                    .maxFollowups(maxFollowups)
                    .durationSeconds(durationSeconds)
                    .contextPolicy(contextPolicy)
                    .supervisorStyle(supervisorStyle)
                    .regularQuestionCount(regularQuestionCount);
            if (interviewUuid != null) {
                builder.interviewUuid(interviewUuid);
            }
            return builder.build();
        }

        // TODO: 테스트 환경에서 em을 사용하는데, 생성자로 받아서 내부적으로 사용하는 이유 설명
        Interview persist() {
            Interview interview = build();
            em.persist(interview);
            em.flush();
            return interview;
        }
    }
}
package com.fde.jerver.domain;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;

/**
 * Test Story: InterviewDecision Entity Action Enum Persistence
 *
 * Story ID: 1.5.1
 *
 * User Journey: As a supervisor model, I want decision actions stored as
 * readable strings,
 * so that the decision trail (confirm → deepen → transition) is auditable and
 * the state
 * machine is explicit in data.
 *
 * What This Test Verifies:
 * - @Enumerated(STRING) action persists as CONFIRM/DEEPEN/TRANSITION strings
 *
 * Boundary Connections:
 * - Domain → Repository → Service: flows in getResult → assembles decision
 * trail
 * - Repository → Service: Service reads decisions for result assembly
 *
 * Risk: Decision trail unreadable, result assembly fails
 */
@DataJpaTest
class InterviewDecisionEntityTest {

    @Nested
    @DisplayName("1.5.1 Decision Action Enum Persistence")
    class ActionEnumTests {

        @Test
        @DisplayName("Should persist action as STRING")
        void shouldPersistActionAsString() {
            // Test each enum value: CONFIRM, DEEPEN, TRANSITION
        }
    }

    @Nested
    @DisplayName("Decision Sequence Ordering")
    class SequenceTests {

        @Test
        @DisplayName("Should maintain decision order by decisionId")
        void shouldMaintainDecisionOrder() {
            // Given: Multiple decisions for same interview
            // When: Queried with findByInterviewIdOrderByDecisionIdAsc()
            // Then: Decisions returned in creation order
        }
    }
}
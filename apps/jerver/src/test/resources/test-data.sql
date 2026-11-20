-- Test data for JERver domain entity tests
-- This file is executed before each @DataJpaTest method when @Sql is used

-- Clean up any existing data (order matters due to FK constraints)
DELETE FROM interview_reflections;
DELETE FROM interview_decisions;
DELETE FROM interview_answers;
DELETE FROM interview_questions;
DELETE FROM interview_feedback;
DELETE FROM interviews;

-- Insert test interview
INSERT INTO interviews (
    interview_id,
    profile_id,
    profile_version,
    status,
    materials_text,
    max_regular,
    max_followups,
    duration_seconds,
    context_policy,
    supervisor_style,
    current_question_id,
    regular_question_count,
    question_deadline,
    interview_deadline,
    last_error,
    created_at,
    updated_at,
    version
) VALUES (
    '11111111-1111-1111-1111-111111111111',
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
    '1.0',
    'READY',
    'Test interview materials',
    5,
    3,
    1800,
    'FULL',
    'STRICT',
    NULL,
    0,
    NULL,
    NULL,
    NULL,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP,
    0
);

-- Insert second interview for pagination tests
INSERT INTO interviews (
    interview_id,
    profile_id,
    profile_version,
    status,
    materials_text,
    max_regular,
    max_followups,
    duration_seconds,
    context_policy,
    supervisor_style,
    current_question_id,
    regular_question_count,
    question_deadline,
    interview_deadline,
    last_error,
    created_at,
    updated_at,
    version
) VALUES (
    '22222222-2222-2222-2222-222222222222',
    'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
    '1.0',
    'COMPLETED',
    'Another interview',
    3,
    2,
    1200,
    'MINIMAL',
    'FRIENDLY',
    NULL,
    3,
    NULL,
    NULL,
    NULL,
    CURRENT_TIMESTAMP - INTERVAL '1 day',
    CURRENT_TIMESTAMP - INTERVAL '1 day',
    0
);

-- Insert expired interview for cleanup tests
INSERT INTO interviews (
    interview_id,
    profile_id,
    profile_version,
    status,
    materials_text,
    max_regular,
    max_followups,
    duration_seconds,
    context_policy,
    supervisor_style,
    current_question_id,
    regular_question_count,
    question_deadline,
    interview_deadline,
    last_error,
    created_at,
    updated_at,
    version
) VALUES (
    '33333333-3333-3333-3333-333333333333',
    'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
    '1.0',
    'READY',
    'Expired interview',
    5,
    3,
    1800,
    'FULL',
    'STRICT',
    NULL,
    0,
    CURRENT_TIMESTAMP - INTERVAL '1 hour',
    CURRENT_TIMESTAMP - INTERVAL '30 minutes',
    NULL,
    CURRENT_TIMESTAMP - INTERVAL '2 hours',
    CURRENT_TIMESTAMP - INTERVAL '2 hours',
    0
);

-- Insert test questions for first interview
INSERT INTO interview_questions (
    question_id,
    interview_id,
    question_order,
    kind,
    question_text,
    created_at
) VALUES
    ('q1111111-1111-1111-1111-111111111111', '11111111-1111-1111-1111-111111111111', 1, 'REGULAR', 'First regular question', CURRENT_TIMESTAMP),
    ('q2222222-2222-2222-2222-222222222222', '11111111-1111-1111-1111-111111111111', 2, 'REGULAR', 'Second regular question', CURRENT_TIMESTAMP),
    ('q3333333-3333-3333-3333-333333333333', '11111111-1111-1111-1111-111111111111', 3, 'CLARIFICATION', 'First clarification question', CURRENT_TIMESTAMP);

-- Insert test questions for second interview
INSERT INTO interview_questions (
    question_id,
    interview_id,
    question_order,
    kind,
    question_text,
    created_at
) VALUES
    ('q4444444-4444-4444-4444-444444444444', '22222222-2222-2222-2222-222222222222', 1, 'REGULAR', 'Another interview Q1', CURRENT_TIMESTAMP);

-- Insert test answers
INSERT INTO interview_answers (
    answer_id,
    interview_id,
    question_id,
    submission_id,
    input_mode,
    answer_text,
    received_at,
    created_at
) VALUES
    ('a1111111-1111-1111-1111-111111111111', '11111111-1111-1111-1111-111111111111', 'q1111111-1111-1111-1111-111111111111', 'sub-001', 'TEXT', 'My answer to first question', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP),
    ('a2222222-2222-2222-2222-222222222222', '11111111-1111-1111-1111-111111111111', 'q2222222-2222-2222-2222-222222222222', 'sub-002', 'TEXT', 'My answer to second question', CURRENT_TIMESTAMP + INTERVAL '1 minute', CURRENT_TIMESTAMP + INTERVAL '1 minute');

-- Insert test reflections
INSERT INTO interview_reflections (
    reflection_id,
    interview_id,
    answer_id,
    submission_id,
    was_known,
    useful,
    created_at
) VALUES
    ('r1111111-1111-1111-1111-111111111111', '11111111-1111-1111-1111-111111111111', 'a1111111-1111-1111-1111-111111111111', 'sub-001', true, true, CURRENT_TIMESTAMP),
    ('r2222222-2222-2222-2222-222222222222', '11111111-1111-1111-1111-111111111111', 'a2222222-2222-2222-2222-222222222222', 'sub-002', false, true, CURRENT_TIMESTAMP);

-- Insert test decisions
INSERT INTO interview_decisions (
    decision_id,
    interview_id,
    submission_id,
    action,
    rationale,
    created_at
) VALUES
    ('d1111111-1111-1111-1111-111111111111', '11111111-1111-1111-1111-111111111111', 'sub-001', 'CONFIRM', 'Answer was correct', CURRENT_TIMESTAMP),
    ('d2222222-2222-2222-2222-222222222222', '11111111-1111-1111-1111-111111111111', 'sub-002', 'DEEPEN', 'Need more detail', CURRENT_TIMESTAMP);

-- Insert test feedback
INSERT INTO interview_feedback (
    feedback_id,
    interview_id,
    status,
    content,
    created_at,
    updated_at
) VALUES
    ('f1111111-1111-1111-1111-111111111111', '22222222-2222-2222-2222-222222222222', 'COMPLETED', 'Great job!', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
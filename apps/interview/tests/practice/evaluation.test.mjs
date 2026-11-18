import test from "node:test";
import assert from "node:assert/strict";
import { validateEvaluation } from "../../src/practice/evaluation.js";

const session = () => ({
  mode: "server",
  backendId: "interview-1",
  backendStatus: "completed",
  answers: [
    {
      id: "answer-1",
      questionId: "question-1",
      text: "비용을 비교하고 동일한 조건의 로그에서 응답 시간을 확인했습니다.",
    },
    {
      id: "answer-2",
      questionId: "question-2",
      text: "정확도는 아직 측정하지 않았습니다. 캐시 동작만 확인했습니다.",
    },
  ],
  gaps: [],
});
const evidence = (n = 1) => ({
  submission_id: `answer-${n}`,
  question_id: `question-${n}`,
  quote: n === 1 ? "동일한 조건의 로그" : "정확도는 아직 측정하지 않았습니다.",
});
function result() {
  return {
    interview_id: "interview-1",
    outcome: "deferred",
    score: null,
    reflection_submitted: true,
    raw_response: "must never retain",
    final_feedback: {
      status: "ready",
      request_id: "feedback-1",
      error: null,
      content: {
        summary: "실행 이유와 일부 검증을 설명했고 정확도는 미확인입니다.",
        reviews: [1, 2].map((n) => ({
          submission_id: `answer-${n}`,
          question_id: `question-${n}`,
          opinion: n === 1 ? "비교와 관찰을 연결했습니다." : "확인한 동작과 미확인을 구분했습니다.",
          criteria: ["specificity", "reasoning", "verification"].map((c) => ({
            criterion: c,
            rating: n === 1 ? "supported" : "partial",
            rationale: "해당 답변의 사례와 확인 범위를 기준으로 판단했습니다.",
          })),
          evidence: [evidence(n)],
        })),
        strengths: [{ message: "확인한 범위를 구분합니다.", evidence: [evidence(2)] }],
        improvements: [{ message: "정확도 비교 조건을 준비하세요.", evidence: [evidence(2)] }],
        next_steps: [{ message: "같은 자료로 비교한 로그를 정리하세요.", evidence: [evidence(1)] }],
        limitations: ["실제 수행 능력과 채용 결과를 판단하지 않습니다."],
      },
    },
  };
}

test("canonical evaluation retains three evidence-anchored axes for every answer and strips raw fields", () => {
  const input = result();
  const normalized = validateEvaluation(input, session());
  assert.equal(normalized.interviewId, "interview-1");
  assert.equal(normalized.reflectionSubmitted, true);
  assert.equal(normalized.feedback.status, "ready");
  assert.equal(normalized.feedback.content.reviews.length, 2);
  assert.equal(normalized.feedback.content.reviews[0].criteria.length, 3);
  assert.equal(normalized.feedback.requestId, "feedback-1");
  assert.ok(!JSON.stringify(normalized).includes("must never retain"));
  assert.notEqual(normalized.feedback.content, input.final_feedback.content);
});

test("hallucinated quotes and evidence from another answer are rejected", () => {
  for (const mutate of [
    (r) => (r.final_feedback.content.reviews[0].evidence[0].quote = "없었던 문장"),
    (r) => (r.final_feedback.content.reviews[0].evidence = [evidence(2)]),
    (r) => (r.final_feedback.content.next_steps[0].evidence[0].question_id = "other-question"),
  ]) {
    const r = result();
    mutate(r);
    assert.throws(() => validateEvaluation(r, session()));
  }
});

test("missing or duplicate axes, unknown ratings and incomplete answer coverage are rejected", () => {
  for (const mutate of [
    (r) => r.final_feedback.content.reviews[0].criteria.pop(),
    (r) => (r.final_feedback.content.reviews[0].criteria[1].criterion = "specificity"),
    (r) => (r.final_feedback.content.reviews[0].criteria[0].rating = "unqualified"),
    (r) => r.final_feedback.content.reviews.pop(),
    (r) => (r.final_feedback.content.reviews[1] = r.final_feedback.content.reviews[0]),
  ]) {
    const r = result();
    mutate(r);
    assert.throws(() => validateEvaluation(r, session()));
  }
});

test("identity, no-score policy, explicit reflection and completion gate are enforced", () => {
  for (const mutate of [
    (r) => (r.interview_id = "different"),
    (r) => (r.score = 75),
    (r) => (r.outcome = "pass"),
    (r) => (r.reflection_submitted = false),
    (r) => (r.outcome = "interrupted"),
  ]) {
    const r = result();
    mutate(r);
    assert.throws(() => validateEvaluation(r, session()));
  }
});

test("empty, generating and safe error states remain explicit without echoing provider details", () => {
  for (const status of ["not_requested", "generating", "error"]) {
    const r = result();
    r.final_feedback = {
      status,
      content: null,
      error:
        status === "error"
          ? { code: "authentication", message: "private-key-must-not-echo", retryable: false }
          : null,
      request_id: null,
    };
    if (status === "not_requested") r.reflection_submitted = false;
    const normalized = validateEvaluation(r, session());
    assert.equal(normalized.feedback.status, status);
    assert.ok(!JSON.stringify(normalized).includes("private-key-must-not-echo"));
  }
  const r = result();
  r.final_feedback.status = "unknown";
  assert.throws(() => validateEvaluation(r, session()));
});

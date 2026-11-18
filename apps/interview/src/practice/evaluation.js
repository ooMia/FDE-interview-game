/** Evidence-preserving view of the existing BE's three-axis practice evaluation. */
const AXES = ["specificity", "reasoning", "verification"];
const RATINGS = new Set(["supported", "partial", "not_observed"]);
const STATES = new Set(["not_requested", "generating", "ready", "error"]);
const ERROR_MESSAGES = {
  authentication: "모델 인증을 확인하지 못했습니다. 서버의 키 설정을 확인해 주세요.",
  provider_configuration: "서버의 모델 연결 설정을 확인해 주세요.",
  rate_limit: "모델 사용 한도에 도달했습니다. 잠시 후 직접 다시 요청해 주세요.",
  connection: "모델 서버에 연결하지 못했습니다. 면접 기록은 보존됩니다.",
  host_resolution: "로컬 모델 서버의 주소를 확인하지 못했습니다. 연결 상태를 확인해 주세요.",
  timeout: "평가 응답을 기다리는 시간이 지났습니다. 상태를 조회한 뒤 다시 요청해 주세요.",
  overloaded: "모델 서버가 혼잡합니다. 잠시 후 직접 다시 요청해 주세요.",
  model_missing: "평가에 사용할 모델을 찾지 못했습니다. 서버 설정을 확인해 주세요.",
  context_limit: "대화가 모델 수용량을 넘었습니다. 기록을 보존하고 입력 범위를 확인해 주세요.",
  invalid_output: "평가의 형식이나 원문 근거를 확인하지 못했습니다. 면접 기록은 보존됩니다.",
  cancelled: "평가 생성을 중단했습니다. 면접 기록은 보존됩니다.",
  storage_unavailable: "평가 기록을 저장하지 못했습니다. 서버 저장 공간을 확인해 주세요.",
  conflict: "현재 면접 상태를 다시 확인해 주세요. 기존 기록은 보존됩니다.",
  not_found: "서버에서 같은 면접 기록을 찾지 못했습니다.",
  upstream_error: "평가 요청을 완료하지 못했습니다. 상태를 다시 조회해 주세요.",
};
const object = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
const text = (value, max = 20000) =>
  typeof value === "string" && value.length <= max && value.trim().length > 0;
const identifier = (value) => text(value, 200);
function invalid(message = "평가의 답변 연결과 원문 근거를 확인하지 못했습니다.") {
  throw new Error(message);
}
function narrative(value) {
  if (!text(value)) invalid();
  return value;
}
function answerMap(session) {
  if (
    !object(session) ||
    !identifier(session.backendId) ||
    !Array.isArray(session.answers) ||
    session.answers.length > 9
  )
    invalid();
  const answers = new Map();
  const questions = new Set();
  for (const answer of session.answers) {
    if (
      !object(answer) ||
      !identifier(answer.id) ||
      !identifier(answer.questionId) ||
      !text(answer.text, 12000) ||
      answers.has(answer.id) ||
      questions.has(answer.questionId)
    )
      invalid();
    answers.set(answer.id, answer);
    questions.add(answer.questionId);
  }
  return answers;
}
function evidenceList(items, answers, ownedBy = null) {
  if (!Array.isArray(items) || !items.length || items.length > 1000) invalid();
  return items.map((item) => {
    if (!object(item)) invalid();
    const answer = answers.get(item.submission_id);
    if (
      !answer ||
      item.question_id !== answer.questionId ||
      (ownedBy !== null && item.submission_id !== ownedBy) ||
      !text(item.quote, 12000) ||
      !answer.text.includes(item.quote)
    )
      invalid();
    return { submission_id: item.submission_id, question_id: item.question_id, quote: item.quote };
  });
}
function criteria(items) {
  if (!Array.isArray(items) || items.length !== AXES.length) invalid();
  const byAxis = new Map();
  for (const item of items) {
    if (
      !object(item) ||
      !AXES.includes(item.criterion) ||
      byAxis.has(item.criterion) ||
      !RATINGS.has(item.rating)
    )
      invalid();
    byAxis.set(item.criterion, {
      criterion: item.criterion,
      rating: item.rating,
      rationale: narrative(item.rationale),
    });
  }
  return AXES.map((axis) => byAxis.get(axis));
}
function contentView(content, answers) {
  if (
    !object(content) ||
    !Array.isArray(content.reviews) ||
    content.reviews.length !== answers.size ||
    !answers.size
  )
    invalid();
  const byAnswer = new Map();
  for (const review of content.reviews) {
    const answer = object(review) ? answers.get(review.submission_id) : null;
    if (!answer || review.question_id !== answer.questionId || byAnswer.has(review.submission_id))
      invalid();
    byAnswer.set(review.submission_id, {
      submission_id: review.submission_id,
      question_id: review.question_id,
      opinion: narrative(review.opinion),
      criteria: criteria(review.criteria),
      evidence: evidenceList(review.evidence, answers, review.submission_id),
    });
  }
  const points = (items, required = false) => {
    if (!Array.isArray(items) || items.length > 5 || (required && items.length === 0)) invalid();
    return items.map((item) => {
      if (!object(item)) invalid();
      return { message: narrative(item.message), evidence: evidenceList(item.evidence, answers) };
    });
  };
  if (
    !Array.isArray(content.limitations) ||
    !content.limitations.length ||
    content.limitations.length > 5
  )
    invalid();
  return {
    summary: narrative(content.summary),
    reviews: [...answers.keys()].map((id) => byAnswer.get(id)),
    strengths: points(content.strengths),
    improvements: points(content.improvements),
    next_steps: points(content.next_steps, true),
    limitations: content.limitations.map(narrative),
  };
}
function errorView(value) {
  if (!object(value) || typeof value.code !== "string" || typeof value.retryable !== "boolean")
    invalid();
  const known = Object.hasOwn(ERROR_MESSAGES, value.code);
  return {
    code: known ? value.code : "upstream_error",
    message: known ? ERROR_MESSAGES[value.code] : ERROR_MESSAGES.upstream_error,
    retryable: known && value.retryable,
  };
}

/** Strip provider/raw fields and verify every visible assessment against local confirmed answers. */
export function validateEvaluation(result, session) {
  const answers = answerMap(session);
  if (
    !object(result) ||
    result.interview_id !== session.backendId ||
    result.score !== null ||
    !["deferred", "interrupted"].includes(result.outcome) ||
    typeof result.reflection_submitted !== "boolean"
  )
    invalid();
  const state = result.final_feedback;
  if (!object(state) || !STATES.has(state.status)) invalid();
  if (state.request_id != null && !identifier(state.request_id)) invalid();
  if (
    (state.status === "ready" || state.status === "generating") &&
    (!result.reflection_submitted || result.outcome !== "deferred")
  )
    invalid();
  if (state.status === "ready" && state.content == null) invalid();
  if (state.status !== "ready" && state.content != null) invalid();
  if (state.status === "error" && state.error == null) invalid();
  if (state.status !== "error" && state.error != null) invalid();
  return {
    interviewId: result.interview_id,
    outcome: result.outcome,
    reflectionSubmitted: result.reflection_submitted,
    feedback: {
      status: state.status,
      content: state.status === "ready" ? contentView(state.content, answers) : null,
      error: state.status === "error" ? errorView(state.error) : null,
      requestId: state.request_id ?? null,
    },
  };
}

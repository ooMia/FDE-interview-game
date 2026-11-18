/** Immutable browser-local interview bookkeeping. Suggestions are rules, not model judgments. */
export const SESSION_LIMIT_SECONDS = 15 * 60;
export const MAX_FOLLOWUPS = 2;
export const MAX_ANSWER_LENGTH = 12000;

export const INITIAL_QUESTIONS = Object.freeze([
  Object.freeze({
    id: "q1",
    area: "문제 정의와 성공 기준",
    text: "직접 해결했던 문제 하나를 골라주세요. 현장의 요구를 어떤 문제로 정의했고, 무엇을 근거로 해결됐다고 판단했나요?",
    criterion:
      "당사자·제약·본인 역할·관찰 가능한 성공 기준을 실제 사례에 연결하는지 확인합니다. 기준의 타당성은 미검증입니다.",
    baselineHypothesis:
      "현장 요구를 측정 가능한 성공 기준으로 바꾸는 과정을 더 확인할 필요가 있을 수 있습니다.",
  }),
  Object.freeze({
    id: "q2",
    area: "LLM·RAG 평가와 실패 분석",
    text: "LLM 또는 RAG 결과가 좋아졌다고 판단한 경험을 설명해주세요. 어떤 실패 사례와 비교 기준으로 개선을 확인했나요?",
    criterion:
      "실제 실패 예시·비교 조건·평가 자료·관찰한 결과를 연결하는지 확인합니다. 평가 방식과 배점은 미정입니다.",
    baselineHypothesis: "평가 결과와 실제 실패 사례를 연결하는 설명이 더 필요할 수 있습니다.",
  }),
  Object.freeze({
    id: "q3",
    area: "현장 적용과 운영 판단",
    text: "개발한 기능을 실제 사용자나 현장에 적용할 때 예상과 달랐던 제약은 무엇이었나요? 어떤 선택을 했고 결과를 어떻게 확인했나요?",
    criterion:
      "현장 제약·대안 간 선택 이유·본인 행동·운영 결과를 사례로 확인합니다. 면접관 성향은 미검증입니다.",
    baselineHypothesis:
      "현장 제약 아래에서 선택한 이유와 이후 검증을 더 확인할 필요가 있을 수 있습니다.",
  }),
]);

function fail(code, message) {
  const error = new Error(message);
  error.code = code;
  throw error;
}

function validNow(now) {
  if (!Number.isFinite(now)) fail("INVALID_TIME", "유효한 시간을 입력해주세요.");
  return now;
}

function event(session, type, text, now, details = {}) {
  return {
    id: `event-${session.events.length + 1}`,
    type,
    at: Math.max(validNow(now), session.startedAt, session.events.at(-1)?.at ?? 0),
    text,
    ...details,
  };
}

function questionEvent(session, question, now) {
  return event(session, "question", question.text, now, {
    questionId: question.id,
    kind: question.kind,
    area: question.area,
    criterion: question.criterion,
    source: question.source ?? "local-initial-question",
    unverified: true,
  });
}

export function createSession(now = Date.now()) {
  validNow(now);
  const session = {
    startedAt: now,
    finishedAt: null,
    questionIndex: 0,
    followups: [0, 0, 0],
    currentQuestion: { ...INITIAL_QUESTIONS[0], kind: "initial", answered: false },
    events: [],
    answers: [],
    candidates: [],
    gaps: [],
    status: "active",
  };
  return { ...session, events: [questionEvent(session, session.currentQuestion, now)] };
}

export function remainingSeconds(session, now = Date.now()) {
  validNow(now);
  const until = session.finishedAt ?? now;
  return Math.max(
    0,
    Math.min(
      SESSION_LIMIT_SECONDS,
      Math.ceil((session.startedAt + SESSION_LIMIT_SECONDS * 1000 - until) / 1000),
    ),
  );
}

function assertActive(session, now) {
  validNow(now);
  if (session.status !== "active")
    fail("SESSION_FINISHED", "이미 종료된 면접입니다. 기록을 확인해주세요.");
  if (remainingSeconds(session, now) === 0)
    fail("SESSION_EXPIRED", "15분이 지났습니다. 면접을 종료하고 기록을 확인해주세요.");
}

export function recordAnswer(session, text, now = Date.now()) {
  assertActive(session, now);
  if (typeof text !== "string" || !text.trim()) fail("EMPTY_ANSWER", "답변을 입력해주세요.");
  if (text.length > MAX_ANSWER_LENGTH)
    fail("ANSWER_TOO_LONG", "답변은 12,000자 이내로 입력해주세요.");
  if (session.currentQuestion.answered)
    fail("ALREADY_ANSWERED", "이 질문의 답변은 이미 기록됐습니다. 이어갈 질문을 선택해주세요.");
  const question = session.currentQuestion;
  const id = `answer-${session.answers.length + 1}`;
  const answer = {
    id,
    questionId: question.id,
    initialId: INITIAL_QUESTIONS[session.questionIndex].id,
    questionIndex: session.questionIndex,
    kind: question.kind,
    area: question.area,
    criterion: question.criterion,
    text,
    at: Math.max(now, session.events.at(-1)?.at ?? session.startedAt),
  };
  const candidate = {
    id: `candidate-${session.candidates.length + 1}`,
    answerId: id,
    questionId: question.id,
    area: question.area,
    title: `${question.area}에서 더 확인할 지점`,
    evidence: text,
    criterion: question.criterion,
    status: "candidate",
    unverified: true,
    at: answer.at,
  };
  return {
    ...session,
    currentQuestion: { ...question, answered: true },
    answers: [...session.answers, answer],
    candidates: [...session.candidates, candidate],
    events: [
      ...session.events,
      event(session, "answer", text, now, {
        answerId: id,
        questionId: question.id,
        area: question.area,
        criterion: question.criterion,
      }),
    ],
  };
}

/** A visible proposal only. It does not establish a deficiency or call a model. */
export function proposeFollowup(session) {
  if (
    session.status !== "active" ||
    !session.currentQuestion.answered ||
    session.followups[session.questionIndex] >= (session.settings?.maxFollowups ?? MAX_FOLLOWUPS)
  )
    return null;
  const answer = session.answers.at(-1);
  if (!answer || answer.questionId !== session.currentQuestion.id) return null;
  const quote = answer.text.trim().replace(/\s+/g, " ").slice(0, 86);
  const continuation = [
    [
      "그때 본인이 직접 확인한 현장 상황 하나와, 성공 여부를 구분한 구체적인 기준을 설명해주시겠어요?",
      "그 기준으로 판단하기 어려웠던 예외는 무엇이었고, 어떻게 다시 확인했나요?",
    ],
    [
      "그 판단을 확인할 수 있는 실패 예시 하나와, 개선 전후를 같은 조건에서 비교한 방법을 설명해주시겠어요?",
      "그 비교로는 발견하지 못할 실패가 있다면 무엇인가요? 실제 사용자에게 확인한 방법도 알려주세요.",
    ],
    [
      "그 선택에서 포기한 대안은 무엇이고, 적용 후 문제가 생겼을 때 확인하거나 되돌릴 방법은 무엇이었나요?",
      "그 대응이 실제로 효과가 있었음을 어떤 관찰로 확인했나요? 아직 확인하지 못한 부분도 함께 알려주세요.",
    ],
  ][session.questionIndex][session.followups[session.questionIndex]];
  return {
    ...INITIAL_QUESTIONS[session.questionIndex],
    id: `${INITIAL_QUESTIONS[session.questionIndex].id}-followup-${session.followups[session.questionIndex] + 1}`,
    kind: "followup",
    text: `“${quote}${answer.text.trim().replace(/\s+/g, " ").length > 86 ? "…" : ""}”라고 말씀하셨네요. ${continuation}`,
    source: "local-rule-proposal",
    unverified: true,
    answered: false,
  };
}

export function advanceQuestion(
  session,
  { followup = false, customText = "", now = Date.now() } = {},
) {
  assertActive(session, now);
  if (!session.currentQuestion.answered) fail("ANSWER_REQUIRED", "현재 질문에 먼저 답변해주세요.");
  if (followup) {
    if (
      session.followups[session.questionIndex] >= (session.settings?.maxFollowups ?? MAX_FOLLOWUPS)
    )
      fail(
        "FOLLOWUP_LIMIT",
        "이 질문의 후속 질문은 최대 2회입니다. 다음 초기 질문으로 이동해주세요.",
      );
    const proposal = proposeFollowup(session);
    if (typeof customText !== "string")
      fail("INVALID_QUESTION", "후속 질문은 텍스트로 입력해주세요.");
    if (customText.length > 4000)
      fail("QUESTION_TOO_LONG", "후속 질문은 4,000자 이내로 입력해주세요.");
    const question = customText.trim()
      ? { ...proposal, text: customText.trim(), source: "user-supplied-chatgpt-question" }
      : proposal;
    const followups = [...session.followups];
    followups[session.questionIndex] += 1;
    return {
      ...session,
      followups,
      currentQuestion: question,
      events: [...session.events, questionEvent(session, question, now)],
    };
  }
  if (session.questionIndex >= (session.settings?.maxRegular ?? INITIAL_QUESTIONS.length) - 1)
    return finishSession(session, now, "completed");
  const questionIndex = session.questionIndex + 1;
  const question = { ...INITIAL_QUESTIONS[questionIndex], kind: "initial", answered: false };
  return {
    ...session,
    questionIndex,
    currentQuestion: question,
    events: [...session.events, questionEvent(session, question, now)],
  };
}

export function finishSession(session, now = Date.now(), reason = "manual") {
  validNow(now);
  if (session.status !== "active") return session;
  const expired = remainingSeconds(session, now) === 0;
  const finishedAt = Math.min(
    Math.max(now, session.startedAt),
    session.startedAt + SESSION_LIMIT_SECONDS * 1000,
  );
  return {
    ...session,
    status: "finished",
    finishedAt,
    finishReason: expired ? "timeout" : reason,
    events: [
      ...session.events,
      event(
        session,
        "finished",
        expired
          ? "15분의 상한에 도달해 면접을 종료했습니다."
          : reason === "completed"
            ? `${session.settings?.maxRegular ?? INITIAL_QUESTIONS.length}개의 초기 질문을 완료했습니다.`
            : "면접을 종료했습니다.",
        finishedAt,
        { reason: expired ? "timeout" : reason },
      ),
    ],
  };
}

export function confirmGap(session, candidateId, reflection, now = Date.now()) {
  validNow(now);
  const candidate = session.candidates.find((item) => item.id === candidateId);
  if (!candidate) fail("CANDIDATE_NOT_FOUND", "확인할 후보를 찾을 수 없습니다.");
  if (candidate.status !== "candidate") fail("CANDIDATE_REVIEWED", "이미 확인한 후보입니다.");
  if (typeof reflection !== "string" || !reflection.trim())
    fail("REFLECTION_REQUIRED", "새롭게 발견한 준비 과제를 자신의 말로 입력해주세요.");
  if (reflection.length > 4000)
    fail("REFLECTION_TOO_LONG", "준비 과제는 4,000자 이내로 입력해주세요.");
  const gap = {
    ...candidate,
    id: `gap-${session.gaps.length + 1}`,
    candidateId,
    title: reflection.trim(),
    reflection: reflection.trim(),
    status: "confirmed-by-user",
    at: Math.max(now, session.events.at(-1)?.at ?? session.startedAt),
    verification: "미검증 · 본인의 발견",
  };
  return {
    ...session,
    candidates: session.candidates.map((item) =>
      item.id === candidateId ? { ...item, status: "confirmed" } : item,
    ),
    gaps: [...session.gaps, gap],
    events: [
      ...session.events,
      event(session, "discovery", gap.reflection, now, {
        gapId: gap.id,
        candidateId,
        questionId: candidate.questionId,
        evidence: candidate.evidence,
        criterion: candidate.criterion,
        area: candidate.area,
        unverified: true,
      }),
    ],
  };
}

export function resolveCandidate(session, candidateId, now = Date.now()) {
  validNow(now);
  const candidate = session.candidates.find((item) => item.id === candidateId);
  if (!candidate) fail("CANDIDATE_NOT_FOUND", "확인할 후보를 찾을 수 없습니다.");
  if (candidate.status !== "candidate") fail("CANDIDATE_REVIEWED", "이미 확인한 후보입니다.");
  return {
    ...session,
    candidates: session.candidates.map((item) =>
      item.id === candidateId ? { ...item, status: "resolved" } : item,
    ),
    events: [
      ...session.events,
      event(
        session,
        "candidate-resolved",
        "후보를 확인하고 이번 준비 과제에서 제외했습니다.",
        now,
        {
          candidateId,
          questionId: candidate.questionId,
          area: candidate.area,
          evidence: candidate.evidence,
          criterion: candidate.criterion,
        },
      ),
    ],
  };
}

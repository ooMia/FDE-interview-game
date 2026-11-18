import test from "node:test";
import assert from "node:assert/strict";
import {
  INITIAL_QUESTIONS,
  createSession,
  remainingSeconds,
  recordAnswer,
  proposeFollowup,
  advanceQuestion,
  finishSession,
  confirmGap,
  resolveCandidate,
} from "../../src/practice/engine.js";

const start = 1_800_000_000_000;
const hasCode = (code) => (error) => error.code === code;

test("session records first question and criterion without changing question templates", () => {
  const session = createSession(start);
  assert.equal(session.events[0].type, "question");
  assert.equal(session.events[0].criterion, INITIAL_QUESTIONS[0].criterion);
  assert.equal(session.currentQuestion.kind, "initial");
  assert.equal(remainingSeconds(session, start), 900);
  assert.equal(INITIAL_QUESTIONS[0].answered, undefined);
});

test("blank, oversized and duplicate answers are refused", () => {
  const session = createSession(start);
  assert.throws(() => recordAnswer(session, " \n ", start), hasCode("EMPTY_ANSWER"));
  assert.throws(() => recordAnswer(session, "가".repeat(12001), start), hasCode("ANSWER_TOO_LONG"));
  const answered = recordAnswer(session, "실제 답변", start + 1000);
  assert.throws(
    () => recordAnswer(answered, "중복 답변", start + 2000),
    hasCode("ALREADY_ANSWERED"),
  );
  assert.throws(() => advanceQuestion(session, { now: start + 1000 }), hasCode("ANSWER_REQUIRED"));
});

test("exact evidence is preserved as data and original session remains immutable", () => {
  const session = createSession(start);
  const raw = '  <img src=x onerror="alert(1)">\n수치: 42% & 7건  ';
  const answered = recordAnswer(session, raw, start + 1000);
  assert.equal(answered.answers[0].text, raw);
  assert.equal(answered.candidates[0].evidence, raw);
  assert.equal(answered.events[1].text, raw);
  assert.equal(session.answers.length, 0);
  assert.equal(session.events.length, 1);
  assert.equal(session.currentQuestion.answered, false);
  assert.equal(answered.candidates[0].unverified, true);
  assert.equal(answered.gaps.length, 0);
});

test("followup quotes the answer and proposes a concrete unverified continuation", () => {
  const session = recordAnswer(
    createSession(start),
    "사용자 인터뷰를 통해 성공 기준을 정했습니다.",
    start + 1000,
  );
  const proposal = proposeFollowup(session);
  assert.match(proposal.text, /사용자 인터뷰를 통해 성공 기준을 정했습니다/);
  assert.match(proposal.text, /구체적인 기준/);
  assert.equal(proposal.source, "local-rule-proposal");
  assert.equal(proposal.unverified, true);
  assert.equal(session.followups[0], 0);
  assert.equal(proposeFollowup(createSession(start)), null);
});

test("3 initial questions allow at most 2 followups each and complete after 9 answers", () => {
  let session = createSession(start);
  let now = start;
  for (let initial = 0; initial < 3; initial += 1) {
    assert.equal(session.questionIndex, initial);
    assert.equal(session.currentQuestion.kind, "initial");
    session = recordAnswer(session, `초기 답변 ${initial}`, (now += 1000));
    for (let follow = 0; follow < 2; follow += 1) {
      session = advanceQuestion(session, { followup: true, now: (now += 1000) });
      session = recordAnswer(session, `후속 답변 ${initial}-${follow}`, (now += 1000));
    }
    assert.equal(proposeFollowup(session), null);
    assert.throws(
      () => advanceQuestion(session, { followup: true, now }),
      hasCode("FOLLOWUP_LIMIT"),
    );
    session = advanceQuestion(session, { now: (now += 1000) });
  }
  assert.equal(session.status, "finished");
  assert.equal(session.finishReason, "completed");
  assert.deepEqual(session.followups, [2, 2, 2]);
  assert.equal(session.answers.length, 9);
  assert.equal(session.events.filter((item) => item.type === "question").length, 9);
});

test("custom ChatGPT question retains provenance and escaped strings as literal data", () => {
  const session = recordAnswer(createSession(start), "답변입니다.", start + 1000);
  const next = advanceQuestion(session, {
    followup: true,
    customText: " 이 수치가 <5%일 때 선택은? ",
    now: start + 2000,
  });
  assert.equal(next.currentQuestion.text, "이 수치가 <5%일 때 선택은?");
  assert.equal(next.currentQuestion.source, "user-supplied-chatgpt-question");
  assert.equal(next.events.at(-1).source, "user-supplied-chatgpt-question");
});

test("15-minute absolute deadline survives serialization and rejects work at exact boundary", () => {
  const session = JSON.parse(JSON.stringify(createSession(start)));
  assert.equal(remainingSeconds(session, start + 899999), 1);
  assert.equal(remainingSeconds(session, start + 900000), 0);
  assert.equal(remainingSeconds(session, start - 1000), 900);
  assert.throws(
    () => recordAnswer(session, "늦은 답변", start + 900000),
    hasCode("SESSION_EXPIRED"),
  );
  const answered = recordAnswer(session, "시간 내 답변", start + 1000);
  assert.throws(
    () => advanceQuestion(answered, { now: start + 900000 }),
    hasCode("SESSION_EXPIRED"),
  );
  const finished = finishSession(answered, start + 999999);
  assert.equal(finished.finishReason, "timeout");
  assert.equal(finished.finishedAt, start + 900000);
  assert.equal(remainingSeconds(finished, start + 1000000), 0);
});

test("only explicit user reflection promotes a candidate to a preparation gap", () => {
  const answered = recordAnswer(
    createSession(start),
    "개선했다고 생각하지만 비교 자료는 없습니다.",
    start + 1000,
  );
  const candidate = answered.candidates[0];
  assert.throws(
    () => confirmGap(answered, candidate.id, " ", start + 2000),
    hasCode("REFLECTION_REQUIRED"),
  );
  const confirmed = confirmGap(
    answered,
    candidate.id,
    "개선 전후를 같은 조건으로 비교하는 연습이 필요함",
    start + 2000,
  );
  assert.equal(answered.gaps.length, 0);
  assert.equal(confirmed.gaps.length, 1);
  assert.equal(confirmed.gaps[0].evidence, answered.answers[0].text);
  assert.equal(confirmed.gaps[0].verification, "미검증 · 본인의 발견");
  assert.equal(confirmed.events.at(-1).type, "discovery");
  assert.equal(confirmed.events.at(-1).criterion, candidate.criterion);
  assert.throws(
    () => confirmGap(confirmed, candidate.id, "다시", start + 3000),
    hasCode("CANDIDATE_REVIEWED"),
  );
});

test("resolved candidate does not become a gap and keeps evidence in chronology", () => {
  const answered = recordAnswer(
    createSession(start),
    "실패 사례 세 개를 확인했습니다.",
    start + 1000,
  );
  const resolved = resolveCandidate(answered, answered.candidates[0].id, start + 2000);
  assert.equal(resolved.gaps.length, 0);
  assert.equal(resolved.candidates[0].status, "resolved");
  assert.equal(resolved.events.at(-1).type, "candidate-resolved");
  assert.equal(resolved.events.at(-1).evidence, answered.answers[0].text);
});

test("events stay chronological, finishing is idempotent, and finished answers are rejected", () => {
  const answered = recordAnswer(createSession(start), "답변", start + 1000);
  const discovered = confirmGap(
    answered,
    answered.candidates[0].id,
    "내가 새롭게 인지한 빈틈",
    start + 500,
  );
  const finished = finishSession(discovered, start + 2000);
  const times = finished.events.map((item) => item.at);
  assert.deepEqual(
    times,
    [...times].sort((a, b) => a - b),
  );
  assert.equal(finishSession(finished, start + 3000), finished);
  assert.equal(remainingSeconds(finished, start + 999999), 898);
  assert.throws(
    () => recordAnswer(finished, "종료 후 답변", start + 3000),
    hasCode("SESSION_FINISHED"),
  );
});

test("every finish reason gives the candidate a Korean timeline message", () => {
  const session = createSession(start);
  assert.equal(finishSession(session, start + 1000).events.at(-1).text, "면접을 종료했습니다.");
  assert.equal(
    finishSession(session, start + 1000, "completed").events.at(-1).text,
    "3개의 초기 질문을 완료했습니다.",
  );
  assert.equal(
    finishSession(session, start + 900000).events.at(-1).text,
    "15분의 상한에 도달해 면접을 종료했습니다.",
  );
});

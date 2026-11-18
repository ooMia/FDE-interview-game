import { useEffect, useState } from "react";
import {
  advanceQuestion,
  confirmGap,
  finishSession,
  recordAnswer,
  remainingSeconds,
  resolveCandidate,
} from "../../practice/engine.js";
import type { PracticeRecord, Session } from "./types";

export default function ManualPractice({
  record,
  update,
}: {
  record: PracticeRecord;
  update: (next: PracticeRecord) => void;
}) {
  const session = record.session!;
  const [now, setNow] = useState(Date.now);
  const [custom, setCustom] = useState("");
  const [reason, setReason] = useState("");
  const [discover, setDiscover] = useState("");
  const [novel, setNovel] = useState(true);
  const [useful, setUseful] = useState(false);
  const [error, setError] = useState("");
  const active = session.status === "active";
  const seconds = remainingSeconds(session, now);
  useEffect(() => {
    if (!active) return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [active]);
  function change(fn: () => Session, clearDraft = false) {
    try {
      const next = fn();
      update({ ...record, session: next, draft: clearDraft ? "" : record.draft });
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "기록을 저장하지 못했습니다.");
    }
  }
  return (
    <section aria-label="수동 면접">
      <h3>수동 면접 · ChatGPT 질문 연결</h3>
      {active && (
        <>
          <p>
            남은 시간 {Math.floor(seconds / 60)}분 {seconds % 60}초
          </p>
          <p>{session.currentQuestion.text}</p>
          {seconds > 0 && !session.currentQuestion.answered && (
            <>
              <label>
                미제출 답변{" "}
                <textarea
                  maxLength={12000}
                  value={record.draft}
                  onChange={(e) => update({ ...record, draft: e.target.value })}
                />
              </label>
              <button onClick={() => change(() => recordAnswer(session, record.draft), true)}>
                수동 답변 기록
              </button>
            </>
          )}
          {seconds > 0 && session.currentQuestion.answered && (
            <>
              <details>
                <summary>ChatGPT에 전달할 질문과 답변</summary>
                <textarea
                  aria-label="ChatGPT 전달문"
                  readOnly
                  value={`JD ${record.baseline.jdId} · 이력서 SHA-256 ${record.baseline.resumeHash}\n사전 인식: ${record.baseline.areas.filter(Boolean).join(" / ")}\n${session.events
                    .filter((e) => e.type === "question" || e.type === "answer")
                    .map((e) => `${e.type === "question" ? "면접관" : "지원자"}: ${e.text}`)
                    .join(
                      "\n",
                    )}\n같은 이력서를 첨부하고, 직전 답변 원문을 인용해 아직 확인되지 않은 선택 한 가지만 묻는 후속 질문과 판단 근거를 제안해 주세요. 평가 방식과 실제 면접관 성향은 미검증입니다.`}
                />
              </details>
              {session.followups[session.questionIndex] < (session.settings?.maxFollowups ?? 2) && (
                <>
                  <button
                    onClick={() => change(() => advanceQuestion(session, { followup: true }), true)}
                  >
                    규칙 기반 후속 질문
                  </button>
                  <label>
                    ChatGPT 후속 질문{" "}
                    <textarea
                      value={custom}
                      maxLength={4000}
                      onChange={(e) => setCustom(e.target.value)}
                    />
                  </label>
                  <label>
                    직전 답변을 인용한 판단 근거{" "}
                    <textarea
                      value={reason}
                      maxLength={2000}
                      onChange={(e) => setReason(e.target.value)}
                    />
                  </label>
                  <button
                    disabled={!custom.trim() || !reason.trim()}
                    onClick={() =>
                      change(() => {
                        const next = advanceQuestion(session, {
                          followup: true,
                          customText: custom,
                        });
                        const question = next.events.at(-1)!;
                        question.rationale = reason;
                        question.evidence = session.answers.at(-1)?.text;
                        setCustom("");
                        setReason("");
                        return next;
                      }, true)
                    }
                  >
                    받은 후속 질문으로 이어가기
                  </button>
                </>
              )}
              <button onClick={() => change(() => advanceQuestion(session), true)}>
                다음 정규 질문
              </button>
            </>
          )}
          <button onClick={() => change(() => finishSession(session))}>
            {seconds === 0 ? "시간 종료 기록" : "수동 면접 마치기"}
          </button>
        </>
      )}
      {session.candidates
        .filter((c) => c.status === "candidate")
        .map((candidate) => (
          <details key={candidate.id}>
            <summary>{candidate.area} · 발견 후보</summary>
            <blockquote>{candidate.evidence}</blockquote>
            <label>
              새롭게 발견한 준비 과제{" "}
              <textarea
                value={discover}
                maxLength={4000}
                onChange={(e) => setDiscover(e.target.value)}
              />
            </label>
            <label>
              <input type="checkbox" checked={novel} onChange={(e) => setNovel(e.target.checked)} />
              새롭게 알게 됨
            </label>
            <label>
              <input
                type="checkbox"
                checked={useful}
                onChange={(e) => setUseful(e.target.checked)}
              />
              준비에 도움됨
            </label>
            <button
              disabled={!discover.trim()}
              onClick={() =>
                change(() => {
                  const next = confirmGap(session, candidate.id, discover);
                  Object.assign(next.gaps.at(-1)!, { novel, useful });
                  setDiscover("");
                  return next;
                })
              }
            >
              발견 기록
            </button>
            <button onClick={() => change(() => resolveCandidate(session, candidate.id))}>
              이 답변에서 발견 없음
            </button>
          </details>
        ))}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}

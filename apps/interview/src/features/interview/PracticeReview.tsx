import { useState } from "react";

import type { Result } from "./types";

export function PracticeComparison({ result }: { result: Result }) {
  // Submitted reflections are immutable; persist only their display order.
  const key = `fde.interview.reflection-order.v1.${result.interview_id}`;
  const initialOrder = result.reflections.map((_, i) => i);
  const [order, setOrder] = useState<number[]>(() => {
    try {
      const raw: unknown = JSON.parse(localStorage.getItem(key) ?? "null");
      if (
        Array.isArray(raw) &&
        raw.length === initialOrder.length &&
        new Set(raw).size === raw.length &&
        raw.every((i) => Number.isInteger(i) && i >= 0 && i < initialOrder.length)
      )
        return raw;
    } catch {
      /* This view can run with browser storage disabled. */
    }
    return initialOrder;
  });
  const [saveError, setSaveError] = useState("");
  function move(index: number, by: number) {
    const target = index + by;
    if (target < 0 || target >= order.length) return;
    const updated = [...order];
    [updated[index], updated[target]] = [updated[target], updated[index]];
    setOrder(updated);
    try {
      localStorage.setItem(key, JSON.stringify(updated));
      setSaveError("");
    } catch {
      setSaveError("표시 순서를 이 브라우저에 저장하지 못했습니다.");
    }
  }
  const discoveries = order.map((i) => result.reflections[i]);
  function rankControls(index: number) {
    return (
      <span className="reflection-rank">
        <button
          type="button"
          aria-label={`${index + 1}순위 위로`}
          disabled={index === 0}
          onClick={() => move(index, -1)}
        >
          ↑
        </button>
        <button
          type="button"
          aria-label={`${index + 1}순위 아래로`}
          disabled={index === order.length - 1}
          onClick={() => move(index, 1)}
        >
          ↓
        </button>
      </span>
    );
  }
  return (
    <section aria-label="같은 Baseline의 Top 3 비교">
      <h2>준비 부족 영역 Top 3</h2>
      <div className="practice-comparison">
        <div>
          <h3>면접 전 사전 인식</h3>
          {result.pre_reflections.length ? (
            <ol>
              {result.pre_reflections.map((text, i) => (
                <li key={i}>{text}</li>
              ))}
            </ol>
          ) : (
            <p>사전 기록 없음</p>
          )}
        </div>
        <div>
          <h3>면접에서 확인한 준비 과제</h3>
          {discoveries.length ? (
            <ol>
              {discoveries.slice(0, 3).map((item, i) => (
                <li key={i}>
                  <strong>{item.text}</strong> {rankControls(i)}
                  <p>
                    {item.was_known ? "알고 있던 영역" : "새로 발견한 영역"} ·{" "}
                    {item.useful ? "준비에 유용함" : "유용성 보류"}
                  </p>
                  <a href={`#answer-${item.submission_id}`}>계기가 된 답변</a>
                </li>
              ))}
            </ol>
          ) : (
            <p>새 발견 없음으로 기록했습니다.</p>
          )}
        </div>
      </div>
      {result.reflections.length > 3 && (
        <details>
          <summary>나머지 회고 {result.reflections.length - 3}개</summary>
          <ol start={4}>
            {discoveries.slice(3).map((item, i) => (
              <li key={i}>
                {item.text} {rankControls(i + 3)} ·{" "}
                <a href={`#answer-${item.submission_id}`}>계기가 된 답변</a>
              </li>
            ))}
          </ol>
        </details>
      )}
      {saveError && <p role="alert">{saveError}</p>}
    </section>
  );
}

const actions = { confirm: "확인", deepen: "심화", transition: "주제 전환·마무리" };

export function ConversationTimeline({ result }: { result: Result }) {
  const answers = new Map(result.submitted_answers.map((answer) => [answer.question_id, answer]));
  const decisions = new Map(result.decisions.map((decision) => [decision.submission_id, decision]));
  return (
    <section aria-label="질문과 답변 원문">
      <h2>질문·답변 타임라인</h2>
      <ol className="practice-timeline">
        {result.questions.map((question) => {
          const answer = answers.get(question.question_id);
          const decision =
            answer && result.reflection_submitted ? decisions.get(answer.submission_id) : undefined;
          return (
            <li key={question.question_id}>
              <article id={answer ? `answer-${answer.submission_id}` : undefined}>
                <small>{question.kind === "regular" ? "정규 질문" : "후속 질문"}</small>
                <h3>{question.text}</h3>
                {answer ? (
                  <>
                    {answer.received_at && (
                      <time dateTime={answer.received_at}>
                        {new Date(answer.received_at).toLocaleTimeString("ko-KR")}
                      </time>
                    )}
                    <p className="verbatim">{answer.text}</p>
                  </>
                ) : (
                  <p>제출한 답변 없음</p>
                )}
                {decision && (
                  <div className="practice-decision">
                    <strong>면접관 판단 · {actions[decision.action]}</strong>
                    <blockquote className="verbatim">{decision.observed_quote}</blockquote>
                    <p>{decision.observation}</p>
                    <p>미확인 · {decision.unknowns}</p>
                    <p>{decision.reason}</p>
                    <small>
                      {decision.bases.map((base) => `${base.kind}: ${base.ref}`).join(" · ")}
                    </small>
                  </div>
                )}
              </article>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

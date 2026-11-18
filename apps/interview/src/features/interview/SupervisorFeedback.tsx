import { useEffect, useRef, useState } from "react";
import { interviewApi } from "./api";
import type { FeedbackEvidence, FeedbackPoint, Result } from "./types";

const criteria = {
  specificity: "설명의 구체성",
  reasoning: "판단 근거와 대안",
  verification: "결과 검증 방법",
};
const ratings = {
  supported: "답변에서 확인됨",
  partial: "일부 설명됨",
  not_observed: "이 대화에서 미확인",
};

function Evidence({ items }: { items: FeedbackEvidence[] }) {
  return (
    <ul className="supervisor-evidence">
      {items.map((item, i) => (
        <li key={i}>
          <blockquote className="verbatim">{item.quote}</blockquote>
          <a href={`#answer-${item.submission_id}`}>원래 질문과 답변 보기</a>
        </li>
      ))}
    </ul>
  );
}
function Points({ title, items }: { title: string; items: FeedbackPoint[] }) {
  return (
    <section>
      <h3>{title}</h3>
      {items.length ? (
        items.map((item, i) => (
          <article key={i}>
            <p>{item.message}</p>
            <Evidence items={item.evidence} />
          </article>
        ))
      ) : (
        <p>이 대화에서 별도로 확인한 항목이 없습니다.</p>
      )}
    </section>
  );
}

export default function SupervisorFeedback({
  result,
  onChange,
}: {
  result: Result;
  onChange: (value: Result) => void;
}) {
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);
  const [busy, setBusy] = useState(false);
  const [uncertain, setUncertain] = useState(false);
  const [connectionError, setConnectionError] = useState("");
  const state = result.final_feedback;
  const status = state?.status ?? "not_requested";
  const id = result.interview_id;

  useEffect(() => {
    if (status !== "generating" && !uncertain) return;
    let cancelled = false;
    const control = { inFlight: false };
    async function poll() {
      if (cancelled || control.inFlight) return;
      control.inFlight = true;
      try {
        const next = await interviewApi.result(id);
        if (!cancelled) {
          setConnectionError("");
          setUncertain(false);
          onChange(next);
        }
      } catch {
        if (!cancelled)
          setConnectionError("서버 연결을 다시 확인하고 있습니다. 면접 기록은 보존됩니다.");
      } finally {
        control.inFlight = false;
      }
    }
    const timer = setInterval(() => void poll(), 1000);
    void poll();
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [id, status, uncertain, onChange]);

  async function generate() {
    setBusy(true);
    setConnectionError("");
    try {
      const next = await interviewApi.feedback(id);
      if (alive.current) onChange(next);
    } catch {
      if (!alive.current) return;
      setConnectionError(
        "요청 결과를 확인하고 있습니다. 시작 요청을 반복하지 않고 상태를 조회합니다.",
      );
      setUncertain(true);
    } finally {
      if (alive.current) setBusy(false);
    }
  }

  if (result.outcome === "interrupted")
    return (
      <section aria-label="감독관 최종 피드백">
        <h2>감독관 최종 피드백</h2>
        <p>중단된 면접에는 최종 평가를 생성하지 않습니다. 남아 있는 답변별 관찰을 참고하세요.</p>
      </section>
    );
  const content = state?.content;
  return (
    <section className="supervisor-feedback" aria-label="감독관 최종 피드백">
      <h2>감독관 최종 피드백</h2>
      <p className="muted">
        이 대화의 답변에 대한 모델의 의견과 평가입니다. 실제 역량이나 채용 결과를 확정하지 않습니다.
      </p>
      {connectionError && <p role="status">{connectionError}</p>}
      {(status === "generating" || uncertain) && (
        <p role="status">
          전체 답변을 종합하고 있습니다. 잠시 기다려 주세요. 이 화면을 나가도 면접 기록은
          유지됩니다.
        </p>
      )}
      {state?.error && <p role="alert">{state.error.message}</p>}
      {status !== "ready" && status !== "generating" && !uncertain && (
        <button
          className="primary"
          disabled={
            busy ||
            !result.submitted_answers.length ||
            (status === "error" && !state?.error?.retryable)
          }
          onClick={() => void generate()}
        >
          {busy
            ? "요청 확인 중…"
            : status === "error"
              ? "최종 피드백 다시 받기"
              : "최종 피드백 받기"}
        </button>
      )}
      {status === "ready" && content && (
        <>
          <h3>종합 의견</h3>
          <p className="verbatim">{content.summary}</p>
          <Points title="확인된 강점" items={content.strengths} />
          <Points title="보완하면 좋은 점" items={content.improvements} />
          <Points title="다음 연습" items={content.next_steps} />
          <h3>답변별 감독관 평가</h3>
          {content.reviews.map((review, i) => (
            <article key={review.submission_id}>
              <h4>
                {i + 1}. {result.questions.find((q) => q.question_id === review.question_id)?.text}
              </h4>
              <p>{review.opinion}</p>
              <dl>
                {review.criteria.map((item) => (
                  <div key={item.criterion}>
                    <dt>
                      {criteria[item.criterion]} · {ratings[item.rating]}
                    </dt>
                    <dd>{item.rationale}</dd>
                  </div>
                ))}
              </dl>
              <Evidence items={review.evidence} />
            </article>
          ))}
          <h3>미확인과 평가 범위</h3>
          <ul>
            {content.limitations.map((text, i) => (
              <li key={i}>{text}</li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

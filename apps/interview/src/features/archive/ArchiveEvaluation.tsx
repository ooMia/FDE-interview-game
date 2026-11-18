import type { Session } from "./types";
import { validateEvaluation } from "../../practice/evaluation.js";
import type { FinalFeedback } from "../interview/types";

type SavedEvaluation = {
  interviewId: string;
  reflectionSubmitted: boolean;
  outcome: string;
  feedback: FinalFeedback & { requestId?: string };
};

export default function ArchiveEvaluation({ session }: { session: Session }) {
  const value = session.evaluation as SavedEvaluation | undefined;
  if (!value) return null;
  if (!value.reflectionSubmitted) return <p>본인 회고를 제출한 뒤 평가를 열 수 있습니다.</p>;
  let content: FinalFeedback["content"];
  try {
    const normalized = validateEvaluation(
      {
        interview_id: value.interviewId,
        score: null,
        outcome: value.outcome,
        reflection_submitted: value.reflectionSubmitted,
        final_feedback: { ...value.feedback, request_id: value.feedback.requestId },
      },
      session,
    );
    content = normalized.feedback.content;
  } catch {
    return (
      <p>보관한 평가 또는 인용을 확인할 수 없습니다. 서버에 보관한 면접을 열어 확인해 주세요.</p>
    );
  }
  if (!content) return <p>이 브라우저 기록에 완료된 평가가 없습니다.</p>;
  return (
    <details>
      <summary>보관한 평가와 답변 인용</summary>
      <p>{content.summary}</p>
      {content.reviews.map((r) => (
        <section key={r.submission_id}>
          <h4>
            {r.question_id} · {r.opinion}
          </h4>
          <dl>
            {r.criteria.map((c) => (
              <div key={c.criterion}>
                <dt>
                  {
                    { specificity: "구체성", reasoning: "판단 근거", verification: "검증 방법" }[
                      c.criterion
                    ]
                  }
                </dt>
                <dd>
                  {
                    { supported: "답변에서 확인", partial: "일부 확인", not_observed: "미확인" }[
                      c.rating
                    ]
                  }{" "}
                  · {c.rationale}
                </dd>
              </div>
            ))}
          </dl>
          {Array.from(new Set(r.evidence.map((e) => e.quote))).map((q) => (
            <blockquote key={q}>{q}</blockquote>
          ))}
        </section>
      ))}
      {(
        [
          ["강점", content.strengths],
          ["보완점", content.improvements],
          ["다음 연습", content.next_steps],
        ] as const
      ).map(([title, items]) => (
        <section key={title}>
          <h4>{title}</h4>
          {items.map((item, i) => (
            <div key={i}>
              <p>{item.message}</p>
              {Array.from(new Set(item.evidence.map((e) => e.quote))).map((q) => (
                <blockquote key={q}>{q}</blockquote>
              ))}
            </div>
          ))}
        </section>
      ))}
      <h4>평가 범위</h4>
      <ul>
        {content.limitations.map((l, i) => (
          <li key={i}>{l}</li>
        ))}
      </ul>
    </details>
  );
}

import { useState } from "react";
import type { LogEntry } from "./logEntries";
import "./ActivityLog.css";
const kinds = {
  all: "전체",
  interview: "질문 · 답변",
  discovery: "발견",
  verification: "검증 · 미해결",
  request: "호출",
};
const labels: Record<string, string> = {
  question: "질문",
  followup: "후속 질문",
  answer: "답변",
  decision: "답변 판단",
  discovery: "본인의 발견",
  verification: "검증 근거",
  issue: "미해결 사항",
  check: "체크",
  draft: "미제출 초안",
  finished: "면접 종료",
  "candidate-resolved": "발견 없음",
  "no-discovery": "새 발견 없음",
  "session-start": "면접 시작",
  baseline: "Baseline 고정",
};
export default function ActivityLog({
  entries,
  title = "상호작용·현황 로그",
}: {
  entries: LogEntry[];
  title?: string;
}) {
  const [filter, setFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [reverse, setReverse] = useState(false);
  const term = search.trim().toLocaleLowerCase();
  const visible = entries.filter(
    (e) =>
      (filter === "all" || e.kind === filter) &&
      Object.values(e).join(" ").toLocaleLowerCase().includes(term),
  );
  if (reverse) visible.reverse();
  return (
    <section className="activity-log" aria-label={title}>
      <h2>{title}</h2>
      <div className="log-toolbar">
        <div className="log-filters" role="group" aria-label="로그 종류">
          {Object.entries(kinds).map(([id, label]) => (
            <button key={id} aria-pressed={filter === id} onClick={() => setFilter(id)}>
              {label}
            </button>
          ))}
        </div>
        <label>
          기록에서 검색
          <input type="search" value={search} onChange={(e) => setSearch(e.target.value)} />
        </label>
        <button aria-pressed={reverse} onClick={() => setReverse(!reverse)}>
          {reverse ? "오래된 순으로 보기" : "최신 순으로 보기"}
        </button>
      </div>
      <p className="muted" role="status">
        {visible.length} / {entries.length}개 기록
      </p>
      {!visible.length && <p>이 조건의 기록이 없습니다.</p>}
      <ol className="log-entries">
        {visible.map((e, i) => (
          <li key={e.id + ":" + i}>
            <article>
              <div className="log-meta">
                <time dateTime={e.at}>
                  {e.at
                    ? new Date(e.at).toLocaleString(
                        "ko-KR",
                        e.historical ? { dateStyle: "medium" } : undefined,
                      )
                    : "기록 순서 · 시각 미기록"}
                </time>
                <span className="log-tag">{labels[e.type] ?? e.type}</span>
                {e.status && (
                  <span className="log-status" data-status={e.status}>
                    {e.status}
                  </span>
                )}
                {e.historical && <span>이전 근거 · 날짜 기준</span>}
              </div>
              <h3>{e.title}</h3>
              {e.context && <p className="log-source">연결 기록 · {e.context}</p>}
              {e.body && <p className="verbatim">{e.body}</p>}
              {e.evidence && <blockquote className="verbatim">{e.evidence}</blockquote>}
              {e.criterion && <p>평가·확인 기준 · {e.criterion}</p>}
              {e.reason && <p>판단 이유 · {e.reason}</p>}
              {e.unknowns && <p>미확인 · {e.unknowns}</p>}
              {e.unresolved && <p>미해결 · {e.unresolved}</p>}
              {e.nextAction && <p>다음 가장 작은 작업 · {e.nextAction}</p>}
              {e.source && (
                <details>
                  <summary>출처</summary>
                  <p className="log-source">{e.source}</p>
                </details>
              )}
            </article>
          </li>
        ))}
      </ol>
    </section>
  );
}

import { useState } from "react";
import { evidenceFacts, nextCheck } from "../../practice/data.js";
import type { PracticeRecord } from "./types";

export default function PracticeChecks({
  record,
  update,
}: {
  record: PracticeRecord | null;
  update: (next: PracticeRecord) => void | boolean;
}) {
  const [showFacts, setShowFacts] = useState(false);
  const [text, setText] = useState("");
  const [kind, setKind] = useState("verification");
  const [criterion, setCriterion] = useState("");
  const [unresolved, setUnresolved] = useState("");
  const [nextAction, setNextAction] = useState("");
  const [status, setStatus] = useState("미해결");
  const checks = [
    record?.baseline.locked,
    !!record?.session?.answers.length,
    record?.session?.followups.some((n) => n > 0),
    !!record?.session?.gaps.length || record?.noDiscovery,
    record?.checks.comparison,
  ];
  return (
    <details>
      <summary>검증 체크리스트와 근거 기록</summary>
      <h4>{nextCheck.title}</h4>
      <ul>
        {nextCheck.steps.map((step, i) => (
          <li key={step}>
            {i === 4 && record ? (
              <label>
                <input
                  type="checkbox"
                  checked={!!checks[i]}
                  onChange={(e) =>
                    update({
                      ...record,
                      checks: { ...record.checks, comparison: e.target.checked },
                    })
                  }
                />
                {step}
              </label>
            ) : (
              `${checks[i] ? "✓" : "□"} ${step}`
            )}
          </li>
        ))}
      </ul>
      <p>{nextCheck.acceptance}</p>
      {record && (
        <>
          <label>
            기록 종류
            <select value={kind} onChange={(e) => setKind(e.target.value)}>
              <option value="verification">검증 결과</option>
              <option value="issue">미해결 사항</option>
              <option value="check">검증 체크</option>
            </select>
          </label>
          <label>
            검증 결과{" "}
            <select value={status} onChange={(e) => setStatus(e.target.value)}>
              {["미해결", "검증됨", "부분 검증", "실패", "미검증"].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <label>
            확인한 근거 또는 다음 작업{" "}
            <textarea value={text} maxLength={4000} onChange={(e) => setText(e.target.value)} />
          </label>
          <label>
            평가·성공 기준
            <input
              value={criterion}
              maxLength={1000}
              onChange={(e) => setCriterion(e.target.value)}
            />
          </label>
          <label>
            남은 미해결 사항
            <textarea
              value={unresolved}
              maxLength={4000}
              onChange={(e) => setUnresolved(e.target.value)}
            />
          </label>
          <label>
            다음 가장 작은 검증 작업
            <input
              value={nextAction}
              maxLength={1000}
              onChange={(e) => setNextAction(e.target.value)}
            />
          </label>
          <button
            disabled={!text.trim()}
            onClick={() => {
              const saved = update({
                ...record,
                manualEvents: [
                  ...record.manualEvents,
                  {
                    id: crypto.randomUUID(),
                    at: Date.now(),
                    type: kind,
                    criterion,
                    unresolved,
                    nextAction,
                    status,
                    text,
                    source: "본인 기록",
                  },
                ],
              });
              if (saved === false) return;
              setText("");
              setCriterion("");
              setUnresolved("");
              setNextAction("");
            }}
          >
            검증 기록 추가
          </button>
          <ol>
            {record.manualEvents
              .slice()
              .sort((a, b) => a.at - b.at)
              .map((e, i) => (
                <li key={i}>
                  <time>{new Date(e.at).toLocaleString()}</time> · {e.status} {e.text}{" "}
                  {typeof e.body === "string" && e.body}
                </li>
              ))}
          </ol>
        </>
      )}
      <details onToggle={(e) => setShowFacts(e.currentTarget.open)}>
        <summary>이전 PoC의 검증 결과</summary>
        {showFacts &&
          evidenceFacts.map((f) => (
            <article key={f.id}>
              <h4>{f.title}</h4>
              <p>
                {f.date} · {f.status} · {f.summary}
              </p>
              <ul>
                {f.details.map((d) => (
                  <li key={d}>{d}</li>
                ))}
              </ul>
              <small>{f.source}</small>
            </article>
          ))}
      </details>
    </details>
  );
}

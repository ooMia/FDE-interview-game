import { useEffect, useState } from "react";

import type { Snapshot, Result } from "./types";

import { interviewApi } from "./api";
import { supervisorStyles } from "./practiceOptions";

export function SessionBaseline({ snapshot, result }: { snapshot: Snapshot; result?: Result }) {
  const [materials, setMaterials] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const config = snapshot.session_config;
  async function readMaterials() {
    setLoading(true);
    setError("");
    try {
      const record = await interviewApi.export(snapshot.interview_id);
      if (
        !record ||
        typeof record !== "object" ||
        !("interview_id" in record) ||
        record.interview_id !== snapshot.interview_id ||
        !("materials_text" in record) ||
        typeof record.materials_text !== "string"
      )
        throw Error();
      setMaterials(record.materials_text);
    } catch {
      setError("기준 자료를 읽지 못했습니다. 다시 조회해 주세요.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <details className="session-baseline">
      <summary>고정한 Baseline · {snapshot.profile_id}</summary>
      <p>
        JD {snapshot.profile_id} · {snapshot.profile_version} · {snapshot.persona.role}
      </p>
      {config ? (
        <p>
          정규 {config.max_regular}개 · 후속 최대 {config.max_followups}회 ·{" "}
          {config.duration_seconds / 60}분 · 감독관 {supervisorStyles[config.supervisor_style]}
        </p>
      ) : (
        <p>이전 기록 · 진행 설정 미기록</p>
      )}
      {result && <p>사전 인식 {result.pre_reflections.length}개</p>}
      {materials === null ? (
        <button type="button" disabled={loading} onClick={() => void readMaterials()}>
          {loading ? "불러오는 중…" : "이 면접의 이력서 원문 보기"}
        </button>
      ) : (
        <p className="verbatim">{materials || "등록한 지원 자료 없음"}</p>
      )}
      {error && <p role="alert">{error}</p>}
    </details>
  );
}

export function InterviewClock({ snapshot }: { snapshot: Snapshot }) {
  const [remaining, setRemaining] = useState<number | null>(null);
  const deadline = snapshot.interview_deadline;
  const observed = snapshot.server_time;
  useEffect(() => {
    if (!deadline || !observed) return;
    const budget = Date.parse(deadline) - Date.parse(observed);
    if (!Number.isFinite(budget)) return;
    const received = performance.now();
    const update = () =>
      setRemaining(Math.max(0, Math.ceil((budget - performance.now() + received) / 1000)));
    update();
    const timer = window.setInterval(update, 1000);
    return () => window.clearInterval(timer);
  }, [deadline, observed]);
  if (remaining === null || !deadline || !["ready", "generating"].includes(snapshot.status))
    return null;
  const time = `${Math.floor(remaining / 60)}:${String(remaining % 60).padStart(2, "0")}`;
  return (
    <span className="interview-clock">
      남은 면접 시간 <time>{time}</time>
    </span>
  );
}

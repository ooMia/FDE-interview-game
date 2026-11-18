import { useEffect, useState } from "react";
import ActivityLog from "./ActivityLog";
import { interviewLog, legacyLog, requestLog } from "./logEntries";
import type { LogEntry } from "./logEntries";
import PracticeChecks from "../archive/PracticeChecks";
import { writePracticeRecord, readPracticeRecord } from "../archive/practiceRecord";
import { interviewApi } from "../interview/api";
import type { Result, Snapshot } from "../interview/types";

export default function WorkspaceLog({
  snapshot,
  result,
}: {
  snapshot: Snapshot | null;
  result: Result | null;
}) {
  const [local, setLocal] = useState(readPracticeRecord);
  const [calls, setCalls] = useState<LogEntry[]>([]);
  const [reload, setReload] = useState(0);
  const [error, setError] = useState("");
  const id = snapshot?.interview_id;
  useEffect(() => {
    if (!id) return;
    let active = true;
    interviewApi
      .export(id)
      .then((data) => {
        if (active) {
          setCalls(requestLog(data));
          setError("");
        }
      })
      .catch(() => {
        if (active) setError("호출 기록을 읽지 못했습니다. 다시 조회해 주세요.");
      });
    return () => {
      active = false;
    };
  }, [id, reload]);
  return (
    <>
      <button
        onClick={() => {
          setLocal(readPracticeRecord());
          setReload((n) => n + 1);
        }}
      >
        로그 새로고침
      </button>
      {snapshot && (
        <p>
          현재 면접 · {snapshot.interview_id} ·{" "}
          {
            {
              ready: "답변 대기",
              generating: "응답 생성 중",
              completed: "완료",
              interrupted: "중단",
            }[snapshot.status]
          }
        </p>
      )}
      <ActivityLog entries={interviewLog(snapshot, result)} title="현재 면접 상호작용" />
      <p className="muted">
        시각이 없는 면접 항목은 원래 대화 순서로 표시합니다. 답변 판단은 본인 회고 제출 후 열립니다.
      </p>
      {error && <p role="alert">{error}</p>}
      <ActivityLog entries={calls} title="저장된 호출·재시도 기록" />
      <p className="muted">공급자 응답 반환 여부와 질문의 수락 여부는 각 기록을 함께 확인하세요.</p>
      {local.error && <p role="alert">{local.error}</p>}
      <PracticeChecks
        record={local.record}
        update={(next) => {
          try {
            const raw = writePracticeRecord(next, local.raw);
            setLocal({ record: next, raw, error: "" });
            return true;
          } catch (e) {
            setLocal((previous) => ({
              ...previous,
              error: e instanceof Error ? e.message : "기록을 저장하지 못했습니다.",
            }));
            return false;
          }
        }}
      />
      <ActivityLog entries={legacyLog(local.record)} title="이전 연습·검증 로그" />
    </>
  );
}

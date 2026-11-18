import ActivityLog from "../log/ActivityLog";
import { legacyLog } from "../log/logEntries";
import { useState } from "react";
import { useDrafts } from "../interview/draftContext";
import { createSession } from "../../practice/engine.js";
import { exportableState } from "../../practice/transfer-record.js";
import { downloadJSON } from "./draftTransfer";
import {
  importedPracticeRecord,
  newManualRecord,
  matchingResume,
  practiceDraft,
  readPracticeRecord,
  writePracticeRecord,
} from "./practiceRecord";
import ArchiveEvaluation from "./ArchiveEvaluation";
import ManualPractice from "./ManualPractice";
import PracticeChecks from "./PracticeChecks";
import type { PracticeRecord, Session } from "./types";

function title(session: Session) {
  return `${session.backendId ?? "수동 면접"} · ${new Date(session.startedAt).toLocaleString()}`;
}
export default function PracticeArchive() {
  const { requestRestore, currentParts } = useDrafts();
  const [logOpen, setLogOpen] = useState(false);
  const [saved, setSaved] = useState(readPracticeRecord);
  const [incoming, setIncoming] = useState<PracticeRecord | null>(null);
  const [selected, setSelected] = useState(-1);
  const [linked, setLinked] = useState("");
  const [error, setError] = useState("");
  const record = saved.record;
  const current = selected === -1;
  const session = record ? (current ? record.session : record.archives[selected]) : null;
  const baseline = session?.frozenBaseline ?? (current ? record?.baseline : null);
  const gaps = session?.gaps ?? [];
  const orderedIds = [
    ...new Set([
      ...(current ? (record?.gapOrder ?? []) : (session?.gapOrder ?? [])),
      ...gaps.map((g) => g.id),
    ]),
  ].filter((id) => gaps.some((g) => g.id === id));
  function update(next: PracticeRecord) {
    try {
      const raw = writePracticeRecord(next, saved.raw);
      setSaved({ raw, record: next, error: "" });
      setError("");
      return true;
    } catch (e) {
      setError(e instanceof Error ? e.message : "저장하지 못했습니다.");
      return false;
    }
  }
  function restore() {
    if (!record) return;
    try {
      requestRestore(
        practiceDraft(
          record,
          session ?? null,
          current && record.resumeVerified ? record.resumeText : linked,
        ),
      );
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "이 기록을 복원하지 못했습니다.");
    }
  }
  function rank(id: string, offset: number) {
    if (!record) return;
    const ids = [...orderedIds];
    const index = ids.indexOf(id);
    [ids[index], ids[index + offset]] = [ids[index + offset], ids[index]];
    update({ ...record, gapOrder: ids });
  }
  return (
    <section aria-label="로컬 연습 기록">
      <h2>로컬 연습 기록</h2>
      {saved.error && (
        <>
          <p role="alert">{saved.error}</p>
          {saved.raw !== null && (
            <button onClick={() => downloadJSON("fde-practice-recovery.json", saved.raw!)}>
              손상 기록 원본 내보내기
            </button>
          )}
        </>
      )}
      {record && (
        <>
          <label>
            열어볼 기록{" "}
            <select
              value={selected}
              onChange={(e) => {
                setSelected(Number(e.target.value));
                setLinked("");
              }}
            >
              <option value={-1}>
                현재 Baseline {record.session && `· ${title(record.session)}`}
              </option>
              {record.archives.map((s, i) => (
                <option key={i} value={i}>
                  {title(s)}
                </option>
              ))}
            </select>
          </label>
          {baseline ? (
            <>
              <p>
                {baseline.profile?.company ?? baseline.jdId} · {baseline.profile?.role} ·{" "}
                {baseline.locked ? "고정한 Baseline" : "준비 중"}
              </p>
              <p>
                {baseline.resume?.name ?? "기존 이력서"} · SHA-256{" "}
                <code style={{ overflowWrap: "anywhere" }}>{baseline.resumeHash}</code>
              </p>
              <h3>사전 인식</h3>
              <ol>
                {baseline.areas.map((a, i) => (
                  <li key={i}>{a || "기록 없음"}</li>
                ))}
              </ol>
            </>
          ) : (
            <p>이 면접의 고정 Baseline은 미기록입니다.</p>
          )}
          {session && (
            <>
              <h3>면접 후 준비 과제 Top 3</h3>
              {orderedIds.length ? (
                <ol>
                  {orderedIds.slice(0, 3).map((id, i) => {
                    const g = gaps.find((g) => g.id === id)!;
                    return (
                      <li key={id}>
                        {g.title}
                        <blockquote>{g.evidence}</blockquote>
                        <small>{g.criterion}</small>
                        {current && (
                          <>
                            <button disabled={!i} onClick={() => rank(id, -1)}>
                              위로
                            </button>
                            <button
                              disabled={i === orderedIds.length - 1}
                              onClick={() => rank(id, 1)}
                            >
                              아래로
                            </button>
                          </>
                        )}
                      </li>
                    );
                  })}
                </ol>
              ) : (
                <p>
                  {current && record.noDiscovery
                    ? "본인이 새 발견 없음으로 기록했습니다."
                    : "기록한 발견이 없습니다."}
                </p>
              )}
              {current && orderedIds.length > 3 && (
                <label>
                  Top 3에 넣을 과제{" "}
                  <select
                    value=""
                    onChange={(e) =>
                      update({
                        ...record,
                        gapOrder: [
                          e.target.value,
                          ...orderedIds.filter((id) => id !== e.target.value),
                        ],
                      })
                    }
                  >
                    <option value="">선택</option>
                    {orderedIds.slice(3).map((id) => (
                      <option key={id} value={id}>
                        {gaps.find((g) => g.id === id)?.title}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              {current && !record.noDiscovery && !gaps.some((g) => g.novel) && (
                <button onClick={() => update({ ...record, noDiscovery: true })}>
                  새 발견 없음으로 기록
                </button>
              )}
              <ArchiveEvaluation session={session} />
              <h3>시간순 질문과 답변</h3>
              <ol>
                {session.events
                  .slice()
                  .sort((a, b) => a.at - b.at)
                  .map((e, i) => (
                    <li key={i}>
                      <time>{new Date(e.at).toLocaleTimeString()}</time> · {e.text}
                      {typeof e.body === "string" && <p>{e.body}</p>}
                      {typeof e.evidence === "string" && <blockquote>{e.evidence}</blockquote>}
                      {typeof e.rationale === "string" && <p>{e.rationale}</p>}
                    </li>
                  ))}
              </ol>
              {(current ? record.draft : session.unsubmittedDraft) && (
                <p>미제출 초안 · {current ? record.draft : session.unsubmittedDraft}</p>
              )}
            </>
          )}
          {current && session && session.mode !== "server" && (
            <ManualPractice record={record} update={update} />
          )}
          {current && baseline?.locked && !session && !record.backend?.pendingCreate && (
            <button
              onClick={() =>
                update({
                  ...record,
                  session: {
                    ...createSession(),
                    frozenBaseline: structuredClone(baseline),
                    settings: record.practice
                      ? {
                          ...record.practice,
                          contextPolicy: "source_refs_v1",
                          durationSeconds: 900,
                        }
                      : undefined,
                  },
                  draft: "",
                })
              }
            >
              ChatGPT 수동 면접 시작
            </button>
          )}
          {current &&
            baseline?.locked &&
            !session &&
            (!record.resumeVerified || !record.resumeText) && (
              <label>
                고정한 이력서 다시 연결{" "}
                <input
                  type="file"
                  accept=".md,.txt"
                  onChange={async (e) => {
                    const file = e.target.files?.[0];
                    e.target.value = "";
                    if (!file) return;
                    try {
                      setLinked(await matchingResume(file, baseline.resumeHash));
                      setError("");
                    } catch (reason) {
                      setError(
                        reason instanceof Error ? reason.message : "파일을 읽지 못했습니다.",
                      );
                    }
                  }}
                />
              </label>
            )}
          {baseline && (!session || session.mode === "server") && (
            <button onClick={restore}>
              {session ? "서버에 보관한 이 면접 열기" : "이 Baseline으로 준비 이어가기"}
            </button>
          )}
          <button
            onClick={() =>
              downloadJSON("fde-practice-record.json", JSON.stringify(exportableState(record)))
            }
          >
            연습 기록 내보내기
          </button>
        </>
      )}
      {!saved.error && !record && <p>이 브라우저에 이전 연습실의 기록이 없습니다.</p>}
      {!saved.error &&
        (!record ||
          (record.session?.status === "finished" &&
            !record.backend?.pendingCreate &&
            !record.backend?.pendingAnswer)) && (
          <button
            onClick={async () => {
              try {
                const next = await newManualRecord(currentParts());
                if (record?.session) {
                  next.archives = [
                    ...record.archives,
                    {
                      ...record.session,
                      frozenBaseline: record.session.frozenBaseline ?? record.baseline,
                      unsubmittedDraft: record.draft,
                      gapOrder: [...record.gapOrder],
                    },
                  ];
                  next.manualEvents = [...record.manualEvents];
                }
                if (update(next)) {
                  setSelected(-1);
                  setLinked("");
                }
              } catch (e) {
                setError(e instanceof Error ? e.message : "자료를 고정하지 못했습니다.");
              }
            }}
          >
            준비한 자료로 수동 면접 시작
          </button>
        )}
      <label>
        연습 기록 가져오기{" "}
        <input
          type="file"
          accept="application/json,.json"
          onChange={async (e) => {
            const file = e.target.files?.[0];
            e.target.value = "";
            if (!file) return;
            try {
              if (file.size > 5000000) throw Error("5 MB 이하의 파일을 선택해 주세요.");
              setIncoming(importedPracticeRecord(await file.text()));
              setError("");
            } catch (err) {
              setIncoming(null);
              setError(err instanceof Error ? err.message : "기록 형식을 확인해 주세요.");
            }
          }}
        />
      </label>
      {incoming && (
        <div>
          <p>
            {incoming.baseline.jdId} · 면접 {incoming.archives.length + (incoming.session ? 1 : 0)}
            개로 이 브라우저의 연습 기록을 교체합니다. 필요한 원본을 먼저 내보내세요.
          </p>
          <button
            onClick={() => {
              if (update(incoming)) {
                setIncoming(null);
                setSelected(-1);
                setLinked("");
              }
            }}
          >
            가져온 연습 기록으로 교체
          </button>
          <button onClick={() => setIncoming(null)}>취소</button>
        </div>
      )}
      <details onToggle={(e) => setLogOpen(e.currentTarget.open)}>
        <summary>전체 상호작용·현황 로그</summary>
        {logOpen && <ActivityLog entries={legacyLog(record)} title="상호작용·현황 로그" />}
      </details>
      <PracticeChecks record={record} update={update} />
      {error && <p role="alert">{error}</p>}
    </section>
  );
}

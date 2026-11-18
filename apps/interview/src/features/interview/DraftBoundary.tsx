import type { ReactNode } from "react";

import { Fragment, useCallback, useEffect, useRef, useState } from "react";

import type { DraftParts } from "../archive/draftTransfer";

import { decodeDraft, downloadJSON, DRAFT_KEY } from "../archive/draftTransfer";
import { DraftContext } from "./draftContext";

function read() {
  let raw: string | null = null;
  try {
    raw = localStorage.getItem(DRAFT_KEY);
    return raw === null ? null : { raw, parts: decodeDraft(raw), error: "" };
  } catch {
    return {
      raw,
      parts: null,
      error: "보관한 초안을 읽지 못했습니다. 원본을 내보내거나 확인한 파일을 열어 주세요."
    };
  }
}

export default function DraftBoundary({ children }: { children: ReactNode }) {
  const [saved] = useState(read);
  const [choosing, setChoosing] = useState(!!saved);
  const [seed, setSeed] = useState<DraftParts>({});
  const [generation, setGeneration] = useState(0);
  const [enabled, setEnabled] = useState(!!saved?.parts);
  const [error, setError] = useState(saved?.error ?? "");
  const [candidate, setCandidate] = useState<DraftParts | null>(null);
  const parts = useRef<DraftParts>(saved?.parts ?? {});
  const dirty = useRef<Record<string, boolean>>({});
  const [protectOriginal, setProtectOriginal] = useState(!!saved?.error);
  const persist = useCallback(() => {
    if (protectOriginal) return;
    try {
      localStorage.setItem(DRAFT_KEY, JSON.stringify({ version: 1, parts: parts.current }));
      setError("");
    } catch {
      setError("초안을 보관하지 못했습니다. 현재 입력을 내보낸 뒤 저장 공간을 확인해 주세요.");
    }
  }, [protectOriginal]);
  const save = useCallback(
    (part: string, value: unknown, hasInput: boolean) => {
      parts.current[part] = value;
      dirty.current[part] = hasInput;
      if (enabled && !choosing) persist();
    },
    [enabled, choosing, persist]
  );
  function discard() {
    try {
      localStorage.removeItem(DRAFT_KEY);
      setProtectOriginal(false);
      setEnabled(false);
      setError("");
      if (choosing) {
        parts.current = {};
        setChoosing(false);
      }
    } catch {
      setError("보관한 입력을 삭제하지 못했습니다.");
    }
  }
  function open(partsToOpen: DraftParts, imported: boolean) {
    // A transferred draft stays in memory until its owner enables storage.
    if (imported) setEnabled(false);
    parts.current = structuredClone(partsToOpen);
    dirty.current = {};
    setSeed(partsToOpen);
    setCandidate(null);
    setChoosing(false);
    setGeneration((n) => n + 1);
    setError("");
  }
  useEffect(() => {
    const protect = (event: BeforeUnloadEvent) => {
      if ((!enabled || error) && Object.values(dirty.current).some(Boolean)) {
        event.preventDefault();
        event.returnValue = "";
      }
    };
    window.addEventListener("beforeunload", protect);
    return () => window.removeEventListener("beforeunload", protect);
  }, [enabled, error]);
  function exportCurrent() {
    const raw =
      choosing && saved?.raw !== null && saved?.raw !== undefined
        ? saved.raw
        : JSON.stringify({ version: 1, parts: parts.current });
    downloadJSON("fde-interview-drafts.json", raw);
  }
  return (
    <DraftContext.Provider
      value={{ seed, save, currentParts: () => parts.current, requestRestore: setCandidate }}
    >
      <section className="runtime-drafts" aria-label={choosing ? "보관한 입력 선택" : "입력 보관"}>
        {choosing ? (
          <>
            <h1>보관한 입력이 있습니다</h1>
            <p>이 브라우저에 보관한 지원 자료·설정·답변·회고 초안을 선택해 복원합니다.</p>
            {saved?.parts && (
              <button onClick={() => open(saved.parts!, false)}>보관한 입력 복원</button>
            )}
            <button onClick={discard}>보관한 입력 삭제하고 시작</button>
          </>
        ) : (
          <>
            <label>
              <input
                type="checkbox"
                checked={enabled}
                disabled={protectOriginal}
                onChange={(event) => {
                  if (event.target.checked) {
                    setEnabled(true);
                    persist();
                  } else discard();
                }}
              />
              입력 자동 보관
            </label>
            <small>선택하면 지원 자료와 입력 초안을 이 브라우저에 보관합니다.</small>
            <button onClick={discard}>보관한 입력 삭제</button>
          </>
        )}
        <details>
          <summary>초안 옮기기</summary>
          <p>
            파일에는 지원 자료·미전송 답변 원문이 포함될 수 있습니다. 이전 주소에 보관한 초안은 해당
            주소의 /draft-transfer.html에서 내보내세요.
          </p>
          <button onClick={exportCurrent}>현재 초안 내보내기</button>
          <label>
            초안 파일 열기{" "}
            <input
              type="file"
              accept=".json,application/json"
              onChange={async (event) => {
                const file = event.target.files?.[0];
                event.target.value = "";
                if (!file) return;
                try {
                  const next = decodeDraft(await file.text());
                  setCandidate(next);
                  setError("");
                } catch {
                  setError("초안 파일을 읽지 못했습니다. 기존 기록은 보존됩니다.");
                }
              }}
            />
          </label>
        </details>
        {candidate && (
          <div role="group" aria-label="초안 전환 확인">
            <p>
              현재 화면의 입력을 선택한 초안으로 바꿉니다. 필요한 현재 입력을 먼저 내보내세요.
              가져온 자료는 입력 자동 보관을 선택해야 저장됩니다.
            </p>
            <button onClick={exportCurrent}>전환 전 입력 내보내기</button>
            <button onClick={() => open(candidate, true)}>선택한 입력으로 이어가기</button>
            <button onClick={() => setCandidate(null)}>취소</button>
          </div>
        )}
        {error && <p role="alert">{error}</p>}
      </section>
      {!choosing && <Fragment key={generation}>{children}</Fragment>}
    </DraftContext.Provider>
  );
}

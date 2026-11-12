import { useCallback, useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import { DraftContext } from "./draftContext";

const KEY = "fde.interview.drafts.v1";
type Parts = Record<string, unknown>;
function read(): { parts: Parts; error: string } | null {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const value: unknown = JSON.parse(raw);
    if (
      !value ||
      typeof value !== "object" ||
      !("version" in value) ||
      value.version !== 1 ||
      !("parts" in value) ||
      !value.parts ||
      typeof value.parts !== "object" ||
      Array.isArray(value.parts)
    )
      return {
        parts: {},
        error: "보관한 입력을 읽지 못했습니다. 삭제 후 새로 시작할 수 있습니다.",
      };
    return { parts: value.parts as Parts, error: "" };
  } catch {
    return {
      parts: {},
      error: "브라우저 저장소를 읽지 못했습니다. 현재 화면의 입력은 계속 사용할 수 있습니다.",
    };
  }
}
export default function DraftBoundary({ children }: { children: ReactNode }) {
  const [saved] = useState(read);
  const [choice, setChoice] = useState<"restore" | "fresh" | null>(saved ? null : "fresh");
  const [enabled, setEnabled] = useState(!!saved);
  const [error, setError] = useState(saved?.error ?? "");
  const parts = useRef<Parts>(saved?.parts ?? {});
  const dirty = useRef<Record<string, boolean>>({});
  const persist = useCallback(() => {
    try {
      localStorage.setItem(KEY, JSON.stringify({ version: 1, parts: parts.current }));
      setError("");
    } catch {
      setError("입력을 자동 보관하지 못했습니다. 저장 공간을 확인하고 원문을 따로 보관해 주세요.");
    }
  }, []);
  const save = useCallback(
    (part: string, value: unknown, hasInput: boolean) => {
      parts.current[part] = value;
      dirty.current[part] = hasInput;
      if (enabled && choice) persist();
    },
    [enabled, choice, persist],
  );
  function discard() {
    try {
      localStorage.removeItem(KEY);
      setEnabled(false);
      setError("");
      if (!choice) {
        parts.current = {};
        setChoice("fresh");
      }
    } catch {
      setError("보관한 입력을 삭제하지 못했습니다. 브라우저 저장소 접근을 확인해 주세요.");
    }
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
  if (!choice)
    return (
      <main className="panel" aria-label="보관한 입력 선택">
        <h1>보관한 입력이 있습니다</h1>
        <p>
          이 브라우저에 보관한 지원 자료·설정·답변·회고 초안을 복원할 수 있습니다. 면접 응답을
          자동으로 요청하지 않습니다.
        </p>
        {error && <p role="alert">{error}</p>}
        <button onClick={() => setChoice("restore")}>보관한 입력 복원</button>
        <button onClick={discard}>보관한 입력 삭제하고 시작</button>
      </main>
    );
  return (
    <DraftContext.Provider value={{ seed: choice === "restore" ? (saved?.parts ?? {}) : {}, save }}>
      <section className="runtime-drafts" aria-label="입력 보관">
        <label>
          <input
            type="checkbox"
            checked={enabled}
            onChange={(event) => {
              if (event.target.checked) {
                setEnabled(true);
                persist();
              } else discard();
            }}
          />
          입력 자동 보관
        </label>
        <small>
          선택하면 이 브라우저에 지원 자료와 입력 초안을 보관합니다. 공유 기기에서는 사용 후
          삭제하세요.
        </small>
        <button onClick={discard}>보관한 입력 삭제</button>
        {error && <p role="alert">{error}</p>}
      </section>
      {children}
    </DraftContext.Provider>
  );
}

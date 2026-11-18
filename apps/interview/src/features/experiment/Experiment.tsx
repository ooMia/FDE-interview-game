import { useEffect, useRef, useState, type ReactNode } from "react";
import { api, ApiRequestError } from "./api";
import type {
  ChatRequest,
  ExperimentRequest,
  ExperimentResult,
  JsonObject,
  JsonValue,
  ModelDetail,
} from "./types";

const initialRequest: ChatRequest = {
  model: "",
  messages: [
    { role: "system", content: "Return only JSON matching the requested schema." },
    { role: "user", content: "Return JSON with reply equal to hello." },
  ],
  stream: false,
  format: {
    type: "object",
    properties: { reply: { type: "string" } },
    required: ["reply"],
    additionalProperties: false,
  },
  options: { temperature: 0 },
};
const pretty = (value: unknown) => JSON.stringify(value, null, 2);
function object(value: unknown): value is JsonObject {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}
function parse(text: string): JsonObject {
  const value: unknown = JSON.parse(text);
  if (!object(value)) throw new Error("JSON 요청은 객체여야 합니다.");
  return value;
}
function errorText(error: unknown) {
  if (error instanceof ApiRequestError)
    return `${error.message}${error.body === null ? "" : `\n${pretty(error.body)}`}`;
  return error instanceof Error ? error.message : "요청에 실패했습니다.";
}
function Panel({ name, title, children }: { name: string; title: string; children: ReactNode }) {
  return (
    <section className={`panel ${name}`} aria-label={title}>
      <h2>
        <span className="zone">{name}</span>
        {title}
      </h2>
      {children}
    </section>
  );
}
function Output({ label, value }: { label: string; value: unknown }) {
  return (
    <article>
      <small>{label}</small>
      <pre aria-label={label}>{typeof value === "string" ? value : pretty(value)}</pre>
    </article>
  );
}

export default function Experiment({ active }: { active: boolean }) {
  const [text, setText] = useState(() => pretty(initialRequest));
  const [models, setModels] = useState<string[]>([]);
  const [listState, setListState] = useState("loading");
  const [listError, setListError] = useState("");
  const [reload, setReload] = useState(0);
  const [detailResponse, setDetailResponse] = useState<{
    model: string;
    data: ModelDetail | null;
    error: string;
  } | null>(null);
  const [expose, setExpose] = useState(false);
  const [busy, setBusy] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState("");
  const [sent, setSent] = useState<ExperimentRequest | null>(null);
  const [result, setResult] = useState<ExperimentResult | null>(null);
  const running = useRef(false);
  let document: JsonObject | null = null;
  let jsonError = "";
  try {
    document = parse(text);
  } catch {
    jsonError = "유효한 JSON 객체를 입력하세요.";
  }
  const model = typeof document?.model === "string" ? document.model : "";
  const options = object(document?.options) ? document.options : null;
  const think = document?.think == null ? "default" : JSON.stringify(document.think);
  const detail = detailResponse?.model === model ? detailResponse.data : null;
  const detailState = !model.trim()
    ? ""
    : detailResponse?.model === model
      ? detailResponse.error
      : "모델 상세 조회 중…";
  const thinking = object(detail?.thinking) ? detail.thinking : null;
  const values = Array.isArray(thinking?.values)
    ? thinking.values.filter((v) => typeof v === "boolean" || typeof v === "string")
    : [];
  const thinkValues = values.map((v) => JSON.stringify(v));

  // Mounted at first experiment entry and retained across navigation.
  useEffect(() => {
    const lifetime = new AbortController();
    api
      .listModels()
      .then((response) => {
        if (lifetime.signal.aborted) return;
        setModels([
          ...new Set((response.models ?? []).map((m) => m.model || m.name || "").filter(Boolean)),
        ]);
        setListState("ready");
      })
      .catch((reason: unknown) => {
        if (!lifetime.signal.aborted) {
          setListState("error");
          setListError(errorText(reason));
        }
      });
    return () => lifetime.abort();
  }, [reload]);

  useEffect(() => {
    if (!model.trim()) return;
    const lifetime = new AbortController();
    api
      .showModel(model)
      .then((data) => {
        if (!lifetime.signal.aborted) setDetailResponse({ model, data, error: "" });
      })
      .catch((reason: unknown) => {
        if (!lifetime.signal.aborted)
          setDetailResponse({ model, data: null, error: errorText(reason) });
      });
    return () => lifetime.abort();
  }, [model]);

  useEffect(() => {
    if (!busy) return;
    const start = performance.now();
    const timer = window.setInterval(() => setElapsed((performance.now() - start) / 1000), 100);
    return () => window.clearInterval(timer);
  }, [busy]);

  function patch(key: string, value: JsonValue | undefined) {
    if (!document || running.current) return;
    const next = { ...document };
    if (value === undefined) delete next[key];
    else next[key] = value;
    setText(pretty(next));
  }
  async function execute() {
    if (running.current) return;
    setError("");
    setResult(null);
    setSent(null);
    let request: JsonObject;
    try {
      request = parse(text);
    } catch {
      setError("유효한 JSON 객체를 입력하세요.");
      return;
    }
    const snapshot: ExperimentRequest = {
      request_id: crypto.randomUUID(),
      request: request as unknown as ChatRequest,
      expose_thinking: expose,
    };
    running.current = true;
    setBusy(true);
    setElapsed(0);
    setSent(snapshot);
    try {
      setResult(await api.chat(snapshot));
    } catch (reason) {
      setError(errorText(reason));
    } finally {
      running.current = false;
      setBusy(false);
    }
  }

  return (
    <main className="experiment-grid" style={active ? undefined : { display: "none" }}>
      <Panel name="settings" title="생성 설정">
        <label className="field">
          모델
          <select
            aria-label="모델"
            value={model}
            disabled={busy || !document}
            onChange={(e) => patch("model", e.target.value)}
          >
            <option value="">모델 선택</option>
            {model && !models.includes(model) && <option value={model}>{model} (JSON 입력)</option>}
            {models.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <button
          disabled={busy || listState === "loading"}
          onClick={() => {
            setListState("loading");
            setListError("");
            setReload((n) => n + 1);
          }}
        >
          모델 목록 새로고침
        </button>
        <small role="status">
          {listState === "loading"
            ? "모델 목록 조회 중…"
            : listState === "ready" && models.length === 0
              ? "설치된 모델이 없습니다."
              : `${models.length}개 모델`}
        </small>
        {listError && <pre role="alert">{listError}</pre>}
        <label className="field">
          사고 옵션
          <select
            aria-label="사고 옵션"
            value={think}
            disabled={busy || !document}
            onChange={(e) =>
              patch(
                "think",
                e.target.value === "default"
                  ? undefined
                  : (JSON.parse(e.target.value) as JsonValue),
              )
            }
          >
            <option value="default">모델 기본값</option>
            {think !== "default" && !thinkValues.includes(think) && (
              <option value={think}>{think} (JSON 입력 · 지원 미확인)</option>
            )}
            {thinkValues.map((v) => (
              <option key={v} value={v}>
                {String(JSON.parse(v))}
              </option>
            ))}
          </select>
        </label>
        <small className="muted">
          {values.length
            ? `지원 값: ${values.map(String).join(", ")}`
            : "사고 옵션 지원 여부 미확인 · JSON에서 직접 지정 가능"}
        </small>
        <label className="field">
          Temperature
          <input
            aria-label="Temperature"
            type="number"
            min="0"
            step="0.1"
            value={typeof options?.temperature === "number" ? options.temperature : ""}
            disabled={busy || !document || (document.options != null && !options)}
            onChange={(e) => {
              const next = { ...options };
              if (e.target.value === "") delete next.temperature;
              else next.temperature = Number(e.target.value);
              patch("options", next);
            }}
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={expose}
            disabled={busy}
            onChange={(e) => {
              setExpose(e.target.checked);
              setResult(null);
            }}
          />{" "}
          사고 출력 표시
        </label>
        {detailState && <pre role="status">{detailState}</pre>}
        {detail && (
          <details>
            <summary>모델 상세 메타데이터</summary>
            <pre>{pretty(detail)}</pre>
          </details>
        )}
      </Panel>
      <Panel name="request" title="JSON 요청 편집">
        <textarea
          className="code"
          aria-label="JSON 요청"
          value={text}
          disabled={busy}
          onChange={(e) => setText(e.target.value)}
          spellCheck={false}
        />
        {jsonError && !error && <small role="alert">유효한 JSON 객체를 입력하세요.</small>}
        <small className="muted">
          JSON이 요청 정본입니다. 입력 계약·출력 스키마는 서버가 검증합니다.
        </small>
        <button className="primary" disabled={busy} onClick={() => void execute()}>
          {busy ? "실행 중…" : "실행"}
        </button>
        <small role="status">
          {busy ? "생성 중" : result ? "완료" : "대기"} · {elapsed.toFixed(1)}초
        </small>
      </Panel>
      <Panel name="raw" title="실행 결과">
        {error && <pre role="alert">{error}</pre>}
        {sent && (
          <details>
            <summary>마지막 송신 요청</summary>
            <pre aria-label="마지막 송신 요청">{pretty(sent)}</pre>
          </details>
        )}
        {result ? (
          <>
            <Output label="검증된 값" value={result.value} />
            <Output label="최종 내용 / content" value={result.content} />
            {expose && <Output label="사고 출력 / thinking" value={result.thinking} />}
            <Output label="원문 / raw_response" value={result.raw_response} />
            <Output label="통계 / metrics (시간: ns)" value={result.metrics} />
          </>
        ) : (
          <p className="muted">
            {busy ? "응답을 기다리고 있습니다." : "실행하면 최신 결과 한 건을 표시합니다."}
          </p>
        )}
      </Panel>
    </main>
  );
}

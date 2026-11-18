import { useCallback, useEffect, useRef, useState } from "react";
import { ApiRequestError } from "../../api/client";
import Experiment from "../experiment/Experiment";
import { api as modelApi } from "../experiment/api";
import Preparation from "../preparation/Preparation";
import type { ProfileSummary } from "../preparation/types";
import DraftBoundary from "./DraftBoundary";
import SupervisorFeedback from "./SupervisorFeedback";
import { useDrafts } from "./draftContext";
import { interviewApi } from "./api";
import type { Answer, Create, Reflection, Result, Snapshot, Summary } from "./types";
import "../../App.css";
import "./InterviewApp.css";
import "./PracticeTheme.css";

import { supervisorStyles } from "./practiceOptions";
import { savedRuntime } from "./runtimeDraft";
import type { RuntimeDraft, View } from "./runtimeDraft";
import { InterviewClock, SessionBaseline } from "./SessionBaseline";
import { PracticeComparison, ConversationTimeline } from "./PracticeReview";
import { interviewInstructions, practiceFocuses } from "../../practice/practice-settings.js";
import type { PracticeFocus, SupervisorStyle, ContextPolicy } from "./types";
import PracticeArchive from "../archive/PracticeArchive";
import WorkspaceLog from "../log/WorkspaceLog";
const views: Record<View, string> = {
  prepare: "준비",
  interview: "면접",
  result: "결과",
  log: "기록",
  experiment: "실험",
};

function errorText(error: unknown) {
  if (
    error instanceof ApiRequestError &&
    error.body &&
    typeof error.body === "object" &&
    !Array.isArray(error.body) &&
    typeof error.body.message === "string"
  )
    return error.body.message;
  return "요청 결과를 확인하지 못했습니다. 입력을 보존했으니 같은 요청을 다시 확인해 주세요.";
}

export default function InterviewApp() {
  return (
    <DraftBoundary>
      <InterviewRuntime />
    </DraftBoundary>
  );
}

function InterviewRuntime() {
  const { seed, save } = useDrafts();
  const [initial] = useState(() => savedRuntime(seed.runtime));
  const [restoreId, setRestoreId] = useState(initial?.sessionId ?? null);
  const [view, setView] = useState<View>(initial?.view ?? "prepare");
  const [archiveOpen, setArchiveOpen] = useState(false);
  const [experimentOpened, setExperimentOpened] = useState(false);
  const [queue, setQueue] = useState<ProfileSummary[]>(initial?.queue ?? []);
  const [index, setIndex] = useState(initial?.index ?? 0);
  const [materials, setMaterials] = useState(initial?.materials ?? "");
  const [resumeMetadata, setResumeMetadata] = useState({
    resumeHash: initial?.resumeHash,
    resumeName: initial?.resumeName,
  });
  const [setup, setSetup] = useState(initial?.setup ?? false);
  const [model, setModel] = useState(initial?.model ?? "");
  const [models, setModels] = useState<string[]>([]);
  const [modelError, setModelError] = useState("");
  const [pre, setPre] = useState(initial?.pre ?? "");
  const [regular, setRegular] = useState(initial?.regular ?? 3);
  const [numCtx, setNumCtx] = useState(initial?.numCtx ?? 32768);
  const [followups, setFollowups] = useState(initial?.followups ?? 2);
  const [focus, setFocus] = useState<PracticeFocus>(initial?.focus ?? "balanced");
  const [supervisorStyle, setSupervisorStyle] = useState<SupervisorStyle>(
    initial?.supervisorStyle ?? "balanced",
  );
  const [contextPolicy, setContextPolicy] = useState<ContextPolicy>(
    initial?.contextPolicy ?? "source_refs_v1",
  );
  const [style, setStyle] = useState(initial?.style ?? "");
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [result, setResult] = useState<Result | null>(null);
  const [draft, setDraft] = useState(initial?.draft ?? "");
  const [inputMode, setInputMode] = useState<Answer["input_mode"]>(initial?.inputMode ?? "manual");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(!!initial?.sessionId);
  const [stopping, setStopping] = useState(false);
  const [waitingSeconds, setWaitingSeconds] = useState(0);
  const [pendingResume, setPendingResume] = useState<{ id: string; requestId: string } | null>(
    initial?.pendingResume ?? null,
  );
  const [pendingCreate, setPendingCreate] = useState<Create | null>(initial?.pendingCreate ?? null);
  const pendingAnswer = useRef<Answer | null>(initial?.pendingAnswer ?? null);
  const [answerPending, setAnswerPending] = useState(!!initial?.pendingAnswer);
  const sessionId = snapshot?.interview_id;
  const sessionStatus = snapshot?.status;
  const latest = useRef<Snapshot | null>(null);
  const generation = useRef(0);
  const mounted = useRef(true);
  const [reflectionText, setReflectionText] = useState(initial?.reflectionText ?? "");
  const [reflectionAnswer, setReflectionAnswer] = useState(initial?.reflectionAnswer ?? "");
  const [known, setKnown] = useState(initial?.known ?? "");
  const [useful, setUseful] = useState(initial?.useful ?? "");
  const [reflectionItems, setReflectionItems] = useState<Reflection[]>(
    initial?.reflectionItems ?? [],
  );
  const [pendingReflection, setPendingReflection] = useState<Reflection[] | null>(
    initial?.pendingReflection ?? null,
  );
  const [history, setHistory] = useState<Summary[]>([]);
  const [historyError, setHistoryError] = useState("");
  const [historyReload, setHistoryReload] = useState(0);
  const [historyMode, setHistoryMode] = useState(initial?.historyMode ?? false);
  const [deleteTarget, setDeleteTarget] = useState<string | null>(null);
  const selected = queue[index];
  const [lastContact, setLastContact] = useState<number | null>(null);
  const [pollOffline, setPollOffline] = useState(false);
  useEffect(() => {
    save(
      "runtime",
      {
        numCtx,
        ...resumeMetadata,
        view,
        queue,
        index,
        materials,
        setup,
        model,
        pre,
        regular,
        followups,
        style,
        focus,
        supervisorStyle,
        contextPolicy,
        draft,
        inputMode,
        sessionId: sessionId ?? restoreId,
        pendingCreate,
        pendingAnswer: pendingAnswer.current,
        pendingResume,
        reflectionText,
        reflectionAnswer,
        known,
        useful,
        reflectionItems,
        pendingReflection,
        historyMode,
      } satisfies RuntimeDraft,
      !!draft ||
        !!reflectionText ||
        !!reflectionItems.length ||
        !!pendingCreate ||
        answerPending ||
        !!pendingReflection ||
        !!pendingResume ||
        setup,
    );
  }, [
    save,
    resumeMetadata,
    numCtx,
    view,
    queue,
    index,
    materials,
    setup,
    model,
    pre,
    regular,
    followups,
    style,
    focus,
    supervisorStyle,
    contextPolicy,
    draft,
    inputMode,
    sessionId,
    restoreId,
    pendingCreate,
    answerPending,
    pendingResume,
    reflectionText,
    reflectionAnswer,
    known,
    useful,
    reflectionItems,
    pendingReflection,
    historyMode,
  ]);

  useEffect(() => {
    if (view !== "result" && view !== "prepare" && view !== "log") return;
    const lifetime = new AbortController();
    interviewApi
      .list()
      .then((records) => {
        if (!lifetime.signal.aborted) {
          setHistory(records);
          setHistoryError("");
        }
      })
      .catch((reason) => {
        if (!lifetime.signal.aborted) setHistoryError(errorText(reason));
      });
    return () => lifetime.abort();
  }, [view, sessionStatus, historyReload]);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  useEffect(() => {
    if (!setup) return;
    const lifetime = new AbortController();
    modelApi
      .listModels()
      .then((data) => {
        if (lifetime.signal.aborted) return;
        const names = [
          ...new Set((data.models ?? []).map((m) => m.model || m.name || "").filter(Boolean)),
        ];
        setModels(names);
        if (!names.length)
          setModelError("설치된 모델이 없습니다. 모델 이름을 직접 입력할 수도 있습니다.");
      })
      .catch(() => {
        if (!lifetime.signal.aborted)
          setModelError(
            "모델 목록을 불러오지 못했습니다. 연결을 확인하거나 모델 이름을 직접 입력해 주세요.",
          );
      });
    return () => {
      lifetime.abort();
    };
  }, [setup, index]);

  useEffect(() => {
    if (sessionStatus !== "generating") return;
    const started = performance.now();
    const timer = window.setInterval(() => {
      setWaitingSeconds(Math.floor((performance.now() - started) / 1000));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [sessionId, sessionStatus]);

  const adopt = useCallback((next: Snapshot, epoch: number) => {
    if (!mounted.current || generation.current !== epoch) return;
    const current = latest.current;
    if (
      current?.interview_id === next.interview_id &&
      (current.status === "completed" || current.status === "interrupted") &&
      next.status !== current.status
    )
      return;
    if (
      next.status === "generating" &&
      (current?.status !== "generating" || current?.interview_id !== next.interview_id)
    )
      setWaitingSeconds(0);
    latest.current = next;
    setLastContact(Date.now());
    setPollOffline(false);
    setSnapshot(next);
    if (
      pendingAnswer.current &&
      next.submitted_answers.some((a) => a.submission_id === pendingAnswer.current?.submission_id)
    ) {
      pendingAnswer.current = null;
      setAnswerPending(false);
      setDraft("");
    }
  }, []);

  // A ready interview can expire while the applicant is composing an answer.
  // Only the server decides whether the deadline has actually elapsed.
  const deadline = snapshot?.interview_deadline;
  const serverTime = snapshot?.server_time;
  useEffect(() => {
    if (!sessionId || sessionStatus !== "ready" || !deadline || !serverTime) return;
    const delay = Date.parse(deadline) - Date.parse(serverTime);
    if (!Number.isFinite(delay)) return;
    const id = sessionId;
    const epoch = generation.current;
    const lifetime = new AbortController();
    const timer = { id: window.setTimeout(check, Math.max(0, delay) + 100) };
    async function check() {
      try {
        const next = await interviewApi.get(id);
        if (!lifetime.signal.aborted) adopt(next, epoch);
      } catch (reason) {
        if (!lifetime.signal.aborted) {
          setError(errorText(reason));
          timer.id = window.setTimeout(check, 3000);
        }
      }
    }
    return () => {
      lifetime.abort();
      window.clearTimeout(timer.id);
    };
  }, [sessionId, sessionStatus, deadline, serverTime, adopt]);

  useEffect(() => {
    if (!sessionId || sessionStatus !== "generating") return;
    const id = sessionId;
    const epoch = generation.current;
    const lifetime = new AbortController();
    const control = { inFlight: false };
    const timer = setInterval(() => void poll(), 500);
    async function poll() {
      if (lifetime.signal.aborted || control.inFlight) return;
      control.inFlight = true;
      try {
        const next = await interviewApi.get(id);
        if (lifetime.signal.aborted) return;
        adopt(next, epoch);
        setError("");
        if (next.status !== "generating") clearInterval(timer);
      } catch (reason) {
        if (!lifetime.signal.aborted) {
          setError(errorText(reason));
          setPollOffline(true);
        }
      } finally {
        control.inFlight = false;
      }
    }
    void poll();
    return () => {
      lifetime.abort();
      clearInterval(timer);
    };
  }, [sessionId, sessionStatus, adopt]);

  useEffect(() => {
    if (!sessionId || !sessionStatus || !["completed", "interrupted"].includes(sessionStatus))
      return;
    const lifetime = new AbortController();
    const id = sessionId;
    interviewApi
      .result(id)
      .then((value) => {
        if (lifetime.signal.aborted) return;
        setResult(value);
        setReflectionAnswer((current) =>
          value.submitted_answers.some((a) => a.submission_id === current)
            ? current
            : (value.submitted_answers[0]?.submission_id ?? ""),
        );
        if (value.reflection_submitted) setPendingReflection(null);
        setView((current) => (current === "interview" ? "result" : current));
      })
      .catch((reason) => {
        if (!lifetime.signal.aborted) setError(errorText(reason));
      });
    return () => {
      lifetime.abort();
    };
  }, [sessionId, sessionStatus]);

  const reconnect = useCallback(async () => {
    if (!restoreId) return;
    const epoch = generation.current;
    try {
      const value = await interviewApi.get(restoreId);
      if (!mounted.current || epoch !== generation.current) return;
      adopt(value, epoch);
      setRestoreId(null);
      if (value.status !== "interrupted") setPendingResume(null);
      setError("");
    } catch (reason) {
      if (mounted.current) setError(errorText(reason));
    } finally {
      if (mounted.current) setBusy(false);
    }
  }, [restoreId, adopt]);
  useEffect(() => {
    if (!restoreId) return;
    const lifetime = new AbortController();
    const epoch = generation.current;
    interviewApi
      .get(restoreId)
      .then((value) => {
        if (lifetime.signal.aborted || epoch !== generation.current) return;
        adopt(value, epoch);
        setRestoreId(null);
        if (value.status !== "interrupted") setPendingResume(null);
        setError("");
        setBusy(false);
      })
      .catch((reason) => {
        if (!lifetime.signal.aborted) {
          setError(errorText(reason));
          setBusy(false);
        }
      });
    return () => lifetime.abort();
  }, [restoreId, adopt]);

  function configure(profiles: ProfileSummary[], text: string) {
    if (busy || pendingCreate || answerPending || pendingReflection || pendingResume) {
      setError("진행 중인 요청의 결과를 확인한 뒤 새 면접을 준비해 주세요.");
      return;
    }
    if (snapshot && (snapshot.status === "ready" || snapshot.status === "generating")) {
      setError("진행 중인 면접을 마치거나 중단한 뒤 새로 시작해 주세요.");
      return;
    }
    ++generation.current;
    setQueue(profiles);
    setIndex(0);
    setMaterials(text);
    setResumeMetadata({ resumeHash: undefined, resumeName: undefined });
    setSetup(true);
    setError("");
    setPendingCreate(null);
    setPre("");
  }

  async function start() {
    if (busy || !selected) return;
    const concerns = pre.split("\n").filter((line) => line.trim());
    if (concerns.length > 3) {
      setError("사전 질문은 줄을 나누어 3개까지 적어 주세요.");
      return;
    }
    const body: Create = pendingCreate ?? {
      creation_id: crypto.randomUUID(),
      profile_id: selected.profile_id,
      materials_text: materials,
      pre_reflections: concerns,
      max_regular: regular,
      duration_seconds: 900,
      supervisor_style: supervisorStyle,
      context_policy: contextPolicy,
      max_followups: followups,
      config: {
        model,
        system_prompt: [interviewInstructions(focus), style].filter(Boolean).join("\n"),
        options: { num_ctx: numCtx, num_predict: 1024 },
        think: false,
      },
    };
    setPendingCreate(body);
    setBusy(true);
    setError("");
    const epoch = generation.current;
    try {
      const value = await interviewApi.create(body);
      if (!mounted.current || epoch !== generation.current) return;
      latest.current = null;
      pendingAnswer.current = null;
      setAnswerPending(false);
      setHistoryMode(false);
      setResult(null);
      setDraft("");
      setReflectionText("");
      setReflectionItems([]);
      setKnown("");
      setUseful("");
      setPendingReflection(null);
      adopt(value, epoch);
      setPendingCreate(null);
      setSetup(false);
      setView("interview");
    } catch (reason) {
      if (
        reason instanceof ApiRequestError &&
        reason.status !== null &&
        reason.status >= 400 &&
        reason.status < 500
      )
        setPendingCreate(null);
      setError(errorText(reason));
    } finally {
      if (mounted.current) setBusy(false);
    }
  }

  async function send() {
    if (!snapshot?.current_question || busy) return;
    const id = snapshot.interview_id;
    const epoch = generation.current;
    const body = pendingAnswer.current ?? {
      submission_id: crypto.randomUUID(),
      question_id: snapshot.current_question.question_id,
      text: draft,
      input_mode: inputMode,
    };
    pendingAnswer.current = body;
    setAnswerPending(true);
    setBusy(true);
    setError("");
    try {
      adopt(await interviewApi.submit(id, body), epoch);
    } catch (reason) {
      if (mounted.current && epoch === generation.current) {
        if (
          reason instanceof ApiRequestError &&
          reason.status !== null &&
          reason.status >= 400 &&
          reason.status < 500
        ) {
          pendingAnswer.current = null;
          setAnswerPending(false);
        }
        setError(errorText(reason));
        try {
          adopt(await interviewApi.get(id), epoch);
        } catch {
          /* Retain the exact submission for retry. */
        }
      }
    } finally {
      if (mounted.current && epoch === generation.current) setBusy(false);
    }
  }

  async function resumeInterview() {
    if (!snapshot || busy) return;
    const id = snapshot.interview_id;
    if (pendingResume && pendingResume.id !== id) return;
    const request = pendingResume ?? { id, requestId: crypto.randomUUID() };
    const epoch = generation.current;
    setPendingResume(request);
    setBusy(true);
    setError("");
    try {
      const value = await interviewApi.resume(id, request.requestId);
      if (!mounted.current || epoch !== generation.current) return;
      latest.current = null;
      setResult(null);
      adopt(value, epoch);
      setPendingResume(null);
      setView("interview");
    } catch (reason) {
      if (!mounted.current || epoch !== generation.current) return;
      if (
        reason instanceof ApiRequestError &&
        reason.status !== null &&
        reason.status >= 400 &&
        reason.status < 500
      )
        setPendingResume(null);
      setError(errorText(reason));
    } finally {
      if (mounted.current && epoch === generation.current) setBusy(false);
    }
  }

  async function retryResponse() {
    if (!snapshot || busy) return;
    const epoch = generation.current;
    setBusy(true);
    setError("");
    try {
      adopt(await interviewApi.retry(snapshot.interview_id), epoch);
    } catch (reason) {
      if (mounted.current && epoch === generation.current) setError(errorText(reason));
    } finally {
      if (mounted.current && epoch === generation.current) setBusy(false);
    }
  }

  async function stop() {
    if (!snapshot || stopping) return;
    setStopping(true);
    setError("");
    const epoch = generation.current;
    try {
      adopt(await interviewApi.interrupt(snapshot.interview_id), epoch);
    } catch (reason) {
      setError(errorText(reason));
    } finally {
      if (mounted.current) setStopping(false);
    }
  }

  function currentReflection(): Reflection | null {
    if (!reflectionText.trim() || !reflectionAnswer || !known || !useful) {
      setError("회고 내용과 계기가 된 답변, 두 확인 항목을 입력해 주세요.");
      return null;
    }
    return {
      text: reflectionText,
      submission_id: reflectionAnswer,
      was_known: known === "yes",
      useful: useful === "yes",
    };
  }
  function addReflection() {
    if (reflectionItems.length >= 20) {
      setError("회고 항목은 20개까지 기록할 수 있습니다.");
      return;
    }
    const item = currentReflection();
    if (!item) return;
    setReflectionItems((items) => [...items, item]);
    setReflectionText("");
    setKnown("");
    setUseful("");
    setError("");
  }
  async function saveReflection(none = false) {
    if (!result || busy) return;
    let items = pendingReflection;
    if (!items) {
      const last = reflectionText.trim() ? currentReflection() : null;
      if (!none && reflectionText.trim() && !last) return;
      items = none ? [] : [...reflectionItems, ...(last ? [last] : [])];
      if (!none && !items.length) {
        setError("회고를 적거나 새 발견 없음으로 마쳐 주세요.");
        return;
      }
    }
    if (items.length > 20) {
      setError("회고 항목은 20개까지 기록할 수 있습니다. 항목을 삭제하거나 내용을 합쳐 주세요.");
      return;
    }
    const epoch = generation.current;
    setPendingReflection(items);
    setBusy(true);
    setError("");
    try {
      const value = await interviewApi.reflect(result.interview_id, items);
      if (mounted.current && epoch === generation.current) {
        setResult(value);
        setPendingReflection(null);
      }
    } catch (reason) {
      if (
        reason instanceof ApiRequestError &&
        reason.status !== null &&
        reason.status >= 400 &&
        reason.status < 500
      )
        setPendingReflection(null);
      setError(errorText(reason));
    } finally {
      if (mounted.current && epoch === generation.current) setBusy(false);
    }
  }
  async function reloadResult() {
    const current = latest.current;
    if (!current) return;
    const epoch = generation.current;
    setError("");
    try {
      const value = await interviewApi.result(current.interview_id);
      if (!mounted.current || epoch !== generation.current) return;
      setResult(value);
      setReflectionAnswer(value.submitted_answers[0]?.submission_id ?? "");
    } catch (reason) {
      if (mounted.current && epoch === generation.current) setError(errorText(reason));
    }
  }

  async function openHistory(ident: string) {
    const current = latest.current;
    if (current?.interview_id === ident) {
      setView(["completed", "interrupted"].includes(current.status) ? "result" : "interview");
      return;
    }
    if (
      busy ||
      pendingResume ||
      pendingCreate ||
      answerPending ||
      pendingReflection ||
      (current && ["ready", "generating"].includes(current.status))
    ) {
      setError("진행 중인 면접과 요청을 마친 뒤 다른 기록을 열어 주세요.");
      return;
    }
    if (
      result &&
      !result.reflection_submitted &&
      (reflectionText.trim() || reflectionItems.length)
    ) {
      setError("작성 중인 회고를 먼저 제출해 주세요.");
      return;
    }
    setError("");
    setBusy(true);
    const epoch = ++generation.current;
    try {
      const value = await interviewApi.get(ident);
      if (!mounted.current || epoch !== generation.current) return;
      latest.current = null;
      setResult(null);
      setDraft("");
      setReflectionText("");
      setReflectionItems([]);
      setKnown("");
      setUseful("");
      setHistoryMode(true);
      adopt(value, epoch);
      setView(["completed", "interrupted"].includes(value.status) ? "result" : "interview");
    } catch (reason) {
      if (mounted.current && epoch === generation.current) setError(errorText(reason));
    } finally {
      if (mounted.current && epoch === generation.current) setBusy(false);
    }
  }

  async function removeHistory(ident: string) {
    if (busy) return;
    const current = latest.current;
    if (
      pendingResume ||
      pendingCreate ||
      answerPending ||
      pendingReflection ||
      (current && ["ready", "generating"].includes(current.status))
    ) {
      setError("진행 중인 면접과 요청을 마친 뒤 기록을 삭제해 주세요.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await interviewApi.delete(ident);
      if (!mounted.current) return;
      setHistory((records) => records.filter((record) => record.interview_id !== ident));
      setDeleteTarget(null);
      if (latest.current?.interview_id === ident) {
        ++generation.current;
        latest.current = null;
        setSnapshot(null);
        setResult(null);
        setPendingCreate(null);
        setReflectionText("");
        setReflectionItems([]);
        setSetup(false);
        setView("prepare");
      }
    } catch (reason) {
      if (mounted.current) setError(errorText(reason));
    } finally {
      if (mounted.current) setBusy(false);
    }
  }

  async function download() {
    if (!snapshot) return;
    try {
      const data = await interviewApi.export(snapshot.interview_id);
      const url = URL.createObjectURL(
        new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
      );
      const link = document.createElement("a");
      link.href = url;
      link.download = `interview-${snapshot.interview_id}.json`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 0);
    } catch (reason) {
      setError(errorText(reason));
    }
  }
  function nextInterview() {
    if (busy || pendingReflection) return;
    ++generation.current;
    setIndex((value) => value + 1);
    setSetup(true);
    setPre("");
    setView("prepare");
    latest.current = null;
    setSnapshot(null);
    setResult(null);
    setPendingCreate(null);
    setError("");
  }

  const historyPanel = (
    <section className="runtime-history" aria-label="면접 기록 목록">
      <h2>이전 면접 기록</h2>
      <p className="muted">이 기기의 서버에 저장한 면접을 다시 열 수 있습니다.</p>
      {historyError && <p role="alert">{historyError}</p>}
      <button disabled={busy} onClick={() => setHistoryReload((value) => value + 1)}>
        기록 목록 새로고침
      </button>
      {!history.length && !historyError && <p>저장된 면접 기록이 없습니다.</p>}
      <ul>
        {history.map((record) => (
          <li key={record.interview_id}>
            <span>
              {record.company ?? "회사 미기재"} · {record.title ?? "직무명 미기재"} ·{" "}
              {new Date(record.created_at).toLocaleString("ko-KR")} ·{" "}
              {record.status === "generating"
                ? "응답 생성 중"
                : record.status === "ready"
                  ? "진행 중"
                  : record.status === "interrupted"
                    ? "중단"
                    : "완료"}
            </span>
            <button disabled={busy} onClick={() => void openHistory(record.interview_id)}>
              기록 열기
            </button>
            <button
              disabled={busy || !["completed", "interrupted"].includes(record.status)}
              onClick={() => setDeleteTarget(record.interview_id)}
            >
              기록 삭제
            </button>
            {deleteTarget === record.interview_id && (
              <div role="group" aria-label="기록 삭제 확인">
                <p>이 면접의 지원 자료·답변·회고를 영구 삭제합니다. 되돌릴 수 없습니다.</p>
                <button disabled={busy} onClick={() => void removeHistory(record.interview_id)}>
                  영구 삭제
                </button>
                <button disabled={busy} onClick={() => setDeleteTarget(null)}>
                  삭제 취소
                </button>
              </div>
            )}
          </li>
        ))}
      </ul>
    </section>
  );

  return (
    <div className="interview-app">
      <aside className="workspace-sidebar">
        <a className="workspace-brand" href="#workspace-content" aria-label="FDE 면접 작업 영역">
          <span className="workspace-mark" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
          <span>
            <strong>
              fde<span>lab</span>
            </strong>
            <small>INTERVIEW WORKSPACE</small>
          </span>
        </a>
        <p className="workspace-caption">WORKSPACE</p>
        <nav aria-label="화면 이동">
          {Object.entries(views).map(([id, name]) => (
            <button
              key={id}
              aria-current={view === id ? "page" : undefined}
              onClick={() => {
                if (id === "experiment") setExperimentOpened(true);
                setView(id as View);
              }}
            >
              {name}
            </button>
          ))}
        </nav>
        <p className="workspace-local">로컬 면접 연습실</p>
      </aside>
      <div className="workspace-main" id="workspace-content" tabIndex={-1}>
        <header className="workspace-topbar">
          <span>
            Workspace <span aria-hidden="true">/</span> <strong>{views[view]}</strong>
          </span>
          <span className="workspace-mode">면접 연습</span>
        </header>

        {restoreId && (
          <button
            disabled={busy}
            onClick={() => {
              setBusy(true);
              void reconnect();
            }}
          >
            면접 연결 다시 확인
          </button>
        )}
        {error && (
          <p className="runtime-error" role="alert">
            {error}
          </p>
        )}
        {view === "prepare" && !setup && historyPanel}
        <Preparation active={view === "prepare" && !setup} onStart={configure} />
        {view === "prepare" && setup && (
          <main className="runtime-setup panel">
            <p className="eyebrow">
              {index + 1} / {queue.length} · {selected?.company} · {selected?.title}
            </p>
            <h1>면접 시작 전</h1>
            {resumeMetadata.resumeName && <p>기준 이력서 · {resumeMetadata.resumeName}</p>}
            <details>
              <summary>이 JD에 고정할 이력서 원문</summary>
              <textarea
                aria-label="이번 면접의 이력서 원문"
                value={materials}
                disabled={!!pendingCreate || !!resumeMetadata.resumeHash}
                onChange={(e) => setMaterials(e.target.value)}
              />
            </details>
            <p>
              면접을 시작하면 이 JD의 이력서 원문·진행 설정·사전 인식이 Baseline으로 고정됩니다.
              최대 15분 동안 진행합니다.
            </p>
            <label>
              모델 이름
              <input
                aria-label="모델 이름"
                list="interview-models"
                value={model}
                disabled={!!pendingCreate}
                onChange={(event) => setModel(event.target.value)}
              />
            </label>
            <datalist id="interview-models">
              {models.map((name) => (
                <option key={name} value={name} />
              ))}
            </datalist>
            {modelError && <p role="status">{modelError}</p>}
            <label>
              면접 전 생각해 둔 질문
              <textarea
                aria-label="면접 전 생각해 둔 질문"
                placeholder="이미 걱정하는 질문이나 설명이 약하다고 느끼는 부분을 3개까지 적어 주세요. 없으면 비워도 됩니다."
                value={pre}
                disabled={!!pendingCreate}
                onChange={(event) => setPre(event.target.value)}
              />
            </label>
            <details>
              <summary>진행 설정</summary>
              <label>
                참고 자료 수용량
                <select
                  aria-label="참고 자료 수용량"
                  value={numCtx}
                  disabled={!!pendingCreate}
                  onChange={(event) => setNumCtx(Number(event.target.value))}
                >
                  <option value={16384}>16K 토큰</option>
                  <option value={32768}>32K 토큰 · 기본</option>
                  <option value={65536}>64K 토큰 · 긴 자료</option>
                </select>
              </label>
              <p className="muted">
                수용량을 늘리면 더 긴 자료와 대화를 참고할 수 있지만 메모리 사용과 대기 시간이
                늘어날 수 있습니다.
              </p>
              <label>
                정규 질문 상한
                <select
                  value={regular}
                  disabled={!!pendingCreate}
                  onChange={(event) => setRegular(Number(event.target.value))}
                >
                  {[1, 2, 3].map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
              </label>
              <label>
                주제별 후속 질문 상한
                <select
                  value={followups}
                  disabled={!!pendingCreate}
                  onChange={(event) => setFollowups(Number(event.target.value))}
                >
                  {[0, 1, 2].map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
              </label>
              <label>
                질문 초점
                <select
                  value={focus}
                  disabled={!!pendingCreate}
                  onChange={(e) => setFocus(e.target.value as PracticeFocus)}
                >
                  {practiceFocuses.map((item: { id: string; label: string }) => (
                    <option key={item.id} value={item.id}>
                      {item.label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                감독관 성향
                <select
                  value={supervisorStyle}
                  disabled={!!pendingCreate}
                  onChange={(e) => setSupervisorStyle(e.target.value as SupervisorStyle)}
                >
                  {Object.entries(supervisorStyles).map(([id, label]) => (
                    <option key={id} value={id}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                이전 답변 문맥
                <select
                  value={contextPolicy}
                  disabled={!!pendingCreate}
                  onChange={(e) => setContextPolicy(e.target.value as ContextPolicy)}
                >
                  <option value="source_refs_v1">원문 참조로 중복 축소</option>
                  <option value="full">전체 문맥</option>
                </select>
              </label>
              <label>
                추가 면접 스타일
                <textarea
                  value={style}
                  disabled={!!pendingCreate}
                  onChange={(event) => setStyle(event.target.value)}
                />
              </label>
            </details>
            <button
              className="primary"
              disabled={busy || !model.trim() || !materials.trim()}
              onClick={() => void start()}
            >
              {busy ? "시작 확인 중…" : pendingCreate ? "시작 요청 다시 확인" : "면접 시작"}
            </button>
            <button disabled={busy || !!pendingCreate} onClick={() => setSetup(false)}>
              JD와 지원 자료 다시 선택
            </button>
          </main>
        )}
        {view === "interview" && (
          <main className="runtime-interview">
            <section className="panel question-card">
              <p className="eyebrow">{snapshot?.persona.role ?? "면접 준비"}</p>
              {!snapshot && (
                <>
                  <h1>준비 화면에서 면접을 시작해 주세요.</h1>
                  <button onClick={() => setView("prepare")}>준비로 이동</button>
                </>
              )}
              {snapshot && (
                <>
                  <p>
                    정규 질문 {snapshot.regular_question_count} · {snapshot.profile_version}
                  </p>
                  {snapshot.status === "generating" ? (
                    <p role="status">
                      면접관이 내용을 살펴보고 있습니다… {waitingSeconds}초 경과. 모델 로딩이나
                      일시적인 연결 오류로 지연될 수 있습니다.
                    </p>
                  ) : snapshot.current_question ? (
                    <h1>{snapshot.current_question.text}</h1>
                  ) : (
                    <h1>
                      {snapshot.status === "interrupted"
                        ? "중단한 면접 기록"
                        : snapshot.last_error?.code === "context_limit"
                          ? "참고 자료 수용량을 확인해 주세요"
                          : snapshot.last_error?.retryable
                            ? "면접 응답을 다시 받을 수 있습니다"
                            : "면접을 마쳤습니다"}
                    </h1>
                  )}
                  {lastContact && (
                    <p className="muted" role="status">
                      {pollOffline ? "서버 연결을 다시 확인하고 있습니다. " : "서버 연결 확인 · "}
                      {new Date(lastContact).toLocaleTimeString("ko-KR")}
                      {pollOffline && " 마지막 성공. 입력과 전송한 답변은 보존됩니다."}
                    </p>
                  )}
                  <label>
                    면접 답변
                    <textarea
                      aria-label="면접 답변"
                      value={draft}
                      disabled={
                        busy ||
                        snapshot.status !== "ready" ||
                        answerPending ||
                        !!snapshot.last_error?.retryable
                      }
                      onChange={(event) => setDraft(event.target.value)}
                    />
                  </label>
                  <label>
                    입력 방식
                    <select
                      value={inputMode}
                      disabled={busy || answerPending}
                      onChange={(event) => setInputMode(event.target.value as Answer["input_mode"])}
                    >
                      <option value="manual">직접 입력</option>
                      <option value="external_transcription">외부 전사 앱에서 입력</option>
                    </select>
                  </label>
                  <div className="runtime-actions">
                    <button
                      className="primary"
                      disabled={
                        busy ||
                        !draft.trim() ||
                        snapshot.status !== "ready" ||
                        !!snapshot.last_error?.retryable
                      }
                      onClick={() => void send()}
                    >
                      {answerPending ? "전송 결과 다시 확인" : "답변 전송"}
                    </button>
                    <button
                      disabled={stopping || ["completed", "interrupted"].includes(snapshot.status)}
                      onClick={() => void stop()}
                    >
                      면접 중단
                    </button>
                  </div>
                  {snapshot.last_error && <p role="alert">{snapshot.last_error.message}</p>}
                  {snapshot.status === "ready" &&
                    snapshot.last_error?.retryable &&
                    snapshot.last_error.code !== "context_limit" && (
                      <button disabled={busy} onClick={() => void retryResponse()}>
                        응답 다시 받기
                      </button>
                    )}
                  {["completed", "interrupted"].includes(snapshot.status) && (
                    <button onClick={() => setView("result")}>기록과 회고 보기</button>
                  )}
                </>
              )}
            </section>
            <aside className="panel evidence-card">
              {snapshot && (
                <>
                  <SessionBaseline key={snapshot.interview_id} snapshot={snapshot} />
                  <InterviewClock snapshot={snapshot} />
                </>
              )}
              <h2>대화 기록</h2>
              <div role="log">
                {snapshot?.submitted_answers.map((answer) => (
                  <article key={answer.submission_id}>
                    <h3>
                      {snapshot.questions.find((q) => q.question_id === answer.question_id)?.text}
                    </h3>
                    <p className="verbatim">{answer.text}</p>
                  </article>
                ))}
              </div>
            </aside>
          </main>
        )}
        {view === "result" && (
          <main className="runtime-result panel">
            {historyPanel}
            <button
              type="button"
              aria-expanded={archiveOpen}
              aria-controls="practice-archive"
              onClick={() => setArchiveOpen(!archiveOpen)}
            >
              로컬 연습 기록·검증 보기
            </button>
            <div id="practice-archive">{archiveOpen && <PracticeArchive />}</div>
            {!result ? (
              <>
                <h1>면접을 마치면 기록과 회고를 볼 수 있습니다.</h1>
                {snapshot && ["completed", "interrupted"].includes(snapshot.status) && (
                  <button onClick={() => void reloadResult()}>결과 다시 불러오기</button>
                )}
                <button onClick={() => setView("interview")}>면접으로 이동</button>
              </>
            ) : (
              <>
                <h1>
                  {result.outcome === "interrupted" ? "중단한 면접 기록" : "면접 기록과 회고"}
                </h1>
                {!result.reflection_submitted && (
                  <p>면접관의 해석을 보기 전에, 대화에서 떠오른 생각을 자신의 말로 남겨 주세요.</p>
                )}
                {draft && snapshot?.interview_id === result.interview_id && (
                  <details>
                    <summary>미제출 답변 초안</summary>
                    <p className="verbatim">{draft}</p>
                  </details>
                )}
                {snapshot && (
                  <SessionBaseline
                    key={snapshot.interview_id}
                    snapshot={snapshot}
                    result={result}
                  />
                )}
                {!result.reflection_submitted && (
                  <section>
                    <h2>면접 전 기록</h2>
                    {result.pre_reflections.length ? (
                      <ol>
                        {result.pre_reflections.map((text, i) => (
                          <li key={i}>{text}</li>
                        ))}
                      </ol>
                    ) : (
                      <p>사전 기록 없음</p>
                    )}
                  </section>
                )}
                {!result.reflection_submitted ? (
                  <section>
                    <h2>사후 회고</h2>
                    <label>
                      새로 떠오른 질문이나 설명할 내용
                      <textarea
                        aria-label="새로 떠오른 질문이나 설명할 내용"
                        value={reflectionText}
                        disabled={busy || !!pendingReflection}
                        onChange={(event) => setReflectionText(event.target.value)}
                      />
                    </label>
                    <label>
                      계기가 된 답변
                      <select
                        aria-label="계기가 된 답변"
                        value={reflectionAnswer}
                        disabled={busy || !!pendingReflection}
                        onChange={(event) => setReflectionAnswer(event.target.value)}
                      >
                        {result.submitted_answers.map((answer) => (
                          <option key={answer.submission_id} value={answer.submission_id}>
                            {answer.text.slice(0, 80)}
                          </option>
                        ))}
                      </select>
                    </label>
                    <label>
                      면접 전부터 알고 있었나요?
                      <select
                        aria-label="면접 전부터 알고 있었나요?"
                        value={known}
                        disabled={busy || !!pendingReflection}
                        onChange={(event) => setKnown(event.target.value)}
                      >
                        <option value="">선택해 주세요</option>
                        <option value="yes">예</option>
                        <option value="no">아니요</option>
                      </select>
                    </label>
                    <label>
                      다음 준비에 도움이 되나요?
                      <select
                        aria-label="다음 준비에 도움이 되나요?"
                        value={useful}
                        disabled={busy || !!pendingReflection}
                        onChange={(event) => setUseful(event.target.value)}
                      >
                        <option value="">선택해 주세요</option>
                        <option value="yes">예</option>
                        <option value="no">아니요</option>
                      </select>
                    </label>
                    {reflectionItems.length > 0 && (
                      <p>위에서부터 세 항목이 Top 3에 표시됩니다. 제출 전에 순서를 정하세요.</p>
                    )}
                    <ol>
                      {reflectionItems.map((item, i) => (
                        <li key={i}>
                          {item.text}{" "}
                          {i > 0 && (
                            <button
                              disabled={busy || !!pendingReflection}
                              aria-label={`회고 항목 ${i + 1}순위 올리기`}
                              onClick={() =>
                                setReflectionItems((items) => {
                                  const next = [...items];
                                  [next[i - 1], next[i]] = [next[i], next[i - 1]];
                                  return next;
                                })
                              }
                            >
                              위로
                            </button>
                          )}
                          <button
                            aria-label={`회고 항목 ${i + 1} 삭제`}
                            disabled={busy || !!pendingReflection}
                            onClick={() =>
                              setReflectionItems((items) =>
                                items.filter((_, target) => target !== i),
                              )
                            }
                          >
                            삭제
                          </button>
                        </li>
                      ))}
                    </ol>
                    <div className="runtime-actions">
                      <button
                        disabled={busy || !!pendingReflection || reflectionItems.length >= 20}
                        onClick={addReflection}
                      >
                        회고 항목 추가
                      </button>
                      <button
                        className="primary"
                        disabled={busy}
                        onClick={() => void saveReflection()}
                      >
                        회고 제출
                      </button>
                      <button
                        disabled={busy || !!pendingReflection || !!reflectionItems.length}
                        onClick={() => void saveReflection(true)}
                      >
                        새 발견 없음으로 마치기
                      </button>
                    </div>
                  </section>
                ) : (
                  <>
                    <PracticeComparison key={`comparison-${result.interview_id}`} result={result} />
                    <SupervisorFeedback
                      key={result.interview_id}
                      result={result}
                      onChange={setResult}
                    />
                    <section aria-label="근거 기반 연습 피드백">
                      <h2>다음 연습에 연결하기</h2>
                      <p>실제 답변과 내가 남긴 회고를 함께 보며 연습할 내용을 선택하세요.</p>
                      {result.practice_feedback?.map((item, i) => (
                        <article key={i}>
                          <a href={`#answer-${item.submission_id}`}>원래 질문과 답변 보기</a>
                          <blockquote className="verbatim">{item.observed_quote}</blockquote>
                          <p>내 회고 · {item.reflection}</p>
                          <p>모델의 해석 · {item.observation}</p>
                          <p>미확인 · {item.unknowns}</p>
                          <p>다음 연습 · {item.next_action}</p>
                        </article>
                      ))}
                      {!result.practice_feedback?.length && (
                        <p>새 발견이 없어 별도 연습 항목을 만들지 않았습니다.</p>
                      )}
                    </section>
                  </>
                )}
                <ConversationTimeline result={result} />
                <div className="runtime-actions">
                  {result.outcome === "interrupted" && !result.reflection_submitted && (
                    <button disabled={busy} onClick={() => void resumeInterview()}>
                      {pendingResume ? "이어하기 다시 확인" : "이 면접 이어하기"}
                    </button>
                  )}
                  <button onClick={() => void download()}>면접 기록 내려받기</button>
                  {!historyMode && index + 1 < queue.length && (
                    <button
                      disabled={!result.reflection_submitted}
                      className="primary"
                      onClick={nextInterview}
                    >
                      다음 JD 면접
                    </button>
                  )}
                </div>
              </>
            )}
          </main>
        )}
        {view === "log" && (
          <main className="runtime-result panel">
            <h1>상호작용과 검증 기록</h1>
            <p>면접의 흐름과 이전 연습 기록을 유형·근거·미해결 사항으로 찾습니다.</p>
            {!snapshot && <p>서버 면접은 아래 목록에서 연 뒤 기록 메뉴로 돌아오세요.</p>}
            <WorkspaceLog
              key={snapshot?.interview_id ?? "local"}
              snapshot={snapshot}
              result={result}
            />
            {historyPanel}
          </main>
        )}
        {experimentOpened && <Experiment active={view === "experiment"} />}
        <footer className="runtime-footer">
          연습용 가상 면접관 · 면접 기록은 이 기기의 서버에 저장됩니다. 필요한 기록은 내려받고
          삭제할 수 있습니다.
        </footer>
      </div>
    </div>
  );
}

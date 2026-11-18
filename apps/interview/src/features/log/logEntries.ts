import type { Entry, PracticeRecord } from "../archive/types";
import { evidenceFacts } from "../../practice/data.js";
import type { Result, Snapshot } from "../interview/types";
export interface LogEntry {
  id: string;
  kind: "interview" | "discovery" | "verification" | "request";
  title: string;
  type: string;
  at?: string;
  context?: string;
  status?: string;
  body?: string;
  evidence?: string;
  criterion?: string;
  reason?: string;
  unknowns?: string;
  unresolved?: string;
  nextAction?: string;
  source?: string;
  historical?: boolean;
}
export function legacyLog(record: PracticeRecord | null): LogEntry[] {
  const convert = (entry: Entry, context: string): LogEntry => ({
    ...entry,
    kind: ["discovery", "candidate-resolved", "no-discovery"].includes(entry.type)
      ? "discovery"
      : ["verification", "issue", "check"].includes(entry.type)
        ? "verification"
        : "interview",
    title: entry.text,
    at:
      Number.isFinite(new Date(entry.at).getTime()) && entry.at > 0
        ? new Date(entry.at).toISOString()
        : undefined,
    context,
    reason: entry.rationale,
  });
  const sessions = record ? [...record.archives, ...(record.session ? [record.session] : [])] : [];
  return [
    ...evidenceFacts.map((f) => ({
      id: "history-" + f.id,
      kind: "verification" as const,
      type: "verification",
      title: f.title,
      at: f.date,
      body: f.summary,
      status: f.status,
      source: f.source,
      historical: true,
    })),
    ...(record?.manualEvents ?? []).map((e) => convert(e, "검증 기록")),
    ...sessions.flatMap((session, i) => {
      const context = session.backendId ?? session.frozenBaseline?.id ?? "수동 면접 " + (i + 1);
      return [
        ...session.events.map((e) => ({ ...convert(e, context), id: context + ":" + e.id })),
        ...(session.unsubmittedDraft
          ? [
              {
                id: context + ":draft",
                kind: "interview" as const,
                type: "draft",
                title: "이전 면접의 미제출 초안",
                body: session.unsubmittedDraft,
                context,
                source: "실제 답변에 포함되지 않음",
                at: session.finishedAt ? new Date(session.finishedAt).toISOString() : undefined,
              },
            ]
          : []),
      ];
    }),
  ].sort((a, b) => (Date.parse(a.at ?? "") || 0) - (Date.parse(b.at ?? "") || 0));
}
export function interviewLog(snapshot: Snapshot | null, result: Result | null): LogEntry[] {
  const value = result ?? snapshot;
  if (!value) return [];
  const entries: LogEntry[] = [];
  for (const q of value.questions) {
    const answer = value.submitted_answers.find((a) => a.question_id === q.question_id);
    entries.push({
      id: q.question_id,
      kind: "interview",
      type: q.kind === "regular" ? "question" : "followup",
      title: q.text,
      criterion: q.intent,
      context: q.question_id,
      source: value.interview_id,
    });
    if (!answer) continue;
    entries.push({
      id: answer.submission_id,
      kind: "interview",
      type: "answer",
      title: "답변 원문",
      body: answer.text,
      at: answer.received_at,
      context: q.question_id,
      source: answer.submission_id,
    });
    if (!result?.reflection_submitted) continue;
    const decision = result.decisions.find(
      (d) => d.submission_id === answer.submission_id && d.question_id === q.question_id,
    );
    if (decision)
      entries.push({
        id: q.question_id + ":decision",
        kind: "interview",
        type: "decision",
        title: decision.observation,
        evidence: decision.observed_quote,
        reason: decision.reason,
        unknowns: decision.unknowns,
        status: decision.action,
        context: q.question_id,
      });
  }
  if (result?.reflection_submitted)
    entries.push(
      ...result.reflections.map((item, i) => ({
        id: "reflection-" + i,
        kind: "discovery" as const,
        type: "discovery",
        title: item.text,
        context: item.submission_id,
        status:
          (item.was_known ? "알고 있던 영역" : "새로 발견") +
          " · " +
          (item.useful ? "유용함" : "유용성 보류"),
        evidence: result.submitted_answers.find((a) => a.submission_id === item.submission_id)
          ?.text,
      })),
    );
  if (snapshot?.last_error)
    entries.push({
      id: "current-error",
      kind: "verification",
      type: "issue",
      title: snapshot.last_error.message,
      status: snapshot.last_error.code ?? "오류",
      unresolved: snapshot.last_error.retryable
        ? "동일 요청으로 다시 확인할 수 있습니다."
        : "현재 오류를 확인해 주세요.",
      source: "현재 서버 상태",
    });
  return entries;
}
function object(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}
export function requestLog(raw: unknown): LogEntry[] {
  const data = object(raw);
  const calls = [
    ...(Array.isArray(data.model_calls) ? data.model_calls : []),
    ...(Array.isArray(data.feedback_calls) ? data.feedback_calls : []),
  ];
  return calls.map((value, i) => {
    const c = object(value),
      request = object(c.request),
      response = object(c.response);
    const execution = object(c.execution ?? response.execution),
      metrics = object(response.metrics);
    const count = (key: string) =>
      typeof metrics[key] === "number" ? String(metrics[key]) : "미측정";
    return {
      id: typeof request.request_id === "string" ? request.request_id : String(i),
      kind: "request",
      type: "모델 호출",
      title: "호출 " + (i + 1),
      at: typeof c.finished_at === "string" ? c.finished_at : undefined,
      context: typeof request.request_id === "string" ? request.request_id : "요청 ID 미기록",
      status:
        c.outcome === "returned"
          ? "공급자 응답 반환"
          : c.outcome === "error"
            ? "호출 실패"
            : c.outcome === "cancelled"
              ? "중단"
              : "상태 미기록",
      body: "입력 " + count("prompt_eval_count") + " / 출력 " + count("eval_count") + " 토큰",
      unresolved: typeof c.error_type === "string" ? c.error_type : undefined,
      source: typeof execution.provider === "string" ? execution.provider : "공급자 미기록",
    };
  });
}

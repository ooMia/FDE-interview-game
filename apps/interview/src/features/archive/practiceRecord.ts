import { validatePracticeRecord } from "../../practice/legacy-record.js";
import { recoverPendingRequests, exportableState } from "../../practice/transfer-record.js";
import { savedRuntime } from "../interview/runtimeDraft";
import { createSession } from "../../practice/engine.js";
import { sourceProfile } from "../../practice/data.js";
import type { PracticeRecord, Session } from "./types";
import type { DraftParts } from "./draftTransfer";

export const PRACTICE_KEY = "fde-interview-lab-v1";
export function readPracticeRecord() {
  let raw: string | null = null;
  try {
    raw = localStorage.getItem(PRACTICE_KEY);
    return { raw, record: raw === null ? null : validatePracticeRecord(raw), error: "" };
  } catch {
    return {
      raw,
      record: null,
      error: "기존 연습 기록을 읽지 못했습니다. 원본을 보관한 뒤 정상 기록을 가져오세요.",
    };
  }
}
export function importedPracticeRecord(raw: string): PracticeRecord {
  const record = validatePracticeRecord(raw);
  const pending = recoverPendingRequests(record, record.baseline.jdId);
  const clean = exportableState(record);
  return {
    ...clean,
    resumeText: "",
    resumeVerified: false,
    backend: { ...pending, focus: record.backend?.focus },
  };
}
export function writePracticeRecord(record: PracticeRecord, previous: string | null) {
  if (localStorage.getItem(PRACTICE_KEY) !== previous)
    throw new Error("다른 탭에서 기록을 변경했습니다. 최신 기록을 다시 열어 주세요.");
  const raw = JSON.stringify(record);
  validatePracticeRecord(raw);
  localStorage.setItem(PRACTICE_KEY, raw);
  return raw;
}
export function practiceDraft(
  record: PracticeRecord,
  session: Session | null,
  materials: string,
): DraftParts {
  const current = session === record.session;
  const baseline = session?.frozenBaseline ?? (current ? record.baseline : null);
  const id = baseline?.jdId;
  if (!id || !baseline) throw new Error("이 기록에서 고정한 JD를 확인할 수 없습니다.");
  const pending = current
    ? recoverPendingRequests(record, id)
    : { pendingCreate: null, pendingAnswer: null };
  const resumeRequired = !session?.backendId && baseline.locked;
  if (resumeRequired && !materials.trim())
    throw new Error("고정한 이력서 원문을 다시 연결해 주세요.");
  const profile = baseline.profile;
  const config = session?.settings ?? record.practice;
  const summary = record.backend?.catalog?.find((x) => x.profile_id === id) ?? {
    profile_id: id,
    profile_version: profile?.jdVersion ?? session?.profileVersion ?? "",
    company: profile?.company ?? (id === sourceProfile.jdId ? sourceProfile.company : null),
    title: profile?.role ?? (id === sourceProfile.jdId ? sourceProfile.role : null),
    persona_role: profile?.persona?.role ?? "",
  };
  const create = pending.pendingCreate;
  return {
    preparation: { selected: [id], materials },
    runtime: {
      view: session?.backendId ? "result" : "prepare",
      queue: [summary],
      index: 0,
      materials,
      setup: !session && baseline.locked,
      model: create?.config.model ?? record.backend?.runtime?.primary_model ?? "",
      pre: baseline.areas.join("\n"),
      regular: config?.maxRegular ?? 3,
      followups: config?.maxFollowups ?? 2,
      supervisorStyle: config?.supervisorStyle ?? "balanced",
      focus: session?.practiceFocus ?? record.backend?.focus ?? "balanced",
      contextPolicy: config?.contextPolicy ?? "source_refs_v1",
      resumeName: baseline.resume?.name ?? "",
      resumeHash: baseline.resumeHash,
      style: "",
      draft: current ? record.draft : (session?.unsubmittedDraft ?? ""),
      inputMode: "manual",
      sessionId: session?.backendId ?? null,
      pendingAnswer: pending.pendingAnswer,
      pendingCreate: create ? { ...create, materials_text: materials } : null,
      pendingResume: null,
      reflectionText: "",
      reflectionAnswer: "",
      known: "",
      useful: "",
      reflectionItems: [],
      pendingReflection: null,
      historyMode: !!session?.backendId,
    },
  };
}
export async function matchingResume(file: File, hash: string) {
  if (!file.size || file.size > 1048576)
    throw new Error("1 MB 이하의 UTF-8 이력서 파일을 선택해 주세요.");
  const bytes = await file.arrayBuffer();
  const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)), (n) =>
    n.toString(16).padStart(2, "0"),
  ).join("");
  if (digest !== hash) throw new Error("고정한 이력서 파일과 다릅니다.");
  const text = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  if (!text.trim()) throw new Error("이력서 원문이 비어 있습니다.");
  return text;
}

export async function newManualRecord(parts: DraftParts): Promise<PracticeRecord> {
  const draft = savedRuntime(parts.runtime);
  const selected = draft?.queue[draft.index];
  if (!draft || !selected || !draft.materials.trim())
    throw new Error("준비 화면에서 JD와 지원 자료를 선택하고 면접 설정을 연 뒤 돌아와 주세요.");
  if (!draft.pre.trim())
    throw new Error("면접 설정에 사전 인식 또는 ‘현재 떠오르는 준비 부족 없음’을 기록해 주세요.");
  const bytes = new TextEncoder().encode(draft.materials);
  const resumeHash =
    draft.resumeHash ||
    Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)), (n) =>
      n.toString(16).padStart(2, "0"),
    ).join("");
  const baseline = {
    id: "BL-" + crypto.randomUUID(),
    jdId: selected.profile_id,
    locked: true,
    lockedAt: Date.now(),
    areas: [...draft.pre.split("\n"), "", "", ""].slice(0, 3),
    resumeHash,
    resume: { name: draft.resumeName || "준비 화면의 지원 자료", size: bytes.byteLength },
    profile: {
      company: selected.company || "회사 미기재",
      role: selected.title || "직무 미기재",
      jdVersion: selected.profile_version,
      jdId: selected.profile_id,
      jdRequirements: [],
      jdUrl: null,
    },
  };
  return {
    schema: 1,
    baseline,
    session: {
      ...createSession(),
      frozenBaseline: structuredClone(baseline),
      settings: {
        maxRegular: draft.regular,
        maxFollowups: draft.followups,
        supervisorStyle: draft.supervisorStyle ?? "balanced",
        contextPolicy: draft.contextPolicy ?? "source_refs_v1",
        durationSeconds: 900,
      },
      practiceFocus: draft.focus ?? "balanced",
    },
    archives: [],
    manualEvents: [],
    checks: {},
    gapOrder: [],
    draft: "",
    resumeText: "",
    resumeVerified: false,
  };
}

import type { ProfileSummary } from "../preparation/types";
import type {
  Answer,
  Create,
  Reflection,
  SupervisorStyle,
  PracticeFocus,
  ContextPolicy,
} from "./types";

export type View = "prepare" | "interview" | "result" | "log" | "experiment";
export interface RuntimeDraft {
  numCtx?: number;
  focus?: PracticeFocus;
  supervisorStyle?: SupervisorStyle;
  contextPolicy?: ContextPolicy;
  resumeHash?: string;
  resumeName?: string;
  view: View;
  queue: ProfileSummary[];
  index: number;
  materials: string;
  setup: boolean;
  model: string;
  pre: string;
  regular: number;
  followups: number;
  style: string;
  draft: string;
  inputMode: Answer["input_mode"];
  sessionId: string | null;
  pendingCreate: Create | null;
  pendingAnswer: Answer | null;
  pendingResume: { id: string; requestId: string } | null;
  reflectionText: string;
  reflectionAnswer: string;
  known: string;
  useful: string;
  reflectionItems: Reflection[];
  pendingReflection: Reflection[] | null;
  historyMode: boolean;
}
export function savedRuntime(raw: unknown): RuntimeDraft | null {
  if (!raw || typeof raw !== "object") return null;
  const r = raw as RuntimeDraft;
  if (r.numCtx !== undefined && ![16384, 32768, 65536].includes(r.numCtx)) return null;
  if (
    (r.focus !== undefined && !["balanced", "verification", "ownership"].includes(r.focus)) ||
    (r.supervisorStyle !== undefined &&
      !["balanced", "challenger", "coach"].includes(r.supervisorStyle)) ||
    (r.contextPolicy !== undefined && !["full", "source_refs_v1"].includes(r.contextPolicy)) ||
    (r.resumeHash !== undefined && !/^[a-f0-9]{64}$/i.test(r.resumeHash)) ||
    (r.resumeName !== undefined && typeof r.resumeName !== "string")
  )
    return null;
  const strings = [
    r.materials,
    r.model,
    r.pre,
    r.style,
    r.draft,
    r.reflectionText,
    r.reflectionAnswer,
    r.known,
    r.useful,
  ];
  if (
    !strings.every((v) => typeof v === "string") ||
    !["prepare", "interview", "result", "log", "experiment"].includes(r.view) ||
    !["manual", "external_transcription"].includes(r.inputMode)
  )
    return null;
  if (
    !Array.isArray(r.queue) ||
    !r.queue.every(
      (p) =>
        p &&
        typeof p.profile_id === "string" &&
        typeof p.profile_version === "string" &&
        typeof p.persona_role === "string",
    ) ||
    !Number.isInteger(r.index) ||
    r.index < 0 ||
    (r.queue.length && r.index >= r.queue.length)
  )
    return null;
  if (
    typeof r.setup !== "boolean" ||
    typeof r.historyMode !== "boolean" ||
    ![1, 2, 3].includes(r.regular) ||
    ![0, 1, 2].includes(r.followups) ||
    !(r.sessionId === null || typeof r.sessionId === "string")
  )
    return null;
  const reflections = (v: unknown): boolean =>
    Array.isArray(v) &&
    v.length <= 20 &&
    v.every(
      (i) =>
        i &&
        typeof i.text === "string" &&
        typeof i.submission_id === "string" &&
        typeof i.was_known === "boolean" &&
        typeof i.useful === "boolean",
    );
  if (
    !reflections(r.reflectionItems) ||
    !(r.pendingReflection === null || reflections(r.pendingReflection))
  )
    return null;
  if (
    r.pendingAnswer &&
    (typeof r.pendingAnswer.submission_id !== "string" ||
      typeof r.pendingAnswer.question_id !== "string" ||
      typeof r.pendingAnswer.text !== "string" ||
      !["manual", "external_transcription"].includes(r.pendingAnswer.input_mode))
  )
    return null;
  if (
    r.pendingResume &&
    (typeof r.pendingResume.id !== "string" || typeof r.pendingResume.requestId !== "string")
  )
    return null;
  if (
    r.pendingCreate &&
    (typeof r.pendingCreate.creation_id !== "string" ||
      typeof r.pendingCreate.profile_id !== "string" ||
      typeof r.pendingCreate.materials_text !== "string" ||
      !r.pendingCreate.config ||
      typeof r.pendingCreate.config.model !== "string" ||
      typeof r.pendingCreate.config.system_prompt !== "string" ||
      !Array.isArray(r.pendingCreate.pre_reflections) ||
      !r.pendingCreate.pre_reflections.every((t) => typeof t === "string") ||
      ![1, 2, 3].includes(r.pendingCreate.max_regular) ||
      ![0, 1, 2].includes(r.pendingCreate.max_followups))
  )
    return null;
  return r;
}

import { validatePracticeConfig } from "./practice-config.js";
export function exportableState(state) {
  const value = structuredClone(state);
  delete value.resumeText;
  if (value.backend) {
    if (value.backend.pendingCreate) delete value.backend.pendingCreate.materials_text;
    value.backend.authorized = false;
    value.backend.status = "disconnected";
    value.backend.operation = null;
  }
  return value;
}
export function recoverPendingRequests(incoming, profileId) {
  const b = incoming.backend || {};
  const validId = (x) => typeof x === "string" && x.trim() && x.length <= 200;
  const out = { pendingCreate: null, pendingAnswer: null };
  if (b.pendingCreate) {
    const c = b.pendingCreate;
    if (c.context_policy !== undefined && !["full", "source_refs_v1"].includes(c.context_policy))
      throw Error("시작 요청의 문맥 정책을 확인해 주세요.");
    if (typeof c.config?.system_prompt === "string" && c.config.system_prompt.length > 4000)
      throw Error("시작 요청의 질문 방식 설정을 확인해 주세요.");
    if (
      c.config?.options?.temperature !== undefined &&
      (!Number.isFinite(c.config.options.temperature) ||
        c.config.options.temperature < 0 ||
        c.config.options.temperature > 2)
    )
      throw Error("시작 요청의 생성 설정을 확인해 주세요.");
    if (!validId(c.creation_id) || c.profile_id !== profileId || !validId(c.config?.model))
      throw Error("가져온 시작 요청 ID 또는 프로필을 확인해 주세요.");
    const settings = validatePracticeConfig({
      maxRegular: c.max_regular ?? 3,
      maxFollowups: c.max_followups ?? 2,
      supervisorStyle: c.supervisor_style ?? "balanced",
    });
    if (
      c.duration_seconds !== undefined &&
      (!Number.isInteger(c.duration_seconds) || c.duration_seconds < 60 || c.duration_seconds > 900)
    )
      throw Error("시작 요청의 면접 시간을 확인해 주세요.");
    out.pendingCreate = {
      creation_id: c.creation_id,
      profile_id: profileId,
      config: {
        model: c.config.model,
        ...(typeof c.config.system_prompt === "string"
          ? { system_prompt: c.config.system_prompt.slice(0, 4000) }
          : {}),
        options: {
          num_ctx: 32768,
          num_predict: 2048,
          ...(typeof c.config.options?.temperature === "number"
            ? { temperature: c.config.options.temperature }
            : {}),
        },
        think: false,
        expose_thinking: false,
      },
      context_policy: c.context_policy === "source_refs_v1" ? "source_refs_v1" : "full",
      max_regular: settings.maxRegular,
      max_followups: settings.maxFollowups,
      supervisor_style: settings.supervisorStyle,
      duration_seconds: c.duration_seconds ?? 900,
      pre_reflections: incoming.baseline.areas.filter(Boolean),
    };
  }
  if (b.pendingAnswer) {
    const a = b.pendingAnswer;
    if (
      !validId(a.submission_id) ||
      !validId(a.question_id) ||
      typeof a.text !== "string" ||
      !a.text.trim() ||
      a.text.length > 12000 ||
      a.input_mode !== "manual" ||
      incoming.session?.mode !== "server" ||
      !incoming.session.events.some((e) => e.type === "question" && e.questionId === a.question_id)
    )
      throw Error("가져온 답변의 전송 ID와 질문 연결을 확인해 주세요.");
    out.pendingAnswer = {
      submission_id: a.submission_id,
      question_id: a.question_id,
      text: a.text,
      input_mode: "manual",
    };
  }
  return out;
}

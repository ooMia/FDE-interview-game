import { sourceProfile as defaultProfile } from "./data.js";
import { validateBaseline, validateSessionMetadata } from "./practice-state.js";
import { validatePracticeConfig } from "./practice-config.js";
export function validatePracticeRecord(raw) {
  const v = JSON.parse(raw);
  if (!v || v.schema !== 1) throw Error("기록 형식을 확인해 주세요.");
  validateBaseline(v.baseline, defaultProfile);
  if (v.practice) v.practice = validatePracticeConfig(v.practice);
  if (
    !Array.isArray(v.manualEvents) ||
    v.manualEvents.length > 2000 ||
    !v.manualEvents.every((e) => typeof e.text === "string" && Number.isFinite(e.at)) ||
    !Array.isArray(v.archives) ||
    v.archives.length > 100 ||
    !Array.isArray(v.gapOrder) ||
    typeof v.checks !== "object" ||
    !v.checks
  )
    throw Error("검증 기록 형식이 올바르지 않습니다.");
  const validSession = (s) => {
    if (!s) return;
    validateSessionMetadata(s, defaultProfile);
    if (s.status === "active" && s.finishedAt !== null)
      throw Error("진행 중인 면접의 종료 시간은 비어 있어야 합니다.");
    if (
      s.status === "finished" &&
      (!Number.isFinite(s.finishedAt) ||
        s.finishedAt < s.startedAt ||
        s.finishedAt > s.startedAt + 900000)
    )
      throw Error("면접 종료 시간이 15분 범위를 벗어났습니다.");
    if (
      !Number.isFinite(s.startedAt) ||
      !["active", "finished"].includes(s.status) ||
      !Number.isInteger(s.questionIndex) ||
      s.questionIndex < 0 ||
      s.questionIndex > 2 ||
      !Array.isArray(s.followups) ||
      s.followups.length !== 3 ||
      !s.followups.every((n) => Number.isInteger(n) && n >= 0 && n <= 2) ||
      !s.currentQuestion ||
      typeof s.currentQuestion.id !== "string" ||
      typeof s.currentQuestion.area !== "string" ||
      typeof s.currentQuestion.criterion !== "string" ||
      typeof s.currentQuestion.text !== "string" ||
      !["initial", "followup"].includes(s.currentQuestion.kind) ||
      typeof s.currentQuestion.answered !== "boolean"
    )
      throw Error("면접 상태를 읽을 수 없습니다.");
    for (const key of ["events", "answers", "candidates", "gaps"])
      if (!Array.isArray(s[key]) || s[key].length > 2000)
        throw Error("면접 기록이 올바르지 않습니다.");
    const text = (x, n = 20000) => typeof x === "string" && x.length <= n;
    const identified = (x) => x && text(x.id, 200);
    if (!s.events.every((e) => e && Number.isFinite(e.at) && text(e.text)))
      throw Error("타임라인 기록이 올바르지 않습니다.");
    if (!s.answers.every((a) => identified(a) && text(a.text, 12000) && text(a.questionId, 200)))
      throw Error("답변 기록이 올바르지 않습니다.");
    if (
      !s.candidates.every(
        (c) =>
          identified(c) &&
          text(c.evidence, 12000) &&
          text(c.title, 4000) &&
          text(c.area, 1000) &&
          text(c.criterion, 4000) &&
          ["candidate", "confirmed", "resolved"].includes(c.status),
      )
    )
      throw Error("발견 후보의 근거를 읽을 수 없습니다.");
    if (
      !s.gaps.every(
        (g) =>
          identified(g) &&
          text(g.title, 4000) &&
          text(g.evidence, 12000) &&
          text(g.area, 1000) &&
          text(g.criterion, 4000) &&
          text(g.verification, 1000),
      )
    )
      throw Error("준비 과제의 근거를 읽을 수 없습니다.");
    if (s.status === "finished" && !Number.isFinite(s.finishedAt))
      throw Error("면접 종료 시간이 올바르지 않습니다.");
  };
  validSession(v.session);
  v.archives.forEach(validSession);
  return {
    ...v,
    resumeText: typeof v.resumeText === "string" ? v.resumeText : "",
    draft: typeof v.draft === "string" ? v.draft : "",
  };
}

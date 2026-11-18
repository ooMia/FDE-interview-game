/** Versioned Baseline metadata. Resume contents are never copied into archives. */
const string = (x, n = 4000) => typeof x === "string" && x.length <= n;
export function validProfile(value) {
  if (
    !value ||
    !string(value.jdId, 200) ||
    !/^[-a-zA-Z0-9_]+$/.test(value.jdId) ||
    !string(value.company, 500) ||
    !string(value.role, 1000) ||
    !Array.isArray(value.jdRequirements) ||
    value.jdRequirements.length > 1000 ||
    !value.jdRequirements.every((x) => string(x))
  )
    throw Error("저장된 JD 정보를 확인해 주세요.");
  const url = value.jdUrl === null ? null : new URL(value.jdUrl);
  if (url && (url.protocol !== "https:" || url.username || url.password))
    throw Error("JD 출처 주소를 확인해 주세요.");
  if (value.persona) {
    for (const field of ["role", "objective"])
      if (!string(value.persona[field])) throw Error("가상 면접관 정보를 확인해 주세요.");
    for (const field of ["tone", "questioning_style", "priority_competency_ids"])
      if (!Array.isArray(value.persona[field]) || !value.persona[field].every((x) => string(x)))
        throw Error("가상 면접관 정보를 확인해 주세요.");
  }
  return structuredClone(value);
}
export function profileForState(state, fallback) {
  const p = state.baseline.profile ? validProfile(state.baseline.profile) : fallback;
  return {
    ...p,
    resumeHash: state.baseline.resumeHash,
    resumeName: state.baseline.resume?.name || fallback.resumeName,
    resumeBytes: state.baseline.resume?.size ?? fallback.resumeBytes,
  };
}
export function validateBaseline(b, fallback) {
  if (
    !b ||
    !string(b.jdId, 200) ||
    !/^[-a-zA-Z0-9_]+$/.test(b.jdId) ||
    !/^([a-f0-9]{64})$/.test(b.resumeHash) ||
    typeof b.locked !== "boolean" ||
    !Array.isArray(b.areas) ||
    b.areas.length !== 3 ||
    !b.areas.every((x) => string(x))
  )
    throw Error("Baseline 식별자 또는 기록 형식이 맞지 않습니다.");
  if (b.profile) {
    const p = validProfile(b.profile);
    if (p.jdId !== b.jdId) throw Error("고정한 JD의 식별자가 다릅니다.");
  } else if (b.jdId !== fallback.jdId) throw Error("이전 기록의 JD 정보를 찾지 못했습니다.");
  if (
    b.resume &&
    (!string(b.resume.name, 500) ||
      !Number.isSafeInteger(b.resume.size) ||
      b.resume.size < 1 ||
      b.resume.size > 1048576)
  )
    throw Error("이력서 파일 정보를 확인해 주세요.");
  return b;
}
export function beginNewBaseline(state) {
  if (
    state.session?.status === "active" ||
    state.backend?.pendingCreate ||
    state.backend?.pendingAnswer
  )
    throw Error("진행 중이거나 전송 결과가 불확실한 면접을 먼저 확인해 주세요.");
  if (state.session) {
    state.archives.push({
      ...structuredClone(state.session),
      frozenBaseline: structuredClone(state.session.frozenBaseline || state.baseline),
      unsubmittedDraft: state.draft,
    });
  }
  state.session = null;
  state.draft = "";
  state.gapOrder = [];
  state.noDiscovery = false;
  state.checks.comparison = false;
  state.baseline = {
    ...state.baseline,
    id: "BL-" + crypto.randomUUID(),
    locked: false,
    lockedAt: null,
    areas: ["", "", ""],
  };
  return state;
}
export function validateSessionMetadata(s, fallback) {
  if (!s) return;
  if (s.settings != null) {
    const c = s.settings;
    if (
      !Number.isInteger(c.maxRegular) ||
      c.maxRegular < 1 ||
      c.maxRegular > 3 ||
      !Number.isInteger(c.maxFollowups) ||
      c.maxFollowups < 0 ||
      c.maxFollowups > 2 ||
      !["balanced", "coach", "challenger"].includes(c.supervisorStyle) ||
      !Number.isInteger(c.durationSeconds) ||
      c.durationSeconds < 60 ||
      c.durationSeconds > 900 ||
      !["full", "source_refs_v1"].includes(c.contextPolicy)
    )
      throw Error("저장된 면접 설정을 확인해 주세요.");
    if (
      s.questionIndex >= c.maxRegular ||
      s.answers?.length > c.maxRegular * (1 + c.maxFollowups) ||
      s.followups?.some((n) => n > c.maxFollowups)
    )
      throw Error("면접 기록이 고정한 질문 상한을 넘었습니다.");
  }
  if (s.profile) validProfile(s.profile);
  if (s.frozenBaseline) validateBaseline(s.frozenBaseline, fallback);
  if (s.profile && s.frozenBaseline && s.profile.jdId !== s.frozenBaseline.jdId)
    throw Error("보관한 면접의 JD와 기준 자료가 다릅니다.");
  if (
    s.practiceFocus != null &&
    !["balanced", "verification", "ownership"].includes(s.practiceFocus)
  )
    throw Error("저장된 질문 초점을 확인해 주세요.");
}

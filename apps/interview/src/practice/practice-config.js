/** Small, validated display/config projections; the BE remains the catalog authority. */
const object = (value) => value !== null && typeof value === "object" && !Array.isArray(value);
const text = (value, max = 12000) =>
  typeof value === "string" && value.length <= max && value.trim().length > 0;
const id = (value) => text(value, 200) && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(value);
const version = (value) => text(value, 100) && /^\d+\.\d+\.\d+$/.test(value);
const styles = new Set(["balanced", "coach", "challenger"]);
function invalid(message = "연습 설정 또는 JD 자료 형식을 확인해 주세요.") {
  throw new Error(message);
}
function string(value, max = 12000) {
  if (!text(value, max)) invalid();
  return value;
}
function stringList(value, { min = 1, max = 100, length = 12000 } = {}) {
  if (!Array.isArray(value) || value.length < min || value.length > max) invalid();
  return value.map((x) => string(x, length));
}
function optionalLabel(value) {
  if (value !== null && !text(value, 2000)) invalid();
  return value;
}
function safeUrl(value) {
  if (value === null) return null;
  if (!text(value, 4000) || value.trim() !== value || value.includes("\\"))
    invalid("JD 원문 주소는 올바른 HTTPS 주소여야 합니다.");
  let url;
  try {
    url = new URL(value);
  } catch {
    invalid("JD 원문 주소를 확인해 주세요.");
  }
  if (url.protocol !== "https:" || url.username || url.password)
    invalid("JD 원문 주소는 인증 정보 없는 HTTPS 주소여야 합니다.");
  return url.href;
}
function isoDate(value) {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) invalid();
  const date = new Date(value + "T00:00:00Z");
  if (!Number.isFinite(date.getTime()) || date.toISOString().slice(0, 10) !== value) invalid();
  return value;
}

export function practiceDefaults() {
  return { maxRegular: 3, maxFollowups: 2, supervisorStyle: "balanced" };
}
export function validatePracticeConfig(value) {
  if (
    !object(value) ||
    !Number.isInteger(value.maxRegular) ||
    value.maxRegular < 1 ||
    value.maxRegular > 3 ||
    !Number.isInteger(value.maxFollowups) ||
    value.maxFollowups < 0 ||
    value.maxFollowups > 2 ||
    !styles.has(value.supervisorStyle)
  )
    invalid("초기 질문은 1~3개, 질문별 후속은 0~2회이며 감독관 성향을 선택해야 합니다.");
  return {
    maxRegular: value.maxRegular,
    maxFollowups: value.maxFollowups,
    supervisorStyle: value.supervisorStyle,
  };
}
export function normalizeProfileSummary(raw) {
  if (
    !object(raw) ||
    !id(raw.profile_id) ||
    !version(raw.profile_version) ||
    !text(raw.persona_role, 2000)
  )
    invalid("JD 목록의 식별자와 면접관 정보를 확인하지 못했습니다.");
  return {
    profile_id: raw.profile_id,
    profile_version: raw.profile_version,
    company: optionalLabel(raw.company),
    title: optionalLabel(raw.title),
    persona_role: raw.persona_role,
  };
}
export function normalizeProfileList(raw) {
  if (!Array.isArray(raw) || raw.length > 500) invalid("JD 목록을 읽을 수 없습니다.");
  const profiles = raw.map(normalizeProfileSummary);
  if (new Set(profiles.map((p) => p.profile_id)).size !== profiles.length)
    invalid("JD 목록에 중복 식별자가 있습니다.");
  return profiles;
}
export function normalizeProfileDetail(raw) {
  if (
    !object(raw) ||
    !id(raw.profile_id) ||
    !version(raw.profile_version) ||
    !object(raw.source) ||
    !["web_listing", "pasted_text"].includes(raw.source.origin) ||
    !object(raw.job) ||
    !Array.isArray(raw.evidence) ||
    !raw.evidence.length ||
    raw.evidence.length > 100
  )
    invalid("선택한 JD 자료를 확인하지 못했습니다.");
  const evidence = raw.evidence.map((e) => {
    if (
      !object(e) ||
      !/^E\d{2}$/.test(e.id) ||
      !["context", "responsibility", "required", "preferred"].includes(e.kind) ||
      !text(e.statement, 20000)
    )
      invalid();
    return { id: e.id, kind: e.kind, statement: e.statement };
  });
  const evidenceIds = new Set(evidence.map((e) => e.id));
  if (evidenceIds.size !== evidence.length) invalid();
  const p = raw.persona;
  if (!object(p) || !id(p.persona_id) || p.fictional !== true || !object(p.reactions))
    invalid("JD의 연습용 가상 면접관을 확인하지 못했습니다.");
  const refs = stringList(p.evidence_refs, { length: 100 });
  if (refs.some((ref) => !evidenceIds.has(ref)) || new Set(refs).size !== refs.length) invalid();
  const priorities = stringList(p.priority_competency_ids, { length: 200 });
  if (priorities.some((value) => !id(value)) || new Set(priorities).size !== priorities.length)
    invalid();
  const persona = {
    persona_id: p.persona_id,
    fictional: true,
    role: string(p.role, 2000),
    objective: string(p.objective),
    tone: stringList(p.tone),
    questioning_style: stringList(p.questioning_style, { min: 2 }),
    priority_competency_ids: priorities,
    reactions: {
      interest: string(p.reactions.interest),
      doubt: string(p.reactions.doubt),
      concern: string(p.reactions.concern),
    },
    clarification_style: string(p.clarification_style),
    evidence_refs: refs,
  };
  const company = optionalLabel(raw.job.company),
    role = optionalLabel(raw.job.title),
    requirements = evidence.filter((e) => e.kind !== "context");
  return {
    jdId: raw.profile_id,
    jdVersion: raw.profile_version,
    company: company ?? "회사 미기재",
    role: role ?? "직무 미기재",
    jdUrl: safeUrl(raw.source.url),
    jdObserved: isoDate(raw.source.accessed_on),
    jdRequirements: (requirements.length ? requirements : evidence).map((e) => e.statement),
    persona,
  };
}

import test from "node:test";
import assert from "node:assert/strict";
import {
  practiceDefaults,
  validatePracticeConfig,
  normalizeProfileSummary,
  normalizeProfileList,
  normalizeProfileDetail,
} from "../../src/practice/practice-config.js";

const persona = () => ({
  persona_id: "synthetic-lead",
  fictional: true,
  role: "합성 FDE 리드",
  objective: "구체적인 수행과 판단을 확인합니다.",
  tone: ["차분하게 묻습니다."],
  questioning_style: ["판단 이유를 묻습니다.", "실제 수행과 가정을 구분합니다."],
  priority_competency_ids: ["implementation"],
  reactions: {
    interest: "구체적인 근거에 관심",
    doubt: "모호함을 확인",
    concern: "검증되지 않은 일반화를 확인",
  },
  clarification_style: "불명확한 표현의 뜻을 확인합니다.",
  evidence_refs: ["E01"],
});
function detail() {
  return {
    profile_id: "wanted-synthetic",
    profile_version: "1.0.0",
    source: {
      origin: "web_listing",
      url: "https://example.com/jd/1",
      accessed_on: "2026-11-07",
      discovery_url: "https://example.com/search",
      notes: ["raw note not retained"],
    },
    job: { company: "합성 회사", title: "Forward Deployed Engineer" },
    evidence: [
      { id: "E01", kind: "required", statement: "실제 문제를 구현하고 검증한 경험" },
      { id: "E02", kind: "context", statement: "원문 맥락" },
    ],
    persona: persona(),
    raw_response: "private field",
  };
}
function summary(id = "wanted-synthetic") {
  return {
    profile_id: id,
    profile_version: "1.0.0",
    company: "합성 회사",
    title: "FDE",
    persona_role: "합성 리드",
    raw_response: "drop",
  };
}

test("practice defaults are independent and validated counts are strict integers within the existing server limits", () => {
  const a = practiceDefaults(),
    b = practiceDefaults();
  a.maxRegular = 1;
  assert.equal(b.maxRegular, 3);
  assert.deepEqual(
    validatePracticeConfig({
      maxRegular: 1,
      maxFollowups: 0,
      supervisorStyle: "coach",
      raw: "drop",
    }),
    { maxRegular: 1, maxFollowups: 0, supervisorStyle: "coach" },
  );
  for (const change of [
    { maxRegular: 0 },
    { maxRegular: 4 },
    { maxRegular: 1.5 },
    { maxRegular: "2" },
    { maxRegular: true },
    { maxFollowups: -1 },
    { maxFollowups: 3 },
    { maxFollowups: "0" },
    { supervisorStyle: "hiring-judge" },
  ])
    assert.throws(() => validatePracticeConfig({ ...b, ...change }));
});

test("profile catalog preserves every validated entry and rejects duplicate or malformed identities", () => {
  const list = normalizeProfileList([summary("wanted-first"), summary("wanted-reference")]);
  assert.equal(list.length, 2);
  assert.equal(list[1].profile_id, "wanted-reference");
  assert.ok(!JSON.stringify(list).includes("drop"));
  assert.equal(normalizeProfileSummary({ ...summary(), company: null, title: null }).company, null);
  for (const value of [
    [summary(), summary()],
    { profiles: [summary()] },
    [summary(), { ...summary("other"), persona_role: "" }],
    [{ ...summary(), profile_id: "../escape" }],
  ])
    assert.throws(() => normalizeProfileList(value));
});

test("profile details expose only display metadata and that JD own fictional persona", () => {
  const raw = detail(),
    p = normalizeProfileDetail(raw);
  assert.deepEqual(Object.keys(p), [
    "jdId",
    "jdVersion",
    "company",
    "role",
    "jdUrl",
    "jdObserved",
    "jdRequirements",
    "persona",
  ]);
  assert.equal(p.jdId, "wanted-synthetic");
  assert.equal(p.jdUrl, "https://example.com/jd/1");
  assert.deepEqual(p.jdRequirements, ["실제 문제를 구현하고 검증한 경험"]);
  assert.equal(p.persona.role, "합성 FDE 리드");
  assert.notEqual(p.persona, raw.persona);
  assert.notEqual(p.persona.tone, raw.persona.tone);
  assert.ok(!JSON.stringify(p).includes("raw note"));
  assert.ok(!JSON.stringify(p).includes("private field"));
});

test("profile details reject unsafe links, invalid dates and falsely factual personas", () => {
  for (const change of [
    (r) => (r.source.url = "javascript:alert(1)"),
    (r) => (r.source.url = "http://example.com/jd"),
    (r) => (r.source.url = "https://user:secret@example.com/jd"),
    (r) => (r.source.accessed_on = "2026-02-30"),
    (r) => (r.persona.fictional = false),
    (r) => (r.persona.evidence_refs = ["E99"]),
    (r) => (r.evidence = []),
    (r) => (r.persona.tone = [""]),
  ]) {
    const raw = detail();
    change(raw);
    assert.throws(() => normalizeProfileDetail(raw));
  }
});

test("pasted JD without a source URL remains explicit and nullable job labels are not invented", () => {
  const raw = detail();
  raw.source = { ...raw.source, origin: "pasted_text", url: null };
  raw.job = { company: null, title: null };
  const p = normalizeProfileDetail(raw);
  assert.equal(p.jdUrl, null);
  assert.equal(p.company, "회사 미기재");
  assert.equal(p.role, "직무 미기재");
});

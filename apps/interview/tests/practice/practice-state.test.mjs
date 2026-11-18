import test from "node:test";
import assert from "node:assert/strict";
import {
  beginNewBaseline,
  validateBaseline,
  profileForState,
} from "../../src/practice/practice-state.js";
import { sourceProfile } from "../../src/practice/data.js";
const baseline = () => ({
  locked: true,
  jdId: sourceProfile.jdId,
  resumeHash: sourceProfile.resumeHash,
  areas: ["a", "", ""],
});
test("legacy baseline keeps approved resume while a new selected profile is validated independently", () => {
  assert.equal(validateBaseline(baseline(), sourceProfile).jdId, sourceProfile.jdId);
  const b = baseline();
  b.profile = {
    jdId: "other",
    company: "다른 회사",
    role: "FDE",
    jdUrl: "https://example.com/jd",
    jdRequirements: ["요구"],
  };
  b.jdId = "other";
  assert.equal(profileForState({ baseline: b }, sourceProfile).company, "다른 회사");
  assert.equal(validateBaseline(b, sourceProfile), b);
  b.profile.jdUrl = "javascript:alert(1)";
  assert.throws(() => validateBaseline(b, sourceProfile));
});
test("new baseline preserves previous metadata, answers and draft without copying private resume", () => {
  const s = {
    baseline: baseline(),
    session: { status: "finished", answers: [{ text: "확정 답변" }] },
    resumeText: "private resume",
    backend: {},
    archives: [],
    draft: "미제출",
    gapOrder: ["x"],
    checks: { comparison: true },
  };
  beginNewBaseline(s);
  assert.equal(s.archives[0].frozenBaseline.jdId, sourceProfile.jdId);
  assert.equal(s.archives[0].unsubmittedDraft, "미제출");
  assert.ok(!JSON.stringify(s.archives).includes("private resume"));
  assert.equal(s.session, null);
  assert.equal(s.baseline.locked, false);
  assert.equal(s.checks.comparison, false);
});
test("uncertain or active sessions cannot be replaced by new baselines", () => {
  for (const v of [
    { session: { status: "active" }, backend: {} },
    { backend: { pendingCreate: {} } },
    { backend: { pendingAnswer: {} } },
  ])
    assert.throws(() => beginNewBaseline(v));
});
import { validateSessionMetadata } from "../../src/practice/practice-state.js";
test("import rejects unbounded session settings and broken persona metadata before rendering", () => {
  const valid = {
    settings: {
      maxRegular: 1,
      maxFollowups: 0,
      supervisorStyle: "coach",
      durationSeconds: 900,
      contextPolicy: "source_refs_v1",
    },
    questionIndex: 0,
    answers: [],
    followups: [0, 0, 0],
  };
  validateSessionMetadata(valid, sourceProfile);
  for (const edit of [
    (s) => (s.settings.maxRegular = 1e9),
    (s) => (s.settings.supervisorStyle = "hiring"),
    (s) => (s.settings.durationSeconds = 0),
    (s) => (s.settings.contextPolicy = "unknown"),
    (s) => (s.questionIndex = 2),
    (s) =>
      (s.profile = { ...sourceProfile, persona: { role: "x", objective: "x", tone: "broken" } }),
  ]) {
    const s = structuredClone(valid);
    edit(s);
    assert.throws(() => validateSessionMetadata(s, sourceProfile));
  }
  validateSessionMetadata({ settings: null }, sourceProfile);
});

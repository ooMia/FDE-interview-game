import test from "node:test";
import assert from "node:assert/strict";
import {
  practiceFocus,
  practiceFocuses,
  interviewInstructions,
} from "../../src/practice/practice-settings.js";
test("practice emphasis changes prompt priorities while preserving quotation and uncertainty boundaries", () => {
  assert.equal(new Set(practiceFocuses.map((x) => x.id)).size, 3);
  assert.match(interviewInstructions("verification"), /실패 복구/);
  assert.match(interviewInstructions("ownership"), /고객·동료/);
  for (const f of practiceFocuses) {
    const p = interviewInstructions(f.id);
    assert.match(p, /정확한 인용/);
    assert.match(p, /실제 기업.*주장하지/);
  }
  assert.equal(practiceFocus("untrusted").id, "balanced");
});

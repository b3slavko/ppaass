
import test from "node:test";
import assert from "node:assert/strict";
import { classifyApiError, currentCheckpoint, evidenceReferences, processFacts, VIEWS } from "../src/workspace-model.mjs";

test("workspace exposes the four artifact views", () => {
  assert.deepEqual(VIEWS, ["conversation", "process", "findings", "evidence"]);
});
test("only current-version pending checkpoints are actionable", () => {
  const workflow = { state_version: 3, snapshot: { checkpoints: [
    { id: "old", status: "PENDING", bound_version: 2 },
    { id: "done", status: "ACCEPTED", bound_version: 3 },
    { id: "current", status: "PENDING", bound_version: 3 },
  ] } };
  assert.equal(currentCheckpoint(workflow).id, "current");
});
test("workflow artifacts default to explicit empty states", () => {
  assert.deepEqual(processFacts(null), []);
  assert.deepEqual(evidenceReferences(null), []);
});
test("API failures are classified without treating unknown outcomes as success", () => {
  assert.equal(classifyApiError({ status: 0 }), "unknown");
  assert.equal(classifyApiError({ status: 403 }), "denied");
  assert.equal(classifyApiError({ status: 409 }), "conflict");
  assert.equal(classifyApiError({ status: 422 }), "validation");
});

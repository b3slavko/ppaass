
export const VIEWS = ["conversation", "process", "findings", "evidence"];
export function currentCheckpoint(workflow) {
  return workflow?.snapshot?.checkpoints?.find((item) =>
    item.status === "PENDING" && item.bound_version === workflow.state_version) ?? null;
}
export function classifyApiError(error) {
  if (error?.status === 0) return "unknown";
  if (error?.status === 403 || error?.status === 404) return "denied";
  if (error?.status === 409) return "conflict";
  if (error?.status === 422) return "validation";
  return "error";
}
export function processFacts(workflow) {
  return workflow?.snapshot?.confirmed_facts ?? [];
}
export function evidenceReferences(workflow) {
  return workflow?.snapshot?.evidence_refs ?? [];
}

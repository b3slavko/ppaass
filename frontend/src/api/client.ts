
import type { components } from "./schema";

export interface LocalAnalystContext {
  analystId: string;
  projectId: string;
}
export interface WorkflowRecord {
  workflow_id: string;
  analysis_id: string;
  project_id: string;
  status: string;
  step: string;
  state_version: number;
  snapshot: {
    checkpoints?: Array<{ id: string; kind: string; status: string; bound_version: number }>;
    messages?: Array<{ role: string; content: string; decision?: string; checkpoint_id?: string }>;
    candidate_suggestions?: string[];
    confirmed_facts?: Array<{ text: string; confirmed_by?: string; checkpoint_id?: string }>;
    quality_assessment?: { provider: string; model: string; prompt_version: string; schema_version: string; findings: Array<{finding_id: string; description: string; severity: string; rationale: string; verification_status: string; disposition?: string}> };
    quality_gate?: { allowed: boolean; reason: string; blocking_rule_ids: string[]; blocking_finding_ids: string[] };
    next_action?: { action: string; rationale: string; requires_analyst: boolean };
    ai_provenance?: { provider?: string; model?: string; prompt_version?: string; schema_version?: string; trusted?: boolean };
    evidence_refs?: Array<{ source_id: string; source_version: string; location?: string; document_name?: string; checksum_sha256?: string; page_number?: number }>;
  };
}
export class ApiError extends Error {
  constructor(public status: number, message: string, public code?: string) {
    super(message); this.name = "ApiError";
  }
}
function headers(context: LocalAnalystContext): HeadersInit {
  return { "Content-Type": "application/json", "X-Analyst-ID": context.analystId,
    "X-Project-ID": context.projectId, "X-Correlation-ID": crypto.randomUUID() };
}
async function request<T>(url: string, context: LocalAnalystContext, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try { response = await fetch(url, { ...init, headers: { ...headers(context), ...init.headers } }); }
  catch { throw new ApiError(0, "The connection was interrupted. The server outcome is unknown."); }
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = payload?.error ?? payload?.detail;
    const message = typeof detail === "string" ? detail : detail?.message;
    const gateMessages: Record<string, string> = {
      INSUFFICIENT_EVIDENCE: "Required process information is missing. Review the blocking rules and clarify the process scope. This prototype cannot complete until structured mandatory facts are available.",
      MANDATORY_RULE_FAILED: "A mandatory rule failed. Review the blocking rules and correct the process information.",
      ANALYST_CONFIRMED_BLOCKER: "A confirmed quality issue blocks completion. Review the finding and resolve the issue before continuing.",
    };
    throw new ApiError(response.status,
      (message && gateMessages[message]) || message || `Request failed (${response.status}).`,
      detail?.code);
  }
  return payload as T;
}
const base = (projectId: string) => `/api/v1/projects/${encodeURIComponent(projectId)}/analyses`;
export function startAnalysis(context: LocalAnalystContext, analysisId: string) {
  return request<WorkflowRecord>(base(context.projectId), context, {
    method: "POST", body: JSON.stringify({ analysis_id: analysisId }),
  });
}
export function getAnalysis(context: LocalAnalystContext, workflowId: string) {
  return request<WorkflowRecord>(`${base(context.projectId)}/${encodeURIComponent(workflowId)}`, context);
}
export function respondToCheckpoint(context: LocalAnalystContext, workflowId: string,
  body: components["schemas"]["CheckpointResponseRequest"] & { evidence_pages?: Array<{ document_id: string; version_id: string; page_number: number }> }) {
  return request<WorkflowRecord>(`${base(context.projectId)}/${encodeURIComponent(workflowId)}/responses`,
    context, { method: "POST", body: JSON.stringify(body) });
}
export function completeAnalysis(context: LocalAnalystContext, workflowId: string,
  body: components["schemas"]["CompleteAnalysisRequest"]) {
  return request<WorkflowRecord>(`${base(context.projectId)}/${encodeURIComponent(workflowId)}/complete`,
    context, { method: "POST", body: JSON.stringify(body) });
}

export function updateProcessFact(context: LocalAnalystContext, workflowId: string, factId: string,
  body: { expected_version: number; operation_id: string; text: string }) {
  return request<WorkflowRecord>(
    `${base(context.projectId)}/${encodeURIComponent(workflowId)}/process-facts/${encodeURIComponent(factId)}`,
    context, { method: "PATCH", body: JSON.stringify(body) });
}

export function disposeFinding(context: LocalAnalystContext, workflowId: string, findingId: string, decision: "CONFIRM" | "DISMISS", body: components["schemas"]["CompleteAnalysisRequest"]) {
  return request<WorkflowRecord>(`${base(context.projectId)}/${encodeURIComponent(workflowId)}/findings/${encodeURIComponent(findingId)}/${decision}`, context, {method: "POST", body: JSON.stringify(body)});
}

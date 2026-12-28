
import type { components } from "./schema";

export interface LocalAnalystContext {
  analystId: string;
  projectId: string;
}
export type ObservationView = {
  observations: Array<{observation_id:string; revision:number; topic:string; proposed_text:string;
    proposed_status:string; evidence_state:string; disposition:string; freshness:string;
    review_state:string; review_required:boolean; investigative_eligible:boolean;
    source:{kind:string; source_id:string; version:string; offset:number|null; length:number|null};
    register_ref:{entry_id:number; revision:number}|null; pending_proposal_ids:string[];
    proposal_ids:string[]; source_context:string|null; source_verified_at_read:boolean}>;
  relations:Array<{relation_id:string; left_id:string; right_id:string; kind:string; status:string}>;
  coverage:Array<{coverage_id:string; status:string; expected_units:number; processed_units:number}>;
};
export type EvidenceTask = "AS_IS_DRAFT" | "FINDINGS_DRAFT" | "RECOMMENDATIONS_DRAFT";
export type EvidenceAction = "ANSWER" | "DEFER" | "REOPEN" | "DISCARD";
export type EvidenceCitation = {field:string; quote:string; source_id:string; version:string;
  number:number; offset:number; length:number; excerpt_id:string};
export type EvidenceItem = {key:string; label?:string|null; role?:string|null; order?:number|null;
  next_keys?:string[]; problem?:string|null; cause_hypothesis?:string|null; impact?:string|null;
  change?:string|null; expected_benefit?:string|null; tradeoff?:string|null;
  field_status:Record<string,string>; citations:EvidenceCitation[];
  uncertainties:{field:string; reason:string}[];
  activity_refs?:{id:string; revision:number}[]; finding_refs?:{id:string; revision:number}[]};
export type EvidenceDraft = {draft_id:string; revision:number; task:EvidenceTask;
  items:EvidenceItem[]; exceptions:{kind:string; field:string; question:string; excerpt_ids:string[]}[];
  disposition:"DRAFT"; semantic_verified:false};
export type EvidencePack = {task:EvidenceTask; excerpts:{excerpt_id:string; source_id:string;
  version:string; location:string; text:string; offset:number; kind:string}[];
  coverage:{selected_excerpts:number; source_units:number; omitted_units:number; unavailable_units:number};
  omitted:{occurrence_id:string; offset:number; length:number}[]; unavailable:unknown[]};
export type EvidenceManifest = {attachments:{document_id:string; version_id:string; selected:boolean;
  checksum:string; revision:number}[]; run_events?:{run_id:string; status:string; pack?:EvidencePack;
  draft?:EvidenceDraft|null; reason?:string|null}[];
  import_events?:{draft_id:string; artifacts:{key:string; kind:string; id:string; revision:number}[]}[];
  review_events?:{draft_id:string; exception_index:number|null; action:EvidenceAction; reason:string}[]};
export type EvidenceFreshness = {state_version:number; drafts:Record<string,string>; artifacts:Record<string,string>};
export interface WorkflowRecord {
  workflow_id: string;
  analysis_id: string;
  project_id: string;
  status: string;
  step: string;
  state_version: number;
  snapshot: {
    evidence_first?: EvidenceManifest;
    register_summary?: string;
    observation_view?: ObservationView;
    as_is?: TrialActivity[];
    business_findings?: BusinessFinding[];
    recommendations?: Recommendation[];
    artifact_history?: Array<({kind:"BUSINESS_FINDING"} & BusinessFinding) |
      ({kind:"RECOMMENDATION"} & Recommendation)>;
    turns?: TrialTurn[];
    memory_events?: MemoryEvent[];
    checkpoints?: Array<{ id: string; kind: string; status: string; bound_version: number }>;
    messages?: Array<{ role: string; content: string; decision?: string; checkpoint_id?: string }>;
    candidate_suggestions?: string[];
    confirmed_facts?: Array<{ text: string; confirmed_by?: string; checkpoint_id?: string }>;
    scope?: Partial<Record<ScopeField,ScopeItem>>;
    quality_assessment?: QualityAssessment;
    quality_assessments?: QualityAssessment[];
    quality_blockers?: QualityFinding[];
    quality_error?: {code:string; diagnostic?:string|null};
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
      CURRENT_ASSESSMENT_REQUIRED: "Uruchom aktualną ocenę jakości przed zamknięciem analizy.",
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

export type ScopeField = components["schemas"]["ScopeRequest"]["field"];
export type ScopeItem = {text:string; revision:number; status:string};
export type QualityFinding = {
  finding_id:string; description:string; severity:string; rationale:string;
  verification_status:string; disposition?:string; reason?:string; next_action?:string|null;
  artifact_ref?:{kind:string; id:string; revision:number};
};
export type QualityAssessment = {
  assessment_id:string; assessed_state_version?:number; provider:string; model:string;
  context_coverage?:{included_artifacts:number; omitted_artifacts:number};
  prompt_version:string; schema_version:string; findings:QualityFinding[];
  rule_outcomes?:Array<{rule_id:string; status:string; rationale:string}>;
};
export type QualityDecision = components["schemas"]["QualityDecisionRequest"]["decision"];
export type TrialActivity = {id:string; revision:number; label:string; status:string};
export type TrialSource = components["schemas"]["TrialSource"];
export type CatalogueDocument = components["schemas"]["CatalogueDocument"];
export type FindingDraft = Omit<components["schemas"]["TrialFindingRequest"],
  "expected_version" | "operation_id">;
export type BusinessFinding = {
  id:string; revision:number; status:string; problem:string; activity_ids:string[];
  cause_hypothesis?:string|null; impact?:string|null;
  support_status:string; source_refs: Array<TrialSource & {link_id:string; filename?:string; version_number?:number}>;
};
export type RecommendationDraft = components["schemas"]["Recommendation"];
export type Recommendation = RecommendationDraft & {id:string; revision:number; status:string};
export type MemoryEdit = Pick<components["schemas"]["TrialMemoryRequest"], "area" | "topic" | "text" | "status">;
export type MemoryEvent = MemoryEdit & {state_version:number; entry_id?:number; proposal_id?:string;
  category?:Proposal["category"]; knowledge_policy?:{disposition:"OPERATIONAL"; actor_type:"POLICY"; epistemic_state?:string};
  human_confirmation?:{actor_type:"HUMAN"; epistemic_state:"DECLARED"}};
export type ReviewChoice = "ACCEPT" | "REVISE" | "REJECT";
export type ProposalAction = Pick<components["schemas"]["ResolveProposalRequest"], "category" | "status" | "action" | "text" | "target_id" | "target_version" | "area" | "topic" | "scope">;
export type UploadedSourceRef = {
  document_id:string; version_id:string; checksum_sha256:string; filename:string;
  version_number:number; number:number; location:string; offset:number;
};
export type SourceReview = Pick<UploadedSourceRef, "document_id" | "version_id" | "filename"> & {
  part:number; parts:number;
  coverage?:{total:number; matched:number; status:"REVIEWED"|"PARTIAL"; missing:object[]};
};

export type Proposal = {
  category?:NonNullable<ProposalAction["category"]>;
  target_id?:number; recommendation?:string;
  activity?: Pick<TrialActivity,"id"|"revision"|"label"> | null;
  area?:MemoryEdit["area"]; status?:NonNullable<ProposalAction["status"]>;
  id:string; topic:string; text:string; quote:string; conflict:boolean; impact:string;
  source?:UploadedSourceRef;
  previous: Pick<MemoryEdit,"text"|"status"> | null;
  base_version:number;
  knowledge_review_reason?:string;
  knowledge_review?:{disposition:"DEFERRED"; actor_type:"HUMAN"};
  resolution: {action:ProposalAction["action"] | "SAVE_FINDING" | "SAVE_SCOPE" | "AUTO_ADMIT" | "AUTO_LINK"; state_version:number;
    actor_type?:"POLICY"; selected_target_id?:number;
    finding_id?:string; scope_field?:ScopeField; scope_revision?:number} | null;
};
export type TrialTurn = {
  state_version?:number;
  provider?: string;
  finding_requested?: boolean;
  warnings?: string[];
  diagnostic?: string | null;
  outcome?: "pending" | "success" | "partial" | "failed";
  source_review?:SourceReview;
  observation_context?:{total:number; eligible:number; selected:number; omitted:number};
  knowledge_context?:{total:number; selected:number; omitted:number; source_revision:number};
  knowledge_source_coverage?:{total:number; matched:number; status:"REVIEWED"|"PARTIAL";
    missing:{offset:number; length:number}[]};
  proposals?: Proposal[];
  context?: {source_id: string; content: string}[];
  id: string;
  message: string;
  reply: string | null;
  error_code?: string | null;
  finished_at: string | null;
  mode: string;
  model: string;
  prompt_version: string;
  reviews: {decision: ReviewChoice; note: string}[];
};
export function trialClient(context: LocalAnalystContext) {
  const root = base(context.projectId);
  const thread = (w: WorkflowRecord) => root + "/" + w.workflow_id + "/conversation";
  const send = (w: WorkflowRecord, path: string, data: object) =>
    request<WorkflowRecord>(thread(w) + path, context, {
      method: "POST",
      body: JSON.stringify({expected_version:w.state_version, operation_id:crypto.randomUUID(), ...data}),
    });
  const artifact = (w:WorkflowRecord, path:string, data:object, method = "POST") =>
    request<WorkflowRecord>(root + "/" + encodeURIComponent(w.workflow_id) + "/artifacts" + path,
      context, {method, body:JSON.stringify({
        operation_id:crypto.randomUUID(), expected_version:w.state_version, ...data,
      })});
  const quality = (w:WorkflowRecord, path:string, data:object) =>
    request<WorkflowRecord>(root+"/"+encodeURIComponent(w.workflow_id)+"/quality"+path,context,{
      method:"POST",body:JSON.stringify({...data,expected_version:w.state_version,
        operation_id:crypto.randomUUID()}),
    });
  const evidence = (w:WorkflowRecord, path:string, data:object) =>
    request<WorkflowRecord>(root+"/"+encodeURIComponent(w.workflow_id)+"/evidence"+path,context,{
      method:"POST",body:JSON.stringify({...data,expected_version:w.state_version,
        operation_id:crypto.randomUUID()}),
    });
  const documents = `/api/v1/projects/${encodeURIComponent(context.projectId)}/documents`;
  return {
    evidenceAttach: (w:WorkflowRecord, document_id:string, version_id:string, selected:boolean) =>
      evidence(w,"/sources",{document_id,version_id,selected}),
    evidenceTask: (w:WorkflowRecord, task:EvidenceTask, query:string) => evidence(w,"/tasks",{task,query}),
    evidenceImport: (w:WorkflowRecord, draft:EvidenceDraft, keys:string[], orders:Record<string,number>) =>
      evidence(w,"/drafts/import",{draft_id:draft.draft_id,expected_revision:draft.revision,keys,orders}),
    evidenceReview: (w:WorkflowRecord,draft:EvidenceDraft,exception_index:number|null,
      action:EvidenceAction,reason:string) => evidence(w,"/review",{
        draft_id:draft.draft_id,expected_revision:draft.revision,exception_index,action,reason}),
    evidenceFreshness: (w:WorkflowRecord) => request<EvidenceFreshness>(
      root+"/"+encodeURIComponent(w.workflow_id)+"/evidence/freshness",context),
    evidenceArtifactDecision: (w:WorkflowRecord,kind:string,id:string,revision:number,
      decision:"CONFIRM"|"REJECT",reason?:string) =>
      artifact(w,"/"+encodeURIComponent(kind)+"/"+encodeURIComponent(id)+"/decision",
        {expected_revision:revision,decision,reason}),
    activities: (w:WorkflowRecord, label:string) => w.snapshot.evidence_first ?
      artifact(w,"",{kind:"AS_IS",data:{label,order:(w.snapshot.as_is?.length ?? 0)+1}}) :
      send(w, "/activities", {label}),
    catalogue: () => request<CatalogueDocument[]>(documents, context),
    reviewSource: (w:WorkflowRecord, data: Omit<components["schemas"]["SourceReviewRequest"],
      "expected_version" | "operation_id">) => send(w, "/source-reviews", data),
    uploadedSources: (workflowId: string) => request<components["schemas"]["UploadedSource"][]>(
      documents + "/uploads?" + new URLSearchParams({workflow_id:workflowId}), context),
    uploadSource: (workflowId: string, file: File) => request<components["schemas"]["UploadResult"]>(
      documents + "/uploads?" + new URLSearchParams({filename:file.name, workflow_id:workflowId}), context, {
        method:"POST", headers:{"Content-Type":"application/octet-stream"}, body:file,
      }),
    uploadedFragment: (workflowId: string, documentId: string, versionId: string, number: number) =>
      request<components["schemas"]["UploadedFragment"]>(
        `${documents}/uploads/${encodeURIComponent(documentId)}/versions/${encodeURIComponent(versionId)}/fragments/${number}?` +
          new URLSearchParams({workflow_id:workflowId}),
        context),
    page: (source:TrialSource) => request<{text:string}>(
      `${documents}/${encodeURIComponent(source.document_id)}/versions/${encodeURIComponent(source.version_id)}/pages/${source.page_number}`,
      context),
    finding: (w:WorkflowRecord, id:string, draft:FindingDraft) =>
      send(w, "/proposals/" + encodeURIComponent(id) + "/finding", draft),
    confirmFinding: (w:WorkflowRecord, item:BusinessFinding) =>
      artifact(w, "/BUSINESS_FINDING/" + encodeURIComponent(item.id) + "/decision", {
        expected_revision:item.revision, decision:"CONFIRM",
        reviewed_link_ids:item.source_refs.map(source=>source.link_id),
      }),
    editFinding: (w:WorkflowRecord, item:BusinessFinding, problem:string) =>
      artifact(w, "/BUSINESS_FINDING/" + encodeURIComponent(item.id), {
        expected_revision:item.revision,
        data:{problem,activity_ids:item.activity_ids,cause_hypothesis:item.cause_hypothesis,
              impact:item.impact},
      }, "PATCH"),
    saveRecommendation: (w:WorkflowRecord, data:RecommendationDraft, item?:Recommendation) =>
      item ? artifact(w, "/RECOMMENDATION/" + encodeURIComponent(item.id),
        {expected_revision:item.revision,data}, "PATCH")
        : artifact(w,"",{kind:"RECOMMENDATION",data}),
    confirmRecommendation: (w:WorkflowRecord, item:Recommendation) =>
      artifact(w, "/RECOMMENDATION/" + encodeURIComponent(item.id) + "/decision",
        {expected_revision:item.revision,decision:"CONFIRM"}),
    scope: (w:WorkflowRecord, field:ScopeField, text:string, revision:number) =>
      request<WorkflowRecord>(root+"/"+encodeURIComponent(w.workflow_id)+"/scope",context,{
        method:"PUT",body:JSON.stringify({field,text,expected_revision:revision,
          expected_version:w.state_version,operation_id:crypto.randomUUID()}),
      }),
    confirmScope: (w:WorkflowRecord, field:ScopeField, revision:number) =>
      artifact(w,"/SCOPE/"+field+"/decision",{expected_revision:revision,decision:"CONFIRM"}),
    assess: (w:WorkflowRecord) => quality(w, "/review", {}),
    decideQuality: (w:WorkflowRecord, findingId:string, assessmentId:string,
      decision:QualityDecision, reason:string) => quality(w,
      "/findings/"+encodeURIComponent(findingId)+"/decision",
      {assessment_id:assessmentId,decision,reason}),
    complete: (w:WorkflowRecord) => completeAnalysis(context,w.workflow_id,{
      expected_version:w.state_version,operation_id:crypto.randomUUID(),
    }),
    mode: () => request<{mode: string; configuration: string; knowledge_policy_version?:string}>(root + "/trial/mode", context),
    resolve: (w: WorkflowRecord, id: string, action: ProposalAction) =>
      send(w, "/proposals/" + encodeURIComponent(id), action),
    restore: (w: WorkflowRecord, restore_version: number, entry_id?:number) =>
      send(w, "/memory/restore", {restore_version,entry_id}),
    memory: (w: WorkflowRecord, edit: MemoryEdit) => send(w, "/memory", edit),
    message: (w: WorkflowRecord, message: string, request_finding = false) =>
      send(w, "", {message, request_finding}),
    review: (w: WorkflowRecord, id: string, decision: ReviewChoice, note: string) =>
      send(w, "/" + id + "/review", {decision, note}),
    trace: (w: WorkflowRecord) => request<components["schemas"]["TrialExport"]>(thread(w), context),
  };
}

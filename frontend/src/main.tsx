import "bootstrap/dist/css/bootstrap.min.css";
import "bootstrap-icons/font/bootstrap-icons.css";
import "./workspace-theme.scss";
import { Trial } from "./Trial";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import ReactDOM from "react-dom/client";
import { ApiError, disposeFinding, completeAnalysis, getAnalysis, respondToCheckpoint, startAnalysis, updateProcessFact, type WorkflowRecord } from "./api/client";
import { classifyApiError, currentCheckpoint, evidenceReferences, processFacts, VIEWS } from "./workspace-model.mjs";
import "./style.css";

type View = typeof VIEWS[number];
const context = { analystId: import.meta.env.VITE_ANALYST_ID || "analyst-local", projectId: import.meta.env.VITE_PROJECT_ID || "project-local" };
const labels: Record<View, string> = { conversation: "Conversation", process: "Process", findings: "Quality", evidence: "Evidence" };
function App() {
  const [view, setView] = useState<View>("conversation");
  const [workflow, setWorkflow] = useState<WorkflowRecord | null>(null);
  const [draft, setDraft] = useState("");
  const [documentId, setDocumentId] = useState("");
  const [versionId, setVersionId] = useState("");
  const [pageNumber, setPageNumber] = useState("1");
  const [analysisId, setAnalysisId] = useState(() => localStorage.getItem("ppaass-analysis-id") || crypto.randomUUID());
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<{kind: string; text: string} | null>(null);
  const [pendingOperation, setPendingOperation] = useState<string | null>(null);
  const [editingFact, setEditingFact] = useState<string | null>(null);
  const [factDraft, setFactDraft] = useState("");
  const checkpoint = useMemo(() => currentCheckpoint(workflow), [workflow]);
  const facts = processFacts(workflow);
  const evidence = evidenceReferences(workflow);
  const messages = workflow?.snapshot.messages ?? [];
  const suggestions = workflow?.snapshot.candidate_suggestions ?? [];

  const run = useCallback(async (action: () => Promise<WorkflowRecord>, unknownMessage: string) => {
    setBusy(true); setNotice(null);
    try {
      const result = await action(); setWorkflow(result); localStorage.setItem("ppaass-workflow-id", result.workflow_id); setDraft(""); setPendingOperation(null);
      setNotice({ kind: "success", text: "Analysis state updated." });
    } catch (error) {
      const kind = classifyApiError(error);
      setNotice({ kind, text: error instanceof ApiError && error.status === 0 ? unknownMessage :
        error instanceof Error ? error.message : "Unexpected error." });
    } finally { setBusy(false); }
  }, []);

  useEffect(() => {
    const id = localStorage.getItem("ppaass-workflow-id");
    if (id) void run(() => getAnalysis(context, id), "Could not reload analysis.");
  }, [run]);

  useEffect(() => {
    if (!workflow) return;
    const id = workflow.workflow_id;
    const timer = window.setInterval(() => {
      getAnalysis(context, id).then(setWorkflow).catch(() => undefined);
    }, 15000);
    return () => window.clearInterval(timer);
  }, [workflow?.workflow_id]);

  const start = () => {
    localStorage.setItem("ppaass-analysis-id", analysisId);
    void run(() => startAnalysis(context, analysisId), "Could not confirm whether the analysis was created. Reload this analysis before retrying.");
  };
  const submit = (decision: "ACCEPT" | "REJECT") => {
    if (!workflow || !checkpoint || !draft.trim()) return;
    const operationId = pendingOperation ?? crypto.randomUUID();
    setPendingOperation(operationId);
    void run(() => respondToCheckpoint(context, workflow.workflow_id, {
      expected_version: workflow.state_version, operation_id: operationId, checkpoint_id: checkpoint.id,
      response: draft.trim(), decision,
      ...(checkpoint.kind === "INITIAL_PROCESS_INPUT" && documentId && versionId ? {
        evidence_pages: [{document_id: documentId, version_id: versionId, page_number: Number(pageNumber)}],
      } : {}),
    }), "The checkpoint response may have been saved. Refresh the analysis before retrying; do not submit a new operation.");
  };
  const saveFact = (factId: string) => {
    if (!workflow || !factDraft.trim()) return;
    const operationId = pendingOperation ?? crypto.randomUUID();
    setPendingOperation(operationId);
    void run(() => updateProcessFact(context, workflow.workflow_id, factId, {
      expected_version: workflow.state_version, operation_id: operationId, text: factDraft.trim(),
    }), "The edit may have been saved. Refresh the analysis before retrying.");
    setEditingFact(null); setFactDraft("");
  };
  const complete = () => {
    if (!workflow) return;
    const operationId = pendingOperation ?? crypto.randomUUID();
    setPendingOperation(operationId);
    void run(() => completeAnalysis(context, workflow.workflow_id, {
      expected_version: workflow.state_version, operation_id: operationId,
    }), "The quality-gate outcome is unknown. Refresh the analysis before retrying.");
  };

  return <main className="shell">
    <header className="topbar"><div className="brand"><span className="brand-mark">P</span><div><strong>Process Analysis Coach</strong><small>Analyst workspace · prototype</small></div></div>
      <a href="/">Próba z coachem</a><div className="project"><span className="dot"/><span>{context.projectId}</span><span className="analyst">Analyst: {context.analystId}</span></div>
    </header>
    <div className="workspace">
      <aside className="sidebar"><div className="side-label">WORKSPACE</div>
        {VIEWS.map((item) => <button key={item} className={view === item ? "nav active" : "nav"} onClick={() => setView(item)} aria-current={view === item ? "page" : undefined}>
          <span className="nav-icon">{({conversation:"◷",process:"▤",findings:"◇",evidence:"⌕"} as Record<string,string>)[item]}</span>{labels[item]}
          {item === "findings" && workflow?.snapshot.quality_gate && <span className="nav-count">1</span>}
        </button>)}
        <div className="side-bottom"><div className="side-label">CURRENT ANALYSIS</div><div className="analysis-id">{workflow?.analysis_id ?? "Not started"}</div><button className="text-button" onClick={() => workflow ? void run(() => getAnalysis(context, workflow.workflow_id), "Refresh outcome unknown.") : start()} disabled={busy}>{workflow ? "↻ Refresh state" : "＋ Start analysis"}</button></div>
      </aside>
      <section className="content">
        <div className="page-heading"><div><div className="eyebrow">PROCESS DISCOVERY / MVP SCENARIO</div><h1>{labels[view]}</h1><p>{view === "conversation" ? "Work through the process with your AI-assisted analyst." : view === "process" ? "Structured process facts confirmed by the analyst." : view === "findings" ? "Quality signals, workflow checkpoints and decisions." : "Traceable source references attached to this analysis."}</p></div>
          {workflow && <div className="status-pill"><span className="dot"/>{workflow.status.replaceAll("_"," ")}</div>}
        </div>
        {notice && <div className={`notice ${notice.kind}`} role="status"><span>{notice.kind === "unknown" ? "Outcome unknown" : notice.kind === "conflict" ? "Version conflict" : notice.kind === "denied" ? "Access denied" : notice.kind === "validation" ? "Validation error" : notice.kind === "success" ? "Saved" : "Request error"}</span><p>{notice.text}</p>{notice.kind === "unknown" && workflow && <button className="text-button" onClick={() => void run(() => getAnalysis(context, workflow.workflow_id), "Refresh outcome unknown.")}>Refresh analysis state</button>}</div>}
        {!workflow ? <section className="welcome panel"><div className="welcome-icon">✳</div><h2>Start a process analysis</h2><p>Create a workspace for the approved single-analyst prototype scenario. Use synthetic information only.</p><label htmlFor="analysis-id">Analysis identifier</label><input id="analysis-id" value={analysisId} onChange={(e) => setAnalysisId(e.target.value)} maxLength={36}/><button className="primary" onClick={start} disabled={busy || !analysisId.trim()}>{busy ? "Starting…" : "Start analysis"}</button></section> :
          view === "conversation" ? <div className="conversation-layout"><div className="timeline panel"><div className="panel-title"><div><h2>Conversation</h2><span>Analyst and agent activity</span></div><span className="version">v{workflow.state_version}</span></div>
            {messages.length === 0 ? <div className="empty"><span>✧</span><strong>Let's understand your process</strong><p>Describe the process purpose, trigger, outcome and the people involved. The agent's suggestions are candidates—not confirmed facts.</p></div> :
              <div className="messages">{messages.map((m, i) => <article key={i} className={`message ${m.role}`}><small>{m.role === "analyst" ? "YOU" : "AGENT"} {m.decision && `· ${m.decision}`}</small><p>{m.content}</p></article>)}</div>}
            {suggestions.length > 0 && <div className="suggestions"><strong>Agent suggestions · unverified</strong>{suggestions.map((s,i)=><div key={i}>✧ {s}</div>)}</div>}
            {checkpoint ? <form className="composer" onSubmit={(e) => {e.preventDefault(); submit(checkpoint.kind === "SUGGESTION_REVIEW" ? "ACCEPT" : "ACCEPT");}}>
              <label htmlFor="reply">{checkpoint.kind === "INITIAL_PROCESS_INPUT" ? "Describe the process" : "Review the agent suggestions"}</label>
              <textarea id="reply" value={draft} onChange={(e)=>setDraft(e.target.value)} maxLength={4000} placeholder="Write your process information or review decision…" required/>
              {checkpoint.kind === "INITIAL_PROCESS_INPUT" && <fieldset><legend>Link an ingested PDF page (optional)</legend><label htmlFor="doc-id">Document ID</label><input id="doc-id" value={documentId} onChange={e=>setDocumentId(e.target.value)} required={!!versionId}/><label htmlFor="ver-id">Version ID</label><input id="ver-id" value={versionId} onChange={e=>setVersionId(e.target.value)} required={!!documentId}/><label htmlFor="page-no">Page</label><input id="page-no" type="number" min="1" step="1" value={pageNumber} onChange={e=>setPageNumber(e.target.value)} required={!!documentId}/></fieldset>}
              <div className="composer-foot"><span>{draft.length}/4000</span><div><button type="button" className="secondary" disabled={busy || !draft.trim()} onClick={()=>submit("REJECT")}>Reject / refine</button><button type="submit" className="primary" disabled={busy || !draft.trim()}>{busy ? "Saving…" : "Confirm response"}</button></div></div>
            </form> : <div className="completed-note">No pending analyst checkpoint. {workflow.status === "READY_FOR_QUALITY_REVIEW" ? <button className="primary" onClick={complete} disabled={busy}>Run quality gate</button> : workflow.status === "COMPLETED" ? "Quality gate passed." : "Refresh to check for updates."}</div>}
          </div><aside className="right-rail"><div className="panel mini-panel"><h3>Next best action</h3><strong>{workflow.snapshot.next_action?.action?.replaceAll("_"," ") ?? "—"}</strong><p>{workflow.snapshot.next_action?.rationale ?? "No next action."}</p></div><div className="panel mini-panel"><h3>Analysis progress</h3><div className="progress"><span style={{width: workflow.status === "COMPLETED" ? "100%" : workflow.status === "READY_FOR_QUALITY_REVIEW" ? "75%" : workflow.status === "AWAITING_SUGGESTION_REVIEW" ? "50%" : "20%"}}/></div><small>State version {workflow.state_version}</small></div></aside></div> :
          view === "process" ? <div className="panel"><div className="panel-title"><div><h2>Process facts</h2><span>Only analyst-confirmed information appears here</span></div><span className="version">v{workflow.state_version}</span></div>
            {facts.length ? <div className="fact-list">{facts.map((f,i)=><article className="fact" key={i}><span className="fact-index">{String(i+1).padStart(2,"0")}</span><div className="fact-body">{editingFact === f.fact_id ? <><textarea autoFocus aria-label="Edit confirmed process fact" value={factDraft} onChange={(e)=>setFactDraft(e.target.value)} maxLength={4000}/><div className="fact-actions"><button className="secondary" onClick={()=>setEditingFact(null)}>Cancel</button><button className="primary" disabled={busy || !factDraft.trim()} onClick={()=>saveFact(f.fact_id)}>Save version</button></div></> : <><p>{f.text}</p><small>Confirmed by {f.confirmed_by ?? "analyst"} · checkpoint {f.checkpoint_id}</small><button className="text-button" onClick={()=>{setEditingFact(f.fact_id);setFactDraft(f.text);}}>Edit fact</button></>}</div><span className="confirmed">CONFIRMED</span></article>)}</div> : <div className="empty"><span>▤</span><strong>No confirmed process facts yet</strong><p>Continue the conversation and explicitly confirm the process scope. Unknown details remain unknown until clarified.</p></div>}
            <div className="info-strip">This prototype captures confirmed scope as versioned workflow facts. Dedicated process-model editing and activity/role structuring are not exposed by the current API.</div>
          </div> :
          view === "findings" ? <div className="panel"><div className="panel-title"><div><h2>Quality review</h2><span>Deterministic gate state and analyst decisions</span></div></div>
            {workflow.snapshot.quality_gate ? <div className={workflow.snapshot.quality_gate.allowed ? "gate pass" : "gate blocked"}><strong>{workflow.snapshot.quality_gate.allowed ? "Gate passed" : "Gate blocked"}</strong><p>{workflow.snapshot.quality_gate.reason}</p><small>Blocking rules: {workflow.snapshot.quality_gate.blocking_rule_ids.join(", ") || "None"} · Findings: {workflow.snapshot.quality_gate.blocking_finding_ids.join(", ") || "None"}</small></div> : <div className="empty"><span>◇</span><strong>Quality gate not run</strong><p>Complete the analyst checkpoint to make the workflow eligible for deterministic quality review.</p></div>}
            {workflow.snapshot.quality_assessment && <section className="quality-section"><h3>Quality findings</h3><p>{workflow.snapshot.quality_assessment.provider} / {workflow.snapshot.quality_assessment.model} · {workflow.snapshot.quality_assessment.prompt_version} · {workflow.snapshot.quality_assessment.schema_version}</p>{workflow.snapshot.quality_assessment.findings.map(f => <article key={f.finding_id}><strong>{f.description}</strong><p>{f.severity} · {f.verification_status} · {f.disposition ?? "Pending review"}</p><p>{f.rationale}</p>{f.disposition && <p role="note">Decision saved: {f.disposition === "CONFIRM" ? "Confirmed by analyst" : "Dismissed by analyst"}. Formal rules still apply.</p>}{(["CONFIRM","DISMISS"] as const).map(decision => <button key={decision} className="secondary" aria-pressed={f.disposition === decision} disabled={busy || workflow.status !== "READY_FOR_QUALITY_REVIEW" || f.disposition === decision} onClick={() => void run(() => disposeFinding(context, workflow.workflow_id, f.finding_id, decision, {expected_version: workflow.state_version, operation_id: crypto.randomUUID()}), "Refresh before retrying.")}>{decision}</button>)}</article>)}</section>}
            <section className="quality-section"><h3>Agent suggestions</h3><span className="tag candidate">UNVERIFIED · NOT FACTS</span>
              {suggestions.length ? <ul>{suggestions.map((item,i)=><li key={i}>{item}</li>)}</ul> : <p className="muted">No agent suggestions recorded.</p>}
            </section>
            <section className="quality-section"><h3>Deterministic rule outcomes</h3>
              {workflow.snapshot.quality_gate ? <p className="muted">Blocking rules: {workflow.snapshot.quality_gate.blocking_rule_ids.join(", ") || "None reported by the workflow gate."}</p> : <p className="muted">Rule outcomes are not available until the workflow quality gate runs.</p>}
            </section>
            <section className="quality-section"><h3>Analyst-confirmed information</h3>
              {facts.length ? <ul>{facts.map((item,i)=><li key={i}>{item.text}</li>)}</ul> : <p className="muted">No confirmed facts.</p>}
            </section>
            <section className="quality-section"><h3>Unsupported / unknown</h3><p className="muted">The workspace does not infer missing process details. Unconfirmed suggestions remain candidates; unknown information must be clarified by the analyst.</p></section>
            {workflow.snapshot.ai_provenance && <div className="info-strip">Agent output is an unverified suggestion · {workflow.snapshot.ai_provenance.provider ?? "mock"} / {workflow.snapshot.ai_provenance.model ?? "offline"} · prompt {workflow.snapshot.ai_provenance.prompt_version ?? "n/a"}</div>}
            <button className="primary" disabled={busy || workflow.status !== "READY_FOR_QUALITY_REVIEW"} onClick={complete}>Run deterministic quality gate</button>
          </div> :
          <div className="panel"><div className="panel-title"><div><h2>Evidence sources</h2><span>Document, version and location provenance</span></div></div>
            {evidence.length ? evidence.map((ref,i)=><article className="evidence" key={i}><span>▧</span><div><strong>{ref.document_name ?? ref.source_id}</strong><p>Version {ref.source_version}{ref.location ? ` · ${ref.location}` : ""}</p><small>Untrusted evidence · SHA-256 {ref.checksum_sha256 ?? "not recorded"}</small></div></article>) : <div className="empty"><span>⌕</span><strong>No evidence linked</strong><p>Evidence links will appear here when the workflow or document service supplies source IDs, versions and page locations.</p></div>}
          </div>}
      </section>
    </div>
  </main>;
}
ReactDOM.createRoot(document.getElementById("root")!).render(<React.StrictMode>{location.pathname === "/legacy" ? <App /> : <Trial context={context}/>}</React.StrictMode>);

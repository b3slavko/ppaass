import { Alert, Button, Form, Modal, Nav } from "react-bootstrap";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useEffect, useMemo, useRef, useState } from "react";
import {
  ApiError, getAnalysis, startAnalysis, trialClient,
  type LocalAnalystContext, type ReviewChoice, type ScopeField, type WorkflowRecord,
} from "./api/client";
import {TrialDecisions, ProposalCard} from "./TrialDecisions";
import {KnowledgeInbox, pendingKnowledge, unresolvedKnowledge} from "./KnowledgeInbox";
import {FindingForm, FindingsPanel} from "./TrialFindings";
import {RecommendationsPanel} from "./TrialRecommendations";
import {TrialQuality} from "./TrialQuality";
import { TrialSourceUploads } from "./TrialSourceUploads";
import { EvidenceWorkspace } from "./EvidenceWorkspace";
import { SourceProposalEvidence } from "./SourceProposalEvidence";
import "./trial.css";

const decisions = { ACCEPT: "Przyjmuję", REVISE: "Do poprawy", REJECT: "Odrzucam" };
const actions = ["Co dalej?", "Podsumuj stan", "Przygotuj e-mail", "Agenda spotkania"];

const failureHints: Record<string, string> = {
  AI_NOT_CONFIGURED: "Sprawdź konfigurację LIVE i uruchom backend ponownie.",
  AI_AUTHENTICATION_FAILED: "Dostawca odrzucił uwierzytelnienie. Sprawdź klucz API na backendzie.",
  AI_RATE_LIMITED: "Sprawdź limity i saldo projektu API przed kolejną próbą.",
  AI_INVALID_PROVIDER_OUTPUT: "Nie udało się odczytać odpowiedzi PAC. Ustalenia pozostały bez zmian.",
  AI_UNKNOWN_OUTCOME: "Nie wiadomo, czy dostawca przetworzył wiadomość. Ponowienie może naliczyć koszt.",
};

const diagnosticHints: Record<string,string> = {
  INVALID_SOURCE_QUOTE: "Cytatu nie znaleziono w Twojej wiadomości.",
  EXTRACTION_FAILED: "Nie udało się wyodrębnić ustaleń. Odpowiedź PAC jest dostępna.",
  REGISTER_MISMATCH: "Odwołania PAC są niezgodne z bieżącym rejestrem.",
  INVALID_ACTIVITY_TARGET: "PAC nie wskazał dostępnego kroku AS-IS. Wybierz krok ręcznie.",
  INVALID_TARGET: "PAC wskazał niedostępny wpis lub niewłaściwy obszar.",
  DUPLICATE_TOPIC: "Temat powtórzył się w tej samej odpowiedzi.",
  PROVIDER_TIMEOUT: "Upłynął limit oczekiwania na odpowiedź dostawcy.",
  PROVIDER_TRANSPORT_FAILURE: "Połączenie z dostawcą zostało przerwane.",
  SOURCE_CONTEXT_OMITTED: "Część kontekstu analizy pominięto z powodu limitu.",
  SOURCE_CARD_LIMIT: "Osiągnięto limit czterech kart. Sprawdź również treść źródła.",
  INVALID_SOURCE_PROPOSAL: "Pominięto kartę o nieprawidłowym formacie.",
  KNOWLEDGE_SOURCE_COVERAGE_REVIEW: "Nie wszystkie niezależne ustalenia mają karty. Sprawdź kompletność.",
  PROPOSAL_LIMIT_EXCEEDED: "Limit to cztery karty. Sprawdź notatkę i zgłoś brakujące ustalenia osobno.",
  INVALID_PROPOSAL_SCHEMA: "Co najmniej jedna propozycja ma nieprawidłowy format.",
  INVALID_JSON: "Nie udało się odczytać JSON odpowiedzi.",
  INVALID_REPLY: "Brak poprawnej treści odpowiedzi.",
  REPLY_TOO_LONG: "Odpowiedź przekroczyła 4000 znaków.",
  INCOMPLETE_RESPONSE: "Odpowiedź została przerwana.",
  INVALID_USAGE: "Błędne dane o wykorzystaniu tokenów.",
  INVALID_ENVELOPE: "Nieprawidłowa struktura odpowiedzi dostawcy.",
};

export function Trial({context}: {context: LocalAnalystContext}) {
  const api = useMemo(() => trialClient(context), [context]);
  const [configuration, setConfiguration] = useState("");
  const [mode, setMode] = useState("");
  const [policy,setPolicy] = useState("");
  const [record, setRecord] = useState<WorkflowRecord>();
  const activeWorkflow = useRef<string | undefined>(undefined);
  const updating = useRef(false);
  const [mobilePane,setMobilePane] = useState<"conversation"|"artifacts">("conversation");
  const [view,setArtifactView] = useState<"context"|"process"|"findings"|"quality"|"knowledge">("context");
  function setView(kind: "context"|"process"|"findings"|"quality"|"knowledge"){
    setArtifactView(kind);setMobilePane("artifacts");
  }
  function openScope(field: ScopeField) {
    setView("context");
    requestAnimationFrame(() => {
      const row = document.getElementById("scope-"+field);
      const details = row?.closest("details");
      if (details) details.open = true;
      row?.focus();
      row?.scrollIntoView({block:"nearest"});
    });
  }
  const [draft, setDraft] = useState("");
  const [requestFinding,setRequestFinding] = useState(false);
  const [notes, setNotes] = useState<Record<string,string>>({});
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [blocked, setBlocked] = useState(false);
  const [exporting, setExporting] = useState(false);
  const thread = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const turns = record?.snapshot.turns ?? [];
  const evidenceMode = policy==="v4" || !!record?.snapshot.evidence_first;
  const pendingCount = pendingKnowledge(turns).length +
    unresolvedKnowledge(record?.snapshot.memory_events ?? []).length;
  function openKnowledgeCard(id:string) {
    setMobilePane("conversation");
    requestAnimationFrame(()=>{
      const target = document.getElementById("knowledge-card-"+id);
      if (!target) return;
      for (let parent=target.parentElement;parent;parent=parent.parentElement) {
        if (parent instanceof HTMLDetailsElement) parent.open=true;
      }
      target.focus();
      target.scrollIntoView({block:"nearest"});
    });
  }
  const key = "pac.trial." + context.projectId + "." + context.analystId;

  useEffect(() => {
    document.documentElement.lang = "pl";
    let active = true;
    const id = localStorage.getItem(key);
    Promise.all([api.mode(), id ? getAnalysis(context, id) : undefined])
      .then(([config, saved]) => {
        if (active) { setMode(config.mode); setConfiguration(config.configuration); setPolicy(config.knowledge_policy_version??"");
          activeWorkflow.current = saved?.workflow_id; setRecord(saved); }
      })
      .catch(() => { if (active) setError("Nie udało się odczytać próby. Odśwież stronę."); })
      .finally(() => { if (active) setBusy(false); });
    return () => {active = false;};
  }, [api, context, key]);

  useEffect(() => {
    if (thread.current) thread.current.scrollTop = thread.current.scrollHeight;
  }, [turns.length]);

  async function update(operation: () => Promise<WorkflowRecord>, success: () => void) {
    if (busy || updating.current) return;
    updating.current = true;
    setBusy(true);
    setError("");
    try {
      const result = await operation();
      activeWorkflow.current = result.workflow_id;
      localStorage.setItem(key, result.workflow_id);
      setRecord(result);
      setBlocked(false);
      success();
    } catch (e) {
      if (e instanceof ApiError && e.status === 422) {
        setError(e.message.includes("Trial memory exceeds") ?
          "Ustalenia przekraczają 4000 znaków po zakodowaniu. Skróć wpis lub wycofaj nieaktualny." :
          e.message.includes("12000") ?
          "Limit kontekstu 12 000 znaków. Pobierz ślad przed rozpoczęciem nowej próby." :
          e.message === "Use versioned artifact commands for this analysis." ?
          "Ta operacja wymaga analizy z wersjonowanymi artefaktami." : e.message);
      } else {
        setBlocked(true);
        const hint = e instanceof ApiError && e.code ? failureHints[e.code] : undefined;
        setError((hint ?? "Nie potwierdzono zapisu.") + " Sprawdź stan przed ponownym wysłaniem.");
      }
    } finally {
      updating.current = false;
      setBusy(false);
    }
  }
  function newTrial() {
    void update(() => startAnalysis(context, crypto.randomUUID()), () => {
      setDraft(""); setNotes({}); setRequestFinding(false);
    });
  }
  const [file, setFile] = useState<{name:string, json:string, url:string} | null>(null);
  const [exportFailed, setExportFailed] = useState(false);
  const [notice, setNotice] = useState("");
  useEffect(() => {
    if (file) return () => URL.revokeObjectURL(file.url);
  }, [file]);

  function closeExport() {
    setNotice("");
    setFile(null);
    setExportFailed(false);
    setExporting(false);
  }
  async function prepareExport() {
    if (!record) return;
    setBusy(true);
    try {
      setExportFailed(false);
      const trace = await api.trace(record);
      const json = JSON.stringify(trace, null, 2);
      const name = "PAC-" + trace.workflow_id + "-v" + trace.state_version + ".json";
      const url = URL.createObjectURL(new Blob([json], {type:"application/json"}));
      setFile({name, json, url});
    } catch {setExportFailed(true);}
    finally {setBusy(false);}
  }
  const unavailable = configuration !== "ready";
  const locked = busy || blocked || record?.status==="COMPLETED" || (evidenceMode && policy!=="v4");
  const activities = (record?.snapshot.as_is ?? []).filter(
    item=>item.status!=="REJECTED" && item.status!=="SUPERSEDED");
  const cannotSend = locked || unavailable;

  async function reviewSource(source: {document_id:string; version_id:string}, part: number) {
    if (!record || record.workflow_id !== activeWorkflow.current || updating.current || cannotSend
        || (mode !== "mock" && mode !== "live")) return;
    if (mode === "live" && !confirm(
      "Wysłać tę część syntetycznego źródła do OpenAI? Analiza użyje jednego wywołania.",
    )) return;
    await update(() => api.reviewSource(record, {
      document_id:source.document_id, version_id:source.version_id,
      part, mode, consent:mode === "live",
    }), () => {});
  }

  return <main className="trial" data-mobile-pane={mobilePane}>
    <header><strong><span>P</span> Process Analysis Coach</strong>
      <span className={unavailable ? "workspace-mode unavailable" : "workspace-mode"}>{mode && unavailable ? "Konfiguracja wymagana" : mode.toUpperCase()}</span>
      <div className="workspace-context" aria-label="Kontekst analizy"><small>Projekt: {context.projectId} · Analityk: {context.analystId}</small><small>{record ? `Analiza ${record.analysis_id} · v${record.state_version} · ${record.status === "COMPLETED" ? "Zakończona" : "W toku"}` : "Nie rozpoczęto analizy"}</small></div></header>
    <Nav as="nav" className="workspace-nav" aria-label="Nawigacja workspace"><a href="#workspace-conversation" onClick={event=>{event.preventDefault();setMobilePane("conversation");requestAnimationFrame(()=>document.getElementById("workspace-conversation")?.focus());}}>Rozmowa</a>{(["context","process","findings","quality","knowledge"] as const).map(kind=><Button variant="secondary" key={kind} type="button" aria-pressed={view===kind} onClick={()=>{setView(kind);requestAnimationFrame(()=>document.getElementById("workspace-artifacts")?.focus());}}>{{context:"Kontekst analizy",process:"Model procesu",findings:"Ustalenia i źródła",quality:"Jakość i dalsze kroki",knowledge:evidenceMode?"Evidence-First":"Wiedza — wyjątki ("+pendingCount+")"}[kind]}</Button>)}</Nav>
    <section className="workspace-next" aria-label="Kolejny krok">
      <strong>Kolejny krok</strong>
      {blocked ? <p>Sprawdź stan po niepewnym wyniku operacji.</p> : !record ? <p>Brak aktywnej analizy.</p> : (()=>{
        const action=record.snapshot.next_action?.action;
        const labels:Record<string,string>={CONFIRM_SCOPE:"Uzupełnij i potwierdź zakres",REVIEW_QUALITY:"Uruchom aktualną ocenę jakości",RESOLVE_QUALITY_BLOCKER:"Rozstrzygnij formalną blokadę",COMPLETE_ANALYSIS:"Podejmij decyzję o zakończeniu",ANALYSIS_COMPLETED:"Analiza zakończona"};
        return action && labels[action] ? <><span>{labels[action]}</span>{action!=="ANALYSIS_COMPLETED" && <Button variant="secondary" type="button" onClick={()=>setView(action==="CONFIRM_SCOPE"?"context":"quality")}>Przejdź do kroku</Button>}</> : <span>Brak aktualnej rekomendacji. Kontynuuj rozmowę.</span>;
      })()}
      {record?.snapshot.quality_gate && !record.snapshot.quality_gate.allowed && <small>Formalna bramka: niespełniona. Szczegóły w widoku jakości.</small>}
    </section>
    <div className="trial-body">
      <aside id="workspace-artifacts" tabIndex={-1} aria-label="Artefakty analizy" onClick={event=>{
        const link=(event.target as HTMLElement).closest("a[href^='#']");
        const anchor=link?.getAttribute("href")?.slice(1);
        if(anchor){const target=anchor.startsWith("scope-")?"context":anchor.startsWith("activity-")?"process":anchor.startsWith("finding-")||anchor.startsWith("recommendation-")?"findings":undefined;
          if(target){event.preventDefault();setView(target);requestAnimationFrame(()=>{const el=document.getElementById(anchor);if(el instanceof HTMLDetailsElement)el.open=true;el?.scrollIntoView({block:"nearest"});});}}
      }}>
        <small>SESJA TESTOWA</small>
        <h2>{record ? "Próba " + record.workflow_id.slice(0,8) : "Nowa próba"}</h2>
        <p>{mode === "mock" ? "Symulacja • Odpowiedzi scenariuszowe bez wywołań AI." :
          mode === "live" && unavailable ? "Wysyłanie do modelu jest zablokowane." :
          mode === "live" ? "LIVE • Do 2 płatnych wywołań OpenAI na wiadomość. PAC otrzyma historię, ekstraktor tylko wiadomość i aktywne ustalenia." : "Sprawdzanie trybu…"}</p>
        <p>Wyłącznie dane syntetyczne. Rozmowa i oceny pozostają w projekcie. Nie wpisuj danych osobowych ani kluczy.</p>
        {!evidenceMode && view === "findings" && (record ?
          <TrialSourceUploads key={record.workflow_id} workflowId={record.workflow_id} api={api}
            reviews={turns} canReview={!cannotSend} autoReview={mode==="mock"} review={reviewSource}/> :
          <p>Rozpocznij próbę, aby dodać pliki źródłowe.</p>)}
        {record && <>
          <p>{turns.length} wymian · {turns.filter(t=>t.reviews.length).length} ocenionych</p>
          <Button variant="secondary" disabled={busy || (!turns.length && !record.snapshot.memory_events?.length &&
                !record.snapshot.quality_assessment && !record.snapshot.quality_error &&
                !record.snapshot.quality_assessments?.length && !record.snapshot.evidence_first)} onClick={()=>setExporting(true)}>Pobierz ślad JSON</Button>
          <Button variant="secondary" disabled={busy || unavailable} onClick={()=>{
            if (confirm("Rozpocząć osobną próbę? Pobierz wcześniej ślad. Poprzednia sesja pozostanie w bazie, ale zniknie z tego widoku.")) newTrial();
          }}>Nowa próba</Button>
          <div hidden={view!=="context"}>
          {record.snapshot.register_summary && <details>
            <summary>Stan zapisanej wiedzy</summary>
            <pre className="trial-register">{record.snapshot.register_summary}</pre>
          </details>}
          </div>
          <div hidden={view!=="process"}><FindingsPanel section="process" key={record.workflow_id} activities={activities} findings={[]} history={[]} disabled={locked} read={api.page} add={(label,done)=>void update(()=>api.activities(record,label),done)} confirm={()=>{}} edit={()=>{}}/></div>
          <div hidden={view!=="findings"}>
          <FindingsPanel section="findings" key={record.workflow_id} activities={activities}
            findings={record.snapshot.business_findings ?? []}
            history={(record.snapshot.artifact_history ?? []).filter(item=>item.kind==="BUSINESS_FINDING")}
            disabled={locked} read={api.page}
            add={(label,done)=>void update(()=>api.activities(record,label),done)}
            confirm={item=>void update(()=>api.confirmFinding(record,item),()=>{})}
            edit={(item,problem,done)=>void update(()=>api.editFinding(record,item,problem),done)}/>
          <RecommendationsPanel key={"recommendations/"+record.workflow_id} findings={record.snapshot.business_findings ?? []}
            items={record.snapshot.recommendations ?? []}
            history={(record.snapshot.artifact_history ?? []).filter(item=>item.kind==="RECOMMENDATION")}
            disabled={locked}
            save={(data,item,done)=>void update(()=>api.saveRecommendation(record,data,item),done)}
            confirm={item=>void update(()=>api.confirmRecommendation(record,item),()=>{})}/>
          </div>
          {record.snapshot.turns && <TrialQuality view={view} key={record.workflow_id} record={record} locked={locked}
            scope={(field,value,revision,done)=>void update(()=>api.scope(record,field,value,revision),done)}
            confirmScope={(field,revision)=>void update(()=>api.confirmScope(record,field,revision),()=>{})}
            review={()=>void update(()=>api.assess(record),()=>{})}
            decide={(id,assessment,choice,reason,done)=>void update(
              ()=>api.decideQuality(record,id,assessment,choice,reason),done)}
            complete={()=>void update(()=>api.complete(record),()=>{})}/>}
          {view==="knowledge" && evidenceMode && <EvidenceWorkspace key={record.workflow_id+"/"+record.state_version}
            api={api} record={record} locked={locked||unavailable} update={update}/>}
          {view==="knowledge" && !evidenceMode && <KnowledgeInbox
            key={record.workflow_id+"/"+record.state_version}
            turns={turns} events={record.snapshot.memory_events ?? []} locked={locked}
            observations={record.snapshot.observation_view}
            formalBlocked={record.snapshot.quality_gate?.allowed===false}
            openQuality={()=>setView("quality")} openCard={openKnowledgeCard}
            openRegister={()=>setView("context")} error={error} blocked={blocked}
            refresh={()=>void update(()=>getAnalysis(context,record.workflow_id),()=>{})}
            submit={(message,done)=>void update(()=>api.message(record,message),done)}/>}
          {!evidenceMode && <div hidden={view!=="context"}><TrialDecisions key={record.workflow_id + "/" + (record.snapshot.memory_events?.length ?? 0)} events={record.snapshot.memory_events ?? []}
            openCard={openKnowledgeCard} restore={(version,entryId)=>void update(()=>api.restore(record,version,entryId),()=>{})}
            disabled={locked} save={(edit, done)=>void update(()=>api.memory(record,edit),done)}/></div>}
        </>}
      </aside>
      <div className="trial-chat" id="workspace-conversation" tabIndex={-1} aria-label="Panel rozmowy">
        <div className="trial-history" ref={thread} role="log" aria-label="Rozmowa">
          <h1>{evidenceMode?"Materiały źródłowe analizy":"Jakie zadanie otrzymujesz?"}</h1>
          <p>{evidenceMode?"Dodaj notatki bez zatwierdzania pojedynczych informacji. Syntezę uruchom jawnie w Evidence-First.":"Opisz potrzebę biznesową i dostępne materiały. Zaczniemy od ustalenia celu, planu i osób, z którymi warto go potwierdzić."}</p>
          {!record && <Button variant="primary" className="send" disabled={busy || unavailable} onClick={newTrial}>Rozpocznij próbę</Button>}
          {turns.map((t,index)=>{
            const latest = t.reviews.at(-1);
            const cards = t.proposals ?? [];
            const automatic = cards.filter(card=>["AUTO_ADMIT","AUTO_LINK"].includes(card.resolution?.action ?? ""));
            const deferred = cards.filter(card=>!card.resolution && card.knowledge_review?.disposition==="DEFERRED");
            const visible = cards.filter(card=>!automatic.includes(card) && !deferred.includes(card));
            const pending = cards.filter(card=>!card.resolution);
            const renderCard = (card:NonNullable<typeof t.proposals>[number])=><div key={card.id}
              id={"knowledge-card-"+card.id} tabIndex={-1}>
                {card.resolution?.action === "SAVE_FINDING" ?
                  <a href={"#finding-"+card.resolution.finding_id} onClick={()=>{
                    setView("findings");
                    const panel = document.getElementById("finding-"+card.resolution?.finding_id);
                    if (panel instanceof HTMLDetailsElement) panel.open = true;
                  }}>Otwórz zapisane ustalenie biznesowe</a> : <ProposalCard card={card}
                    events={record?.snapshot.memory_events ?? []} disabled={locked} turnVersion={t.state_version}
                    scope={record?.snapshot.scope ?? {}} openScope={openScope}
                    evidence={card.source && record && <SourceProposalEvidence source={card.source}
                      workflowId={record.workflow_id} quote={card.quote} api={api}/>}
                    resolve={action=>void update(()=>api.resolve(record!,card.id,action),()=>{})}/>}
                {!card.source && !card.resolution && card.area==="PROCESS" && card.category==="PROBLEM" &&
                  <details><summary>Przygotuj szkic ze źródłem</summary>
                    <FindingForm card={card} activities={activities} load={api.catalogue}
                      read={api.page} disabled={locked}
                      save={draft=>void update(()=>api.finding(record!,card.id,draft),()=>{})}/>
                  </details>}
            </div>;
            return <article key={t.id}>
              <p className="trial-user">{t.message}</p>
              <small>{t.source_review ? "ŹRÓDŁO" : t.provider === "register" ? "REJESTR" : "ASYSTENT"} · {index+1} · {t.mode.toUpperCase()} · {t.prompt_version}</small>
              {t.context?.some(item=>item.source_id === "trial-summary-v1") &&
                <details>
                  <summary>Skrót starszej rozmowy</summary>
                  <p>Kontekst tej wymiany zawiera wybrane cytaty. Część szczegółów może być pominięta.
                    Pełna rozmowa pozostaje w czacie i eksporcie JSON.</p>
                </details>}
              {t.source_review && <p>
                Część {t.source_review.part} z {t.source_review.parts}
                {t.outcome === "pending" && " · oczekuje na wynik"}
                {t.source_review.coverage && ` · Pokrycie fragmentów ${t.source_review.coverage.matched}/${t.source_review.coverage.total}` }
              </p>}
              {t.knowledge_source_coverage?.status==="PARTIAL" && <details>
                <summary>Pokrycie wiadomości: {t.knowledge_source_coverage.matched}/{t.knowledge_source_coverage.total}</summary>
                <p>Brakujące fragmenty wymagają dalszego przeglądu.</p>
                <ul>{t.knowledge_source_coverage.missing.map(span=><li key={span.offset}>
                  {t.message.slice(span.offset,span.offset+span.length)}
                </li>)}</ul>
              </details>}
              {t.observation_context && t.observation_context.total>0 && <p>
                Obserwacje w kontekście badawczym: {t.observation_context.selected}/{t.observation_context.total}. Nie są zatwierdzonymi ustaleniami.
              </p>}
              {t.knowledge_context && t.knowledge_context.omitted>0 && <p>
                Kontekst wiedzy: {t.knowledge_context.selected}/{t.knowledge_context.total}. Pełny rejestr pozostaje dostępny.
              </p>}
              {t.outcome === "pending" ? null : t.provider === "register" && t.reply ? <pre className="trial-register">{t.reply}</pre> : t.reply ? <div className="trial-reply">
                <Markdown remarkPlugins={[remarkGfm]} skipHtml unwrapDisallowed
                  allowedElements={["p","ul","ol","li","strong","em","blockquote","pre","code","br","hr",
                    "h1","h2","h3","h4","h5","h6","table","thead","tbody","tr","th","td"]}>
                  {t.reply}
                </Markdown>
              </div> : <p>Brak odpowiedzi · {t.error_code} {t.diagnostic && (diagnosticHints[t.diagnostic] ?? t.diagnostic)}</p>}
              {!!t.warnings?.length && <div role="alert">
                {t.warnings.some(code=>!["EXTRACTION_FAILED","REGISTER_MISMATCH","SOURCE_CARD_LIMIT","SOURCE_CONTEXT_OMITTED","KNOWLEDGE_SOURCE_COVERAGE_REVIEW"].includes(code)) && "Pominięto niepoprawne propozycje. "}{[...new Set(t.warnings)].map(code=>diagnosticHints[code] ?? code).join(" ")}
                {" "}Sprawdź widoczne karty lub dodaj ustalenie ręcznie.
              </div>}
              {!t.source_review && (t.error_code || !!t.warnings?.length) && <div>
                <Button variant="secondary" disabled={cannotSend || !!draft} onClick={()=>{
                  setDraft(t.message);
                  setRequestFinding(!!t.finding_requested);
                  input.current?.focus();
                }}>Wstaw do ponowienia</Button>
                <small>Wiadomość możesz edytować. Dopiero „Wyślij” uruchamia kolejne zapytanie.</small>
              </div>}
              {t.finding_requested && !t.error_code && !t.proposals?.length &&
                <p>Brak propozycji ustalenia biznesowego. Opisz problem i krok procesu.</p>}
              {t.proposals?.length === 4 && !t.warnings?.includes("PROPOSAL_LIMIT_EXCEEDED") &&
                <p>Wyświetlono cztery karty. Porównaj je z notatką i dodaj osobno brakujące ustalenia.</p>}
              {!!cards.length && <div className="knowledge-turn-summary">
                <span>{automatic.length} automatycznie zapisanych lub powiązanych · {pending.length} do rozstrzygnięcia</span>
                {!!pending.length && <Button variant="secondary" onClick={()=>{setView("knowledge");requestAnimationFrame(()=>document.getElementById("workspace-artifacts")?.focus());}}>Otwórz kolejkę wiedzy</Button>}
              </div>}
              {visible.map(renderCard)}
              {!!deferred.length && <details><summary>Odroczone propozycje ({deferred.length})</summary>
                {deferred.map(renderCard)}
              </details>}
              {!!automatic.length && <details><summary>Automatyczne operacje wiedzy ({automatic.length})</summary>
                {automatic.map(renderCard)}
              </details>}
              {latest && <p className="trial-result">{decisions[latest.decision]} · {latest.note}</p>}
              {!evidenceMode && !t.error_code && t.outcome!=="pending" && <details><summary>{latest ? "Zmień ocenę" : "Oceń odpowiedź"}</summary>
                <Form.Control aria-label="Uzasadnienie oceny" placeholder="Co zachować lub poprawić?" maxLength={1000}
                  disabled={locked} value={notes[t.id] ?? ""} onChange={e=>setNotes({...notes,[t.id]:e.target.value})}/>
                {(Object.keys(decisions) as ReviewChoice[]).map(d=>
                  <Button variant="secondary" disabled={locked} key={d} onClick={e=>{
                    const panel = e.currentTarget.closest("details");
                    void update(()=>api.review(record!,t.id,d,notes[t.id]??""),()=>{
                      if(panel) panel.open=false;
                      setNotes({...notes,[t.id]:""});
                    });
                  }}>{decisions[d]}</Button>)}
              </details>}
            </article>;
          })}
        </div>
        {mode && unavailable && <Alert variant="warning" role="alert">
          {configuration === "missing_key" ? "Backend nie widzi klucza PPAASS_OPENAI_API_KEY." :
            configuration?.startsWith("AI_CAPABILITY") ? "Sprawdź model i jego parametry." :
            "Sprawdź tryb, zgodę na LIVE, klasę danych i adres API."}
          {" "}Popraw konfigurację backendu, uruchom go ponownie i odśwież stronę.
        </Alert>}
        {error && <Alert variant="danger" role="alert" hidden={!evidenceMode && view==="knowledge" && mobilePane==="artifacts"}>{error} {blocked && record &&
          <Button variant="secondary" disabled={busy} onClick={()=>void update(async ()=>{
            const fresh = await getAnalysis(context,record.workflow_id);
            const last = fresh.snapshot.turns?.at(-1);
            if(fresh.state_version > record.state_version && last?.message === draft) setDraft("");
            return fresh;
          },()=>{})}>Sprawdź stan</Button>}</Alert>}
        {record && record.status!=="COMPLETED" && <Form onSubmit={e=>{
          e.preventDefault();
          if (mode === "live" && !turns.length && !confirm("Wysłać syntetyczną rozmowę do OpenAI w trybie LIVE?")) return;
          if (!cannotSend && draft.trim()) void update(()=>api.message(record,draft,evidenceMode?false:requestFinding),()=>{setDraft("");setRequestFinding(false);});
        }}>
          {!evidenceMode && <><div>{actions.map(text=><Button variant="secondary" type="button" key={text} disabled={cannotSend || !!draft}
            onClick={()=>{setDraft(text);input.current?.focus();}}>{text}</Button>)}</div>
          <Form.Check id="request-finding" type="checkbox" aria-label="Poproś o propozycję ustalenia biznesowego" checked={requestFinding} disabled={busy}
            onChange={event=>setRequestFinding(event.target.checked)} label="Poproś o propozycję ustalenia biznesowego"/></>}
          <div className="trial-entry">
            <Form.Control as="textarea" aria-label="Wiadomość" ref={input} rows={2} maxLength={4000} value={draft}
              disabled={locked} placeholder={evidenceMode?"Dodaj notatkę źródłową…":"Napisz do asystenta…"} onChange={e=>setDraft(e.target.value)}
              onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.nativeEvent.isComposing){
                e.preventDefault(); e.currentTarget.form?.requestSubmit();
              }}}/>
            <Button type="submit" variant="primary" className="send" disabled={cannotSend||!draft.trim()}>Wyślij</Button>
          </div>
          <small role="status">{busy ? "Zapisywanie…" : "Wersja " + record.state_version + " · Shift + Enter dodaje wiersz"}</small>
        </Form>}
      </div>
    </div>
    {exporting && <Modal show className="workspace-export" aria-label="Eksport śladu próby" onHide={()=>{if(!busy)closeExport();}} backdrop="static" keyboard={!busy} animation={false}>
      <Modal.Header><Modal.Title>Eksport śladu próby</Modal.Title></Modal.Header><Modal.Body>
      <p>Plik zawiera pełną treść rozmowy, kontekst, oceny i metadane. Przechowuj go w miejscu przeznaczonym dla materiałów z badań.</p>
      <div role="status">
        {file ? <><strong>{file.name}</strong><p>{notice || "JSON gotowy do zapisu."}</p></>
          : busy && "Przygotowuję plik…"}
      </div>
      {exportFailed && <Alert variant="warning" role="alert">Nie udało się przygotować śladu. Spróbuj ponownie.</Alert>}
      {file && <>
        <p><a href={file.url} download={file.name}
          onClick={()=>setNotice("Sprawdź folder pobierania w środowisku, w którym działa przeglądarka. Aplikacja nie może potwierdzić zapisu.")}>Pobierz plik</a></p>
        <details>
          <summary>Pokaż JSON do skopiowania</summary>
          <p>W razie blokady pobierania zaznacz całość (Ctrl+A), skopiuj (Ctrl+C) i zapisz w edytorze tekstu jako plik .json.</p>
          <Form.Control as="textarea" readOnly aria-label="Ślad JSON" value={file.json} onFocus={e=>e.target.select()}/>
        </details>
      </>}
      </Modal.Body><Modal.Footer><Button variant="secondary" disabled={busy} onClick={closeExport}>{file ? "Zamknij" : "Anuluj"}</Button>
      {!file && <Button variant="primary" className="send" disabled={busy} onClick={()=>void prepareExport()}>Przygotuj JSON</Button>}
    </Modal.Footer></Modal>}
  </main>;
}

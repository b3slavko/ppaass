import {Button, Form, Alert} from "react-bootstrap";
import {useState} from "react";
import type {QualityDecision, QualityFinding, ScopeField, ScopeItem, WorkflowRecord} from "./api/client";

import { scopeLabels } from "./scope-fields";

const fieldByRule:Record<string,ScopeField> = {
  "PROC-001":"trigger","PROC-002":"outcome","PROC-003":"roles","PROC-004":"boundary",
};
const resultLabels:Record<string,string> = {
  PASS:"Spełniona", FAIL:"Niespełniona", INSUFFICIENT_EVIDENCE:"Brak potwierdzonej wartości",
  NOT_APPLICABLE:"Nie dotyczy",
};
const gateLabels:Record<string,string> = {
  NO_FORMAL_BLOCKERS:"Można zamknąć analizę",
  MANDATORY_RULE_FAILED:"Reguła obowiązkowa niespełniona",
  INSUFFICIENT_EVIDENCE:"Uzupełnij i potwierdź wymagane pola zakresu",
  CURRENT_ASSESSMENT_REQUIRED:"Uruchom aktualną ocenę jakości",
  ANALYST_CONFIRMED_BLOCKER:"Rozstrzygnij potwierdzoną blokadę",
};
const anchors:Record<string,string> = {
  AS_IS:"activity-", BUSINESS_FINDING:"finding-", RECOMMENDATION:"recommendation-", SCOPE:"scope-",
};

function ScopeFieldEditor({field,item,locked,save,confirm}: {
  field:ScopeField; item?:ScopeItem; locked:boolean;
  save:(text:string, done:()=>void)=>void; confirm:()=>void;
}) {
  const [draft,setDraft] = useState<string>();
  return <div id={"scope-"+field} tabIndex={-1}>
    <strong>{scopeLabels[field]}</strong>
    <p>{item ? item.text+" · "+(item.status==="CONFIRMED" ? "Potwierdzone" : "Szkic") : "Brak wpisu"}</p>
    {draft === undefined ? <>
      <Button variant="secondary" disabled={locked} onClick={()=>setDraft(item?.text ?? "")}>
        {item ? "Edytuj" : "Uzupełnij"} · {scopeLabels[field]}
      </Button>
      {item?.status==="DRAFT" &&
        <Button variant="secondary" disabled={locked} onClick={confirm}>Potwierdź · {scopeLabels[field]}</Button>}
    </> : <Form onSubmit={event=>{
      event.preventDefault();
      if (!locked && draft.trim()) save(draft.trim(),()=>setDraft(undefined));
    }}>
      <label>{scopeLabels[field]}<Form.Control as="textarea" maxLength={4000} value={draft} disabled={locked}
        onChange={event=>setDraft(event.target.value)} required/></label>
      <Button type="submit" variant="secondary" disabled={locked || !draft.trim()}>Zapisz zakres</Button>
      <Button variant="secondary" type="button" disabled={locked} onClick={()=>setDraft(undefined)}>Anuluj</Button>
    </Form>}
  </div>;
}

function QualityObservation({finding,active,locked,decide}: {
  finding:QualityFinding; active:boolean; locked:boolean;
  decide:(decision:QualityDecision, reason:string, done:()=>void)=>void;
}) {
  const [reason,setReason] = useState("");
  // Keep the text of saved observations intact; localize the old canned fixture for display.
  const legacyFixture = finding.description === "Verify the process approval responsibility."
    && finding.rationale === "Synthetic candidate for analyst review.";
  const description = legacyFixture ? "Sprawdź, kto odpowiada za zatwierdzenie procesu." : finding.description;
  const rationale = legacyFixture ? "Przykładowa uwaga do weryfikacji przez analityka." : finding.rationale;
  const ref = finding.artifact_ref;
  const anchor = ref && anchors[ref.kind] ? anchors[ref.kind]+ref.id : undefined;
  return <li>
    <strong>{description}</strong>
    <p>{active ? "Potwierdzona blokada" : "Obserwacja do oceny"} · {rationale}</p>
    {finding.next_action && <p>{finding.next_action}</p>}
    {ref && <p>{anchor ? <a href={"#"+anchor} onClick={()=>{
      const target = document.getElementById(anchor);
      if (target instanceof HTMLDetailsElement) target.open = true;
    }}>Przejdź do artefaktu</a> : "Artefakt"} · wersja podczas oceny {ref.revision}</p>}
    {finding.disposition && !active ? <p>Decyzja zapisana · {finding.reason}</p> : <>
      <label>Uzasadnienie decyzji<Form.Control as="textarea" maxLength={4000} value={reason} disabled={locked}
        onChange={event=>setReason(event.target.value)}/></label>
      {(active || finding.severity==="BLOCKER") &&
        <Button variant="secondary" disabled={locked || !reason.trim()} onClick={()=>decide(
          active ? "RESOLVE" : "CONFIRM",reason.trim(),()=>setReason(""))}>
          {active ? "Oznacz blokadę jako rozwiązaną" : "Potwierdź jako blokadę"}
        </Button>}
      <Button variant="secondary" disabled={locked || !reason.trim()} onClick={()=>decide("DISMISS",reason.trim(),()=>setReason(""))}>
        {active ? "Uchyl blokadę" : "Odrzuć uwagę"}
      </Button>
    </>}
  </li>;
}

export function TrialQuality({view,record,locked,scope,confirmScope,review,decide,complete}: {
  view?:"context"|"process"|"findings"|"quality"|"knowledge"; record:WorkflowRecord; locked:boolean;
  scope:(field:ScopeField,text:string,revision:number,done:()=>void)=>void;
  confirmScope:(field:ScopeField, revision:number)=>void;
  review:()=>void;
  decide:(id:string,assessmentId:string,decision:QualityDecision,reason:string,done:()=>void)=>void;
  complete:()=>void;
}) {
  const {quality_assessment:current,quality_assessments:history,quality_gate:gate} = record.snapshot;
  const active = (record.snapshot.quality_blockers ?? []).filter(f=>f.disposition==="CONFIRM");
  const completed = record.status==="COMPLETED";
  const failure = record.snapshot.quality_error;
  const observations = current?.findings.filter(f=>!active.some(b=>b.finding_id===f.finding_id)) ?? [];
  const render = (finding:QualityFinding, blocker:boolean) => <QualityObservation
    key={finding.finding_id} finding={finding} active={blocker} locked={locked || !current}
    decide={(choice,reason,done)=>{if(current)decide(finding.finding_id,current.assessment_id,
      choice,reason,done);}}/>;
  return <section className="trial-findings trial-recommendations trial-quality" aria-label="Ocena jakości">
    <div hidden={view!==undefined && view!=="context"}>

    <details open>
      <summary>Zakres procesu</summary>
      {(Object.keys(scopeLabels) as ScopeField[]).map(field=>{
        const item = record.snapshot.scope?.[field];
        return <ScopeFieldEditor key={field+"/"+(item?.revision ?? 0)} field={field} item={item}
          locked={locked} save={(text,done)=>scope(field,text,item?.revision ?? 0,done)}
          confirm={()=>{if(item)confirmScope(field,item.revision);}}/>;
      })}
    </details></div>
    <div hidden={view!==undefined && view!=="quality"}><h2>Ocena jakości</h2>
    {completed && <p className="workspace-completed" role="status">Analiza zamknięta · tylko do odczytu</p>}
    <Button variant="secondary" disabled={locked || (!record.snapshot.scope && !record.snapshot.turns)}
      onClick={review}>Uruchom ocenę jakości</Button>
    {failure && <Alert variant="warning" role="alert">Nie zapisano nowej oceny.
      {failure.code==="AI_UNKNOWN_OUTCOME" ?
        " Dostawca mógł przetworzyć zapytanie. Ponów świadomie, jeśli potrzebujesz nowej oceny." :
        " Sprawdź konfigurację dostawcy lub ponów ocenę po usunięciu błędu."}
      <details>
        <summary>Szczegóły techniczne</summary>
        <code>{failure.diagnostic ?? failure.code}</code>
      </details>
    </Alert>}
    {current ? <>
      <p>Ocena wersji {current.assessed_state_version} · {current.provider} / {current.model}</p>
      {!!current.context_coverage?.omitted_artifacts && <Alert variant="warning" role="alert">
        Niepełna ocena kontekstowa AI: uwzględniono {current.context_coverage.included_artifacts},
        pominięto {current.context_coverage.omitted_artifacts} artefaktów. Sprawdź pominięty zakres ręcznie.
        Wynik reguł obowiązkowych jest niezależny od tej oceny.
      </Alert>}
      <ul>{current.rule_outcomes?.map(rule=>{
        const field = fieldByRule[rule.rule_id];
        return <li key={rule.rule_id}>{field ? <a href={"#scope-"+field}>{scopeLabels[field]}</a>
          : rule.rule_id} · {resultLabels[rule.status] ?? rule.status}</li>;
      })}</ul>
      {gate && <p>{gateLabels[gate.reason] ?? gate.reason}</p>}
    </> : <p>{history?.length ? "Poprzednia ocena jest nieaktualna. Uruchom nową ocenę."
      : "Uruchom pierwszą ocenę po uzupełnieniu zakresu."}</p>}
    {active.length>0 && <><h3>Potwierdzone blokady</h3><ul>{active.map(f=>render(f,true))}</ul></>}
    {observations.length>0 && <><h3>Uwagi jakości</h3><ul>{observations.map(f=>render(f,false))}</ul></>}
    {!!history?.length && <details>
      <summary>Historia ocen</summary>
      <ul>{history.map(item=><li key={item.assessment_id}>
        Wersja {item.assessed_state_version} · {item.findings.length} uwag
        {!!item.context_coverage?.omitted_artifacts && <> · Niepełna ocena ({item.context_coverage.omitted_artifacts} pominiętych)</>}
      </li>)}</ul>
    </details>}
    {!completed && <Button variant="primary" className="send" disabled={locked || !current || !gate?.allowed}
      onClick={complete}>Zamknij analizę</Button>}
  </div></section>;
}

import {Button, Form, Alert} from "react-bootstrap";
import {useEffect, useRef, useState} from "react";
import type {
  BusinessFinding, CatalogueDocument, FindingDraft, Proposal, TrialActivity, TrialSource,
} from "./api/client";

type PageReader = (source:TrialSource)=>Promise<{text:string}>;

function PagePreview({source, read, context}: {source:TrialSource; read:PageReader; context?:string}) {
  const [result,setResult] = useState<{text:string}|{error:true}>();
  const [open,setOpen] = useState(false);
  const [busy,setBusy] = useState(false);
  const trigger = useRef<HTMLButtonElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const generation = useRef(0);
  useEffect(()=>()=>{generation.current++;},[]);
  useEffect(()=>{if(open)heading.current?.focus();},[open]);
  function close(){
    generation.current++;
    setOpen(false);setBusy(false);setResult(undefined);
    trigger.current?.focus();
  }
  async function inspect(){
    const token=++generation.current;
    setOpen(true);setBusy(true);setResult(undefined);
    try {
      const page=await read({document_id:source.document_id,version_id:source.version_id,page_number:source.page_number});
      if(token===generation.current)setResult({text:page.text});
    } catch {
      if(token===generation.current)setResult({error:true});
    } finally {
      if(token===generation.current)setBusy(false);
    }
  }
  return <>
    <Button variant="outline-primary" ref={trigger} type="button" aria-expanded={open} disabled={busy} onClick={()=>void inspect()}>
      Odczytaj stronę {source.page_number}
    </Button>
    {open && <section className="evidence-inspector" aria-label="Podgląd źródła">
      <h3 ref={heading} tabIndex={-1}>Podgląd źródła</h3>
      {context && <p>{context}</p>}
      <dl><dt>Dokument</dt><dd>{source.document_id}</dd>
        <dt>Identyfikator wersji</dt><dd>{source.version_id}</dd>
        <dt>Strona</dt><dd>{source.page_number}</dd></dl>
      {busy && <p role="status">Odczyt wskazanej wersji…</p>}
      {result && ("error" in result ? <Alert variant="warning" role="alert">Źródło niedostępne. Nie zastąpiono go inną wersją.</Alert> :
        <pre className="trial-register">{result.text}</pre>)}
      <Button variant="outline-primary" type="button" onClick={close}>Wróć do artefaktu</Button>
    </section>}
  </>;
}

export function FindingForm({card,activities,load,read,disabled,save}: {
  card:Proposal; activities:TrialActivity[]; load:()=>Promise<CatalogueDocument[]>;
  read:PageReader; disabled:boolean; save:(draft:FindingDraft)=>void;
}) {
  const [problem,setProblem] = useState(card.text);
  const [step,setStep] = useState(card.activity?.id ?? "");
  const [documents,setDocuments] = useState<CatalogueDocument[]>();
  const [error,setError] = useState(false);
  const [doc,setDoc] = useState("");
  const [version,setVersion] = useState("");
  const [page,setPage] = useState(1);
  useEffect(()=>{
    let active = true;
    load().then(items=>{if(active)setDocuments(items);},()=>{if(active)setError(true);});
    return ()=>{active=false;};
  },[load]);
  const activeStep = activities.find(item=>item.id===step);
  const stale = activeStep?.id===card.activity?.id && activeStep?.revision!==card.activity?.revision;
  const versions = documents?.find(item=>item.document_id===doc)?.versions ?? [];
  const selected = versions.find(item=>item.version_id===version);
  const source = selected && Number.isInteger(page) && page>=1 && page<=selected.page_count
    ? {document_id:doc,version_id:version,page_number:page} : undefined;

  return <Form className="trial-finding-form" onSubmit={event=>{
    event.preventDefault();
    if (activeStep && source && problem.trim() && !stale) save({
      problem:problem.trim(),activity_id:step,activity_revision:activeStep.revision,source,
    });
  }}>
    <fieldset disabled={disabled}>
      <legend>Szkic ustalenia biznesowego</legend>
      <label>Treść ustalenia<Form.Control as="textarea" maxLength={4000} value={problem}
        onChange={event=>setProblem(event.target.value)} required/></label>
      <label>Krok AS-IS<Form.Select value={step} onChange={event=>setStep(event.target.value)} required>
        <option value="">Wybierz krok</option>
        {activities.map(item=><option key={item.id} value={item.id}>{item.label}</option>)}
      </Form.Select></label>
      {stale && <Alert variant="warning" role="alert">Krok zmienił się od czasu propozycji PAC. Poproś o aktualną propozycję.</Alert>}
      <label>Dokument<Form.Select value={doc} onChange={event=>{
        setDoc(event.target.value); setVersion(""); setPage(1);
      }} required>
        <option value="">Wybierz PDF</option>
        {documents?.map(item=><option key={item.document_id} value={item.document_id}>
          {item.filename}
        </option>)}
      </Form.Select></label>
      {error && <Alert variant="warning" role="alert">Nie udało się odczytać katalogu źródeł.</Alert>}
      {documents?.length===0 && <p>W katalogu brak zaimportowanych, zatwierdzonych PDF-ów.</p>}
      <label>Wersja PDF<Form.Select value={version} onChange={event=>{
        setVersion(event.target.value); setPage(1);
      }} required>
        <option value="">Wybierz wersję</option>
        {versions.map(item=><option key={item.version_id} value={item.version_id}>
          Wersja {item.version_number}
        </option>)}
      </Form.Select></label>
      <label>Strona PDF<Form.Control type="number" min={1} max={selected?.page_count ?? 1}
        value={Number.isNaN(page) ? "" : page} onChange={event=>setPage(event.target.value === "" ? NaN : Number(event.target.value))}
        required/></label>
      {source && <PagePreview key={`${doc}/${version}/${page}`} source={source} read={read} context="Szkic ustalenia biznesowego"/>}
      <Button variant="primary" type="submit" className="send" disabled={!activeStep || !source || !problem.trim() || stale}>
        Zapisz szkic ze źródłem
      </Button>
    </fieldset>
  </Form>;
}

export function FindingsPanel({section,activities,findings,history,disabled,add,read,confirm,edit}: {
  section?:"process"|"findings"; activities:TrialActivity[]; findings:BusinessFinding[]; history:BusinessFinding[];
  disabled:boolean; add:(label:string, done:()=>void)=>void; read:PageReader;
  confirm:(item:BusinessFinding)=>void;
  edit:(item:BusinessFinding, problem:string, done:()=>void)=>void;
}) {
  const [label,setLabel] = useState("");
  return <section className="trial-findings" aria-label={section==="process"?"Model procesu":"Kroki i ustalenia biznesowe"}>
    {section!=="findings" && <><h2>Kroki AS-IS</h2>
    {activities.length>0 && <ul>{activities.map(item=><li key={item.id} id={"activity-"+item.id}>{item.label}</li>)}</ul>}
    <Form onSubmit={event=>{
      event.preventDefault();
      if(label.trim())add(label.trim(),()=>setLabel(""));
    }}>
      <label>Nazwa kroku AS-IS<Form.Control maxLength={120} value={label}
        onChange={event=>setLabel(event.target.value)} disabled={disabled}/></label>
      <Button type="submit" variant="outline-primary" disabled={disabled || !label.trim()}>Dodaj krok AS-IS</Button>
    </Form></>}
    {section!=="process" && findings.length>0 && <h2>Ustalenia biznesowe</h2>}
    {findings.map(item=><FindingView key={item.id+"/"+item.revision} item={item}
      activities={activities} history={history.filter(old=>old.id===item.id)}
      disabled={disabled} read={read} confirm={confirm} edit={edit}/>)}
  </section>;
}

function FindingView({item,activities,history,disabled,read,confirm,edit}: {
  item:BusinessFinding; activities:TrialActivity[]; history:BusinessFinding[];
  disabled:boolean; read:PageReader; confirm:(item:BusinessFinding)=>void;
  edit:(item:BusinessFinding, problem:string, done:()=>void)=>void;
}) {
  const [reviewed,setReviewed] = useState(false);
  const [problem,setProblem] = useState<string>();
  return <details id={"finding-"+item.id}>
    <summary>{item.problem} · {item.status==="DRAFT" ? "Szkic" :
      item.status==="CONFIRMED" ? "Potwierdzone" : item.status}</summary>
    <p>Krok AS-IS · {item.activity_ids.map(id=>activities.find(step=>step.id===id)?.label ?? id).join(", ")}</p>
    <p>Wersja ustalenia {item.revision} · {item.support_status==="REVIEWED" ? "Źródło przejrzane" :
      item.source_refs.length ? "Źródło podpięte" : "Brak źródła"}</p>
    {item.source_refs.map(source=><div key={source.link_id}>
      <p>{source.filename ?? source.document_id} · wersja {source.version_number ?? source.version_id}</p>
      <PagePreview key={`${source.document_id}/${source.version_id}/${source.page_number}`} source={source} read={read} context={`Ustalenie · wersja ${item.revision}`}/>
    </div>)}
    {item.status==="DRAFT" && item.source_refs.length>0 && <>
      <Form.Check id={`reviewed-source-${item.id}`} type="checkbox" aria-label="Sprawdziłem źródła" checked={reviewed} disabled={disabled}
        onChange={event=>setReviewed(event.target.checked)} label="Sprawdziłem źródła"/>
      <Button variant="outline-primary" disabled={disabled || !reviewed} onClick={()=>confirm(item)}>Potwierdź ustalenie</Button>
    </>}
    {(item.status==="DRAFT" || item.status==="CONFIRMED") && (problem===undefined ?
      <Button variant="outline-primary" disabled={disabled} onClick={()=>setProblem(item.problem)}>Edytuj ustalenie biznesowe</Button> :
      <Form onSubmit={event=>{
        event.preventDefault();
        if (problem.trim() && problem.trim()!==item.problem) {
          edit(item,problem.trim(),()=>setProblem(undefined));
        }
      }}>
        <label>Nowa treść ustalenia<Form.Control as="textarea" maxLength={4000} value={problem}
          disabled={disabled} onChange={event=>setProblem(event.target.value)} required/></label>
        <p>Nowa wersja wymaga ponownego potwierdzenia. Potwierdzone rekomendacje wrócą do przeglądu.</p>
        <Button type="submit" variant="outline-primary" disabled={disabled || !problem.trim() || problem.trim()===item.problem}>
          Zapisz nową wersję ustalenia
        </Button>
        <Button variant="outline-primary" type="button" disabled={disabled} onClick={()=>setProblem(undefined)}>Anuluj</Button>
      </Form>)}
    {history.length>0 && <details><summary>Historia wersji</summary>
      <ul>{history.map(old=><li key={old.revision}>Wersja {old.revision} · {old.problem}</li>)}</ul>
    </details>}
  </details>;
}

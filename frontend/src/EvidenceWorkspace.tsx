import {useEffect,useState} from "react";
import {Alert,Button,Form} from "react-bootstrap";
import type {components} from "./api/schema";
import type {EvidenceAction,EvidenceDraft,EvidenceFreshness,EvidenceManifest,EvidencePack,
  EvidenceTask,WorkflowRecord,trialClient} from "./api/client";

type Api = ReturnType<typeof trialClient>;
type Update = (operation:()=>Promise<WorkflowRecord>,done:()=>void)=>Promise<void>;
const taskLabels:Record<EvidenceTask,string> = {
  AS_IS_DRAFT:"Model AS-IS",FINDINGS_DRAFT:"Problemy i hipotezy",
  RECOMMENDATIONS_DRAFT:"Rekomendacje",
};
const statusLabels:Record<string,string> = {
  CURRENT:"Aktualne źródła i zależności",STALE:"Nieaktualne — przygotuj zastępstwo",
  UNAVAILABLE:"Źródło niedostępne",IMPORTED:"Zaimportowano",DISCARDED:"Odrzucony szkic",
  INACTIVE:"Nieaktywny",DRAFT:"Szkic",CONFIRMED:"Potwierdzony",REJECTED:"Odrzucony",
  ANSWER:"Odpowiedź zapisana",DEFER:"Odroczono",REOPEN:"Otwarte ponownie",
  SOURCE_LINKED:"Powiązane ze źródłem (nie zweryfikowano)",UNKNOWN:"Brak informacji",
  UNCERTAIN:"Niepewne",HYPOTHESIS:"Hipoteza",PROJECTION:"Przewidywana korzyść",
};
const fieldLabels:Record<string,string> = {
  label:"Czynność",role:"Rola",order:"Kolejność",next_keys:"Przejścia",problem:"Problem",
  cause_hypothesis:"Hipoteza przyczyny",impact:"Skutek",change:"Zmiana",
  expected_benefit:"Oczekiwana korzyść",tradeoff:"Kompromis",
};

function ReviewControl({locked,choices,submit}:{locked:boolean;
  choices:{action:EvidenceAction;label:string}[];submit:(action:EvidenceAction,reason:string)=>void}) {
  const [reason,setReason]=useState("");
  return <div>
    <label>Odpowiedź lub uzasadnienie<Form.Control as="textarea" rows={2} maxLength={4000}
      value={reason} disabled={locked} onChange={e=>setReason(e.target.value)}/></label>
    {choices.map(c=><Button variant="secondary" key={c.action} disabled={locked||!reason.trim()}
      onClick={()=>submit(c.action,reason.trim())}>{c.label}</Button>)}
  </div>;
}

function DraftView({draft,pack,manifest,freshness,locked,api,record,update}:{
  draft:EvidenceDraft;pack:EvidencePack;manifest:EvidenceManifest;freshness?:string;
  locked:boolean;api:Api;record:WorkflowRecord;update:Update;
}) {
  const [selected,setSelected]=useState<string[]>([]);
  const [orders,setOrders]=useState<Record<string,string>>({});
  const [preview,setPreview]=useState(false);
  const review=(index:number|null,action:EvidenceAction,reason:string)=>void update(
    ()=>api.evidenceReview(record,draft,index,action,reason),()=>{});
  const imported=manifest.import_events?.find(e=>e.draft_id===draft.draft_id);
  const discarded=manifest.review_events?.some(e=>e.draft_id===draft.draft_id&&e.action==="DISCARD");
  const ready=draft.items.filter(i=>selected.includes(i.key));
  const orderRequired=(i:EvidenceDraft["items"][number])=>draft.task==="AS_IS_DRAFT" &&
    (i.order==null || i.field_status.order!=="SOURCE_LINKED");
  const invalid=ready.some(i=>!(i.label??i.problem??i.change) ||
    (i.next_keys??[]).some(k=>!selected.includes(k)) ||
    (orderRequired(i)&&(!Number.isInteger(Number(orders[i.key]))||
      Number(orders[i.key])<1||Number(orders[i.key])>10000)));
  const canImport=!locked&&!imported&&!discarded&&freshness==="CURRENT"&&
    selected.length>0&&!invalid;
  return <details className="knowledge-group" open={preview||undefined}>
    <summary>{taskLabels[draft.task]} · {draft.items.length} elementów · {statusLabels[freshness??""]??"Aktualność niesprawdzona"}</summary>
    <p>Wersja szkicu {draft.revision}. Wynik MOCK, niezweryfikowana interpretacja.</p>
    <p>Fragmenty w pakiecie: {pack.coverage.selected_excerpts} · jednostki źródeł: {pack.coverage.source_units}
      {" · "}pominięte: {pack.coverage.omitted_units} · niedostępne: {pack.coverage.unavailable_units}.
      Pokrycie nie gwarantuje kompletności analizy.</p>
    <details><summary>Pakiet dowodowy i pominięcia</summary>
      {pack.excerpts.map(e=><div key={e.excerpt_id} className="evidence-inspector">
        <small>{e.kind} · {e.source_id} · wersja {e.version} · {e.location}</small>
        <pre>{e.text}</pre>
      </div>)}
      <pre>{JSON.stringify({omitted:pack.omitted,unavailable:pack.unavailable},null,2)}</pre>
    </details>
    {draft.items.map(i=><div className="knowledge-row" key={i.key}>
      <strong>{i.label??i.problem??i.change??"Brak głównej informacji"}</strong>
      {Object.entries(i.field_status).map(([field,status])=><div key={field}>
        <small>{fieldLabels[field]??field}: {statusLabels[status]??status}</small>
        <p>{String((i as unknown as Record<string,unknown>)[field]??"Nieustalone")}</p>
      </div>)}
      {(i.activity_refs??i.finding_refs??[]).map(ref=><small key={ref.id}>Powiązanie: {ref.id} / v{ref.revision} </small>)}
      {i.uncertainties.map(u=><p key={u.field}>{fieldLabels[u.field]??u.field}: {u.reason}</p>)}
      {i.citations.map((c,index)=><details key={index}><summary>Źródło · {fieldLabels[c.field]??c.field}</summary>
        <blockquote>{c.quote}</blockquote><small>{c.source_id} · v{c.version} · fragment {c.number} · pozycja {c.offset}</small>
        <pre>{pack.excerpts.find(e=>e.excerpt_id===c.excerpt_id)?.text}</pre>
      </details>)}
      {!imported&&!discarded&&<Form.Check type="checkbox" id={"select-"+draft.draft_id+"-"+i.key}
        label={"Importuj "+(i.label??i.problem??i.change??i.key)} checked={selected.includes(i.key)}
        disabled={locked} onChange={e=>{setPreview(false);setSelected(old=>e.target.checked?[...old,i.key]:old.filter(k=>k!==i.key));}}/>}
      {selected.includes(i.key)&&orderRequired(i)&&<label>Jawna kolejność · {i.label}
        <Form.Control type="number" min={1} max={10000} value={orders[i.key]??""}
          disabled={locked} onChange={e=>{setPreview(false);setOrders(old=>({...old,[i.key]:e.target.value}));}}/>
      </label>}
    </div>)}
    {!imported&&!discarded&&<><Button variant="secondary" disabled={!canImport}
      onClick={()=>setPreview(true)}>Podgląd importu</Button>
      {preview&&<div className="knowledge-row"><p>Utworzysz {selected.length} nowych artefaktów jako DRAFT.
        Import nie potwierdza faktów, nie zastępuje wcześniejszych artefaktów i nie rozstrzyga wyjątków.</p>
        <ul>{ready.map(i=><li key={i.key}>{i.label??i.problem??i.change}
          {orders[i.key]&&" · kolejność "+orders[i.key]}</li>)}</ul>
        <Button variant="primary" disabled={!canImport} onClick={()=>void update(()=>api.evidenceImport(
          record,draft,selected,Object.fromEntries(ready.filter(i=>orderRequired(i)).map(i=>[i.key,Number(orders[i.key])]))),()=>{})}>
          Importuj jako szkice</Button>
        <Button variant="secondary" onClick={()=>setPreview(false)}>Anuluj podgląd</Button>
      </div>}
      <details><summary>Odrzuć niewykorzystany szkic</summary><ReviewControl locked={locked}
        choices={[{action:"DISCARD",label:"Odrzuć szkic"}]} submit={(action,reason)=>review(null,action,reason)}/></details>
    </>}
    {imported&&<p>Zaimportowano {imported.artifacts.length} elementów. Dalsze decyzje w sekcji artefaktów.</p>}
    <h3>Wyjątki ({draft.exceptions.length})</h3>
    <p>Odpowiedzi są notatkami przeglądu, nie formalnymi decyzjami. Nierozstrzygnięte kwestie pozostają widoczne.</p>
    {draft.exceptions.map((e,index)=>{
      const last=manifest.review_events?.filter(r=>r.draft_id===draft.draft_id&&r.exception_index===index).at(-1);
      const choices:{action:EvidenceAction;label:string}[]=last&&last.action!=="REOPEN"
        ?[{action:"REOPEN",label:"Otwórz ponownie"}]:[{action:"ANSWER",label:"Zapisz odpowiedź"},{action:"DEFER",label:"Odrocz wyjątek"}];
      return <details key={index}><summary>{e.kind} · {e.question} · {last?statusLabels[last.action]:"Otwarte"}</summary>
        <p>{e.field}</p>
        {e.excerpt_ids.map(id=><blockquote key={id}>{pack.excerpts.find(s=>s.excerpt_id===id)?.text}</blockquote>)}
        {last&&<p>{last.reason}</p>}
        {!discarded&&<ReviewControl locked={locked} choices={choices} submit={(action,reason)=>review(index,action,reason)}/>}
      </details>;
    })}
  </details>;
}

export function EvidenceWorkspace({api,record,locked,update}:{api:Api;record:WorkflowRecord;
  locked:boolean;update:Update}) {
  const manifest=record.snapshot.evidence_first;
  const [sources,setSources]=useState<components["schemas"]["UploadedSource"][]>([]);
  const [file,setFile]=useState<File>();
  const [uploading,setUploading]=useState(false);
  const [sourceError,setSourceError]=useState("");
  const [task,setTask]=useState<EvidenceTask>("AS_IS_DRAFT");
  const [query,setQuery]=useState("");
  const [fresh,setFresh]=useState<EvidenceFreshness>();
  const [freshError,setFreshError]=useState("");
  const [refreshing,setRefreshing]=useState(false);
  const [reasons,setReasons]=useState<Record<string,string>>({});
  useEffect(()=>{
    let active=true;
    api.uploadedSources(record.workflow_id).then(r=>{if(active)setSources(r);}).catch(()=>{if(active)setSourceError("Nie udało się odczytać źródeł.");});
    if(manifest)api.evidenceFreshness(record).then(r=>{if(active)setFresh(r);}).catch(()=>{if(active)setFreshError("Nie udało się sprawdzić aktualności.");});
    return ()=>{active=false;};
  },[api,record,manifest]);
  async function refresh(){
    setRefreshing(true);setFresh(undefined);setFreshError("");
    try{setSources(await api.uploadedSources(record.workflow_id));if(manifest)setFresh(await api.evidenceFreshness(record));}
    catch{setFreshError("Nie udało się sprawdzić aktualności.");}
    finally{setRefreshing(false);}
  }
  async function upload(){
    if(!file||locked||uploading)return;
    setUploading(true);setSourceError("");setFresh(undefined);
    try{await api.uploadSource(record.workflow_id, file);setFile(undefined);await refresh();}
    catch{setSourceError("Nie udało się dodać pliku. Odśwież listę.");}
    finally{setUploading(false);}
  }
  const current=fresh?.state_version===record.state_version?fresh:undefined;
  const latestAttachments=new Map<string, EvidenceManifest["attachments"][number]>();
  for(const a of manifest?.attachments??[])latestAttachments.set(a.document_id+"/"+a.version_id,a);
  const runs=manifest?.run_events??[];
  const latestRuns=new Map(runs.map(r=>[r.run_id,r]));
  const stages=new Map(runs.filter(r=>r.pack).map(r=>[r.run_id,r.pack!]));
  const disabled=locked||uploading||refreshing;
  const artifacts=[
    ...(record.snapshot.as_is??[]).map(a=>({...a,kind:"AS_IS",title:a.label})),
    ...(record.snapshot.business_findings??[]).map(a=>({...a,kind:"BUSINESS_FINDING",title:a.problem})),
    ...(record.snapshot.recommendations??[]).map(a=>({...a,kind:"RECOMMENDATION",title:a.change})),
  ];
  const imports=new Map((manifest?.import_events??[]).flatMap(e=>e.artifacts.map(a=>[a.id,e.draft_id] as const)));
  return <section aria-label="Workspace Evidence-First">
    <h2>Evidence-First V4</h2><p>MOCK — materiały źródłowe, zadania i szkice. Bez automatycznego potwierdzania.</p>
    <h3>Materiały źródłowe</h3>
    <label>Plik Evidence-First<Form.Control type="file" accept=".pdf,.txt,.vtt" disabled={disabled}
      onChange={e=>setFile((e.target as HTMLInputElement).files?.[0])}/></label>
    <Button variant="secondary" disabled={disabled||!file} onClick={()=>void upload()}>Zapisz plik w próbie</Button>
    <Button variant="secondary" disabled={uploading||refreshing} onClick={()=>void refresh()}>Sprawdź aktualność źródeł</Button>
    {sourceError&&<Alert variant="warning">{sourceError}</Alert>}{freshError&&<Alert variant="warning">{freshError}</Alert>}
    <p>Do syntezy wchodzą tylko notatki tej analizy oraz jawnie dołączone wersje plików.</p>
    {sources.map(s=><details key={s.document_id} open={s.versions.some(v=>
      latestAttachments.get(s.document_id+"/"+v.version_id)?.selected===true)||undefined}><summary>{s.filename}</summary>
      {s.versions.map(v=>{
        const selected=latestAttachments.get(s.document_id+"/"+v.version_id)?.selected===true;
        return <div key={v.version_id}><p>Wersja {v.version_number} · {v.extraction_status} · {selected?"Dołączona":"Niedołączona"}</p>
          <Button variant="secondary" disabled={disabled} onClick={()=>void update(()=>api.evidenceAttach(record,s.document_id,v.version_id,!selected),()=>{})}>
            {selected?"Odłącz wersję":"Dołącz wersję"} {v.version_number}</Button>
        </div>;
      })}
    </details>)}
    {[...latestAttachments.values()].filter(a=>a.selected&&!sources.some(s=>s.document_id===a.document_id&&s.versions.some(v=>v.version_id===a.version_id))).map(a=>
      <div key={a.version_id}><p>Dołączone źródło niedostępne: {a.version_id}</p><Button variant="secondary" disabled={disabled}
        onClick={()=>void update(()=>api.evidenceAttach(record,a.document_id,a.version_id,false),()=>{})}>Odłącz niedostępne źródło</Button></div>)}
    <h3>Zadanie analityczne</h3>
    <label>Rodzaj syntezy<Form.Select value={task} disabled={disabled} onChange={e=>setTask(e.target.value as EvidenceTask)}>
      {Object.entries(taskLabels).map(([k,v])=><option key={k} value={k}>{v}</option>)}
    </Form.Select></label>
    <label>Zakres zadania<Form.Control value={query} maxLength={1000} disabled={disabled} onChange={e=>setQuery(e.target.value)}/></label>
    <Button variant="primary" disabled={disabled||!manifest} onClick={()=>void update(()=>api.evidenceTask(record,task,query),()=>{})}>Uruchom syntezę MOCK</Button>
    <p>Problemy wymagają czynności AS-IS, rekomendacje — potwierdzonego problemu. Nieaktualne importy trzeba wcześniej zastąpić.</p>
    <h3>Szkice i wyjątki</h3>
    {[...latestRuns.values()].reverse().map(run=>run.draft&&stages.get(run.run_id)?
      <DraftView key={run.run_id} draft={run.draft} pack={stages.get(run.run_id)!}
        manifest={manifest!} freshness={current?.drafts[run.draft.draft_id]} locked={disabled}
        api={api} record={record} update={update}/>:
      <p key={run.run_id}>Zadanie {taskLabels[stages.get(run.run_id)?.task??"AS_IS_DRAFT"]}: {run.status} {run.reason??""}</p>)}
    <h3>Artefakty analizy — formalne decyzje</h3>
    <p>Potwierdzenie dotyczy konkretnego artefaktu. Zastąpienie nieaktualnego szkicu wymaga odrzucenia go z powodem;
      najpierw rozstrzygnij zależne artefakty. Historia pozostaje dostępna.</p>
    {artifacts.map(a=>{
      const imported=imports.has(a.id), state=current?.artifacts[a.id];
      const inactive=["REJECTED","SUPERSEDED"].includes(a.status);
      return <div className="knowledge-row" key={a.id}><strong>{a.title}</strong>
        <p>{a.kind} · v{a.revision} · {statusLabels[a.status]??a.status}
          {imported&&" · "+(statusLabels[state??""]??"Aktualność niesprawdzona")}</p>
        {imported&&<small>Źródłowy szkic: {imports.get(a.id)}</small>}
        {!inactive&&a.status!=="CONFIRMED"&&<Button variant="secondary" disabled={disabled||(imported&&state!=="CURRENT")}
          onClick={()=>void update(()=>api.evidenceArtifactDecision(record,a.kind,a.id,a.revision,"CONFIRM"),()=>{})}>Potwierdź artefakt · {a.title}</Button>}
        {!inactive&&<details><summary>Odrzuć artefakt · {a.title}</summary>
          <label>Powód odrzucenia<Form.Control value={reasons[a.id]??""} maxLength={4000} disabled={disabled}
            onChange={e=>setReasons(old=>({...old,[a.id]:e.target.value}))}/></label>
          <Button variant="secondary" disabled={disabled||!reasons[a.id]?.trim()}
            onClick={()=>void update(()=>api.evidenceArtifactDecision(record,a.kind,a.id,a.revision,"REJECT",reasons[a.id]),()=>{})}>Odrzuć artefakt</Button>
        </details>}
      </div>;
    })}
  </section>;
}

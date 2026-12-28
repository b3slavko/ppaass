import {Button, Form, Alert} from "react-bootstrap";
import {useState, type ReactNode} from "react";
import type {MemoryEdit, MemoryEvent, Proposal, ProposalAction, ScopeField, ScopeItem} from "./api/client";
import { ScopeProposalEditor } from "./ScopeProposalEditor";
import { scopeLabels } from "./scope-fields";

const topics = new Map(Object.entries({
  deadline: "Termin i harmonogram", scope: "Zakres", metrics: "Mierniki",
  meetings: "Spotkania", team: "Zespół", risks: "Ryzyka", preference: "Styl pracy",
}));

const areas = {ANALYSIS:"Organizacja analizy", PROCESS:"Analizowany proces", LEGACY:"Do klasyfikacji"};
const categories = {
  NEED:"Potrzeba", FACT:"Fakt", RULE:"Reguła", PROBLEM:"Problem",
  CONSTRAINT:"Ograniczenie", DECISION:"Decyzja", QUESTION:"Pytanie",
};
const statuses = {
  OPEN:"Wymaga potwierdzenia", HYPOTHESIS:"Hipoteza", DECLARED:"Informacja deklarowana",
  CONFIRMED:"Fakt potwierdzony", DECISION:"Decyzja zatwierdzona",
};
type Area = MemoryEdit["area"];
type Status = keyof typeof statuses;
function areaOf(item: {area?:Area; topic:string}):Area {
  return item.area ?? (topics.has(item.topic) ? "ANALYSIS" : "LEGACY");
}
function automaticLabel(status:string) {
  return status==="OPEN" ? "Niewiadoma — nierozstrzygnięta" : status==="HYPOTHESIS" ?
    "Hipoteza robocza — niezweryfikowana" : "Robocze — zapis automatyczny";
}
function statusOptions() {
  return Object.entries(statuses).map(([id,label])=><option key={id} value={id}>{label}</option>);
}
type Topic = MemoryEdit["topic"];
type Props = {
  events: MemoryEvent[];
  disabled: boolean;
  save: (edit: MemoryEdit, done: () => void) => void;
};

export function TrialDecisions({events, disabled, save, restore, openCard}: Props & {
  openCard?:(id:string)=>void;
  restore:(version:number, entryId?:number)=>void;
}) {
  const [history,setHistory] = useState(false);
  const [query,setQuery] = useState("");
  const q = query.trim().toLocaleLowerCase("pl");
  const matches = (item:MemoryEvent)=>!q || [item.topic,topics.get(item.topic),item.text]
    .some(value=>value?.toLocaleLowerCase("pl").includes(q));
  const versions = events.filter((event,i)=>event.status!=="WITHDRAWN" && areaOf(event)!=="LEGACY" &&
    events.slice(i+1).some(later=>areaOf(later)===areaOf(event) && later.topic===event.topic));
  const [edit, setEdit] = useState<MemoryEdit>();
  const registers = {
    ANALYSIS:new Map<Topic,typeof events[number]>(), PROCESS:new Map<Topic,typeof events[number]>(),
    LEGACY:new Map<Topic,typeof events[number]>(),
  };
  for (const event of events) {
    const current = registers[areaOf(event)];
    if (event.status === "WITHDRAWN") current.delete(event.topic);
    else current.set(event.topic, event);
  }
  const area = edit?.area ?? "ANALYSIS";
  const current = registers[area];
  const choices = new Map<string,string>(area==="ANALYSIS" ? topics : []);
  for (const topic of current.keys()) if (!choices.has(topic)) choices.set(topic, topic);
  const [custom, setCustom] = useState("");
  const topicName = edit?.topic || custom.trim();
  const duplicate = !edit?.topic && [...choices].some(([key,label]) =>
    [key,label].some(name=>name.toLowerCase()===topicName.toLowerCase()));
  function select(topic: Topic, target:Area=area) {
    const entry = registers[target].get(topic);
    setEdit({area:target, topic, text:entry?.text ?? "", status:entry?.status ?? "OPEN"});
  }
  const done = () => {setEdit(undefined); setCustom("");};
  return <section className="trial-decisions">
    <h2>Ustalenia analityka</h2>
    <p>PAC korzysta z aktualnych wpisów w ograniczonym kontekście zadania. Zapis nie wysyła zapytania do AI.</p>
    <Form.Label htmlFor="register-search">Szukaj w rejestrze ustaleń</Form.Label>
    <Form.Control id="register-search" type="search" value={query} onChange={e=>setQuery(e.target.value)}/>
    {(Object.keys(areas) as Area[]).map(group=>{
      const entries = registers[group];
      if (group==="LEGACY" && !entries.size) return null;
      return <div key={group}>
        <h3>{areas[group]}</h3>
        {!entries.size && <p>Brak ustaleń</p>}
        {group==="LEGACY" && <p>Przepisz starsze wpisy do właściwego obszaru i wycofaj stare wersje.</p>}
        {[...entries].filter(([,item])=>matches(item)).map(([topic,item])=>{
          const name = topics.get(topic) ?? topic;
          return <div key={topic}>
            <strong>{name}</strong> · {item.status!=="WITHDRAWN" && (item.knowledge_policy ? automaticLabel(item.status) :
              item.human_confirmation ? "Potwierdzone przez analityka — deklaracja" : statuses[item.status])}
            {item.category && <small>{categories[item.category]}</small>}
            <p>{item.text}</p>
            {item.proposal_id && openCard && <Button variant="secondary" onClick={()=>openCard(item.proposal_id!)}>
              Źródło ustalenia · {name}
            </Button>}
            {item.knowledge_policy && item.status==="DECLARED" && item.entry_id && <small>
              Potwierdzenie w rozmowie: <code>Potwierdzam ustalenie: {item.entry_id}@{item.state_version}</code>
            </small>}
            <Button variant="secondary" disabled={disabled || !!edit} onClick={()=>select(topic,group)}>
              {group==="LEGACY" ? "Przejrzyj" : "Edytuj"} · {name}
            </Button>
          </div>;
        })}
      </div>;
    })}
    {versions.length>0 && <>
      <Button variant="secondary" aria-expanded={history} onClick={()=>setHistory(!history)}>Historia ustaleń</Button>
      {history && versions.filter(matches).slice().reverse().map(v=><div key={`${v.entry_id ?? v.topic}/${v.state_version}`}>
        <strong>{areas[areaOf(v)]} · {topics.get(v.topic) ?? v.topic}</strong>
        <p>Wersja {v.state_version} · {v.status!=="WITHDRAWN" && (v.knowledge_policy ? automaticLabel(v.status) :
          v.human_confirmation ? "Potwierdzone przez analityka — deklaracja" : statuses[v.status])}</p>
        <p>{v.text}</p>
        {v.proposal_id && openCard && <Button variant="secondary" onClick={()=>openCard(v.proposal_id!)}>
          Źródło wersji {v.state_version}
        </Button>}
        <Button variant="secondary" disabled={disabled || !!edit} onClick={()=>{
          if (confirm("Przywrócić tę wersję jako bieżącą? Obecna trafi do historii.")) restore(v.state_version,v.entry_id);
        }}>Przywróć wersję {v.state_version}</Button>
      </div>)}
    </>}
    {!edit ? <Button variant="secondary" disabled={disabled} onClick={()=>select(
      [...topics.keys()].find(t=>!current.has(t)) ?? ""
    )}>Dodaj ustalenie</Button> :
      <fieldset disabled={disabled}>
        {area!=="LEGACY" && <>
        <label>Obszar<Form.Select value={area} onChange={e=>{
          setCustom(""); select("",e.target.value as Area);
        }}>
          <option value="ANALYSIS">{areas.ANALYSIS}</option>
          <option value="PROCESS">{areas.PROCESS}</option>
        </Form.Select></label>
        <label>Temat<Form.Select value={edit.topic} onChange={e=>select(e.target.value as Topic)}>
          {[...choices].map(([id,label])=><option key={id} value={id}>{label}</option>)}
          <option value="">+ Własny temat</option>
        </Form.Select></label>
        {!edit.topic && <label>Nazwa tematu<Form.Control value={custom} maxLength={80}
          onChange={e=>setCustom(e.target.value)}/></label>}
        {duplicate && <p>Wybierz istniejący temat z listy.</p>}
        <label>Status wpisu<Form.Select value={edit.status}
          onChange={e=>setEdit({...edit,status:e.target.value as MemoryEdit["status"]})}>
          {statusOptions()}
        </Form.Select></label>
        <label>Treść ustalenia<Form.Control as="textarea" maxLength={500} rows={4} value={edit.text}
          onChange={e=>setEdit({...edit,text:e.target.value})}/></label>
        <small>{edit.text.length}/500 · Jeden wpis na temat. Historia zmian pozostaje w eksporcie.</small>
        <Button variant="primary" className="send" disabled={!edit.text.trim() || !topicName || topicName.toLowerCase()==="analyst_memory" || duplicate} onClick={()=>save({...edit,topic:topicName},done)}>Zapisz ustalenie</Button></>}
        <Button variant="secondary" onClick={done}>Anuluj</Button>
        {current.has(edit.topic) && <Button variant="secondary" onClick={()=>{
          if (confirm("Wycofać wpis z bieżących ustaleń? Historia pozostanie w próbie.")) {
            save({area,topic:edit.topic,status:"WITHDRAWN",text:""},done);
          }
        }}>Wycofaj wpis</Button>}
      </fieldset>}
  </section>;
}

function activeEntries(events:Props["events"]) {
  const entries = new Map<string,Props["events"][number] & {entry_id:number}>();
  for (const event of events) {
    const area = areaOf(event);
    if (area==="LEGACY") continue;
    const key = area+"/"+event.topic.toLowerCase();
    const entry_id = entries.get(key)?.entry_id ?? event.entry_id ?? event.state_version;
    entries.set(key,{...event,area,entry_id});
  }
  return [...entries.values()].filter(e=>e.status!=="WITHDRAWN");
}

export function ProposalCard({card,events,disabled,resolve,scope,openScope,evidence,turnVersion}: Omit<Props,"save"> & {
  card:Proposal;
  scope:Partial<Record<ScopeField, ScopeItem>>;
  openScope:(field:ScopeField)=>void;
  evidence?:ReactNode;
  turnVersion?:number;
  resolve:(action:ProposalAction)=>void;
}) {
  const [draft,setDraft] = useState<string>();
  const [scopeEditor, setScopeEditor] = useState(false);
  const area = areaOf(card);
  const [status,setStatus] = useState<Status>(card.status ?? "OPEN");
  const stale = events.some(e=>areaOf(e)===area && e.topic.toLowerCase()===card.topic.toLowerCase() &&
    e.state_version>card.base_version);
  const applied = events.find(e=>e.proposal_id===card.id &&
    e.state_version===card.resolution?.state_version);
  const title = topics.get(card.topic) ?? card.topic;
  const savedField = card.resolution?.scope_field;
  const entries = activeEntries(events);
  const [category,setCategory] = useState(card.category);
  const [group,setGroup] = useState<Area>(area);
  const [target,setTarget] = useState(0);
  const [topic,setTopic] = useState(card.previous ? "" : title);
  const choices = entries.filter(e=>e.area===group);
  const selected = choices.find(e=>e.entry_id===target);
  const name = topic.trim().replace(/\s+/g," ").toLowerCase();
  const duplicate = !target && choices.some(e=>[e.topic,topics.get(e.topic)]
    .some(label=>label?.toLowerCase()===name));
  const invalid = target ? !selected : duplicate || !name || name==="analyst_memory";
  function approve() {
    if (invalid || group==="LEGACY") return;
    const destination = selected
      ? {target_id:selected.entry_id,target_version:selected.state_version}
      : {target_id:0,target_version:0,area:group,topic};
    if (selected && !confirm("Zastąpić wpis „"+selected.topic+"”?\n\nObecnie: "+selected.text+
      "\n\nPo zmianie: "+(draft ?? card.text)+"\n\nPoprzednia wersja pozostanie w historii.")) return;
    resolve({action:"APPROVE",category,status,text:draft,...destination});
  }
  return <section className="trial-proposal" aria-label={"Propozycja · "+title}>
    <div>{areas[area]}</div>
    <strong>{title}</strong>
    <div>{card.resolution?.action === "AUTO_LINK" ? "Dodatkowe źródło" :
      card.conflict ? "Sprzeczność do sprawdzenia" :
      card.previous ? "Proponowana zmiana" : "Nowe ustalenie"}</div>
    {!card.resolution && card.knowledge_review?.disposition === "DEFERRED" &&
      <p>Odroczone przez analityka — nadal do rozstrzygnięcia.</p>}
    {!card.resolution && !card.knowledge_review && turnVersion && <details>
      <summary>Odłóż do późniejszego przeglądu</summary>
      <code>Odłóż propozycję: {card.id}@{turnVersion}</code>
    </details>}
    {!card.resolution && card.knowledge_review_reason && <p>
      {card.knowledge_review_reason === "IDENTITY_OR_CONFLICT_REVIEW"
        ? "Sprawdź zgodność z wcześniejszymi ustaleniami."
        : "Wymaga przeglądu przed zapisem."}
    </p>}
    {card.previous && <p><b>{card.previous.status==="OPEN" ? "Do wyjaśnienia" : "Poprzedni wpis"}</b> · {card.previous.text}</p>}
    <p><b>Proponowana treść</b> · {card.text}</p>
    {evidence ?? <details><summary>Źródło · wiadomość analityka</summary><p>{card.quote}</p></details>}
    {card.recommendation && <p><b>Proponowane działanie</b> · {card.recommendation}</p>}
    <p><b>Możliwy wpływ</b> · {card.impact}</p>
    {applied && <p>Zapisano w „{areas[areaOf(applied)]}” · {topics.get(applied.topic) ?? applied.topic}</p>}
    {savedField ? <p className="trial-result">
      Zapisano w zakresie · wersja {card.resolution?.scope_revision} ·{" "}
      <a href={"#scope-"+savedField} onClick={event => {event.preventDefault(); openScope(savedField);}}>
        {scopeLabels[savedField]}
      </a>
    </p> : card.resolution?.action === "AUTO_LINK" ? <p className="trial-result">
      Połączono automatycznie kolejne źródło z istniejącym ustaleniem. Status pozostaje roboczy.
    </p> : card.resolution?.action === "AUTO_ADMIT" ? <p className="trial-result">
      {automaticLabel(card.status ?? "DECLARED")}. Nie jest to potwierdzenie faktu.
    </p> : card.resolution ? <p className="trial-result">{applied ?
      "Zatwierdzono w wersji "+applied.state_version+" · "+(applied.status==="WITHDRAWN" ? "" : statuses[applied.status])+" · "+applied.text : "Odrzucono"}</p> : <>
      {area!=="LEGACY" && !scopeEditor &&
        <Button variant="secondary" disabled={disabled} onClick={()=>setScopeEditor(true)}>
          Uzupełnij zakres
        </Button>}
      {scopeEditor ? <ScopeProposalEditor card={card} scope={scope} disabled={disabled}
        save={resolve} cancel={()=>setScopeEditor(false)}/> :
        area==="LEGACY" ? <p>Dodaj wpis ręcznie we właściwym obszarze.</p> : stale ? <p>Wpis zmienił się później. Ta propozycja jest nieaktualna.</p> :
        <>
          <label>Obszar zapisu<Form.Select disabled={disabled} value={group} onChange={e=>{
            setGroup(e.target.value as Area); setTarget(0);
          }}>
            <option value="ANALYSIS">{areas.ANALYSIS}</option>
            <option value="PROCESS">{areas.PROCESS}</option>
          </Form.Select></label>
          <label>Powiązanie z ustaleniem<Form.Select disabled={disabled} value={target}
            onChange={e=>setTarget(Number(e.target.value))}>
            <option value={0}>Nowe ustalenie</option>
            {choices.map(e=><option key={e.entry_id} value={e.entry_id}>
              Aktualizuj · {topics.get(e.topic) ?? e.topic}
            </option>)}
          </Form.Select></label>
          {selected ? <p><b>Aktualizujesz wpis</b> · {selected.text}</p> :
            <label>Nazwa ustalenia<Form.Control disabled={disabled} value={topic} maxLength={80}
              onChange={e=>setTopic(e.target.value)}/></label>}
          {duplicate && <p>Wybierz istniejące ustalenie z listy albo zmień nazwę.</p>}
          <label>Kategoria<Form.Select disabled={disabled} value={category ?? ""}
            onChange={e=>setCategory(e.target.value as keyof typeof categories)}>
            {!category && <option value="">Bez kategorii</option>}
            {Object.entries(categories).map(([id,label])=><option key={id} value={id}>{label}</option>)}
          </Form.Select></label>
          <label>Status biznesowy<Form.Select disabled={disabled} value={status}
            onChange={e=>setStatus(e.target.value as Status)}>{statusOptions()}</Form.Select></label>
          {selected ? <p><b>Po zmianie</b> · {draft ?? card.text}</p> :
            <p>Nowy wpis pozostawi dotychczasowe ustalenia bez zmian.</p>}
          {draft !== undefined && <label>Treść decyzji<Form.Control as="textarea" rows={3} maxLength={500}
            disabled={disabled} value={draft} onChange={e=>setDraft(e.target.value)}/></label>}
          <Button variant="primary" className="send" disabled={disabled || invalid || (draft!==undefined && !draft.trim())}
            onClick={approve}>
            {selected ? "Zastąp istniejące" : "Dodaj ustalenie"}
          </Button>
          <Button variant="secondary" disabled={disabled} onClick={()=>setDraft(draft===undefined ? card.text : undefined)}>
            {draft===undefined ? "Edytuj" : "Anuluj edycję"}
          </Button>
        </>}
      <Button variant="secondary" disabled={disabled} onClick={()=>resolve({action:"REJECT"})}>Odrzuć propozycję</Button>
    </>}
  </section>;
}

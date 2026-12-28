import {Alert, Button, Form, Modal} from "react-bootstrap";
import {useState} from "react";
import type {MemoryEvent, ObservationView, Proposal, TrialTurn} from "./api/client";

type Pending = {card:Proposal; turn:TrialTurn};
type Selection = {key:string; ref:string; label:string; text:string};

export function pendingKnowledge(turns:TrialTurn[]):Pending[] {
  return turns.flatMap(turn=>(turn.proposals ?? []).filter(card=>!card.resolution)
    .map(card=>({card,turn})));
}

function currentKnowledge(events:MemoryEvent[]) {
  const active = new Map<string,MemoryEvent>();
  for (const event of events) {
    const key = (event.area ?? "LEGACY")+"/"+event.topic.toLowerCase();
    active.set(key,event);
  }
  return [...active.values()].filter(event=>event.knowledge_policy?.disposition==="OPERATIONAL" &&
    event.entry_id !== undefined && event.status!=="WITHDRAWN");
}

export function operationalKnowledge(events:MemoryEvent[]) {
  return currentKnowledge(events).filter(event=>event.status==="DECLARED");
}

export function unresolvedKnowledge(events:MemoryEvent[]) {
  return currentKnowledge(events).filter(event=>["OPEN","HYPOTHESIS"].includes(event.status));
}

function isConflict(card:Proposal) {
  return card.conflict || card.knowledge_review_reason==="IDENTITY_OR_CONFLICT_REVIEW";
}

export function KnowledgeInbox({turns,events,observations,locked,formalBlocked,openQuality,openCard,openRegister,submit,error,blocked,refresh}: {
  turns:TrialTurn[]; events:MemoryEvent[]; observations?:ObservationView; locked:boolean; formalBlocked:boolean;
  openQuality:()=>void; openCard:(id:string)=>void; openRegister:()=>void;
  error:string; blocked:boolean; refresh:()=>void;
  submit:(message:string,done:()=>void)=>void;
}) {
  const pending = pendingKnowledge(turns);
  const operational = operationalKnowledge(events);
  const unresolved = unresolvedKnowledge(events);
  const [selected,setSelected] = useState<string[]>([]);
  const [kind,setKind] = useState<"defer"|"confirm">("defer");
  const [preview,setPreview] = useState(false);
  const [query,setQuery] = useState("");
  const q = query.trim().toLocaleLowerCase("pl");
  const matches = (label:string,text:string)=>!q || (label+" "+text).toLocaleLowerCase("pl").includes(q);
  const candidates:Selection[] = kind==="defer" ? pending
    .filter(({card,turn})=>!card.knowledge_review && turn.state_version!==undefined)
    .map(({card,turn})=>({key:card.id,ref:card.id+"@"+turn.state_version,label:card.topic,text:card.text}))
    : operational.map(event=>({key:String(event.entry_id),ref:event.entry_id+"@"+event.state_version,
      label:event.topic,text:event.text}));
  const chosen = candidates.filter(item=>selected.includes(item.key));
  function toggle(key:string) {
    setSelected(previous=>previous.includes(key) ? previous.filter(id=>id!==key)
      : previous.length<4 ? [...previous,key] : previous);
  }
  function selectControl(key:string,label:string) {
    return <Form.Check type="checkbox" label={label} checked={selected.includes(key)}
      disabled={locked || (selected.length>=4 && !selected.includes(key))}
      id={"knowledge-select-"+kind+"-"+key} onChange={()=>toggle(key)}/>;
  }
  const groups = [
    {label:"Sprzeczności i zgodność", items:pending.filter(({card})=>isConflict(card))},
    {label:"Do przeglądu",items:pending.filter(({card})=>!isConflict(card) && !card.knowledge_review)},
    {label:"Odroczone",items:pending.filter(({card})=>!isConflict(card) && !!card.knowledge_review)},
  ];
  function submitBatch() {
    if (locked || !chosen.length || chosen.length!==selected.length) return;
    const prefix = kind==="confirm" ? (chosen.length===1 ? "Potwierdzam ustalenie: " : "Potwierdzam ustalenia: ")
      : (chosen.length===1 ? "Odłóż propozycję: " : "Odłóż propozycje: ");
    submit(prefix+chosen.map(item=>item.ref).join(", "),()=>{setPreview(false);setSelected([]);});
  }
  return <section className="knowledge-inbox" aria-label="Kolejka wiedzy">
    <h2>Wiedza — wyjątki</h2>
    <p role="status">{pending.length+unresolved.length} do rozstrzygnięcia · {operational.length} roboczych</p>
    <Button variant="secondary" onClick={openRegister}>Pełny rejestr i historia</Button>
    {error && <Alert variant="danger" role="alert">{error}
      {blocked && <Button variant="secondary" onClick={refresh}>Sprawdź stan wiedzy</Button>}
    </Alert>}
    {formalBlocked && <div className="knowledge-group">
      <strong>Formalna bramka niespełniona</strong>
      <p>Weryfikacja wiedzy nie zastępuje wymaganych decyzji i reguł jakości.</p>
      <Button variant="secondary" onClick={openQuality}>Sprawdź formalne wymagania</Button>
    </div>}
    {!pending.length && !unresolved.length && <p>Brak otwartych propozycji. Możesz kontynuować analizę.</p>}
    {observations && <details className="knowledge-group" open={observations.relations.some(r=>r.kind==="POSSIBLE_CONFLICT" && r.status==="ACTIVE") || undefined}>
      <summary>Zarejestrowane obserwacje ({observations.observations.length}) — nie są zatwierdzonymi faktami</summary>
      <p>Rejestracja nie zastępuje rozstrzygnięcia. Cytat i interpretacja mogą się różnić.</p>
      <p>{observations.observations.filter(o=>o.review_required).length} obserwacji z otwartym przeglądem lub relacją ·
        {" "}{observations.coverage.filter(c=>c.status!=="REVIEWED").length} niepełnych lub nieudanych jednostek źródła.</p>
      {observations.observations.filter(o=>matches(o.topic,o.proposed_text)).map(o=>
        <div className="knowledge-row" key={o.observation_id}>
          <strong>{o.topic}</strong><p>{o.proposed_text}</p>
          <small>{o.disposition==="QUARANTINED" ? "Materiał audytowy — niezweryfikowany" : "Obserwacja — niezweryfikowana"}
            {" · "}{o.proposed_status==="HYPOTHESIS" ? "Hipoteza" : o.proposed_status==="OPEN" ? "Nierozstrzygnięte" : "Interpretacja"}
            {" · "}{o.review_state==="REJECTED" ? "Odrzucone" : o.review_state==="HISTORICAL_LINK" ? "Historyczne powiązanie" :
              o.review_state==="LINKED" ? "Powiązane z rejestrem" : "Sprawdź stan przeglądu"}
            {o.freshness!=="CURRENT_SOURCE" && " · Źródło nieaktualne lub nieustalone"}</small>
          {o.source_context!==null && <details><summary>Treść źródłowa</summary><p>{o.source_context}</p></details>}
          {!o.source_verified_at_read && <small>Źródło niezweryfikowane podczas odczytu.</small>}
          <small>Źródło: {o.source.kind==="DOCUMENT_VERSION" ? "dokument" : "rozmowa"} · wersja {o.source.version}</small>
          {o.proposal_ids[0] && turns.some(t=>t.proposals?.some(p=>p.id===o.proposal_ids[0])) &&
            <Button variant="secondary" onClick={()=>openCard(o.proposal_ids[0])}>Źródło obserwacji · {o.topic}</Button>}
        </div>)}
      <h3>Możliwe powiązania ({observations.relations.length})</h3>
      {observations.relations.map(r=>{
        const left=observations.observations.find(o=>o.observation_id===r.left_id);
        const right=observations.observations.find(o=>o.observation_id===r.right_id);
        return <div key={r.relation_id} className="knowledge-row">
          <strong>{r.kind==="POSSIBLE_CONFLICT" ? "Możliwa sprzeczność" : "Możliwy duplikat"}{r.status==="STALE" ? " — historyczny" : ""}</strong>
          <p>{left?.proposed_text} / {right?.proposed_text}</p><small>Propozycja powiązania, bez zmiany autoryzacji.</small>
        </div>;
      })}
    </details>}
    <Form.Label htmlFor="knowledge-search">Szukaj w wiedzy i wyjątkach</Form.Label>
    <Form.Control id="knowledge-search" type="search" value={query} onChange={e=>setQuery(e.target.value)}/>
    <div className="knowledge-toolbar" role="group" aria-label="Działanie zbiorcze">
      <Button variant="secondary" aria-pressed={kind==="defer"} onClick={()=>{setKind("defer");setSelected([]);}}>
        Odłóż do przeglądu
      </Button>
      <Button variant="secondary" aria-pressed={kind==="confirm"} onClick={()=>{setKind("confirm");setSelected([]);}}>
        Potwierdź robocze
      </Button>
    </div>
    <small>Wybierz maksymalnie 4 pozycje. Żadna nie jest zaznaczona automatycznie.
      Potwierdzenie podlega kontroli źródła i konfliktów na serwerze.</small>
    {groups.map(group=><section className="knowledge-group" key={group.label}>
      <h3>{group.label} ({group.items.length})</h3>
      {group.items.filter(({card})=>matches(card.topic,card.text)).map(({card,turn})=>
        <div className="knowledge-row" key={card.id}>
          {kind==="defer" && !card.knowledge_review && turn.state_version!==undefined &&
            selectControl(card.id,"Wybierz propozycję: "+card.topic)}
          <strong>{card.topic}</strong><p>{card.text}</p>
          <small>{card.knowledge_review ? "Odroczone — nadal nierozstrzygnięte" :
            isConflict(card) ? "Sprawdź zgodność przed zapisem" : "Wymaga decyzji"} · {card.source?.filename ?? "Rozmowa"}</small>
          <Button variant="secondary" onClick={()=>openCard(card.id)}>Przejrzyj · {card.topic}</Button>
        </div>)}
    </section>)}
    {!!unresolved.length && <section className="knowledge-group">
      <h3>Niewiadome i hipotezy ({unresolved.length})</h3>
      <p>Zapisano roboczo, ale nie rozstrzygnięto. Weryfikuj w pełnym rejestrze.</p>
      {unresolved.filter(event=>matches(event.topic,event.text)).map(event=>
        <div className="knowledge-row" key={event.entry_id}>
          <strong>{event.topic}</strong><p>{event.text}</p>
          <small>{event.status==="OPEN" ? "Niewiadoma — nierozstrzygnięta" : "Hipoteza — niezweryfikowana"}</small>
          {event.proposal_id && <Button variant="secondary" onClick={()=>openCard(event.proposal_id!)}>
            Źródło i zapis · {event.topic}
          </Button>}
          <Button variant="secondary" onClick={openRegister}>Przejdź do rejestru</Button>
        </div>)}
    </section>}
    <details key={kind} open={kind==="confirm" || undefined} className="knowledge-group">
      <summary>Wiedza robocza ({operational.length})</summary>
      {operational.filter(event=>matches(event.topic,event.text)).map(event=>
        <div className="knowledge-row" key={event.entry_id}>
          {kind==="confirm" && selectControl(String(event.entry_id),"Wybierz ustalenie: "+event.topic)}
          <strong>{event.topic}</strong><p>{event.text}</p><small>Robocze — zapis automatyczny</small>
          {event.proposal_id && <Button variant="secondary" onClick={()=>openCard(event.proposal_id!)}>
            Źródło i zapis · {event.topic}
          </Button>}
        </div>)}
    </details>
    {q && !observations?.observations.some(o=>matches(o.topic,o.proposed_text)) &&
      !pending.some(({card})=>matches(card.topic,card.text)) &&
      ![...operational,...unresolved].some(event=>matches(event.topic,event.text)) && <p>Brak wyników wyszukiwania.</p>}
    <p role="status">Wybrano {chosen.length} z maks. 4</p>
    <Button variant="primary" disabled={locked || !chosen.length} onClick={()=>setPreview(true)}>
      Sprawdź wybór ({chosen.length})
    </Button>
    <Modal show={preview} onHide={()=>setPreview(false)} aria-labelledby="knowledge-batch-title">
      <Modal.Header closeButton><Modal.Title id="knowledge-batch-title">
        {kind==="confirm" ? "Potwierdzenie ustaleń" : "Odroczenie propozycji"}
      </Modal.Title></Modal.Header>
      <Modal.Body>
        {error && <Alert variant="danger" role="alert">{error}</Alert>}
        <p>{kind==="confirm" ? "Potwierdzasz dokładnie te deklaracje, nie niezależną weryfikację ani decyzję biznesową."
          : "Te propozycje pozostaną nierozstrzygnięte i dostępne do przeglądu."}</p>
        <ul>{chosen.map(item=><li key={item.key}><strong>{item.label}</strong><p>{item.text}</p></li>)}</ul>
        <p>Operacja lokalna, bez wywołania AI. W razie nieaktualnego wyboru cała operacja zostanie odrzucona.</p>
      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={()=>setPreview(false)}>Anuluj</Button>
        <Button variant="primary" disabled={locked || !chosen.length} onClick={submitBatch}>
          {kind==="confirm" ? "Potwierdź wybrane" : "Odłóż wybrane"}
        </Button>
      </Modal.Footer>
    </Modal>
  </section>;
}

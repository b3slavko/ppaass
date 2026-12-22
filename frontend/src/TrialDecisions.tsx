import {useState} from "react";
import type {MemoryEdit, Proposal, ProposalAction} from "./api/client";

const topics = new Map(Object.entries({
  deadline: "Termin i harmonogram", scope: "Zakres", metrics: "Mierniki",
  meetings: "Spotkania", team: "Zespół", risks: "Ryzyka", preference: "Styl pracy",
}));

type Topic = MemoryEdit["topic"];
type Props = {
  events: (MemoryEdit & {state_version: number})[];
  disabled: boolean;
  save: (edit: MemoryEdit, done: () => void) => void;
};

export function TrialDecisions({events, disabled, save}: Props) {
  const [edit, setEdit] = useState<MemoryEdit>();
  const current = new Map<Topic, MemoryEdit>();
  for (const event of events) {
    if (event.status === "WITHDRAWN") current.delete(event.topic);
    else current.set(event.topic, event);
  }
  const choices = new Map(topics);
  for (const topic of current.keys()) if (!choices.has(topic)) choices.set(topic, topic);
  const [custom, setCustom] = useState("");
  const topicName = edit?.topic || custom.trim();
  const duplicate = !edit?.topic && [...choices].some(([key,label]) =>
    [key,label].some(name=>name.toLowerCase()===topicName.toLowerCase()));
  function select(topic: Topic) {
    const entry = current.get(topic);
    setEdit({topic, text:entry?.text ?? "", status:entry?.status ?? "DECISION"});
  }
  const done = () => {setEdit(undefined); setCustom("");};
  return <section className="trial-decisions">
    <h2>Ustalenia analityka</h2>
    <p>W tej próbie PAC otrzyma aktualne wpisy z każdą wiadomością. Zapis nie wysyła zapytania do AI.</p>
    {[...current].map(([topic,item])=><div key={topic}>
      <strong>{choices.get(topic)}</strong> · {item.status==="OPEN" ? "Do wyjaśnienia" : "Decyzja"}
      <p>{item.text}</p>
      <button disabled={disabled || !!edit} onClick={()=>select(topic)}>Edytuj · {choices.get(topic)}</button>
    </div>)}
    {!edit ? <button disabled={disabled} onClick={()=>select(
      [...topics.keys()].find(t=>!current.has(t)) ?? ""
    )}>Dodaj ustalenie</button> :
      <fieldset disabled={disabled}>
        <label>Temat<select value={edit.topic} onChange={e=>select(e.target.value as Topic)}>
          {[...choices].map(([id,label])=><option key={id} value={id}>{label}</option>)}
          <option value="">+ Własny temat</option>
        </select></label>
        {!edit.topic && <label>Nazwa tematu<input value={custom} maxLength={80}
          onChange={e=>setCustom(e.target.value)}/></label>}
        {duplicate && <p>Wybierz istniejący temat z listy.</p>}
        <label>Status wpisu<select value={edit.status}
          onChange={e=>setEdit({...edit,status:e.target.value as MemoryEdit["status"]})}>
          <option value="DECISION">Decyzja</option>
          <option value="OPEN">Do wyjaśnienia</option>
        </select></label>
        <label>Treść ustalenia<textarea maxLength={500} rows={4} value={edit.text}
          onChange={e=>setEdit({...edit,text:e.target.value})}/></label>
        <small>{edit.text.length}/500 · Jeden wpis na temat. Historia zmian pozostaje w eksporcie.</small>
        <button className="send" disabled={!edit.text.trim() || !topicName || duplicate} onClick={()=>save({...edit,topic:topicName},done)}>Zapisz ustalenie</button>
        <button onClick={done}>Anuluj</button>
        {current.has(edit.topic) && <button onClick={()=>{
          if (confirm("Wycofać wpis z bieżących ustaleń? Historia pozostanie w próbie.")) {
            save({topic:edit.topic,status:"WITHDRAWN",text:""},done);
          }
        }}>Wycofaj wpis</button>}
      </fieldset>}
  </section>;
}

export function ProposalCard({card,events,disabled,resolve}: Omit<Props,"save"> & {
  card:Proposal;
  resolve:(action:ProposalAction)=>void;
}) {
  const [draft,setDraft] = useState<string>();
  const stale = events.some(e=>e.topic.toLowerCase()===card.topic.toLowerCase() &&
    e.state_version>card.base_version);
  const applied = events.find(e=>e.state_version===card.resolution?.state_version);
  const title = topics.get(card.topic) ?? card.topic;
  return <section className="trial-proposal" aria-label={"Propozycja · "+title}>
    <strong>{title}</strong>
    <div>{card.conflict ? "Sprzeczność do sprawdzenia" :
      card.previous ? "Proponowana zmiana" : "Nowe ustalenie"}</div>
    {card.previous && <p><b>{card.previous.status==="OPEN" ? "Do wyjaśnienia" : "Poprzedni wpis"}</b> · {card.previous.text}</p>}
    <p><b>Propozycja PAC</b> · {card.text}</p>
    <p><b>Źródło</b> · „{card.quote}”</p>
    <p><b>Możliwy wpływ</b> · {card.impact}</p>
    {card.resolution ? <p className="trial-result">{applied ?
      "Zatwierdzono w wersji "+applied.state_version+" · "+applied.text : "Odrzucono"}</p> : <>
      {stale ? <p>Wpis zmienił się później. Ta propozycja jest nieaktualna.</p> :
        <>
          {draft !== undefined && <label>Treść decyzji<textarea rows={3} maxLength={500}
            disabled={disabled} value={draft} onChange={e=>setDraft(e.target.value)}/></label>}
          <button className="send" disabled={disabled || (draft!==undefined && !draft.trim())}
            onClick={()=>resolve({action:"APPROVE",text:draft})}>
            {draft===undefined ? "Zatwierdź" : "Zatwierdź po edycji"}
          </button>
          <button disabled={disabled} onClick={()=>setDraft(draft===undefined ? card.text : undefined)}>
            {draft===undefined ? "Edytuj" : "Anuluj edycję"}
          </button>
        </>}
      <button disabled={disabled} onClick={()=>resolve({action:"REJECT"})}>Odrzuć propozycję</button>
    </>}
  </section>;
}

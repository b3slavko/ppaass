import {useState} from "react";
import type {MemoryEdit} from "./api/client";

const topics = {
  deadline: "Termin i harmonogram", scope: "Zakres", metrics: "Mierniki",
  meetings: "Spotkania", team: "Zespół", risks: "Ryzyka", preference: "Styl pracy",
} satisfies Record<MemoryEdit["topic"], string>;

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
  function select(topic: Topic) {
    const entry = current.get(topic);
    setEdit({topic, text:entry?.text ?? "", status:entry?.status ?? "DECISION"});
  }
  const done = () => setEdit(undefined);
  return <section className="trial-decisions">
    <h2>Ustalenia analityka</h2>
    <p>W tej próbie PAC otrzyma aktualne wpisy z każdą wiadomością. Zapis nie wysyła zapytania do AI.</p>
    {[...current].map(([topic,item])=><div key={topic}>
      <strong>{topics[topic]}</strong> · {item.status==="OPEN" ? "Do wyjaśnienia" : "Decyzja"}
      <p>{item.text}</p>
      <button disabled={disabled || !!edit} onClick={()=>select(topic)}>Edytuj · {topics[topic]}</button>
    </div>)}
    {!edit ? <button disabled={disabled} onClick={()=>select(
      (Object.keys(topics) as Topic[]).find(t=>!current.has(t)) ?? "deadline"
    )}>{current.size===7 ? "Zmień ustalenie" : "Dodaj ustalenie"}</button> :
      <fieldset disabled={disabled}>
        <label>Temat<select value={edit.topic} onChange={e=>select(e.target.value as Topic)}>
          {Object.entries(topics).map(([id,label])=><option key={id} value={id}>{label}</option>)}
        </select></label>
        <label>Status wpisu<select value={edit.status}
          onChange={e=>setEdit({...edit,status:e.target.value as MemoryEdit["status"]})}>
          <option value="DECISION">Decyzja</option>
          <option value="OPEN">Do wyjaśnienia</option>
        </select></label>
        <label>Treść ustalenia<textarea maxLength={500} rows={4} value={edit.text}
          onChange={e=>setEdit({...edit,text:e.target.value})}/></label>
        <small>{edit.text.length}/500 · Jeden wpis na temat. Historia zmian pozostaje w eksporcie.</small>
        <button className="send" disabled={!edit.text.trim()} onClick={()=>save(edit,done)}>Zapisz ustalenie</button>
        <button onClick={done}>Anuluj</button>
        {current.has(edit.topic) && <button onClick={()=>{
          if (confirm("Wycofać wpis z bieżących ustaleń? Historia pozostanie w próbie.")) {
            save({topic:edit.topic,status:"WITHDRAWN",text:""},done);
          }
        }}>Wycofaj wpis</button>}
      </fieldset>}
  </section>;
}

import {Button, Form, Alert} from "react-bootstrap";
import {useState} from "react";
import type {BusinessFinding, Recommendation, RecommendationDraft} from "./api/client";

type Save = (data:RecommendationDraft, item:Recommendation|undefined, done:()=>void)=>void;

function DraftFields({findings,item,save,disabled,cancel}: {
  findings:BusinessFinding[]; item?:Recommendation; save:Save; disabled:boolean; cancel:()=>void;
}) {
  const [findingId,setFindingId] = useState("");
  const [change,setChange] = useState(item?.change ?? "");
  const [benefit,setBenefit] = useState(item?.expected_benefit ?? "");
  const [tradeoff,setTradeoff] = useState(item?.tradeoff ?? "");
  const valid = !!(change.trim() && benefit.trim() && tradeoff.trim() &&
    (item || findings.some(finding=>finding.id===findingId)));

  return <Form onSubmit={event=>{
    event.preventDefault();
    if (valid && !disabled) save({
      finding_ids:item?.finding_ids ?? [findingId], change:change.trim(),
      expected_benefit:benefit.trim(), tradeoff:tradeoff.trim(),
    },item,cancel);
  }}>
    <fieldset disabled={disabled}>
      <legend>{item ? "Edycja rekomendacji" : "Szkic rekomendacji"}</legend>
      {!item && <label>Potwierdzone ustalenie<Form.Select required value={findingId}
        onChange={event=>setFindingId(event.target.value)}>
        <option value="">Wybierz ustalenie</option>
        {findings.map(finding=><option key={finding.id} value={finding.id}>{finding.problem}</option>)}
      </Form.Select></label>}
      <label>Proponowana zmiana<Form.Control as="textarea" required maxLength={4000}
        value={change} onChange={event=>setChange(event.target.value)}/></label>
      <label>Oczekiwana korzyść<Form.Control as="textarea" required maxLength={4000}
        value={benefit} onChange={event=>setBenefit(event.target.value)}/></label>
      <label>Warunki wdrożenia i kompromisy<Form.Control as="textarea" required maxLength={4000}
        value={tradeoff} onChange={event=>setTradeoff(event.target.value)}/></label>
      <Button type="submit" variant="outline-primary" disabled={!valid}>{item ? "Zapisz nową wersję rekomendacji" : "Zapisz szkic rekomendacji"}</Button>
      <Button variant="outline-primary" type="button" onClick={cancel}>Anuluj</Button>
    </fieldset>
  </Form>;
}

const labels:Record<string,string> = {
  DRAFT:"Szkic", CONFIRMED:"Potwierdzona", DEFERRED:"Odroczona",
  REJECTED:"Odrzucona", SUPERSEDED:"Zastąpiona",
};

export function RecommendationsPanel({findings,items,history,disabled,save,confirm}: {
  findings:BusinessFinding[]; items:Recommendation[]; history:Recommendation[];
  disabled:boolean; save:Save; confirm:(item:Recommendation)=>void;
}) {
  const [creating,setCreating] = useState(false);
  const [editing,setEditing] = useState<string>();
  const confirmed = findings.filter(finding=>finding.status==="CONFIRMED");
  return <section className="trial-findings trial-recommendations" aria-label="Rekomendacje">
    <h2>Rekomendacje</h2>
    {!confirmed.length && <p>Potwierdź ustalenie biznesowe, aby przygotować rekomendację.</p>}
    {creating ? <DraftFields findings={confirmed} disabled={disabled} save={save}
      cancel={()=>setCreating(false)}/> :
      <Button variant="outline-primary" disabled={disabled || !confirmed.length} onClick={()=>setCreating(true)}>Dodaj rekomendację</Button>}
    {items.map(item=>{
      const prior = history.filter(old=>old.id===item.id);
      const needsReview = item.status==="DRAFT" && prior.some(old=>old.status==="CONFIRMED");
      const links = item.finding_ids ?? [];
      const canConfirm = confirmed.some(finding=>links.includes(finding.id));
      return <details key={item.id} id={"recommendation-"+item.id}>
        <summary>{item.change} · {needsReview ? "Do ponownego przeglądu" :
          labels[item.status] ?? item.status}</summary>
        <p>Wersja {item.revision}</p>
        {item.expected_benefit && <p>Oczekiwana korzyść · {item.expected_benefit}</p>}
        {item.tradeoff && <p>Warunki wdrożenia i kompromisy · {item.tradeoff}</p>}
        <ul>{links.map(id=>{
          const finding = findings.find(entry=>entry.id===id);
          return <li key={id}>{finding ? <a href={"#finding-"+id} onClick={()=>{
            const target = document.getElementById("finding-"+id);
            if (target instanceof HTMLDetailsElement) target.open = true;
          }}>Otwórz ustalenie · {finding.problem}</a> : "Niedostępne ustalenie"}</li>;
        })}</ul>
        {item.status==="DRAFT" && !canConfirm && <p>Powiązane ustalenie wymaga potwierdzenia.</p>}
        {editing===item.id ? <DraftFields key={item.revision} item={item} findings={confirmed}
          disabled={disabled} save={save} cancel={()=>setEditing(undefined)}/> : <>
          {(item.status==="DRAFT" || item.status==="CONFIRMED") &&
            <Button variant="outline-primary" disabled={disabled} onClick={()=>setEditing(item.id)}>Edytuj rekomendację</Button>}
          {item.status==="DRAFT" && <Button variant="outline-primary" disabled={disabled || !canConfirm}
            onClick={()=>confirm(item)}>Potwierdź rekomendację</Button>}
        </>}
        {prior.length>0 && <details><summary>Historia rekomendacji</summary>
          <ul>{prior.map(old=><li key={old.revision}>Wersja {old.revision} · {labels[old.status]} · {old.change}</li>)}</ul>
        </details>}
      </details>;
    })}
  </section>;
}

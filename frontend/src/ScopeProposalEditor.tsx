import { useState } from "react";
import { Alert, Button, Form } from "react-bootstrap";
import type { Proposal, ProposalAction, ScopeField, ScopeItem } from "./api/client";
import { scopeLabels } from "./scope-fields";

export function ScopeProposalEditor({ card, scope, disabled, save, cancel }: {
  card: Proposal;
  scope: Partial<Record<ScopeField, ScopeItem>>;
  disabled: boolean;
  save: (action: ProposalAction) => void;
  cancel: () => void;
}) {
  const [field, setField] = useState<ScopeField | "">("");
  const [edit, setEdit] = useState({ revision: 0, text: "", conflict: false });
  const current = field ? scope[field] : undefined;
  const previous = current?.text ?? "";
  const stale = edit.revision !== (current?.revision ?? 0);
  const conflict = Boolean(current && (card.conflict || edit.conflict));
  const text = edit.text.trim();

  function merge(existing: string) {
    const addition = card.text.trim();
    return existing.split(/\n\s*\n/).some(paragraph => paragraph.trim() === addition)
      ? existing
      : [existing, addition].filter(Boolean).join("\n\n");
  }

  function select(next: ScopeField | "") {
    const item = next ? scope[next] : undefined;
    setField(next);
    setEdit({
      revision: item?.revision ?? 0,
      text: merge(item?.text ?? ""),
      conflict: false,
    });
  }

  return <div>
    <label>Pole zakresu<Form.Select value={field} disabled={disabled}
      onChange={event => select(event.target.value as ScopeField | "")}>
      <option value="">Wybierz pole zakresu</option>
      {Object.entries(scopeLabels).map(([key, label]) => <option value={key} key={key}>{label}</option>)}
    </Form.Select></label>
    {field && <>
      <p><strong>Aktualna treść</strong></p>
      <p>{previous || "Brak wpisu"}</p>
      {current && !card.conflict && <Form.Check id={`scope-conflict-${card.id}`}
        label="Nowa informacja jest sprzeczna z zakresem" checked={edit.conflict} disabled={disabled || stale}
        onChange={event => setEdit({ ...edit, conflict: event.target.checked })}/>}
      {conflict && <Alert variant="warning">
        Rozstrzygnij sprzeczność. Zredaguj pełną treść zgodnie ze źródłami lub odrzuć propozycję.
      </Alert>}
      <label>Pełna proponowana treść<Form.Control as="textarea" rows={5}
        disabled={disabled || stale} value={edit.text}
        onChange={event => setEdit({ ...edit, text: event.target.value })}/></label>
      {text.length > 4000 && <p>Skróć opis do 4000 znaków.</p>}
      {stale && <Alert variant="warning">
        Pole zmieniło się od przygotowania propozycji.
        <Button type="button" variant="secondary" disabled={disabled} onClick={() => select(field)}>
          Przelicz na aktualnej wersji
        </Button>
      </Alert>}
      <Button type="button" variant="primary"
        disabled={disabled || stale || !text || text.length > 4000 || text === previous ||
          (conflict && text === merge(previous))}
        onClick={() => save({ action: "APPROVE", scope: {
          field, text, expected_revision: edit.revision, conflict_resolved: conflict,
        } })}>
        Zapisz szkic zakresu
      </Button>
    </>}
    <Button type="button" variant="secondary" disabled={disabled} onClick={cancel}>Wróć do rejestru</Button>
  </div>;
}

import { useState } from "react";
import { Button } from "react-bootstrap";
import type { UploadedSourceRef, trialClient } from "./api/client";
import type { components } from "./api/schema";

export function SourceProposalEvidence({ source, quote, api, workflowId }: {
  workflowId: string;
  source: UploadedSourceRef;
  quote: string;
  api: ReturnType<typeof trialClient>;
}) {
  const [fragment, setFragment] = useState<components["schemas"]["UploadedFragment"]>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);

  async function open() {
    setBusy(true);
    setError(false);
    try {
      const result = await api.uploadedFragment(workflowId, source.document_id, source.version_id, source.number);
      if (result.checksum_sha256 !== source.checksum_sha256) throw Error("Source version mismatch");
      setFragment(result);
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  return <details>
    <summary>Źródło · {source.filename} · wersja {source.version_number} · {source.location}</summary>
    <blockquote>{quote}</blockquote>
    <Button variant="secondary" type="button" disabled={busy}
      onClick={() => fragment ? setFragment(undefined) : void open()}>
      {fragment ? "Zwiń podgląd" : "Otwórz fragment źródła"}
    </Button>
    {error && <p role="alert">Nie udało się odczytać dokładnej wersji źródła.</p>}
    {fragment && <div className="evidence-inspector">
      <pre>{fragment.text}</pre>
      {fragment.truncated && <p>Podgląd skrócono. Cytat powyżej pochodzi ze wskazanej wersji.</p>}
    </div>}
  </details>;
}

import { useEffect, useRef, useState } from "react";
import { Alert, Button, Form } from "react-bootstrap";
import { ApiError, trialClient, type TrialTurn } from "./api/client";
import type { components } from "./api/schema";

type Source = components["schemas"]["UploadedSource"];
type Fragment = components["schemas"]["UploadedFragment"];

const errors: Record<string, string> = {
  FILE_TOO_LARGE: "Plik przekracza dozwolony rozmiar.",
  INVALID_DOCUMENT: "Nie można odczytać tego pliku. Sprawdź jego zawartość i format.",
  UNSUPPORTED_DOCUMENT: "Ten plik nie spełnia wymagań dla PDF, TXT lub VTT.",
  EXTRACTION_FAILED: "Nie udało się odczytać tekstu. Sprawdź plik i spróbuj ponownie.",
  DOCUMENT_CONFLICT: "Źródło zmieniło się podczas zapisu. Ponów dodawanie pliku.",
};

export function TrialSourceUploads({ api, workflowId, reviews, canReview, autoReview, review }: {
  api: ReturnType<typeof trialClient>;
  workflowId: string;
  reviews: TrialTurn[];
  canReview: boolean;
  autoReview: boolean;
  review: (source: Pick<Source, "document_id"> & {version_id:string}, part:number) => Promise<void>;
}) {
  const [sources, setSources] = useState<Source[]>();
  const [file, setFile] = useState<File>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [documentId, setDocumentId] = useState("");
  const [versionId, setVersionId] = useState("");
  const [number, setNumber] = useState(1);
  const [preview, setPreview] = useState<Fragment>();
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let active = true;
    api.uploadedSources(workflowId).then(result => {
      if (active) setSources(result);
    }).catch(() => {
      if (active) {
        setSources([]);
        setError("Nie udało się odczytać listy plików.");
      }
    });
    return () => { active = false; };
  }, [api, workflowId]);

  const source = sources?.find(item => item.document_id === documentId);
  const version = source?.versions.find(item => item.version_id === versionId);
  const disabled = busy || !sources;
  const attempts = reviews.filter(turn => turn.source_review?.version_id === versionId);
  const latest = attempts.at(-1);
  const reviewedParts = latest?.source_review?.part ?? 0;
  const totalParts = latest?.source_review?.parts;
  const blocked = latest?.outcome === "failed" || latest?.outcome === "pending";
  const complete = totalParts !== undefined && reviewedParts >= totalParts && !blocked;

  function select(id: string, version: string) {
    setDocumentId(id);
    setVersionId(version);
    setNumber(1);
    setPreview(undefined);
  }

  async function refresh() {
    try {
      setSources(await api.uploadedSources(workflowId));
    } catch {
      setError("Nie udało się odczytać listy plików. Użyj przycisku „Odśwież listę”.");
    }
  }

  async function upload(selected: File) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await api.uploadSource(workflowId, selected);
      select(result.document_id, result.version_id);
      setNotice(result.idempotent
        ? `${result.filename} · identyczna wersja ${result.version_number} już istnieje.`
        : `${result.filename} · zapisano wersję ${result.version_number}.`);
      setFile(undefined);
      if (input.current) input.current.value = "";
      await refresh();
      if (autoReview && canReview && result.extraction_status !== "LOW_CONFIDENCE"
          && !reviews.some(turn => turn.source_review?.version_id === result.version_id)) {
        await review(result, 1);
      }
    } catch (failure) {
      setError(failure instanceof ApiError
        ? errors[failure.code ?? ""] ?? (failure.status === 0
          ? "Nie potwierdzono zapisu. Odśwież listę lub ponów dodawanie tego samego pliku."
          : "Nie udało się dodać pliku.")
        : "Nie udało się dodać pliku.");
    } finally {
      setBusy(false);
    }
  }

  async function read() {
    setBusy(true);
    setError("");
    setPreview(undefined);
    try {
      setPreview(await api.uploadedFragment(workflowId, documentId, versionId, number));
    } catch {
      setError("Nie udało się odczytać wybranego fragmentu.");
    } finally {
      setBusy(false);
    }
  }

  return <section aria-label="Pliki źródłowe">
    <h2>Pliki źródłowe</h2>
    <p>Dodaj syntetyczny PDF, TXT lub VTT. Plik zostanie zapisany w tej próbie.</p>
    <Form onSubmit={event => {
      event.preventDefault();
      if (file && !disabled) void upload(file);
    }}>
      <label>Plik źródłowy<Form.Control ref={input} type="file" accept=".pdf,.txt,.vtt"
        disabled={disabled}
        onChange={() => {
          setFile(input.current?.files?.[0]);
          setError("");
          setNotice("");
        }}/></label>
      <Button type="submit" variant="primary" disabled={disabled || !file}>Dodaj plik</Button>
      <Button type="button" variant="secondary" disabled={disabled} onClick={() => {
        setBusy(true);
        setError("");
        void refresh().finally(() => setBusy(false));
      }}>Odśwież listę</Button>
    </Form>
    <p role="status">{notice}</p>
    {error && <Alert variant="warning" role="alert">{error}</Alert>}
    {sources?.length === 0 && <p>Brak dodanych plików.</p>}
    {!!sources?.length && <>
      <label>Dodany plik<Form.Select value={documentId} disabled={disabled} onChange={event => {
        const id = event.target.value;
        const latest = sources.find(item => item.document_id === id)?.versions.at(-1);
        select(id, latest?.version_id ?? "");
      }}>
        <option value="">Wybierz plik</option>
        {sources.map(item =>
          <option value={item.document_id} key={item.document_id}>{item.filename}</option>)}
      </Form.Select></label>
      {source && <label>Wersja dodanego pliku<Form.Select value={versionId} disabled={disabled}
        onChange={event => select(documentId, event.target.value)}>
        {source.versions.map(item =>
          <option value={item.version_id} key={item.version_id}>Wersja {item.version_number}</option>)}
      </Form.Select></label>}
      {version && <>
        {latest?.outcome === "pending" && <p role="status">Próba analizy tej części trwa lub oczekuje na potwierdzenie wyniku.</p>}
        {latest?.outcome === "failed" && <p role="status">Analiza tej części zakończyła się błędem. Szczegóły są w rozmowie.</p>}
        {!!reviewedParts && !blocked && <p>Przeanalizowano części: {reviewedParts} z {totalParts}. Karty są w rozmowie.</p>}
        {version.extraction_status !== "LOW_CONFIDENCE" && !blocked && !complete && <Button
          type="button" variant="primary" disabled={disabled || !canReview}
          onClick={() => void review({document_id:documentId, version_id:versionId}, reviewedParts + 1)}>
          {reviewedParts > 0 ? "Przeanalizuj następną część" : "Przeanalizuj źródło"}
        </Button>}
        {version.extraction_status === "LOW_CONFIDENCE" && <p>Brak tekstu do odczytu w tym PDF.</p>}
        <label>{source?.format === "pdf" ? "Strona pliku" : "Fragment pliku"}
          <Form.Control type="number" min={1} max={version.fragment_count} value={number || ""}
            disabled={disabled} onChange={event => {
              setNumber(Number(event.target.value));
              setPreview(undefined);
            }}/>
        </label>
        <Button type="button" variant="secondary" disabled={disabled || !Number.isInteger(number)
          || number < 1 || number > version.fragment_count} onClick={() => void read()}>
          Pokaż treść
        </Button>
        {preview && <div className="evidence-inspector">
          <strong>{preview.location}</strong>
          <pre>{preview.text || "Brak tekstu w tym fragmencie."}</pre>
          {preview.truncated && <p>Podgląd skrócono do 8000 znaków.</p>}
        </div>}
      </>}
    </>}
  </section>;
}

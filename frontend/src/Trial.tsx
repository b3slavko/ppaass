import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  ApiError, getAnalysis, startAnalysis, trialClient,
  type LocalAnalystContext, type ReviewChoice, type WorkflowRecord,
} from "./api/client";
import "./trial.css";

const decisions = { ACCEPT: "Przyjmuję", REVISE: "Do poprawy", REJECT: "Odrzucam" };
const actions = ["Co dalej?", "Podsumuj stan", "Przygotuj e-mail", "Agenda spotkania"];

export function Trial({context}: {context: LocalAnalystContext}) {
  const api = useMemo(() => trialClient(context), [context]);
  const [mode, setMode] = useState("");
  const [record, setRecord] = useState<WorkflowRecord>();
  const [draft, setDraft] = useState("");
  const [notes, setNotes] = useState<Record<string,string>>({});
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [blocked, setBlocked] = useState(false);
  const [exporting, setExporting] = useState(false);
  const thread = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const turns = record?.snapshot.turns ?? [];
  const key = "pac.trial." + context.projectId + "." + context.analystId;

  useEffect(() => {
    document.documentElement.lang = "pl";
    let active = true;
    const id = localStorage.getItem(key);
    Promise.all([api.mode(), id ? getAnalysis(context, id) : undefined])
      .then(([config, saved]) => {
        if (active) { setMode(config.mode); setRecord(saved); }
      })
      .catch(() => { if (active) setError("Nie udało się odczytać próby. Odśwież stronę."); })
      .finally(() => { if (active) setBusy(false); });
    return () => {active = false;};
  }, [api, context, key]);

  useEffect(() => {
    if (thread.current) thread.current.scrollTop = thread.current.scrollHeight;
  }, [turns.length]);

  async function update(operation: () => Promise<WorkflowRecord>, success: () => void) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const result = await operation();
      localStorage.setItem(key, result.workflow_id);
      setRecord(result);
      setBlocked(false);
      success();
    } catch (e) {
      if (e instanceof ApiError && e.status === 422) {
        setError(e.message.includes("12000") ?
          "Limit kontekstu 12 000 znaków. Pobierz ślad przed rozpoczęciem nowej próby." :
          "Nie zapisano zmiany. Sprawdź treść i długość wiadomości.");
      } else {
        setBlocked(true);
        setError("Nie potwierdzono zapisu. Sprawdź stan przed ponownym wysłaniem.");
      }
    } finally {setBusy(false);}
  }
  function newTrial() {
    void update(() => startAnalysis(context, crypto.randomUUID()), () => {
      setDraft(""); setNotes({});
    });
  }
  const [file, setFile] = useState<{name:string, json:string, url:string} | null>(null);
  const [exportFailed, setExportFailed] = useState(false);
  const [notice, setNotice] = useState("");
  const picker = (window as Window & {
    showSaveFilePicker?: (options:{suggestedName:string}) => Promise<FileSystemFileHandle>
  }).showSaveFilePicker;
  useEffect(() => {
    if (file) return () => URL.revokeObjectURL(file.url);
  }, [file]);

  async function saveAs() {
    if (!picker || !file) return;
    setBusy(true);
    setNotice("Wybierz miejsce zapisu…");
    try {
      const handle = await picker.call(window, {suggestedName:file.name});
      const stream = await handle.createWritable();
      setNotice("Zapisuję plik…");
      await stream.write(file.json);
      await stream.close();
      setNotice("Zapisano plik " + handle.name);
    } catch (error) {
      setNotice(error instanceof DOMException && error.name === "AbortError"
        ? "Anulowano zapis."
        : "Nie udało się zapisać pliku. Użyj linku pobierania lub skopiuj JSON.");
    } finally {setBusy(false);}
  }
  function closeExport() {
    setNotice("");
    setFile(null);
    setExportFailed(false);
    setExporting(false);
  }
  async function prepareExport() {
    if (!record) return;
    setBusy(true);
    try {
      setExportFailed(false);
      const trace = await api.trace(record);
      const json = JSON.stringify(trace, null, 2);
      const name = "PAC-" + trace.workflow_id + "-v" + trace.state_version + ".json";
      const url = URL.createObjectURL(new Blob([json], {type:"application/json"}));
      setFile({name, json, url});
    } catch {setExportFailed(true);}
    finally {setBusy(false);}
  }
  const locked = busy || blocked;
  return <main className="trial">
    <header><strong><span>P</span> Process Analysis Coach</strong>
      <b>{mode.toUpperCase()}</b>
      <a href="/">Widok procesu</a></header>
    <div className="trial-body">
      <aside>
        <small>SESJA TESTOWA</small>
        <h2>{record ? "Próba " + record.workflow_id.slice(0,8) : "Nowa próba"}</h2>
        <p>{mode === "mock" ? "Symulacja • Odpowiedzi scenariuszowe bez wywołań AI." :
          mode === "live" ? "LIVE • Treść i historia trafią do modelu zewnętrznego." : "Sprawdzanie trybu…"}</p>
        <p>Wyłącznie dane syntetyczne. Rozmowa i oceny pozostają w projekcie. Nie wpisuj danych osobowych ani kluczy.</p>
        {record && <>
          <p>{turns.length} wymian · {turns.filter(t=>t.reviews.length).length} ocenionych</p>
          <button disabled={busy || !turns.length} onClick={()=>setExporting(true)}>Pobierz ślad JSON</button>
          <button disabled={busy} onClick={()=>{
            if (confirm("Rozpocząć osobną próbę? Pobierz wcześniej ślad. Poprzednia sesja pozostanie w bazie, ale zniknie z tego widoku.")) newTrial();
          }}>Nowa próba</button>
        </>}
      </aside>
      <div className="trial-chat">
        <div className="trial-history" ref={thread} role="log" aria-label="Rozmowa">
          <h1>Jakie zadanie otrzymujesz?</h1>
          <p>Opisz potrzebę biznesową i dostępne materiały. Zaczniemy od ustalenia celu, planu i osób, z którymi warto go potwierdzić.</p>
          {!record && <button className="send" disabled={busy || !mode} onClick={newTrial}>Rozpocznij próbę</button>}
          {turns.map((t,index)=>{
            const latest = t.reviews.at(-1);
            return <article key={t.id}>
              <p className="trial-user">{t.message}</p>
              <small>COACH · {index+1} · {t.mode.toUpperCase()} · {t.prompt_version}</small>
              <p>{t.reply ?? "Brak odpowiedzi · " + t.error_code}</p>
              {latest && <p className="trial-result">{decisions[latest.decision]} · {latest.note}</p>}
              {!t.error_code && <details><summary>{latest ? "Zmień ocenę" : "Oceń odpowiedź"}</summary>
                <input aria-label="Uzasadnienie oceny" placeholder="Co zachować lub poprawić?" maxLength={1000}
                  value={notes[t.id] ?? ""} onChange={e=>setNotes({...notes,[t.id]:e.target.value})}/>
                {(Object.keys(decisions) as ReviewChoice[]).map(d=>
                  <button disabled={locked} key={d} onClick={e=>{
                    const panel = e.currentTarget.closest("details");
                    void update(()=>api.review(record!,t.id,d,notes[t.id]??""),()=>{
                      if(panel) panel.open=false;
                      setNotes({...notes,[t.id]:""});
                    });
                  }}>{decisions[d]}</button>)}
              </details>}
            </article>;
          })}
        </div>
        {error && <div role="alert">{error} {blocked && record &&
          <button disabled={busy} onClick={()=>void update(async ()=>{
            const fresh = await getAnalysis(context,record.workflow_id);
            const last = fresh.snapshot.turns?.at(-1);
            if(fresh.state_version > record.state_version && last?.message === draft) setDraft("");
            return fresh;
          },()=>{})}>Sprawdź stan</button>}</div>}
        {record && <form onSubmit={e=>{
          e.preventDefault();
          if (mode === "live" && !turns.length && !confirm("Wysłać syntetyczną rozmowę do OpenAI w trybie LIVE?")) return;
          if (!locked && draft.trim()) void update(()=>api.message(record,draft),()=>setDraft(""));
        }}>
          <div>{actions.map(text=><button type="button" key={text} disabled={locked || !!draft}
            onClick={()=>{setDraft(text);input.current?.focus();}}>{text}</button>)}</div>
          <div className="trial-entry">
            <textarea aria-label="Wiadomość" ref={input} rows={2} maxLength={4000} value={draft}
              disabled={busy} placeholder="Napisz do coacha…" onChange={e=>setDraft(e.target.value)}
              onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.nativeEvent.isComposing){
                e.preventDefault(); e.currentTarget.form?.requestSubmit();
              }}}/>
            <button className="send" disabled={locked||!draft.trim()}>Wyślij</button>
          </div>
          <small role="status">{busy ? "Zapisywanie…" : "Wersja " + record.state_version + " · Shift + Enter dodaje wiersz"}</small>
        </form>}
      </div>
    </div>
    {exporting && <dialog ref={d=>{if(d&&!d.open)d.showModal();}} onCancel={e=>busy ? e.preventDefault() : closeExport()}>
      <h2>Eksport śladu próby</h2>
      <p>Plik zawiera pełną treść rozmowy, kontekst, oceny i metadane. Przechowuj go w miejscu przeznaczonym dla materiałów z badań.</p>
      <div role="status">
        {file ? <><strong>{file.name}</strong><p>{notice || "JSON gotowy do zapisu."}</p></>
          : busy && "Przygotowuję plik…"}
      </div>
      {exportFailed && <p role="alert">Nie udało się przygotować śladu. Spróbuj ponownie.</p>}
      {file && <>
        {picker && <button className="send" disabled={busy} onClick={()=>void saveAs()}>Zapisz jako…</button>}
        <p><a href={file.url} download={file.name}
          onClick={()=>setNotice("Sprawdź pobrania (Ctrl+J). Aplikacja nie może potwierdzić zapisu przez link.")}>Pobierz plik</a></p>
        <details>
          <summary>Pokaż JSON do skopiowania</summary>
          <p>W razie blokady pobierania zaznacz całość (Ctrl+A), skopiuj (Ctrl+C) i zapisz w edytorze tekstu jako plik .json.</p>
          <textarea readOnly aria-label="Ślad JSON" value={file.json} onFocus={e=>e.target.select()}/>
        </details>
      </>}
      <button disabled={busy} onClick={closeExport}>{file ? "Zamknij" : "Anuluj"}</button>
      {!file && <button className="send" disabled={busy} onClick={()=>void prepareExport()}>Przygotuj JSON</button>}
    </dialog>}
  </main>;
}

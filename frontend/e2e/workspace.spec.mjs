import { test, expect } from '@playwright/test';

test('synthetic analyst journey, keyboard, error and reload', async ({ page, request }) => {
  const response = await request.post('http://127.0.0.1:5173/api/v1/projects/project-local/documents/ingest', {
    headers: {'X-Analyst-ID': 'analyst-local', 'X-Project-ID': 'project-local'},
    data: {filename: 'approved.pdf'},
  });
  expect(response.ok()).toBeTruthy();
  const evidence = await response.json();
  await page.goto('http://127.0.0.1:5173/legacy');
  await page.getByLabel('Analysis identifier').fill("browser-" + Date.now());
  await page.getByRole('button', { name: 'Start analysis', exact: true }).focus();
  await page.keyboard.press('Enter');
  const reply = page.getByLabel('Describe the process');
  await expect(reply).toBeVisible();
  await reply.fill('Synthetic customer request handling');
  await page.getByLabel('Document ID').fill(evidence.document_id);
  await page.getByLabel('Version ID').fill(evidence.version_id);
  await page.getByRole('button', { name: 'Confirm response' }).click();
  await expect(page.getByText('Agent suggestions · unverified')).toBeVisible();
  await page.getByRole('button', { name: /Process/ }).click();
  await expect(page.getByText('No confirmed process facts yet')).toBeVisible();
  await page.getByRole('button', { name: /Conversation/ }).click();
  await page.getByLabel('Review the agent suggestions').fill('Confirmed synthetic scope');
  await page.getByRole('button', { name: 'Confirm response' }).click();
  await expect(page.getByRole('button', { name: 'Run quality gate' })).toBeVisible();
  await page.getByRole('button', { name: /Process/ }).click();
  await page.getByRole('button', { name: 'Edit fact' }).focus();
  await page.keyboard.press('Enter');
  const editor = page.getByRole('textbox', { name: 'Edit confirmed process fact' });
  await expect(editor).toBeFocused();
  await editor.fill('Revised synthetic scope');
  await page.getByRole('button', { name: 'Save version' }).click();
  await expect(page.getByText('Revised synthetic scope', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: /Quality/ }).click();
  await expect(page.getByText('Gate blocked', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'CONFIRM', exact: true }).click();
  await expect(page.getByText(/UNVERIFIED_CANDIDATE · CONFIRM/)).toBeVisible();
  await page.getByRole('button', { name: 'Run deterministic quality gate' }).click();
  await expect(page.getByRole('status')).toContainText('Validation error');
  await expect(page.getByRole('status')).toContainText('Required process information is missing');
  await expect(page.getByRole('status')).not.toContainText('Request failed (422)');
  await expect(page.getByRole('button', {name: 'CONFIRM', exact: true})).toBeDisabled();
  await page.getByRole('button', { name: /Evidence/ }).click();
  await expect(page.getByText('Version ' + evidence.version_id, {exact: false})).toBeVisible();
  await expect(page.getByText('Untrusted evidence · SHA-256 ' + evidence.checksum_sha256)).toBeVisible();
  await page.setViewportSize({width: 390, height: 844});
  await expect(page.getByRole('button', {name: /Refresh state/})).toBeVisible();
  await page.getByRole('button', {name: /Refresh state/}).focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('status')).toContainText('Saved');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.reload();
  await expect(page.getByRole('button', { name: 'Run quality gate' })).toBeVisible();
  await page.getByRole('button', { name: /Process/ }).click();
  await expect(page.getByText('Revised synthetic scope', { exact: true })).toBeVisible();
});

test('coach trial keeps decisions and exports the context after reload', async ({page}) => {
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  await page.getByLabel('Wiadomość').fill('Proces testowy A');
  await page.getByText('Wyślij').click();
  await page.getByText('Oceń odpowiedź').click();
  await page.getByLabel('Uzasadnienie oceny').fill('Poproś o raport');
  await page.getByText('Do poprawy', {exact:true}).click();
  await expect(page.getByText(/Do poprawy · Poproś/)).toBeVisible();
  await page.getByText('Co dalej?').click();
  await page.getByText('Wyślij').click();
  await expect(page.getByText(/Wersja 4/)).toBeVisible();
  await page.reload();
  await expect(page.getByText('Proces testowy A')).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.getByRole('button',{name:'Kontekst analizy',exact:true}).click();
  await page.getByText('Pobierz ślad JSON').click();
  const dialog = page.getByRole('dialog');
  await page.route('**/conversation', route=>route.fulfill({status:503,json:{}}), {times:1});
  await dialog.getByText('Przygotuj JSON').click();
  await expect(dialog.getByRole('alert')).toBeVisible();
  await dialog.getByText('Przygotuj JSON').click();
  await expect(dialog.getByRole('button',{name:/Zapisz jako/})).toHaveCount(0);
  const download = page.waitForEvent('download');
  await page.getByText('Pobierz plik').click();
  const fs = await import('node:fs/promises');
  const data = JSON.parse(await fs.readFile(await (await download).path(), 'utf8'));
  await expect(dialog.getByRole('status')).toContainText('Sprawdź folder pobierania');
  expect(data.turns).toHaveLength(2);
  expect(data.turns[1].context[0].content).toContain('Poproś o raport');
  expect(data.turns[0].mode).toBe('mock');
  await expect(dialog.getByRole('status')).toContainText((await download).suggestedFilename());
  await dialog.getByText('Pokaż JSON do skopiowania').click();
  expect(JSON.parse(await dialog.getByLabel('Ślad JSON').inputValue())).toEqual(data);
  await dialog.getByText('Zamknij').click();
  await page.getByText('Pobierz ślad JSON').click();
  await expect(dialog.getByRole('status')).toBeEmpty();
  await dialog.getByText('Anuluj').click();
  await page.getByRole('button',{name:'Nowa próba'}).click();
  await page.getByRole('link',{name:'Rozmowa',exact:true}).click();
  await expect(page.getByText('Proces testowy A')).toBeVisible();
});

test('incomplete LIVE configuration prevents starting a trial', async ({page}) => {
  await page.route('**/trial/mode', route=>route.fulfill({json:{mode:'live',configuration:'missing_key'}}));
  await page.goto('http://127.0.0.1:5173/coach');
  await expect(page.getByRole('alert')).toContainText('PPAASS_OPENAI_API_KEY');
  await expect(page.getByRole('button',{name:'Rozpocznij próbę',exact:true})).toBeDisabled();
});

test('coach renders Markdown without active content', async ({page}) => {
  await page.route('**/conversation', async route=>{
    const response = await route.fetch();
    const json = await response.json();
    json.snapshot.turns[0].reply = '## Agenda\n\n- Cel\n\n|Rola|\n|---|\n|Sponsor|\n\n[x](https://example.org) ![img](https://example.org) <img src=x>';
    await route.fulfill({response,json});
  });
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  await page.getByLabel('Wiadomość').fill('Agenda');
  await page.getByText('Wyślij').click();
  const reply = page.locator('.trial-reply');
  await expect(reply.getByRole('heading')).toHaveText('Agenda');
  await expect(reply.getByRole('cell')).toHaveText('Sponsor');
  await expect(reply.getByRole('listitem')).toHaveText('Cel');
  await expect(reply.locator('a,img,script')).toHaveCount(0);
});

test('long trial retains all messages and marks summarized context after reload', async ({page}) => {
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  for (let i = 1; i <= 4; i++) {
    await page.getByLabel('Wiadomość').fill('Test ' + i + ' ' + 'x'.repeat(3490));
    await page.getByText('Wyślij').click();
    await expect(page.getByRole('article')).toHaveCount(i);
  }
  await page.reload();
  await expect(page.getByRole('article')).toHaveCount(4);
  await expect(page.getByText('Skrót starszej rozmowy')).toHaveCount(1);
  await expect(page.getByRole('article').first()).toContainText('Test 1');
});

test('analyst controls current decisions across reloads without a coach turn', async ({page})=>{
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  await page.locator('aside').getByText('Dodaj ustalenie',{exact:true}).click();
  await page.getByLabel('Treść ustalenia').fill('12 tygodni');
  await page.getByText('Zapisz ustalenie').click();
  await expect(page.getByText('12 tygodni',{exact:true})).toBeVisible();
  await page.reload();
  await page.getByText('Edytuj · Termin i harmonogram').click();
  await page.getByLabel('Status wpisu').selectOption('OPEN');
  await page.getByLabel('Treść ustalenia').fill('12 czy 13 tygodni?');
  await page.getByText('Zapisz ustalenie').click();
  await expect(page.getByText('12 czy 13 tygodni?',{exact:true})).toBeVisible();
  await expect(page.getByRole('article')).toHaveCount(0);
  await page.getByLabel('Wiadomość').fill('Co ustalono?');
  const response = page.waitForResponse(r=>r.url().endsWith('/conversation'));
  await page.getByText('Wyślij').click();
  const {snapshot} = await (await response).json();
  expect(snapshot.memory_events).toHaveLength(2);
  expect(JSON.parse(snapshot.turns[0].context[0].content).ANALYSIS.deadline.status).toBe('OPEN');
  await page.getByText('Edytuj · Termin i harmonogram').click();
  page.once('dialog', d=>d.accept());
  await page.getByText('Wycofaj wpis').click();
  await expect(page.getByText('Dodaj ustalenie')).toBeVisible();
  await expect(page.getByText('Edytuj · Termin i harmonogram')).toHaveCount(0);
});

test('proposal cards require approval and preserve revisions and rejection', async ({page})=>{
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  async function send(text) {
    await page.getByLabel('Wiadomość').fill('Ustalam: Termin i harmonogram = '+text);
    await page.getByText('Wyślij').click();
    await expect(page.locator('.trial-proposal').getByText('Dodaj ustalenie',{exact:true})).toBeVisible();
  }
  await send('12 tygodni');
  await expect(page.locator('aside')).not.toContainText('12 tygodni');
  await page.locator('.trial-proposal').getByText('Dodaj ustalenie',{exact:true}).click();
  await expect(page.locator('aside')).toContainText('12 tygodni');
  await send('6 tygodni');
  await page.reload();
  await expect(page.getByText('Sprzeczność do sprawdzenia')).toBeVisible();
  await page.getByText('Edytuj',{exact:true}).click();
  await page.getByLabel('Treść decyzji').fill('7 tygodni');
  await expect(page.locator('.trial-proposal').getByText('Dodaj ustalenie',{exact:true})).toBeDisabled();
  await page.getByLabel('Powiązanie z ustaleniem').selectOption({label:'Aktualizuj · Termin i harmonogram'});
  page.once('dialog',d=>d.accept());
  await page.getByText('Zastąp istniejące').click();
  await expect(page.locator('aside')).toContainText('7 tygodni');
  await send('8 tygodni');
  await page.getByText('Odrzuć propozycję').click();
  await expect(page.getByText('Odrzucono',{exact:true})).toBeVisible();
  await expect(page.locator('aside')).toContainText('7 tygodni');
  await page.locator('aside').getByText('Dodaj ustalenie',{exact:true}).click();
  await page.getByRole('combobox',{name:/Temat/}).selectOption({label:'+ Własny temat'});
  await page.getByLabel('Nazwa tematu').fill('Sposób kontaktu');
  await page.getByLabel('Treść ustalenia').fill('Telefon');
  await page.getByText('Zapisz ustalenie').click();
  await expect(page.locator('aside')).toContainText('Telefon');
});

test('partial reply stays visible and retry only restores the editable draft', async ({page})=>{
  let sends = 0;
  await page.route('**/conversation', async route=>{
    sends++;
    const response = await route.fetch();
    const json = await response.json();
    const turn = json.snapshot.turns.at(-1);
    if(sends===1) Object.assign(turn, {reply:'Gotowy projekt',warnings:['INVALID_SOURCE_QUOTE']});
    else Object.assign(turn, {reply:null,error_code:'AI_INVALID_PROVIDER_OUTPUT',diagnostic:'INVALID_JSON'});
    await route.fulfill({response,json});
  });
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  const draft = page.getByLabel('Wiadomość');
  await draft.fill('Termin 6 tygodni');
  await page.getByRole('button',{name:'Wyślij',exact:true}).click();
  await expect(page.getByText('Gotowy projekt')).toBeVisible();
  await expect(page.getByRole('alert')).toContainText('Cytatu nie znaleziono');
  await page.getByText('Wstaw do ponowienia').click();
  await expect(draft).toHaveValue('Termin 6 tygodni');
  expect(sends).toBe(1);
  await draft.fill('Zmieniony termin');
  await page.getByRole('button',{name:'Wyślij',exact:true}).click();
  await expect(page.getByText(/Nie udało się odczytać JSON/)).toBeVisible();
  await page.getByText('Wstaw do ponowienia').click();
  await expect(draft).toHaveValue('Zmieniony termin');
  expect(sends).toBe(2);
});

test('analysis and process keep independent deadlines and statuses', async ({page})=>{
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  await page.getByLabel('Wiadomość').fill('Ustalam: Termin i harmonogram = 6 tygodni');
  await page.getByText('Wyślij').click();
  await page.getByLabel('Status biznesowy').selectOption('DECLARED');
  await page.locator('.trial-proposal').getByText('Dodaj ustalenie',{exact:true}).click();
  await expect(page.locator('aside')).toContainText('Informacja deklarowana');
  await page.locator('aside').getByText('Dodaj ustalenie',{exact:true}).click();
  await page.getByRole('combobox',{name:'Obszar'}).selectOption('PROCESS');
  await page.getByLabel('Nazwa tematu').fill('deadline');
  await page.getByLabel('Treść ustalenia').fill('2 dni robocze');
  await page.getByText('Zapisz ustalenie').click();
  await expect(page.locator('aside')).toContainText('2 dni robocze');
  await page.reload();
  const analysis=page.getByRole('heading',{name:'Organizacja analizy'}).locator('..');
  const process=page.getByRole('heading',{name:'Analizowany proces'}).locator('..');
  await expect(analysis).toContainText('6 tygodni');
  await expect(analysis).not.toContainText('2 dni robocze');
  await expect(process).toContainText('2 dni robocze');
  await expect(process).toContainText('Wymaga potwierdzenia');
});

test('correct area and update a single process rule under a different name', async ({page})=>{
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  async function propose(message){
    await page.getByLabel('Wiadomość').fill('Ustalam: '+message);
    await page.getByText('Wyślij').click();
    await page.getByLabel('Obszar zapisu').selectOption('PROCESS');
  }
  await propose('max_response_time = 2 dni');
  await page.getByLabel('Nazwa ustalenia').fill('Czas odpowiedzi');
  await page.locator('.trial-proposal').getByText('Dodaj ustalenie',{exact:true}).click();
  await expect(page.locator('aside')).toContainText('2 dni');
  await propose('Termin reakcji = 5 dni');
  await page.getByLabel('Powiązanie z ustaleniem').selectOption({label:'Aktualizuj · Czas odpowiedzi'});
  await expect(page.getByText('Aktualizujesz wpis · 2 dni')).toBeVisible();
  page.once('dialog',d=>d.dismiss());
  await page.getByText('Zastąp istniejące').click();
  await expect(page.locator('aside')).toContainText('2 dni');
  page.once('dialog',d=>d.accept());
  await page.getByText('Zastąp istniejące').click();
  await expect(page.locator('aside')).toContainText('5 dni');
  await page.reload();
  await expect(page.locator('aside')).toContainText('Czas odpowiedzi');
  await expect(page.locator('aside')).not.toContainText('2 dni');
  await expect(page.locator('aside')).not.toContainText('Termin reakcji');
  await page.getByText('Historia ustaleń').click();
  page.once('dialog',d=>d.accept());
  await page.getByText('Przywróć wersję 3').click();
  await expect(page.locator('aside')).not.toContainText('5 dni');
  await page.reload();
  await expect(page.locator('aside')).toContainText('2 dni');
});

test('register summary shows the active rule after rejection', async ({page})=>{
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  async function send(text) {
    await page.getByLabel('Wiadomość').fill(text);
    await page.getByText('Wyślij',{exact:true}).click();
  }
  await send('Ustalam: Maksymalny czas odpowiedzi = 2 dni robocze');
  await page.locator('.trial-proposal').getByText('Dodaj ustalenie',{exact:true}).click();
  await expect(page.locator('aside')).toContainText('2 dni robocze');
  await send('Ustalam: Maksymalny czas odpowiedzi = 5 dni roboczych');
  await page.getByText('Odrzuć propozycję').click();
  await expect(page.getByText('Odrzucono',{exact:true})).toBeVisible();
  await send('Podsumuj stan');
  const summary=page.locator('article').last();
  await expect(summary).toContainText('REJESTR');
  await expect(summary).toContainText('2 dni robocze');
  await expect(summary).not.toContainText('5 dni roboczych');
  await page.getByText('Stan zapisanej wiedzy').click();
  await expect(page.locator('aside .trial-register')).toContainText('Aktywne ustalenia (1)');
});

test('a PDF-backed PAC finding supports a recommendation that reopens after revision', async ({page,request})=>{
  const response = await request.post('http://127.0.0.1:5173/api/v1/projects/project-local/documents/ingest', {
    headers:{'X-Analyst-ID':'analyst-local','X-Project-ID':'project-local'},
    data:{filename:'approved.pdf'},
  });
  expect(response.ok()).toBeTruthy();
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  await page.getByRole('button',{name:'Model procesu',exact:true}).click();
  await page.getByLabel('Nazwa kroku AS-IS').fill('Ewidencja sieci');
  await page.getByText('Dodaj krok AS-IS',{exact:true}).click();
  await expect(page.locator('aside')).toContainText('Ewidencja sieci');
  await page.getByLabel('Wiadomość').fill('Problem: KPI = Oczekiwanie na korektę obniża terminowość');
  await page.getByLabel('Poproś o propozycję ustalenia biznesowego').check();
  await page.getByText('Wyślij',{exact:true}).click();
  await page.getByText('Przygotuj szkic ze źródłem').click();
  const draft = page.getByRole('group',{name:'Szkic ustalenia biznesowego'});
  await expect(draft.getByLabel('Krok AS-IS')).toHaveValue(/^[0-9a-f-]{36}$/);
  await draft.getByLabel('Treść ustalenia').fill('Korekta obniża terminowość ewidencji');
  await draft.getByLabel('Dokument').selectOption({label:'approved.pdf'});
  await draft.getByLabel('Wersja PDF').selectOption({label:'Wersja 1'});
  await draft.getByText('Odczytaj stronę 1').click();
  await expect(draft.locator('pre')).not.toBeEmpty();
  await draft.getByText('Zapisz szkic ze źródłem').click();
  await expect(page.getByText('Otwórz zapisane ustalenie biznesowe')).toBeVisible();
  await page.reload();
  await page.getByText('Otwórz zapisane ustalenie biznesowe').click();
  const findings = page.getByRole('region',{name:'Kroki i ustalenia biznesowe'});
  await expect(findings).toContainText('Korekta obniża terminowość ewidencji · Szkic');
  await expect(findings).toContainText('approved.pdf · wersja 1');
  await findings.getByText('Odczytaj stronę 1').click();
  await expect(findings.locator('pre')).toContainText('Synthetic');
  const inspector=findings.getByRole('region',{name:'Podgląd źródła'});
  await expect(inspector).toContainText('Identyfikator wersji');
  await inspector.getByRole('button',{name:'Wróć do artefaktu'}).click();
  await expect(findings.getByRole('button',{name:'Odczytaj stronę 1'})).toBeFocused();
  await expect(inspector).toHaveCount(0);
  const requestedPages=[];
  const failPage=async route=>{
    requestedPages.push(route.request().url());
    await route.fulfill({status:404,contentType:'application/json',body:JSON.stringify({detail:'Unavailable'})});
  };
  await page.route('**/documents/*/versions/*/pages/*',failPage);
  await findings.getByRole('button',{name:'Odczytaj stronę 1'}).click();
  await expect(inspector.getByRole('alert')).toContainText('Nie zastąpiono go inną wersją');
  await expect(inspector.locator('pre')).toHaveCount(0);
  expect(requestedPages).toHaveLength(1);
  expect(requestedPages[0]).toMatch(/\/versions\/[^/]+\/pages\/1$/);
  await inspector.getByRole('button',{name:'Wróć do artefaktu'}).click();
  await page.unroute('**/documents/*/versions/*/pages/*',failPage);

  await findings.getByText('Historia wersji').click();
  await expect(findings).toContainText('Wersja 1 · Korekta obniża terminowość ewidencji');
  await expect(findings.getByText('Potwierdź ustalenie')).toBeDisabled();
  await findings.getByText('Sprawdziłem źródła').click();
  await findings.getByText('Potwierdź ustalenie').click();
  await expect(findings).toContainText('Korekta obniża terminowość ewidencji · Potwierdzone');
  const recommendations = page.getByRole('region',{name:'Rekomendacje'});
  await recommendations.getByText('Dodaj rekomendację',{exact:true}).click();
  await recommendations.getByLabel('Potwierdzone ustalenie').selectOption({label:'Korekta obniża terminowość ewidencji'});
  await recommendations.getByLabel('Proponowana zmiana').fill('Wyłącz czas korekty z pomiaru KPI');
  await recommendations.getByLabel('Oczekiwana korzyść').fill('Porównywalny pomiar czasu ewidencji');
  await recommendations.getByLabel('Warunki wdrożenia i kompromisy').fill('Zapisuj początek i koniec oczekiwania');
  await recommendations.getByText('Zapisz szkic rekomendacji').click();
  await expect(recommendations).toContainText('Wyłącz czas korekty z pomiaru KPI · Szkic');
  await page.reload();
  await page.getByRole('button',{name:'Ustalenia i źródła',exact:true}).click();
  await recommendations.getByText('Wyłącz czas korekty z pomiaru KPI · Szkic',{exact:true}).click();
  await expect(recommendations).toContainText('Porównywalny pomiar czasu ewidencji');
  await expect(recommendations).toContainText('Zapisuj początek i koniec oczekiwania');
  await recommendations.getByText('Otwórz ustalenie · Korekta obniża terminowość ewidencji').click();
  await expect(findings).toContainText('Krok AS-IS · Ewidencja sieci');
  await findings.getByText('Odczytaj stronę 1').click();
  await expect(findings.locator('pre')).toContainText('Synthetic');
  await recommendations.getByText('Potwierdź rekomendację').click();
  await expect(recommendations).toContainText('Wyłącz czas korekty z pomiaru KPI · Potwierdzona');
  await findings.getByText('Edytuj ustalenie biznesowe').click();
  await findings.getByLabel('Nowa treść ustalenia').fill('Korekta obniża terminowość wybranych zadań ewidencji');
  await findings.getByText('Zapisz nową wersję ustalenia').click();
  await expect(recommendations).toContainText('Do ponownego przeglądu');
  await expect(recommendations.getByText('Potwierdź rekomendację')).toBeDisabled();
  await findings.getByText('Korekta obniża terminowość wybranych zadań ewidencji · Szkic',{exact:true}).click();
  await findings.getByText('Sprawdziłem źródła').click();
  await findings.getByText('Potwierdź ustalenie').click();
  await expect(recommendations.getByText('Potwierdź rekomendację')).toBeEnabled();
  await expect(recommendations).toContainText('Do ponownego przeglądu');
  await recommendations.getByText('Historia rekomendacji').click();
  await expect(recommendations).toContainText('Wersja 1 · Potwierdzona');
  await recommendations.getByText('Potwierdź rekomendację').click();
  await expect(recommendations).toContainText('Wyłącz czas korekty z pomiaru KPI · Potwierdzona');
});

test('quality gate keeps confirmed blockers until resolved and closes v2 read-only', async ({page})=>{
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  await page.getByRole('button',{name:'Model procesu',exact:true}).click();
  await page.getByLabel('Nazwa kroku AS-IS').fill('Ewidencja sieci');
  await page.getByText('Dodaj krok AS-IS',{exact:true}).click();
  await page.getByRole('button',{name:'Jakość i dalsze kroki',exact:true}).click();
  const panel = page.getByRole('region',{name:'Ocena jakości'});
  await expect(panel.getByText('Zamknij analizę',{exact:true})).toBeDisabled();

  const nba=page.getByRole('region',{name:'Kolejny krok'});
  await expect(nba).toContainText('Uzupełnij i potwierdź zakres');
  async function scope(label,text){
    await page.getByRole('button',{name:'Kontekst analizy',exact:true}).click();
    await panel.getByText('Uzupełnij · '+label,{exact:true}).click();
    await panel.getByLabel(label,{exact:true}).fill(text);
    await panel.getByText('Zapisz zakres',{exact:true}).click();
    await panel.getByText('Potwierdź · '+label,{exact:true}).click();
    await expect(panel.getByText(text+' · Potwierdzone',{exact:true})).toBeVisible();
    await page.getByRole('button',{name:'Jakość i dalsze kroki',exact:true}).click();
  }
  await scope('Zdarzenie uruchamiające','Zgłoszenie z instalacji');
  await scope('Role odpowiedzialne','Pracownik ewidencji');
  await scope('Granice procesu','Od zgłoszenia do aktualizacji zasobów');
  await panel.getByText('Uruchom ocenę jakości',{exact:true}).click();
  await expect(panel.getByText('Uzupełnij i potwierdź wymagane pola zakresu')).toBeVisible();
  await expect(panel.getByText('Sprawdź, kto odpowiada za zatwierdzenie procesu.')).toBeVisible();
  await expect(panel.getByText(/Przykładowa uwaga do weryfikacji przez analityka/)).toBeVisible();
  await expect(panel.getByRole('link',{name:'Rezultat procesu'})).toHaveAttribute('href','#scope-outcome');
  await expect(panel.getByRole('link',{name:'Przejdź do artefaktu'})).toHaveCount(1);
  await panel.getByLabel('Uzasadnienie decyzji').fill('Raport nie wskazuje odpowiedzialności');
  await panel.getByText('Potwierdź jako blokadę',{exact:true}).click();
  await expect(panel.getByRole('heading',{name:'Potwierdzone blokady'})).toBeVisible();

  await page.route(/\/analyses\/[\w-]+$/, async route => {
    const response = await route.fetch();
    const recorded = await response.json();
    for (const finding of recorded.snapshot.quality_blockers) {
      finding.description = 'Verify the process approval responsibility.';
      finding.rationale = 'Synthetic candidate for analyst review.';
    }
    await route.fulfill({response, json:recorded});
  }, {times:1});
  await page.reload();
  await page.getByRole('button',{name:'Jakość i dalsze kroki',exact:true}).click();
  await expect(panel.getByText('Sprawdź, kto odpowiada za zatwierdzenie procesu.')).toBeVisible();
  await expect(panel.getByText(/Przykładowa uwaga do weryfikacji przez analityka/)).toBeVisible();
  await expect(panel.getByText('Verify the process approval responsibility.')).toHaveCount(0);

  await scope('Rezultat procesu','Zaktualizowana ewidencja sieci');
  await expect(nba).toContainText('Uruchom aktualną ocenę jakości');
  await expect(panel.getByText('Poprzednia ocena jest nieaktualna.',{exact:false})).toBeVisible();
  await expect(panel.getByText('Zamknij analizę',{exact:true})).toBeDisabled();
  await panel.getByText('Uruchom ocenę jakości',{exact:true}).click();
  await expect(panel.getByText('Rozstrzygnij potwierdzoną blokadę')).toBeVisible();
  await expect(panel.getByText('Zamknij analizę',{exact:true})).toBeDisabled();
  await expect(nba).toContainText('Rozstrzygnij formalną blokadę');
  const blocker = panel.getByRole('listitem').filter({hasText:'Potwierdzona blokada'});
  await blocker.getByLabel('Uzasadnienie decyzji').fill('Odpowiedzialność potwierdzona przez właściciela');
  await blocker.getByText('Oznacz blokadę jako rozwiązaną').click();
  await expect(panel.getByText('Można zamknąć analizę')).toBeVisible();
  await expect(nba).toContainText('Podejmij decyzję o zakończeniu');
  await panel.getByText('Zamknij analizę',{exact:true}).click();
  await expect(panel.getByText('Analiza zamknięta · tylko do odczytu')).toBeVisible();
  await page.reload();
  await page.getByRole('button',{name:'Jakość i dalsze kroki',exact:true}).click();
  await expect(panel.getByText('Analiza zamknięta · tylko do odczytu')).toBeVisible();
  await expect(nba).toContainText('Analiza zakończona');
  await expect(panel.getByText('Uruchom ocenę jakości',{exact:true})).toBeDisabled();
  await expect(page.getByText('Dodaj krok AS-IS',{exact:true})).toBeDisabled();
});


test('primary workspace exposes session context and navigation', async ({page}) => {
  await page.goto('http://127.0.0.1:5173/');
  await expect(page.getByRole('navigation', {name:'Nawigacja workspace'})).toBeVisible();
  await expect(page.getByLabel('Kontekst analizy')).toBeVisible();
  await expect(page.getByRole('log', {name:'Rozmowa'})).toBeVisible();
});


test('artifact navigation preserves unsent conversation draft', async ({page})=>{
  await page.goto('http://127.0.0.1:5173/');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  await page.getByLabel('Wiadomość').fill('Niewysłany szkic');
  for(const name of ['Model procesu','Ustalenia i źródła','Jakość i dalsze kroki','Kontekst analizy']){
    await page.getByRole('button',{name,exact:true}).click();
    await expect(page.getByLabel('Wiadomość')).toHaveValue('Niewysłany szkic');
  }
});


test('narrow workspace prioritizes conversation and preserves draft through keyboard navigation', async ({page})=>{
  await page.setViewportSize({width:390,height:844});
  await page.goto('http://127.0.0.1:5173/coach');
  await expect(page.locator('#workspace-artifacts')).toBeHidden();
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  await page.getByLabel('Wiadomość').fill('Niezapisany szkic');
  const process=page.getByRole('button',{name:'Model procesu',exact:true});
  await process.focus();await page.keyboard.press('Enter');
  await expect(page.locator('#workspace-artifacts')).toBeVisible();
  await expect(page.locator('#workspace-artifacts')).toBeFocused();
  await expect(page.locator('#workspace-conversation')).toBeHidden();
  const conversation=page.getByRole('link',{name:'Rozmowa',exact:true});
  await conversation.focus();await page.keyboard.press('Enter');
  await expect(page.locator('#workspace-conversation')).toBeFocused();
  await expect(page.getByLabel('Wiadomość')).toHaveValue('Niezapisany szkic');
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();
});


test('artifact navigation is read-only and preserves authoritative session context', async ({page})=>{
  await page.goto('http://127.0.0.1:5173/');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  await expect(page.getByLabel('Wiadomość')).toBeEnabled();
  const context=page.getByLabel('Kontekst analizy');
  const before=await context.innerText();
  const mutations=[];
  page.on('request',r=>{if(r.url().includes('/api/') && !['GET','HEAD','OPTIONS'].includes(r.method()))mutations.push(r.method());});
  for(const name of ['Model procesu','Ustalenia i źródła','Jakość i dalsze kroki','Kontekst analizy']){
    const button=page.getByRole('button',{name,exact:true});
    await button.click();
    await expect(button).toHaveAttribute('aria-pressed','true');
    await expect(context).toHaveText(before,{useInnerText:true});
  }
  expect(mutations).toEqual([]);
});

test('Agile Growth styles primary actions, navigation, focus and status surfaces', async ({page}) => {
  await page.goto('http://127.0.0.1:5173/coach');
  const start = page.getByRole('button', {name: 'Rozpocznij próbę', exact: true});
  await expect(start).toBeEnabled();
  await expect(start).toHaveCSS('background-color', 'rgb(79, 70, 229)');
  await expect(start).toHaveCSS('color', 'rgb(255, 255, 255)');
  await expect(start).toHaveCSS('border-radius', '8px');
  await expect(start).toHaveCSS('font-weight', '600');
  await start.hover();
  await expect(start).toHaveCSS('background-color', 'rgb(67, 56, 202)');

  const artifacts = page.getByRole('complementary', {name: 'Artefakty analizy'});
  await expect(artifacts.getByText('SESJA TESTOWA')).toHaveCSS('color', 'rgb(75, 85, 99)');

  const nav = page.getByRole('navigation', {name: 'Nawigacja workspace'});
  const context = nav.getByRole('button', {name: 'Kontekst analizy', exact: true});
  const process = nav.getByRole('button', {name: 'Model procesu', exact: true});
  await expect(context).toHaveAttribute('aria-pressed', 'true');
  await expect(context).toHaveCSS('background-color', 'rgb(238, 242, 255)');
  await expect(process).toHaveCSS('background-color', 'rgb(255, 255, 255)');
  await expect(process).toHaveCSS('border-top-color', 'rgb(229, 231, 235)');
  await process.hover();
  await expect(process).toHaveCSS('background-color', 'rgb(244, 246, 248)');
  await nav.getByRole('link', {name: 'Rozmowa', exact: true}).focus();
  await page.keyboard.press('Tab');
  await expect(context).toBeFocused();
  await expect(context).toHaveCSS('outline-color', 'rgb(79, 70, 229)');
  await expect(context).toHaveCSS('outline-width', '2px');

  await page.setViewportSize({width: 320, height: 640});
  await expect(start).toBeInViewport();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);

  await start.click();
  const checkbox = page.getByRole('checkbox', {name: 'Poproś o propozycję ustalenia biznesowego'});
  await checkbox.check();
  await expect(checkbox).toHaveCSS('background-color', 'rgb(79, 70, 229)');
  const composer = page.getByRole('textbox', {name: 'Wiadomość'});
  await composer.focus();
  await expect(composer).toHaveCSS('border-top-color', 'rgb(209, 213, 219)');
  await expect(page.getByRole('button', {name: 'Wyślij', exact: true}))
    .toHaveCSS('background-color', 'rgb(79, 70, 229)');
  await page.route('**/trial/mode', route => route.fulfill({json: {mode: 'live', configuration: 'missing_key'}}));
  await page.reload();
  await expect(page.getByRole('alert')).toHaveCSS('background-color', 'rgb(255, 251, 235)');

  await page.setViewportSize({width: 1280, height: 800});
  await page.goto('http://127.0.0.1:5173/legacy');
  await page.getByLabel('Analysis identifier').fill('agile-growth-theme');
  await expect(page.getByRole('button', {name: 'Start analysis', exact: true}))
    .toHaveCSS('background-color', 'rgb(79, 70, 229)');
  await expect(page.getByRole('complementary')).toHaveCSS('background-color', 'rgb(244, 246, 248)');
});

test('dry-run #111 preserves scope contributions and requires analyst confirmation', async ({page}, testInfo) => {
  const first = 'Pracownik ewidencji wykrywa niezgodność i zgłasza reklamację.';
  const second = 'Kierownik grupy przydziela korektę, a technik ją wykonuje.';
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button', {name:'Rozpocznij próbę', exact:true}).click();
  const panel = page.getByRole('complementary', {name:'Artefakty analizy'});
  const roles = panel.locator('#scope-roles');
  const composer = page.getByRole('textbox', {name:'Wiadomość'});

  async function propose(topic, contribution) {
    await composer.fill(`ustalam: ${topic} = ${contribution}`);
    await page.getByRole('button', {name:'Wyślij', exact:true}).click();
    const card = page.getByRole('region', {name:`Propozycja · ${topic}`, exact:true});
    await card.getByRole('button', {name:'Uzupełnij zakres', exact:true}).click();
    await card.getByLabel('Pole zakresu').selectOption('roles');
    return card;
  }

  const firstCard = await propose('wywiad z ewidencją', first);
  await expect(firstCard.getByLabel('Pełna proponowana treść')).toHaveValue(first);
  await firstCard.getByRole('button', {name:'Zapisz szkic zakresu'}).click();
  await firstCard.getByRole('link', {name:'Role odpowiedzialne'}).click();
  await expect(roles).toBeFocused();
  await expect(roles).toContainText(first + ' · Szkic');
  await roles.getByRole('button', {name:'Potwierdź · Role odpowiedzialne'}).click();
  await expect(roles).toContainText(first + ' · Potwierdzone');

  const secondCard = await propose('instrukcja techniczna', second);
  const proposed = secondCard.getByLabel('Pełna proponowana treść');
  await expect(proposed).toHaveValue(first + '\n\n' + second);
  await secondCard.getByRole('button', {name:'Zapisz szkic zakresu'}).click();
  await expect(secondCard).toContainText('Zapisano w zakresie · wersja 2');
  await expect(roles).toContainText(second + ' · Szkic');

  await page.getByRole('button', {name:'Jakość i dalsze kroki', exact:true}).click();
  await panel.getByRole('button', {name:'Uruchom ocenę jakości'}).click();
  const rolesRule = panel.getByRole('listitem').filter({has: page.getByRole('link', {name:'Role odpowiedzialne'})});
  await expect(rolesRule).toContainText('Brak potwierdzonej wartości');
  await rolesRule.getByRole('link', {name:'Role odpowiedzialne'}).click();
  await roles.getByRole('button', {name:'Potwierdź · Role odpowiedzialne'}).click();
  await page.getByRole('button', {name:'Jakość i dalsze kroki', exact:true}).click();
  await panel.getByRole('button', {name:'Uruchom ocenę jakości'}).click();
  await expect(rolesRule).toContainText('Spełniona');
  await page.getByRole('button', {name:'Kontekst analizy', exact:true}).click();

  const conflict = await propose('sporna instrukcja', 'Korekty wykonuje wyłącznie kierownik grupy.');
  await conflict.getByRole('checkbox', {name:'Nowa informacja jest sprzeczna z zakresem'}).check();
  await expect(conflict.getByRole('alert')).toContainText('Rozstrzygnij sprzeczność');
  await expect(conflict.getByRole('button', {name:'Zapisz szkic zakresu'})).toBeDisabled();
  await conflict.getByRole('button', {name:'Odrzuć propozycję'}).click();
  await expect(conflict).toContainText('Odrzucono');

  const stale = await propose('uzupełnienie instrukcji', 'Architekt zatwierdza wyjątki.');
  await roles.getByRole('button', {name:'Edytuj · Role odpowiedzialne'}).click();
  const refreshed = first + '\n\n' + second + '\n\nWłaściciel procesu zatwierdza zastępstwa.';
  await roles.getByRole('textbox', {name:'Role odpowiedzialne', exact:true}).fill(refreshed);
  await roles.getByRole('button', {name:'Zapisz zakres'}).click();
  await expect(stale.getByRole('button', {name:'Zapisz szkic zakresu'})).toBeDisabled();
  await stale.getByRole('button', {name:'Przelicz na aktualnej wersji'}).click();
  await expect(stale.getByLabel('Pełna proponowana treść'))
    .toHaveValue(refreshed + '\n\nArchitekt zatwierdza wyjątki.');
  await stale.getByRole('button', {name:'Odrzuć propozycję'}).click();
  await expect(stale).toContainText('Odrzucono');

  await composer.fill('Podsumuj stan');
  await page.getByRole('button', {name:'Wyślij', exact:true}).click();
  await expect(page.getByRole('log', {name:'Rozmowa'}).locator('.trial-register')).toContainText(refreshed);
  await page.reload();
  await expect(roles).toContainText(second);
  await expect(panel.getByText('Brak ustaleń', {exact:true})).toHaveCount(2);
  await panel.getByRole('button', {name:'Pobierz ślad JSON'}).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('button', {name:'Przygotuj JSON'}).click();
  await dialog.getByText('Pokaż JSON do skopiowania').click();
  const trace = JSON.parse(await dialog.getByLabel('Ślad JSON').inputValue());
  expect(trace.memory_events).toEqual([]);
  expect(trace.scope.roles).toMatchObject({text:refreshed, revision:3, status:'DRAFT'});
  expect(trace.scope_history.map(item => item.revision)).toEqual([1, 2]);
  expect(trace.scope_history.map(item => item.proposal_source.turn_id))
    .toEqual(trace.turns.slice(0, 2).map(turn => turn.id));
  expect(trace.turns[1].context.find(item => item.source_id === 'trial-scope-v1').content)
    .toContain(first);
  expect(trace.turns.at(-1)).toMatchObject({provider:'register', mode:'mock'});
  const {writeFile} = await import('node:fs/promises');
  await writeFile(testInfo.outputPath('dr-111-mock-trace.json'), JSON.stringify(trace, null, 2), {mode:0o600});
});

test('analyst uploads and reviews versioned sources', async ({page}, testInfo) => {
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button', {name:'Rozpocznij próbę', exact:true}).click();
  await page.getByRole('button', {name:'Ustalenia i źródła', exact:true}).click();
  const panel = page.getByRole('region', {name:'Pliki źródłowe'});
  const file = panel.getByLabel('Plik źródłowy', {exact:true});
  const save = panel.getByRole('button', {name:'Dodaj plik', exact:true});
  const title = 'notatka-test-' + Date.now() + '.txt';

  async function upload(name, text) {
    await expect(file).toBeEnabled();
    await file.setInputFiles({name, mimeType:'application/octet-stream', buffer:Buffer.from(text)});
    await save.click();
  }

  await upload(title, 'Wnioski z rozmowy\nDrugi wiersz');
  await expect(panel.getByRole('status')).toContainText('zapisano wersję 1');
  await panel.getByRole('button', {name:'Pokaż treść'}).click();
  await expect(panel.getByText('Wiersze 1–2')).toBeVisible();
  await expect(panel.getByText('Wnioski z rozmowy Drugi wiersz')).toBeVisible();
  const firstCard = page.getByRole('region', {name:'Propozycja · Wnioski z rozmowy', exact:true});
  await expect(firstCard).toBeVisible();
  await firstCard.getByText(`Źródło · ${title} · wersja 1 · Wiersze 1–2`, {exact:true}).click();
  await firstCard.getByRole('button', {name:'Otwórz fragment źródła'}).click();
  await expect(firstCard.locator('.evidence-inspector')).toContainText('Drugi wiersz');
  await firstCard.getByRole('button', {name:'Dodaj ustalenie', exact:true}).click();
  await expect(firstCard).toContainText('Zapisano w');

  await upload(title, 'Uzupełniona notatka');
  await expect(panel.getByRole('status')).toContainText('zapisano wersję 2');
  await upload(title, 'Uzupełniona notatka');
  await expect(panel.getByRole('status')).toContainText('identyczna wersja 2 już istnieje');

  await upload('niepoprawny.vtt', 'Zwykły tekst');
  await expect(panel.getByRole('alert')).toContainText('Nie można odczytać tego pliku');
  await upload('spotkanie-test-' + Date.now() + '.vtt', [
    'WEBVTT', '', '00:01.000 --> 00:04.000', 'Potwierdzenie zakresu',
  ].join('\n'));
  await expect(panel.getByRole('status')).toContainText('zapisano wersję 1');
  await panel.getByRole('button', {name:'Pokaż treść'}).click();
  await expect(panel.getByText('00:01.000 – 00:04.000')).toBeVisible();
  await expect(panel.getByText('Potwierdzenie zakresu')).toBeVisible();
  await expect(page.getByRole('region', {name:'Propozycja · Potwierdzenie zakresu'}))
    .toContainText('00:01.000 – 00:04.000');

  const { readFile } = await import('node:fs/promises');
  const { resolve } = await import('node:path');
  const corpus = process.env.PPAASS_PDF_CORPUS_DIR;
  const fixture = corpus ? resolve(corpus, 'approved.pdf')
    : new URL('../../data/approved-pdf-corpus/approved.pdf', import.meta.url);
  const pdf = await readFile(fixture);
  await page.setViewportSize({width:390, height:844});
  await file.setInputFiles({name:'regulamin-test-' + Date.now() + '.pdf',
    mimeType:'application/pdf', buffer:pdf});
  await save.click();
  await expect(panel.getByRole('status')).toContainText('zapisano wersję 1');
  await panel.getByRole('button', {name:'Pokaż treść'}).click();
  await expect(panel.getByText('Strona 1', {exact:true})).toBeVisible();
  await expect(panel.getByText('Synthetic evidence')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.getByRole('link', {name:'Rozmowa', exact:true}).click();
  await expect(page.getByRole('region', {name:'Propozycja · Synthetic evidence'}))
    .toContainText('Strona 1');

  await page.setViewportSize({width:1280, height:720});
  await page.reload();
  await page.getByRole('button', {name:'Ustalenia i źródła', exact:true}).click();
  await panel.getByRole('combobox', {name:'Dodany plik', exact:true}).selectOption({label:title});
  await panel.getByRole('combobox', {name:'Wersja dodanego pliku', exact:true}).selectOption({label:'Wersja 1'});
  await panel.getByRole('button', {name:'Pokaż treść'}).click();
  await expect(panel.getByText('Wnioski z rozmowy Drugi wiersz')).toBeVisible();
  await expect(firstCard).toContainText('Zapisano w');
  await expect(page.getByRole('log').getByText(/Analiza źródła ·/)).toHaveCount(4);
  await page.getByRole('button', {name:'Pobierz ślad JSON', exact:true}).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('button', {name:'Przygotuj JSON'}).click();
  await dialog.getByText('Pokaż JSON do skopiowania').click();
  const json = await dialog.getByLabel('Ślad JSON').inputValue();
  const trace = JSON.parse(json);
  expect(trace.turns.every(turn => turn.mode === 'mock' && turn.invocation === null)).toBe(true);
  expect(trace.memory_events).toHaveLength(1);
  expect(trace.memory_events[0].source).toMatchObject({filename:title,version_number:1,number:1});
  expect(trace.turns.map(turn => turn.proposals[0].source.location))
    .toEqual(['Wiersze 1–2','Wiersz 1','00:01.000 – 00:04.000','Strona 1']);
  const {writeFile} = await import('node:fs/promises');
  await writeFile(testInfo.outputPath('dr-114-source-review-mock.json'), json, {mode:0o600});

  await dialog.getByRole('button', {name:'Zamknij', exact:true}).click();
  page.once('dialog', d=>d.accept());
  await page.getByRole('button', {name:'Nowa próba', exact:true}).click();
  await page.getByRole('button', {name:'Ustalenia i źródła', exact:true}).click();
  await expect(panel.getByText('Brak dodanych plików.')).toBeVisible();
  await expect(panel.getByRole('combobox', {name:'Dodany plik', exact:true})).toHaveCount(0);
  await upload(title, 'Notatka z nowego procesu');
  await expect(panel.getByRole('status')).toContainText('zapisano wersję 1');
  await page.reload();
  await page.getByRole('button', {name:'Ustalenia i źródła', exact:true}).click();
  await panel.getByRole('combobox', {name:'Dodany plik', exact:true}).selectOption({label:title});
  await panel.getByRole('button', {name:'Pokaż treść'}).click();
  await expect(panel.getByText('Notatka z nowego procesu')).toBeVisible();
  await expect(panel.getByText('Wnioski z rozmowy Drugi wiersz')).toHaveCount(0);
});


test('routine knowledge is recorded without analyst approval and conflict remains pending', async ({page}) => {
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  await page.getByLabel('Wiadomość').fill('Konsultant rejestruje zgłoszenie w CRM.');
  await page.getByText('Wyślij').click();
  const first = page.locator('.trial-proposal').first();
  await expect(page.getByText('Automatyczne operacje wiedzy (1)',{exact:true})).toBeVisible();
  await expect(first).toBeHidden();
  await page.getByText('Automatyczne operacje wiedzy (1)',{exact:true}).click();
  await expect(first.getByText('Robocze — zapis automatyczny. Nie jest to potwierdzenie faktu.')).toBeVisible();
  await expect(first.getByRole('button',{name:'Dodaj ustalenie'})).toHaveCount(0);
  await page.getByLabel('Wiadomość').fill('Konsultant rejestruje zgłoszenie w ERP.');
  await page.getByText('Wyślij').click();
  const second = page.locator('.trial-proposal').last();
  await expect(second.getByRole('button',{name:'Odrzuć propozycję'})).toBeVisible();
  await page.reload();
  await expect(page.locator('.trial-proposal').first()).toBeHidden();
  await page.getByText('Automatyczne operacje wiedzy (1)',{exact:true}).click();
  await expect(page.locator('.trial-proposal').first()).toContainText('zapis automatyczny');
  await expect(page.locator('.trial-proposal').last().getByRole('button',{name:'Odrzuć propozycję'})).toBeVisible();
});


test('multiple routine entries have independent receipts and can be confirmed together', async ({page}) => {
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  await page.getByLabel('Wiadomość').fill('Konsultant rejestruje zgłoszenie w CRM.\nZgłoszenie otrzymuje numer.');
  await page.getByText('Wyślij').click();
  await expect(page.getByText('Automatyczne operacje wiedzy (2)',{exact:true})).toBeVisible();
  await expect(page.locator('.trial-proposal:visible')).toHaveCount(0);
  await page.getByRole('button',{name:'Wiedza — wyjątki (0)',exact:true}).click();
  const inbox = page.getByRole('region',{name:'Kolejka wiedzy'});
  await expect(inbox.getByText('0 do rozstrzygnięcia · 2 roboczych')).toBeVisible();
  await inbox.getByRole('button',{name:'Potwierdź robocze'}).click();
  const boxes = inbox.getByRole('checkbox');
  await expect(boxes).toHaveCount(2);
  await expect(boxes.first()).not.toBeChecked();
  await expect(boxes.last()).not.toBeChecked();
  await boxes.first().check();
  await boxes.last().check();
  await inbox.getByRole('button',{name:'Sprawdź wybór (2)'}).click();
  const dialog = page.getByRole('dialog',{name:'Potwierdzenie ustaleń'});
  await expect(dialog).toContainText('Konsultant rejestruje zgłoszenie w CRM.');
  await expect(dialog).toContainText('Zgłoszenie otrzymuje numer.');
  await dialog.getByRole('button',{name:'Anuluj',exact:true}).click();
  await expect(inbox.getByText('0 do rozstrzygnięcia · 2 roboczych')).toBeVisible();
  await inbox.getByRole('button',{name:'Sprawdź wybór (2)'}).click();
  await dialog.getByRole('button',{name:'Potwierdź wybrane'}).click();
  await expect(page.getByText('Potwierdzono ustalenia: 2. Zapisano decyzję analityka.')).toBeVisible();
  await expect(inbox.getByText('0 do rozstrzygnięcia · 0 roboczych')).toBeVisible();
  await page.reload();
  await page.getByRole('button',{name:'Kontekst analizy',exact:true}).click();
  await expect(page.locator('.trial-decisions').getByText(/Potwierdzone przez analityka — deklaracja/)).toHaveCount(2);
  await page.getByLabel('Szukaj w rejestrze ustaleń').fill('CRM');
  await expect(page.locator('.trial-decisions').getByText(/Potwierdzone przez analityka — deklaracja/)).toHaveCount(1);
});

test('exception inbox groups and defers pending proposals with a reversible drill-down', async ({page}) => {
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  const send = async (text) => {
    await page.getByLabel('Wiadomość').fill(text);
    await page.getByRole('button',{name:'Wyślij',exact:true}).click();
  };
  await send('Konsultant rejestruje zgłoszenie w CRM.');
  await expect(page.getByText('Automatyczne operacje wiedzy (1)',{exact:true})).toBeVisible();
  await send('Konsultant rejestruje zgłoszenie w ERP.');
  await expect(page.getByRole('button',{name:'Wiedza — wyjątki (1)',exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Wiedza — wyjątki (1)',exact:true}).click();
  const inbox = page.getByRole('region',{name:'Kolejka wiedzy'});
  await expect(inbox.getByRole('heading',{name:'Sprzeczności i zgodność (1)'})).toBeVisible();
  const select = inbox.getByRole('checkbox',{name:/Wybierz propozycję/});
  await expect(select).not.toBeChecked();
  await select.check();
  await inbox.getByRole('button',{name:'Sprawdź wybór (1)'}).click();
  const dialog = page.getByRole('dialog',{name:'Odroczenie propozycji'});
  await expect(dialog).toContainText('Konsultant rejestruje zgłoszenie w ERP.');
  await dialog.getByRole('button',{name:'Odłóż wybrane'}).click();
  await expect(inbox.getByText(/Odroczone — nadal nierozstrzygnięte/)).toBeVisible();
  await expect(page.getByText('Odroczone propozycje (1)',{exact:true})).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  await inbox.getByRole('button',{name:/Przejrzyj ·/}).focus();
  await page.keyboard.press('Enter');
  const card = page.locator('.trial-proposal').filter({hasText:'Konsultant rejestruje zgłoszenie w ERP.'});
  await expect(card).toBeVisible();
  await expect(card.getByText('Odroczone przez analityka — nadal do rozstrzygnięcia.')).toBeVisible();
  await card.getByRole('button',{name:'Odrzuć propozycję'}).click();
  await expect(page.getByRole('button',{name:'Wiedza — wyjątki (0)',exact:true})).toBeVisible();
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(390);
  await page.reload();
  await page.getByRole('button',{name:'Wiedza — wyjątki (0)',exact:true}).click();
  await expect(inbox.getByText('Brak otwartych propozycji. Możesz kontynuować analizę.')).toBeVisible();
});


test('knowledge source drill-down opens the pinned uploaded version and correction remains available', async ({page}) => {
  await page.goto('http://127.0.0.1:5173/coach');
  await page.getByRole('button',{name:'Rozpocznij próbę',exact:true}).click();
  await page.getByRole('button',{name:'Ustalenia i źródła',exact:true}).click();
  const panel = page.getByRole('region',{name:'Pliki źródłowe'});
  const name = 'knowledge-source-'+Date.now()+'.txt';
  await panel.getByLabel('Plik źródłowy',{exact:true}).setInputFiles({
    name,mimeType:'application/octet-stream',
    buffer:Buffer.from('Kanał zgłoszenia to telefon.'),
  });
  await panel.getByRole('button',{name:'Dodaj plik',exact:true}).click();
  await expect(page.getByText('Automatyczne operacje wiedzy (1)',{exact:true})).toBeVisible();
  await page.getByRole('button',{name:'Wiedza — wyjątki (0)',exact:true}).click();
  const inbox = page.getByRole('region',{name:'Kolejka wiedzy'});
  await inbox.getByText('Wiedza robocza (1)',{exact:true}).click();
  await inbox.getByRole('button',{name:/Źródło i zapis ·/}).click();
  const card = page.locator('.trial-proposal').filter({hasText:'Kanał zgłoszenia to telefon.'});
  await expect(card).toBeVisible();
  await card.getByText('Źródło · '+name+' · wersja 1 · Wiersz 1',{exact:true}).click();
  await card.getByRole('button',{name:'Otwórz fragment źródła'}).click();
  await expect(card.locator('.evidence-inspector')).toContainText('Kanał zgłoszenia to telefon.');
  await page.getByRole('button',{name:'Kontekst analizy',exact:true}).click();
  const register = page.locator('.trial-decisions');
  await register.getByRole('button',{name:'Edytuj · Kanał zgłoszenia'}).click();
  await register.getByRole('button',{name:'Wycofaj wpis'}).click({trial:true});
  page.once('dialog',dialog=>dialog.accept());
  await register.getByRole('button',{name:'Wycofaj wpis'}).click();
  await expect(register.getByRole('button',{name:'Historia ustaleń'})).toBeVisible();
  await register.getByRole('button',{name:'Historia ustaleń'}).click();
  await expect(register.getByText('Kanał zgłoszenia to telefon.',{exact:true})).toBeVisible();
});

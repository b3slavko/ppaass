import {test, expect} from '@playwright/test';
import {writeFile} from 'node:fs/promises';

const base = 'http://127.0.0.1:5173';
const nav = (page, name) => page.getByRole('button', {name, exact:true});
const log = page => page.getByRole('log', {name:'Rozmowa'});
const inbox = page => page.getByRole('region', {name:'Kolejka wiedzy'});
const receipts = page => log(page).locator('summary').filter({hasText:/^Automatyczne operacje wiedzy/});

async function start(page) {
  await page.goto(base+'/coach');
  await nav(page,'Rozpocznij próbę').click();
  await expect(page.getByLabel('Wiadomość')).toBeEnabled();
}

async function send(page,text) {
  const composer = page.getByLabel('Wiadomość');
  await composer.fill(text);
  await nav(page,'Wyślij').click();
  await expect(composer).toHaveValue('');
  await expect(composer).toBeEnabled();
}

async function trace(page, testInfo, name) {
  await nav(page,'Pobierz ślad JSON').click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('button',{name:'Przygotuj JSON'}).click();
  await dialog.getByText('Pokaż JSON do skopiowania').click();
  const raw = await dialog.getByLabel('Ślad JSON').inputValue();
  const result = JSON.parse(raw);
  expect(result.turns.every(t=>t.mode==='mock' && !t.invocation)).toBe(true);
  expect(result.turns.every(t=>t.knowledge_policy_version==='v2')).toBe(true);
  await writeFile(testInfo.outputPath(name+'.json'),raw,{mode:0o600});
  return result;
}

test('v2: working uncertainty stays visible, conflict requires human review, confirmation is explicit', async ({page},testInfo) => {
  await start(page);
  await send(page,'Pracownik przyjmuje reklamację w systemie obsługi.');
  await send(page,'Konsultant rejestruje zgłoszenie w CRM.\nNie ustalono identyfikatora zgłoszenia.');
  await send(page,'Przyczyna opóźnień może wynikać z obciążenia zespołu.');
  await expect(receipts(page)).toHaveCount(3);
  await nav(page,'Wiedza — wyjątki (2)').click();
  await expect(inbox(page).getByText('2 do rozstrzygnięcia · 2 roboczych')).toBeVisible();
  await expect(inbox(page).getByRole('heading',{name:'Niewiadome i hipotezy (2)'})).toBeVisible();
  await expect(inbox(page).getByText('Niewiadoma — nierozstrzygnięta',{exact:true})).toBeVisible();
  await expect(inbox(page).getByText('Hipoteza — niezweryfikowana',{exact:true})).toBeVisible();
  await inbox(page).getByRole('button',{name:'Potwierdź robocze'}).click();
  const boxes = inbox(page).getByRole('checkbox');
  await expect(boxes).toHaveCount(2);
  await expect(boxes.first()).not.toBeChecked();
  await expect(boxes.last()).not.toBeChecked();
  await boxes.first().check();
  await boxes.last().check();
  await inbox(page).getByRole('button',{name:'Sprawdź wybór (2)'}).click();
  const preview = page.getByRole('dialog',{name:'Potwierdzenie ustaleń'});
  await expect(preview).toContainText('Pracownik przyjmuje reklamację w systemie obsługi.');
  await expect(preview).toContainText('Konsultant rejestruje zgłoszenie w CRM.');
  await preview.getByRole('button',{name:'Potwierdź wybrane'}).click();
  await expect(inbox(page).getByText('2 do rozstrzygnięcia · 0 roboczych')).toBeVisible();
  await send(page,'Konsultant rejestruje zgłoszenie w ERP.');
  await nav(page,'Wiedza — wyjątki (3)').click();
  await expect(inbox(page).getByRole('heading',{name:'Sprzeczności i zgodność (1)'})).toBeVisible();
  await inbox(page).getByRole('button',{name:/Przejrzyj ·/}).click();
  const conflict = page.locator('.trial-proposal').filter({hasText:'Konsultant rejestruje zgłoszenie w ERP.'});
  await expect(conflict).toBeVisible();
  await conflict.getByRole('button',{name:'Odrzuć propozycję'}).click();
  await expect(nav(page,'Wiedza — wyjątki (2)')).toBeVisible();
  await page.reload();
  await nav(page,'Wiedza — wyjątki (2)').click();
  await expect(inbox(page).getByText('2 do rozstrzygnięcia · 0 roboczych')).toBeVisible();
  await nav(page,'Kontekst analizy').click();
  const register = page.locator('.trial-decisions');
  await expect(register.getByText(/Potwierdzone przez analityka — deklaracja/)).toHaveCount(2);
  await expect(register.getByText(/Niewiadoma — nierozstrzygnięta/)).toBeVisible();
  await expect(register.getByText(/Hipoteza robocza — niezweryfikowana/)).toBeVisible();
  const result = await trace(page,testInfo,'v2-uncertainty-conflict');
  expect(result.memory_events.map(e=>e.status)).toEqual([
    'DECLARED','DECLARED','OPEN','HYPOTHESIS','CONFIRMED','CONFIRMED',
  ]);
  expect(result.memory_events.filter(e=>e.knowledge_policy).every(
    e=>e.knowledge_policy.schema_version===2)).toBe(true);
  expect(result.memory_events.filter(e=>['OPEN','HYPOTHESIS'].includes(e.status)).every(
    e=>JSON.stringify(e.knowledge_policy.allowed_uses)==='["WORKING_CONTEXT"]')).toBe(true);
  expect(result.turns.at(-1).proposals[0].resolution.action).toBe('REJECT');
});

test('v2: partial message reports omitted clause and preserves unresolved entries on reload',async ({page},testInfo)=>{
  await start(page);
  await send(page,Array.from({length:5},(_,i)=>'Pole '+(i+1)+' wymaga uzupełnienia.').join('\n'));
  await expect(receipts(page)).toHaveCount(1);
  await expect(log(page).getByText('Automatyczne operacje wiedzy (4)',{exact:true})).toBeVisible();
  await log(page).getByText('Pokrycie wiadomości: 4/5',{exact:true}).click();
  await expect(log(page).getByText('Brakujące fragmenty wymagają dalszego przeglądu.')).toBeVisible();
  await expect(log(page).locator('details li').filter({hasText:'Pole 5 wymaga uzupełnienia.'})).toBeVisible();
  await nav(page,'Wiedza — wyjątki (4)').click();
  await expect(inbox(page).getByRole('heading',{name:'Niewiadome i hipotezy (4)'})).toBeVisible();
  await send(page,'Pole 5 wymaga uzupełnienia.');
  await expect(nav(page,'Wiedza — wyjątki (5)')).toBeVisible();
  await page.reload();
  await nav(page,'Wiedza — wyjątki (5)').click();
  await expect(inbox(page).getByRole('heading',{name:'Niewiadome i hipotezy (5)'})).toBeVisible();
  await inbox(page).getByRole('button',{name:'Potwierdź robocze'}).click();
  await expect(inbox(page).getByRole('checkbox')).toHaveCount(0);
  await expect(inbox(page).getByRole('button',{name:'Sprawdź wybór (0)'})).toBeDisabled();
  const result = await trace(page,testInfo,'v2-partial-message');
  expect(result.turns[0].outcome).toBe('partial');
  expect(result.turns[0].knowledge_source_coverage).toMatchObject({total:5,matched:4,status:'PARTIAL'});
  expect(result.memory_events).toHaveLength(5);
  expect(result.memory_events.every(e=>e.status==='OPEN')).toBe(true);
});

test('v2: source review exposes continuation, pinned evidence and complete register on mobile',async ({page},testInfo)=>{
  await start(page);
  await nav(page,'Ustalenia i źródła').click();
  const panel = page.getByRole('region',{name:'Pliki źródłowe'});
  const name = 'v2-browser-five-lines-'+Date.now()+'.txt';
  const lines = [
    'Konsultant rejestruje zgłoszenie w CRM.',
    'Kanał zgłoszenia to e-mail.',
    'Zgłoszenie otrzymuje numer.',
    'Pracownik przyjmuje reklamację w systemie obsługi.',
    'Narzędzie ewidencji to ERP.',
  ];
  await panel.getByLabel('Plik źródłowy',{exact:true}).setInputFiles({
    name,mimeType:'application/octet-stream',buffer:Buffer.from(lines.join('\n')),
  });
  await panel.getByRole('button',{name:'Dodaj plik',exact:true}).click();
  await expect(panel.getByText('Przeanalizowano części: 1 z 2. Karty są w rozmowie.')).toBeVisible();
  await expect(log(page).getByText(/Część 1 z 2.*Pokrycie fragmentów 4\/4/)).toBeVisible();
  await panel.getByRole('button',{name:'Przeanalizuj następną część'}).click();
  await expect(panel.getByText('Przeanalizowano części: 2 z 2. Karty są w rozmowie.')).toBeVisible();
  await expect(log(page).getByText(/Część 2 z 2.*Pokrycie fragmentów 1\/1/)).toBeVisible();
  await expect(panel.getByRole('button',{name:'Przeanalizuj następną część'})).toHaveCount(0);
  await nav(page,'Wiedza — wyjątki (0)').click();
  await expect(inbox(page).getByText('0 do rozstrzygnięcia · 5 roboczych')).toBeVisible();
  await inbox(page).getByText('Wiedza robocza (5)',{exact:true}).click();
  await page.setViewportSize({width:390,height:844});
  const drill = inbox(page).getByRole('button',{name:'Źródło i zapis · Narzędzie ewidencji'});
  await drill.focus();
  await page.keyboard.press('Enter');
  const card = page.locator('.trial-proposal').filter({hasText:lines[4]});
  await expect(card).toBeVisible();
  await card.getByText('Źródło · '+name+' · wersja 1',{exact:false}).click();
  await card.getByRole('button',{name:'Otwórz fragment źródła'}).click();
  await expect(card.locator('.evidence-inspector')).toContainText(lines[4]);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBe(390);
  await page.setViewportSize({width:1280,height:720});
  await page.reload();
  await nav(page,'Kontekst analizy').click();
  const register=page.locator('.trial-decisions');
  for(const line of lines) await expect(register.getByText(line,{exact:true})).toBeVisible();
  const result=await trace(page,testInfo,'v2-source-parts');
  expect(result.memory_events).toHaveLength(5);
  expect(result.turns.map(t=>t.source_review.coverage.matched)).toEqual([4,1]);
  expect(result.memory_events.every(e=>e.source.filename===name &&
    e.knowledge_policy.schema_version===2 &&
    e.knowledge_policy.source_ref.version===e.source.version_id)).toBe(true);
});

import {test, expect} from '@playwright/test';
import {writeFile} from 'node:fs/promises';

test('v3: observation source, advisory conflict, and trace survive reload without authority',async ({page},testInfo)=>{
  const nav=name=>page.getByRole('button',{name,exact:true});
  await page.goto('http://127.0.0.1:5173/coach');
  await nav('Rozpocznij próbę').click();
  const composer=page.getByLabel('Wiadomość');
  for(const text of ['Kanał zgłoszenia to e-mail.','Kanał zgłoszenia to telefon.']){
    await composer.fill(text);
    await nav('Wyślij').click();
    await expect(composer).toHaveValue('');
    await expect(composer).toBeEnabled();
  }
  await nav('Wiedza — wyjątki (1)').click();
  const inbox=page.getByRole('region',{name:'Kolejka wiedzy'});
  await expect(inbox.getByText('Zarejestrowane obserwacje (2) — nie są zatwierdzonymi faktami')).toBeVisible();
  await expect(inbox.getByText('Możliwa sprzeczność',{exact:true})).toBeVisible();
  await expect(inbox.getByText('Propozycja powiązania, bez zmiany autoryzacji.')).toBeVisible();
  await inbox.getByText('Treść źródłowa',{exact:true}).first().click();
  await page.reload();
  await nav('Wiedza — wyjątki (1)').click();
  await expect(inbox.getByText('Możliwa sprzeczność',{exact:true})).toBeVisible();
  await nav('Pobierz ślad JSON').click();
  const dialog=page.getByRole('dialog');
  await dialog.getByRole('button',{name:'Przygotuj JSON'}).click();
  await dialog.getByText('Pokaż JSON do skopiowania').click();
  const raw=await dialog.getByLabel('Ślad JSON').inputValue();
  const trace=JSON.parse(raw);
  expect(trace.turns.every(t=>t.mode==='mock' && t.knowledge_policy_version==='v3' && !t.invocation)).toBe(true);
  expect(trace.memory_events).toHaveLength(1);
  expect(trace.knowledge_capture.events).toHaveLength(2);
  expect(trace.observation_view.relations).toHaveLength(1);
  expect(trace.observation_view.relations[0].kind).toBe('POSSIBLE_CONFLICT');
  expect(trace.observation_view.observations.filter(o=>o.review_state==='PENDING')).toHaveLength(1);
  await writeFile(testInfo.outputPath('v3-observations.json'),raw,{mode:0o600});
});

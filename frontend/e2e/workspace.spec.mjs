import { test, expect } from '@playwright/test';

test('synthetic analyst journey, keyboard, error and reload', async ({ page, request }) => {
  const response = await request.post('http://127.0.0.1:5173/api/v1/projects/project-local/documents/ingest', {
    headers: {'X-Analyst-ID': 'analyst-local', 'X-Project-ID': 'project-local'},
    data: {filename: 'approved.pdf'},
  });
  expect(response.ok()).toBeTruthy();
  const evidence = await response.json();
  await page.goto('http://127.0.0.1:5173');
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
  await page.getByText('Rozpocznij próbę').click();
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
  await page.getByText('Pobierz ślad JSON').click();
  const dialog = page.getByRole('dialog');
  await page.evaluate(() => {
    window.showSaveFilePicker = async () => ({
      name:'test.json',
      createWritable:async () => ({
        write:async text => {window.pendingText = text;},
        close:async () => {window.savedText = window.pendingText;}
      })
    });
  });
  await page.route('**/conversation', route=>route.fulfill({status:503,json:{}}), {times:1});
  await dialog.getByText('Przygotuj JSON').click();
  await expect(dialog.getByRole('alert')).toBeVisible();
  await dialog.getByText('Przygotuj JSON').click();
  await dialog.getByText('Zapisz jako…').click();
  await expect(dialog.getByRole('status')).toContainText('Zapisano plik test.json');
  const download = page.waitForEvent('download');
  await page.getByText('Pobierz plik').click();
  const fs = await import('node:fs/promises');
  const data = JSON.parse(await fs.readFile(await (await download).path(), 'utf8'));
  expect(JSON.parse(await page.evaluate(()=>window.savedText))).toEqual(data);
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
  await expect(page.getByText('Proces testowy A')).toBeVisible();
});

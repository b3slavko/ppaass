import { test, expect } from '@playwright/test';

test('synthetic analyst journey, keyboard, error and reload', async ({ page, request }) => {
  const response = await request.post('http://127.0.0.1:8000/api/v1/projects/project-local/documents/ingest', {
    headers: {'X-Analyst-ID': 'analyst-local', 'X-Project-ID': 'project-local'},
    data: {filename: 'approved.pdf'},
  });
  expect(response.ok()).toBeTruthy();
  const evidence = await response.json();
  await page.goto('http://127.0.0.1:5173');
  await page.getByLabel('Analysis identifier').fill('browser-synthetic');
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

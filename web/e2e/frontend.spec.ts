import { expect, test, type Page } from '@playwright/test';

test.skip(!process.env.E2E_BASE_URL, 'Requiere E2E_BASE_URL con el frontend real');

async function login(page: Page): Promise<void> {
  await page.goto('/login');
  await page.getByLabel('Correo electrónico').fill('admin@alfa.test');
  await page.getByLabel('Contraseña').fill('demo1234');
  await page.getByRole('button', { name: 'Ingresar' }).click();
  await expect(page).toHaveURL(/cotizaciones/);
}

async function createDraft(page: Page): Promise<string> {
  await page.goto('/cotizaciones/nueva');
  await page.getByRole('button', { name: 'Continuar' }).click();
  await page.getByRole('button', { name: 'Agregar ítem' }).click();
  await page.getByRole('button', { name: 'Continuar' }).click();
  await page.getByRole('button', { name: 'Guardar' }).click();
  await expect(page).toHaveURL(/\/cotizaciones\/[^/]+$/);
  return page.url();
}

test('test_ac004_emission_pdf', async ({ page }) => {
  await login(page);
  await createDraft(page);
  await page.getByRole('button', { name: 'Emitir' }).first().click();
  await expect(page.getByText('Emitida', { exact: true })).toBeVisible();
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Descargar PDF' }).click();
  expect((await download).suggestedFilename()).toMatch(/\.pdf$/);
});

test('test_ac008_portal_response', async ({ page, request }) => {
  await login(page);
  await createDraft(page);
  await page.getByRole('button', { name: 'Emitir' }).first().click();
  await page.goto('/cotizaciones');
  const link = await page.getByRole('link', { name: /COT-2026/ }).first().getAttribute('href');
  await page.goto(`${link}/compartir`);
  await page.getByRole('button', { name: 'Generar enlace' }).click();
  const text = await page.getByText(/Enlace generado/).textContent();
  const url = text?.match(/https?:\/\/\S+/)?.[0];
  expect(url).toBeTruthy();
  const response = await request.get(url!);
  expect(response.ok()).toBeTruthy();
});

test('test_ac012_conversion', async ({ page }) => {
  await login(page);
  await createDraft(page);
  await page.getByRole('button', { name: 'Emitir' }).first().click();
  await page.getByRole('tab', { name: 'Respuestas' }).click();
  await page.getByRole('button', { name: 'Registrar respuesta' }).click();
  await expect(page.getByText('Aceptada')).toBeVisible();
});

test('test_actg002_send', async ({ page }) => {
  await login(page);
  await createDraft(page);
  await page.getByRole('button', { name: 'Emitir' }).first().click();
  await page.getByRole('link', { name: 'Compartir cotización' }).click();
  await page.getByRole('button', { name: 'Enviar por Telegram' }).click();
  await expect(page.getByText('Telegram · verificado')).toBeVisible();
});

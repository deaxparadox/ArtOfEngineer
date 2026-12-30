import { expect, test } from '@playwright/test';

test('initial response contains the invoice list without JavaScript', async ({ browser }) => {
  const page = await browser.newPage({ javaScriptEnabled: false, baseURL: 'http://127.0.0.1:3112' });
  try {
    await page.goto('/');
    await expect(page.getByRole('heading', { name: 'Freight queue' })).toBeVisible();
    await expect(page.getByRole('button', { name: 'F-1042 processing' })).toBeVisible();
  } finally {
    await page.close();
  }
});

test('the relay returns the record or a specific safe error', async ({ request }) => {
  const current = await request.get('/api/jobs/job-1042');
  expect(current.ok()).toBe(true);
  expect(current.headers()['cache-control']).toBe('no-store');
  expect(await current.json()).toEqual({ id: 'job-1042', invoice: 'F-1042', status: 'processing' });
  expect((await request.get('/api/jobs/job-0000')).status()).toBe(404);
  expect((await request.get('/api/jobs/invalid')).status()).toBe(400);
});

test('selection abandons an in-flight status request', async ({ page }) => {
  await page.goto('/');
  const details = page.getByRole('region', { name: 'Job details' });
  await expect(details.getByRole('status')).toHaveText('ready');

  const entered = Promise.withResolvers();
  const release = Promise.withResolvers();
  await page.route('**/api/jobs/job-1041', async (route) => {
    entered.resolve();
    await release.promise;
    await route.abort();
  });
  const retired = page.waitForEvent('requestfailed', {
    predicate: (request) => request.url().endsWith('/api/jobs/job-1041'),
  });

  try {
    await page.getByRole('button', { name: 'Refresh status' }).click();
    await entered.promise;
    await expect(details.getByRole('status')).toHaveText('Checking status…');
    await page.getByRole('button', { name: 'F-1042 processing' }).click();
    await expect(details.getByText('F-1042', { exact: true })).toBeVisible();
    await expect(details.getByRole('status')).toHaveText('processing');
    expect((await retired).failure()).not.toBeNull();
  } finally {
    release.resolve();
  }
  await expect(details.getByRole('status')).toHaveText('processing');
});

test('a failed refresh can be retried with the same selection', async ({ page }) => {
  await page.goto('/');
  const details = page.getByRole('region', { name: 'Job details' });
  await expect(details.getByRole('status')).toHaveText('ready');
  await page.route('**/api/jobs/job-1041', (route) => route.fulfill({
    status: 502, json: { error: 'Status service unavailable' },
  }), { times: 1 });
  await page.getByRole('button', { name: 'Refresh status' }).click();
  await expect(details.getByRole('status')).toHaveText('Status request failed (502)');
  await page.getByRole('button', { name: 'Refresh status' }).click();
  await expect(details.getByRole('status')).toHaveText('ready');
});

test('Tailwind changes the grid at the medium breakpoint', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto('/');
  const invoices = page.getByRole('region', { name: 'Invoices' });
  const details = page.getByRole('region', { name: 'Job details' });
  const selected = invoices.getByRole('button', { name: 'F-1041 ready' });
  await page.keyboard.press('Tab');
  await expect(selected).toBeFocused();
  await expect(selected).toHaveCSS('outline-width', '2px');
  await expect(selected).toHaveAttribute('aria-pressed', 'true');
  const narrow = await Promise.all([invoices.boundingBox(), details.boundingBox()]);
  expect(narrow[1].y).toBeGreaterThanOrEqual(narrow[0].y + narrow[0].height);
  await page.setViewportSize({ width: 1024, height: 900 });
  const wide = await Promise.all([invoices.boundingBox(), details.boundingBox()]);
  expect(wide[1].x).toBeGreaterThanOrEqual(wide[0].x + wide[0].width);
  expect(wide[1].y).toBe(wide[0].y);
});

import { test, expect, type APIRequestContext } from '@playwright/test';

async function fixture(request: APIRequestContext, path: string, data?: unknown) {
  const session = await (await request.get('/api/session')).json();
  const options = { headers: { 'X-TMS-Token': session.token }, data };
  const response = data === undefined ? await request.get(path, options) : await request.post(path, options);
  expect(response.ok()).toBeTruthy();
  return response.json();
}

test.beforeEach(async ({ page, request }) => {
  await fixture(request, '/__test/reset', {});
  await page.goto('/');
  await expect(page.getByRole('button', { name: 'Start automation', exact: true })).toBeEnabled();
});

test.afterEach(async ({ request }) => {
  await fixture(request, '/api/stop', {});
});

test('dashboard is stopped, readable, and has no browser errors', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Automation overview' })).toBeVisible();
  await expect(page.locator('#automation-label')).toHaveText('Stopped');
  await expect(page.locator('#mode-badge')).toHaveCount(0);
  await expect(page.locator('#activity-list')).toContainText('Interface ready');
  const logo = page.getByRole('img', { name: 'Total Media Sports', exact: true });
  await expect(logo).toBeVisible();
  expect(await logo.evaluate(image => (image as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  await page.screenshot({ path: 'artifacts/overview.png', fullPage: true });
  expect(errors).toEqual([]);
});

test('settings persist and unsaved edits block starting', async ({ page }) => {
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await page.getByLabel('Ads input number', { exact: true }).fill('8');
  await expect(page.getByText('Unsaved changes', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Overview', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Start automation', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await page.getByRole('button', { name: 'Save settings', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Settings saved.');
  await page.reload();
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await expect(page.getByLabel('Ads input number', { exact: true })).toHaveValue('8');
  await page.getByLabel('Ads input number', { exact: true }).fill('5');
  await page.getByRole('button', { name: 'Save settings', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Settings saved.');
  await page.screenshot({ path: 'artifacts/settings.png', fullPage: true });
});

test('separate ads and studio confirmation delays persist', async ({ page }) => {
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await page.locator('summary').click();
  await page.getByLabel('Ads confirmation delay (seconds)').fill('0');
  await page.getByLabel('Studio confirmation delay (seconds)').fill('8');
  await page.getByRole('button', { name: 'Save settings', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Settings saved.');
  await page.reload();
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await page.locator('summary').click();
  await expect(page.getByLabel('Ads confirmation delay (seconds)')).toHaveValue('0');
  await expect(page.getByLabel('Studio confirmation delay (seconds)')).toHaveValue('8');
  await expect(page.getByLabel('State confirmation delay (seconds)')).toHaveCount(0);
});

test('connection warnings remain visible and stopping leaves output alone', async ({ page }) => {
  // Use a local closed port, never the real PlayoutONE or vMix defaults.
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await page.getByLabel('PlayoutONE address').fill('http://127.0.0.1:1/');
  await page.getByLabel('vMix API address').fill('http://127.0.0.1:1/api/');
  await page.getByLabel('Receiver listening port').fill('18876');
  await page.getByRole('textbox', { name: /^Receiver address/ }).fill('http://127.0.0.1:18876');
  await page.getByRole('button', { name: 'Save settings', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Settings saved.');
  await page.getByRole('button', { name: 'Overview', exact: true }).click();
  await page.getByRole('button', { name: 'Start automation', exact: true }).click();
  await expect(page.locator('#automation-label')).toHaveText('Running');
  await expect(page.locator('#warning-banner')).toBeVisible({ timeout: 10000 });
  await expect(page.locator('#output-title')).toHaveText('No live reading');
  await page.getByRole('button', { name: 'Settings', exact: true }).click();
  await expect(page.getByLabel('Computer role')).toBeDisabled();
  await page.getByRole('button', { name: 'Overview', exact: true }).click();
  await page.getByRole('button', { name: 'Stop automation', exact: true }).click();
  await expect(page.locator('#automation-label')).toHaveText('Stopped', { timeout: 15000 });
  await expect(page.locator('#activity-list')).toContainText('No output change was requested');
});

test('update screen clearly distinguishes an unconfigured release feed', async ({ page }) => {
  await page.getByRole('button', { name: 'Updates', exact: true }).click();
  await expect(page.locator('#update-message')).toContainText('not been configured');
  await expect(page.getByRole('button', { name: 'Check for updates', exact: true })).toBeDisabled();
  await expect(page.getByRole('button', { name: 'Install update', exact: true })).toBeHidden();
});

test('mobile layout has no horizontal overflow', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByRole('heading', { name: 'Automation overview' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy();
  await page.screenshot({ path: 'artifacts/mobile.png', fullPage: true });
});

test('theme follows the system initially and remembers the operator choice', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.reload();
  const toggle = page.getByRole('button', { name: 'Dark theme', exact: true });
  await expect(toggle).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.setViewportSize({ width: 1366, height: 680 });
  await page.screenshot({ path: 'artifacts/overview-dark.png', fullPage: true });
  await toggle.click();
  await page.reload();
  await expect(toggle).toHaveAttribute('aria-pressed', 'false');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await page.emulateMedia({ colorScheme: 'light' });
  await page.emulateMedia({ colorScheme: 'dark' });
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await toggle.click();
  for (const view of ['Settings', 'Updates', 'Overview']) {
    await page.getByRole('button', { name: view, exact: true }).click();
    await expect(toggle).toHaveAttribute('aria-pressed', 'true');
  }
  await expect(page.getByText('Unsaved changes', { exact: true })).toBeHidden();
  await expect(page.locator('#start-button')).toBeEnabled();
});

test('theme control works when browser storage is unavailable', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.addInitScript(() => {
    Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('Storage disabled', 'SecurityError'); } });
  });
  await page.emulateMedia({ colorScheme: 'light' });
  await page.reload();
  await page.getByRole('button', { name: 'Dark theme', exact: true }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(page.locator('#start-button')).toBeEnabled();
  expect(errors).toEqual([]);
});

test('loss of the local app marks displayed readings as stale', async ({ page }) => {
  await page.route('**/api/status', route => route.abort());
  await expect(page.locator('#offline-banner')).toBeVisible({ timeout: 6000 });
  await expect(page.getByRole('button', { name: 'Start automation', exact: true })).toBeDisabled();
  await expect(page.locator('#refreshed-label')).toContainText('last known');
});

test('a complete simulated ad break returns to studio only at the ad end', async ({ page, request }) => {
  await page.getByRole('button', { name: 'Start automation', exact: true }).click();
  await expect(page.locator('#output-title')).toHaveText('Ads · input 5', { timeout: 10000 });
  await expect(page.locator('#switch-value')).toHaveText('Confirmed by vMix');
  await fixture(request, '/__test/simulator', { playing: false });
  await expect(page.locator('#switch-value')).toHaveText('Waiting for ad to finish', { timeout: 10000 });
  await expect(page.locator('#output-title')).toHaveText('Ads · input 5');
  await page.screenshot({ path: 'artifacts/simulated-ad-break.png', fullPage: true });
  await fixture(request, '/__test/simulator', { ad_position: 9500 });
  await expect(page.locator('#output-title')).toHaveText('Studio · input 1', { timeout: 10000 });
  const simulation = await fixture(request, '/__test/simulator');
  expect(simulation.switches).toEqual([
    { function: 'Fade', input: '5', duration: '500' },
    { function: 'Fade', input: '1', duration: '500' },
  ]);
});

test('source loss holds the output, survives closing the tab, and recovers', async ({ page, request, context }) => {
  await page.getByRole('button', { name: 'Start automation', exact: true }).click();
  await expect(page.locator('#output-title')).toHaveText('Ads · input 5', { timeout: 10000 });
  await fixture(request, '/__test/simulator', { playing: false });
  await expect(page.locator('#switch-value')).toHaveText('Waiting for ad to finish', { timeout: 10000 });
  await fixture(request, '/__test/simulator', { fail_playout: true });
  await expect(page.locator('#warning-banner')).toContainText('PlayoutONE connection lost', { timeout: 10000 });
  await fixture(request, '/__test/simulator', { ad_position: 9999 });
  await expect(page.locator('#requested-value')).toHaveText('—');
  await page.close();
  const reopened = await context.newPage();
  await reopened.goto('/');
  await expect(reopened.locator('#automation-label')).toHaveText('Running');
  await expect(reopened.locator('#output-title')).toHaveText('Ads · input 5');
  await expect(reopened.locator('#warning-banner')).toContainText('PlayoutONE connection lost');
  await reopened.screenshot({ path: 'artifacts/connection-loss.png', fullPage: true });
  expect((await fixture(request, '/__test/simulator')).switches).toHaveLength(1);
  await fixture(request, '/__test/simulator', { fail_playout: false });
  await expect(reopened.locator('#output-title')).toHaveText('Studio · input 1', { timeout: 10000 });
  await expect(reopened.locator('#warning-banner')).toBeHidden({ timeout: 10000 });
  await reopened.close();
});

test('operator screens contain no test mode controls or simulation messaging', async ({ page, request }) => {
  for (const view of ['Overview', 'Settings', 'Updates']) {
    await page.getByRole('button', { name: view, exact: true }).click();
    await expect(page.getByText(/test mode|live mode|simulate switching|switches are simulated|development copy/i)).toHaveCount(0);
    await expect(page.locator('[name="dry_run"], #test-banner, #mode-badge')).toHaveCount(0);
  }
  expect(await fixture(request, '/api/settings')).not.toHaveProperty('dry_run');
  expect(await fixture(request, '/api/status')).not.toHaveProperty('dry_run');
});

test('unavailable vMix is shown as unverified rather than a stale on-air input', async ({ page, request }) => {
  await page.getByRole('button', { name: 'Start automation', exact: true }).click();
  await expect(page.locator('#vmix-state')).toHaveText('Connected', { timeout: 10000 });
  await fixture(request, '/__test/simulator', { fail_vmix: true });
  await expect(page.locator('#vmix-state')).toHaveText('Unavailable', { timeout: 10000 });
  await expect(page.locator('#output-title')).toHaveText('No live reading');
  await expect(page.locator('#warning-banner')).toContainText('vMix status is unavailable');
  await fixture(request, '/__test/simulator', { fail_vmix: false });
  await expect(page.locator('#vmix-state')).toHaveText('Connected', { timeout: 10000 });
});

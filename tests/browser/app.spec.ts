import { test, expect } from '@playwright/test';

test.beforeEach(async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('button', { name: 'Start automation', exact: true })).toBeEnabled();
});

test('dashboard is stopped, readable, and has no browser errors', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Automation overview' })).toBeVisible();
  await expect(page.locator('#automation-label')).toHaveText('Stopped');
  await expect(page.locator('#mode-badge')).toHaveText('Test mode');
  await expect(page.locator('#activity-list')).toContainText('Interface ready');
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

test('connection warnings keep test mode honest and stop leaves output alone', async ({ page }) => {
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

test('loss of the local app marks displayed readings as stale', async ({ page }) => {
  await page.route('**/api/status', route => route.abort());
  await expect(page.locator('#offline-banner')).toBeVisible({ timeout: 6000 });
  await expect(page.getByRole('button', { name: 'Start automation', exact: true })).toBeDisabled();
  await expect(page.locator('#refreshed-label')).toContainText('last known');
});

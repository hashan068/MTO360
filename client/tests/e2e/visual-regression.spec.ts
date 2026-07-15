import { expect, test, type Page } from '@playwright/test';
import { mockApi } from './fixtures';

async function navigateWithinApp(page: Page, path: string) {
  await page.evaluate((nextPath) => {
    window.history.pushState({}, '', nextPath);
    window.dispatchEvent(new PopStateEvent('popstate'));
  }, path);
  await page.waitForLoadState('networkidle');
}

for (const theme of ['light', 'dark'] as const) {
  test(`core workspace visual contract — ${theme}`, async ({ page }, testInfo) => {
    test.skip(testInfo.project.name !== 'desktop', 'Visual baselines use the canonical 1440×900 viewport.');
    await page.addInitScript((selectedTheme) => {
      localStorage.setItem('mto360-ui', JSON.stringify({ state: { theme: selectedTheme, isSidebarCollapsed: false }, version: 0 }));
    }, theme);
    await page.clock.setFixedTime(new Date('2026-07-14T09:30:00Z'));
    await mockApi(page);
    await page.goto('/login');
    await page.getByRole('button', { name: /sales/i }).click();
    await expect(page).toHaveURL(/dashboard/);
    // URL changes before the lazy dashboard chunk has committed. Anchor visual
    // capture to product content, not to the absence of a transient toast.
    await expect(page.getByRole('heading', { name: /Good day, sales_rep_1/i })).toBeVisible();
    await expect(page.getByText('Guided MTO journey is active')).toBeVisible();

    await expect(page).toHaveScreenshot(`dashboard-${theme}.png`, { animations: 'disabled', fullPage: true });

    await page.getByRole('button', { name: /view all/i }).click();
    await expect(page.getByRole('heading', { name: 'Sales orders' })).toBeVisible();
    await expect(page).toHaveScreenshot(`sales-orders-table-${theme}.png`, { animations: 'disabled', fullPage: true });

    await page.getByText('SO-00042').first().click();
    await page.getByRole('tab', { name: 'Lifecycle' }).click();
    await expect(page.getByRole('heading', { name: 'Linked lifecycle' })).toBeVisible();
    await expect(page).toHaveScreenshot(`order-lifecycle-${theme}.png`, { animations: 'disabled', fullPage: true });

    await navigateWithinApp(page, '/sales/rfqs/new');
    await expect(page.getByRole('heading', { name: /create.*rfq|new.*rfq/i })).toBeVisible();
    await expect(page).toHaveScreenshot(`rfq-form-${theme}.png`, { animations: 'disabled', fullPage: true });

    await navigateWithinApp(page, '/manufacturing/scheduler');
    await expect(page).toHaveScreenshot(`scheduler-${theme}.png`, { animations: 'disabled', fullPage: true });

    await navigateWithinApp(page, '/manufacturing/shop-floor');
    await expect(page.getByText('Shop Floor Dashboard')).toBeVisible();
    await expect(page).toHaveScreenshot(`shop-floor-${theme}.png`, { animations: 'disabled', fullPage: true });
  });
}

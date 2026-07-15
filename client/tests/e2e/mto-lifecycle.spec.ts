import { expect, test } from '@playwright/test';
import axe from 'axe-core';
import { mockApi } from './fixtures';

async function seriousA11yViolations(page: import('@playwright/test').Page) {
  await page.addScriptTag({ content: axe.source });
  return page.evaluate(async () => {
    const result = await (window as unknown as { axe: typeof axe }).axe.run(document.body);
    return result.violations.filter((item) => item.impact === 'critical' || item.impact === 'serious');
  });
}

test('sales persona completes the traceable order-workspace journey', async ({ page }) => {
  const pageErrors: string[] = [];
  page.on('pageerror', (error) => pageErrors.push(error.message));
  await mockApi(page);
  await page.goto('/login');
  await page.getByRole('button', { name: /sales/i }).click();
  await expect(page).toHaveURL(/dashboard/);
  expect(pageErrors).toEqual([]);

  await page.getByRole('button', { name: /view all/i }).click();
  await expect(page.getByRole('heading', { name: 'Sales orders' })).toBeVisible();
  const visibleOrderReference = page.locator('tr:has-text("SO-00042"):visible, button:has-text("SO-00042"):visible').first();
  await expect(visibleOrderReference).toBeVisible();
  await visibleOrderReference.click();

  await expect(page.getByRole('heading', { name: 'SO-00042' })).toBeVisible();
  await expect(page.getByRole('alert')).toContainText(/two purchased bearings/i);
  await page.getByRole('tab', { name: 'Lifecycle' }).click();
  await expect(page.getByRole('heading', { name: 'Linked lifecycle' })).toBeVisible();
  await expect(page.getByText('RFQ-00011')).toBeVisible();
  await page.getByRole('tab', { name: 'Quality' }).click();
  await expect(page.getByRole('heading', { name: 'Quality evidence and holds' })).toBeVisible();
  await expect(page.getByText('First article inspection is required before release.')).toBeVisible();
  expect(await seriousA11yViolations(page)).toEqual([]);

  const hasHorizontalOverflow = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1);
  expect(hasHorizontalOverflow).toBe(false);
  expect(pageErrors).toEqual([]);
});

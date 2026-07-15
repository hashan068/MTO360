import { expect, test } from '@playwright/test';

const personas = {
  executive: { username: 'viewer', role: 'Viewer', permissions: ['sales.orders.read', 'mfg.orders.read', 'inv.component.read'] },
  sales: { username: 'sales_rep_1', role: 'Sales Representative', permissions: ['sales.orders.read', 'sales.rfq.read'] },
  planner: { username: 'planner', role: 'Production Planner', permissions: ['sales.orders.read', 'mfg.orders.read', 'inv.component.read'] },
  operator: { username: 'operator_1', role: 'Shop Floor Operator', permissions: ['mfg.operation.read'] },
  quality: { username: 'qa_eng_1', role: 'Quality Engineer', permissions: ['qa.inspection.read', 'mfg.orders.read'] },
} as const;

for (const [persona, profile] of Object.entries(personas)) {
  test(`${persona} can launch a constrained dashboard`, async ({ page }) => {
    await page.route('**/api/**', async (route) => {
      const url = new URL(route.request().url());
      if (url.pathname === '/api/demo/session') {
        await route.fulfill({ json: { access: 'demo-access', token_type: 'bearer', user: { id: 1, username: profile.username, email: `${profile.username}@demo.local`, roles: [profile.role], permissions: profile.permissions, is_superuser: false } } });
      } else {
        await route.fulfill({ json: [] });
      }
    });
    await page.goto('/login', { waitUntil: 'domcontentloaded' });
    await page.getByRole('button', { name: new RegExp(persona, 'i') }).click();
    await expect(page).toHaveURL(/dashboard/);
    await expect(page.getByRole('heading', { name: new RegExp(profile.username, 'i') })).toBeVisible();
    await expect(page.locator('body')).not.toHaveCSS('overflow-x', 'scroll');
  });
}

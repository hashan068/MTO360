import type { Page } from '@playwright/test';

export const user = {
  id: 7, username: 'sales_rep_1', email: 'sales@demo.local', roles: ['Sales Representative'],
  permissions: ['sales.orders.read', 'sales.orders.update', 'sales.rfq.read', 'sales.quotation.read', 'mfg.orders.read', 'mfg.operation.read'],
  is_superuser: false,
};

export const order = {
  id: 42, customer_id: 3, customer_name: 'Apex Industrial', status: 'pending', delivery_date: '2026-08-15',
  created_at: '2026-07-10T09:30:00Z', created_at_date: '2026-07-10', total_amount: 28750,
  quotation_reference: { id: 18 },
  order_items: [{ id: 1, product_id: 5, product_name: 'Precision Drive Assembly', quantity: 10, price: 2875 }],
};

export const lifecycle = {
  sales_order_id: 42, customer: 'Apex Industrial', due_date: '2026-08-15', status: 'pending', owner: 'sales_rep_1',
  blockers: [{ kind: 'material', message: 'Two purchased bearings are below safety stock.', severity: 'warning' }],
  exceptions: [{ kind: 'quality_hold', message: 'First article inspection is required before release.', severity: 'warning', entity: { type: 'inspection', id: 9, reference: 'INS-00009' } }],
  next_actions: [{ key: 'confirm_order', label: 'Confirm order', permission: 'sales.orders.update', entity: { type: 'sales_order', id: 42, reference: 'SO-00042' } }],
  stages: [
    { key: 'rfq', label: 'RFQ', status: 'converted', state: 'complete', timestamp: '2026-07-01T08:00:00Z', owner: 'sales_rep_1', summary: 'Customer requirements qualified', entities: [{ type: 'rfq', id: 11, reference: 'RFQ-00011' }] },
    { key: 'quotation', label: 'Quotation', status: 'accepted', state: 'complete', timestamp: '2026-07-05T08:00:00Z', owner: 'sales_rep_1', summary: 'Commercial offer accepted', entities: [{ type: 'quotation', id: 18, reference: 'QUO-00018' }] },
    { key: 'sales_order', label: 'Sales order', status: 'pending', state: 'current', timestamp: '2026-07-10T09:30:00Z', owner: 'sales_rep_1', summary: 'Awaiting confirmation', entities: [{ type: 'sales_order', id: 42, reference: 'SO-00042' }] },
    { key: 'manufacturing', label: 'Manufacturing', status: 'not_started', state: 'upcoming', timestamp: null, owner: 'planner', summary: 'Production handoff pending', entities: [] },
    { key: 'operations', label: 'Operations', status: 'not_started', state: 'upcoming', timestamp: null, owner: 'operator_1', summary: 'No operations released', entities: [] },
    { key: 'quality', label: 'Quality', status: 'hold_required', state: 'blocked', timestamp: null, owner: 'qa_eng_1', summary: 'First article inspection required', entities: [{ type: 'inspection', id: 9, reference: 'INS-00009' }] },
    { key: 'completion', label: 'Completion', status: 'not_started', state: 'upcoming', timestamp: null, owner: null, summary: 'Awaiting production and quality release', entities: [] },
  ],
};

export async function mockApi(page: Page) {
  await page.route('**/api/**', async (route) => {
    const url = new URL(route.request().url());
    const { pathname } = url;
    if (pathname === '/api/demo/session') return route.fulfill({ json: { access: 'demo-access', token_type: 'bearer', user } });
    if (pathname === '/api/sales/orders/') return route.fulfill({ json: url.searchParams.has('page') ? { items: [order], total: 1, page: 1, page_size: 10 } : [order] });
    if (pathname === '/api/sales/orders/42') return route.fulfill({ json: order });
    if (pathname === '/api/mto/sales-orders/42/lifecycle') return route.fulfill({ json: lifecycle });
    if (pathname === '/api/sales/orders/42/status') return route.fulfill({ json: { ...order, status: 'confirmed' } });
    if (pathname === '/api/manufacturing/shop-floor/dashboard') return route.fulfill({ json: { active_operations: 3, pending_operations: 7, completed_today: 12, blocked_operations: 1 } });
    return route.fulfill({ json: [] });
  });
}

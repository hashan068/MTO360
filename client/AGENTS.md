# Frontend contract

- Import Ant Design 6 and `@ant-design/icons` directly. Shared components must add MTO360 domain behavior; never create pass-through compatibility barrels.
- Use Ant semantic/component tokens and CSS Modules. Do not target Ant internal DOM selectors.
- Ant Form owns form state. Zod owns normalization and cross-field validation; map API `field_errors` back to Ant fields.
- TanStack Query owns server state. Zustand is limited to durable presentation preferences.
- Use server-side pagination/filtering/sorting. Provide a mobile record representation when a table cannot reflow.
- Gate queries on resolved authentication and permissions. All requests use the shared authenticated API client.
- Never optimistically post finance, stock, payroll, approvals, quality dispositions, or destructive changes.
- Validate chart payloads as finite arrays and give responsive charts measurable minimum dimensions.
- Meet WCAG 2.2 AA, keyboard operation, 44px coarse-pointer targets, light/dark/system themes, and supported viewports.

Run before handoff:

```text
npm run lint
npm run typecheck
npm test
npm run test:a11y
npm run build
```

# Frontend contract

- Stack: React 19, Ant Design 6, Ant icons, CSS Modules, TanStack Query, Zod, Recharts, Zustand preferences.
- Import from `antd` and `@ant-design/icons` directly; avoid pass-through barrels, ProComponents and Ant internal selectors.
- Standard command errors use `application/problem+json` and nested `field_errors`.
- Tables use server pagination/filter/sort and a card/list representation below tablet width.
- Never optimistically execute accounting, stock, payroll, approval, quality-disposition, or destructive commands.
- Chart adapters accept arrays only, coerce finite numeric values, and render inside measurable containers.
- Acceptance viewports: 1440×900, 1024×768, 390×844. Target WCAG 2.2 AA.

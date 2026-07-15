---
name: build-ant-erp-ui
description: Build or revise MTO360 React workflows with Ant Design 6, typed forms, server-state queries, responsive ERP tables, accessibility, permissions, and production error handling. Use for frontend pages, components, forms, dashboards, charts, navigation, themes, and UI tests.
---

# Build Ant ERP UI

1. Read `client/AGENTS.md` and [frontend-contract.md](references/frontend-contract.md).
2. Identify the domain permission, API contract, state machine, irreversible actions, and narrow-layout representation.
3. Import Ant primitives directly and reuse owned ERP patterns. Add a shared component only when it owns MTO360 domain behavior.
4. Make Ant Form the state owner; parse with Zod before commands and map problem fields on failure.
5. Gate queries and actions on resolved authentication and exact permissions.
6. Implement loading, empty, denied, validation, conflict, retryable, and offline states.
7. Verify keyboard behavior, WCAG 2.2 AA, light/dark/system, compact/comfortable, three viewports, tests, and bundle impact.

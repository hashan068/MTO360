# ADR 0001: Ant Design 6 enterprise design system

Status: Accepted — 2026-07-15 (supersedes the 2026-07-14 shadcn decision)

## Context

The shadcn migration replaced Ant with a broad compatibility component containing weak `any` contracts and incomplete form validation. The deployed application and most domain screens were originally designed around Ant. Stable ProComponents does not support Ant 6.

## Decision

Use pinned Ant Design 6 core and Ant icons through direct package imports; pass-through compatibility barrels are prohibited. Use Ant CSS variables, semantic/component tokens, CSS Modules, React 19, TanStack Query, Zod, Recharts, and Zustand presentation preferences. Ant Form owns form state; Ant Table owns standard server-backed tables. Do not use ProComponents, Tailwind, shadcn/Base UI, React Hook Form, Lucide, Sonner, or Ant internal DOM selectors in the completed migration.

Support light/dark/system themes, compact/comfortable density, WCAG 2.2 AA, 44px coarse-pointer targets, and viewports 1440×900, 1024×768, and 390×844.

## Consequences

Workflow migrations replace complete component surfaces. Irreversible business commands remain non-optimistic and use permission, idempotency, concurrency, audit, and stable problem contracts. Route chunks remain lazy and the initial shell budget is 250 KB gzip.

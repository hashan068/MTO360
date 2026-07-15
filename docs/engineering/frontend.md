# Frontend engineering standard

Import Ant Design and Ant icons directly, then compose them with semantic tokens and CSS Modules. A shared product component must add domain behavior; do not mirror Ant APIs or create pass-through barrels. TanStack Query owns server state and Zustand owns only persisted presentation preferences.

Ant Form owns values, touched state, focus, dependencies, and accessibility. Parse normalized values through Zod before commands. Map problem `field_errors` to nested names, retain input, focus the first error, and show the problem detail once at form level.

Tables use server pagination/filtering/sorting, stable row keys, permission-aware actions, explicit loading/empty/error states, and mobile cards. Charts receive normalized finite arrays and render only inside measurable containers. Irreversible commands are never optimistic.

Every workflow supports keyboard operation, light/dark/system, compact/comfortable, coarse-pointer targets, and the three acceptance viewports.

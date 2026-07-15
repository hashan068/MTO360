# ADR 0002: Keycloak SSO and local break-glass sessions

Status: Amended — 2026-07-15

## Decision

Canonical session endpoints live under `/api/auth`; `/api/token` remains a temporary compatibility alias. Access JWTs are short-lived and held only in memory. Refresh JWTs use HttpOnly, Secure, SameSite=Strict cookies scoped to `/api/auth`. Initialization refreshes and then calls `/api/auth/me`; logout and failed refresh clear every local session value.

Keycloak 26.7.0 is the organization identity provider. The SPA uses authorization-code flow with S256 PKCE through the official `keycloak-js` adapter and initializes Keycloak before React Router. Keycloak access and refresh tokens remain in adapter memory. FastAPI independently verifies the token signature, issuer and `mto360-api` audience against the private JWKS endpoint.

The `mto360-web` client retains Keycloak 26's built-in `basic` default client scope because its standard subject mapper supplies the immutable `sub` claim used to bind external identities. Source and release verification also require the custom API audience and full-path group mappers. A failed callback or provisioning request keeps organization sign-in visible and surfaces the server error instead of silently falling back to the unrelated local-login form.

Only explicitly mapped Keycloak groups become MTO360 roles. The mapping is an allowlist; unknown groups grant nothing. A valid identity with no mapped group is denied. Auto-provisioning rejects email collisions with local accounts and emits audit and outbox evidence. MTO360 permissions remain authoritative after identity proof.

Production onboarding is invitation-only. Self-registration and API documentation are disabled in production. Login-like endpoints are rate-limited and return request IDs for correlation.

Local invitation authentication remains enabled as a tested break-glass path. Keycloak's bootstrap administrator is only for identity administration and is not automatically an MTO360 application administrator.

## Consequences

The same-origin `/auth` reverse proxy avoids a second public origin. JavaScript cannot persist either local or Keycloak tokens. Keycloak group changes synchronize on the next authenticated API request. Rotating the local JWT key invalidates local sessions; Keycloak signing-key rotation is handled by the bounded JWKS cache.

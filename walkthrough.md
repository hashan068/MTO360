# MTO360 Production and Demo Runbook

This runbook is the source of truth for releasing, operating, restoring and demonstrating MTO360. Run VPS commands as root unless noted.

> Current release status (2026-07-15): private pre-production runs the Ant Design 6 foundation from `codex/ant-erp-major`; it is not a production cutover or acceptance of the unchecked full-suite gates in `task.md`. Sections 7 and 8 are historical evidence.

## 1. One-time private production setup

1. Take a verified dump with the currently running PostgreSQL 13 container before changing credentials.
2. Open `psql` inside the current database container and run `\password mto360_user` interactively so the new value is not written to shell history. Generate a separate 64+ character JWT secret. Treat every former workspace `.env.prod` value as compromised.
3. Copy `.env.prod.example` to `/etc/mto360/.env`, preserve the deployed `mto360_user`/`mto360_production` identity, insert the rotated password (URL-encoded in `DATABASE_URL`), replace every placeholder, then run `chown root:root /etc/mto360/.env && chmod 600 /etc/mto360/.env`.
4. Install the private-access helper: `install -m 750 scripts/vps/configure-private-access.sh /usr/local/sbin/mto360-private-access`.
5. Run `mto360-private-access`. Authenticate the node into the intended tailnet when Tailscale prints its authorization URL.
6. Confirm `tailscale serve status` maps the private HTTPS hostname to `http://127.0.0.1:8080`.
7. Confirm `ufw status` denies public TCP ports 80, 38100 and 28472. Do not expose PostgreSQL or FastAPI directly.

Production acceptance:

```bash
ss -lntp | grep -E ':(80|38100|28472)\b' && exit 1 || true
curl -fsS http://127.0.0.1:8080/healthz
curl -fsS http://127.0.0.1:8080/health/ready
tailscale serve status
```

The browser-facing origin in `CORS_ORIGINS` must exactly match the assigned `https://<device>.<tailnet>.ts.net` origin.

## 2. Release from the workstation

Requirements: clean Git index/worktree for tracked files, PowerShell 7, Python, Node/npm, SSH key access and at least 2 GiB free under `/opt`.

Before release, `ssh -o BatchMode=yes root@109.199.121.233 true` must succeed. A public IP and password prompt are not sufficient for unattended rollback-safe deployment; install the operator's SSH public key first. Never weaken `deploy.ps1` clean-tree validation to work around tracked caches or local database files.

```powershell
./deploy.ps1 -VpsIp 109.199.121.233 -SshUser root
```

The command runs backend tests, frontend lint/typecheck/tests/build, creates a Git-only archive, uploads it, and invokes the versioned release script. The VPS then:

1. validates configuration, file permissions, Docker and disk space;
2. creates a pre-release custom-format database dump;
3. builds SHA-tagged images;
4. runs `alembic upgrade head` exactly once;
5. idempotently reconciles the canonical permission/role catalog without creating users;
6. starts health-checked services without `docker compose down`;
7. smoke-tests liveness and database readiness;
8. switches `/opt/mto360/current` only after success;
9. restores the prior release automatically if any step fails.

Inspect with `docker compose --env-file /etc/mto360/.env -f /opt/mto360/current/docker-compose.prod.yml ps` and `docker compose ... logs --since 10m`.

## 3. Backups and restore drill

Install scripts and schedule the daily backup:

```bash
install -m 750 /opt/mto360/current/scripts/vps/backup.sh /usr/local/sbin/mto360-backup
install -m 750 /opt/mto360/current/scripts/vps/restore-drill.sh /usr/local/sbin/mto360-restore-drill
echo '17 2 * * * root /usr/local/sbin/mto360-backup >>/var/log/mto360-backup.log 2>&1' >/etc/cron.d/mto360-backup
```

`backup.sh` creates and verifies PostgreSQL custom-format dumps, retains 7 daily, 4 weekly and 6 monthly copies, and uploads encrypted copies when the restic/S3 settings are present. Test restore quarterly and after material schema changes:

```bash
/usr/local/sbin/mto360-restore-drill /opt/mto360/backups/daily/<backup>.dump
```

A drill passes only when a clean container on the deployed PostgreSQL major version restores successfully and contains application tables. Record date, backup name, duration and table count in the operations log. PostgreSQL major upgrades require a separate `pg_upgrade` release; never attach a newer server directly to the PostgreSQL 13 volume.

## 4. Public demo

The public demo must not reuse production credentials, volumes or hostnames.

1. Copy `.env.demo.example` to `/etc/mto360/demo.env`; replace placeholders and set mode 600.
2. Start with `docker compose --env-file /etc/mto360/demo.env -f docker-compose.demo.yml up -d`.
3. Initialize with `scripts/vps/reset-demo.sh`.
4. Schedule the deterministic reset: `echo '12 3 * * * root /opt/mto360/current/scripts/vps/reset-demo.sh >>/var/log/mto360-demo-reset.log 2>&1' >/etc/cron.d/mto360-demo-reset`.

Demo sessions are launched by persona key, never by displaying passwords. DELETE, user/role/invitation administration, secret access and exports are rejected server-side in demo mode.

## 5. Guided evaluator journey

1. Open the demo and choose Sales. Review the seeded RFQ and quotation pipeline, then open Sales Orders.
2. Open a seeded order and use the Lifecycle workspace to follow RFQ → quotation → sales order → manufacturing → operation → quality → completion.
3. Review blockers, material exceptions, due date, owner and the next permitted action.
4. Relaunch as Planner to inspect shortages/capacity, Operator for assigned work, Quality for inspections/holds/NCRs, and Executive for cross-module exceptions.
5. Verify that actions and navigation change with the persona and that direct unauthorized API calls return 403.

## 6. Rollback and incident response

Automatic rollback handles failed readiness. For a manual rollback, identify the prior directory under `/opt/mto360/releases`, set `MTO360_IMAGE_TAG` to its basename, run its compose file with `/etc/mto360/.env`, verify readiness, then repoint `/opt/mto360/current`.

On suspected credential disclosure: revoke Tailscale node access if needed, rotate database and JWT secrets, expire all sessions, redeploy, and verify both local and offsite backups before changing data.

## 7. Historical shadcn release evidence (2026-07-14)

- Frontend: ESLint 9 zero warnings, strict TypeScript, 25 Vitest assertions, 24 Playwright cases (20 executed and 4 viewport-specific visual skips), axe at all three supported widths, and production build passed.
- Coverage gate: 97.91% branches and 100% statements/functions/lines across the security-critical auth/session and semantic-status unit scope; workflow and responsive rendering are additionally exercised by Playwright.
- Visual baselines: dashboard, sales-order table, RFQ form, lifecycle, scheduler and shop floor in light and dark mode.
- Bundle: initial shell approximately 125 KB gzip, below the 250 KB release ceiling; routes remain lazy-loaded.
- Supply chain: Ant Design and Ant icons removed; `npm audit` reports zero vulnerabilities after the Vite 7 toolchain upgrade.
- Backend: 45 tests passed; empty PostgreSQL 13 migration and stamped production-style upgrade rehearsal passed.
- Live audit: the configured `contabo` SSH profile succeeded and confirmed the legacy containers still publish ports 80, 38100 and 28472. Tailscale is installed and `tailscaled` is active, but the node is awaiting owner authorization.
- Safety point: `/opt/mto360/backups/daily/pre-security-20260714T153404Z.dump` was created in PostgreSQL custom format, its archive listing was verified, and its mode is `600` before any credential or topology change.
- Release input: an isolated clean 663-file snapshot was created at `C:\Users\ASUS\AppData\Local\Temp\mto360-release-ready`; use `git rev-parse --short=12 HEAD` there for its immutable release SHA. The user's dirty workspace was not committed, reset or repackaged with caches/databases.

## 8. Production incident and hotfix evidence (2026-07-15)

Symptoms were repeated 401 responses for notifications and inspector assignments, a 500 from manufacturing bottleneck analytics, Recharts negative-size warnings, `axisSelectors` calling `.slice()` on a non-array dashboard object, and stale dynamically imported chunks being returned as HTML.

Root causes and permanent corrections:

1. Legacy feature clients bypassed the shared authenticated client and looked for tokens under conflicting local-storage keys. All application requests now cross the shared session/refresh boundary; notification reads use the actual `/read` endpoint.
2. `AnalyticsService.get_bottleneck_analysis` called `WorkCenterRepository.get_active_work_centers`, which never existed. It now uses the tested `get_all(active_only=True)` repository contract and the full release also calculates wait time with a portable joined query.
3. The quality dashboard returns a `trends` object, while the analytics page passed it to Recharts as if it were an array. Trend endpoints and runtime array/finite-number validation now establish a stable chart contract. Responsive containers have explicit measurable parents and minimum dimensions.
4. React Query's default retries amplified one server failure into repeated requests. Client errors are no longer retried and transient/server failures receive one retry.
5. The old Nginx configuration cached release HTML and returned `index.html` for missing asset URLs. HTML is now `no-store, no-cache, must-revalidate`; hashed assets are immutable and missing assets return 404.

Live safety and verification:

- Pre-hotfix PostgreSQL custom dump: `/opt/mto360/backups/daily/pre-hotfix-20260715T064700Z.dump`, verified with `pg_restore -l`, 183,723 bytes, mode `600`.
- Exact affected-source rollback archive: `/opt/mto360/hotfix-backups/20260715T064700Z/source.tar.gz`, mode `600`.
- Images compiled before container replacement; PostgreSQL was not restarted or modified.
- `GET /api/manufacturing/analytics/bottlenecks?limit=10` returns HTTP 200 with a JSON list.
- Authenticated `GET /api/notifications/` and `GET /api/quality/inspections/my-assignments` return HTTP 200 with JSON lists.
- Browser verification loaded `/assets/index-Cq7exbxm.js` and reported no console warnings/errors on the login route.
- `index.html` returns the no-store policy plus CSP/nosniff headers; an obsolete chunk returns HTTP 404.
- Local regression gates: 47 backend tests and 37 frontend tests passed; ESLint, strict TypeScript, contract generation and the production build passed.

The live hotfix deliberately retains the existing public topology until the owner authorizes the already-installed Tailscale node. The private versioned release must remain blocked until that authorization succeeds; otherwise binding the frontend to loopback would make the application unreachable.

## 9. Ant Design 6 ERP development evidence (2026-07-15)

This evidence applies only to the local `codex/ant-erp-major` branch and does not authorize a production cutover.

- Frontend dependencies are pinned to `antd@6.5.1` and `@ant-design/icons@6.3.2`; ProComponents is not used.
- Real Ant Form/Table/Layout/Menu/Drawer/ConfigProvider primitives replaced the fake shared ERP implementation. Product code imports `antd` and `@ant-design/icons` directly; the pass-through compatibility barrels are deleted. Login and the responsive shell use Ant APIs plus CSS Modules.
- Light, dark and system themes and compact/comfortable density are controlled through Ant semantic/component tokens.
- Zod normalization and cross-field validation can be applied to Ant Form; RFC-style backend `field_errors` map to nested Ant name paths without discarding entered values.
- The new `/api/v1/platform` and `/api/v1/finance` foundations include organization/master data, fiscal periods, ledger accounts, balanced journals, immutable stock/cost records, idempotency, append-only audit and a transactional outbox.
- Development, production and demo Compose files include a dedicated outbox worker. PostgreSQL claims use `FOR UPDATE SKIP LOCKED`; retries use bounded exponential backoff.
- Alembic reports one head, `identity_attachments`. The runtime `create_all + stamp` bridge is gone: the first revision installs a frozen, hash-checked 132-statement PostgreSQL baseline only when the target is empty. A disposable PostgreSQL 13 rehearsal reached the head with 72 public tables, 149 foreign keys and database-level immutable-ledger guards; an attempted direct audit update was rejected. Production-clone and PITR rehearsals remain cutover gates.
- Official skill validation passes for all four repository skills under `.agents/skills`.
- Verified local gates: 68 backend tests and 44 frontend tests passed; ESLint, strict TypeScript, deterministic OpenAPI drift checking, all three Compose configurations and the budget-enforced production build passed. The only Python warning is the upstream Starlette `python_multipart` pending deprecation.
- Browser verification: 20 Playwright cases passed and 4 non-canonical viewport visual cases were intentionally skipped. All five persona launch contracts pass at desktop, tablet and mobile; the complete seeded sales lifecycle passes at all three viewports with no serious axe findings and no horizontal page overflow. Twelve canonical desktop visual baselines cover dashboard, order list, lifecycle, RFQ form, scheduler and shop floor in light and dark modes.
- Current initial shell: 199.96 KiB gzip after lazy-loading the authenticated route and application layout boundaries and integrating Keycloak. `npm run build` now fails automatically above 250 KiB gzip.
- Tailwind, shadcn metadata, Base UI, React Hook Form, TanStack Table, Lucide, Sonner, CVA and tailwind-merge have been removed from the product and dependency graph. The former 40.66 KB generated stylesheet is now an 8.92 KB owned token/layout layer; new composed screens continue to use CSS Modules. `npm audit --omit=dev` reports zero vulnerabilities.
- ESLint now includes a deterministic module-boundary gate: feature modules can consume another domain only through its published `api` or `types` contract (with the existing auth session store recorded as a transitional application contract).
- Repository hygiene: 179 previously tracked `__pycache__`, `.pytest_cache`, bytecode and local-database artifacts were removed from the Git index without deleting local copies. Ignore/export rules and `deploy.ps1` now fail closed if any return; the verified tracked count is zero.

Before recording a cutover candidate, run:

```powershell
python .agents/skills/write-safe-migration/scripts/check_migration_chain.py
pwsh .agents/skills/verify-erp-release/scripts/run_release_gates.ps1
git grep -n -E "tailwind|shadcn|@base-ui|lucide-react|sonner|react-hook-form|@tanstack/react-table"
```

The final command must find no product dependency or compatibility implementation; retained historical ADR/runbook prose is allowed when clearly marked superseded or historical.

## 10. Simple Keycloak and MinIO pre-production stack (2026-07-15)

This environment is not production and no production snapshot exists or is required. The topology uses one Compose project and one loopback listener; no Keycloak, MinIO, FastAPI or PostgreSQL host ports are published.

1. Copy `.env.prod.example` to `/etc/mto360/.env`, set `APP_ORIGIN` and `CORS_ORIGINS` to the same exact HTTPS origin, and replace every PostgreSQL, JWT, Keycloak and MinIO placeholder with independent random values.
2. From the release directory run `docker compose --env-file /etc/mto360/.env -f docker-compose.prod.yml up -d --build`.
3. Confirm `docker compose --env-file /etc/mto360/.env -f docker-compose.prod.yml ps` reports both PostgreSQL services, Keycloak, MinIO, backend, worker and frontend healthy.
4. Before Tailscale is authorized, reach the loopback frontend with `ssh -L 8080:127.0.0.1:8080 root@109.199.121.233` and browse to `http://localhost:8080`. For this HTTP-only tunnel rehearsal use a matching localhost `APP_ORIGIN` in a disposable environment; the hardened shared environment requires HTTPS.
5. Open `<APP_ORIGIN>/auth/admin`, sign in with the Keycloak bootstrap administrator, select the `mto360` realm, create a person, and assign exactly one or more imported MTO360 groups. Do not give ordinary users access to the `master` realm.
6. Sign into MTO360 using **Continue with organization account**. The first API request provisions the mapped application roles and writes audit/outbox evidence. The local invitation login remains the break-glass path.
7. The backend creates the private `mto360-documents` bucket automatically. MinIO Console is intentionally not exposed; inspect it only through a temporary SSH/Docker-network diagnostic when necessary.

Keycloak realm import runs only when the realm does not already exist. After initial creation, make controlled realm changes in Keycloak and export a reviewed realm representation before treating configuration changes as source-controlled. MinIO on the same VPS is application storage, not an offsite backup; production remains blocked until attachments have independent encrypted backup and restore evidence.

Local container rehearsal evidence: Keycloak 26.7.0 and its PostgreSQL 17 database reached healthy state, the `mto360` discovery document returned the exact configured issuer and S256 support, and the imported `mto360-web` client was public with standard flow enabled, direct grants disabled, S256 required, exact expanded origins, ten canonical groups, and audience/group mappers. MinIO `RELEASE.2025-09-07T16-13-09Z` reached `/minio/health/ready`; this is the newest release verified to have a Quay image, because the later 2025-10-15 source release has no matching registry manifest. The rehearsal also proved that Keycloak readiness must use `/auth/health/ready` when the HTTP relative path is `/auth`. None of the three infrastructure services published a host port, and the temporary containers were removed after verification.

## 11. Verified private pre-production deployment (2026-07-15)

This is a pre-production deployment, not acceptance of the unfinished full-suite ERP scope in `task.md`.

- Active release: `d5cded49f9e6` at `/opt/mto360/releases/d5cded49f9e6`; prior releases `0c0823cb16b8`, `a1008f04ba1f`, `25fdd8e6647a` and the original `/root/mto360` tree are retained for application rollback.
- Configuration: `/etc/mto360/.env`, owner `root:root`, mode `600`. Secrets were generated on the VPS and were never packaged or printed.
- Access: only `127.0.0.1:8080` is listening. Use `ssh -L 8080:127.0.0.1:8080 contabo`, then open `http://localhost:8080`. Tailscale remains `NeedsLogin`; after owner authorization, replace this temporary origin with the private `https://*.ts.net` origin and restore `APP_MODE=production`/`COOKIE_SECURE=true`.
- Bootstrap identity: retrieve the current one-time `mto360-owner` credentials with `ssh contabo 'cat /etc/mto360/bootstrap-owner.txt'`. This is a Keycloak account: select **Sign in with Keycloak organization account**, enter the temporary credentials on the Keycloak page, and complete the required password change. Never enter this account in the lower emergency-local-account form, which authenticates a separate MTO360 database identity. The credential visible in the support screenshot was rotated and is no longer valid; the replacement file is `root:root` mode `600`.
- Backup: `/opt/mto360/backups/daily/pre-release-20260715T140459Z.dump`, PostgreSQL custom format, 183,723 bytes, SHA-256 `057aa01b1fae63adecc7c9b95b02c85a25c33ebdb7f985cb9ca6ae671b1d59e5`, mode `600`.
- Restore and migration rehearsal: the backup restored into a clean PostgreSQL 13 container. Upgrading its `rename_proc_rfq_enums` schema to `identity_attachments` retained the identical pre-existing table row-count SHA-256 `8eec2c652246ad41f1e5d7a52cb838c23fd7348cc990d0b3a56aed96b4e688e1`, reached 72 tables and 149 foreign keys, installed five physical immutable triggers/ten trigger-event rows, and rejected direct audit mutation.
- Live acceptance: all seven Compose services are healthy; `/healthz` and `/health/ready` return 200; Keycloak discovery reports `http://localhost:8080/auth/realms/mto360`; `/docs`, `/redoc`, `/openapi.json`, and missing asset chunks return 404; the live database reports `identity_attachments`, 72 tables, 149 foreign keys and ten immutable-trigger event rows.
- External scan from the release workstation: TCP 80, 8080, 38100 and 28472 are unreachable at `109.199.121.233`. PostgreSQL, FastAPI, Keycloak, Keycloak PostgreSQL and MinIO have no host-published ports.
- Verification before cutover: 68 backend tests, 44 frontend tests, one 15-revision Alembic head, the real PostgreSQL rehearsal, generated-contract drift, lint, strict TypeScript, the 199.96 KiB initial-shell budget, and 20 active Playwright cases passed. Four non-canonical visual cases remain intentionally skipped.
- Startup log note: Keycloak performs a handled `aurora_version()` compatibility probe against PostgreSQL. The initial release script also called `pg_isready` without `-d`, producing one harmless missing-database FATAL; the script now supplies the configured database explicitly.
- Authentication UI incident: the bootstrap credentials were initially submitted through the local break-glass form and correctly rejected because no local account existed. The Keycloak user was independently verified as enabled, assigned to `Administrators`, holding one credential and requiring `UPDATE_PASSWORD`. Release `a1008f04ba1f` labels both providers explicitly and explains that `mto360-owner` uses Keycloak. All 42 frontend tests, the accessibility gate, lint, strict TypeScript and the production build passed; the live `LoginPage-Bm-Ny4Hl.js` chunk contains the corrected instruction. Post-release readiness reported database and object storage reachable, missing chunks and docs returned 404, and external TCP 80, 8080, 38100 and 28472 remained unreachable.
- OIDC callback incident: Keycloak 26 issued access tokens without `sub` because the imported web client omitted the built-in `basic` default scope, and the application database contained no canonical roles because release startup migrated without catalog reconciliation. The live client and realm source now include `basic`; release startup idempotently seeds the single canonical catalog before readiness; client recovery keeps organization sign-in visible after callback/provisioning errors. A real owner token returned HTTP 200 from `/api/auth/me`, provisioned one `oidc:mto360` identity, mapped `Administrator`, and returned all 69 permissions. The database contains 69 permissions, 10 roles and 203 role-permission links after repeated seeding. Direct grants were disabled after the guarded probe and the owner again requires `UPDATE_PASSWORD`.
- Final release backup: `/opt/mto360/backups/daily/pre-release-20260715T154251Z.dump`, PostgreSQL custom format, 291,406 bytes, SHA-256 `516ab50397374c2d093fe439fb96ce1e5520708c78720d415c31e50ace7f3ffc`, owner `root:root`, mode `600`, archive listing validated. Release creation now sets `umask 077`, applies mode `600`, and fails before cutover if `pg_restore -l` rejects the archive.

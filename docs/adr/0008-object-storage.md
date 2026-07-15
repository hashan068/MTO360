# ADR 0008: Private single-node MinIO for pre-production documents

Status: Accepted — 2026-07-15

## Decision

The current pre-production VPS runs one pinned, single-node MinIO service on the private Docker network. Neither the S3 API nor MinIO Console binds a host port. FastAPI is the only object-store client and streams permission-checked uploads and downloads. PostgreSQL owns attachment metadata, public identity, document linkage, hash, size, archival state, audit evidence, and outbox events.

The bucket is created idempotently during backend startup and checked by readiness. Allowed content types and a 25 MiB limit are enforced before upload. Binary objects are immutable in normal workflows; archive hides metadata but does not destroy evidence.

## Consequences

This is deliberately simple and appropriate for a pre-production single VPS. It is not an independent backup: losing the VPS can lose PostgreSQL and MinIO together. Before production, attachment data needs an encrypted offsite replication/backup target and a measured restore drill.

The image is pinned to `RELEASE.2025-09-07T16-13-09Z`, the newest release verified to exist in MinIO's Quay registry during the 2026-07-15 container rehearsal. The later 2025-10-15 source release has no matching Quay image. The community repository became source-only and archived in 2026, so the storage choice must receive a security/support review before production rather than silently tracking an unmaintained `latest` tag.

# ADR-023 — Reuse workstation Twenty; platform owns Postgres

## Title

Local Docker topology: external Twenty, dedicated platform Postgres

## Status

Accepted

## Decision

Local development reuses the already-running Twenty CRM Compose stack
(`~/twenty`, image `twentycrm/twenty:v2.31.1`, server
`http://localhost:3000`). This repository’s Docker Compose starts only
`control-api`, `worker`, and a dedicated platform PostgreSQL on host
port **5434**.

It must not start a second Twenty, Twenty’s database, or Twenty’s Redis.

**Auda_Systems3 Docker is off-limits.** Do not start, stop, restart,
exec, compose, migrate, or bind to `compliance-db-local`,
`compliance-pgbouncer-local`, `compliance-redis-local`, host ports
`:5432` / `:5433` / `:6379`, or
`Documents/Auda_Systems3/docker-compose.local.yml`.

Allowed Docker work for this platform: inspect/use the existing Twenty
stack when the operator asks, and create/manage only containers defined
under `acquisition-platform/infra/docker/`.

The platform EventBus remains a Postgres outbox (no platform Redis).
`CRMAdapter` is configured with `CRM_BASE_URL=http://localhost:3000`.

## Consequences

Architecture spine AD-17. Twenty image is pinned to `v2.31.1` now, not
at a later compose lock. Host port collisions with existing workstation
containers are avoided. Production Twenty hosting remains separate.

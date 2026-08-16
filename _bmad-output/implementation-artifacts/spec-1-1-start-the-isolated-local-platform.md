---
title: 'Start the isolated local platform'
type: 'feature'
created: '2026-08-15'
status: 'done'
baseline_commit: 'NO_VCS'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-1-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** This workstation already runs Twenty CRM. The acquisition repo has no Compose stack, so Camila cannot start Control API, worker, and platform Postgres without risking Auda product Docker or a second CRM.

**Approach:** Add a Compose file under `infra/docker/` that starts only `control-api`, `worker`, and dedicated Postgres on host `5434`, with health-stub apps and `CRM_BASE_URL` pointing at the existing Twenty.

## Boundaries & Constraints

**Always:**
- Start Compose only from `infra/docker/`. Defined/started services are exactly `control-api`, `worker`, `postgres`.
- Platform Postgres publishes `5434:5432` only. Image is PostgreSQL 18.x. Python stubs use 3.13.
- `CRM_BASE_URL` defaults to `http://localhost:3000`. Docs/adapter notes pin Twenty to `twentycrm/twenty:v2.31.1` and never `latest`.
- `control-api` and `worker` each expose an HTTP health endpoint so “started” is testable.
- Allowed Docker work: create/manage only containers defined under `acquisition-platform/infra/docker/`.

**Ask First:**
- Changing published host ports, adding a Compose service, or operating on `~/twenty` / Auda_Systems3.
- If the Docker daemon is unavailable on this machine.

**Never:**
- Start Twenty, Twenty’s Postgres, Twenty’s Redis, or any platform Redis.
- Bind or use host ports `5432`, `5433`, or `6379`.
- Start, stop, restart, exec, compose, migrate, or bind to Auda_Systems3 / `compliance-*` / `Documents/Auda_Systems3/docker-compose.local.yml`.
- `docker compose` against `~/twenty` unless the operator explicitly asks.
- Implement assess, CRM writes, Campaign loader, PolicyEngine, SecretProvider, CLI, CI isolation guard, or the Story 1.2 monorepo seed beyond files this stack needs.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Happy start | `docker compose up` from `infra/docker/` | Only `control-api`, `worker`, `postgres` start; Postgres accepts connections on `localhost:5434`; both app health endpoints return success | Compose fails if a listed service cannot become healthy |
| Isolation inspect | Read Compose + infra scripts | No `twenty`, Twenty DB, Twenty Redis, or platform Redis services; no host bind of `5432`/`5433`/`6379`; no Auda_Systems3 / `compliance-*` paths | Static test fails the change |
| CRM pointer | Fresh env / `.env.example` | `CRM_BASE_URL=http://localhost:3000` | Do not start Twenty if it is down; this story does not call CRM |
| Twenty pin | Adapter/docs notes | Image pin `twentycrm/twenty:v2.31.1`; `latest` is forbidden | N/A |

</frozen-after-approval>

## Code Map

Greenfield — no `infra/docker/`, `apps/`, Compose, Dockerfiles, or app Python exist. Ignore older docs that still bundle Twenty in Compose (`docs/adr/ADR-005-docker-compose-local.md`, `docs/docs/DOC-002-system-architecture.md`).

**Read-only contract:**
- `_bmad-output/planning-artifacts/epics.md` L280–302 — Story 1.1 ACs
- `_bmad-output/planning-artifacts/architecture/architecture-acquisition-platform-2026-08-15/ARCHITECTURE-SPINE.md` L291–302 (AD-17), L329–335 (Python 3.13, Postgres 18.x, Compose services), L344–375 (`apps/control-api/`, `infra/docker/`)
- `docs/adr/ADR-023-local-docker-reuse-twenty.md` — external Twenty `v2.31.1` at `:3000`; platform Compose = api + worker + Postgres `:5434`; Auda_Systems3 off-limits
- `_bmad-output/implementation-artifacts/epic-1-context.md` — isolation + stub-health summary
- `docs/examples/repository-structure.md` — proposed tree only; spine + AD-17 win if they conflict (`admin-web` is stale)

**Create:**
- `infra/docker/docker-compose.yml` — name `acquisition-platform`; volume `acquisition_pgdata`; only three services; `postgres` `5434:5432`; `CRM_BASE_URL` default; no Redis/Twenty
- `infra/docker/.env.example` — `CRM_BASE_URL`, local Postgres placeholders (not real secrets)
- `apps/control-api/` — FastAPI (or equivalent) `GET /health` + Dockerfile `python:3.13-*`
- `apps/worker/` — stub process with HTTP `/health` + Dockerfile `python:3.13-*` (compose service name `worker`; not in the 1.2 seed list, required by AD-17)
- `infra/docker/README.md` — start from this directory; isolation + Twenty pin
- `docs/adapters/twenty.md` — pin `twentycrm/twenty:v2.31.1`, never `latest`; CRM is external
- `tests/infra/test_compose_isolation.py` — parse Compose/scripts; assert services, `5434:5432`, `CRM_BASE_URL`, forbidden names/ports/paths absent

**Do not create in this story:** `apps/reviewer-web/`, `agents/`, `services/*`, `connectors/*`, `packages/*`, `configs/campaigns/`, CI workflows.

## Tasks & Acceptance

**Execution:**
- [x] `infra/docker/docker-compose.yml` -- name the project `acquisition-platform`; volume `acquisition_pgdata`; define only `control-api`, `worker`, `postgres`; map `5434:5432`; default `CRM_BASE_URL=http://localhost:3000`; healthchecks for all three -- AD-17 / ADR-023 topology
- [x] `infra/docker/.env.example` -- document `CRM_BASE_URL` and local Postgres placeholders -- operators can start without inventing env keys
- [x] `apps/control-api/` -- Python 3.13 FastAPI (or equivalent) health stub + Dockerfile -- “started” is testable
- [x] `apps/worker/` -- Python 3.13 health stub + Dockerfile -- compose `worker` is testable without an assess pipeline
- [x] `infra/docker/README.md` -- start from `infra/docker/`; list the three services; pin Twenty `v2.31.1`; state isolation rules -- operator runbook
- [x] `docs/adapters/twenty.md` -- pin `twentycrm/twenty:v2.31.1` and never `latest`; CRM is already-running at `http://localhost:3000` -- Story 1.1 adapter-note AC
- [x] `tests/infra/test_compose_isolation.py` -- assert the I/O matrix isolation/CRM-pointer/pin cases against Compose + infra files; allow `5434:5432` and do not fail on container-side `5432` -- catch forbidden ports/services before `up`

**Acceptance Criteria:**
- Given a checkout of this repository, when I start Compose from `infra/docker/`, then only `control-api`, `worker`, and `postgres` are defined and started, platform Postgres is reachable on `localhost:5434` (`5434:5432`), and both app health endpoints succeed.
- Given this repository’s Compose and scripts, when I inspect published host ports and service names, then they do not bind `5432`, `5433`, or `6379`, do not define Twenty/Redis services, and do not reference Auda_Systems3 / `compliance-*` / `~/twenty` compose.
- Given a fresh env from `.env.example`, when Compose starts, then `CRM_BASE_URL` is `http://localhost:3000` and Twenty is not started by this repo.
- Given docs/adapter notes, when I read the Twenty pin, then the image is `twentycrm/twenty:v2.31.1` and `latest` is forbidden.

## Design Notes

Worker must serve HTTP `/health` (not only a process-alive check) so Compose healthchecks match the control-api stub. Publish api/worker on unused host ports (suggested `8080` / `8081`); never `3000`, `5432`, `5433`, or `6379`. Postgres image `postgres:18`. Compose project name is `acquisition-platform`; Postgres volume is `acquisition_pgdata`. Isolation tests must allow the `5434:5432` mapping and must not fail on the container-side `5432`. No CRM client, outbox, or EventBus in this story — `CRM_BASE_URL` is env only.

## Spec Change Log

## Verification

**Commands:**
- `python3 -m pytest tests/infra/test_compose_isolation.py` -- expected: pass; only three services; `5434:5432` allowed (container-side `5432` is not a failure); `CRM_BASE_URL` default; no Twenty/Redis/Auda/forbidden host ports
- `docker compose -f infra/docker/docker-compose.yml config --services` -- expected: project `acquisition-platform`; exactly `control-api`, `worker`, `postgres`
- `docker compose -f infra/docker/docker-compose.yml up -d --wait` from `infra/docker/` -- expected: three healthy services; volume `acquisition_pgdata`; `localhost:5434` accepts Postgres; both `/health` endpoints succeed
- `rg -n "Auda_Systems3|compliance-|5433|6379|twentycrm/twenty:latest" infra/docker apps tests/infra docs/adapters/twenty.md` -- expected: no Auda/compliance/`latest`; host `5432`/`5433`/`6379` absent; `5432` only as the container-side of `5434:5432`

**Manual checks (if no CLI):**
- Confirm no containers named `compliance-*` were created or touched by this compose project.

## Suggested Review Order

**Compose topology**

- Project name and the only three allowed services.
  [`docker-compose.yml:1`](../../infra/docker/docker-compose.yml#L1)

- Host `5434` maps to container `5432`; volume is `acquisition_pgdata`.
  [`docker-compose.yml:11`](../../infra/docker/docker-compose.yml#L11)

- `CRM_BASE_URL` defaults to the already-running Twenty; no CRM service.
  [`docker-compose.yml:25`](../../infra/docker/docker-compose.yml#L25)

**Health stubs**

- Control API `GET /health` is the testable “started” contract.
  [`main.py:6`](../../apps/control-api/main.py#L6)

- Worker serves HTTP `/health` so Compose healthchecks match the API.
  [`main.py:6`](../../apps/worker/main.py#L6)

**Isolation and pin**

- Twenty is external and pinned to `v2.31.1`, never `latest`.
  [`twenty.md:6`](../../docs/adapters/twenty.md#L6)

- Operator start path and isolation rules live next to Compose.
  [`README.md:23`](../../infra/docker/README.md#L23)

**Tests**

- Static checks allow `5434:5432` and forbid Twenty/Redis/Auda ports.
  [`test_compose_isolation.py:139`](../../tests/infra/test_compose_isolation.py#L139)

- In-process `/health` tests cover the stubs without Docker.
  [`test_health_stubs.py:24`](../../tests/infra/test_health_stubs.py#L24)

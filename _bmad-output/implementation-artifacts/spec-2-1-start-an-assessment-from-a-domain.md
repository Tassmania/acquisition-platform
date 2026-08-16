---
title: 'Start an Assessment from a domain'
type: 'feature'
created: '2026-08-15'
status: 'done'
baseline_commit: 'f2f0d5bb2c63aa6520427546b8383ecd967ba32c'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-2-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Epic 1 can load `auda-chile-21719` and enforce MANUAL policy, but there is no `assess` path, Company Digital Twin, or Assessment row — Camila cannot start a durable run from a domain.

**Approach:** Add one `AssessmentApplicationService` used by `acquisition assess` and `POST /api/v1/assessments`. Create or match a Company (FR-3/FR-4), persist an Assessment at `CREATED` with campaign attribution and `tenant_id=v0.1-local`, and print/return `assessment_id` + `lifecycle_state`. Stop there — no research, scoring, draft, or CRM.

## Boundaries & Constraints

**Always:**
- Campaign `auda-chile-21719` via Story 1.3 `load_campaign`; persist `campaign_id` + `campaign_version` from the loaded Campaign.
- Single ApplicationService for CLI and Control API (AD-8). Same domain + campaign → same create/match.
- Company identity: V0.1 domain-only match is **normalized exact** (lowercase; strip scheme, `www.`, path, port, trailing dots). Do not fuzzy-merge two domains because a string score is ≥ 0.92. The 0.92 pass runs **only** when a registration id (or other known identifier) is present and the domain is not an exact hit. No exact domain and no qualifying identifier → new Company. Re-assess of a normalized-exact domain → **new** Assessment, **same** Company.
- Assessment insert at `CREATED` with `id`, `tenant_id` (`v0.1-local`), `company_id`, `campaign_id`, `campaign_version`, `lifecycle_state`. CLI prints `assessment_id` and `lifecycle_state`.
- Compose stays `control-api` + `worker` + `postgres` (host `5434:5432`). Schema: SQL in `infra/docker/init/` bind-mounted to postgres `/docker-entrypoint-initdb.d` (not a new service) and applied by the Postgres adapter on connect so an already-initialized empty volume still gets tables. CI stays in-memory. `DATABASE_URL` / Compose present → default adapter is Postgres, not the fake. No published-port or `CRM_BASE_URL` change. Secrets only via SecretProvider. No email send.

**Ask First:**
- Changing published host ports, adding a Compose service, or operating on `~/twenty` / Auda_Systems3.
- Implementing Story 2.2+ (lifecycle engine, research, signals, contacts, scoring, draft, CRM sync) or Campaign Admin UI.

**Never:**
- Run research, scoring, draft, or CRM writes; emit `crm.sync.requested`; authorize `SEND_EMAIL`; flip MANUAL / kill-switch defaults.
- Change `CRM_BASE_URL` / Docker-to-Twenty networking; add Twenty or Redis to Compose; touch Auda_Systems3, `compliance-*`, or host ports `5432` / `5433` / `6379`.
- Change fingerprinted Campaign fields without a new version, or invent `70`.
- Let `layer_votes` authorize `FOLLOW_UP` / `ADVANCE_PIPELINE` when campaign switches are false (pin like `SEND_EMAIL` if PolicyEngine is touched).
- Start/stop/exec/compose Auda_Systems3.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| CLI happy | `acquisition assess --domain example.cl --campaign auda-chile-21719` | Company created; Assessment `CREATED` with campaign id/version, `tenant_id=v0.1-local`, `company_id`; stdout has `assessment_id` + `lifecycle_state` | N/A |
| API same path | `POST /api/v1/assessments` same domain + campaign | Same create/match as CLI (same ApplicationService) | N/A |
| Re-assess | Same normalized domain again | New Assessment; same `company_id` | N/A |
| Domain aliases | `Example.CL` / `https://www.example.cl/` | Same Company as `example.cl` | N/A |
| Unknown campaign | Campaign id not loadable | No Company or Assessment written | `CampaignLoadError` / 4xx |
| Invalid domain | Empty or unparseable | No persist | Validation error / 4xx |
| Registration id | Known registration id present; domain not an exact hit | 0.92 confidence pass may match that Company | N/A |
| Confidence miss | Known identifier present; domain not exact; confidence < 0.92 | Create a new Company | N/A |
| Domain-only miss | No exact normalized domain; no registration/known identifier | Create a new Company — do not fuzzy-merge on string score | N/A |
| Similar domains | Two different domains with string similarity ≥ 0.92 | Two Companies | N/A |
| Schema on empty PG | Compose postgres has no tables; `DATABASE_URL` set | Adapter applies init SQL; then persist works | Fresh volume also gets the same SQL via initdb mount |
| No pipeline | After successful create | No research, score, draft, or CRM write | N/A |

</frozen-after-approval>

## Code Map

**Read-only:**
- `epics.md:387-409` — Story 2.1 ACs
- `ARCHITECTURE-SPINE.md:104-108` (AD-2), `:208-225` (AD-8), `:322-323` (tenant + 0.92), `:357` (`services/assessment`)
- `prd.md:174-182` (FR-2), `:197-210` (FR-3/FR-4); `docs/SOURCE-OF-TRUTH.md:5-26`
- `services/policy/engine.py:21,127-129` — `DEFAULT_TENANT_ID = "v0.1-local"`
- `services/policy/engine.py:193-194` — `SEND_EMAIL` hard-deny; pin `FOLLOW_UP` / `ADVANCE_PIPELINE` the same way if this file is touched

**Reuse (do not rewrite):**
- `src/acquisition/campaign.py:71-93` — `load_campaign("auda-chile-21719")` → `id` + `version`
- `configs/campaigns/auda-chile-21719.yaml` + `campaign-fingerprints.json` — fingerprint lock
- `apps/control-api/main.py:1-8` — keep `GET /health`; add `POST /api/v1/assessments`
- `infra/docker/docker-compose.yml:4-13,21-42` — postgres `5434:5432`; do not add services
- `tests/infra/test_compose_isolation.py` — isolation contract
- `tests/unit/test_campaign_loader.py:132-140` — campaign-load failure still creates no Assessment

**Create:**
- `packages/domain/` — `Company`, `CompanyIdentifier`, `Assessment` (CREATED fields required; other AD-2 columns nullable/unset — do not invent scores)
- `services/assessment/` — `AssessmentApplicationService.assess_company(domain, campaign)` + identity + repository port; in-memory adapter for CI; Postgres adapter is the default when `DATABASE_URL` / Compose is present
- `infra/docker/init/` — Company/Assessment SQL; bind-mount into postgres `/docker-entrypoint-initdb.d`; same SQL applied by the Postgres adapter on connect (existing empty volume)
- `src/acquisition/cli.py` — `assess --domain --campaign` dispatches to the same service; print `assessment_id` + `lifecycle_state`
- `apps/control-api/` — POST route + Docker/PYTHONPATH so the image can import the shared service (widen build context; do not add Compose services or change ports)
- `tests/unit/` — every matrix row; replace Story 1.2 “no assess” CLI assertions (`test_cli.py:16-61`) and `test_no_assessment_schema_or_admin_ui` (`test_campaign_loader.py:269-274`)

**Do not create:** WorkflowEngine / outbox / ExecutionTrace (2.2), research/signals/contacts/scoring/draft (2.3–2.7), CrmSyncWorker, email send, Campaign Admin UI, Chilean connectors, Twenty/Redis Compose services.

## Tasks & Acceptance

**Execution:**
- [x] `packages/domain/` -- Company + CompanyIdentifier + Assessment at CREATED -- AD-2 / FR-3
- [x] `services/assessment/` -- shared ApplicationService: load campaign, normalized-exact domain match, 0.92 only with a known identifier, persist Assessment -- AD-8 / FR-4
- [x] `src/acquisition/cli.py` -- `assess --domain --campaign`; print `assessment_id` + `lifecycle_state` -- FR-2
- [x] `apps/control-api/` -- `POST /api/v1/assessments` calls the same service; keep `/health` -- AD-8
- [x] `infra/docker/init/` + Postgres adapter -- schema SQL via initdb mount and apply-on-connect; default Postgres when `DATABASE_URL` present; CI stays in-memory; no new service, no port/`CRM_BASE_URL` change
- [x] `tests/unit/` -- cover the I/O matrix; flip 1.2 no-assess / no-schema guards that this story replaces
- [x] `infra/docker/docker-compose.yml` + campaign fingerprints + PolicyEngine defaults -- leave isolation, MANUAL, and kill-switch unchanged

**Acceptance Criteria:**
- Given Campaign `auda-chile-21719` and the Story 1.1 local stack, when I run `acquisition assess --domain example.cl --campaign auda-chile-21719`, then a Company is created or matched, an Assessment is persisted at `CREATED` with `campaign_id` + `campaign_version`, `tenant_id`, and `company_id`, the CLI prints `assessment_id` and `lifecycle_state`, and this story does not run research, scoring, draft, or CRM writes.
- Given the same ApplicationService, when I `POST /api/v1/assessments` with the same domain and campaign, then create/match matches the CLI.
- Given an existing Company for a normalized-exact domain, when I assess that domain again, then a new Assessment attaches to the same Company. Domain-only match is exact after normalize; 0.92 runs only with a known identifier and no exact domain hit; otherwise create a new Company.

## Design Notes

Initial persist at `CREATED` is an insert. Story 2.2 owns WorkflowEngine transitions — do not `UPDATE lifecycle_state` and do not emit outbox events here.

`CREATED` is an insert (2.2 owns WorkflowEngine). Domain match is normalized-exact; 0.92 is identifier-only, never domain fuzzy-merge.

Schema SQL in `infra/docker/init/` is bind-mounted to `/docker-entrypoint-initdb.d` and applied on connect by the Postgres adapter (`acquisition_pgdata` may already exist empty). CI = in-memory; `DATABASE_URL` / Compose → Postgres default.

`apps/control-api/Dockerfile` copies only `main.py` today — widen the image so it can import `services.assessment` without adding Compose services or changing `CRM_BASE_URL` / published ports.

## Verification

**Commands:**
- `python3 -m pytest tests/unit tests/infra/test_compose_isolation.py` -- expected: pass, including assess matrix, flipped no-assess guards, unchanged isolation + campaign fingerprint tests
- `acquisition assess --domain example.cl --campaign auda-chile-21719` -- expected: prints `assessment_id` and `lifecycle_state=CREATED` when the local stack is up
- `acquisition --help` -- expected: exit 0; may list `assess`

**Manual checks:**
- Compose still three services; host `5434:5432`; `CRM_BASE_URL` default `http://localhost:3000`; no Twenty/Redis; YAML fingerprinted fields unchanged; no invented `70`; no research/score/draft/CRM/email path invoked on create.

## Suggested Review Order

**Shared ApplicationService**

- CLI and API both call this; CREATED insert only, no pipeline.
  [`service.py:45`](../../services/assessment/service.py#L45)

- Normalized-exact domain first; 0.92 only with a known identifier.
  [`service.py:72`](../../services/assessment/service.py#L72)

**Identity**

- Lowercase; strip scheme, www., path, port, trailing dots.
  [`identity.py:15`](../../services/assessment/identity.py#L15)

- Domain types never enter the 0.92 pass.
  [`identity.py:46`](../../services/assessment/identity.py#L46)

**Surfaces**

- `assess --domain --campaign` prints `assessment_id` and `lifecycle_state`.
  [`cli.py:24`](../../src/acquisition/cli.py#L24)

- Same service via `POST /api/v1/assessments`; `/health` unchanged.
  [`main.py:36`](../../apps/control-api/main.py#L36)

**Persistence**

- `DATABASE_URL` / Compose → Postgres; otherwise in-memory for CI.
  [`factory.py:22`](../../services/assessment/factory.py#L22)

- Init SQL plus apply-on-connect for an already-empty volume.
  [`001_company_assessment.sql:1`](../../infra/docker/init/001_company_assessment.sql#L1)

- Company + Assessment in one transaction; unique domain re-reads.
  [`postgres.py:132`](../../services/assessment/postgres.py#L132)

- Bind-mount init SQL; no new service; ports and `CRM_BASE_URL` unchanged.
  [`docker-compose.yml:14`](../../infra/docker/docker-compose.yml#L14)

**Tests**

- I/O matrix: CLI happy path, aliases, identifier pass, no pipeline.
  [`test_assess_company.py:126`](../../tests/unit/test_assess_company.py#L126)

- Similar domains stay two Companies; no fuzzy merge at ≥ 0.92.
  [`test_assess_company.py:303`](../../tests/unit/test_assess_company.py#L303)

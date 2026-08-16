# Epic 1 Context: Run a versioned Campaign on an isolated local platform

<!-- Compiled from planning artifacts. Edit freely. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Stand up an isolated local platform and a versioned Auda Chile Campaign so later assessments can attribute scores to config, and so this workstation can run Control API, worker, and Postgres without touching Auda product Docker or starting a second CRM. Elena encodes policy in YAML; Camila runs this repo’s stack against already-running Twenty. This epic does not assess companies, sync CRM, or ship Reviewer UI.

## Stories

- Story 1.1: Start the isolated local platform
- Story 1.2: Seed the monorepo and CI baseline
- Story 1.3: Version a Campaign in YAML
- Story 1.4: Enforce MANUAL policy, kill switch, and secrets

## Requirements & Constraints

Operators configure a Campaign as versioned YAML. There is no Campaign Admin UI. V0.1A acceptance files must load: `id` + `version`; geography; language; Autonomy Mode `MANUAL`; Scoring Profile id/version or an inline profile; qualification threshold; target personas; outreach language plus a messaging-policy reference that forbids unsupported legal/compliance claims. `minimum_assessment_confidence` is optional — if unset, confidence is display/log only and must not block Qualification later. `discovery_sources` may be empty. Unknown extra fields are ignored safely. Missing required fields fail load with a field-level error and must not create an Assessment. Changing weights, personas, or thresholds requires a new `version`; the loader rejects an in-place semantic change that keeps the same version. Loaded Campaigns expose `id` + `version` for later Assessment attribution.

Autonomy is modeled as MANUAL | ASSISTED | AUTONOMOUS with action-specific policies and an emergency STOP AUTOMATED EXTERNAL ACTIONS kill switch. V0.1 operates in MANUAL: `auto_send_email`, `auto_follow_up`, `auto_advance_pipeline`, `global_autonomy_enabled`, and `campaign_autonomy_enabled` are false. CRM sync may still be attempted later as an explicit side effect. The kill switch must be testable even if ASSISTED/AUTONOMOUS are unused. Most restrictive policy wins across Global → Tenant → Campaign → Action → Execution context. Tenant is reserved; V0.1 uses a single logical `tenant_id`. Untrusted external content cannot modify instructions, enable autonomy, select credentials, expand tools, bypass policy, or write externally. Secrets never appear in prompts, ordinary logs, or source control; agents and the control plane read secrets only through SecretProvider. No email send path exists.

Local isolation is binding. This repo’s Compose may define and start only `control-api`, `worker`, and platform Postgres on host `5434:5432`. `CRM_BASE_URL` defaults to `http://localhost:3000`. Twenty is an already-running external dependency pinned to `twentycrm/twenty:v2.31.1` (never `latest`). Do not start Twenty, Twenty’s Postgres, Twenty’s Redis, or any platform Redis. Never bind or use host ports `5432`, `5433`, or `6379`. Never start, stop, restart, exec, compose, migrate, or bind to Auda_Systems3 / `compliance-*` / `Documents/Auda_Systems3/docker-compose.local.yml`. Do not `docker compose` against `~/twenty` unless the operator explicitly asks. Control API and worker may be stubs here, but each must expose a health endpoint.

Do not introduce Kubernetes, a graph DB, a Temporal product, multi-tenant SaaS UX, a visual workflow designer, Campaign Admin UI, email send/replies/follow-up execution, Chilean connector implementations, or large-scale continuous discovery.

## Technical Decisions

Event-driven hexagonal (ports and adapters). Dependency rule: `apps/agents → packages/agent-sdk → packages/domain|events`; `services/* → packages/domain + ports`; `connectors|adapters → ports implementations`. Never `agents → connectors` or `domain → provider SDKs`. Control plane (Control API + CLI sharing one ApplicationService) loads Campaigns and will later enqueue Assessments — no provider SDKs. Local EventBus is Postgres outbox + `FOR UPDATE SKIP LOCKED`; no platform Redis. Required ports exist as interfaces even if unused this epic: AIGateway, CRMAdapter, EmailProvider (dry-run/no-op; no send), DiscoveryConnector, ContactEnrichmentProvider, EventBus, WorkflowEngine, SecretProvider, ObjectStore (local filesystem). Persist autonomy switch fields on Tenant/Campaign policy (all false / MANUAL except where CRM sync is later explicitly attempted), including `auto_create_crm_records`, `minimum_opportunity_score`, `minimum_confidence`, daily/hours limits, `require_verified_contact`, and `require_no_risk_flags`.

Custom monorepo seed, separate from Auda product repos. Layout: `apps/control-api`, `apps/reviewer-web` (placeholder), `agents/`, `services/assessment|scoring|crm-sync|discovery|policy`, `connectors/chile|web|crm/twenty|email/gmail`, `packages/agent-sdk|domain|events|ai-gateway|observability`, `configs/campaigns/`, `infra/docker/`, `tests/`. Empty package directories are enough — no Assessment or Company schema. `services/discovery/` and `connectors/chile/` stay empty stubs. Cursor CLI is the preferred operator interface; `acquisition --help` runs; no `assess` subcommand yet.

Stack pins: Python 3.13; PostgreSQL 18.x in `infra/docker/` on host 5434; Docker Compose CLI plugin. Naming: Python packages `snake_case`; events `dot.case`; ports `PascalCase` protocols. IDs prefer UUID v7 via `uuid6`/`uuid7` on Python 3.13; time is UTC ISO-8601. CI must include a baseline install + unit-test placeholder and a guard that fails if Compose or infra scripts reference Auda_Systems3, `compliance-*`, host ports `5432`/`5433`/`6379`, or start Twenty/Redis in this repo.

Reference Campaign `auda-chile-21719` lives under `configs/campaigns/`. Geography Chile; language Spanish; Autonomy MANUAL; provisional Opportunity Score threshold 75/100 (hypothesis). Outreach posture is a readiness/diagnostic conversation — not a legal accusation. Scoring Profiles are versioned beside Campaigns.

## Cross-Story Dependencies

Stories sequence Compose + health stubs → monorepo/CI isolation guard + CLI help → Campaign loader + Auda Chile YAML → PolicyEngine + SecretProvider + kill switch against that Campaign. Epic 2’s assess path depends on this stack, Campaign `id`/`version`, and MANUAL policy; do not implement assess or CRM writes here. Epic 4 discovery connectors are gated on V0.1A acceptance — keep DiscoveryJob/port/events reserved and `discovery_sources: []` only. Twenty at localhost:3000 is an external workstation dependency, not created by this repo.
